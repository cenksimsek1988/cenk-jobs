"""The record files of the scripts not yet moved to store.edit: read one, write it back when nobody else changed it
meanwhile. The files, the lock and the replace are store.py's.

    data, base = recordlib.load(env, "logins", {"logins": []})
    recordlib.save(env, "logins", data, base, "logins.py")    # exit 3 when the file changed since it was read
"""

import contextlib
import copy
import errno
import hashlib
import json
import os
import re
import sys
import time

import store

STALE_EXIT = 3
DEFAULTS = {  # kind: (the key that may name another file, the file)
    "logins": ("LOGINS", "apply/logins.json"),
    "questions": ("QUESTIONS", "apply/questions.json"),
    "sessions": ("SESSIONS", "apply/sessions.json"),
    "employer-checks": ("EMPLOYER_CHECKS", "apply/employer-checks.json"),
    "searches": ("SEARCHES", "apply/searches.json"),
    "career": ("MASTER_RECORD", "career-records/career.json"),
    "offers": ("OFFERS", "apply/offers.json"),
}
shown = store.shown


class NotObject(ValueError):
    """A record file that is JSON with no object at its top."""


class Busy(OSError):
    """Another command holds the records for longer than a reader waits."""


def path(env, kind):
    key, default = DEFAULTS[kind]
    return env.path(key) if env.get(key) else os.path.normpath(os.path.join(env.home, default))


def projects_dir(env):
    """The folder the app keeps this main folder's transcripts in."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(base, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(env.home)))


def hide(env, text):
    """A text without the folders that name the person's account. Example: "C:\\Users\\jane\\x.json" is "~\\x.json"."""
    for folder, word in ((projects_dir(env), "<transcripts>"), (os.path.expanduser("~"), "~")):
        parts = [re.escape(part) for part in re.split(r"[\\/]+", folder) if part]
        if len(parts) > 1:  # never a bare drive, nor "/"
            lead = r"[\\/]+" if folder[:1] in ("\\", "/") else ""
            text = re.sub("(?i)" + lead + r"[\\/]+".join(parts) + r"(?![\w-])", lambda found, w=word: w, text)
    return text


# --- read ---


def read_raw(file, owner=None):
    return store._bytes(file)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else ""


def fingerprint(file):
    return _sha(read_raw(file))


def read_json(file, owner=None):
    raw = read_raw(file)
    if raw is None:
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), file)
    return json.loads(raw.decode("utf-8-sig"))


def parse_object(raw):
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict):
        raise NotObject(f"a {type(data).__name__} at the top, not a JSON object")
    return data


def broken(env, file, problem):
    where = f" (line {problem.lineno} column {problem.colno})" if isinstance(problem, json.JSONDecodeError) else ""
    what = str(problem) if isinstance(problem, NotObject) else f"is no valid JSON{where}"
    return f"{shown(env, file)} {what}: put it right from its last good copy"


def load(env, kind, default=None):
    """(data, fingerprint); (a copy of default, "") when there is no file yet."""
    raw = read_raw(path(env, kind))
    if raw is None:
        return copy.deepcopy(default if default is not None else {}), ""
    return parse_object(raw), _sha(raw)


def load_or_exit(env, kind, default=None):
    try:
        return load(env, kind, default)
    except ValueError as problem:
        sys.exit(broken(env, path(env, kind), problem))


# --- write ---


@contextlib.contextmanager
def locked(env, *files):
    """The records' one lock, whatever the files."""
    with store.lock(env):
        yield


def stale(env, file):
    sys.stderr.write(f"STALE: {shown(env, file)} changed since it was read: run the command again\n")
    raise SystemExit(STALE_EXIT)


def at_home(env):
    """Records that live on another machine are never written here (RECORDS_HOME)."""
    if env.get("RECORDS_HOME"):
        sys.exit(f"REFUSED: the records live in {env.get('RECORDS_HOME')} (RECORDS_HOME): nothing written here")


def checked(env, writes, indent=2):
    """[(file, text, base)] of [(kind, data, base, ...)], every base held against its file before the first write."""
    plans = []
    for kind, data, base, *_ in writes:
        file = path(env, kind)
        raw = read_raw(file)
        if _sha(raw) != base:
            stale(env, file)
        same = raw is not None and json.loads(raw.decode("utf-8-sig")) == data
        text = json.dumps(data, ensure_ascii=False, indent=indent) + "\n"
        utf8(text, shown(env, file))
        plans.append((file, None if same else text, base))
    if any(text for _, text, _ in plans):
        at_home(env)
    return plans


def written(env, plans, script="", before=()):
    """The files' new fingerprints, in order."""
    out = []
    for file, text, base in plans:
        if text is not None:
            store.write_file(file, text)
        out.append(base if text is None else _sha(text.encode("utf-8")))
    return out


def save_many(env, writes, script="", indent=2):
    with store.lock(env):
        return written(env, checked(env, writes, indent))


def save(env, kind, data, base, script="", ids=(), indent=2, was=None):
    return save_many(env, [(kind, data, base)], script, indent)[0]


def utf8(text, where):
    """A text's bytes; one that holds half a character, which no file can, ends in one line."""
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError as problem:
        sys.exit(f"{where}: cannot be written ({problem.reason} at character {problem.start}): nothing written")


def write_file(file, text, where=None):
    utf8(text, where or os.path.basename(file))
    store.write_file(file, text)


def retried_remove(file):
    """True when the file is gone, False when another program holds it."""
    try:
        store.remove(file)
        return True
    except OSError:
        return False


def retried_replace(temporary, file):
    for _ in range(store.TRIES - 1):
        try:
            return os.replace(temporary, file)
        except PermissionError:
            time.sleep(0.05)
    return os.replace(temporary, file)
