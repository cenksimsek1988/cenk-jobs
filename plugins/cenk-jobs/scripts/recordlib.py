"""The one way to write the shared records: a moved base is refused, the parts a command changed are checked, and
every write is logged.

Kinds, their job-search.env key and the path when the key is unset:
  tracker TRACKER, pipeline PIPELINE, logins LOGINS, employer-checks EMPLOYER_CHECKS: required;
  questions QUESTIONS: apply/questions.json; sessions SESSIONS: apply/sessions.json (both under JOB_SEARCH_HOME);
  searches SEARCHES: searches.json beside TRACKER; the change log CHANGES_LOG: changes.jsonl beside TRACKER;
  career MASTER_RECORD: the master record (a write names the top-level keys it changed; at schema 2, meta.schema 2,
  the parts it changed are checked against career.schema.json; at schema 1 nothing is);
  jobs JOBS: jobs.json beside TRACKER, the new layout's rows (0.74.0, newlayout.py; no env template line); a version 2
  jobs.json (0.120.0, layoutv2.py) is read and written as version 1's data with its side files;
  offers OFFERS: offers.json beside TRACKER (0.102.0, offers.py).
These are the paths each script used before recordlib, so an install with a key unset keeps its files. Each kind's shape and vocabularies are in templates/schemas/<kind>.schema.json, a JSON Schema read by the small
check below (no jsonschema package); a vocabulary is listed there once, and a new value is added there first.

    import jsenv, recordlib
    env = jsenv.load()
    data, base = recordlib.load(env, "logins", {"logins": []})
    data["logins"].append({"id": "Workday · Acme", "status": "signed-in"})
    recordlib.save(env, "logins", data, base, "logins.py")

save reads the file's fingerprint (the sha256 of its bytes) again. When it moved since the load, nothing is written:
"STALE: apply/logins.json changed since it was read: run the command again", exit 3. It then checks the parts of
the rows the command changed, so an older row never blocks a write (records.py check names those): a value outside
its vocabulary or of the wrong type, a job made submitted with no applied date, a job made waiting with no waits_on.
A fault refuses the write: "REFUSED: apply/targets.json: J7 status: 'sent' is not one of ...", exit 1. Else it
writes a tmp file of its own process plus os.replace (which keeps the file's Drive id), in the file's own indent, line
endings and final newline, and appends {rev, at, script, file, ids} to the change log: ids are the rows that changed
(the first 50, with "more": <n> past them). Every tmp of a write is made before its first replace: a tmp that
cannot be made (a full disk, a read-only folder) writes nothing: "<file>: cannot be written (<fault>): nothing
written", exit 1. A replace another program blocks (Windows: the file held open) is tried for about a second, then
"STALE: ... cannot be written now ...: not written; written: <the files of this write already replaced>", exit 3;
another fault of a replace: its line, exit 1. A killed writer's tmp is removed by the next write of the file. The
check and the write hold the file's lock (locked, below): a second writer waits, then reads the moved base and ends
STALE; the system frees a killed writer's lock; the empty <file>.lock stays beside the record. A read that finds no
file while another process holds that lock (a replace on Google Drive for desktop leaves a moment with no file) waits
for the write and reads again (_read, 0.88.0); a script with its own lines for a fault reads a record with read_raw
or read_json, never open (0.90.0). A changes.jsonl held
open for about a second: "written, not logged: <file>", and the write goes on. A write whose data
equals the file's is no write: nothing is written or logged. A command that writes two files saves them with
save_many: every base and every change is checked before the first write. save_many is checked, then written: a
writer that writes files of its own between the two (jobstore's save_with: the prep files) calls them under the lock
of every file (0.84.0), and passes written the files it wrote, which a fault then names. A writer that writes detail
files before the main file calls check_base first. rev counts the log's lines; two writers of different files at the
same moment may log one rev twice.
"""
import contextlib
import copy
import datetime
import errno
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMAS = os.path.normpath(os.path.join(HERE, "..", "templates", "schemas"))

# kind: (env key, path when unset: None = the key is required; "@tracker/<name>" = beside TRACKER; else under home)
KINDS = {
    "tracker": ("TRACKER", None),
    "pipeline": ("PIPELINE", None),
    "logins": ("LOGINS", None),
    "questions": ("QUESTIONS", "apply/questions.json"),
    "sessions": ("SESSIONS", "apply/sessions.json"),
    "employer-checks": ("EMPLOYER_CHECKS", None),
    "searches": ("SEARCHES", "@tracker/searches.json"),
    "changes": ("CHANGES_LOG", "@tracker/changes.jsonl"),
    "career": ("MASTER_RECORD", None),
    "jobs": ("JOBS", "@tracker/jobs.json"),
    "offers": ("OFFERS", "@tracker/offers.json"),
}
# Where a kind keeps its rows: (key, the row's id key; None = an object keyed by id), and the row's schema.
ROWS = {"logins": ("logins", "id"), "sessions": ("sessions", "id"), "searches": ("searches", "id"),
        "questions": ("questions", None), "employer-checks": ("employers", None), "jobs": ("jobs", None),
        "offers": ("jobs", None)}
ROW_DEF = {"tracker": "job", "pipeline": "entry", "logins": "login", "questions": "question", "sessions": "session",
           "searches": "search", "employer-checks": "employer", "jobs": "job", "offers": "offer"}
STALE_EXIT = 3
LOGGED_IDS = 50
_MISSING = object()


def path(env, kind):
    """The absolute path of a kind's file (see the module doc)."""
    key, default = KINDS[kind]
    if env.get(key) or default is None:
        return env.path(key)  # exits "<KEY> is not set in <env file>" when a required key is missing
    if default.startswith("@tracker/"):
        return os.path.normpath(os.path.join(os.path.dirname(env.path("TRACKER")), default[len("@tracker/"):]))
    return os.path.normpath(os.path.join(env.home, default))


def shown(env, file):
    """A file's path as the messages and the change log show it: relative to JOB_SEARCH_HOME, forward slashes."""
    try:
        rel = os.path.relpath(file, env.home)
    except ValueError:  # another drive
        return file.replace("\\", "/")
    return (file if rel.startswith("..") else rel).replace("\\", "/")


def projects_dir(env):
    """This main folder's transcripts folder: <CLAUDE_CONFIG_DIR or ~/.claude>/projects/<the main folder's path, each
    character outside A-Z, a-z, 0-9 as "-">."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(base, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(env.home)))


def hide(env, text):
    """A text without the two folders that name the person's account: this main folder's transcripts folder (its
    name holds the main folder's path) and the home folder, in any spelling of their separators. Example: "no such
    file: C:\\Users\\jane\\jobs\\x.json" reads "no such file: ~\\jobs\\x.json"."""
    for folder, word in ((projects_dir(env), "<transcripts>"), (os.path.expanduser("~"), "~")):
        parts = [re.escape(part) for part in re.split(r"[\\/]+", folder) if part]
        if len(parts) > 1:  # never a bare drive, nor "/"
            lead = r"[\\/]+" if folder[:1] in ("\\", "/") else ""
            # The whole folder name only: "C:\Users\jane" is not the start of "C:\Users\janet".
            text = re.sub("(?i)" + lead + r"[\\/]+".join(parts) + r"(?![\w-])", lambda found: word, text)
    return text


def _read_now(file):
    """A file's bytes, None when it is not there this moment. Windows refuses the open for the moment another writer
    replaces the file: tried again for about a second (seen: one of two writers of one record ended in a traceback
    here)."""
    for n in range(REPLACE_TRIES):
        try:
            with open(file, "rb") as f:
                return f.read()
        except FileNotFoundError:
            return None
        except PermissionError:
            if n + 1 == REPLACE_TRIES:
                raise
            time.sleep(0.05)


class Busy(OSError):
    """read_raw and read_json: another session held the file's lock (or its owner's) for the whole wait. An OSError,
    so each reader's own line for an unreadable file says it, with its own exit. Example: "[Errno 16] being written
    by another session: run the command again: 'career.json'"."""


def _busy_error(env, file):
    raise Busy(errno.EBUSY, "being written by another session: run the command again", os.path.basename(file))


def _read(file, owner=None, on_busy=None):
    """A record file's bytes, None when it does not exist: every reader of a record (load, fingerprint, the store's
    raw_of, read_raw, read_json) reads here. On Google Drive for desktop a replace over a file leaves a moment with no
    file at all (2 Dec 2026, cenk-base's profile: 3 of 53 reads during writes saw none; 0 of 45 on a local disk), and
    every write of a record replaces it under its <file>.lock (locked). So a miss looks at that lock without waiting:
    held by another process, a write is under way: it waits for it (LOCK_WAIT at most, then STALE, exit 3, as a writer
    does) and reads again; free, or no lock file: the file is missing, at once (one more read under the lock). A lock
    this process holds: missing at once (its own write is not under way here). owner: the record whose lock covers
    file (a tracker's detail file is written under the tracker's lock); default file itself. on_busy: what a lock held
    for the whole wait does instead of busy (read_raw, read_json: raise Busy)."""
    raw = _read_now(file)
    owner = owner or file
    if raw is not None or os.path.normcase(os.path.abspath(owner)) in _held:
        return raw
    # Holding another record's lock: a short wait only, as locked() takes an inner lock out of order.
    fd = _take_lock(None, owner, min(LOCK_WAIT, LOCK_INNER_WAIT) if _held else LOCK_WAIT, create=False,
                    on_busy=on_busy)
    if fd is None:
        return None
    try:
        return _read_now(file)
    finally:
        _os_unlock(fd)


def read_raw(file, owner=None):
    """A record file's bytes, None when it is not there, for a script that reads a record without load (its own
    lines for a fault): a read during another session's replace waits for it (_read, 0.90.0); a lock held for the
    whole wait raises Busy, an OSError, never an exit. owner: as _read."""
    return _read(file, owner, _busy_error)


def read_json(file, owner=None):
    """A record file's JSON, a BOM read away, whatever its top: what open(file, encoding="utf-8-sig") and json.load
    gave each such reader before 0.90.0, the same faults included: FileNotFoundError for no file, ValueError
    (UnicodeDecodeError, JSONDecodeError) for no JSON; a read during another session's replace waits for it (_read),
    and a lock held for the whole wait raises Busy (an OSError). Example:
    data = recordlib.read_json(env.path("MASTER_RECORD"))."""
    raw = _read(file, owner, _busy_error)
    if raw is None:
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), file)
    return _parse(raw)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else ""


def fingerprint(file):
    """The sha256 of a file's bytes; "" for a missing file."""
    return _sha(_read(file))


def _parse(raw):
    return json.loads(raw.decode("utf-8-sig"))


class NotObject(ValueError):
    """A record file that is JSON with no object at its top: a list, a text, null (every kind's file is an object).
    Its text says what is there instead. Example: "a list at the top, not a JSON object"."""


def parse_object(raw):
    """A record file's bytes as its JSON object, a BOM read away: ValueError for no JSON (UnicodeDecodeError,
    JSONDecodeError), NotObject for JSON of another shape (0.83.0: a list or null went on to a traceback)."""
    data = _parse(raw)
    if not isinstance(data, dict):
        raise NotObject(f"{type_name(data)} at the top, not a JSON object")
    return data


def load(env, kind, default=None):
    """(data, fingerprint) of a kind's file; (a copy of default, "") when it does not exist yet. A file that is no JSON
    or no JSON object raises ValueError (NotObject); load_or_exit makes it one line."""
    file = path(env, kind)
    raw = _read(file)
    if raw is None:
        return copy.deepcopy(default if default is not None else {}), ""
    return _decoded(kind, file, parse_object(raw)), _sha(raw)


def _decoded(kind, file, data):
    """A jobs.json of version 2 (0.120.0, layoutv2.py) as version 1's data, read with its side files; every other
    file as it is. The fingerprint stays the bytes of jobs.json itself: it holds each side file's hash."""
    if kind != "jobs" or not (isinstance(data, dict) and data.get("version") == 2):
        return data
    import layoutv2  # noqa: E402 (only a version 2 jobs.json needs it)
    return layoutv2.decode(data, os.path.dirname(os.path.abspath(file)))


def broken(env, file, problem):
    """The one line for a record file that is there and is no JSON object (empty, cut, not UTF-8, a list, null).
    Example: "apply/logins.json is no valid JSON (line 1 column 2): put it right from its last good copy"."""
    if isinstance(problem, NotObject):
        return f"{shown(env, file)} is no record file ({problem}): put it right from its last good copy"
    where = f"line {problem.lineno} column {problem.colno}" if hasattr(problem, "lineno") else "not UTF-8 text"
    return f"{shown(env, file)} is no valid JSON ({where}): put it right from its last good copy"


def load_or_exit(env, kind, default=None):
    """load, with a file that is no JSON object as broken's line, exit 1: for a reader with no line of its own."""
    try:
        return load(env, kind, default)
    except ValueError as problem:
        raise SystemExit(broken(env, path(env, kind), problem))


def caller():
    """The running script's name, for the change log of a write made by a library. Example: "track.py"."""
    return os.path.basename(sys.argv[0] or "") or "python"


def stale(env, file):
    sys.stderr.write(f"STALE: {shown(env, file)} changed since it was read: run the command again\n")
    raise SystemExit(STALE_EXIT)


def check_base(env, kind, base):
    """Exit 3 (STALE) when the kind's file moved since base: before a writer writes the detail files of a row."""
    file = path(env, kind)
    if fingerprint(file) != base:
        stale(env, file)


# One writer at a time (0.81.0): the seconds a writer waits for another's write (CENK_JOBS_LOCK_WAIT: a test's
# shorter wait), and the wait of an inner lock taken out of order. A write holds its lock for milliseconds, the
# archive's sweep for a few seconds.
def _lock_wait():
    """CENK_JOBS_LOCK_WAIT: seconds a writer waits for a record's OS lock, a number over 0 (tests set it low); another
    value, or none: 10."""
    try:
        given = float(os.environ.get("CENK_JOBS_LOCK_WAIT") or 10)
    except ValueError:
        return 10.0
    return given if 0 < given < 86400 else 10.0


LOCK_WAIT = _lock_wait()
LOCK_INNER_WAIT = 1.0
_held = {}  # a lock file's path, case folded: [how many times this process holds it, its open fd; None: no lock]
_REFUSED = {errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK, errno.EDEADLK}  # another process holds the lock
# Windows locks a byte, and a locked byte cannot be read: the byte locked is far past the empty file's end, so a
# copy, a backup or the sync client reads the lock file while it is held (measured on NTFS and on Drive's disk,
# 30 Nov 2026: with byte 0 locked a read was a PermissionError).
_LOCK_AT = 1 << 30


def busy(env, file):
    """STALE, exit 3: a lock another session held for the whole wait. env None (a reader's wait, _read): the file's
    own name."""
    where = shown(env, file) if env is not None else os.path.basename(file)
    sys.stderr.write(f"STALE: {where} is being written by another session: run the command again\n")
    raise SystemExit(STALE_EXIT)


def _os_lock(fd):
    """The operating system's lock on the open lock file, without waiting: OSError when it is refused."""
    if os.name == "nt":
        import msvcrt
        os.lseek(fd, _LOCK_AT, 0)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _os_unlock(fd):
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, _LOCK_AT, 0)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass  # the close below frees it
    try:
        os.close(fd)
    except OSError:
        pass


def _take_lock(env, file, wait, create=True, on_busy=None):
    """The open fd of <file>.lock, locked; None when this disk or folder takes no lock (the base check alone, as
    before 0.81.0: the write itself says what is wrong with a folder it cannot write). create False (a reader's look
    after a miss, _read): no folder or lock file is made, and None when there is no lock file."""
    lock = file + ".lock"
    try:
        if create:
            os.makedirs(os.path.dirname(lock), exist_ok=True)
        fd = os.open(lock, os.O_RDWR | (os.O_CREAT if create else 0))
    except OSError:
        return None
    end = time.monotonic() + wait
    while True:
        try:
            _os_lock(fd)
            return fd
        except OSError as problem:
            if problem.errno not in _REFUSED:  # a disk that takes no file lock
                _os_unlock(fd)
                return None
        if time.monotonic() >= end:
            _os_unlock(fd)
            (on_busy or busy)(env, file)
        time.sleep(0.05)


@contextlib.contextmanager
def locked(env, *files):
    """Hold each file's lock for one check-and-replace, so two writers never both pass the base check: the second
    waits, then reads a moved base and ends STALE. The lock is the operating system's on <file>.lock beside the
    record, an empty file that stays: removing it would let a writer waiting on the old file and one that made a new
    file both hold "the" lock. The system frees it when its holder ends, killed or not. One still held after
    LOCK_WAIT seconds ends "STALE: ... is being written by another session", exit 3. The locks are taken in sorted
    order and may be taken again inside (a write within a write of this process). The outer locked names every file
    of the write: an inner one asking for a file that sorts below one held waits LOCK_INNER_WAIT only, so two writers
    never wait on each other for the whole wait.

        with recordlib.locked(env, recordlib.path(env, "jobs")):
            ...  # read the base again, check it, write every file of this write
    """
    taken = []
    try:
        for file in sorted({os.path.abspath(f) for f in files}, key=os.path.normcase):
            key = os.path.normcase(file)
            if key in _held:
                _held[key][0] += 1
            else:
                wait = min(LOCK_WAIT, LOCK_INNER_WAIT) if any(k > key for k in _held) else LOCK_WAIT
                _held[key] = [1, _take_lock(env, file, wait)]
            taken.append(file)
        yield
    finally:
        for file in reversed(taken):
            key = os.path.normcase(file)
            _held[key][0] -= 1
            if not _held[key][0]:
                fd = _held.pop(key)[1]
                if fd is not None:
                    _os_unlock(fd)


def retried_remove(path):
    """os.remove, tried for about a second while another program holds the file open (Windows); True when the file
    is gone (or was never there), False when it stays."""
    for _ in range(20):  # Windows: a scanner or Drive's sync may hold it open for a moment
        try:
            os.remove(path)
            return True
        except FileNotFoundError:
            return True
        except OSError:
            time.sleep(0.05)
    return False


_remove = retried_remove  # the name the writers here use


def _style(raw, fallback_indent=2):
    """(indent, newline, final newline) of a file's own text, so a rewrite changes only what changed."""
    if not raw:
        return fallback_indent, "\n", True
    text = raw.decode("utf-8-sig", errors="replace")
    newline = "\r\n" if "\r\n" in text[:4096] else "\n"
    body = text.rstrip("\r\n")
    if "\n" not in body:
        return None, newline, text != body  # the whole file on one line
    second = body.split("\n", 2)[1]
    return (len(second) - len(second.lstrip(" "))) or fallback_indent, newline, text != body


def _text(data, style):
    indent, newline, final = style
    text = json.dumps(data, ensure_ascii=False, indent=indent)
    if newline != "\n":
        text = text.replace("\n", newline)
    return text + (newline if final else "")


def utf8(text, where):
    """A text's UTF-8 bytes. A lone surrogate (a JSON escape such as \\ud800, which no UTF-8 file holds) ends in one
    line naming where, exit 1, before anything is written (0.81.1: a UnicodeEncodeError traceback at the write, a
    tmp file left). Every writer of a record or a JSON file of the plugin takes its bytes here. Example:
    "apply/logins.json: cannot be written (UnicodeEncodeError: surrogates not allowed at character 41): nothing
    written"."""
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError as problem:
        raise SystemExit(f"{where}: cannot be written (UnicodeEncodeError: {problem.reason} at character "
                         f"{problem.start}): nothing written")


def write_file(path, text, where=None):
    """A file written whole outside the records' save (employerlib.save_json, trackerlib.write_json, questions.py's
    own answer keys): its bytes first (utf8: a lone surrogate is one line naming where, default the file's own name,
    exit 1, nothing written), then a tmp of this process, <file>.<pid>.tmp, and a replace; the tmp removed on any
    fault (0.81.1: a UnicodeEncodeError mid-write left the tmp; one <file>.tmp for every writer, so one that failed
    removed another's). A killed writer's tmp of the file is removed once BARE_TMP_AGE seconds old (_sweep with
    held=False: no lock is held here, so a fresh one may be another writer's this moment); the folder is listed once
    a process (a tune run writes a cache file a posting)."""
    raw = utf8(text, where or os.path.basename(path))
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    if folder not in _LISTED:
        try:
            _LISTED[folder] = set(os.listdir(folder))
        except OSError:
            _LISTED[folder] = set()
    _sweep(path, held=False, names=_LISTED[folder])
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(raw)
        retried_replace(tmp, path)  # 0.82.0: a file held open a moment (Windows) is tried again, as a record's is
    except BaseException:
        _remove(tmp)
        raise


def save(env, kind, data, base, script, ids=(), indent=2, was=None):
    """Write data as the kind's file when its base is unchanged; returns the new fingerprint (see the module doc).
    was: {id: row} to compare with for ids the file lacks (0.81.1: an archived job taken back is checked only in the
    parts the command changed, as a live row is)."""
    return save_many(env, [(kind, data, base, ids, was)], script, indent)[0]


BARE_TMP_AGE = 60.0  # see _sweep
REPLACE_TRIES = 20  # Windows: a reader, a scanner or Drive's sync holding the file open makes os.replace fail a moment


def at_home(env):
    """0.129.0: RECORDS_HOME names a machine the records live on when it is not this one (references/pc-round.md): no
    script writes a record here, so two copies never part ways. One line, exit 1."""
    where = str(env.get("RECORDS_HOME") or "").strip()
    if where:
        sys.stderr.write(f"REFUSED: the records live in {where} (RECORDS_HOME): nothing written here; "
                         "what this computer did goes back by references/pc-round.md\n")
        raise SystemExit(1)


def save_many(env, writes, script, indent=2):
    """writes: [(kind, data, base, ids)] or [(kind, data, base, ids, was)] (was: as save's). Every base and every
    change is checked before the first write. Each file's lock is held from the base check to its log line (0.81.0:
    two writers that overlapped both passed the check)."""
    at_home(env)
    with locked(env, *(path(env, kind) for kind, *_ in writes)):
        return written(env, checked(env, writes, indent), script)


def checked(env, writes, indent=2):
    """save_many's check phase, for a caller that holds the lock of every file of writes (locked) and writes files of
    its own before the records (0.84.0: jobstore's save_with, the prep files): each base (STALE, exit 3), each change
    (REFUSED, exit 1), each text's encoding, file by file; nothing is written. Returns the plans written takes."""
    at_home(env)  # before a caller's own side files
    plans = []
    for kind, data, base, ids, *was in writes:
        file = path(env, kind)
        raw = _read(file)
        if _sha(raw) != base:
            stale(env, file)
        stored = _parse(raw) if raw else None
        old = _decoded(kind, file, stored) if raw else None
        if raw and old == data:  # nothing changed: no write, no log line (seen: questions.py flushed it unchanged)
            plans.append((file, None, base))
            continue
        problems, changed_ids = diff(kind, old, data, was[0] if was else None)
        if problems:
            for p in problems:
                sys.stderr.write(f"REFUSED: {shown(env, file)}: {p}\n")
            raise SystemExit(1)
        every = sorted({str(i) for i in ids} | set(changed_ids))
        side = ()
        if kind == "jobs" and isinstance(stored, dict) and stored.get("version") == 2:
            # Version 2 (0.120.0): jobs.json is the index; the side files are written before it, under its lock.
            import layoutv2  # noqa: E402
            index, writes, gone = layoutv2.encode(data, os.path.dirname(os.path.abspath(file)), stored)
            for side_file, side_raw in writes:
                utf8(side_raw.decode("utf-8-sig"), shown(env, side_file))
            side, data = (writes, gone), index
        text = _text(data, _style(raw, indent))
        utf8(text, shown(env, file))  # a lone surrogate: one line, before the first tmp (0.81.1)
        plans.append((file, text, every) + ((side,) if side else ()))
    return plans


def written(env, plans, script, before=()):
    """save_many's write phase, under the same lock as checked (which gave plans): every tmp first, then the replaces
    one after another, each with its change-log line. Returns each file's new fingerprint, in plans' order. before:
    the files this write wrote already (the prep files): a fault names them, never "nothing written" (0.84.0)."""
    at_home(env)
    # Every tmp first, then the replaces one after another: a fault before the first replace writes nothing.
    writing = [(file, text, f"{file}.{os.getpid()}.tmp") for file, text, *_ in plans if text is not None]
    made = []
    try:
        for file, text, tmp in writing:
            _sweep(file)
            os.makedirs(os.path.dirname(file), exist_ok=True)
            made.append(tmp)
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
    except OSError as problem:  # a read-only folder, a full disk, a path too long: not a moment's lock
        _drop_tmps(made)
        already = f"not written; written: {', '.join(shown(env, f) for f in before)}" if before else "nothing written"
        sys.stderr.write(f"{shown(env, file)}: cannot be written ({type(problem).__name__}: "
                         f"{problem.strerror or problem}): {already}\n")
        raise SystemExit(1)
    except BaseException:  # an exit or an interrupt: the tmp files hold the rows
        _drop_tmps(made)
        raise
    done, written = [], list(before)
    by_file = {file: tmp for file, _, tmp in writing}
    try:
        for file, text, every, *side in plans:
            if text is None:
                done.append(every)  # the unchanged file's base
                continue
            writes, gone = side[0] if side else ((), ())
            for side_file, side_raw in writes:  # jobs.json version 2's side files, before the index (0.120.0)
                try:
                    _write_side(side_file, side_raw)
                except OSError as problem:
                    not_written(env, side_file, problem, written)
                written.append(side_file)
            _replace(env, by_file[file], file, written)
            written.append(file)
            _log(env, script, file, every)
            for old_file in gone:  # an archived job's: its month line holds the row
                try:
                    _remove(old_file)
                except OSError:
                    pass  # it stays; records.py check names it
            done.append(hashlib.sha256(text.encode("utf-8")).hexdigest())
    finally:
        _drop_tmps([tmp for file, tmp in by_file.items() if file not in written])
    return done


def _log(env, script, file, every):
    """The change-log line of a file just written, tried for about a second (changes.jsonl held open); then one line,
    and the write goes on: the file is written, only its log line is missing. The same for an env that names no log
    (SystemExit: no CHANGES_LOG and no TRACKER)."""
    for n in range(REPLACE_TRIES):
        try:
            log_change(env, script, shown(env, file), every)
            return
        except SystemExit:
            break
        except OSError:
            if n + 1 < REPLACE_TRIES:
                time.sleep(0.05)
    sys.stderr.write(f"written, not logged: {shown(env, file)}\n")


def _write_side(file, raw):
    """One side file of jobs.json version 2: a tmp of this process, then a replace (tried as a record's replace)."""
    os.makedirs(os.path.dirname(file), exist_ok=True)
    tmp = f"{file}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") as fh:
            fh.write(raw)
        retried_replace(tmp, file)
    except BaseException:
        _drop_tmps([tmp])
        raise


def _drop_tmps(tmps):
    for tmp in tmps:
        _remove(tmp)


def retried_replace(tmp, file):
    """os.replace, tried for about a second (REPLACE_TRIES) while another program holds the file open (Windows: a
    PermissionError); then that error is raised. Another fault is raised at once."""
    for n in range(REPLACE_TRIES):
        try:
            os.replace(tmp, file)
            return
        except PermissionError:
            if n + 1 == REPLACE_TRIES:
                raise
            time.sleep(0.05)


def _replace(env, tmp, file, written):
    """os.replace, tried for about a second while another program holds the file open (Windows); then STALE, exit 3,
    naming the files of this write already written. Another fault: one line naming it, exit 1."""
    try:
        retried_replace(tmp, file)
        return
    except OSError as problem:
        not_written(env, file, problem, written)


def not_written(env, file, fault, written):
    """The one line of a file this write could not write, after the files in written (0.84.0: also a prep file, and
    the prep files before a record): a PermissionError (held open) is STALE, exit 3; another fault exit 1."""
    code = STALE_EXIT if isinstance(fault, PermissionError) else 1
    already = f"; written: {', '.join(shown(env, f) for f in written)}" if written else ""
    if code == STALE_EXIT:
        sys.stderr.write(f"STALE: {shown(env, file)} cannot be written now ({type(fault).__name__}; another "
                         f"program may hold it open): not written{already}: run the command again\n")
    else:
        sys.stderr.write(f"{shown(env, file)}: cannot be written ({type(fault).__name__}: "
                         f"{fault.strerror or fault}): not written{already}\n")
    raise SystemExit(code)


_LISTED = {}  # write_file: a folder -> its names at its first write in this process


def _sweep(file, held=True, names=None):
    """The tmp files of earlier writers of this file that were killed before their replace: <file>.<pid>.tmp (held:
    run under its lock, so no other writer's own tmp is in use; held=False, write_file's: once BARE_TMP_AGE seconds
    old), and a bare <file>.tmp once BARE_TMP_AGE seconds old: a release before 0.81.0 wrote one, and the writers
    outside recordlib's save wrote one before 0.81.1, so a fresh one may be another script's write this moment."""
    folder, name = os.path.split(file)
    try:
        names = os.listdir(folder) if names is None else list(names)
    except OSError:
        return
    for other in names:
        try:
            pid_tmp = re.fullmatch(re.escape(name) + r"\.\d+\.tmp", other)
            old = (pid_tmp or other == name + ".tmp") \
                and time.time() - os.path.getmtime(os.path.join(folder, other)) > BARE_TMP_AGE
            if (pid_tmp and held) or old:
                os.remove(os.path.join(folder, other))
        except OSError:
            pass


def rev(env):
    """The records' revision: the rev of the change log's last line (0 before the first logged write)."""
    try:
        with open(path(env, "changes"), "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 8192))
            tail = f.read().decode("utf-8", errors="replace").strip().splitlines()
    except FileNotFoundError:
        return 0
    for line in reversed(tail):
        try:
            return int(json.loads(line)["rev"])
        except (ValueError, KeyError, TypeError):
            continue
    return 0


def log_change(env, script, file, ids):
    log = path(env, "changes")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    line = {"rev": rev(env) + 1, "at": datetime.datetime.now().isoformat(timespec="seconds"), "script": script,
            "file": file, "ids": list(ids)[:LOGGED_IDS]}
    if len(ids) > LOGGED_IDS:
        line["more"] = len(ids) - LOGGED_IDS
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


# --- rows -----------------------------------------------------------------------------------------------------------

def rows(kind, data):
    """{id: row} of a kind's data. A tracker gives its jobs (either shape) and, as "company:<name>", each company's
    own fields; PIPELINE gives its entries."""
    out = {}
    if not isinstance(data, dict):
        return out
    if kind == "tracker":
        for job in data.get("jobs") or []:
            if isinstance(job, dict):
                out[str(job.get("id"))] = job
        for company in data.get("companies") or []:
            if not isinstance(company, dict):
                continue
            out["company:" + str(company.get("name", ""))] = {k: v for k, v in company.items() if k != "jobs"}
            for job in company.get("jobs") or []:
                if isinstance(job, dict):
                    out[str(job.get("id"))] = job
        return out
    if kind == "pipeline":
        return {k: v for k, v in data.items() if not k.startswith("_")}
    key, id_key = ROWS[kind]
    holder = data.get(key)
    if isinstance(holder, dict):
        return {str(k): v for k, v in holder.items()}
    if isinstance(holder, list):
        return {str(r.get(id_key)): r for r in holder if isinstance(r, dict)}
    return out


def diff(kind, old, new, was=None):
    """(faults in the changed parts, the ids of the rows that changed, were added or were removed). was: {id: row}
    compared with for an id old lacks (an archived job taken back): its id counts as changed, its row is checked only
    where it differs from was's."""
    if kind == "career":  # the master record: its "rows" are its top-level keys; their names are logged, no value
        prior, now = (old if isinstance(old, dict) else {}), (new if isinstance(new, dict) else {})
        meta = now.get("meta")
        # At schema 2 (0.65.0) the parts a write changed are checked against career.schema.json; schema 1 has none.
        root = schema(kind) if isinstance(meta, dict) and meta.get("schema") == 2 else None
        problems = [f"{where}: {message}" for where, message in changed(prior, now, root, root, "career")] if root else []
        return problems, sorted(k for k in set(prior) | set(now) if prior.get(k) != now.get(k))
    before, after = rows(kind, old), rows(kind, new)
    ids = [i for i in before if i not in after]
    problems = []
    sch = schema(kind)
    for rid, row in after.items():
        held = before.get(rid, _MISSING)
        if held == row:
            continue
        ids.append(rid)
        if held is _MISSING and isinstance(was, dict) and rid in was:
            held = was[rid]
            if held == row:
                continue
        node = sch["$defs"]["company"] if rid.startswith("company:") and kind == "tracker" else \
            sch["$defs"][ROW_DEF[kind]]
        problems += [f"{where}: {message}" for where, message in changed(held, row, node, sch, rid)]
        problems += rules(kind, rid, held, row)
    return problems, ids


def rules(kind, rid, was, row):
    """The checks one schema cannot say, on a changed job: submitted needs applied; waiting needs waits_on."""
    if kind not in ("tracker", "jobs") or rid.startswith("company:") or not isinstance(row, dict):
        return []
    status = row.get("status")
    if status == (was.get("status") if isinstance(was, dict) else None):
        return []
    out = []
    if status == "submitted" and not row.get("applied"):
        out.append(f"{rid} is made submitted with no applied date")
    if status in WAITING and not row.get("waits_on"):
        out.append(f"{rid} is made {status} with no waits_on: track.py wait {rid} ...")
    return out


# --- schemas: a JSON Schema subset ($ref, type, enum, properties, patternProperties, additionalProperties, items,
# required, pattern) ---------------------------------------------------------------------------------------------

_schemas = {}


def schema(kind):
    if kind not in _schemas:
        with open(os.path.join(SCHEMAS, kind + ".schema.json"), encoding="utf-8-sig") as f:
            _schemas[kind] = json.load(f)
    return _schemas[kind]


def vocabulary(kind, name):
    """A vocabulary of a kind's schema, as a tuple. Example: vocabulary("tracker", "status")."""
    return tuple(schema(kind)["$defs"][name]["enum"])


WAITING = vocabulary("tracker", "status_waiting")  # a job in one of these has waits_on (trackerlib.is_waiting)


TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(value, name):
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, TYPES[name])


def _deref(node, root):
    """The node a $ref names: "#/$defs/x" in root; "<kind>.schema.json#/$defs/x" in another kind's schema (0.74.0:
    jobs.schema.json takes the tracker's vocabularies so each is listed once; such a node holds no $ref of its own)."""
    while isinstance(node, dict) and "$ref" in node:
        file, _, fragment = node["$ref"].partition("#")
        target = schema(file[:-len(".schema.json")]) if file else root
        for part in fragment.lstrip("/").split("/"):
            target = target[part]
        node = target
    return node


def type_name(value):
    for name in ("null", "boolean", "integer", "number", "string", "array", "object"):
        if _is(value, name):
            return {"array": "a list", "object": "an object"}.get(name, name)
    return type(value).__name__


def faults(value, node, root, where, unknown=True):
    """[(where, message)] for each place value does not fit node. unknown=False leaves out keys outside the shape and
    keys with spaces around them (a write is refused only for what it writes wrong)."""
    node = _deref(node, root)
    if not isinstance(node, dict) or not node:
        return []
    kinds = node.get("type")
    if kinds:
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if not any(_is(value, k) for k in kinds):
            return [(where, f"is {type_name(value)}, not {' or '.join(kinds)}")]
    if "enum" in node and value not in node["enum"]:
        return [(where, f"'{value}' is not one of {', '.join(str(v) for v in node['enum'])}")]
    out = []
    if "pattern" in node and isinstance(value, str) and not re.search(node["pattern"], value):
        out.append((where, f"'{value}' is not {node.get('description') or 'of the form ' + node['pattern']}"))
    if isinstance(value, dict):
        props = node.get("properties", {})
        for key in node.get("required", []):
            if key not in value:
                out.append((where, f"has no {key}"))
        extra = node.get("additionalProperties", True)
        for key, sub in value.items():
            if unknown and (not key or key != key.strip()):
                out.append((where, f"key '{key}' has spaces around it"))
            if key in props:
                out += faults(sub, props[key], root, f"{where} {key}", unknown)
            elif _pattern_node(node, key) is not None:
                out += faults(sub, _pattern_node(node, key), root, f"{where} {key}", unknown)
            elif extra is False:
                if unknown:
                    out.append((where, f"key '{key}' is not in the schema"))
            elif isinstance(extra, dict):
                out += faults(sub, extra, root, f"{where} {key}", unknown)
            elif unknown and isinstance(sub, (dict, list)):
                out += _spaced_keys(sub, f"{where} {key}")
    if isinstance(value, list) and isinstance(node.get("items"), dict):
        for i, sub in enumerate(value):
            out += faults(sub, node["items"], root, f"{where}[{i + 1}]", unknown)
    return out


def _pattern_node(node, key):
    """The node of the first patternProperties entry whose pattern meets key, or None."""
    for pattern, sub in (node.get("patternProperties") or {}).items():
        if re.search(pattern, key):
            return sub
    return None


def _spaced_keys(value, where):
    """Keys with spaces around them inside a part the schema leaves open (example: a prep's " gaps")."""
    out = []
    if isinstance(value, dict):
        for key, sub in value.items():
            if not key or key != key.strip():
                out.append((where, f"key '{key}' has spaces around it"))
            out += _spaced_keys(sub, f"{where} {key}")
    elif isinstance(value, list):
        for i, sub in enumerate(value):
            out += _spaced_keys(sub, f"{where}[{i + 1}]")
    return out


def changed(old, new, node, root, where):
    """Faults in the parts of new that differ from old: an unchanged value, an older key outside the shape and an
    unchanged list item (a step, by its position) are left alone."""
    if old is not _MISSING and old == new:
        return []
    node = _deref(node, root)
    if not isinstance(node, dict):
        return []
    kinds = node.get("type")
    kinds = kinds if isinstance(kinds, list) else [kinds] if kinds else []
    if isinstance(old, dict) and isinstance(new, dict) and (not kinds or "object" in kinds):
        props, extra, out = node.get("properties", {}), node.get("additionalProperties", True), []
        for key, value in new.items():
            sub = props.get(key, _pattern_node(node, key))
            sub = sub if sub is not None else extra if isinstance(extra, dict) else None
            if sub is not None:
                out += changed(old.get(key, _MISSING), value, sub, root, f"{where} {key}")
        return out
    if isinstance(old, list) and isinstance(new, list) and isinstance(node.get("items"), dict) \
            and (not kinds or "array" in kinds):
        out = []
        for i, value in enumerate(new):
            if value in old:  # an item that only moved (a to-do above it was removed) is unchanged
                continue
            out += changed(old[i] if i < len(old) else _MISSING, value, node["items"], root, f"{where}[{i + 1}]")
        return out
    return faults(new, node, root, where, unknown=False)
