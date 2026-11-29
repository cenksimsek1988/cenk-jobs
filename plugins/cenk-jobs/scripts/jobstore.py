"""The one module a script calls for the tracker and PIPELINE (a library). It alone knows the files' layout; this
version reads the old one only: TRACKER ({companies} or {jobs}, unsplit or split) and PIPELINE.

    import jobstore
    st = jobstore.open(env)               # reads nothing yet: each file is read once, at its first use
    for company, job in st.pairs():       # trackerlib.companies(tracker)
        prep = st.full(job).get("prep") or {}

open(env, layout=None, read="json", missing=None, unset=None)
  read     how a file is read, as each script read it before: "json" (open, json.load: a broken file raises),
           "record" (recordlib.load: a BOM is read, a missing file gives the default), "lenient" (any read or parse
           fault gives the default; views.py).
  missing  {"tracker": value, "pipeline": value}: what a missing file gives. Default: the tracker raises
           (FileNotFoundError; "record": {}), PIPELINE {}.
  unset    the same for a key the env file does not set. Default: the tracker exits ("TRACKER is not set in
           <env file>"), PIPELINE {}. RAISE in either map keeps the raise. Example: usage.py report passes
           unset={"pipeline": jobstore.RAISE}.

The store's form is what the scripts built themselves before it (old layout):
st.tracker(expanded=False)  the TRACKER file as loaded; expanded: trackerlib.expand (every row with its detail)
st.jobs(scope="live")       trackerlib.flat_jobs(tracker)
st.pairs(scope="live")      trackerlib.companies(tracker)
st.full(row)                trackerlib.expand_row(TRACKER path, row)
st.prep(row)                row.get("prep") or {} (a split row: {})
st.has_prep(row)            bool(row.get("prep"))
st.title(row)               the job's own title, else the prepared one (track.py title_of)
st.job(job_id)              its flat row, None when the tracker has none
st.pipeline(scope="live")   PIPELINE as loaded
st.known()                  one small dict a job (KNOWN), from the rows and PIPELINE
st.verdict(name)            the company's verdict in the tracker; None on a {jobs} tracker
st.layout, st.note_key, st.company_shape: "old"; trackerlib.note_key; trackerlib.is_company_shape
records_dir(env)            the folder of TRACKER, for the files kept beside it (searches.json, apply-ledger.jsonl)

scope: "live" (open jobs) or "all" (ended jobs too). On the old layout both are every job.

A writer (0.71.0) opens the store with write=<the script the change log names>; it reads as "record" (read=None or
"record"), so each file's fingerprint is its base. Example: st = jobstore.open(env, write="track.py").
st.base(kind="tracker")     the file's fingerprint as the store read it ("" for a missing file)
st.ready()                  recordlib.check_base of the tracker: STALE (exit 3) when it moved since it was read; the
                            puts after it check no more, until the next save (track.py's ready)
st.find(job_id)             (company, row) of the one row with this id; exits on none or on two rows (track.py find)
st.put(row, job)            check_base (unless ready() checked), then trackerlib.collapse_row: a split row's detail
                            file and its summary row, in place; an unsplit row is changed in place by the caller
st.add(company, job)        a job at the end of its company's jobs, or of {jobs} (track.py add_job)
st.save(ids=(), data=None)  recordlib.save of the tracker (data: another tracker in its place: split's summary)
st.save_tracker(data, ids=())  save(trackerlib.collapse(data)): an expanded tracker (sync)
st.save_pipeline(pipeline, ids)  recordlib.save of PIPELINE
st.plan(ids=())             [("tracker", tracker, base, ids)] for recordlib.save_many; st.saved(base) after it
st.files(kinds=(), job_id=None)  the paths of the kinds' files (recordlib.path) after the job's detail file, when
                            its row names one (the last row of that id; a details value no split wrote: none)
"""
import copy
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recordlib  # noqa: E402
import trackerlib  # noqa: E402

DETAILS = trackerlib.DETAILS
RAISE = object()  # in missing or unset: the read raises as the script's own read did
SCOPES = ("live", "all")
READS = ("json", "record", "lenient")
KEYS = {"tracker": "TRACKER", "pipeline": "PIPELINE"}
MISSING = {"tracker": RAISE, "pipeline": {}}
UNSET = {"tracker": RAISE, "pipeline": {}}
LENIENT = (OSError, ValueError, KeyError, TypeError)  # views.py read(): any of these gives the default
KNOWN = ("id", "company", "title", "own_title", "url", "urls", "status", "applied", "grade", "reason",
         "reason_detail", "repeat_of", "search", "end_kind", "end_date", "last", "in_pipeline", "archived")


def records_dir(env):
    """The records folder: the folder of TRACKER."""
    return os.path.dirname(env.path("TRACKER"))


def open(env, layout=None, read=None, missing=None, unset=None, write=None):  # noqa: A001 (as the design names it)
    if layout not in (None, "old"):
        raise ValueError(f"layout {layout!r}: this version reads the old layout only")
    if write and read not in (None, "record"):
        raise ValueError(f"read {read!r}: a writer reads as record (its base is the file's fingerprint)")
    read = read or ("record" if write else "json")
    if read not in READS:
        raise ValueError(f"read {read!r}: one of {', '.join(READS)}")
    return Store(env, read, dict(MISSING, **(missing or {})), dict(UNSET, **(unset or {})), write)


def _scope(scope):
    if scope not in SCOPES:
        raise ValueError(f"scope {scope!r}: one of {', '.join(SCOPES)}")


class Store:
    layout = "old"

    def __init__(self, env, read, missing, unset, write=None):
        self.env, self.read, self.script = env, read, write
        self.missing, self.unset = missing, unset
        self._data, self._base = {}, {}
        self._ready = False  # ready() checked the tracker's base since the last save

    def _load(self, kind):
        if kind in self._data:
            return self._data[kind]
        key, missing, unset = KEYS[kind], self.missing[kind], self.unset[kind]
        if not self.env.get(key) and unset is not RAISE:
            data = copy.deepcopy(unset)
        elif self.read == "record":
            data, self._base[kind] = recordlib.load(self.env, kind, None if missing is RAISE else missing)
        elif self.read == "lenient":
            try:
                with io.open(self.env.path(key), encoding="utf-8") as fh:
                    data = json.load(fh)
            except LENIENT:
                if missing is RAISE:  # no default named: the fault itself, as the docstring says
                    raise
                data = copy.deepcopy(missing)
        else:
            path = self.env.path(key)
            # isfile, not exists (0.71.0): a path that names a folder gives the default, as the export, the folders'
            # build, the cheat sheet, sessions.py and track.py regrade read PIPELINE before the store.
            if missing is not RAISE and not os.path.isfile(path):
                data = copy.deepcopy(missing)
            else:
                with io.open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
        self._data[kind] = data
        return data

    def tracker(self, expanded=False):
        tracker = self._load("tracker")
        # A deep copy: expand_row gives an unsplit row back as it is, and a caller that changes one would change
        # the store's own, which a fresh load never did.
        return trackerlib.expand(copy.deepcopy(tracker), self.env.path("TRACKER")) if expanded else tracker

    def jobs(self, scope="live"):
        _scope(scope)
        return trackerlib.flat_jobs(self._load("tracker"))

    def pairs(self, scope="live"):
        _scope(scope)
        return trackerlib.companies(self._load("tracker"))

    def full(self, row):
        return trackerlib.expand_row(self.env.path("TRACKER"), row)

    def prep(self, row):
        return row.get("prep") or {}

    def has_prep(self, row):
        return bool(row.get("prep"))

    def title(self, row):
        return row.get("title") or (row.get("prep") or {}).get("title", "")

    def job(self, job_id):
        return next((j for j in self.jobs("all") if j.get("id") == job_id), None)

    def pipeline(self, scope="live"):
        _scope(scope)
        return self._load("pipeline")

    def known(self):
        pipeline = self.pipeline("all")
        out = []
        for (company, own), row in zip(self.pairs("all"), self.jobs("all")):
            kind, date = trackerlib.ended(row, pipeline)
            history = row.get("history") or []
            last = history[-1] if history and isinstance(history[-1], dict) else {}
            out.append({"id": row.get("id"), "company": row.get("company", ""), "title": row.get("title", ""),
                        "own_title": self.title(own), "url": row.get("url", ""), "urls": trackerlib.job_urls(row),
                        "status": row.get("status", ""), "applied": row.get("applied", ""),
                        "grade": row.get("grade", ""), "reason": row.get("reason", ""),
                        "reason_detail": row.get("reason_detail", ""), "repeat_of": row.get("repeat_of", ""),
                        "search": row.get("search", ""), "end_kind": kind, "end_date": date,
                        "last": str(last.get("date") or "")[:10], "in_pipeline": row.get("id") in pipeline,
                        "archived": False})
        return out

    def verdict(self, name):
        tracker = self._load("tracker")
        if not trackerlib.is_company_shape(tracker):
            return None
        return next((c.get("verdict") for c in tracker["companies"] if c.get("name") == name), None)

    @property
    def note_key(self):
        return trackerlib.note_key(self._load("tracker"))

    @property
    def company_shape(self):
        return trackerlib.is_company_shape(self._load("tracker"))

    # --- the writer (0.71.0): what track.py, questions.py and employer.py did themselves before ----------------------
    def _writer(self):
        if not self.script:
            raise ValueError("this store was opened without write=: it does not write")

    def base(self, kind="tracker"):
        self._load(kind)
        return self._base.get(kind, "")

    def ready(self):
        recordlib.check_base(self.env, "tracker", self.base())
        self._ready = True

    def find(self, job_id):
        """The one row with this id; an id on two rows is refused, so a change never lands on the wrong one."""
        hits = [(company, job) for company, job in self.pairs("all") if job["id"] == job_id]
        if len(hits) > 1:
            sys.exit(f"job {job_id} is on {len(hits)} rows ("
                     + "; ".join(f"{c.get('name', '') or j.get('company', '')}: {self.title(j)[:40]}" for c, j in hits)
                     + "): an id names one job; give one of them a new id in the tracker before changing it")
        if hits:
            return hits[0]
        sys.exit(f"no job {job_id} in {self.env.path('TRACKER')}")

    def put(self, row, job):
        if not self._ready:
            recordlib.check_base(self.env, "tracker", self.base())  # before a split row's detail file is written
        trackerlib.collapse_row(self.env.path("TRACKER"), row, job, self.company_shape)

    def add(self, company, job):
        data = self._load("tracker")
        if not trackerlib.is_company_shape(data):
            data["jobs"].append(dict(job, company=company))
            return
        home = next((c for c in data["companies"] if c.get("name", "").lower() == company.lower()), None)
        if home is None:
            home = {"name": company, "jobs": []}
            data["companies"].append(home)
        home.setdefault("jobs", []).append(job)

    def save(self, ids=(), data=None):
        self._writer()
        base = self.base()
        if data is not None:
            self._data["tracker"] = data
        self._base["tracker"] = recordlib.save(self.env, "tracker", self._data["tracker"], base, self.script, ids)
        self._ready = False

    def save_tracker(self, data, ids=()):
        self.save(ids, trackerlib.collapse(data, self.env.path("TRACKER")))

    def save_pipeline(self, pipeline, ids):
        self._writer()
        base = self.base("pipeline")
        self._data["pipeline"] = pipeline
        self._base["pipeline"] = recordlib.save(self.env, "pipeline", pipeline, base, self.script, ids)

    def plan(self, ids=()):
        return [("tracker", self._load("tracker"), self.base(), ids)]

    def saved(self, base, kind="tracker"):
        """The new fingerprint after a recordlib.save_many of plan()."""
        self._base[kind] = base
        self._ready = False

    def files(self, kinds=(), job_id=None):
        out = []
        if job_id is not None:
            row = None
            for job in self.jobs("all"):
                if job.get("id") == job_id:
                    row = job
            try:
                out.append(trackerlib.detail_file(self.env.path("TRACKER"), row) if row and row.get(DETAILS) else "")
            except SystemExit:  # a details value no split wrote: the command refuses it
                pass
        out += [recordlib.path(self.env, kind) for kind in kinds]
        return [f for f in out if f]
