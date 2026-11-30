"""The new layout of the application records (a library, called by jobstore.py and, later, the migration): jobs.json
and prep/<id>.json in the records folder (the folder of TRACKER), and the mapping between their rows and the form the
scripts hold in memory today (a {companies} tracker of split-style rows, and the PIPELINE dict). 0.74.0 reads them;
convert() writes them from an old-layout store, for the tests now and the migration later; 0.77.0 writes them for
jobstore.NewStore (stage, updated, save: a prep file only when its content changed, then jobs.json).

jobs.json      {"version": 1, "employers": {name: {the company's own keys}}, "processes": {id: {process, process_of}},
               "jobs": {id: row}}; a row's keys are closed (templates/schemas/jobs.schema.json). employers keeps each
               company of a {companies} tracker, in its order, with its verdict, hits, ties and the rest until stage S6
               moves them to EMPLOYER_CHECKS. processes keeps PIPELINE's entries of no job (a same_as may name one:
               track.py writes into the entry it names).
prep/<id>.json {"version": 1, "id", "prep": the prepared job without what the row says, "job": the job's keys with no
               place in the row (earlier, setup, salary_note, pay_posted, ...), "_split": {"same_as_row", "added"}}
               (templates/schemas/prep.schema.json). A row has one only when the job holds prep, earlier or a key
               of "job"; its row's prep_hash is the first 12 hex of the sha256 of the file's bytes.
A file of another shape ends a read with one line, exit 1: "apply/jobs.json is not this plugin's jobs file (version 1
with jobs): move it away".

The form of a row (to_form): today's key names (outcome for the note, date, found_by, search, found_date), the
resolved title, apply_url, platform and needs, its history, and "details": "prep/<id>.json" when a prep file exists;
the job's own title, apply_url, platform or needs where they differ are the stored row's own. A history row's note
is note when stored and outcome in the form; a row holding both keeps both (one holding only the other key: the two
names are swapped, so the round trip stays exact). So a stored history row that holds both keys holds them under
the form's names: its outcome is the note, its note a second text (a {companies} row's older key); a reader of
stored rows takes the note by history_note(row), never by the name alone. PIPELINE in the form: entry_of(row); a row
holds process only when PIPELINE had an entry. A row whose parts the mapping cannot read ("process": "x"), or an id
both a job and a processes item, ends a read with one line (RowShape; records.py check names it). Example: own
"Engineer", prepared "Senior Engineer": the form's title is "Senior Engineer", st.title(row) "Engineer".

    import newlayout as nl
    form = nl.to_form("J7", stored)          # Form(employer, row, entry, own, prep_hash)
    assert nl.to_stored(form) == stored
    report = nl.convert(old_store, "C:/t/twin/apply")   # {"jobs": 12, "prep": 9, ..., "not_carried": [...]}
"""
import collections
import copy
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recordlib  # noqa: E402
import trackerlib  # noqa: E402

VERSION = 1
PREP_DIR = "prep"
PREP_PATH = re.compile(rf"{PREP_DIR}/([A-Za-z0-9._-]+)\.json")  # fullmatch only
STYLE = (2, "\n", True)  # what recordlib writes for a new file: indent 2, LF, a final newline
JOBS_TOP = ("version", "_about", "employers", "processes", "jobs")
PREP_TOP = ("version", "id", "prep", "job", "_split")
# The stored row's keys (closed). Beside design 15's list: company, a {companies} job's own company key (track.py
# set company=), beside its employer; login, an older row's wait site (trackerlib.login_of reads it on the row).
ROW_KEYS = ("employer", "company", "title", "own", "url", "apply_url", "prep_apply_url", "other_urls", "location",
            "country", "mode", "mode_key", "posted", "found", "status", "waits_on", "login", "method", "platform",
            "platform_key", "variant", "cv", "cv_variant", "letter", "grade", "applied", "acknowledged", "repeat_of",
            "process_of", "process", "todo", "needs", "reason", "reason_detail", "unread", "unreviewed", "reopened",
            "prep_hash", "folder", "note", "history")
# The resolved keys a flat row (trackerlib.flat_jobs) holds on the old layout too: st.full of a flat row keeps them.
FLAT_KEYS = ("title", "apply_url", "platform", "needs")
# form key -> stored place; a dotted place is inside an object.
RENAMES = {"outcome": "note", "date": "posted", "found_by": "found.by", "search": "found.search",
           "found_date": "found.date"}
STORED_ONLY = ("employer", "own", "posted", "found", "process_of", "process", "prep_hash", "note")
SAME = tuple(k for k in ROW_KEYS if k not in STORED_ONLY)  # the same name in the form and on the stored row
FOUND = (("found_date", "date"), ("found_by", "by"), ("search", "search"))
# PIPELINE entry keys (pipeline.schema.json, closed) and where each goes in process.
# by (0.77.0): the outcome's own key in jobs.schema.json (who ended it), carried as mail and why are.
ENTRY_KEYS = ("stage", "date", "reason", "mail", "why", "category", "by", "same_as", "steps", "rejected", "reminder",
              "history")
OUTCOME_KEYS = ("date", "reason", "mail", "why", "category", "by", "rejected")
Form = collections.namedtuple("Form", "employer row entry own prep_hash")


class Refused(ValueError):
    """A key, a row or a target convert has no place for: named, nothing written."""


# --- bytes ----------------------------------------------------------------------------------------------------------
def text(data):
    """The file's text as recordlib writes a new file."""
    return recordlib._text(data, STYLE)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:12]


def write(path, data):
    """Write data whole through a tmp file and a replace; a file already holding the same bytes is left as it is. A
    write or a replace that fails leaves no tmp file."""
    raw = text(data).encode("utf-8")
    try:
        with open(path, "rb") as fh:
            if fh.read() == raw:
                return raw
    except FileNotFoundError:
        pass
    return write_raw(path, raw)


def write_raw(path, raw):
    """Write raw bytes whole: a tmp file, then a replace. A write or a replace that fails leaves no tmp file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        with open(tmp, "wb") as fh:
            fh.write(raw)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return raw


def syntax(problem):
    """Where a JSON text breaks, for a message. Example: "line 3 column 5"."""
    if hasattr(problem, "lineno"):
        return f"line {problem.lineno} column {problem.colno}"
    return "not UTF-8 text"


def prep_rel(job_id):
    return f"{PREP_DIR}/{job_id}.json"


def prep_path(records, job_id):
    return os.path.normpath(os.path.join(records, PREP_DIR, f"{job_id}.json"))


# --- reading ----------------------------------------------------------------------------------------------------------
def _objects(value):
    return isinstance(value, dict) and all(isinstance(v, dict) for v in value.values())


def jobs_fault(data, shown):
    """The one line for a jobs.json of another shape; "" for this plugin's."""
    other = f"{shown} is not this plugin's jobs file (version {VERSION} with jobs): move it away"
    if not isinstance(data, dict):
        return other
    version = data.get("version")
    if isinstance(version, int) and not isinstance(version, bool) and version > VERSION:
        return (f"{shown} is version {version}: this plugin reads version {VERSION}, it is older than the file: "
                "update it")
    if version != VERSION or isinstance(version, bool) or any(k not in JOBS_TOP for k in data) \
            or not _objects(data.get("jobs")) or any(p in data and not _objects(data[p]) for p in ("employers",
                                                                                                    "processes")):
        return other
    return ""


def read_jobs(path, shown=None):
    """(data, fingerprint) of jobs.json. A file that cannot be read, is no JSON or is not this plugin's ends with one
    line, exit 1, on every read mode."""
    shown = shown or path
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as problem:
        raise SystemExit(f"{shown} cannot be read: {type(problem).__name__}")
    try:
        data = recordlib._parse(raw)
    except ValueError as problem:
        # Its own records broken (0.77.0): never "move it away", which on a migrated folder would read the old files.
        raise SystemExit(f"{shown} is no valid JSON ({syntax(problem)}): put it right from its last good copy")
    fault = jobs_fault(data, shown)
    if fault:
        raise SystemExit(fault)
    fault = rows_fault(data, shown)
    if fault:
        raise RowShape(fault)
    return data, recordlib._sha(raw)


class RowShape(SystemExit):
    """A jobs.json row (or processes item) whose part the mapping reads is of another shape: one line naming it.
    records.py check catches it and names the row by its schema (shape) instead."""


# The parts the mapping to the form reads as objects, lists or text (0.77.0): another shape ends a read in one line.
PART_TYPES = (("employer", str, "text"), ("own", dict, "an object"), ("found", dict, "an object"),
              ("process", dict, "an object"), ("process_of", str, "text"), ("prep_hash", str, "text"))
PROCESS_TYPES = (("steps", list, "a list"), ("outcome", dict, "an object"), ("history", list, "a list"))


def _part_fault(where, row, types):
    for key, kind, said in types:
        if key in row and not isinstance(row[key], kind):
            return f"{where}: {key} is {recordlib.type_name(row[key])}, not {said}"
    return ""


def rows_fault(data, shown):
    """The one line for a row whose parts the mapping cannot read (example: "process": "x", "found": 5, "employer":
    []), or for an id that is both a job and a processes item; "" when every row reads."""
    jobs, processes = data.get("jobs") or {}, data.get("processes") or {}
    both = [k for k in processes if k in jobs]
    if both:
        return (f"{shown}: {both[0]} is both a job and a processes item: one id names one job; move the item's process "
                "into the job's row")
    for what, rows, types in (("job", jobs, PART_TYPES), ("processes item", processes, PART_TYPES[3:5])):
        for job_id, row in rows.items():
            fault = _part_fault(f"{what} {job_id}", row, types)
            process = row.get("process")
            if not fault and isinstance(process, dict):
                fault = _part_fault(f"{what} {job_id} process", process, PROCESS_TYPES)
                if not fault and any(not isinstance(s, dict) for s in process.get("steps") or []):
                    fault = f"{what} {job_id} process: a step is no object"
            if fault:
                return f"{shown}: {fault}: put the row right (records.py check names it)"
    return ""


def prep_fault(data, job_id):
    """The one line for a prep file of another shape; "" for this plugin's."""
    split = data.get("_split") if isinstance(data, dict) else None
    good = (isinstance(data, dict) and data.get("version") == VERSION and not isinstance(data.get("version"), bool)
            and data.get("id") == job_id and all(k in PREP_TOP for k in data)
            and all(isinstance(data[k], dict) for k in ("prep", "job", "_split") if k in data)
            and (split is None or (isinstance(split.get("same_as_row", {}), dict)
                                   and isinstance(split.get("added", []), list) and set(split) <= {"same_as_row",
                                                                                                   "added"})))
    return "" if good else (f"{prep_rel(job_id)} is not this plugin's prep file of {job_id} (version {VERSION}, "
                            f"id {job_id}): move it away")


def read_prep(records, job_id):
    """The prep file of a job: {"version", "id", "prep", "job", "_split"} (parts it lacks are absent). A missing one,
    or one of another shape, ends with one line."""
    path = prep_path(records, job_id)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        raise SystemExit(f"the row of {job_id} names {prep_rel(job_id)}, which does not exist in {records}")
    except OSError as problem:
        raise SystemExit(f"{prep_rel(job_id)} cannot be read: {type(problem).__name__}")
    try:
        data = recordlib._parse(raw)
    except ValueError as problem:  # a syntax error says so (0.77.0): its place, never "not this plugin's"
        raise SystemExit(f"{prep_rel(job_id)} is no valid JSON ({syntax(problem)}): put it right from its last good "
                         "copy")
    fault = prep_fault(data, job_id)
    if fault:
        raise SystemExit(fault)
    return data


def detail_of(prep_file, own, flat=False, row=None):
    """The detail trackerlib.join_job takes: the job part's keys, the prep, and _split with the row's own. flat: for
    a flat row (flat_jobs), which keeps its resolved FLAT_KEYS, as an unsplit tracker's flat row does. row: a
    same_as_row naming a key the row lacks is left out (0.77.0): the prep keeps its own value then (stage keeps it
    there while the stored row lacks the key), so a write cut before jobs.json still reads."""
    detail = dict(copy.deepcopy(prep_file.get("job") or {}))
    if "prep" in prep_file:
        detail["prep"] = prep_file["prep"]
    meta = dict(copy.deepcopy(prep_file.get("_split") or {}))
    if row is not None and isinstance(meta.get("same_as_row"), dict):
        meta["same_as_row"] = {k: s for k, s in meta["same_as_row"].items() if s in row}
        if not meta["same_as_row"]:
            del meta["same_as_row"]
    if flat and meta.get("added"):
        meta["added"] = [k for k in meta["added"] if k not in FLAT_KEYS]
    if own and not flat:
        meta["own"] = copy.deepcopy(own)
    if meta:
        detail[trackerlib.META] = meta
    return detail


# --- PIPELINE entry <-> process ---------------------------------------------------------------------------------------
def process_of(entry, job_id=""):
    """(process or None, process_of or None) of a PIPELINE entry. A stage the derivation gives back is not stored:
    an ended one is outcome.kind, approved with no step is approved; a stage it would not give back (pending written
    out, or steps with no stage) is process.stage ("" for none)."""
    if not isinstance(entry, dict):
        raise Refused(f"{job_id}: its PIPELINE entry is {type(entry).__name__}, not an object")
    unknown = [k for k in entry if k not in ENTRY_KEYS]
    if unknown:
        raise Refused(f"{job_id}: PIPELINE key {', '.join(unknown)} has no place in process")
    if "same_as" in entry and not isinstance(entry["same_as"], str):
        raise Refused(f"{job_id}: PIPELINE same_as is {entry['same_as']!r}: remove it or name the job it shares")
    rest = {k: v for k, v in entry.items() if k != "same_as"}
    same = entry.get("same_as")
    if not rest and "same_as" in entry:
        return None, same
    process = {}
    steps = rest.get("steps")
    if "steps" in rest:
        if isinstance(steps, list) and all(isinstance(s, dict) and "n" not in s for s in steps):
            process["steps"] = [dict({"n": n}, **s) for n, s in enumerate(steps, 1)]
        else:
            raise Refused(f"{job_id}: PIPELINE steps that are not a list of steps without n")
    stage = rest.get("stage")  # None: no stage key
    if "stage" in rest and stage in ("", None):
        raise Refused(f"{job_id}: PIPELINE stage {stage!r}: remove the empty stage")
    if stage not in (None, "approved", "pending") + trackerlib.ENDED_STAGE:
        raise Refused(f"{job_id}: PIPELINE stage {stage!r} has no place in process: set one of approved, pending, "
                      + ", ".join(trackerlib.ENDED_STAGE))
    outcome = {k: rest[k] for k in OUTCOME_KEYS if k in rest}
    if stage in trackerlib.ENDED_STAGE:
        outcome = dict({"kind": stage}, **outcome)
    if outcome:
        process["outcome"] = outcome
    for key in ("reminder", "history"):
        if key in rest:
            process[key] = rest[key]
    if stage == "approved" and not steps:
        process["approved"] = True
    elif stage in (None, "pending") and stage != ("approved" if steps else None):
        process["stage"] = stage or ""  # what entry_of would not give back: pending written out, steps with no stage
    return process, same


def entry_of(row):
    """The PIPELINE entry of a stored row (or a processes item), in today's keys; None when it holds neither process
    nor process_of."""
    if "process" not in row and "process_of" not in row:
        return None
    process = row.get("process") or {}
    outcome = process.get("outcome") or {}
    entry = {}
    if "stage" in process:
        if process["stage"]:
            entry["stage"] = process["stage"]
    elif outcome.get("kind"):
        entry["stage"] = outcome["kind"]
    elif process.get("approved") or process.get("steps"):
        entry["stage"] = "approved"
    entry.update({k: v for k, v in outcome.items() if k != "kind"})
    if "steps" in process:
        entry["steps"] = [{k: v for k, v in s.items() if k != "n"} for s in process["steps"]]
    for key in ("reminder", "history"):
        if key in process:
            entry[key] = process[key]
    if "process_of" in row:
        entry["same_as"] = row["process_of"]
    return entry


def item_of(entry, key):
    """A processes item ({process, process_of}) of a PIPELINE entry of no job."""
    process, same = process_of(entry, key)
    item = {} if process is None else {"process": process}
    if same is not None:
        item["process_of"] = same
    return item


# --- row <-> form -----------------------------------------------------------------------------------------------------
SWAP = {"note": "outcome", "outcome": "note"}


def swapped(row, both=False):
    """A history row with its note and outcome names swapped: when it holds one of them (both: also when it holds
    both, a {jobs} row's names turned into the {companies} form's)."""
    if isinstance(row, dict) and (("note" in row) != ("outcome" in row) or both):
        return {SWAP.get(k, k): v for k, v in row.items()}
    return row


def history_note(stored_row):
    """The note of a stored history row: its note, or, when it holds both note and outcome, its outcome (the form's
    names are kept for such a row). Example: {"outcome": "the note", "note": "a second text"} -> "the note"."""
    if not isinstance(stored_row, dict):
        return None
    return stored_row.get("outcome") if "outcome" in stored_row and "note" in stored_row else stored_row.get("note")


def _history(value):
    return [swapped(copy.deepcopy(h)) for h in value] if isinstance(value, list) else copy.deepcopy(value)


def to_form(job_id, stored):
    """Form(employer, row, entry, own, prep_hash) of a stored row: the form row in today's names (see the module
    doc), its PIPELINE entry (None: no entry), the job's own differing values and the prep file's hash."""
    row = {"id": job_id}
    for key, value in stored.items():
        if key == "note":
            row["outcome"] = copy.deepcopy(value)
        elif key == "posted":
            row["date"] = copy.deepcopy(value)
        elif key == "found":
            for name, part in FOUND:
                if part in value:
                    row[name] = copy.deepcopy(value[part])
        elif key == "prep_hash":
            if value:  # an empty one names no file (0.77.0: such a row is kept as stored, never read as one)
                row[trackerlib.DETAILS] = prep_rel(job_id)
        elif key == "history":
            row[key] = _history(value)
        elif key not in STORED_ONLY:
            row[key] = copy.deepcopy(value)
    return Form(stored.get("employer", ""), row, entry_of(stored), copy.deepcopy(stored.get("own") or {}),
                stored.get("prep_hash", ""))


def to_stored(form):
    """The stored row of a Form (the inverse of to_form). A form key with no place here raises Refused: convert puts
    such keys into the prep file's job part first."""
    employer, row, entry, own, prep_hash = form
    stored = {"employer": employer}
    found = {}
    for key, value in row.items():
        if key in ("id", trackerlib.DETAILS):
            continue
        place = RENAMES.get(key)
        if place and place.startswith("found."):
            if not found:
                stored["found"] = found  # at the place of its first member
            found[place[len("found."):]] = copy.deepcopy(value)
        elif place:
            stored[place] = copy.deepcopy(value)
        elif key == "history":
            stored[key] = _history(value)
        elif key in SAME:
            stored[key] = copy.deepcopy(value)
        else:
            raise Refused(f"{row.get('id', '')}: the form key {key!r} has no place on the row")
    if found:
        stored["found"] = {part: found[part] for _, part in FOUND if part in found}
    if own:
        stored["own"] = copy.deepcopy(own)
    if entry is not None:
        process, same = process_of(entry, row.get("id", ""))
        if process is not None:
            stored["process"] = process
        if same is not None:
            stored["process_of"] = same
    if prep_hash:
        stored["prep_hash"] = prep_hash
    return stored


def form_tracker(data):
    """The {companies} tracker of jobs.json's data: each employer of "employers" in its order, then the employer of
    each row the part does not name, in the order of its first row; each with its rows in jobs.json's order."""
    out = {"_about": data["_about"]} if "_about" in data else {}
    companies, by_name = [], {}
    for name, keys in (data.get("employers") or {}).items():
        company = dict({"name": name}, **{k: copy.deepcopy(v) for k, v in keys.items() if k not in ("name", "jobs")})
        company["jobs"] = []
        companies.append(company)
        by_name[name] = company
    for job_id, stored in (data.get("jobs") or {}).items():
        employer = stored.get("employer", "")
        if employer not in by_name:
            by_name[employer] = {"name": employer, "jobs": []}
            companies.append(by_name[employer])
        by_name[employer]["jobs"].append(to_form(job_id, stored).row)
    out["companies"] = companies
    return out


def form_pipeline(data):
    """PIPELINE in the form: each row's entry, in jobs.json's order, then each processes item's."""
    out = {}
    for job_id, stored in list((data.get("jobs") or {}).items()) + list((data.get("processes") or {}).items()):
        entry = entry_of(stored)
        if entry is not None:
            out[job_id] = entry
    return out


# --- convert ----------------------------------------------------------------------------------------------------------
PLACED = set(SAME) | set(RENAMES) | {"id", "prep"}


def split_one(job_id, employer, job):
    """(Form, prep file content or None) of one merged job in the {companies} form (its note in outcome)."""
    part = {k: copy.deepcopy(v) for k, v in job.items() if k not in PLACED}
    core = {k: copy.deepcopy(v) for k, v in job.items() if k in PLACED}
    if "prep" not in core and not part:
        row, own, meta, prep_file = core, {}, {}, None
    else:
        row, detail = trackerlib.split_job(core, prep_rel(job_id), True)
        if "history" in detail:
            row["history"] = detail.pop("history")
        meta = detail.pop(trackerlib.META, {})
        own = meta.pop("own", {})
        prep = core.get("prep") if isinstance(core.get("prep"), dict) else {}
        for field in ("grade", "variant"):  # the row's, from prep when the job has none (design 4.1)
            if field not in core and prep.get(field) not in (None, ""):
                row[field] = copy.deepcopy(prep[field])
                meta.setdefault("added", []).append(field)
        prep_file = {"version": VERSION, "id": job_id}
        if "prep" in detail:
            prep_file["prep"] = detail["prep"]
        if part:
            prep_file["job"] = part
        if meta:
            prep_file["_split"] = meta
    return Form(employer, row, None, own, ""), prep_file


def convert(st_old, target):
    """Write every job of an old-layout store as jobs.json and prep/<id>.json into target (a records folder). It never
    writes into the folder it reads and never deletes. A target file it would write that already holds other bytes is
    refused (the same bytes are left as they are: a second run equals the first). A key, a row or a target it has no
    place for raises Refused, naming it, before any write. Returns the counts and the parts not carried (PIPELINE's
    _about line)."""
    if getattr(st_old, "layout", "") != "old":
        raise Refused("convert reads an old-layout store")
    tracker_path = recordlib.path(st_old.env, "tracker")
    if os.path.normcase(os.path.realpath(os.path.dirname(tracker_path))) == \
            os.path.normcase(os.path.realpath(target)):
        raise Refused(f"convert never writes into the folder it reads: {target}")
    tracker = st_old.tracker()
    shape = st_old.company_shape
    other = [k for k in tracker if k not in (("companies", "_about") if shape else ("jobs", "_about"))]
    if other:
        raise Refused(f"tracker key {', '.join(other)} has no place in jobs.json")
    data = {"version": VERSION}
    if "_about" in tracker:
        data["_about"] = tracker["_about"]
    if shape:
        employers = {}
        for company in tracker["companies"]:
            name = company.get("name", "")
            if name in employers:
                raise Refused(f"two companies named {name!r}: give one another name first")
            full = trackerlib.expand_company(tracker_path, company)
            employers[name] = {k: copy.deepcopy(v) for k, v in full.items()
                               if k not in ("name", "jobs", trackerlib.DETAILS)}
        data["employers"] = employers
    pipeline = st_old.pipeline("all") or {}
    jobs, preps, seen = {}, {}, set()
    # One rule for ids with the writes (0.77.0): WRITE_ID, and no id equal to a PIPELINE entry of no job (it becomes
    # a processes item) ignoring case.
    ids = {r.get("id") for _, r in st_old.pairs("all")}
    orphans = [k for k in pipeline if not k.startswith("_") and k not in ids]
    for company, row in st_old.pairs("all"):
        job = {k: v for k, v in copy.deepcopy(st_old.full(row)).items() if k != trackerlib.DETAILS}
        job_id = job.get("id")
        if not isinstance(job_id, str) or not WRITE_ID.fullmatch(job_id) or job_id.split(".")[0].upper() in \
                trackerlib.WINDOWS_RESERVED:
            raise Refused(f"job id {job_id!r} is no file name for prep/<id>.json: give the job another id")
        if job_id.lower() in seen:
            raise Refused(f"job id {job_id} is on two rows (ignoring case): give one of them another id")
        twin = next((o for o in orphans if o.lower() == job_id.lower()), None)
        if twin is not None:
            raise Refused(f"job id {job_id} equals PIPELINE's {twin} ignoring case (an entry of no job, which becomes "
                          "a processes item): give one of them another id")
        seen.add(job_id.lower())
        if "prep" in job and not isinstance(job["prep"], dict):
            raise Refused(f"{job_id}: its prep is {type(job['prep']).__name__}, not an object")
        if shape:
            employer = company.get("name", "")
        else:  # a {jobs} row in the {companies} form: its company is the employer, its note the outcome
            employer = job.pop("company", "")
            job = swapped(job, both=True)
            if isinstance(job.get("history"), list):
                job["history"] = [swapped(h, both=True) for h in job["history"]]
        form, prep_file = split_one(job_id, employer, job)
        if job_id in pipeline:
            form = form._replace(entry=copy.deepcopy(pipeline[job_id]))
        if prep_file is not None:
            form = form._replace(prep_hash=digest(text(prep_file).encode("utf-8")))
            preps[job_id] = prep_file
        jobs[job_id] = to_stored(form)
    processes = {k: item_of(v, k) for k, v in pipeline.items() if not k.startswith("_") and k not in jobs}
    if processes:
        data["processes"] = processes
    data["jobs"] = jobs
    files = {prep_path(target, job_id): text(p).encode("utf-8") for job_id, p in preps.items()}
    files[os.path.join(target, "jobs.json")] = text(data).encode("utf-8")
    held = []
    for path, raw in files.items():
        try:
            with open(path, "rb") as fh:
                if fh.read() != raw:
                    held.append(os.path.relpath(path, target).replace(os.sep, "/"))
        except FileNotFoundError:
            pass
    if held:
        raise Refused(f"the target already holds other bytes in {', '.join(held)}: convert into an empty folder")
    for job_id, prep_file in preps.items():
        write(prep_path(target, job_id), prep_file)
    write(os.path.join(target, "jobs.json"), data)
    return {"jobs": len(jobs), "prep": len(preps), "employers": len(data.get("employers") or {}),
            "entries": sum(1 for r in jobs.values() if "process" in r or "process_of" in r),
            "processes": len(processes), "not_carried": [f"PIPELINE {k}" for k in pipeline if k.startswith("_")]}


# --- writing (0.77.0): jobstore.NewStore's put, add, save, save_pipeline and plan -------------------------------------
# The form keys a row holds itself; a row changed in place with another key (prep, setup, ...) is split again.
FORM_KEYS = set(SAME) | set(RENAMES) | {"id", trackerlib.DETAILS}


WRITE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # fullmatch: a prep file's name; no "..", "/", ".x"
# A stored row's parts the form holds; another key, there or inside found, own or process, has no place (unplaced).
FOUND_KEYS = tuple(part for _, part in FOUND)
PROCESS_KEYS = ("steps", "outcome", "reminder", "history", "approved", "stage")


def id_fault(job_id, others=()):
    """The one line for a job id a write may not take on the new layout, "" for a good one (0.77.0): not a safe file
    name for prep/<id>.json (WRITE_ID, a Windows reserved name), or equal to another id (a job's or a processes
    item's) ignoring case: Windows has one file for both. Example: "a1" beside "A1"."""
    if not isinstance(job_id, str) or not WRITE_ID.fullmatch(job_id) or \
            job_id.split(".")[0].upper() in trackerlib.WINDOWS_RESERVED:
        return (f"job id {job_id!r} is no file name for prep/<id>.json (letters, digits, '.', '_', '-', first a letter "
                "or digit; no Windows device name): give the job another id; this job is not written")
    twin = next((o for o in others if o != job_id and str(o).lower() == job_id.lower()), None)
    if twin is not None:
        return (f"job id {job_id} equals {twin} ignoring case: on Windows prep/{job_id}.json is prep/{twin}.json: give "
                "the job another id; this job is not written")
    return ""


def unplaced(stored):
    """The parts of a stored row the form has no place for: a top key outside ROW_KEYS, a key inside found, own,
    process or its outcome outside theirs, an outcome kind that is no ended stage. A rebuilt row holding one is
    refused by name: a write never drops it (an untouched row keeps its stored object, whatever it holds)."""
    out = [k for k in stored if k not in ROW_KEYS]
    for part, keys in (("found", FOUND_KEYS), ("own", FLAT_KEYS)):
        if isinstance(stored.get(part), dict):
            out += [f"{part}.{k}" for k in stored[part] if k not in keys]
    return out + _process_unplaced(stored.get("process"))


def item_unplaced(item):
    """unplaced of a processes item: a key beside process and process_of, and its process's."""
    return [k for k in item if k not in ("process", "process_of")] + _process_unplaced(item.get("process"))


def _process_unplaced(process):
    if not isinstance(process, dict):
        return []
    out = [f"process.{k}" for k in process if k not in PROCESS_KEYS]
    outcome = process.get("outcome")
    if isinstance(outcome, dict):
        out += [f"process.outcome.{k}" for k in outcome if k not in ("kind",) + OUTCOME_KEYS]
        if "kind" in outcome and outcome["kind"] not in trackerlib.ENDED_STAGE:
            out.append(f"process.outcome.kind {outcome['kind']!r}")
        elif "kind" in outcome and "stage" in process:  # entry_of reads the stage first: the kind would go
            out.append("process.outcome.kind beside process.stage")
    return out


def stage(job_id, job, held_row=None):
    """(form row, own, prep file content or None) of a merged job in the {companies} form, split as convert splits
    it: the summary row (with "details" when a prep file holds a part), the job's own differing values, the file.
    held_row: the job's form row as stored. A prep value split_job moves onto the row (_split.same_as_row) is kept in
    the prep too while that row lacks the key (a new prep_apply_url), so a cut before jobs.json still reads it."""
    job = {k: copy.deepcopy(v) for k, v in job.items() if k != trackerlib.DETAILS}
    form, prep_file = split_one(job_id, "", job)
    if held_row is not None and prep_file and isinstance(prep_file.get("prep"), dict):
        for key, source in ((prep_file.get("_split") or {}).get("same_as_row") or {}).items():
            if source not in held_row and source in form.row:
                prep_file["prep"][key] = copy.deepcopy(form.row[source])
    return form.row, form.own, prep_file


def canonical(data):
    """A content's text whatever its indent or key order; 1, 1.0 and true stay three values."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def prep_bytes(records, job_id, content):
    """(path, raw bytes to write or None, prep_hash, note) of a job's prep file. A file whose content is this one (its
    canonical text: another indent or key order is the same content) is left as it is, with its bytes' hash, as
    write_detail leaves a detail file; so a row whose prep did not change keeps its hash, and a write cut short is
    healed by the next. note: one line when the file there is no JSON (it is written anew), else ""."""
    path = prep_path(records, job_id)
    try:
        with open(path, "rb") as fh:
            held = fh.read()
    except FileNotFoundError:
        held = None
    note = ""
    if held is not None:
        try:
            if canonical(recordlib._parse(held)) == canonical(content):
                return path, None, digest(held), ""
        except ValueError as problem:
            note = f"{prep_rel(job_id)} was no valid JSON ({syntax(problem)}): written anew from the job's prep"
    raw = text(content).encode("utf-8")
    return path, raw, digest(raw), note


def updated(data, pairs, entries, staged, records, snap, snap_entries):
    """(jobs.json's new data, {id: (path, raw or None, note)} of the prep files) from the form. pairs: [(employer,
    form row)]; entries: the PIPELINE form; staged: {id: (own, prep content or None)} of the rows put since the last
    write; snap, snap_entries: the form rows and the PIPELINE form as read (or last written). A row is rebuilt only
    when it was staged, or its form row or its entry differs from the snapshot; every other row keeps its stored
    object, whatever it holds. A rebuilt row holding a part the form has no place for (unplaced) raises Refused. The
    top keys, the employers and processes parts and the rows keep their order; a new job comes last, and its employer
    last in employers when the file has that part. A PIPELINE entry of no job is a processes item; a job added under
    such an item's id takes its entry, and the item leaves processes (as on today's layout, where the job's id names
    its PIPELINE entry). A rebuilt processes item is checked as a row is (item_unplaced). An entry of no job that
    leaves the PIPELINE form stays in processes: no command removes one. A row under another employer than its
    stored one is rebuilt (its employer changes)."""
    before = data.get("jobs") or {}
    rows, preps, employers = {}, {}, []
    for employer, row in pairs:
        job_id = row["id"]
        held = before.get(job_id)
        if held is not None and job_id not in staged and row == snap.get(job_id) \
                and entries.get(job_id) == snap_entries.get(job_id) and held.get("employer", "") == employer:
            rows[job_id] = held
            continue
        bad = unplaced(held) if held is not None else []
        if bad:
            raise Refused(f"{job_id}: its stored {', '.join(bad)} has no place in the form, so this write would drop "
                          "it: put the row right by hand")
        if job_id in staged:
            own, content = staged[job_id]
            prep_hash = ""
            if content is not None:
                path, raw, prep_hash, note = prep_bytes(records, job_id, content)
                preps[job_id] = (path, raw, note)
        else:
            own = (held or {}).get("own") or {}
            prep_hash = (held or {}).get("prep_hash", "") if row.get(trackerlib.DETAILS) else ""
        stored = to_stored(Form(employer, row, entries.get(job_id), own, prep_hash))
        rows[job_id] = held if stored == held else stored
        if held is None and employer not in employers:
            employers.append(employer)
    processes = {k: v for k, v in (data.get("processes") or {}).items() if k not in rows}
    for key, entry in entries.items():
        if not key.startswith("_") and key not in rows and key not in before \
                and entry != snap_entries.get(key):
            item = item_of(entry, key)
            if processes.get(key) != item:
                bad = item_unplaced(processes[key]) if isinstance(processes.get(key), dict) else []
                if bad:
                    raise Refused(f"{key}: its stored {', '.join(bad)} has no place in the form, so this write would "
                                  "drop it: put the processes item right by hand")
                processes[key] = item
    jobs = {k: rows.get(k, v) for k, v in before.items()}
    jobs.update({k: v for k, v in rows.items() if k not in jobs})
    out = {}
    if processes == (data.get("processes") or {}):
        processes = data.get("processes") or {}  # unchanged: its stored object
    for key, value in data.items():
        if key == "jobs" and processes and "processes" not in data:
            out["processes"] = processes
        if key == "employers":
            value = dict(value, **{e: {} for e in employers if e not in value})
        out[key] = processes if key == "processes" else jobs if key == "jobs" else value
    return out, preps


def save(env, base, old, new, preps, script, ids=(), write=True):
    """Write a change of the new layout, in the order of design 15's 2.7: the base of jobs.json checked (STALE, exit
    3: no file written); the changed rows checked against the schema (REFUSED, exit 1: no file written); each prep
    file whose content changed (tmp plus replace); then jobs.json through recordlib.save (one change-log line naming
    apply/jobs.json and the changed ids; equal data: no write). A cut between the files leaves a prep file newer than
    its row: every read goes on, records.py check names it (prep), and the command run again heals it. Returns the
    new fingerprint; write=False: the prep files only, and jobs.json's write for recordlib.save_many (plan)."""
    path = recordlib.path(env, "jobs")
    recordlib.check_base(env, "jobs", base)
    if new != old:
        problems, _ = recordlib.diff("jobs", old, new)
        if problems:
            for problem in problems:
                sys.stderr.write(f"REFUSED: {recordlib.shown(env, path)}: {problem}\n")
            raise SystemExit(1)
    for prep_file, raw, note in preps.values():
        if note:
            print(note, file=sys.stderr)
        if raw is not None:
            write_raw(prep_file, raw)
    if not write:
        return ("jobs", new, base, ids)
    return recordlib.save(env, "jobs", new, base, script, ids)
