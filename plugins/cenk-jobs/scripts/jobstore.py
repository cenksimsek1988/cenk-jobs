"""The one module a script calls for the tracker and PIPELINE (a library). It alone knows the files' layout: the old
one, TRACKER ({companies} or {jobs}, unsplit or split) and PIPELINE; and the new one (read 0.74.0, written 0.77.0):
jobs.json and prep/<id>.json (newlayout.py). A folder is in the new layout when jobs.json exists (layout_of);
layout="old" reads the old files although it exists (the migration and the tests).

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
st.held_prep(row)           the row's prep when it holds one, else a summary row's from its detail file (0.74.0)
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

The new layout (NewStore) gives the same form: a {companies} tracker (employers in jobs.json's order) whose rows are
split-style summary rows (today's key names, the resolved title, "details": "prep/<id>.json" when a prep file
exists), and PIPELINE built from the rows' process. Its side of each read:
st.tracker(expanded)  that form; expanded: each row joined with its prep file
st.jobs(), st.pairs() flat_jobs and companies of the form (every job: no archive yet, scope is accepted)
st.full(row)          trackerlib.join_job(row, its prep file); a row without one as it is
st.prep(row)          the joined prep; {} without a prep file
st.has_prep(row)      bool(prep_hash)
st.title(row)         the job's own title (the stored row's own.title), else the row's
st.pipeline()         the rows' entries (newlayout.entry_of)
st.known(), st.job(id), st.find(id)  as on the old side, from the form: no prep file is read
st.verdict(name)      the company's verdict in jobs.json's employers part (stage S6: EMPLOYER_CHECKS)
st.files(kinds, id)   the job's prep file, then jobs.json for tracker and pipeline, recordlib.path for the others
st.base()             jobs.json's fingerprint; layout "new", note_key "outcome", company_shape True
Its writer (0.77.0) gives the callers what the old side gives them:
st.ready()            check_base of jobs.json
st.find(id)           as on the old side, from the form
st.full(row)          a writer's copy: the caller changes it and puts it back
st.put(row, job)      check_base (unless ready() checked); the job split as convert splits it: its prep file staged,
                      the row its new summary in place (newlayout.stage)
st.add(company, job)  a row at the end of that employer's jobs (a new employer last), staged as put stages it
st.save(ids)          newlayout.save: the base, the changed rows' schema check, each prep file whose content changed,
                      then jobs.json (one change-log line, apply/jobs.json); a row nobody changed is never rewritten
st.save_tracker(data) each changed job as put, then save; a company's own keys: READ_ONLY (stage S6)
st.save_pipeline(pipeline, ids)  each changed entry into its row's process (an entry of no job: processes), then
                      jobs.json, the rows as stored
st.plan(ids, before)  the changed prep files written after the bases (jobs.json's, then before's), then
                      [("jobs", data, base, ids)] for recordlib.save_many; st.saved(base) after it
refuse_writes(env)    READ_ONLY, exit 1, before a command that writes the employers' keys (track.py sync, employer.py
                      decide, tune.py winner --apply) prints or writes anything.
"""
import copy
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import newlayout as nl  # noqa: E402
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


def jobs_path(env):
    """jobs.json: JOBS when the env file sets it, else beside TRACKER (recordlib's kind "jobs")."""
    return recordlib.path(env, "jobs")


# What reading a detail or prep file can raise: missing, unreadable, no JSON, or JSON of another shape (a list, a
# _split naming a key the row lacks). held_prep(quiet=True) and records.py's sent take each as "no prep read".
UNREADABLE = (OSError, ValueError, SystemExit, AttributeError, TypeError, KeyError)


def layout_of(env):
    """ "new" when jobs.json exists (0.74.0), else "old" (also when neither TRACKER nor JOBS is set). A tracker file
    that is itself named jobs.json (JOBS unset) is the old layout, as before 0.74.0: its jobs file would sit on the
    tracker. A JOBS key that names the tracker itself ends with one line."""
    try:
        path = jobs_path(env)
    except SystemExit:  # TRACKER unset: the old side gives each reader its default
        return "old"
    tracker = env.path("TRACKER") if env.get("TRACKER") else ""
    if tracker and os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(tracker)):
        if not env.get("JOBS"):
            return "old"
        sys.exit(f"JOBS names the tracker itself ({recordlib.shown(env, path)}): "
                 "set JOBS to another file, or remove it")
    return "new" if os.path.isfile(path) else "old"


def refuse_writes(env):
    """One line and exit 1 on a new-layout folder, before a command that writes the employers' keys prints or writes
    anything (0.77.0: track.py sync, employer.py decide, tune.py winner --apply; stage S6 moves those keys to
    EMPLOYER_CHECKS). Nothing on the old layout."""
    if layout_of(env) == "new":
        sys.exit(READ_ONLY)


def open(env, layout=None, read=None, missing=None, unset=None, write=None):  # noqa: A001 (as the design names it)
    if layout not in (None, "old"):
        raise ValueError(f"layout {layout!r}: None (the folder's own) or old")
    if write and read not in (None, "record"):
        raise ValueError(f"read {read!r}: a writer reads as record (its base is the file's fingerprint)")
    read = read or ("record" if write else "json")
    if read not in READS:
        raise ValueError(f"read {read!r}: one of {', '.join(READS)}")
    store = NewStore if layout is None and layout_of(env) == "new" else Store
    return store(env, read, dict(MISSING, **(missing or {})), dict(UNSET, **(unset or {})), write)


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

    def held_prep(self, row, quiet=False):
        """A job's prep for a reader of flat rows (0.74.0): the row's own when it holds one (an unsplit tracker, as
        before), else, for a summary row (a split tracker; every row of the new layout), its detail's or prep file's;
        {} for a row with neither. quiet: a detail or prep file that is missing or broken gives {} too, as such a
        row gave these readers before they read it (a count over every job never stops on one file)."""
        if "prep" in row:
            return row.get("prep") or {}
        if not row.get(DETAILS):
            return {}
        try:
            return self.full(row).get("prep") or {}
        except UNREADABLE:
            if not quiet:
                raise
            return {}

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
        sys.exit(f"no job {job_id} in {self._where()}")

    def _where(self):
        """The file a job's row is in, for a message."""
        return self.env.path("TRACKER")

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

    def plan(self, ids=(), before=()):
        """before: the new layout's (NewStore.plan); here save_many checks every base itself."""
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


READ_ONLY = ("not on the new layout in this version: this command writes the employers' keys, which move there in a "
             "later one")
RowShape = nl.RowShape


class NewStore(Store):
    """The new layout (0.74.0): jobs.json and prep/<id>.json (newlayout.py). The form is the old side's {companies}
    shape with split-style rows, so a reader that handles a split tracker handles it. Every job is live: both scopes
    are every job. The writer (0.77.0) gives the callers what the old side gives them: put stages the prep file and
    makes the row its new summary in place; save writes the changed prep files, then jobs.json (newlayout.save)."""
    layout = "new"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preps = {}  # job id -> its prep file, each read once
        self._rows = None
        self._staged = {}  # job id -> (own, prep content or None): the rows put since the last write
        self._entries = None  # the PIPELINE form as last read or written (a tracker write keeps it)
        self._planned = None  # plan()'s data and entries, until saved()

    def _records(self):
        return os.path.dirname(jobs_path(self.env))

    def _load(self, kind):
        if kind in self._data:
            return self._data[kind]
        # Every read mode alike: a jobs.json that is not this plugin's ends with one line, never a default.
        path = jobs_path(self.env)
        data, self._base["jobs"] = nl.read_jobs(path, recordlib.shown(self.env, path))
        self._data["tracker"], self._data["pipeline"] = nl.form_tracker(data), nl.form_pipeline(data)
        self._data["jobs"] = data
        # The snapshot a write compares with: the form rows and PIPELINE entries as read (as last written, after a
        # write). A row equal to its snapshot, with its entry equal too, keeps its stored object (newlayout.updated).
        self._entries = copy.deepcopy(self._data["pipeline"])
        self._snap = {j["id"]: copy.deepcopy(j) for _, j in trackerlib.companies(self._data["tracker"])}
        return self._data[kind]

    def _where(self):
        return jobs_path(self.env)

    def _stored(self, job_id):
        self._load("tracker")
        return (self._data["jobs"].get("jobs") or {}).get(job_id) or {}

    def _own(self, job_id):
        """The job's own differing values: a staged row's (put since the last write), else the stored row's."""
        return self._staged[job_id][0] if job_id in self._staged else self._stored(job_id).get("own")

    def _prep_file(self, job_id):
        if job_id in self._staged:  # put since the last write: its prep file as it will be written
            return self._staged[job_id][1] or {}
        if job_id not in self._preps:
            self._preps[job_id] = nl.read_prep(self._records(), job_id)
        return self._preps[job_id]

    def tracker(self, expanded=False):
        form = self._load("tracker")
        if not expanded:
            return form
        if self.script:  # a writer's expanded tracker is the one it writes back (track.py sync, which writes
            sys.exit(READ_ONLY)  # EMPLOYER_CHECKS before the tracker): refused before anything is written
        out = copy.deepcopy(form)
        for company in out.get("companies") or []:
            company["jobs"] = [self._join(j, False) for j in company.get("jobs") or []]
        return out

    def full(self, row):
        # A row of the form (pairs, tracker) gives the job exactly. Any other row of the job (a flat row of jobs())
        # keeps its resolved title, apply_url, platform and needs, as expand_row gives an unsplit tracker's flat row
        # back; tracker(expanded=True) joins its copies as the form's rows.
        if self._rows is None:
            self._rows = {id(j) for _, j in self.pairs()}  # the form's row objects, which live as long as the store
        return self._join(row, id(row) not in self._rows)

    def _join(self, row, flat):
        # A writer gets its own copy (0.77.0): it changes the job and puts it back; the form's row changes at the put.
        rel = row.get(DETAILS)
        if not rel:
            return copy.deepcopy(row) if self.script else row
        named = nl.PREP_PATH.fullmatch(str(rel))
        if not named or named.group(1) != row.get("id"):
            raise SystemExit(f"not a prep file path: {rel!r}")
        joined = trackerlib.join_job(row, nl.detail_of(self._prep_file(row["id"]), self._own(row["id"]), flat, row))
        return copy.deepcopy(joined) if self.script else joined

    def prep(self, row):
        return (self.full(row).get("prep") if row.get(DETAILS) else row.get("prep")) or {}

    def has_prep(self, row):
        if row.get("id") in self._staged:
            return self._staged[row["id"]][1] is not None
        return bool(self._stored(row.get("id")).get("prep_hash"))

    def title(self, row):
        own = self._own(row.get("id")) or {}
        return own.get("title") or row.get("title") or (row.get("prep") or {}).get("title", "")

    def base(self, kind="tracker"):
        self._load("tracker")
        return self._base.get("jobs", "")

    def files(self, kinds=(), job_id=None):
        out = []
        if job_id is not None and self._stored(job_id).get("prep_hash"):
            out.append(nl.prep_path(self._records(), job_id))
        for kind in kinds:
            out.append(jobs_path(self.env) if kind in KEYS else recordlib.path(self.env, kind))
        return [f for n, f in enumerate(out) if f not in out[:n]]

    # --- the writer (0.77.0) ----------------------------------------------------------------------------------------
    def ready(self):
        recordlib.check_base(self.env, "jobs", self.base())
        self._ready = True

    def _ids(self, but=None):
        """Every job's id and every processes item's, but the row object but."""
        return [j.get("id") for _, j in self.pairs() if j is not but] + list(self._data["jobs"].get("processes") or {})

    def _stage(self, row, job):
        """The job split as convert splits it: its prep file staged, the row its new summary in place. A job whose
        prep file it would write must have an id that is a safe file name, equal to no other id ignoring case."""
        job_id = row.get("id") or job.get("id")
        new_row, own, content = nl.stage(job_id, job, self._snap.get(job_id) if row else None)
        if content is not None:
            fault = nl.id_fault(job_id, self._ids(but=row))
            if fault:
                sys.exit(fault)
        self._staged[new_row["id"]] = (own, content)
        row.clear()
        row.update(new_row)

    def put(self, row, job):
        if not self._ready:
            recordlib.check_base(self.env, "jobs", self.base())  # before any prep file is written
        self._stage(row, job)

    def add(self, company, job):
        form = self._load("tracker")
        fault = nl.id_fault(job.get("id"), self._ids())  # before the row joins the form: nothing is changed
        if fault:
            sys.exit(fault)
        home = next((c for c in form["companies"] if c.get("name", "").lower() == company.lower()), None)
        if home is None:
            home = {"name": company, "jobs": []}
            form["companies"].append(home)
        row = {}
        home.setdefault("jobs", []).append(row)
        if self._rows is not None:
            self._rows.add(id(row))
        self._stage(row, job)

    def _loose(self):
        """A row changed in place since the read (row != its snapshot) with a key the row holds no place for (a prep
        set on the row itself): split again. A row nobody changed is never looked at."""
        for _, row in self.pairs():
            job_id = row.get("id")
            if job_id not in self._staged and row != self._snap.get(job_id) and set(row) - nl.FORM_KEYS:
                self._stage(row, self.full(row))

    def _write(self, pairs, entries, ids, write=True):
        try:  # a PIPELINE entry, a form key or a stored part with no place: named, nothing written
            new, preps = nl.updated(self._data["jobs"], pairs, entries, self._staged, self._records(), self._snap,
                                    self._entries)
            done = nl.save(self.env, self.base(), self._data["jobs"], new, preps, self.script, ids, write)
        except nl.Refused as problem:
            sys.exit(f"REFUSED: {recordlib.shown(self.env, jobs_path(self.env))}: {problem}")
        return new, done

    def _commit(self, new, entries, rows=True):
        for job_id, (_, content) in self._staged.items():
            if content is None:
                self._preps.pop(job_id, None)
            else:
                self._preps[job_id] = content
        self._data["jobs"], self._entries = new, copy.deepcopy(entries)
        if rows:
            self._snap = {j["id"]: copy.deepcopy(j) for _, j in self.pairs()}
        self._staged, self._planned, self._ready = {}, None, False

    def save(self, ids=(), data=None):
        self._writer()
        if data is not None:
            raise ValueError("save(data=...): split's summary tracker is the old layout's")
        self._load("tracker")
        self._loose()
        pairs = [(company.get("name", ""), row) for company, row in self.pairs()]
        new, self._base["jobs"] = self._write(pairs, self._entries, ids)
        self._commit(new, self._entries)

    def save_tracker(self, data, ids=()):
        """An expanded tracker's jobs, each changed one as put, then save. A company's own keys (verdict, hits) are
        not written here until stage S6: a change of them ends with READ_ONLY before anything is written."""
        self._writer()
        by_name = {c.get("name", ""): c for c in self._load("tracker")["companies"]}
        form = {j.get("id"): j for _, j in self.pairs()}
        own = lambda c: {k: v for k, v in c.items() if k not in ("jobs", DETAILS)}  # noqa: E731
        if any(own(c) != own(by_name.get(c.get("name", ""), {})) for c in data.get("companies") or []):
            sys.exit(READ_ONLY)
        for _, job in trackerlib.companies(data):
            row = form.get(job.get("id"))
            if row is not None and {k: v for k, v in job.items() if k != DETAILS} != \
                    {k: v for k, v in self.full(row).items() if k != DETAILS}:
                self.put(row, job)
        self.save(ids)

    def save_pipeline(self, pipeline, ids):
        """PIPELINE's changed entries into their rows' process (or processes), then jobs.json: the rows as stored,
        as the old side writes PIPELINE alone."""
        self._writer()
        self._load("pipeline")
        self._data["pipeline"] = pipeline
        stored = self._data["jobs"].get("jobs") or {}
        # The rows as last read or written; a row with no snapshot (its form row gone or renamed in place): as stored.
        pairs = [(s.get("employer", ""), self._snap.get(i) or nl.to_form(i, s).row) for i, s in stored.items()]
        staged, self._staged = self._staged, {}
        try:
            new, self._base["jobs"] = self._write(pairs, pipeline, ids)
            self._commit(new, pipeline, rows=False)
        finally:
            self._staged = staged

    def plan(self, ids=(), before=()):
        """[("jobs", data, base, ids)] for recordlib.save_many, after the changed prep files are written. before:
        [(kind, base)] of the other files of that save_many, checked first, so no prep file is written for a write
        save_many would refuse as STALE (the old side checks them in save_many itself)."""
        self._writer()
        self._load("tracker")
        recordlib.check_base(self.env, "jobs", self.base())
        for kind, base in before:
            recordlib.check_base(self.env, kind, base)
        self._loose()
        pairs = [(company.get("name", ""), row) for company, row in self.pairs()]
        new, write = self._write(pairs, self._entries, ids, write=False)
        self._planned = (new, self._entries)
        return [write]

    def saved(self, base, kind="tracker"):
        self._base["jobs"] = base
        if self._planned is not None:
            self._commit(*self._planned)
        self._ready = False
