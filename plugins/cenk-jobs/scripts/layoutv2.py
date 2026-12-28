"""jobs.json version 2 (0.120.0, a library): one application's record in a file of its own, the employers' research
out of the index, and no text stored twice. It is the file side only: what the scripts hold in memory is jobs.json
version 1's data as before (newlayout.py), so every reader and writer above recordlib stays as it was. recordlib
reads and writes the kind "jobs" through decode and encode when the file on disk is version 2; a folder whose
jobs.json is version 1 keeps version 1 until normalize_records.py moves it (references/layout-v2.md).

The records folder (the folder of jobs.json) in version 2:
jobs.json          the index: what a status lookup needs, and nothing else.
                   {"version": 2, "_about"?, "one_verdict"?, "employers_hash", "employers": {name: DECISION_KEYS of an
                   employer with a live job}, "processes": {...}, "jobs": {id: INDEX_KEYS + "detail_hash"}}
jobs/<id>.json     one application's own record: {"version": 2, "id", "row": every key of its row INDEX_KEYS lacks}.
                   A row's note that is the note of one of its history rows is stored as that row's place (an int).
                   A job with no such key has no file and no detail_hash.
employers.json     every employer, in the employers part's order: {"version": 2, "employers": {name: the keys the
                   index does not hold}}; an employer with no key left is {}.
prep/<id>.json     as in version 1 (its prep_hash is in the index).
archive/           as in version 1: a month line holds the job's whole row, so an archived job has no jobs/<id>.json.

Each side file's bytes give the hash the index holds (the first 12 hex of the sha256, as prep_hash): a side file
that does not (a write cut after it and before jobs.json, or a hand edit) still reads, and side_faults names it
(records.py check). Every write writes the side files whose bytes change first, then jobs.json, then removes the
jobs/<id>.json of each id jobs.json no longer holds (an archived job: its month line holds the row).

    import layoutv2
    data = layoutv2.decode(raw, "apply")             # version 1's data from version 2's files (or raw's own data)
    index, side, gone = layoutv2.encode(data, "apply")   # jobs.json's data, [(path, bytes)], [paths to remove]
"""
import copy
import hashlib
import json
import os
import re

VERSION = 2
V1 = 1
DETAIL_DIR = "jobs"
EMPLOYERS_FILE = "employers.json"
# What a status lookup reads: who, what, where it stands and what waits. Every other row key is in jobs/<id>.json.
INDEX_KEYS = ("employer", "company", "title", "status", "waits_on", "applied", "acknowledged", "grade", "reason",
              "repeat_of", "process_of", "process", "todo", "reopened", "unread", "unreviewed", "prep_hash")
# An employer's keys the index keeps (an employer with a live job only): its decision. Research (checks, hits,
# not_counted, ties, override, origin, ...) is in employers.json.
DECISION_KEYS = ("verdict", "verdict_found", "screened")
INDEX_TOP = ("version", "_about", "one_verdict", "employers_hash", "employers", "processes", "jobs")
DETAIL_TOP = ("version", "id", "row")
HASH = "detail_hash"
ID = re.compile(r"[A-Za-z0-9._-]+")


class Fault(ValueError):
    """A version 2 file this module cannot read: its text is one line naming the file."""


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:12]


def text(data):
    """A side file's text: indent 2, LF, a final newline (newlayout's STYLE)."""
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def is_v2(data):
    return isinstance(data, dict) and data.get("version") == VERSION and not isinstance(data.get("version"), bool)


def detail_rel(job_id):
    return f"{DETAIL_DIR}/{job_id}.json"


def detail_path(records, job_id):
    return os.path.normpath(os.path.join(records, DETAIL_DIR, f"{job_id}.json"))


def employers_path(records):
    return os.path.join(records, EMPLOYERS_FILE)


# --- the split -------------------------------------------------------------------------------------------------------
def _history_note(history, note):
    """The place of the last history row whose stored note is note; None when none is."""
    if not isinstance(note, str) or not isinstance(history, list):
        return None
    for n in range(len(history) - 1, -1, -1):
        row = history[n]
        if isinstance(row, dict) and row.get("note") == note:
            return n
    return None


def split(data):
    """(index, {id: detail or None}, employers) of version 1's data. Exact: join(split(data)) == data."""
    if not isinstance(data, dict) or data.get("version") != V1:
        raise Fault("only version 1's data splits")
    index = {k: copy.deepcopy(data[k]) for k in ("_about", "one_verdict") if k in data}
    index["version"] = VERSION
    jobs = data.get("jobs") or {}
    live = {row.get("employer") for row in jobs.values() if isinstance(row, dict)}
    research, decision = {}, {}
    for name, keys in (data.get("employers") or {}).items():
        keys = keys if isinstance(keys, dict) else {}
        kept = {k: copy.deepcopy(v) for k, v in keys.items() if k in DECISION_KEYS and name in live}
        if kept:
            decision[name] = kept
        research[name] = {k: copy.deepcopy(v) for k, v in keys.items() if k not in kept}
    details, rows = {}, {}
    for job_id, row in jobs.items():
        if not ID.fullmatch(str(job_id)):
            raise Fault(f"job id {job_id!r} is no file name: version 2 keeps each job in jobs/<id>.json")
        head = {k: copy.deepcopy(v) for k, v in row.items() if k in INDEX_KEYS}
        rest = {k: copy.deepcopy(v) for k, v in row.items() if k not in INDEX_KEYS}
        place = _history_note(rest.get("history"), rest.get("note"))
        if place is not None:
            rest["note"] = place
        details[job_id] = {"version": VERSION, "id": job_id, "row": rest} if rest else None
        rows[job_id] = head
    employers = {"version": VERSION, "employers": research}
    if "employers" in data:
        index["employers_hash"] = digest(text(employers).encode("utf-8"))
        index["employers"] = decision
    if "processes" in data:
        index["processes"] = copy.deepcopy(data["processes"])
    for job_id, detail in details.items():
        if detail is not None:
            rows[job_id][HASH] = digest(text(detail).encode("utf-8"))
    index["jobs"] = rows
    return ({k: index[k] for k in INDEX_TOP if k in index}, details,
            employers if "employers" in data else None)


def join(index, details, employers):
    """Version 1's data from the index, {id: detail or None} and employers (None: the index had no employers part)."""
    data = {k: copy.deepcopy(index[k]) for k in ("_about", "one_verdict") if k in index}
    data["version"] = V1
    if employers is not None or "employers" in index:
        decision = index.get("employers") or {}
        part = {}
        for name, keys in ((employers or {}).get("employers") or {}).items():
            part[name] = dict(keys)
        for name, keys in decision.items():  # a decision with no research line (a hand edit): kept, last
            part.setdefault(name, {})
            part[name].update(keys)
        data["employers"] = part
    if "processes" in index:
        data["processes"] = copy.deepcopy(index["processes"])
    jobs = {}
    for job_id, head in (index.get("jobs") or {}).items():
        row = {k: v for k, v in head.items() if k != HASH}
        detail = details.get(job_id)
        rest = dict((detail or {}).get("row") or {})
        note = rest.get("note")
        if isinstance(note, int) and not isinstance(note, bool):
            history = rest.get("history")
            if not isinstance(history, list) or not 0 <= note < len(history) \
                    or not isinstance(history[note], dict) or "note" not in history[note]:
                raise Fault(f"{detail_rel(job_id)}: note {note} names no history row with a note")
            rest["note"] = history[note]["note"]
        row.update(rest)
        jobs[job_id] = row
    data["jobs"] = jobs
    return data


# --- the files -------------------------------------------------------------------------------------------------------
def _read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def _parse(raw, rel):
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except ValueError:
        raise Fault(f"{rel} is no valid JSON: put it right from its last good copy")


def read_detail(records, job_id):
    rel = detail_rel(job_id)
    raw = _read(detail_path(records, job_id))
    if raw is None:
        raise Fault(f"the row of {job_id} names {rel} (its detail_hash), which does not exist in {records}")
    data = _parse(raw, rel)
    if not (is_v2(data) and data.get("id") == job_id and set(data) <= set(DETAIL_TOP)
            and isinstance(data.get("row"), dict)):
        raise Fault(f"{rel} is not this plugin's record of {job_id} (version {VERSION}, id {job_id}): move it away")
    return data, raw


def read_employers(records):
    raw = _read(employers_path(records))
    if raw is None:
        raise Fault(f"jobs.json names {EMPLOYERS_FILE} (its employers_hash), which does not exist in {records}")
    data = _parse(raw, EMPLOYERS_FILE)
    if not (is_v2(data) and set(data) <= {"version", "employers"} and isinstance(data.get("employers"), dict)
            and all(isinstance(v, dict) for v in data["employers"].values())):
        raise Fault(f"{EMPLOYERS_FILE} is not this plugin's employers file (version {VERSION}): move it away")
    return data, raw


def index_fault(index):
    """The one line for a version 2 index of another shape; "" for this plugin's."""
    extra = [k for k in index if k not in INDEX_TOP]
    if extra:
        return f"{extra[0]} is no part of this plugin's jobs file ({', '.join(INDEX_TOP)})"
    if not isinstance(index.get("jobs"), dict):
        return "jobs is missing or not an object"
    for part in ("employers", "processes"):
        if part in index and not isinstance(index[part], dict):
            return f"{part} is not an object"
    if "employers" in index and not isinstance(index.get("employers_hash"), str):
        return "employers_hash is missing: an employers part needs employers.json's hash"
    for job_id, row in index["jobs"].items():
        if not isinstance(row, dict):
            return f"jobs.{job_id} is not an object"
        if not ID.fullmatch(str(job_id)):
            return f"jobs.{job_id}: its id is no file name"
        stray = [k for k in row if k not in INDEX_KEYS and k != HASH]
        if stray:
            return f"jobs.{job_id}: {stray[0]} belongs in {detail_rel(job_id)}, not in the index"
    return ""


def decode(data, records, faults=None):
    """Version 1's data from a version 2 index read from records (data of another version: as it is). faults: a list
    that gets one line a side file whose bytes do not give the index's hash (it still reads)."""
    if not is_v2(data):
        return data
    fault = index_fault(data)
    if fault:
        raise Fault(f"{fault}: put it right from its last good copy")
    employers = None
    if "employers" in data:
        employers, raw = read_employers(records)
        if faults is not None and digest(raw) != data.get("employers_hash"):
            faults.append(f"{EMPLOYERS_FILE}: its bytes do not give jobs.json's employers_hash (a write cut short, "
                          "or a hand edit): the next write of jobs.json takes it as it is")
    details = {}
    for job_id, row in data["jobs"].items():
        if row.get(HASH):
            details[job_id], raw = read_detail(records, job_id)
            if faults is not None and digest(raw) != row[HASH]:
                faults.append(f"{detail_rel(job_id)}: its bytes do not give its row's detail_hash (a write cut "
                              "short, or a hand edit): the next write of jobs.json takes it as it is")
    return join(data, details, employers)


def encode(data, records, stored=None):
    """(the index, [(path, bytes)] of the side files whose bytes change, [paths of jobs/<id>.json to remove]) of
    version 1's data, for a folder whose jobs.json is version 2 and now `stored`: only a job that index names and
    data does not (archived) loses its file. A file nobody names stays: it can be a job of another machine's."""
    index, details, employers = split(data)
    side = []
    if employers is not None:
        raw = text(employers).encode("utf-8")
        if _read(employers_path(records)) != raw:
            side.append((employers_path(records), raw))
    for job_id, detail in details.items():
        if detail is None:
            continue
        raw = text(detail).encode("utf-8")
        if _read(detail_path(records, job_id)) != raw:
            side.append((detail_path(records, job_id), raw))
    keep = {f"{i}.json" for i, d in details.items() if d is not None}
    folder = os.path.join(records, DETAIL_DIR)
    try:
        names = os.listdir(folder)
    except OSError:
        names = []
    gone = [os.path.join(folder, n) for n in sorted(names)
            if n.endswith(".json") and n not in keep and n[:-5] in ((stored or {}).get("jobs") or {})]
    return index, side, gone


def side_faults(records, raw_index):
    """records.py check: one line a side file whose bytes do not give the index's hash, and one a jobs/<id>.json no
    row names; [] for a version 1 jobs.json."""
    try:
        index = json.loads(raw_index.decode("utf-8-sig"))
    except ValueError:
        return []
    if not is_v2(index):
        return []
    faults = []
    try:
        decode(index, records, faults)
    except Fault as problem:
        faults.append(str(problem))
    named = {i for i, r in (index.get("jobs") or {}).items() if isinstance(r, dict) and r.get(HASH)}
    try:
        names = os.listdir(os.path.join(records, DETAIL_DIR))
    except OSError:
        names = []
    for n in sorted(names):
        if n.endswith(".json") and n[:-5] not in named:
            faults.append(f"{DETAIL_DIR}/{n}: no row of jobs.json names it: the record of a job lost from the index, or left by a write "
                          "cut short; look at it before it is deleted")
    return faults
