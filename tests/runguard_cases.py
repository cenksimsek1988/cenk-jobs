"""The test runners' load limits (0.123.0, tests/runguard.py), checked without loading the machine: every case is
bounded (at most 8 short-lived child processes, each under 30 s) and runs in its own empty folder, never on records.

    python -I tests/runguard_cases.py <empty work folder> <case>

cases: jobs, workers, lock, busy, stale, peak, refuse. Exit 0 and "ok <case>", or 1 and what failed.
"""
import concurrent.futures
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runguard  # noqa: E402

CHILD_TIMEOUT = 30  # seconds any child of a case may take


def env_with(**pairs):
    """The current environment with these variables set ("" removes one)."""
    out = {k: v for k, v in os.environ.items() if k not in pairs}
    out.update({k: v for k, v in pairs.items() if v != ""})
    return out


def in_child(code, **pairs):
    """runguard as a child process sees it with these variables: its printed answer."""
    res = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import runguard; "
                          + code], capture_output=True, text=True, timeout=CHILD_TIMEOUT, env=env_with(**pairs),
                         stdin=subprocess.DEVNULL)
    return res.stdout.strip()


def case_jobs(_work):
    want = [("", "2"), ("3", "3"), ("0", "2"), ("x", "2"), ("50", "8")]
    for given, expected in want:
        got = in_child("print(runguard.jobs())", CENK_TEST_JOBS=given)
        if got != expected:
            return f"CENK_TEST_JOBS={given!r}: {got} parts, not {expected}"
    return None


def case_workers(_work):
    cap = str(max(1, min(4, os.cpu_count() or 1)))
    for pairs, expected in (({"COMMANDS_WORKERS": "", "CENK_PARALLEL_PART": ""}, cap),
                            ({"COMMANDS_WORKERS": "", "CENK_PARALLEL_PART": "1"}, "2"),
                            ({"COMMANDS_WORKERS": "6", "CENK_PARALLEL_PART": "1"}, "6")):
        got = in_child("print(runguard.workers())", **pairs)
        if got != expected:
            return f"{pairs}: {got} workers, not {expected}"
    return None


def case_lock(work):
    os.environ.pop("CENK_TEST_LOCK", None)
    path = runguard.lock_path(work)
    with runguard.full_run(work) as held:
        if held != path or not os.path.exists(path):
            return "the lock file is not there while the run holds it"
    if os.path.exists(path):
        return "the lock file is left after the run"
    return None


def case_busy(work):
    """A second run, in another process, is refused while the first holds the lock; free again after."""
    os.environ.pop("CENK_TEST_LOCK", None)
    code = (f"import sys; sys.path.insert(0, {HERE!r}); import runguard\n"
            "try:\n"
            f"    with runguard.full_run({work!r}): print('took')\n"
            "except runguard.Busy as b: print('busy')\n")
    run = lambda: subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True,  # noqa: E731
                                 timeout=CHILD_TIMEOUT, stdin=subprocess.DEVNULL, env=env_with(CENK_TEST_LOCK=""))
    with runguard.full_run(work):
        during = run().stdout.strip()
    after = run().stdout.strip()
    if during != "busy":
        return f"a second run while one holds the lock: {during or 'no answer'}, not busy"
    if after != "took":
        return f"a run after the first ended: {after or 'no answer'}, not took"
    return None


def case_stale(work):
    """A lock left by a process that ended is taken over."""
    os.environ.pop("CENK_TEST_LOCK", None)
    gone = subprocess.Popen([sys.executable, "-I", "-c", "pass"], stdin=subprocess.DEVNULL)
    gone.wait(timeout=CHILD_TIMEOUT)
    with open(runguard.lock_path(work), "w", encoding="utf-8") as fh:
        fh.write('{"pid": %d, "started": "earlier"}' % gone.pid)
    if runguard.alive(gone.pid):
        return None  # the id was reused at once: nothing to judge here
    try:
        with runguard.full_run(work):
            pass
    except runguard.Busy as busy:
        return f"a lock of an ended process blocked the run: {busy}"
    return None


def case_peak(_work):
    """A pool sized by runguard.workers() inside a parallel part never runs more children at once than that: 8 short
    children, counted while they run."""
    os.environ["CENK_PARALLEL_PART"] = "1"
    os.environ.pop("COMMANDS_WORKERS", None)
    cap = runguard.workers()
    live, peak, lock = [0], [0], threading.Lock()

    def child(_):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        try:
            subprocess.run([sys.executable, "-I", "-c", "import time; time.sleep(0.3)"], timeout=CHILD_TIMEOUT,
                           stdin=subprocess.DEVNULL, check=True)
        finally:
            with lock:
                live[0] -= 1

    began = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=cap) as ex:
        list(ex.map(child, range(8)))
    if peak[0] > cap:
        return f"{peak[0]} children at once, over the cap of {cap}"
    if time.monotonic() - began > 4 * CHILD_TIMEOUT:
        return "the bounded pool took too long"
    return None


def case_refuse(work):
    """parallel.py itself starts no part while another full run holds the lock: one line, exit 2. Bounded: --jobs 1,
    and a run that did start anyway is stopped with its whole process tree after 60 s."""
    os.environ.pop("CENK_TEST_LOCK", None)
    folder = os.path.join(work, "tmp")
    os.makedirs(folder, exist_ok=True)
    env = env_with(CENK_TEST_LOCK="", TMP=folder, TEMP=folder, TMPDIR=folder)
    sys.path.insert(0, HERE)
    import parallel  # noqa: E402  (its kill(): the part's whole process tree, taskkill /T on Windows)
    with runguard.full_run(folder):
        proc = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "parallel.py"), "--jobs", "1"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env,
                                text=True, start_new_session=os.name != "nt")
        try:
            out, err = proc.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            parallel.kill(proc)
            return "parallel.py ran while another run held the lock (stopped after 60 s)"
    if proc.returncode != 2 or "another full test run holds" not in err:
        return f"exit {proc.returncode}, not 2 with the lock's line: {(err or out).strip()[-200:]}"
    return None


CASES = {"jobs": case_jobs, "workers": case_workers, "lock": case_lock, "busy": case_busy, "stale": case_stale,
         "peak": case_peak, "refuse": case_refuse}


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in CASES:
        sys.exit(f"usage: runguard_cases.py <empty work folder> <{'|'.join(CASES)}>")
    work, name = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    problem = CASES[name](work)
    if problem:
        print(f"FAIL {name}: {problem}")
        return 1
    print(f"ok {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
