"""The test runners' load limits (0.123.0, tests/runguard.py), checked without loading the machine: every case is
bounded (at most 8 short-lived child processes, each under 30 s) and runs in its own empty folder, never on records.

    python -I tests/runguard_cases.py <empty work folder> <case>

cases: jobs, workers, lock, busy, stale, peak, refuse, orphan, stopped, batch, progress. Exit 0 and "ok <case>", or 1 and what failed.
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


SLEEPER = "import time; time.sleep(60)"  # a stand-in part's child: ends by itself after 60 s at most


def wait_gone(pids, seconds=20):
    """True once none of pids runs, within seconds."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not any(runguard.alive(p) for p in pids):
            return True
        time.sleep(0.5)
    return False


def case_orphan(work):
    """A parent that registers a part with the watchdog and is then killed: the watchdog stops the part and the child
    it started within 20 s. Bounded: two sleepers of at most 60 s."""
    part_py, parent_py = os.path.join(work, "part.py"), os.path.join(work, "parent.py")
    with open(part_py, "w", encoding="utf-8") as fh:
        fh.write("import subprocess, sys\n"
                 f"c = subprocess.Popen([sys.executable, '-I', '-c', {SLEEPER!r}])\n"
                 "print(c.pid, flush=True)\n"
                 "c.wait()\n")
    with open(parent_py, "w", encoding="utf-8") as fh:
        fh.write("import os, subprocess, sys, time\n"
                 f"sys.path.insert(0, {HERE!r})\n"
                 "import runguard\n"
                 f"w = runguard.Watchdog({work!r})\n"
                 f"part = subprocess.Popen([sys.executable, '-I', {part_py!r}], stdout=subprocess.PIPE, text=True,\n"
                 "                        start_new_session=os.name != 'nt')\n"
                 "w.register(part.pid)\n"
                 "print(part.pid, part.stdout.readline().strip(), w.proc.pid, flush=True)\n"
                 "time.sleep(60)\n")
    parent = subprocess.Popen([sys.executable, "-I", parent_py], stdout=subprocess.PIPE, text=True,
                              stdin=subprocess.DEVNULL)
    try:
        part, child, watcher = (int(x) for x in parent.stdout.readline().split())
    except ValueError:
        parent.kill()
        return "the stand-in parent did not start its part"
    parent.kill()  # a hard stop: no handler of the parent's runs
    parent.wait(timeout=CHILD_TIMEOUT)
    if not wait_gone([part, child]):
        for pid in (part, child):
            runguard.kill_tree(pid)
        return "the part and its child still ran 20 s after their parent was killed"
    if not wait_gone([watcher], 10):
        runguard.kill_tree(watcher)
        return "the watchdog did not end after stopping the parts"
    return None


def case_stopped(work):
    """parallel.py killed hard 8 s after its start (--jobs 1, its own temp folder): its part is gone within 20 s.
    Bounded: one part, and anything left is stopped by the case."""
    folder = os.path.join(work, "tmp")
    os.makedirs(folder, exist_ok=True)
    env = env_with(CENK_TEST_LOCK="off", TMP=folder, TEMP=folder, TMPDIR=folder)
    proc = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "parallel.py"), "--jobs", "1"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, env=env)
    time.sleep(8)
    lists = [os.path.join(folder, d, "parts.pids") for d in os.listdir(folder) if d.startswith("cenk-jobs-parallel-")]
    pids = runguard._registered(lists[0]) if lists else []
    proc.kill()
    proc.wait(timeout=CHILD_TIMEOUT)
    if not pids:
        return "no part was registered 8 s after the start"
    if not wait_gone(pids):
        for pid in pids:
            runguard.kill_tree(pid)
        return f"{len(pids)} part(s) still ran 20 s after parallel.py was killed"
    return None


def case_batch(work):
    """migrate_records.run_commands runs at most AT_ONCE commands at a time: 7 stand-in commands of 0.3 s each on
    both copies, their start and end times counted: at most 2 x AT_ONCE processes at once."""
    scripts = os.path.normpath(os.path.join(HERE, "..", "plugins", "cenk-jobs", "scripts"))
    sys.path.insert(0, scripts)
    import migrate_records as mr  # noqa: E402
    log = os.path.join(work, "times.txt")
    stamp = (f"import time; f = open({log!r}, 'a'); f.write(f'S {{time.monotonic()}}\\n'); f.flush(); time.sleep(0.3); "
             "f.write(f'E {time.monotonic()}\\n')")
    homes = []
    for name in ("old", "new"):
        os.makedirs(os.path.join(work, name), exist_ok=True)
        homes.append(os.path.join(work, name, "job-search.env"))
    mr.COMMANDS = [["stand-in.py", str(n)] for n in range(7)]
    mr.cli.child = lambda *args: [sys.executable, "-I", "-c", stamp]
    mr.run_commands(*homes)
    events = []
    with open(log, encoding="utf-8") as fh:
        for line in fh:
            kind, at = line.split()
            events.append((float(at), 1 if kind == "S" else -1))
    live = peak = 0
    for _, step in sorted(events, key=lambda e: (e[0], e[1])):
        live += step
        peak = max(peak, live)
    if len(events) != 28:
        return f"{len(events) // 2} of 14 stand-in processes ran"
    if peak > 2 * mr.AT_ONCE:
        return f"{peak} processes at once, over 2 x AT_ONCE = {2 * mr.AT_ONCE}"
    return None


def case_progress(work):
    """parallel.py prints one line as each part ends, with its own counts (a part's output file, made up)."""
    import io
    import contextlib
    import types
    sys.path.insert(0, HERE)
    import parallel  # noqa: E402
    out = os.path.join(work, "part002.out")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("PASS header check\n@@parallel home 4\nPASS one\nFAIL two\nPASS three\n@@parallel end\n"
                 "2 passed, 1 failed\n")
    res = parallel.Result(1, 90, out)
    part = types.SimpleNamespace(n=1, homes=[types.SimpleNamespace(label="0.83.0: every command")])
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        parallel.progress(part, res, 1, 2, time.monotonic() - 120)
    line = said.getvalue().strip()
    want = "part 2 of 2 done, 1 of 2 so far (0.83.0): 2 passed, 1 failed, 1.5 min; run 2.0 min"
    return None if line == want else f"the line was {line!r}"


CASES = {"jobs": case_jobs, "workers": case_workers, "lock": case_lock, "busy": case_busy, "stale": case_stale,
         "peak": case_peak, "refuse": case_refuse,
         "orphan": case_orphan, "stopped": case_stopped, "batch": case_batch,
         "progress": case_progress}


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
