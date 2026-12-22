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

The watchdog (0.123.0): parallel.py's parts run in their own process groups, so a parallel.py that is stopped (its
session ended, the Bash tool's limit, a kill) used to leave them running for the rest of the hour. A small watcher
process, started by parallel.py, checks every second whether parallel.py still runs; once it does not, it stops every
part still registered, with its whole process tree, and ends.

    python -I runguard.py watch <parent pid> <part list file>
"""
import contextlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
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
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            except OSError as problem:  # another user's lock of an ended run: this user may not remove it
                raise Busy(f"{path} is left by an ended run (process {owner}) and cannot be removed here "
                           f"({type(problem).__name__}): delete it by hand") from None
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


def kill_tree(pid):
    """Stops a process and every process it started: taskkill /T on Windows; on POSIX its process group, when it leads
    one (parallel.py starts each part as a session leader), else the process alone."""
    if not alive(pid):
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=60)
        return
    try:
        if os.getpgid(pid) == pid:
            os.killpg(pid, signal.SIGKILL)
        else:
            os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


def _registered(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return sorted({int(x) for x in fh.read().split() if x.strip().isdigit()})
    except OSError:
        return []


class Watchdog:
    """parallel.py's side of the watcher: register(pid) when a part starts, unregister(pid) when it ends."""

    def __init__(self, folder, parent=None):
        self.path = os.path.join(folder, "parts.pids")
        self.lock = threading.Lock()
        open(self.path, "w", encoding="utf-8").close()
        self.proc = subprocess.Popen(
            [sys.executable, "-I", "-B", os.path.abspath(__file__), "watch", str(parent or os.getpid()), self.path],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=os.name != "nt",
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0)

    def _write(self, pids):
        tmp = self.path + ".tmp"
        with contextlib.suppress(OSError):  # the run's folder may be gone already (a stopped run)
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write("".join(f"{p}\n" for p in sorted(pids)))
            os.replace(tmp, self.path)

    def register(self, pid):
        with self.lock:
            self._write(set(_registered(self.path)) | {pid})

    def unregister(self, pid):
        with self.lock:
            self._write(set(_registered(self.path)) - {pid})

    def close(self):
        """A run that ended on its own: the watcher is no longer needed."""
        with contextlib.suppress(OSError):
            self.proc.kill()
        with contextlib.suppress(Exception):
            self.proc.wait(timeout=10)


def watch(parent, path, every=1.0, most=24 * 3600):
    """The watcher's loop: once parent no longer runs, every registered part is stopped with its tree. Ends then, or
    after most seconds."""
    began = time.monotonic()
    while alive(parent) and time.monotonic() - began < most:
        time.sleep(every)
    for pid in _registered(path):
        kill_tree(pid)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "watch":
        sys.exit(watch(int(sys.argv[2]), sys.argv[3]))
    sys.exit("usage: runguard.py watch <parent pid> <part list file>")
