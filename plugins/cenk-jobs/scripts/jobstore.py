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
"""
import copy
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recordlib  # noqa: E402
import trackerlib  # noqa: E402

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


def open(env, layout=None, read="json", missing=None, unset=None):  # noqa: A001 (jobstore.open, as the design names it)
    if layout not in (None, "old"):
        raise ValueError(f"layout {layout!r}: this version reads the old layout only")
    if read not in READS:
        raise ValueError(f"read {read!r}: one of {', '.join(READS)}")
    return Store(env, read, dict(MISSING, **(missing or {})), dict(UNSET, **(unset or {})))


def _scope(scope):
    if scope not in SCOPES:
        raise ValueError(f"scope {scope!r}: one of {', '.join(SCOPES)}")


class Store:
    layout = "old"

    def __init__(self, env, read, missing, unset):
        self.env, self.read = env, read
        self.missing, self.unset = missing, unset
        self._data = {}

    def _load(self, kind):
        if kind in self._data:
            return self._data[kind]
        key, missing, unset = KEYS[kind], self.missing[kind], self.unset[kind]
        if not self.env.get(key) and unset is not RAISE:
            data = copy.deepcopy(unset)
        elif self.read == "record":
            data = recordlib.load(self.env, kind, None if missing is RAISE else missing)[0]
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
            if missing is not RAISE and not os.path.exists(path):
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
