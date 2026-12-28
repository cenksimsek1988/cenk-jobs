"""The new layout of the application records (a library, called by jobstore.py and, later, the migration): jobs.json
and prep/<id>.json in the records folder (the folder of TRACKER), and the mapping between their rows and the form the
scripts hold in memory today (a {companies} tracker of split-style rows, and the PIPELINE dict). 0.74.0 reads them;
convert() writes them from an old-layout store, for the tests now and the migration later; 0.77.0 writes them for
jobstore.NewStore (stage, updated, save: a prep file only when its content changed, then jobs.json). 0.78.0 moves
the ended jobs into archive/<yyyy-mm>.jsonl and archive/index.tsv (archivable, archive, release, reindex,
read_month, read_index, write_index). 0.80.0 (migrate_records.py): key_report (where convert puts each key), and
convert(..., codes=<CV variants>) adds the codes of reason_from_note and added_codes beside their free fields.
0.120.0: a jobs.json of version 2 (layoutv2.py: the index, jobs/<id>.json, employers.json) is read and written as the
version 1 data below; only the files differ.

jobs.json      {"version": 1, "employers": {name: {the company's own keys}}, "processes": {id: {process, process_of}},
               "jobs": {id: row}}; a row's keys are closed (templates/schemas/jobs.schema.json). employers keeps each
               company of a {companies} tracker, in its order, with its verdict, hits, ties and the rest (a company
               with no job too); every write keeps it as the form's companies hold their keys (0.79.0: sync and
               employer.py decide write them). processes keeps PIPELINE's entries of no job (a same_as may name one:
               track.py writes into the entry it names).
prep/<id>.json {"version": 1, "id", "prep": the prepared job without what the row says, "job": the job's keys with no
               place in the row (earlier, setup, salary_note, pay_posted, ...), "_split": {"same_as_row", "added"}}
               (templates/schemas/prep.schema.json). A row has one only when the job holds prep, earlier or a key
               of "job"; its row's prep_hash is the first 12 hex of the sha256 of the file's bytes.
archive/<yyyy-mm>.jsonl  one line a job (the month of its end date): {"id", "row": its stored row, "prep": its prep
               file's content or null, "end": {"kind", "date"}, "archived": the day}.
archive/index.tsv  a header (INDEX_COLUMNS), then one line a job, in the month files' order: what jobstore's known()
               gives for it; tabs, newlines and backslashes escaped; made from the month files alone.
A file of another shape ends a read with one line, exit 1: "apply/jobs.json is not this plugin's jobs file (version 1
with jobs): move it away"; one that holds version or jobs is this plugin's with a fault: the line names the part.
Example: "apply/jobs.json: employers.Acme is null, not an object: put it right from its last good copy".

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
    report = nl.convert(old_store, "twin/apply")        # {"jobs": 12, "prep": 9, ..., "not_carried": [...]}
"""
import collections
import copy
import datetime
import hashlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layoutv2  # noqa: E402
import recordlib  # noqa: E402
import trackerlib  # noqa: E402

VERSION = 1
PREP_DIR = "prep"
PREP_PATH = re.compile(rf"{PREP_DIR}/([A-Za-z0-9._-]+)\.json")  # fullmatch only
STYLE = (2, "\n", True)  # what recordlib writes for a new file: indent 2, LF, a final newline
# one_verdict (0.85.0): the date employer.py one-verdict merged the companies' verdicts into EMPLOYER_CHECKS
JOBS_TOP = ("version", "_about", "one_verdict", "employers", "processes", "jobs")
PREP_TOP = ("version", "id", "prep", "job", "_split")
# The stored row's keys (closed). Beside design 15's list: company, a {companies} job's own company key (track.py
# set company=), beside its employer; login, an older row's wait site (trackerlib.login_of reads it on the row).
ROW_KEYS = ("employer", "company", "title", "own", "url", "apply_url", "prep_apply_url", "other_urls", "location",
            "country", "mode", "mode_key", "posted", "found", "status", "waits_on", "login", "method", "platform",
            "platform_key", "variant", "cv", "cv_variant", "letter", "grade", "applied", "acknowledged", "repeat_of",
            "process_of", "process", "todo", "needs", "reason", "reason_detail", "unread", "unreviewed", "reopened",
            "prep_hash", "folder", "note", "history", "ends", "stage_answers")
# The resolved keys a flat row (trackerlib.flat_jobs) holds on the old layout too: st.full of a flat row keeps them.
FLAT_KEYS = ("title", "apply_url", "platform", "needs")
# form key -> stored place; a dotted place is inside an object.
RENAMES = {"outcome": "note", "date": "posted", "found_by": "found.by", "search": "found.search",
           "found_date": "found.date", "found_term": "found.term"}
STORED_ONLY = ("employer", "own", "posted", "found", "process_of", "process", "prep_hash", "note")
SAME = tuple(k for k in ROW_KEYS if k not in STORED_ONLY)  # the same name in the form and on the stored row
# found.term (0.89.0): the search term whose page returned the job; ends (0.89.0, a row key): the posting's end date;
# stage_answers (0.89.0, a row key): the model stages' answers of a found job that waits (track.py sync --result).
FOUND = (("found_date", "date"), ("found_by", "by"), ("search", "search"), ("found_term", "term"))
# PIPELINE entry keys (pipeline.schema.json, closed) and where each goes in process.
# by (0.77.0): the outcome's own key in jobs.schema.json (who ended it), carried as mail and why are.
ENTRY_KEYS = ("stage", "date", "reason", "mail", "why", "category", "by", "same_as", "steps", "rejected", "reminder",
              "history", "receipt")
OUTCOME_KEYS = ("date", "reason", "mail", "why", "category", "by", "rejected")
Form = collections.namedtuple("Form", "employer row entry own prep_hash")


class Refused(ValueError):
    """A key, a row or a target convert has no place for: named, nothing written."""


# --- bytes ----------------------------------------------------------------------------------------------------------
def text(data):
    """The file's text as recordlib writes a new file."""
    return recordlib._text(data, STYLE)


def utf8(value, where):
    """recordlib.utf8: a lone surrogate is one line naming where, before any file is written (0.81.1)."""
    return recordlib.utf8(value, where)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:12]


def write(path, data, where=None, sweep=False):
    """Write data whole through a tmp file and a replace; a file already holding the same bytes is left as it is. A
    write or a replace that fails leaves no tmp file. where: the file's name in a fault line (default its own name,
    never the full path). sweep: write_raw's; off by default (0.101.0): its callers (the migration, move_folders,
    convert) hold no record lock, so another writer's tmp file there may be in use."""
    raw = utf8(text(data), where or os.path.basename(path))
    try:
        if read_bytes(path) == raw:
            return raw
    except FileNotFoundError:
        pass
    return write_raw(path, raw, sweep)


BARE_TMP_AGE = 60  # seconds: a bare <file>.tmp this old is a killed writer's (before 0.81.0), not a write this moment
# Windows: another program (a reader, a scanner, Drive's sync, a writer's replace) may hold a file a moment; a read or a
# replace is tried again for about a second, as recordlib._replace does (0.81.0).
TRIES, TRY_GAP = 20, 0.05
_swept = set()  # the folders whose dead tmp files this process removed: each folder once (a migration writes thousands)


def read_bytes(path):
    """A file's bytes; a PermissionError (another program holds the file this moment) tried again for about a second,
    then raised; FileNotFoundError and other faults at once."""
    for n in range(TRIES):
        try:
            with open(path, "rb") as fh:
                return fh.read()
        except PermissionError:
            if n + 1 == TRIES:
                raise
            time.sleep(TRY_GAP)


def sweep_tmp(path):
    """The tmp files of earlier writers in this file's folder that were killed before their replace: <name>.<pid>.tmp
    of another process, and a bare <name>.tmp once BARE_TMP_AGE seconds old (as recordlib's own); each folder once a
    process. Only for a caller that holds the lock of what it writes (jobs.json's, for the prep files and the archive),
    so no other writer's tmp is in use."""
    folder = os.path.dirname(os.path.abspath(path))
    if folder in _swept:
        return
    _swept.add(folder)
    try:
        names = os.listdir(folder)
    except OSError:
        return
    mine = f".{os.getpid()}.tmp"
    for other in names:
        try:
            if not other.endswith(mine) and (re.fullmatch(r".+\.\d+\.tmp", other) or other.endswith(".tmp")
                                             and time.time() - os.path.getmtime(os.path.join(folder, other))
                                             > BARE_TMP_AGE):
                os.remove(os.path.join(folder, other))
        except OSError:
            pass


def write_raw(path, raw, sweep=True):
    """Write raw bytes whole: a tmp file, then a replace (tried again for about a second while another program holds
    the file). A write or a replace that fails leaves no tmp file. sweep: the caller holds the lock of what it writes,
    so a killed writer's tmp files in that folder are removed first (sweep_tmp); a caller with no lock (the
    migration's own folder) passes sweep=False."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if sweep:
        sweep_tmp(path)
    tmp = f"{path}.{os.getpid()}.tmp"  # one tmp file a writer: two writers of one file never share it (0.81.0)
    try:
        with open(tmp, "wb") as fh:
            fh.write(raw)
        for n in range(TRIES):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if n + 1 == TRIES:
                    raise
                time.sleep(TRY_GAP)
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
def jobs_fault(data, shown):
    """The one line for a jobs.json of another shape; "" for this plugin's."""
    other = f"{shown} is not this plugin's jobs file (version {VERSION} with jobs): move it away"
    # "move it away" only for a file that holds neither version nor jobs (0.81.0): one that holds either is this
    # plugin's with a fault, and on a migrated folder moving it away would read the old files, which hold no tracker.
    if not isinstance(data, dict) or ("version" not in data and not isinstance(data.get("jobs"), dict)):
        return other  # also an old {"jobs": [...]} tracker at this path
    version = data.get("version")
    if isinstance(version, int) and not isinstance(version, bool) and version > layoutv2.VERSION:
        # 0.120.0: version 2 is read by layoutv2.py before this check; only a later one is newer than the plugin.
        return (f"{shown} is version {version}: this plugin reads versions {VERSION} and {layoutv2.VERSION}, it is "
                "older than the file: "
                "update it")
    fix = "put it right from its last good copy"
    if version != VERSION or isinstance(version, bool):
        return f"{shown}: version is {json.dumps(version)}, not {VERSION}: {fix}"
    extra = [k for k in data if k not in JOBS_TOP]
    if extra:
        return f"{shown}: {extra[0]} is no part of this plugin's jobs file ({', '.join(JOBS_TOP)}): {fix}"
    if "one_verdict" in data and not (isinstance(data["one_verdict"], str)
                                      and re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["one_verdict"])):
        return f"{shown}: one_verdict is {json.dumps(data['one_verdict'])[:40]}, not a date: {fix}"
    for part in ("jobs", "employers", "processes"):
        if part not in data:
            if part == "jobs":
                return f"{shown}: jobs is missing: {fix}"
            continue
        value = data[part]
        if not isinstance(value, dict):
            return f"{shown}: {part} is {recordlib.type_name(value)}, not an object: {fix}"
        for key, item in value.items():
            if not isinstance(item, dict):
                return f"{shown}: {part}.{key} is {recordlib.type_name(item)}, not an object: {fix}"
    return ""


def read_jobs(path, shown=None):
    """(data, fingerprint) of jobs.json. A file that cannot be read, is no JSON or is not this plugin's ends with one
    line, exit 1, on every read mode."""
    shown = shown or path
    try:
        raw = read_bytes(path)  # a replace this moment by another session: tried again (0.81.0)
    except OSError as problem:
        raise SystemExit(f"{shown} cannot be read: {type(problem).__name__}")
    try:
        data = recordlib._parse(raw)
    except ValueError as problem:
        # Its own records broken (0.77.0): never "move it away", which on a migrated folder would read the old files.
        raise SystemExit(f"{shown} is no valid JSON ({syntax(problem)}): put it right from its last good copy")
    if layoutv2.is_v2(data):  # 0.120.0: the index and its side files give version 1's data (layoutv2.py)
        try:
            data = layoutv2.decode(data, os.path.dirname(os.path.abspath(path)))
        except layoutv2.Fault as problem:
            raise SystemExit(f"{shown}: {problem}")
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
                return f"{shown}: {fault}{ROW_FIX}"
    return ""


ROW_FIX = ": put the row right (records.py check names it)"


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
        raw = read_bytes(path)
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
    an ended one is outcome.kind, approved with no step is approved; a stage it would not give back (pending or
    no-answer written out, or steps with no stage) is process.stage ("" for none). A receipt (0.86.0) is
    process.receipt."""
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
    if stage not in (None, "approved") + trackerlib.WAITING_STAGE + trackerlib.ENDED_STAGE:
        raise Refused(f"{job_id}: PIPELINE stage {stage!r} has no place in process: set one of approved, "
                      + ", ".join(trackerlib.WAITING_STAGE + trackerlib.ENDED_STAGE))
    outcome = {k: rest[k] for k in OUTCOME_KEYS if k in rest}
    if stage in trackerlib.ENDED_STAGE:
        outcome = dict({"kind": stage}, **outcome)
    if outcome:
        process["outcome"] = outcome
    for key in ("reminder", "history", "receipt"):
        if key in rest:
            process[key] = rest[key]
    if stage == "approved" and not steps:
        process["approved"] = True
    elif stage in (None,) + trackerlib.WAITING_STAGE and stage != ("approved" if steps else None):
        # What entry_of would not give back: pending or no-answer written out, steps with no stage.
        process["stage"] = stage or ""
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
    for key in ("reminder", "history", "receipt"):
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


# --- the added codes (0.80.0, the migration: design 15's 4.1, last paragraph), each beside what it reads --------------
WEAK_NOTE = trackerlib.WEAK_FIT  # track.py reopen --weak reads such a note's words: it gets no code
STATUS_CODE = {"closed": "posting-closed", "declined": "person-declined", "failed": "failed"}
# Per code: the value that says "no match" (counted apart in the report).
NO_MATCH = {"reason": "other", "platform_key": "other", "mode_key": "unknown", "cv_variant": "other"}


def reason_from_note(status, note):
    """(code, detail) for an ended row that holds no reason code, by its status and its own note: excluded with a
    note that starts "employer excluded": employer-excluded; closed: posting-closed; declined: person-declined;
    failed: failed. skipped:
      the older "weak fit" note: none (track.py reopen --weak reads a row with no code by its words). Example:
        "weak fit: Go" -> none.
      the fit check's own note (trackerlib.is_fit_note: "fit: ...", or words fit_reason knows): fit_reason's code
        and detail. Example: "a hard gap: on-site" -> fit-hard; "fit: not a high fit (APPLY_FITS=high): Go" ->
        fit-cut-apply-fits, APPLY_FITS.
      any other note: other. Example: "a duplicate" -> other.
    ("", "") for none: a status that is not ended, an excluded row with another note. Every reader of a code (else
    the words) reads the same then: reposts.fit_skip (is_fit_note, 0.80.0), choices.setting_cut, track.py reopen."""
    text = str(note or "").strip()
    if status == "excluded":
        return ("employer-excluded", "") if text.lower().startswith("employer excluded") else ("", "")
    if status in STATUS_CODE:
        return STATUS_CODE[status], ""
    if status != "skipped" or WEAK_NOTE.match(text):
        return "", ""
    if trackerlib.is_fit_note(text):
        return trackerlib.fit_reason(text)
    return "other", ""


def added_codes(job, variants):
    """{key: value} of the codes a merged job in the {companies} form (its note in outcome) lacks, each made from
    the free field beside it, as track.py makes them: reason (and reason_detail) of an ended row by reason_from_note;
    platform_key by trackerlib.platform_key of its platform (the row's, else its prep's); mode_key by
    trackerlib.mode_key of its mode, else work_mode, else its setup (its own, else its prep's); cv_variant by
    trackerlib.cv_variant of its prep's variant, else its cv_pdf, else its cv (not "none"), against variants
    (trackerlib.cv_variants). A key the job holds, or whose free field is empty, is not added. Example: platform
    "Workday" and no platform_key -> {"platform_key": "workday"}."""
    prep = job.get("prep") if isinstance(job.get("prep"), dict) else {}
    out = {}
    if not job.get("reason") and trackerlib.is_ended(job.get("status") or ""):
        code, detail = reason_from_note(job.get("status"), job.get("outcome"))
        if code:
            out["reason"] = code
            if detail and not job.get("reason_detail"):
                out["reason_detail"] = detail
    sources = {"platform_key": (job.get("platform"), prep.get("platform")),
               "mode_key": (job.get("mode"), job.get("work_mode"), job.get("setup"), prep.get("setup")),
               "cv_variant": (prep.get("variant"), prep.get("cv_pdf"), job.get("cv") if job.get("cv") != "none"
                              else "")}
    for key, texts in sources.items():
        text = next((t for t in texts if isinstance(t, str) and t.strip()), "")
        if key in job or not text:
            continue
        out[key] = trackerlib.platform_key(text) if key == "platform_key" else trackerlib.mode_key(text) \
            if key == "mode_key" else trackerlib.cv_variant(text, variants)
    return out


def key_report(st_old):
    """[(part, key, place, count)] of every key an old-layout store holds, sorted, as convert places it: part job (a
    job's keys in the {companies} form: a {jobs} row's note is its outcome there, its company the employer), company
    (a company's own keys), tracker (the file's top keys), pipeline (an entry's keys; the file's "_" lines); place:
    row, prep (the prep file's prep), job (the prep file's job part), employer, employers (jobs.json's employers
    part), process, top (jobs.json's top), not carried (PIPELINE's "_" lines: in its .bak only), none (no place:
    convert refuses it). Key names and counts only, never a value."""
    counts = collections.Counter()
    tracker = st_old.tracker()
    shape = st_old.company_shape
    for key in tracker:
        counts[("tracker", key, "top" if key in (("companies", "_about") if shape else ("jobs", "_about"))
                else "none")] += 1
    if shape:
        path = recordlib.path(st_old.env, "tracker")
        for company in tracker.get("companies") or []:
            if isinstance(company, dict):
                full = trackerlib.expand_company(path, company)
                for key in full:
                    if key not in ("name", "jobs", trackerlib.DETAILS):
                        counts[("company", key, "employers")] += 1
    for _, row in st_old.pairs("all"):
        job = {k: v for k, v in st_old.full(row).items() if k != trackerlib.DETAILS}
        if not shape:
            job = swapped(job, both=True)
        for key in job:
            place = "employer" if not shape and key == "company" else "prep" if key == "prep" else \
                "row" if key in PLACED else "job"
            counts[("job", key, place)] += 1
    for key, entry in (st_old.pipeline("all") or {}).items():
        if key.startswith("_"):
            counts[("pipeline", key, "not carried")] += 1
            continue
        for part in entry if isinstance(entry, dict) else []:  # an entry that is no object: convert's own refusal
            counts[("pipeline", part, "process" if part in ENTRY_KEYS else "none")] += 1
    return sorted((part, key, place, n) for (part, key, place), n in counts.items())


def convert(st_old, target, codes=None):
    """Write every job of an old-layout store as jobs.json and prep/<id>.json into target (a records folder). It never
    writes into the folder it reads and never deletes. A target file it would write that already holds other bytes is
    refused (the same bytes are left as they are: a second run equals the first). A key, a row or a target it has no
    place for raises Refused, naming it, before any write. Returns the counts and the parts not carried (PIPELINE's
    _about line). codes (0.80.0, the migration): the CV variants (trackerlib.cv_variants) for added_codes, whose
    codes each row then holds beside its free fields; the report then also gives "codes" ({key: added}, and "<key>
    <no match value>" for those that matched nothing, "reason left" for an ended row given none) and "added" ({id:
    [keys]})."""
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
    counted, added = collections.Counter(), {}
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
        if codes is not None:
            more = added_codes(job, codes)
            if not job.get("reason") and trackerlib.is_ended(job.get("status") or "") and "reason" not in more:
                counted["reason left"] += 1
            for key, value in more.items():
                counted[key] += 1
                if NO_MATCH.get(key) == value:
                    counted[f"{key} {value}"] += 1
            if more:
                job.update(more)
                added[job_id] = list(more)
        form, prep_file = split_one(job_id, employer, job)
        if job_id in pipeline:
            form = form._replace(entry=copy.deepcopy(pipeline[job_id]))
        if prep_file is not None:
            form = form._replace(prep_hash=digest(utf8(text(prep_file), prep_rel(job_id))))
            preps[job_id] = prep_file
        jobs[job_id] = to_stored(form)
    processes = {k: item_of(v, k) for k, v in pipeline.items() if not k.startswith("_") and k not in jobs}
    if processes:
        data["processes"] = processes
    data["jobs"] = jobs
    files = {prep_path(target, job_id): utf8(text(p), prep_rel(job_id)) for job_id, p in preps.items()}
    files[os.path.join(target, "jobs.json")] = utf8(text(data), "jobs.json")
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
    report = {"jobs": len(jobs), "prep": len(preps), "employers": len(data.get("employers") or {}),
              "entries": sum(1 for r in jobs.values() if "process" in r or "process_of" in r),
              "processes": len(processes), "not_carried": [f"PIPELINE {k}" for k in pipeline if k.startswith("_")]}
    if codes is not None:
        report.update(codes=dict(counted), added=added)
    return report


# --- writing (0.77.0): jobstore.NewStore's put, add, save, save_pipeline and plan -------------------------------------
# The form keys a row holds itself; a row changed in place with another key (prep, setup, ...) is split again.
FORM_KEYS = set(SAME) | set(RENAMES) | {"id", trackerlib.DETAILS}


WRITE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # fullmatch: a prep file's name; no "..", "/", ".x"
# A stored row's parts the form holds; another key, there or inside found, own or process, has no place (unplaced).
FOUND_KEYS = tuple(part for _, part in FOUND)
PROCESS_KEYS = ("steps", "outcome", "reminder", "history", "approved", "stage", "receipt")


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
    healed by the next. note: one line when the file there is no JSON (it is written anew), else "". A file that
    cannot be read (held by another program past read_bytes' second) ends in one line, before any file is written."""
    path = prep_path(records, job_id)
    try:
        held = read_bytes(path)
    except FileNotFoundError:
        held = None
    except OSError as problem:
        raise SystemExit(f"{prep_rel(job_id)} cannot be read: {type(problem).__name__}: nothing written")
    note = ""
    if held is not None:
        try:
            if canonical(recordlib._parse(held)) == canonical(content):
                return path, None, digest(held), ""
        except ValueError as problem:
            note = f"{prep_rel(job_id)} was no valid JSON ({syntax(problem)}): written anew from the job's prep"
    raw = utf8(text(content), prep_rel(job_id))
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


def save(env, base, old, new, preps, script, ids=(), was=None, others=(), held=None, away=()):
    """Write a change of the new layout, and the other records written with it, as one step under the lock of every
    file (0.84.0), in the order of design 15's 2.7: the base of jobs.json checked (STALE, exit 3); the changed rows
    checked against the schema (REFUSED, exit 1); jobs.json's text encoded; recordlib.checked of jobs.json and others
    ([(kind, data, base, ids)]: each base, change and encoding); cut_short (REFUSED, exit 1); a fault so far writes no
    file. Then each prep file whose content changed (tmp plus replace), then recordlib.written: jobs.json (one
    change-log line naming apply/jobs.json and the changed ids; equal data: no write), then others, in their order.
    Returns the new fingerprints, jobs.json's first. was: {id: archived row} of the jobs taken back (0.81.1): each is
    checked only where the command changed it. held: {id: stored row} cut_short reads (default: old's rows); away:
    the ids whose prep this write takes away (a row staged with no prep). A fault of a prep file's write, or of a
    record's after it, is one line naming the files already written (recordlib.not_written: held open, STALE, exit 3;
    else exit 1), never "nothing written".
    A cut between a prep file and jobs.json leaves a prep file newer than its row: every read goes on, records.py
    check names it (prep), the command run again heals it, and a write that would replace that file is refused
    (cut_short). A command that writes the job with the prep content the file already holds takes the file, whoever
    was cut: it cannot be told from the cut command run again; the file's content is never lost, the cut command's
    row change (a status, a note, a history line) can be."""
    recordlib.at_home(env)
    path = recordlib.path(env, "jobs")
    # One writer at a time (0.81.0): the base check and the last file are one step; another writer waits, then STALE.
    with recordlib.locked(env, path, *(recordlib.path(env, kind) for kind, *_ in others)):
        recordlib.check_base(env, "jobs", base)
        if new != old:
            problems, _ = recordlib.diff("jobs", old, new, was)
            if problems:
                for problem in problems:
                    sys.stderr.write(f"REFUSED: {recordlib.shown(env, path)}: {problem}\n")
                raise SystemExit(1)
        # jobs.json's text before the first prep file (0.81.1: a lone surrogate in a row refused jobs.json after its
        # prep file was written): one line, nothing written.
        utf8(text(new), recordlib.shown(env, path))
        plans = recordlib.checked(env, [("jobs", new, base, ids, was)] + list(others))
        touched = {i: p for i, (p, raw, _) in preps.items() if raw is not None}
        touched.update({i: prep_path(os.path.dirname(path), i) for i in away if i not in touched})
        cut = cut_short(touched, (old.get("jobs") or {}) if held is None else held)
        if cut:
            raise Refused(cut_line(cut))
        done = []  # the prep files written: a fault after the first names them (0.84.0)
        for prep_file, raw, note in preps.values():
            if note:
                print(note, file=sys.stderr)
            if raw is not None:
                try:
                    write_raw(prep_file, raw)
                except OSError as problem:
                    recordlib.not_written(env, prep_file, problem, done)
                done.append(prep_file)
        return recordlib.written(env, plans, script, done)


def cut_short(touched, held):
    """The ids, in order, of the jobs whose prep file this write would replace or take away (touched: {id: the file's
    path}; replaced: raw bytes from prep_bytes; taken away: a row staged with no prep) while the job's stored row (held)
    holds a prep_hash and the file there is JSON whose bytes do not give it: a write cut between the file and
    jobs.json, or a hand edit (0.84.0). Not one: the same content again (no bytes: the cut command run again), no
    stored row or no prep_hash (a file no row names), a file that is no JSON (written anew with its note), no file,
    a prep taken away while the file gives the row's hash."""
    out = []
    for job_id, path in touched.items():
        want = (held.get(job_id) or {}).get("prep_hash") if isinstance(held.get(job_id), dict) else None
        if not want:
            continue
        try:
            on_disk = read_bytes(path)
            recordlib._parse(on_disk)
        except (OSError, ValueError):
            continue
        if digest(on_disk) != want:
            out.append(job_id)
    return out


def cut_line(ids):
    """The refusal of cut_short's jobs, after "REFUSED: apply/jobs.json: ". Example: "J7: its prep file holds a change
    its row lacks (a write cut short, or a hand edit): run the cut command again, or records.py prep J7 keep
    (records.py check)"."""
    if len(ids) == 1:
        return (f"{ids[0]}: its prep file holds a change its row lacks (a write cut short, or a hand edit): run the "
                f"cut command again, or records.py prep {ids[0]} keep (records.py check)")
    return (f"{', '.join(ids)}: their prep files hold a change their rows lack (a write cut short, or a hand edit): "
            "run the cut command again, or records.py prep <id> keep for each (records.py check)")


def kept_line(ids):
    """The refusal of a take-back whose prep file the sweep kept, its content not the archive line's (0.101.0), after
    "REFUSED: apply/jobs.json: ". Example: "J7: prep/J7.json not the archive line's prep (records.py archive kept the
    file): move it away to take the job back with its archived prep; nothing written"."""
    return (f"{', '.join(ids)}: {', '.join(prep_rel(i) for i in ids)} not the archive line's prep (records.py archive "
            "kept the file): move it away to take the job back with its archived prep; nothing written")


# --- the archive (0.78.0): ended jobs out of jobs.json ----------------------------------------------------------------
ARCHIVE_DIR = "archive"
INDEX = "index.tsv"
# The index's columns: design 15's 2.4, and company (the company a flat row names: a {companies} job's own company
# key, else its employer), own_title, apply_url (the flat row's), in_pipeline, and stage and stage_date (the PIPELINE
# entry's own stage and date: records.py q outcomes), which jobstore's known() gives too.
INDEX_COLUMNS = ("id", "employer", "company", "title", "own_title", "url", "apply_url", "end_kind", "end_date", "file",
                 "status", "reason", "reason_detail", "applied", "grade", "repeat_of", "search", "last", "in_pipeline",
                 "stage", "stage_date", "urls")
NO_DATE = "0000-00-00"
NOT_INDEX = f"{ARCHIVE_DIR}/{INDEX} is not this plugin's archive index: records.py archive --reindex makes it again"
KEEP_DAYS = 7  # a sent job's outcome this many days old or newer keeps the job live
MONTH_FILE = re.compile(r"(\d{4}-\d{2})\.jsonl")  # fullmatch
MONTH_REL = re.compile(r"archive/\d{4}-\d{2}\.jsonl")  # fullmatch: an index row's file cell
LINE_KEYS = ("id", "row", "prep", "end", "archived")
ESCAPES = (("\\", "\\\\"), ("\t", "\\t"), ("\n", "\\n"), ("\r", "\\r"))
MISSING_INDEX = (f"{ARCHIVE_DIR}/{INDEX} is missing while {ARCHIVE_DIR}/ holds month files: records.py archive "
                 "--reindex makes it again")
CONFLICT = ("archive: {} is live and archived with different rows: neither is changed -> two jobs under one id, or an "
            "index that was lost: compare them by hand, keep the right one, remove the other by hand (its row in "
            "jobs.json, or its line in the month file), then records.py archive --reindex")
HELD_PREP = ("archive: {} is live and archived, and its prep file does not give its row's prep_hash: neither is "
             "changed -> compare the prep file with its archive line by hand (records.py check)")


def archive_dir(records):
    return os.path.join(records, ARCHIVE_DIR)


def month_path(records, month):
    return os.path.join(records, ARCHIVE_DIR, f"{month}.jsonl")


def index_path(records):
    return os.path.join(records, ARCHIVE_DIR, INDEX)


def month_rel(month):
    return f"{ARCHIVE_DIR}/{month}.jsonl"


def month_of_file(rel):
    """The month of an index row's file. Example: "archive/2026-11.jsonl" -> "2026-11"."""
    return rel[len(ARCHIVE_DIR) + 1:-len(".jsonl")]


def _dates(stored):
    return [str(h["date"])[:10] for h in stored.get("history") or [] if isinstance(h, dict)
            and trackerlib.ISO_DATE.fullmatch(str(h.get("date") or "")[:10])]


def end_of(stored, form_row, pipeline):
    """(kind, date) of an ended job: the outcome's kind and date (trackerlib.ended), else its status; the date: the
    outcome's, else the date of the last history row with the row's status, else the newest history date, else
    0000-00-00. ("", "") for a job that is not ended."""
    kind, date = trackerlib.ended(form_row, pipeline)
    if not kind:
        return "", ""
    if not trackerlib.ISO_DATE.fullmatch(str(date or "")):
        same = [str(h["date"])[:10] for h in stored.get("history") or [] if isinstance(h, dict)
                and h.get("status") == stored.get("status")
                and trackerlib.ISO_DATE.fullmatch(str(h.get("date") or "")[:10])]
        date = same[-1] if same else max(_dates(stored), default=NO_DATE)
    return kind, date


def paired(data):
    """The ids of the jobs in a process_of pair: a row that has process_of, and every id a row or a processes item
    names by process_of. Such a job is never swept (0.78.0): the pair is read from one file."""
    out = set()
    for job_id, row in list((data.get("jobs") or {}).items()) + list((data.get("processes") or {}).items()):
        if isinstance(row, dict) and row.get("process_of"):
            out |= {job_id, str(row["process_of"])}
    return out


def archivable(data, today):
    """{job id: (end kind, end date)} of the live rows a sweep moves: a row whose status is ended (skipped, excluded,
    failed, closed, declined), and a submitted row whose outcome (an ended PIPELINE stage) is older than KEEP_DAYS
    days by its outcome's date, else by its newest history date (no valid date: it stays live); none with a to-do
    (the export keeps a to-do set after the end), a hiring step to come (records.py q steps reads the live jobs) or a
    part in a process_of pair (paired)."""
    rows = data.get("jobs") or {}
    pipeline = form_pipeline(data)
    cutoff = (datetime.date.fromisoformat(today) - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    pairs = paired(data)
    out = {}
    for job_id, stored in rows.items():
        entry = trackerlib.pipeline_entry(pipeline, job_id)
        coming = entry.get("stage") not in trackerlib.ENDED_STAGE and any(
            isinstance(s, dict) and not trackerlib.step_closed(s) for s in entry.get("steps") or [])
        if stored.get("todo") or coming or job_id in pairs:
            continue
        form_row = to_form(job_id, stored).row
        kind, date = end_of(stored, form_row, pipeline)
        status = stored.get("status") or ""
        if kind and trackerlib.is_ended(status):
            out[job_id] = (kind, date)
        elif kind in trackerlib.ENDED_STAGE and status == "submitted":
            said = trackerlib.ended(form_row, pipeline)[1]
            when = said if trackerlib.ISO_DATE.fullmatch(str(said or "")) else max(_dates(stored), default="")
            if when and when < cutoff:
                out[job_id] = (kind, date)
    return out


def related(line_row, live_row):
    """True when a live row is an archive line's own row or its continuation (a take-back written, its line not yet
    dropped): the stored rows equal, or the line's history is not empty and a prefix of the live row's. Example: a
    found row added again under the id of a skipped job with no history is not related."""
    if line_row == live_row:
        return True
    one, two = line_row.get("history") or [], live_row.get("history") or []
    return isinstance(one, list) and isinstance(two, list) and bool(one) and len(one) <= len(two) \
        and two[:len(one)] == one


def line_text(line):
    return json.dumps(line, ensure_ascii=False)


def month_bytes(lines, month=None):
    """A month file's bytes; a lone surrogate is one line naming archive/<month>.jsonl (recordlib.utf8)."""
    return utf8("".join(line_text(line) + "\n" for line in lines),
                month_rel(month) if month else f"{ARCHIVE_DIR}/ (a month file)")


def release_check(records, taken, gives=None):
    """Before a take-back writes jobs.json (0.81.1): the files release will write, as release_plan gives them, encoded
    (each month it rewrites, the index without the taken rows), so a lone surrogate there ends in one line, nothing
    written. taken and gives: release_plan's."""
    _, months_, index = release_plan(records, taken, gives)
    for month, (_, _, keep) in months_.items():
        month_bytes(keep, month)
    if index is not None:
        index_bytes(index[0])


def line_fault(line, rel, n):
    """The one line for an archive line of another shape; "" for this plugin's."""
    good = (isinstance(line, dict) and all(k in LINE_KEYS for k in line) and isinstance(line.get("id"), str)
            and WRITE_ID.fullmatch(line["id"]) and isinstance(line.get("row"), dict)
            and (line.get("prep") is None or isinstance(line["prep"], dict)) and isinstance(line.get("end"), dict))
    return "" if good else (f"{rel} line {n} is not this plugin's archive line (id, row, prep, end, archived): put it "
                            "right from its last good copy")


def read_month_raw(records, month):
    """(lines, raw bytes) of archive/<month>.jsonl: [{"id", "row", "prep", "end", "archived"}] in order; ([], None)
    for a missing file. One that cannot be read, or a line that is not UTF-8, no JSON or not this plugin's, ends with
    one line."""
    rel = month_rel(month)
    try:
        raw = read_bytes(month_path(records, month))
    except FileNotFoundError:
        return [], None
    except OSError as problem:
        raise SystemExit(f"{rel} cannot be read: {type(problem).__name__}")
    out = []
    for n, part in enumerate(raw.split(b"\n"), 1):
        try:
            text_line = part.decode("utf-8-sig" if n == 1 else "utf-8")  # a BOM an editor added (0.101.0)
        except UnicodeDecodeError:
            raise SystemExit(f"{rel} line {n} is no valid JSON (not UTF-8 text): put it right from its last good copy")
        if not text_line.strip():
            continue
        try:
            line = json.loads(text_line)
        except ValueError as problem:
            raise SystemExit(f"{rel} line {n} is no valid JSON ({syntax(problem)}): put it right from its last good "
                             "copy")
        # Its row's parts of another shape (0.101.0: a traceback in to_form or entry_of), as read_jobs checks a row.
        fault = line_fault(line, rel, n) or rows_fault({"jobs": {line["id"]: line["row"]}}, f"{rel} line {n}") \
            .replace(ROW_FIX, ": put it right from its last good copy")
        if fault:
            raise SystemExit(fault)
        out.append(line)
    return out, raw


def read_month(records, month):
    return read_month_raw(records, month)[0]


def months(records):
    """The month names of the archive files there, in order. Example: ["0000-00", "2026-10", "2026-11"]."""
    try:
        names = os.listdir(archive_dir(records))
    except (FileNotFoundError, NotADirectoryError):
        return []
    return sorted(m.group(1) for m in map(MONTH_FILE.fullmatch, names) if m)


def known_of(job_id, line, month):
    """The index row of an archive line (INDEX_COLUMNS): what jobstore's known() gives for the job, from the line
    alone."""
    stored = line["row"]
    form = to_form(job_id, stored)
    employer = form.employer
    flat = trackerlib.flat_jobs({"companies": [{"name": employer, "jobs": [form.row]}]})[0]
    history = form.row.get("history") or []
    last = history[-1] if history and isinstance(history[-1], dict) else {}
    end, entry = line.get("end") or {}, form.entry or {}
    return {"id": job_id, "employer": employer, "company": flat.get("company", ""), "title": flat.get("title", ""),
            "own_title": (form.own or {}).get("title") or form.row.get("title") or "", "url": flat.get("url", ""),
            "apply_url": flat.get("apply_url", ""),
            "end_kind": str(end.get("kind") or ""), "end_date": str(end.get("date") or ""),
            "file": month_rel(month), "status": flat.get("status", ""), "reason": flat.get("reason", ""),
            "reason_detail": flat.get("reason_detail", ""), "applied": flat.get("applied", ""),
            "grade": flat.get("grade", ""), "repeat_of": flat.get("repeat_of", ""), "search": flat.get("search", ""),
            "last": str(last.get("date") or "")[:10], "in_pipeline": form.entry is not None,
            "stage": str(entry.get("stage") or ""), "stage_date": str(entry.get("date") or "")[:10],
            "urls": trackerlib.job_urls(flat)}


def _cell(value):
    if value is None:
        value = ""
    elif isinstance(value, bool):
        value = "yes" if value else ""
    elif not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False)
    for plain, escaped in ESCAPES:
        value = value.replace(plain, escaped)
    return value


def _uncell(text_cell):
    return re.sub(r"\\(.)", lambda m: {"t": "\t", "n": "\n", "r": "\r"}.get(m.group(1), m.group(1)), text_cell)


def index_text(rows):
    """The index file's text (index_bytes encodes it; a reader compares texts, records.py check)."""
    lines = ["\t".join(INDEX_COLUMNS)] + ["\t".join(_cell(r[c]) for c in INDEX_COLUMNS) for r in rows]
    return "\n".join(lines) + "\n"


def index_bytes(rows):
    return utf8(index_text(rows), f"{ARCHIVE_DIR}/{INDEX}")


def index_of(by_month):
    """The index rows of {month: lines}, the months in order, each file's lines in its order."""
    return [known_of(line["id"], line, month) for month in sorted(by_month) for line in by_month[month]]


def read_index(records):
    """The index rows (INDEX_COLUMNS, in_pipeline a bool, urls a list), in the file's order; [] when there is no
    index. One that cannot be read, is not UTF-8 or of another shape ends with one line."""
    rel = f"{ARCHIVE_DIR}/{INDEX}"
    fault = NOT_INDEX
    try:
        raw = read_bytes(index_path(records)).decode("utf-8")
    except FileNotFoundError:
        return []
    except UnicodeDecodeError:
        raise SystemExit(fault)
    except OSError as problem:
        raise SystemExit(f"{rel} cannot be read: {type(problem).__name__}")
    lines = [ln for ln in raw.split("\n") if ln]
    if not lines or lines[0].split("\t") != list(INDEX_COLUMNS):
        raise SystemExit(fault)
    out = []
    for ln in lines[1:]:
        cells = [_uncell(c) for c in ln.split("\t")]
        if len(cells) != len(INDEX_COLUMNS):
            raise SystemExit(fault)
        row = dict(zip(INDEX_COLUMNS, cells))
        row["in_pipeline"] = row["in_pipeline"] == "yes"
        try:
            row["urls"] = json.loads(row["urls"])
        except ValueError:
            raise SystemExit(fault)
        out.append(row)
    return out


def write_index_rows(records, rows, held=False):
    """index.tsv as these rows, written when its bytes differ, then read back. held: the bytes the caller read (a
    take-back's release); a file that is no longer those bytes is STALE (exit 3), nothing written."""
    raw = index_bytes(rows)
    path = index_path(records)
    try:
        now = read_bytes(path)
    except FileNotFoundError:
        now = None
    if held is not False and now != held:
        sys.stderr.write(f"STALE: {ARCHIVE_DIR}/{INDEX} changed since it was read: run the command again\n")
        raise SystemExit(recordlib.STALE_EXIT)
    if now == raw:
        return raw
    write_raw(path, raw)
    if read_bytes(path) != raw:
        raise SystemExit(f"{ARCHIVE_DIR}/{INDEX} read back differs from what was written: nothing more written")
    return raw


def write_index(records, by_month):
    """index.tsv made from the month files' lines alone."""
    return write_index_rows(records, index_of(by_month))


def write_month(records, month, lines, held):
    """archive/<month>.jsonl as these lines, written when its bytes differ (a month with no line left: its file is
    written empty, never deleted), then read back and compared line by line. held: the bytes the caller read (None:
    no file); a file that is no longer those bytes is STALE (exit 3), nothing written."""
    raw = month_bytes(lines, month)
    path = month_path(records, month)
    try:
        now = read_bytes(path)
    except FileNotFoundError:
        now = None
    if now != held:
        sys.stderr.write(f"STALE: {month_rel(month)} changed since it was read: run the command again\n")
        raise SystemExit(recordlib.STALE_EXIT)
    if now != raw:
        write_raw(path, raw)
    if read_month(records, month) != json.loads(json.dumps(lines)):
        raise SystemExit(f"{month_rel(month)} read back differs from what was written: nothing more written")


def read_months(records):
    return {month: read_month(records, month) for month in months(records)}


def prep_for_line(records, job_id, prep_hash):
    """(the prep file's content, "") when its bytes give prep_hash and are the text write() gives its content (so a
    take-back writes the same bytes); else (None, why)."""
    try:
        raw = read_bytes(prep_path(records, job_id))
    except OSError as problem:
        return None, f"its prep file cannot be read ({type(problem).__name__})"
    if digest(raw) != prep_hash:
        return None, "its prep file does not match its row's prep_hash (records.py check)"
    try:
        content = recordlib._parse(raw)
    except ValueError:
        return None, "its prep file is no valid JSON"
    if prep_fault(content, job_id) or text(content).encode("utf-8") != raw:
        return None, f"its prep file is not in the form this plugin writes: records.py prep {job_id} keep writes it so"
    return content, ""


def prep_files(records):
    """The ids of the prep files there, in order."""
    try:
        return sorted(n[:-len(".json")] for n in os.listdir(os.path.join(records, PREP_DIR)) if n.endswith(".json"))
    except (FileNotFoundError, NotADirectoryError):
        return []


def removable(records, job_id, line):
    """True when the archive line read back holds the prep file's content and its row the file's hash: the file
    may go."""
    try:
        raw = read_bytes(prep_path(records, job_id))
        held = recordlib._parse(raw)
    except (OSError, ValueError):
        return False
    return line.get("prep") is not None and canonical(held) == canonical(line["prep"]) \
        and digest(raw) == (line.get("row") or {}).get("prep_hash")


def lost_ids(index, by_month, live):
    """{id: file} of the index's jobs that are not live and that no month file holds (a month file missing or cut
    short): the index is their one pointer."""
    held = {line["id"] for lines in by_month.values() for line in lines}
    return {r["id"]: r["file"] for r in index if r["id"] not in live and r["id"] not in held}


def lost_line(lost):
    return (f"archive: {', '.join(sorted(lost))} {'is' if len(lost) == 1 else 'are'} in {ARCHIVE_DIR}/{INDEX} but in "
            f"no month file ({', '.join(sorted(set(lost.values())))}): put the month file back from its last good "
            f"copy; to give those jobs up, remove {ARCHIVE_DIR}/{INDEX} by hand first: nothing written")


def twice(by_month):
    """The ids on two (or more) archive lines, in order."""
    seen, out = set(), []
    for month in sorted(by_month):
        for line in by_month[month]:
            if line["id"] in seen and line["id"] not in out:
                out.append(line["id"])
            seen.add(line["id"])
    return out


def file_gives(records, job_id, prep_hash):
    """True when the job's prep file on disk gives prep_hash."""
    try:
        return digest(read_bytes(prep_path(records, job_id))) == prep_hash
    except OSError:
        return False


def undated(data):
    """The ids of the sent jobs whose outcome has no valid date and whose history has none: archivable keeps them live
    (no age can be told); a sweep names them."""
    rows = data.get("jobs") or {}
    pipeline = form_pipeline(data)
    out = []
    for job_id, stored in rows.items():
        form_row = to_form(job_id, stored).row
        kind, said = trackerlib.ended(form_row, pipeline)
        if stored.get("status") == "submitted" and kind in trackerlib.ENDED_STAGE \
                and not trackerlib.ISO_DATE.fullmatch(str(said or "")) and not _dates(stored):
            out.append(job_id)
    return out


def archive(env, data, base, records, today, script, before_write=None, before_remove=None):
    """The sweep (design 15, 2.6 and 2.7 row 4), in this order: the index and the month files read; the base of
    jobs.json checked (STALE, exit 3: no file written); a job the index names that is not live and no month file holds
    ends the sweep in one line, exit 1, nothing written (lost_line); each prep file written again from the line of a
    live job that lost it (below); each month file with its lines (a moved job's row, its prep file's content, its
    end, the day), each STALE when it moved since it was read, read back; index.tsv made from the month files alone,
    read back; jobs.json without the moved rows (one change-log line naming them; every other row as stored); the
    base of jobs.json checked again; then each prep file of a job archived and not live as of that check, removed only
    when its line read back holds the same content. A line of a job live in jobs.json is dropped when the live row is
    its row or its continuation (related) and, when the line holds a prep and the row a prep_hash, the prep file on
    disk gives that hash; one whose prep file is gone, while the line's prep in this plugin's text gives the
    hash, gets its prep file written again from the line first ("restored"); otherwise neither is changed (conflicts,
    or held_prep: exit 1). A job whose prep file does not match its row is kept live and named. An id on two lines
    keeps both. Returns the report: {"moved": {id: month}, "kept": {id: why}, "dropped", "removed", "held" (prep
    files of archived jobs kept), "unremoved" (prep files that could not be removed now), "orphans" (prep files no
    row and no line names), "conflicts", "held_prep", "restored", "twice", "undated": [ids]}."""
    live = data.get("jobs") or {}
    moving = archivable(data, today)
    kept, contents = {}, {}
    for job_id in list(moving):
        stored = live[job_id]
        if stored.get("prep_hash"):
            content, why = prep_for_line(records, job_id, stored["prep_hash"])
            if why:
                kept[job_id] = why
                del moving[job_id]
                continue
            contents[job_id] = content
        if id_fault(job_id):
            kept[job_id] = "its id is no file name"
            del moving[job_id]
    index = read_index(records)
    held = {month: read_month_raw(records, month) for month in months(records)}
    if before_write:
        before_write()
    recordlib.check_base(env, "jobs", base)
    lost = lost_ids(index, {m: v[0] for m, v in held.items()}, live)
    if lost:
        raise SystemExit(lost_line(lost))
    every = [line for lines, _ in held.values() for line in lines]
    conflicts = sorted({ln["id"] for ln in every if ln["id"] in live and not related(ln["row"], live[ln["id"]])})
    restore, held_prep = {}, []
    for line in every:
        job_id = line["id"]
        want = (live.get(job_id) or {}).get("prep_hash")
        if job_id not in live or job_id in conflicts or line.get("prep") is None or not want \
                or file_gives(records, job_id, want):
            continue
        raw = utf8(text(line["prep"]), prep_rel(job_id))
        if not os.path.exists(prep_path(records, job_id)) and digest(raw) == want \
                and not prep_fault(line["prep"], job_id):
            restore[job_id] = raw
        elif job_id not in held_prep:
            held_prep.append(job_id)
    for job_id in conflicts + held_prep:
        moving.pop(job_id, None)
    by_month, dropped = {}, []
    for month, (lines, _) in held.items():
        keep = []
        for line in lines:
            if line["id"] in live and line["id"] not in conflicts and line["id"] not in held_prep:
                if line["id"] not in moving and line["id"] not in dropped:
                    dropped.append(line["id"])
                continue
            keep.append(line)
        by_month[month] = keep
    moved = {}
    for job_id, (kind, date) in moving.items():
        line = {"id": job_id, "row": copy.deepcopy(live[job_id]), "prep": contents.get(job_id),
                "end": {"kind": kind, "date": date}, "archived": today}
        month = date[:7]
        by_month.setdefault(month, []).append(line)
        moved[job_id] = month
    # Every file's text before the first write (0.81.1): a lone surrogate in a line, an index cell or a row of
    # jobs.json is one line, and nothing is written (before, the month file was written and the index ended in a
    # traceback).
    for month in by_month:  # the months this sweep writes (below), not the others it read
        if by_month[month] != held.get(month, ([], None))[0] or held.get(month, ([], None))[1] is None:
            month_bytes(by_month[month], month)
    index_bytes(index_of(by_month))
    if moving:
        utf8(text(dict(data, jobs={k: v for k, v in live.items() if k not in moving})),
             recordlib.shown(env, recordlib.path(env, "jobs")))
    # A file that cannot be written or read back now (0.101.0: a traceback mid-sweep) is one line naming the files
    # written before it (recordlib.not_written: held open, STALE, exit 3; else exit 1); the sweep run again goes on.
    done = []

    def step(path, act):
        try:
            result = act()
        except OSError as problem:
            recordlib.not_written(env, path, problem, done)
        done.append(path)
        return result

    def restored(job_id, raw):
        write_raw(prep_path(records, job_id), raw)
        if read_bytes(prep_path(records, job_id)) != raw:
            raise SystemExit(f"{prep_rel(job_id)} read back differs from what was written: nothing more written")

    for job_id, raw in restore.items():  # before its line goes: the prep content is then in the prep file again
        step(prep_path(records, job_id), lambda: restored(job_id, raw))
    for month in sorted(by_month):
        lines, raw = held.get(month, ([], None))
        if by_month[month] != lines or raw is None:
            step(month_path(records, month), lambda: write_month(records, month, by_month[month], raw))
    back = read_months(records)
    if back or os.path.exists(index_path(records)):  # a folder that never archived a job gets no archive folder
        step(index_path(records), lambda: write_index(records, back))
    now = base
    if moving:
        new = dict(data, jobs={k: v for k, v in live.items() if k not in moving})
        now = recordlib.written(env, recordlib.checked(env, [("jobs", new, base, sorted(moving))]), script, done)[0]
    if before_remove:
        before_remove()
    # The live ids as of this second check decide each removal: a take-back written since the first check (another
    # session) keeps its prep file.
    recordlib.check_base(env, "jobs", now)
    current = recordlib.load(env, "jobs")[0].get("jobs") or {}
    lines = {}
    for ls in back.values():
        for line in ls:
            lines.setdefault(line["id"], line)
    named = {i for i, row in current.items() if isinstance(row, dict) and row.get("prep_hash")}
    removed, kept_files, orphans, unremoved = [], [], [], []
    for job_id in prep_files(records):
        if job_id in named:
            continue
        if job_id in lines and job_id not in current:
            if removable(records, job_id, lines[job_id]):
                try:
                    os.remove(prep_path(records, job_id))
                except OSError:  # held by another program: the next sweep removes it (0.101.0)
                    unremoved.append(job_id)
                    continue
                removed.append(job_id)
            else:
                kept_files.append(job_id)
        else:
            orphans.append(job_id)
    return {"moved": moved, "kept": kept, "dropped": dropped, "removed": removed, "held": kept_files,
            "unremoved": unremoved, "orphans": orphans, "conflicts": conflicts, "held_prep": held_prep,
            "restored": sorted(restore), "twice": twice(back), "undated": undated(data)}


def reindex(records, live):
    """index.tsv made again from the month files alone; returns (its rows' count, None), or (count, the old rows that
    could not be read) for an old index that was not this plugin's (0.81.0: --reindex refused it with its own line).
    Refused (lost_line) while the index names a job that is not live and that no month file holds: an index that is
    not this plugin's takes part with each row that can still be read. An index that cannot be read at all (held by
    another program) ends with its own line."""
    back = read_months(records)
    unread = None
    try:
        index = read_index(records)
    except SystemExit as problem:
        if problem.code != NOT_INDEX:
            raise
        index, unread = salvage_index(records)
    lost = lost_ids(index, back, live)
    if lost:
        raise SystemExit(lost_line(lost))
    write_index(records, back)
    return sum(len(v) for v in back.values()), unread


def salvage_index(records):
    """(rows, how many could not be read) of an index that is not this plugin's: a BOM and CRLF read away, a header
    first line left out when it is a header, each line of INDEX_COLUMNS' cell count whose urls cell reads taken. A
    line that cannot be read whole but holds a valid id and file cell is counted and still takes part (with those
    two cells: the lost check reads no more)."""
    text_index = read_bytes(index_path(records)).decode("utf-8-sig", errors="replace")
    rows, unread, first = [], 0, True
    file_at = INDEX_COLUMNS.index("file")
    for ln in text_index.split("\n"):
        ln = ln.rstrip("\r")
        if not ln:
            continue
        cells = [_uncell(c) for c in ln.split("\t")]
        if first:
            first = False
            if cells[0] == INDEX_COLUMNS[0]:  # only the first line can be a header: a job may have the id "id"
                continue
        try:
            row = dict(zip(INDEX_COLUMNS, cells), urls=json.loads(cells[-1]))
        except (ValueError, IndexError):
            row = None
        if row is None or len(cells) != len(INDEX_COLUMNS) or not row["id"]:
            unread += 1
            if len(cells) > file_at and WRITE_ID.fullmatch(cells[0]) and MONTH_REL.fullmatch(cells[file_at]):
                rows.append({"id": cells[0], "file": cells[file_at]})
            continue
        row["in_pipeline"] = row["in_pipeline"] == "yes"
        rows.append(row)
    return rows, unread


def release_plan(records, taken, gives=None):
    """What release writes, read and decided once (0.81.1: release_check encodes the same): (stay, {month: (lines,
    raw, keep)} of each month it rewrites, (index rows, the index's bytes) or None). taken: {job id: (month, its line,
    its live row)}. A line that holds a prep stays while the prep file does not give the live row's prep_hash
    (gives(id, hash): default the file on disk; a take-back about to write the prep file passes what it will hold).
    In a month only the taken line itself goes, once per id; a second line of the id and every other line stay."""
    gives = gives or (lambda job_id, want: file_gives(records, job_id, want))
    stay = sorted(i for i, (_, line, row) in taken.items() if line.get("prep") is not None and row.get("prep_hash")
                  and not gives(i, row["prep_hash"]))
    gone_ids = {i: v for i, v in taken.items() if i not in stay}
    months_ = {}
    for month in sorted({m for m, _, _ in gone_ids.values()}):
        lines, raw = read_month_raw(records, month)
        keep, gone = [], set()
        for line in lines:
            mine = gone_ids.get(line["id"])
            if mine is not None and mine[0] == month and line == mine[1] and line["id"] not in gone:
                gone.add(line["id"])
                continue
            keep.append(line)
        if keep != lines:
            months_[month] = (lines, raw, keep)
    index = None
    path = index_path(records)
    if gone_ids and os.path.exists(path):
        held = read_bytes(path)
        rows, gone = [], set()
        for row in read_index(records):
            mine = gone_ids.get(row["id"])
            if mine is not None and row["file"] == month_rel(mine[0]) and row["id"] not in gone:
                gone.add(row["id"])
                continue
            rows.append(row)
        index = (rows, held)
    return stay, months_, index


def release(records, taken):
    """The take-back's last two writes (2.7 row 5). taken: {job id: (month, its line, its live row)}, now live in
    jobs.json. Only their months are read: each written without that line (STALE when it moved since it was read),
    read back; then the index without their rows (STALE the same way; a missing index stays missing). A line that
    holds a prep stays while the prep file on disk does not give the live row's prep_hash (release_plan). Returns
    the ids whose lines stayed so."""
    stay, months_, index = release_plan(records, taken)
    for month, (_, raw, keep) in months_.items():
        write_month(records, month, keep, raw)
    if index is not None:
        write_index_rows(records, index[0], index[1])
    return stay
