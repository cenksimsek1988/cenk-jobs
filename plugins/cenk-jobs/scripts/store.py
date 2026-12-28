"""The record files: read them, change them, write them back whole.

    rec = store.read(env)                  # to look; each file is read once, at its first use
    with store.edit(env) as rec:           # to change; one writer at a time, all or nothing
        rec.jobs["J7"]["note"] = "sent"

rec.jobs are the open jobs and rec.ended the ended ones, each {id: job}; model.py says what a job may hold. Any other
file is rec["questions"], rec["logins"]...: its JSON object. An exception or an exit inside `edit` writes nothing.
"""

import contextlib
import errno
import json
import os
import sys
import time

import model

FOLDER = "apply"
VERSION = 3  # of jobs.json and ended.json; an older plugin refuses it by this number
JOB_FILES = ("jobs", "ended")
NAMES = (*JOB_FILES, "employer-checks", "questions", "logins", "searches", "offers")
LOCK_WAIT = 10.0  # seconds a writer waits for another one
TRIES = 20  # Windows: a reader, a scanner or Drive's sync holds a file open for a moment


def folder(env):
    return os.path.join(env.home, FOLDER)


def path(env, name):
    return os.path.join(folder(env), f"{name}.json")


def shown(env, file):
    """A file's path as messages show it: relative to the main folder, with forward slashes."""
    try:
        near = os.path.relpath(file, env.home)
    except ValueError:  # another drive
        near = ".."
    return (file if near.startswith("..") else near).replace("\\", "/")


# --- one file ---


def retried(act):
    for _ in range(TRIES - 1):
        try:
            return act()
        except PermissionError:
            time.sleep(0.05)
    return act()


def read_bytes(file):
    """A file's bytes, None when it is not there."""

    def read():
        with open(file, "rb") as f:
            return f.read()

    try:
        return retried(read)
    except FileNotFoundError:
        return None


def write_file(file, data):
    """A file written whole, a text or bytes: a file beside it, then a replace, so a reader never sees half of it."""
    raw = data.encode("utf-8") if isinstance(data, str) else data  # before any file is touched
    os.makedirs(os.path.dirname(file) or ".", exist_ok=True)
    temporary = f"{file}.{os.getpid()}.tmp"
    try:
        with open(temporary, "wb") as f:
            f.write(raw)
        retried(lambda: os.replace(temporary, file))
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(temporary)


def remove(file):
    with contextlib.suppress(FileNotFoundError):
        retried(lambda: os.remove(file))


def to_text(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def read_json(file):
    """A JSON file's value, None when it is not there. One that is no JSON ends the command."""
    raw = read_bytes(file)
    try:
        return None if raw is None else json.loads(raw.decode("utf-8-sig"))
    except ValueError as fault:
        sys.exit(f"{file} is no JSON ({fault})")


def at_home(env):
    """Records that live on another machine are never written here (RECORDS_HOME)."""
    if env.get("RECORDS_HOME"):
        sys.exit(f"REFUSED: the records live in {env['RECORDS_HOME']} (RECORDS_HOME): nothing written here")


# --- one writer at a time ---

_held = set()  # the records folders this process holds the lock of


def _take_lock(fd):
    """The system's own lock on the open file: freed when the file is closed or its process ends, killed or not."""
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 1 << 30, 0)  # far past the end: the file stays readable to a sync client
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _wait_for_lock(fd):
    end = time.monotonic() + LOCK_WAIT
    while True:
        try:
            return _take_lock(fd)
        except OSError as fault:
            if fault.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                return  # a disk that knows no locks: one writer is all it can have
        if time.monotonic() >= end:
            sys.exit("another command is writing the records: run this one again")
        time.sleep(0.05)


@contextlib.contextmanager
def lock(env):
    """Hold the records folder for one read and write. Taken again inside, it is the same lock."""
    where = folder(env)
    if where in _held:
        yield
        return
    os.makedirs(where, exist_ok=True)
    fd = os.open(os.path.join(where, ".lock"), os.O_RDWR | os.O_CREAT)
    try:
        _wait_for_lock(fd)
        _held.add(where)
        yield
    finally:
        _held.discard(where)
        os.close(fd)  # frees the lock too


# --- the records ---


class Records:
    def __init__(self, env):
        self.env = env
        self._data = {}  # {name: the file's object, with what was changed so far}
        self._as_read = {}  # {name: the file's text}, to write only what changed

    def __getitem__(self, name):
        if name not in self._data:
            self._data[name] = self._load(name)
        return self._data[name]

    @property
    def jobs(self):
        return self["jobs"]["jobs"]

    @property
    def ended(self):
        return self["ended"]["jobs"]

    @property
    def all(self):
        """Every job, open and ended: to look only."""
        return {**self.ended, **self.jobs}

    def job(self, job_id):
        """One job to look at, open or ended; None when there is none."""
        return self.jobs.get(job_id) or self.ended.get(job_id)

    def find(self, job_id):
        """One job to change. An ended one is open again from here on; an unknown id ends the command."""
        if job_id not in self.jobs:
            if job_id not in self.ended:
                sys.exit(f"no job {job_id} in the records")
            self.jobs[job_id] = self.ended.pop(job_id)
        return self.jobs[job_id]

    @contextlib.contextmanager
    def undone_on_exit(self):
        """One of several events: when it ends in sys.exit, the jobs are as they were before it."""
        before = {name: to_text(self[name]) for name in JOB_FILES}
        try:
            yield
        except SystemExit:
            for name, text in before.items():
                self[name].clear()
                self[name].update(json.loads(text))
            raise

    # --- reading a file ---

    def _load(self, name):
        if name not in NAMES:
            raise KeyError(name)
        raw = self._bytes_of(name)
        if raw is None:
            return self._empty(name)
        data = self._parsed(name, raw)
        self._as_read[name] = to_text(data)
        if name == "ended":  # a stop between the two files leaves a job in both: the open one is the newer
            for job_id in set(data["jobs"]) & set(self.jobs):
                del data["jobs"][job_id]
        return data

    def _bytes_of(self, name):
        raw = read_bytes(path(self.env, name))
        if raw is None and folder(self.env) not in _held and os.path.isdir(folder(self.env)):
            with lock(self.env):  # on a synced disk a file is gone for the moment another command replaces it
                raw = read_bytes(path(self.env, name))
        return raw

    def _empty(self, name):
        """What a file that is not there holds. One of the two job files alone was lost, not never made."""
        if name not in JOB_FILES:
            return {}
        other = "ended" if name == "jobs" else "jobs"
        if read_bytes(path(self.env, other)) is not None:
            sys.exit(f"{shown(self.env, path(self.env, name))} is missing: put it back from its last good copy")
        return {"version": VERSION, "jobs": {}}

    def _parsed(self, name, raw):
        said = f"{shown(self.env, path(self.env, name))} cannot be read"
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except ValueError as fault:
            sys.exit(f"{said} ({fault}): put it back from its last good copy")
        if not isinstance(data, dict) or name in JOB_FILES and not isinstance(data.get("jobs"), dict):
            sys.exit(f"{said}: it is no record file")
        if name in JOB_FILES and data.get("version") != VERSION:
            sys.exit(f"{said}: its version is {data.get('version')}, this plugin reads {VERSION}")
        return data

    # --- writing them ---

    def save(self):
        """Write the files that changed; whether any did."""
        texts = {name: to_text(data) for name, data in self._data.items()}
        changed = [name for name in texts if texts[name] != self._as_read.get(name)]
        if not changed:
            return False
        self._refuse_faults(changed)
        at_home(self.env)
        for name in self._in_order(changed):
            write_file(path(self.env, name), texts[name])
            self._as_read[name] = texts[name]
        return True

    def _jobs_as_read(self, name):
        return json.loads(self._as_read[name])["jobs"] if name in self._as_read else {}

    def _refuse_faults(self, changed):
        for name in JOB_FILES:
            if name not in changed:
                continue
            before = self._jobs_as_read(name)
            for job_id, job in self._data[name]["jobs"].items():
                fault = model.fault(job_id, job) if before.get(job_id) != job else ""
                if fault:
                    sys.exit(f"REFUSED: {job_id}: {fault}: nothing written")

    def _in_order(self, changed):
        """The job files first. A job moves by being written in its new file before it leaves the old one, so a stop
        between the two loses none."""
        to_ended = "ended" in changed and len(self.ended) > len(self._jobs_as_read("ended"))
        first = ("ended", "jobs") if to_ended else ("jobs", "ended")
        return sorted(changed, key=(*first, *NAMES[2:]).index)


def read(env):
    return Records(env)


_open = {}  # {folder: the records being changed now}: an edit inside an edit is the same one


@contextlib.contextmanager
def edit(env):
    where = folder(env)
    if where in _open:
        yield _open[where]
        return
    with lock(env):
        _open[where] = rec = Records(env)
        try:
            yield rec
            rec.save()
        finally:
            del _open[where]
