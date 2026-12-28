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
NAMES = ("jobs", "ended", "employer-checks", "questions", "logins", "searches", "offers")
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

_held = {}  # the folder: how many times this process holds its lock


def _lock(fd, take):
    """The system's own lock on the open file: freed when its process ends, killed or not."""
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 1 << 30, 0)  # far past the end: the file stays readable to a sync client
        msvcrt.locking(fd, msvcrt.LK_NBLCK if take else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB if take else fcntl.LOCK_UN)


@contextlib.contextmanager
def lock(env, wait=LOCK_WAIT):
    """Hold the records folder for one read and write. Taken again inside, it is the same lock."""
    where = folder(env)
    if _held.get(where):
        _held[where] += 1
        try:
            yield
        finally:
            _held[where] -= 1
        return
    os.makedirs(where, exist_ok=True)
    fd = os.open(os.path.join(where, ".lock"), os.O_RDWR | os.O_CREAT)
    end = time.monotonic() + wait
    try:
        while True:
            try:
                _lock(fd, True)
                break
            except OSError as fault:
                if fault.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    break  # a disk that knows no locks: one writer is all it can have
                if time.monotonic() >= end:
                    sys.exit("another command is writing the records: run this one again")
                time.sleep(0.05)
        _held[where] = 1
        yield
    finally:
        _held.pop(where, None)
        os.close(fd)  # frees the lock too


# --- the records ---


class Records:
    def __init__(self, env):
        self.env = env
        self._data = {}
        self._was = {}  # each file's text as read, to write only what changed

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

    def _load(self, name):
        if name not in NAMES:
            raise KeyError(name)
        file = path(self.env, name)
        raw = read_bytes(file)
        if raw is None and not _held.get(folder(self.env)) and os.path.isdir(folder(self.env)):
            with lock(self.env):  # on a synced disk a file is gone for the moment another command replaces it
                raw = read_bytes(file)
        versioned = name in ("jobs", "ended")
        if raw is None:
            if versioned and read_bytes(path(self.env, "ended" if name == "jobs" else "jobs")) is not None:
                sys.exit(f"{shown(self.env, file)} is missing: put it back from its last good copy")
            return {"version": VERSION, "jobs": {}} if versioned else {}
        said = f"{shown(self.env, file)} cannot be read"
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except ValueError as fault:
            sys.exit(f"{said} ({fault}): put it back from its last good copy")
        if not isinstance(data, dict) or versioned and not isinstance(data.get("jobs"), dict):
            sys.exit(f"{said}: it is no record file")
        if versioned and data.get("version") != VERSION:
            sys.exit(f"{said}: its version is {data.get('version')}, this plugin reads {VERSION}")
        self._was[name] = to_text(data)
        if name == "ended":  # a stop between the two files leaves a job in both: the open one is the newer
            for job_id in set(data["jobs"]) & set(self.jobs):
                del data["jobs"][job_id]
        return data

    def save(self):
        """Write the files that changed. A job moves by being written in its new file before it leaves the old one."""
        texts = {name: to_text(data) for name, data in self._data.items()}
        changed = [name for name in self._data if texts[name] != self._was.get(name)]
        for name in ("jobs", "ended"):
            if name in changed:
                before = json.loads(self._was[name])["jobs"] if name in self._was else {}
                for job_id, job in self._data[name]["jobs"].items():
                    fault = model.fault(job_id, job) if before.get(job_id) != job else ""
                    if fault:
                        sys.exit(f"REFUSED: {job_id}: {fault}: nothing written")
        if not changed:
            return []
        at_home(self.env)
        grew = "ended" in self._was and len(self.ended) > len(json.loads(self._was["ended"])["jobs"])
        order = {"ended": 0 if grew or "ended" not in self._was else 2, "jobs": 1}
        for name in sorted(changed, key=lambda name: order.get(name, 3)):
            write_file(path(self.env, name), texts[name])
            self._was[name] = texts[name]
        return changed


def read(env):
    return Records(env)


_open = {}  # the records being changed now, by folder: an edit inside an edit is the same one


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
