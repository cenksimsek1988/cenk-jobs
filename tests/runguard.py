"""Load limits for the test runners (0.123.0): how many parts tests/parallel.py runs at once, how many children
tests/commands.py's pools start, and one full run per computer at a time.

Why: on Windows every process start passes the endpoint protection's scan (0.6 to 1.1 s each, seen Oct 2026), and
run.sh starts several processes per check. Six parts at once, each with a commands.py pool of max(4, CPU count)
children inside, kept the machine at its limit for an hour; a second run started by another session doubled that.

    CENK_TEST_JOBS     parts parallel.py runs at once when --jobs is not given (default 2, at most 8)
    COMMANDS_WORKERS   children a commands.py pool runs at once (default min(4, CPU count); 2 inside a parallel part)
    CENK_TEST_LOCK     "off" skips the one-run-per-computer lock (the lock's own tests use it)

The lock is a file in the temporary folder holding the owner's process id; a lock whose process has ended is taken
over, so a crashed run never blocks the next one.
"""
import contextlib
import json
import os
import tempfile
import time

DEFAULT_JOBS = 2
MAX_JOBS = 8
LOCK_NAME = "cenk-jobs-full-test-run.lock"
PART_ENV = "CENK_PARALLEL_PART"  # set by parallel.py for its parts: pools inside them stay small


def _number(name, fallback):
    try:
        value = int(str(os.environ.get(name, "")).strip())
    except ValueError:
        return fallback
    return value if value >= 1 else fallback


def jobs():
    """The parts parallel.py runs at once by default: CENK_TEST_JOBS, else 2; never more than 8."""
    return min(_number("CENK_TEST_JOBS", DEFAULT_JOBS), MAX_JOBS)


def workers():
    """The children a commands.py pool runs at once: COMMANDS_WORKERS, else 2 inside a parallel part, else
    min(4, CPU count)."""
    given = _number("COMMANDS_WORKERS", 0)
    if given:
        return given
    if os.environ.get(PART_ENV):
        return 2
    return max(1, min(4, os.cpu_count() or 1))


def alive(pid):
    """Whether a process with this id runs now."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Busy(Exception):
    """Another full run holds the lock."""


def lock_path(folder=None):
    return os.path.join(folder or tempfile.gettempdir(), LOCK_NAME)


def _owner(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return int(data.get("pid", 0)), str(data.get("started", ""))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0, ""


@contextlib.contextmanager
def full_run(folder=None, pid=None):
    """Holds the one-run-per-computer lock while the block runs. Raises Busy naming the running owner. A lock left
    by an ended process is taken over. CENK_TEST_LOCK=off: no lock."""
    if os.environ.get("CENK_TEST_LOCK", "").strip().lower() == "off":
        yield None
        return
    path = lock_path(folder)
    me = pid or os.getpid()
    body = json.dumps({"pid": me, "started": time.strftime("%Y-%m-%d %H:%M:%S")})
    for _ in range(2):  # a stale lock: removed once, then taken
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            owner, started = _owner(path)
            if owner and owner != me and alive(owner):
                raise Busy(f"another full test run holds {path} (process {owner}, started {started})")
            with contextlib.suppress(OSError):
                os.remove(path)
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
        break
    else:
        raise Busy(f"the lock {path} could not be taken")
    try:
        yield path
    finally:
        if _owner(path)[0] == me:
            with contextlib.suppress(OSError):
                os.remove(path)
