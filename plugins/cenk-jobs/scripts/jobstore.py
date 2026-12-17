"""The one module a script calls for the tracker and PIPELINE (a library). It alone knows the files' layout: the old
one, TRACKER ({companies} or {jobs}, unsplit or split) and PIPELINE; and the new one (read 0.74.0, written 0.77.0):
jobs.json and prep/<id>.json (newlayout.py). A folder is in the new layout when jobs.json exists (layout_of);
layout="old" reads the old files although it exists (the migration and the tests).

    import jobstore
    st = jobstore.open(env)               # reads nothing yet: each file is read once, at its first use
    for company, job in st.pairs():       # trackerlib.companies(tracker)
        prep = st.full(job).get("prep") or {}

open(env, layout=None, read="json", missing=None, unset=None)
  read     how a file is read: "json" (a missing file with no default ends in one line, exit 1: 0.83.0), "record"
           (recordlib.load: a missing file gives the
           default), "lenient" (a missing or unreadable file gives the default; views.py). Each reads a BOM, and a
           file that is no JSON ends in one line, exit 1 (0.81.0: before, a traceback, or lenient's default).
  missing  {"tracker": value, "pipeline": value}: what a missing file gives. Default: the tracker ends the read
           ("json": one line, exit 1; "lenient": FileNotFoundError raised; "record": {}), PIPELINE {}.
  unset    the same for a key the env file does not set. Default: the tracker exits ("TRACKER is not set in
           <env file>"), PIPELINE {}. RAISE in either map keeps the raise. Example: usage.py report passes
           unset={"pipeline": jobstore.RAISE}.

The store's form is what the scripts built themselves before it (old layout):
st.tracker(expanded=False, scope="live")  the TRACKER file as loaded; expanded: trackerlib.expand (every row with
                            its detail)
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
st.verdict(company)         a company's verdict (a form company, or a name): its "verdict" in the tracker; None on a
                            {jobs} tracker (0.85.0: the one reader; see the new layout's below)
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
                            file staged (written by the save, after its base check) and its summary row in place; an
                            unsplit row is changed in place by the caller
st.add(company, job)        a job at the end of its company's jobs, or of {jobs} (track.py add_job); an id found_fault
                            refuses ends with its line, nothing changed (0.80.1)
st.save(ids=(), data=None)  recordlib.save of the tracker (data: another tracker in its place: split's summary)
st.save_tracker(data, ids=())  save(trackerlib.collapse(data)), the detail files staged: an expanded tracker (sync)
st.save_pipeline(pipeline, ids)  recordlib.save of PIPELINE
st.save_with(others, ids=())  the tracker and others ([(kind, data, base, ids)]) as one recordlib.save_many (0.84.0);
                            returns the others' new fingerprints (questions.py, track.py signed-in)
st.files(kinds=(), job_id=None)  the paths of the kinds' files (recordlib.path) after the job's detail file, when
                            its row names one (the first row of that id; a details value no split wrote: none)

The new layout (NewStore) gives the same form: a {companies} tracker (employers in jobs.json's order) whose rows are
split-style summary rows (today's key names, the resolved title, "details": "prep/<id>.json" when a prep file
exists), and PIPELINE built from the rows' process. Its side of each read:
st.tracker(expanded, scope)  that form of the live rows (jobs.json); scope="all" (0.78.0): each archived job's row
                      after the live rows of its employer, every month file read once; expanded: each row joined
st.jobs(scope), st.pairs(scope)  flat_jobs and companies of that form
st.full(row)          trackerlib.join_job(row, its prep file, or its archive line's prep); a row without one as it is
st.prep(row)          the joined prep; {} without a prep file
st.has_prep(row)      bool(prep_hash)
st.title(row)         the job's own title (the stored row's own.title), else the row's
st.pipeline(scope)    the rows' entries (newlayout.entry_of); "all": the archived rows' too
st.known()            the live rows' dicts, then the archived jobs' from archive/index.tsv: no month file is read
st.archived()         the archived jobs' known() dicts alone (the index); [] on the old side
st.job(id)            the live flat row, else the archived one: the index names its month file, that one is read
st.find(id)           the live row; an archived job is taken back first, in memory (its month file by the index)
st.verdict(company)   the company's verdict in jobs.json's employers part; on a folder employer.py one-verdict merged
                      (st.one_verdict(): EMPLOYER_CHECKS' top "one_verdict", 0.85.0) a company that holds no "verdict"
                      gives the employer records' (check_view; None for one nobody checked). Example: Acme, merged, a
                      decision exclude in the records: st.verdict -> "exclude"
st.files(kinds, id)   the job's prep file, then jobs.json for tracker and pipeline, recordlib.path for the others
st.base()             jobs.json's fingerprint; layout "new", note_key "outcome", company_shape: jobs.json holds an
                      employers part (0.79.0; the twin of a {jobs} tracker has none: sync refuses it, as a {jobs} one)
Its writer (0.77.0) gives the callers what the old side gives them:
st.ready()            check_base of jobs.json
st.find(id)           as on the old side, from the form
st.full(row)          a writer's copy: the caller changes it and puts it back
st.put(row, job)      check_base (unless ready() checked); the job split as convert splits it: its prep file staged,
                      the row its new summary in place (newlayout.stage)
st.add(company, job)  a row at the end of that employer's jobs (a new employer last), staged as put stages it
st.save(ids)          newlayout.save: the base, the changed rows' schema check, each prep file whose content changed,
                      then jobs.json (one change-log line, apply/jobs.json); a row nobody changed is never rewritten
st.save_tracker(data) sync's write (0.79.0), one file, one base: each job of data placed (a new one added; one under
                      another employer moved there, its stored row to the end of the rows; a changed one put; a live
                      job data lacks stays; no other row moves); each company's own keys into the form; then save
Every write (0.79.0) also writes the form companies' own keys (every key but name, jobs, details) into jobs.json's
employers part where they differ: a new company last, the part's order kept, a company with no job kept. So
employer.py decide writes a company's verdict and decided there, as it writes them into an old tracker (on a merged
folder, 0.85.0: EMPLOYER_CHECKS alone, and a company one-verdict left loses its tracker keys).
st.found_fault(id, added)  the one line's reason a job that comes in may not join (newlayout.id_fault against every
                      id, the archived ones too, and added), "" for none; the old side checks its rows' and PIPELINE's
                      ids alike (0.80.1)
st.save_pipeline(pipeline, ids)  each changed entry into its row's process (an entry of no job: processes), then
                      jobs.json, the rows as stored
A job taken back (0.78.0; find, or put of an archived row of scope "all") is written by the next save, in the order
of design 15's 2.7 row 5: its prep file from the line, jobs.json with the row, the month file without the line, the
index. st.archive(today) is the sweep (newlayout.archive), st.unarchive(id) a take-back written; the old side's do
nothing. sweep(env, today, script) and reopen(env, id, script) are records.py archive and reopen.
st.save_with(others, ids)  save with other records (0.84.0): one lock over jobs.json and every other file from the first
                      base check to the release; every base and check (others' too: recordlib.checked), then the prep
                      files, jobs.json and others (recordlib.written), then the release. save is save_with((), ids).
A write that would replace a prep file whose bytes do not give its live row's prep_hash (a write cut between that file
and jobs.json, or a hand edit) is refused before any file (newlayout.cut_short): "REFUSED: apply/jobs.json: J7: its prep
file holds a change its row lacks ...", exit 1. st.keep(id) is records.py prep <id> keep: the row takes the file's hash.
st.set_folders({id: name}, base=None)  each job's fixed folder into its row's "folder" (0.87.0: move_folders.py, and
                      build_app_folders.py for a new job): one lock, every check first, then jobs.json, then the month
                      files of archived ones; never find or put (they would take an archived job back). The old side:
                      one line, exit 1. set_folders(env, folders, script, base) opens the writer for it.
"""
import collections
import copy
import errno
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402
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
KNOWN = ("id", "employer", "company", "title", "own_title", "url", "apply_url", "urls", "status", "applied", "grade",
         "reason", "reason_detail", "repeat_of", "search", "end_kind", "end_date", "last", "in_pipeline", "stage",
         "stage_date", "archived")


def same_name(one, two):
    """True when two company names are one, case and accents aside (jsenv.plain). 0.101.0: str.lower() made "STRASSE
    AG" and "Straße AG", or one name in NFC and NFD, two companies; 0.103.0: so did a name in Turkish capitals."""
    return jsenv.plain(one) == jsenv.plain(two)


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


OLD_ARCHIVE = "nothing to archive: the old layout keeps every job in the tracker"


def sweep(env, today, script, reindex=False, before_write=None, before_remove=None):
    """records.py archive (0.78.0): (exit code, the lines it prints) after the sweep (or, reindex, the index made
    again from the month files). Exit 1 when a job is live and archived with different rows (neither is changed).
    The old layout: OLD_ARCHIVE alone, nothing written."""
    if layout_of(env) != "new":
        return 0, [OLD_ARCHIVE]
    st = open(env, write=script)
    records = st._records()
    if reindex:
        # jobs.json read under the lock (0.81.0): its live ids as the index is made, not as they were before the wait.
        with recordlib.locked(env, jobs_path(env)):
            st = open(env, write=script)
            st.base()  # jobs.json read: a broken one ends here, before the index is written
            count, unread = nl.reindex(records, st._live_ids())
        out = [f"archive --reindex: {count} archived job(s) in {nl.ARCHIVE_DIR}/{nl.INDEX}"]
        if unread is not None:
            out.append(f"archive --reindex: the old {nl.ARCHIVE_DIR}/{nl.INDEX} was not this plugin's archive index: "
                       f"made again from the month files; {unread} of its old row(s) could not be read")
        return 0, out
    report = st.archive(today, before_write, before_remove)
    moved = report["moved"]
    by_month = collections.Counter(moved.values())
    out = [f"archive: {len(moved)} job(s) moved" + (f" ({', '.join(sorted(moved)[:20])})" if moved else "")
           + ("; " + ", ".join(f"{m} {n}" for m, n in sorted(by_month.items())) if moved else "")]
    for job_id, why in sorted(report["kept"].items()):
        out.append(f"archive: {job_id} kept live: {why}")
    if report["dropped"]:
        out.append(f"archive: {len(report['dropped'])} line(s) of live jobs dropped (jobs.json wins): "
                   + ", ".join(sorted(report["dropped"])))
    if report["removed"]:
        out.append(f"archive: {len(report['removed'])} prep file(s) of archived jobs removed, each line read back "
                   "equal: " + ", ".join(report["removed"]))
    if report["held"]:
        out.append(f"archive: {len(report['held'])} prep file(s) of archived jobs kept, their lines differ: "
                   + ", ".join(report["held"]) + " (records.py check)")
    if report.get("unremoved"):
        out.append(f"archive: {len(report['unremoved'])} prep file(s) of archived jobs could not be removed now "
                   "(another program may hold them): " + ", ".join(report["unremoved"])
                   + " (the next records.py archive removes them)")
    if report["orphans"]:
        out.append(f"archive: {len(report['orphans'])} prep file(s) no row or archive line names, kept: "
                   + ", ".join(report["orphans"]) + " (records.py check)")
    if report["twice"]:
        out.append(f"archive: {len(report['twice'])} id(s) on two archive lines: {', '.join(report['twice'])} -> kept "
                   "as they are: compare them by hand")
    out += [f"archive: {job_id}: its prep file written again from its archive line" for job_id in report["restored"]]
    if report["undated"]:
        ids = report["undated"]
        out.append(f"archive: {len(ids)} sent job(s) with an outcome and no date kept live: {', '.join(ids[:8])}"
                   + (f" and {len(ids) - 8} more" if len(ids) > 8 else ""))
    out += [nl.CONFLICT.format(job_id) for job_id in report["conflicts"]]
    out += [nl.HELD_PREP.format(job_id) for job_id in report["held_prep"]]
    return (1 if report["conflicts"] or report["held_prep"] else 0), out


def reopen(env, job_id, script):
    """records.py reopen <id> (0.78.0): an archived job back among the live ones. (exit code, line)."""
    if layout_of(env) != "new":
        return 0, OLD_ARCHIVE
    st = open(env, write=script)
    month = st.unarchive(job_id)
    if month == "live":
        return 0, f"{job_id} is live: nothing to reopen"
    if month is None:
        return 1, f"no job {job_id} in {nl.ARCHIVE_DIR}/{nl.INDEX}"
    return 0, f"reopened {job_id}: back among the live jobs (from {nl.month_rel(month)})"


NO_PREP = "this folder holds no prep files (the old layout keeps a job's prep in the tracker): nothing kept"


def keep_prep(env, job_id, script):
    """records.py prep <id> keep (0.84.0): (exit code, line) of NewStore.keep. The old layout: NO_PREP, exit 1."""
    if layout_of(env) != "new":
        return 1, NO_PREP
    return open(env, write=script).keep(job_id)


NO_FOLDERS = ("REFUSED: the old layout keeps no folder keys (a fixed folder is the new layout's: migrate_records.py "
              "first): nothing written")


def set_folders(env, folders, script, base=None):
    """st.set_folders (0.87.0) of a writer store opened here: {id: fixed folder name} into the rows. base: the
    fingerprint of jobs.json the caller read its rows at (build_app_folders.py: at its start, so another session's
    write since is STALE); default: as read here, under the lock."""
    return open(env, write=script).set_folders(folders, base)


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


def broken(env, path, problem):
    """The one line for a record file that is there and is no JSON object (empty, cut, not UTF-8, a list, null), as
    jobs.json's: recordlib.broken."""
    return recordlib.broken(env, path, problem)


def raw_of(env, path):
    """A record file's bytes; None when the path is no file (missing, a folder); one that is there and cannot be read
    (held by another program) ends in one line, exit 1 (0.81.0: a reader's default, so it read as a file with no
    rows). Example: "apply/targets.json cannot be read (PermissionError)". A PermissionError is tried again for about
    a second first: another session's replace holds the file a moment. A miss is recordlib's (0.88.0, one rule for
    every record read): while another process holds the file's lock, a write is under way, waited for and read again
    (a replace on Google Drive for desktop leaves a moment with no file)."""
    if os.path.isdir(path):
        return None
    try:
        return recordlib._read(path)
    except OSError as problem:
        raise SystemExit(f"{recordlib.shown(env, path)} cannot be read ({type(problem).__name__})")


def no_file(path):
    """The fault of a read with no default of a path that is no file (0.81.0: an open made it, and a file that came
    meanwhile was read as no fault)."""
    if os.path.isdir(path):
        return IsADirectoryError(errno.EISDIR, "Is a directory", path)
    return FileNotFoundError(errno.ENOENT, "No such file or directory", path)


def parsed(env, path, raw):
    """A record file's bytes as JSON, a BOM read away (0.81.0: "json" and "lenient" read none before); one line, exit 1,
    for one that is no JSON."""
    try:
        return recordlib.parse_object(raw)
    except ValueError as problem:
        raise SystemExit(broken(env, path, problem))


def two_rows(job_id, hits, title):
    """find's line for an id on two rows."""
    return (f"job {job_id} is on {len(hits)} rows ("
            + "; ".join(f"{c.get('name', '') or j.get('company', '')}: {title(j)[:40]}" for c, j in hits)
            + "): an id names one job; give one of them a new id in the tracker before changing it")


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
            try:
                data, self._base[kind] = recordlib.load(self.env, kind, None if missing is RAISE else missing)
            except ValueError as problem:
                raise SystemExit(broken(self.env, recordlib.path(self.env, kind), problem))
        elif self.read == "lenient":
            path = self.env.path(key)
            # 0.81.0: the default only for no file; one there that cannot be read or is no JSON is one line.
            raw = raw_of(self.env, path)
            if raw is None:
                if missing is RAISE:  # no default named: the fault itself, as the docstring says
                    raise no_file(path)
                data = copy.deepcopy(missing)
            else:
                data = parsed(self.env, path, raw)
        else:
            path = self.env.path(key)
            # A path that names a folder gives the default (0.71.0), as the export, the folders' build, the cheat sheet,
            # sessions.py and track.py regrade read PIPELINE before the store. A file missing this moment is raw_of's
            # to tell (0.88.0: a write under way on a cloud drive), never an isfile before it.
            raw = None if os.path.isdir(path) else raw_of(self.env, path)
            if raw is None and missing is not RAISE:
                data = copy.deepcopy(missing)
            else:
                if raw is None:  # no file and no default: one line, exit 1 (0.83.0: a FileNotFoundError traceback)
                    raise SystemExit(f"{recordlib.shown(self.env, path)} "
                                     f"{'is a folder' if os.path.isdir(path) else 'does not exist'}: {key} in "
                                     f"{os.path.basename(self.env.file)} names no record file")
                data = parsed(self.env, path, raw)
        if kind == "tracker" and isinstance(data, dict):
            # Its rows' list of another shape (a number, true) ends here, in the store's line (0.83.0: a TypeError in
            # every reader of the rows); a tracker with neither key is as before.
            # A key that is there holds a list: null too is refused (a TypeError in st.jobs(), st.pairs() and
            # trackerlib's readers); a key that is not there is as before.
            odd = next((f"its {k} is {recordlib.type_name(data[k])}" for k in ("jobs", "companies")
                        if k in data and not isinstance(data[k], list)), None)
            odd = odd or next((f"the jobs of company {n} are {recordlib.type_name(c['jobs'])}"
                               for n, c in enumerate(data.get("companies") or [], 1)
                               if isinstance(c, dict) and "jobs" in c and not isinstance(c["jobs"], list)), None)
            if odd:
                raise SystemExit(broken(self.env, recordlib.path(self.env, "tracker"),
                                        recordlib.NotObject(f"{odd}, not a list")))
        self._data[kind] = data
        return data

    def tracker(self, expanded=False, scope="live"):
        _scope(scope)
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
        return self._known(self.pairs("all"), self.jobs("all"), self.pipeline("all"))

    def _known(self, pairs, flat, pipeline):
        out = []
        for (company, own), row in zip(pairs, flat):
            kind, date = trackerlib.ended(row, pipeline)
            entry = trackerlib.pipeline_entry(pipeline, row.get("id")) if isinstance(pipeline, dict) else {}
            entry = entry if isinstance(entry, dict) else {}
            history = row.get("history") or []
            last = history[-1] if history and isinstance(history[-1], dict) else {}
            out.append({"id": row.get("id"), "employer": company.get("name", ""), "company": row.get("company", ""),
                        "title": row.get("title", ""), "own_title": self.title(own), "url": row.get("url", ""),
                        "apply_url": row.get("apply_url", ""), "urls": trackerlib.job_urls(row),
                        "status": row.get("status", ""), "applied": row.get("applied", ""),
                        "grade": row.get("grade", ""), "reason": row.get("reason", ""),
                        "reason_detail": row.get("reason_detail", ""), "repeat_of": row.get("repeat_of", ""),
                        "search": row.get("search", ""), "end_kind": kind, "end_date": date,
                        "last": str(last.get("date") or "")[:10], "in_pipeline": row.get("id") in pipeline,
                        "stage": str(entry.get("stage") or ""), "stage_date": str(entry.get("date") or "")[:10],
                        "archived": False})
        return out

    def verdict(self, company):
        """A company's verdict (0.85.0: the one reader of it). company: a form company, or a name (the first company of
        that name; None for none, and on a {jobs} tracker). A company that holds "verdict" gives it, as the tracker
        always did; on a folder employer.py one-verdict merged (one_verdict) a company that holds none gives the
        employer records' (check_view's verdict; None for an employer nobody checked, as an unscreened company
        gave)."""
        if not isinstance(company, dict):
            tracker = self._load("tracker")
            if not trackerlib.is_company_shape(tracker):
                return None
            company = next((c for c in tracker["companies"] if c.get("name") == company), None)
            if company is None:
                return None
        if "verdict" in company or not self.one_verdict():
            return company.get("verdict")
        return self._records_verdict(company.get("name", ""))

    def one_verdict(self):
        """Whether employer.py one-verdict merged this folder's verdicts: never on the old layout."""
        return False

    def _records_verdict(self, name):
        """check_view's verdict for a name, None when nobody checked it (records_view)."""
        view = self.records_view(name)
        return None if view is None or view["never_checked"] else view["verdict"]

    def records_view(self, name):
        """employerlib.check_view of a name (None when EMPLOYER_CHECKS is not set); each name once while the records
        stay as they are (a write changes their signature: read again), the shared list and the summary read once
        for every name (0.85.0: track.py summary of 400 merged companies took 3 s more without it)."""
        import employerlib as el
        if not self.env.get("EMPLOYER_CHECKS"):
            return None
        sig = el.records_signature(self.env)
        if getattr(self, "_views", {}).get("sig") != sig:
            self._views = {"sig": sig, "rules": el.rules(self.env), "files": None, "names": {}}
        views = self._views
        if name not in views["names"]:
            with el.files_once(self.env, *(views["files"] or ())) as files:
                views["files"] = files
                views["names"][name] = el.check_view(self.env, name, views["rules"],
                                                     employers=files[1].get("employers", {}))
        return views["names"][name]

    def archived(self):
        """The known() dicts of the archived jobs (the new layout's index alone); none on the old layout."""
        return []

    def archive(self, today, before_write=None, before_remove=None):
        """The old layout keeps every job in the tracker: nothing is archived (None)."""
        return None

    def unarchive(self, job_id):
        return None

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
        # A row with no id matches none (0.81.0: a KeyError on every write).
        hits = [(company, job) for company, job in self.pairs("all") if job.get("id") == job_id]
        if len(hits) > 1:
            sys.exit(two_rows(job_id, hits, self.title))
        if hits:
            return hits[0]
        sys.exit(f"no job {job_id} in {self._where()}")

    def _where(self):
        """The file a job's row is in, for a message."""
        return self.env.path("TRACKER")

    def put(self, row, job):
        if not self._ready:
            recordlib.check_base(self.env, "tracker", self.base())  # before a split row's detail file is written
        # 0.101.0: a split row's detail file is staged, written by the save under the tracker's lock after its base
        # check (_saved), so a save that ends STALE or REFUSED leaves no detail file changed.
        trackerlib.collapse_row(self.env.path("TRACKER"), row, job, self.company_shape, defer=True)

    def add(self, company, job):
        fault = self.found_fault(job.get("id"))  # 0.80.1: the new layout's rule; nothing is changed
        if fault:
            sys.exit(fault)
        data = self._load("tracker")
        if not trackerlib.is_company_shape(data):
            # A tracker not made yet reads as {} ("record"): the first job makes it flat (0.101.0: a KeyError).
            data.setdefault("jobs", []).append(dict(job, company=company))
            return
        home = next((c for c in data["companies"] if same_name(c.get("name", ""), company)), None)
        if home is None:
            home = {"name": company, "jobs": []}
            data["companies"].append(home)
        home.setdefault("jobs", []).append(job)

    def save(self, ids=(), data=None):
        self._writer()
        base = self.base()
        if data is not None:
            self._data["tracker"] = data
        self._base["tracker"] = self._saved([("tracker", self._data["tracker"], base, ids)])[0]
        self._ready = False

    def save_tracker(self, data, ids=()):
        self.save(ids, trackerlib.collapse(data, self.env.path("TRACKER"), defer=True))

    def _saved(self, writes):
        """recordlib.save_many with the staged detail files (put, save_tracker) written between the check and the
        records' write, under the same locks (0.101.0; before, they were written before the base check, unlocked)."""
        with recordlib.locked(self.env, *(recordlib.path(self.env, kind) for kind, *_ in writes)):
            plans = recordlib.checked(self.env, writes)
            return recordlib.written(self.env, plans, self.script, before=trackerlib.flush_details())

    def _ids(self):
        """Every row's id and every PIPELINE entry's key but its "_" ones (an entry of no job is a processes item
        after the migration). A PIPELINE that cannot be read adds none and is not read again in this run: its own
        readers name the fault, add and sync never read it before 0.80.1."""
        pipeline = {}
        if not getattr(self, "_pipeline_unread", False):
            try:
                pipeline = self.pipeline()
            except UNREADABLE:
                self._pipeline_unread = True
        keys = [k for k in pipeline if not str(k).startswith("_")] if isinstance(pipeline, dict) else []
        return [j.get("id") for _, j in self.pairs("all")] + keys

    def found_fault(self, job_id, added=()):
        """The one line's reason why a job that comes in (sync's found job, add's) may not join the records, "" for
        none (0.80.1, one rule on both layouts): newlayout.id_fault against every id the store holds (the old side:
        the tracker's rows and PIPELINE's entries; the new side: the live, the processes and the archived ids) and
        those added in this run, so the migration takes every id the tracker takes (a PIPELINE that cannot be read
        aside)."""
        return nl.id_fault(job_id, self._ids() + list(added))

    def save_pipeline(self, pipeline, ids):
        self._writer()
        base = self.base("pipeline")
        self._data["pipeline"] = pipeline
        self._base["pipeline"] = recordlib.save(self.env, "pipeline", pipeline, base, self.script, ids)

    def save_with(self, others, ids=()):
        """The tracker and other records as one write (0.84.0): recordlib.save_many of the tracker, then others
        ([(kind, data, base, ids)]); returns their new fingerprints, in order."""
        self._writer()
        done = self._saved([("tracker", self._load("tracker"), self.base(), ids)] + list(others))
        self._base["tracker"], self._ready = done[0], False
        return done[1:]

    def set_folders(self, folders, base=None, today=None):
        """The old layout keeps no folder keys (0.87.0: a fixed folder is the new layout's): one line, exit 1."""
        sys.exit(NO_FOLDERS)

    def files(self, kinds=(), job_id=None):
        out = []
        if job_id is not None:
            # The first row of the id, as Store.job and views take it (0.81.0: the last before).
            row = next((job for job in self.jobs("all") if job.get("id") == job_id), None)
            try:
                out.append(trackerlib.detail_file(self.env.path("TRACKER"), row) if row and row.get(DETAILS) else "")
            except SystemExit:  # a details value no split wrote: the command refuses it
                pass
        out += [recordlib.path(self.env, kind) for kind in kinds]
        return [f for f in out if f]


RowShape = nl.RowShape
TWICE = ("job {} is on two rows of the tracker sync writes: an id names one job; jobs.json and the prep files are not "
         "written (EMPLOYER_CHECKS may be)")
NO_PART = ("{}: no employers part, so it holds no company's own keys ({}): this write would drop them; nothing written")
OWN = ("name", "jobs", DETAILS)  # a company's keys that are not its own facts (the employers part holds the rest)


class NewStore(Store):
    """The new layout (0.74.0): jobs.json and prep/<id>.json (newlayout.py). The form is the old side's {companies}
    shape with split-style rows, so a reader that handles a split tracker handles it. "live" is jobs.json's rows,
    "all" adds the archive's (0.78.0). The writer (0.77.0) gives the callers what the old side gives them: put
    stages the prep file and makes the row its new summary in place; save writes the changed prep files, then
    jobs.json (newlayout.save)."""
    layout = "new"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preps = {}  # job id -> its prep file, each read once
        self._rows = None
        self._staged = {}  # job id -> (own, prep content or None): the rows put since the last write
        self._entries = None  # the PIPELINE form as last read or written (a tracker write keeps it)
        # The archive (0.78.0): its index and its month files, each read once, at the first read that needs it.
        self._index = None  # the index rows
        self._months = set()  # the month files read
        self._arch = {}  # job id -> Line(employer, form row, stored row, month, line) of an archived job read
        self._arch_rows = set()  # id() of the archived jobs' form rows: st.full of one gives its job exactly
        self._taken = {}  # job id -> month: archived jobs taken back into the live rows since the last write
        self._keep = set()  # taken jobs written even when unchanged (unarchive)
        self._twice = {}  # job id -> its files: an id on two archive lines (index), never taken back
        self._top = {}  # top keys the next write sets (0.85.0: one_verdict)

    def _records(self):
        return os.path.dirname(jobs_path(self.env))

    # --- the archive (0.78.0) ---------------------------------------------------------------------------------------
    def _live_ids(self):
        self._load("tracker")
        return self._data["jobs"].get("jobs") or {}

    def index(self):
        """The index rows of the archived jobs that are not live (jobs.json wins over a line a cut left), each id once
        (the first in the month files' order). No index while archive/ holds a month file ends with one line
        (nl.MISSING_INDEX: one listdir, no month file opened)."""
        if self._index is None:
            records = self._records()
            if not os.path.isfile(nl.index_path(records)) and nl.months(records):
                raise SystemExit(nl.MISSING_INDEX)
            files, self._index = {}, []
            for row in nl.read_index(records):
                if row["id"] not in files:
                    self._index.append(row)
                files.setdefault(row["id"], []).append(row["file"])
            self._twice = {i: f for i, f in files.items() if len(f) > 1}
        live = self._live_ids()
        return [r for r in self._index if r["id"] not in live]

    def _month(self, month, named=False):
        """Read one month file, once; its lines' jobs join the archived rows (a job live in jobs.json is left out; an id
        on two lines: the first). named: the index names it, so a missing file ends with one line."""
        if month in self._months:
            return
        records = self._records()
        if named and not os.path.isfile(nl.month_path(records, month)):
            raise SystemExit(f"{nl.month_rel(month)}, named by {nl.ARCHIVE_DIR}/{nl.INDEX}, does not exist: put it "
                             "back from its last good copy")
        lines = nl.read_month(records, month)
        self._months.add(month)
        live = self._live_ids()
        for line in lines:
            job_id = line["id"]
            if job_id in live or job_id in self._arch:
                continue
            form = nl.to_form(job_id, line["row"])
            self._arch[job_id] = (form.employer, form.row, line["row"], month, line)
            self._arch_rows.add(id(form.row))
            self._preps.setdefault(job_id, line.get("prep") or {})
        # The archive's own order (the months, then each file's lines), whichever file was read first.
        self._arch = dict(sorted(self._arch.items(), key=lambda kv: kv[1][3]))

    def _all(self):
        """Every month file, once: those there and those the index names (no index: those there, 0.78.0)."""
        try:
            named = {nl.month_of_file(r["file"]) for r in self.index()}
        except SystemExit as problem:
            if problem.code != nl.MISSING_INDEX:
                raise
            named = set()
        for month in sorted(set(nl.months(self._records())) | named):
            self._month(month, month in named)

    def _archived(self, job_id):
        """The archived job's line (reading its month file, by the index), or None."""
        if job_id not in self._arch and job_id not in self._live_ids():
            row = next((r for r in self.index() if r["id"] == job_id), None)
            if row is not None:
                self._month(nl.month_of_file(row["file"]), True)
        return self._arch.get(job_id) if job_id not in self._live_ids() else None

    def _form_all(self):
        """The form with every archived job's row after the live rows of its employer (a new employer last)."""
        form = self._load("tracker")
        self._all()
        out = {k: v for k, v in form.items() if k != "companies"}
        companies, by_name = [], {}
        for company in form.get("companies") or []:
            copied = dict(company, jobs=list(company.get("jobs") or []))
            companies.append(copied)
            by_name.setdefault(company.get("name", ""), copied)
        live = self._live_ids()
        for job_id, (employer, row, _, _, _) in self._arch.items():
            if job_id in live:
                continue
            if employer not in by_name:
                by_name[employer] = {"name": employer, "jobs": []}
                companies.append(by_name[employer])
            by_name[employer]["jobs"].append(row)
        out["companies"] = companies
        return out

    def _take(self, job_id):
        """An archived job back among the live rows, in memory (design 2.6): its stored row into jobs.json's data, its
        form row at the end of its employer's rows, its entry into the PIPELINE form, its prep from the line. The
        next write writes it (2.7 row 5) unless the command left it unchanged (_settle); a command that writes
        nothing leaves the files as they are. The job its process_of names comes back with it (a guard: a sweep
        never archives a pair). An id on two archive lines is refused in one line, nothing taken back. (company,
        row), or None when no archive line holds it."""
        line = self._archived(job_id)
        if line is None:
            return None
        if job_id in self._twice:
            sys.exit(f"{job_id} is on two archive lines ({', '.join(self._twice[job_id])}): compare them by hand, "
                     "remove one, then records.py archive --reindex; nothing taken back")
        employer, row, stored, month, _ = line
        self._data["jobs"].setdefault("jobs", {})[job_id] = copy.deepcopy(stored)
        form = self._data["tracker"]
        home = next((c for c in form["companies"] if c.get("name", "") == employer), None)
        if home is None:
            home = {"name": employer, "jobs": []}
            form["companies"].append(home)
        home.setdefault("jobs", []).append(row)
        if self._rows is not None:
            self._rows.add(id(row))
        self._snap[job_id] = copy.deepcopy(row)
        entry = nl.entry_of(stored)
        if entry is not None:
            self._data["pipeline"][job_id] = entry
            self._entries[job_id] = copy.deepcopy(entry)
        self._taken[job_id] = month
        if stored.get("process_of"):
            self._take(stored["process_of"])
        return home, row

    def _settle(self, entries):
        """Before a write (0.78.0): a taken job that the command left unchanged (not put, or put with what it held:
        its own values and prep content; its form row and entry equal their snapshots) goes back out of the live
        data and the form: it stays archived and nothing of it is written (a set --file line equal to its saved
        state, a step set to the value it had, an answer it already held). unarchive keeps it (_keep). A process_of
        pair stays together. Returns the ids put back out."""
        keep = set(self._keep)
        for job_id in self._taken:
            row = next((r for _, r in self.pairs() if r.get("id") == job_id), None)
            line = self._arch.get(job_id)
            same_put = job_id not in self._staged or (line is not None and self._staged[job_id] == (
                line[2].get("own") or {}, line[4].get("prep")))
            if not same_put or row is None or row != self._snap.get(job_id) \
                    or entries.get(job_id) != self._entries.get(job_id):
                keep.add(job_id)
        rows = self._data["jobs"].get("jobs") or {}
        while True:  # a pair stays together: the job a kept one's process_of names, and one naming a kept one
            more = {i for i in self._taken if i not in keep and (rows.get(i, {}).get("process_of") in keep or any(
                rows.get(k, {}).get("process_of") == i for k in keep))}
            if not more:
                break
            keep |= more
        out = [i for i in self._taken if i not in keep]
        for job_id in out:
            (self._data["jobs"].get("jobs") or {}).pop(job_id, None)
            for company in self._data["tracker"]["companies"]:
                company["jobs"] = [r for r in company.get("jobs") or [] if r.get("id") != job_id]
            entries.pop(job_id, None)
            self._data["pipeline"].pop(job_id, None)
            self._entries.pop(job_id, None)
            self._snap.pop(job_id, None)
            self._staged.pop(job_id, None)
            del self._taken[job_id]
        return set(out)

    def _release(self):
        """After jobs.json holds the taken jobs: their lines out of their month files, then out of the index. A fault
        there (a bad line, a file another session moved or holds) is one stderr line, and the command ends as it
        would: the jobs are live, and the next records.py archive drops each line its live row continues and names
        the others. A line that holds a prep stays while the job's prep file does not give its row's hash."""
        if self._taken:
            rows = self._data["jobs"].get("jobs") or {}
            try:
                # Under the lock of the write itself (save): only the ids still live in jobs.json on disk are released
                # (0.81.0: a sweep between the write and the release archived a job again, and the release then
                # removed that new line too: the job was in no file).
                with recordlib.locked(self.env, jobs_path(self.env)):
                    held = nl.read_jobs(jobs_path(self.env), recordlib.shown(self.env, jobs_path(self.env)))[0]
                    on_disk = held.get("jobs") or {}
                    taken = {i: (m, self._arch[i][4], rows.get(i) or {}) for i, m in self._taken.items()
                             if i in self._arch and i in on_disk}
                    stay = nl.release(self._records(), taken)
                if stay:
                    sys.stderr.write(f"archive: {', '.join(stay)} live again; their archive lines are kept: their prep "
                                     "files do not give their rows' prep_hash (records.py check)\n")
            except (SystemExit, OSError) as problem:
                if isinstance(problem, SystemExit) and not isinstance(problem.code, str) \
                        and problem.code != recordlib.STALE_EXIT:
                    raise
                why = problem.code if isinstance(problem, SystemExit) and isinstance(problem.code, str) else \
                    "STALE" if isinstance(problem, SystemExit) else type(problem).__name__
                sys.stderr.write(f"archive: {', '.join(sorted(self._taken))} live again; their archive lines could not "
                                 f"be removed ({why}): the next records.py archive drops each line its live row "
                                 "continues and names the others\n")
            for job_id in self._taken:
                self._arch.pop(job_id, None)
            self._taken, self._index, self._keep = {}, None, set()

    def archive(self, today, before_write=None, before_remove=None):
        """The sweep (newlayout.archive); the store is not read again after it."""
        self._writer()
        with recordlib.locked(self.env, jobs_path(self.env)):  # one writer at a time; jobs.json read under it (0.81.0)
            self._load("tracker")
            return nl.archive(self.env, self._data["jobs"], self.base(), self._records(), today, self.script,
                              before_write, before_remove)

    def unarchive(self, job_id):
        """An archived job back among the live ones, written (also unchanged): its month, "live" for a live job, None
        for none."""
        self._writer()
        if job_id in self._live_ids():
            return "live"
        taken = self._take(job_id)
        if taken is None:
            return None
        month = self._taken[job_id]
        self._keep = set(self._taken)
        self.save([job_id])
        return month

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
        live = (self._data["jobs"].get("jobs") or {}).get(job_id)
        if live is None and job_id in self._arch:
            return self._arch[job_id][2]
        return live or {}

    def _own(self, job_id):
        """The job's own differing values: a staged row's (put since the last write), else the stored row's."""
        return self._staged[job_id][0] if job_id in self._staged else self._stored(job_id).get("own")

    def _prep_file(self, job_id):
        if job_id in self._staged:  # put since the last write: its prep file as it will be written
            return self._staged[job_id][1] or {}
        if job_id not in self._preps:
            self._preps[job_id] = nl.read_prep(self._records(), job_id)
        return self._preps[job_id]

    def tracker(self, expanded=False, scope="live"):
        _scope(scope)
        form = self._load("tracker") if scope == "live" else self._form_all()
        if not expanded:
            return form
        # A writer's copy too (0.79.0, track.py sync): every row joined, each company's keys as stored.
        out = {k: copy.deepcopy(v) for k, v in form.items() if k != "companies"}
        out["companies"] = [dict({k: copy.deepcopy(v) for k, v in c.items() if k != "jobs"},
                                 jobs=[copy.deepcopy(self._join(j, False)) for j in c.get("jobs") or []])
                            for c in form.get("companies") or []]
        return out

    def jobs(self, scope="live"):
        return trackerlib.flat_jobs(self.tracker(scope=scope))

    def pairs(self, scope="live"):
        return trackerlib.companies(self.tracker(scope=scope))

    def pipeline(self, scope="live"):
        _scope(scope)
        live = self._load("pipeline")
        if scope == "live":
            return live
        self._all()
        out = dict(live)
        for job_id, (_, _, stored, _, _) in self._arch.items():
            entry = nl.entry_of(stored)
            if entry is not None and job_id not in self._live_ids():
                out.setdefault(job_id, entry)
        return out

    def full(self, row):
        # A row of the form (pairs, tracker) gives the job exactly. Any other row of the job (a flat row of jobs())
        # keeps its resolved title, apply_url, platform and needs, as expand_row gives an unsplit tracker's flat row
        # back; tracker(expanded=True) joins its copies as the form's rows.
        if self._rows is None:
            self._rows = {id(j) for _, j in self.pairs()}  # the form's row objects, which live as long as the store
        return self._join(row, id(row) not in self._rows and id(row) not in self._arch_rows)

    def job(self, job_id):
        """The live flat row, else the archived one (the index names its month file: that one file is read)."""
        row = next((j for j in self.jobs() if j.get("id") == job_id), None)
        if row is not None:
            return row
        line = self._archived(job_id)
        if line is None:
            return None
        return trackerlib.flat_jobs({"companies": [{"name": line[0], "jobs": [line[1]]}]})[0]

    def known(self):
        """The live rows' dicts (from jobs.json), then the archived jobs' from the index: no month file is read."""
        return self._known(self.pairs(), self.jobs(), self.pipeline()) + self.archived()

    def archived(self):
        return [dict({k: r.get(k, "") for k in KNOWN}, urls=list(r["urls"]), in_pipeline=bool(r["in_pipeline"]),
                     archived=True) for r in self.index()]

    def find(self, job_id):
        """The one live row with this id; an archived job is taken back first (in memory: the next write writes it)."""
        hits = [(company, job) for company, job in self.pairs() if job.get("id") == job_id]
        if len(hits) > 1:
            sys.exit(two_rows(job_id, hits, self.title))
        if hits:
            return hits[0]
        taken = self._take(job_id)
        if taken is not None:
            return taken
        sys.exit(f"no job {job_id} in {self._where()}")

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

    def _ids(self, but=None, archived=True):
        """Every job's id (archived: the archived ones too, from the index) and every processes item's, but the row
        object but."""
        return [j.get("id") for _, j in self.pairs() if j is not but] \
            + list(self._data["jobs"].get("processes") or {}) + ([r["id"] for r in self.index()] if archived else [])

    def _stage(self, row, job):
        """The job split as convert splits it: its prep file staged, the row its new summary in place. A job whose
        prep file it would write must have an id that is a safe file name, equal to no other id ignoring case."""
        job_id = row.get("id") or job.get("id")
        new_row, own, content = nl.stage(job_id, job, self._snap.get(job_id) if row else None)
        if content is not None:
            # A row already live is checked against the live and processes ids alone (0.78.0): the archived ids
            # matter for an add, so a write on a live job goes on while the index cannot be read.
            others = self._ids(but=row, archived=job_id not in self._live_ids() or not row)
            fault = nl.id_fault(job_id, others)
            if fault:
                sys.exit(fault)
        self._staged[new_row["id"]] = (own, content)
        row.clear()
        row.update(new_row)

    def put(self, row, job):
        if not self._ready:
            recordlib.check_base(self.env, "jobs", self.base())  # before any prep file is written
        held = self._arch.get(row.get("id"))
        if held is not None and held[1] is row and row.get("id") not in self._live_ids():
            self._take(row["id"])  # an archived row of tracker(scope="all"): back among the live ones first
        self._stage(row, job)

    def add(self, company, job, exact=False):
        """exact (save_tracker, 0.79.0): the company of exactly that name, which save_tracker made; else the first
        whose name is that ignoring case and Unicode form (same_name), as track.py add finds it."""
        form = self._load("tracker")
        if job.get("id") in {r["id"] for r in self.index()}:  # an archived job's id (its twin: id_fault's)
            sys.exit(f"job id {job.get('id')} is an archived job's: records.py reopen {job.get('id')} brings it back; "
                     "this job is not written")
        fault = nl.id_fault(job.get("id"), self._ids())  # before the row joins the form: nothing is changed
        if fault:
            sys.exit(fault)
        same = (lambda name: name == company) if exact else (lambda name: same_name(name, company))
        home = next((c for c in form["companies"] if same(c.get("name", ""))), None)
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

    def _employers_part(self):
        """jobs.json's data with its employers part as the form's companies hold their own keys (0.79.0): a company's
        keys where they differ, a new company last (one with keys or rows), the part's order kept, a company the form
        lacks kept. A file with no employers part (a {jobs} home's twin) gets none."""
        data = self._data["jobs"]
        if "employers" not in data:
            keyed = [c.get("name", "") for c in self._data["tracker"].get("companies") or []
                     if any(k not in OWN for k in c)]
            if keyed:  # never dropped in silence (0.79.0)
                sys.exit(NO_PART.format(recordlib.shown(self.env, jobs_path(self.env)), ", ".join(keyed[:5])))
            return data
        part = dict(data["employers"])
        for company in self._data["tracker"].get("companies") or []:
            name = company.get("name", "")
            keys = {k: v for k, v in company.items() if k not in OWN}
            if part.get(name) != keys and (name in part or keys or company.get("jobs")):
                part[name] = copy.deepcopy(keys)
        out = data if part == data["employers"] else dict(data, employers=part)
        if any(out.get(k) != v for k, v in self._top.items()):  # 0.85.0: one_verdict, by mark_one_verdict
            out = dict(out, **self._top)
        return out

    def _write(self, pairs, entries, ids, others=()):
        """(jobs.json's new data, the new fingerprints: jobs.json's, then others') of one write (newlayout.save),
        under the lock its caller holds. Every refusal comes before the first file."""
        try:  # a PIPELINE entry, a form key or a stored part with no place: named, nothing written
            new, preps = nl.updated(self._employers_part(), pairs, entries, self._staged, self._records(), self._snap,
                                    self._entries)
            # A job taken back (0.78.0): its prep file from its archive line, before jobs.json (2.7 row 5); a put
            # since gave its own (staged) or took it away.
            for job_id in self._taken:
                content = self._arch[job_id][4].get("prep") if job_id in self._arch else None
                if job_id not in preps and job_id not in self._staged and content is not None \
                        and (new.get("jobs") or {}).get(job_id, {}).get("prep_hash"):
                    path, raw, _, note = nl.prep_bytes(self._records(), job_id, content)
                    preps[job_id] = (path, raw, note)
            # Each job taken back is compared with its archive line's row (0.81.1): an older fault there is no fault
            # of this write, as for a live row; the parts the command changed are checked.
            was = {i: self._arch[i][2] for i in self._taken if i in self._arch}
            # The files the release will write (its months, the index), encoded before jobs.json (0.81.1): a lone
            # surrogate there is one line, nothing written. A prep file this write makes counts as on disk.
            rows = new.get("jobs") or {}

            def gives(job_id, want):
                if job_id in preps and preps[job_id][1] is not None:
                    return nl.digest(preps[job_id][1]) == want
                return nl.file_gives(self._records(), job_id, want)
            nl.release_check(self._records(), {i: (m, self._arch[i][4], rows.get(i) or {})
                                               for i, m in self._taken.items() if i in self._arch}, gives)
            # A cut write (0.84.0) is looked for on the live rows as read; a job taken back is not one of them: its
            # prep file comes from its archive line (records.py check names a take-back cut short).
            held = {i: r for i, r in (self._data["jobs"].get("jobs") or {}).items() if i not in self._taken}
            away = [i for i, (_, content) in self._staged.items() if content is None]  # its prep taken away
            # A job taken back whose prep file the sweep kept, its content not the archive line's (0.101.0: replaced
            # in silence): refused, as cut_short refuses it for a live row.
            lines = {i: self._arch[i][2] for i in self._taken if i in self._arch}
            touched = {i: p for i, (p, raw, _) in preps.items() if raw is not None and i in lines}
            touched.update({i: nl.prep_path(self._records(), i) for i in away if i in lines and i not in touched})
            differ = nl.cut_short(touched, lines)
            if differ:
                raise nl.Refused(nl.kept_line(differ))
            done = nl.save(self.env, self.base(), self._data["jobs"], new, preps, self.script, ids, was, others, held,
                           away)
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
        self._top = {}
        if rows:
            self._snap = {j["id"]: copy.deepcopy(j) for _, j in self.pairs()}
        self._staged, self._ready = {}, False

    def save(self, ids=(), data=None):
        if data is not None:
            raise ValueError("save(data=...): split's summary tracker is the old layout's")
        self.save_with((), ids)

    def save_with(self, others, ids=()):
        """This store's change and other records as one write (0.84.0; save is it with none): under the lock of
        jobs.json and every other file, from the first base check to the release, newlayout.save (every base and check,
        then the prep files, jobs.json and others) and the release of the jobs taken back. others: [(kind, data, base,
        ids)]; returns their new fingerprints, in order."""
        self._writer()
        self._load("tracker")
        self._loose()
        settled = self._settle(self._entries)
        ids = [i for i in ids if i not in settled]  # a job put back out is named by no change-log line
        pairs = [(company.get("name", ""), row) for company, row in self.pairs()]
        # One lock over the write and the release of the jobs it took back (0.81.0): no sweep comes between them.
        with recordlib.locked(self.env, jobs_path(self.env), *(recordlib.path(self.env, k) for k, *_ in others)):
            new, done = self._write(pairs, self._entries, ids, others)
            self._base["jobs"] = done[0]
            self._commit(new, self._entries)
            self._release()
        return done[1:]

    def save_tracker(self, data, ids=()):
        """sync's write (0.79.0): an expanded tracker (tracker(expanded=True) with the run's changes) as one write of
        jobs.json, one base. Its jobs placed (_place), then each company's own keys into the form (a new company
        last; a form company data lacks stays), then save: _loose, _settle, _write (the employers part where it
        differs), _commit, _release. Every refusal (STALE, REFUSED, an id fault) comes before the first file."""
        self._writer()
        form = self._load("tracker")
        if not self._ready:
            recordlib.check_base(self.env, "jobs", self.base())  # before a put stages anything
        # Each company of data has its home of exactly its name first, in data's order (a new one last, as today's
        # tracker appends it): a job is placed there, never under a name that differs only in case.
        by_name = {c.get("name", ""): c for c in form["companies"]}
        for company in data.get("companies") or []:
            name = company.get("name", "")
            if name not in by_name:
                by_name[name] = {"name": name, "jobs": []}
                form["companies"].append(by_name[name])
        self._place(data)
        for company in data.get("companies") or []:
            name = company.get("name", "")
            home = by_name[name]
            keys = {k: v for k, v in company.items() if k not in OWN}
            if {k: v for k, v in home.items() if k not in OWN} != keys:
                for k in [k for k in home if k not in OWN]:
                    del home[k]
                home.update(copy.deepcopy(keys))
        self.save(ids)

    def _place(self, data):
        """Each job of data into the form: a new one added (at the end of its employer's rows), one under another
        employer moved there (its stored row to the end of jobs.json's rows, so it reads last under its new employer),
        a changed one put. No other row moves; a live job data lacks stays. One id on two rows of data ends with one
        line, nothing written (it cannot come from jobs.json, which holds one row an id)."""
        form = self._load("tracker")
        rows = {r.get("id"): (c, r) for c, r in self.pairs()}
        seen = set()
        for company in data.get("companies") or []:
            name = company.get("name", "")
            for job in company.get("jobs") or []:
                job_id = job.get("id")
                if job_id in seen:
                    sys.exit(TWICE.format(job_id))
                seen.add(job_id)
                held = rows.get(job_id)
                if held is None:
                    self.add(name, {k: v for k, v in job.items() if k != DETAILS}, exact=True)
                    continue
                home, row = held
                if home.get("name", "") != name:
                    home["jobs"] = [r for r in home["jobs"] if r is not row]
                    target = next((c for c in form["companies"] if c.get("name", "") == name), None)
                    if target is None:
                        target = {"name": name, "jobs": []}
                        form["companies"].append(target)
                    target.setdefault("jobs", []).append(row)
                    rows[job_id] = (target, row)
                    stored = self._data["jobs"].get("jobs") or {}
                    if job_id in stored:
                        stored[job_id] = stored.pop(job_id)
                if {k: v for k, v in job.items() if k != DETAILS} != \
                        {k: v for k, v in self.full(row).items() if k != DETAILS}:
                    self.put(row, job)

    @property
    def company_shape(self):
        """True when jobs.json holds an employers part (0.79.0): the companies' keys have a place, as on a {companies}
        tracker; the twin of a {jobs} tracker has none, so sync and tune.py take it as a {jobs} tracker."""
        self._load("tracker")
        return "employers" in self._data["jobs"]

    def one_verdict(self):
        """Whether employer.py one-verdict merged this folder's verdicts (0.85.0): jobs.json's top "one_verdict", which
        the save that took the merged companies' tracker keys out wrote. Its EMPLOYER_CHECKS must hold its own marker
        (written first): missing, unreadable or without one (put back from a backup), the read ends in one line, exit
        1, before any write (el.merged_fault): its merged companies are never read as unscreened."""
        self._load("tracker")
        mark = self._data["jobs"].get("one_verdict")
        if not mark:
            return False
        if getattr(self, "_merged_checked", None) == mark:  # checked once a process (EMPLOYER_CHECKS keeps its own)
            return True
        import employerlib as el
        fault = el.merged_fault(self.env, recordlib.shown(self.env, jobs_path(self.env)), mark)
        if fault:
            raise SystemExit(fault)
        self._merged_checked = mark
        return True

    def mark_one_verdict(self, day):
        """employer.py one-verdict: the next save writes jobs.json's top "one_verdict" (day) with its other changes."""
        self._top["one_verdict"] = day

    def save_pipeline(self, pipeline, ids):
        """PIPELINE's changed entries into their rows' process (or processes), then jobs.json: the rows as stored,
        as the old side writes PIPELINE alone."""
        self._writer()
        self._load("pipeline")
        settled = self._settle(pipeline)
        ids = [i for i in ids if i not in settled]
        self._data["pipeline"] = pipeline
        stored = self._data["jobs"].get("jobs") or {}
        # The rows as last read or written; a row with no snapshot (its form row gone or renamed in place): as stored.
        pairs = [(s.get("employer", ""), self._snap.get(i) or nl.to_form(i, s).row) for i, s in stored.items()]
        staged, self._staged = self._staged, {}
        with recordlib.locked(self.env, jobs_path(self.env)):  # the write and its release, one lock (0.81.0)
            try:
                new, done = self._write(pairs, pipeline, ids)
                self._base["jobs"] = done[0]
                self._commit(new, pipeline, rows=False)
            finally:
                self._staged = staged
            self._release()

    def set_folders(self, folders, base=None, today=None):
        """Each job's fixed folder into its stored row's "folder" (0.87.0; move_folders.py, and build_app_folders.py
        for a new job): folders {id: name}, each name appview.valid_folder of its id. One write under jobs.json's lock
        (0.84.0's order): base (default: jobs.json as this store read it) checked (STALE, exit 3); every new row
        checked against the schema (REFUSED, exit 1) and every file's bytes made; then jobs.json's live rows
        (newlayout.save: one change-log line), then each month file holding an archived one (its line's row: folder
        set, nothing else; the job stays archived; archive/index.tsv has no folder column). A row whose "folder" is that name is
        left; one with another valid name keeps it (kept); one with a value of another form keeps that value in its
        history first ({"until": today, "folder": <old>}). A month file that cannot be written (OSError) after jobs.json
        is one line naming the files written; a month file another writer changed meanwhile (STALE) or one read back
        different ends in newlayout.write_month's own line, which names none. Either way the call again writes the
        rest. Returns {"live", "archived", "kept", "history", "missing"}: ids."""
        self._writer()
        import appview as av
        bad = sorted(i for i, name in folders.items() if not av.valid_folder(i, name))
        if bad:
            sys.exit(f"REFUSED: {recordlib.shown(self.env, jobs_path(self.env))}: {', '.join(bad)}: not a fixed "
                     "folder name of the job (<id> <employer> - <title>): nothing written")
        import datetime
        today = today or datetime.date.today().isoformat()
        out = {"live": [], "archived": [], "kept": [], "history": [], "missing": []}

        def placed(job_id, row):
            """The row with its folder, or None when it keeps its own."""
            old, name = row.get("folder"), folders[job_id]
            if old == name:
                return None
            if av.valid_folder(job_id, old):
                out["kept"].append(job_id)
                return None
            new = dict(row)
            if "folder" in row:
                history = list(row.get("history") or []) if isinstance(row.get("history"), list) else []
                new["history"] = history + [{"until": today, "folder": copy.deepcopy(old)}]
                out["history"].append(job_id)
            new["folder"] = name
            return new

        records, path = self._records(), jobs_path(self.env)
        with recordlib.locked(self.env, path):
            self._load("tracker")
            base = self.base() if base is None else base
            recordlib.check_base(self.env, "jobs", base)
            data = self._data["jobs"]
            live = data.get("jobs") or {}
            rows = {}
            for job_id in sorted(folders):
                if job_id in live and isinstance(live[job_id], dict):
                    new = placed(job_id, live[job_id])
                    if new is not None:
                        rows[job_id] = new
                        out["live"].append(job_id)
            new_data = dict(data, jobs={k: rows.get(k, v) for k, v in live.items()}) if rows else data
            months, touched = {}, set()  # month -> (its lines with the folders set, its bytes as read); changed ones
            index = {r["id"]: r["file"] for r in self.index()}
            for job_id in sorted(i for i in folders if i not in live):
                if job_id not in index:
                    out["missing"].append(job_id)
                    continue
                month = nl.month_of_file(index[job_id])
                if month not in months:
                    months[month] = nl.read_month_raw(records, month)
                lines, raw = months[month]
                if raw is None:  # 0.101.0: the job was in no list; as _month(named=True), before any file
                    raise SystemExit(f"{nl.month_rel(month)}, named by {nl.ARCHIVE_DIR}/{nl.INDEX}, does not exist: "
                                     "put it back from its last good copy: nothing written")
                for n, line in enumerate(lines):
                    new = placed(job_id, line["row"]) if line["id"] == job_id else None
                    if new is not None:
                        lines[n] = dict(line, row=new)
                        touched.add(month)
                        if job_id not in out["archived"]:
                            out["archived"].append(job_id)
            # Every check before the first file: jobs.json's rows and text, each month file's bytes.
            if new_data is not data:
                problems = recordlib.diff("jobs", data, new_data)[0]
                if problems:
                    for problem in problems:
                        sys.stderr.write(f"REFUSED: {recordlib.shown(self.env, path)}: {problem}\n")
                    raise SystemExit(1)
                nl.utf8(nl.text(new_data), recordlib.shown(self.env, path))
            for month in touched:
                nl.month_bytes(months[month][0], month)
            # jobs.json first, then each month file: a fault after the first file names the files written.
            written = []
            if new_data is not data:
                self._base["jobs"] = nl.save(self.env, base, data, new_data, {}, self.script, out["live"])[0]
                written.append(path)
            for month in sorted(touched):
                lines, raw = months[month]
                try:
                    nl.write_month(records, month, lines, raw)
                except OSError as problem:
                    recordlib.not_written(self.env, nl.month_path(records, month), problem, written)
                written.append(nl.month_path(records, month))
            # The store is read again at its next use: its rows and the archive as written.
            self._data, self._index, self._months, self._arch, self._arch_rows = {}, None, set(), {}, set()
            self._preps, self._rows = {}, None
        return out

    def keep(self, job_id):
        """records.py prep <id> keep (0.84.0): a live job's prep file taken as it is, after a write cut between it and
        jobs.json: under jobs.json's lock, its row's prep_hash set to the file's bytes' hash by newlayout.save (the
        base checked, one change-log line naming the id). (exit code, line). Refused, nothing written, exit 1: no live
        row, a row naming no prep file, a file missing, unreadable, no JSON or not a prep file (prep_fault); exit 0,
        nothing written: the file gives the row's hash and is in this plugin's text. A file in another text (a BOM,
        CRLF, another indent) is written in this plugin's first, its content unchanged (0.101.0), so a sweep can move
        the job."""
        self._writer()
        with recordlib.locked(self.env, jobs_path(self.env)):
            self._load("tracker")
            data = self._data["jobs"]
            row = (data.get("jobs") or {}).get(job_id)
            rel = nl.prep_rel(job_id)
            if not isinstance(row, dict):
                return 1, f"no live job {job_id} in {recordlib.shown(self.env, jobs_path(self.env))}: nothing kept"
            if not row.get("prep_hash"):
                return 1, f"{job_id}: its row names no prep file: nothing to keep"
            try:
                raw = nl.read_bytes(nl.prep_path(self._records(), job_id))
            except FileNotFoundError:
                return 1, f"{job_id}: {rel} does not exist: nothing kept"
            except OSError as problem:
                return 1, f"{job_id}: {rel} cannot be read ({type(problem).__name__}): nothing kept"
            try:
                content = recordlib._parse(raw)
            except ValueError as problem:
                return 1, f"{job_id}: {rel} is no valid JSON ({nl.syntax(problem)}): nothing kept"
            if nl.prep_fault(content, job_id):
                return 1, (f"{job_id}: {rel} is not this plugin's prep file of {job_id} (version {nl.VERSION}, id "
                           f"{job_id}): nothing kept")
            # A file not in this plugin's text (a BOM, CRLF, another indent) is written in it (0.101.0: the sweep
            # kept such a job live for good): the same content, the row's prep_hash its new bytes'.
            path = nl.prep_path(self._records(), job_id)
            form = nl.utf8(nl.text(content), rel)
            preps = {} if form == raw else {job_id: (path, form, "")}
            got = nl.digest(form)
            if got == row["prep_hash"] and not preps:
                return 0, f"{job_id}: its prep file gives its row's prep_hash: nothing to keep"
            new = dict(data, jobs={k: dict(v, prep_hash=got) if k == job_id else v for k, v in data["jobs"].items()})
            # held={}: this command takes the file as it is, so no cut is looked for
            self._base["jobs"] = nl.save(self.env, self.base(), data, new, preps, self.script, [job_id], held={})[0]
            self._data["jobs"] = new
            if nl.digest(raw) == row["prep_hash"]:  # it gave the row's hash: only its form changed
                return 0, f"{job_id}: prep file written in this plugin's form, its content unchanged"
        return 0, (f"{job_id}: prep file kept: its row's prep_hash is the file's; a row change of the cut command (a "
                   f"status, a note, a history line) is not there: look at the job (records.py show {job_id})")
