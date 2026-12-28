"""One run of the day: its start, its checks, its end, and what went wrong in it. Example: run.py start by-hand."""

import argparse
import datetime
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check
import dashboard
import jobs
import jsenv
import model
import runlog
import settings
import store
from privacy import no_pay

LIMIT = 600  # seconds the setup check may take


def problem(env, step, what, do="", key=""):
    print("PROBLEM " + runlog.text(env, what) + (f" -> {do}" if do else ""))
    runlog.note(env, step, what, do, key)


def start(env, how):
    """open a run; refused while another one is open"""
    store.at_home(env)
    held = runlog.rows(env)
    if runlog.open_run(held):
        sys.exit(f"a run started {runlog.open_run(held)['time'][:16]} has no end: no new run started")
    last = runlog.last_run(held)
    if last and last["result"] == "started":
        runlog.append(env, {"step": "run", "result": "stopped", "note": "it had no end"})
        print(f"the run of {last['time'][:16]} had no end: logged as stopped")
    runlog.append(env, {"step": "run", "result": "started", "note": how})
    said = " ".join(f"{k}={settings.value(env, k)}" for k in ("ASK_FIRST", "APPLY_FITS", "LETTERS"))
    print(f"run started ({how}); {said}")


def checks(env):
    """what the days changed by themselves: ended postings, steps with no calendar event; then the setup"""
    with store.edit(env) as rec:
        ended = jobs.posting_ended(rec, rec["questions"].get("questions") or {})
        no_event = check.no_event(env, rec)
        for job_id, n, _ in no_event:
            words = model.CALENDAR.format(n=n)
            if words not in [t["text"] for t in rec.jobs[job_id].get("todo") or []]:
                jobs.todo_add(rec, job_id, "todo", words, owner="claude", closes="event")
        quiet = [i for i in rec.jobs if model.stage(rec.jobs, i) == "no-answer"]
    print("\n".join([*(no_pay(line) for line in ended), f"no answer for {model.NO_ANSWER_DAYS} days: {len(quiet)}"]))
    for job_id, n, step in no_event:
        what = f"{job_id} step {n} {step['name']} {step['date']} {step['time']}: no calendar event on record"
        do = f"create it, or find it and record its id: track.py step {job_id} set {n} event=<id>"
        problem(env, "calendar", what, do, f"calendar {job_id} {n}")
    check_setup(env)


def check_setup(env):
    """The setup check's warnings, as problems of the run, and its last line."""
    command = [sys.executable, "-I", "-B", "-X", "utf8", jsenv.SCRIPTS / "check_setup.py", "--env", env.file]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                              errors="replace", timeout=LIMIT)  # fmt: skip
    except subprocess.TimeoutExpired:
        problem(env, "setup check", f"it took over {LIMIT} s")
        return
    said = [line for line in done.stdout.splitlines() if line.strip()]
    for line in said:
        if line.startswith(("WARN", "FAIL")):
            problem(env, "setup check", line, key=f"setup {line.partition(' - ')[0]}")
    print(said[-1] if said else "PROBLEM the setup check said nothing")


def finish(env, result):
    """close the run: ended jobs put away, the pages checked, its problems listed"""
    with store.edit(env) as rec:
        moved = jobs.archive(rec)
        to_check = {i: job["employer"] for i, job in rec.jobs.items()
                    if any(t["text"] == model.FULL_CHECK for t in job.get("todo") or [])}  # fmt: skip
    print(f"{len(moved)} ended job(s) put away")
    for job_id, employer in to_check.items():
        what, do = (
            f"{job_id}: a hiring step with no full employer check",
            f'screen.py start <folder> --check "{employer}"',
        )
        runlog.note(env, "employer check", what, do, f"full {job_id}")
    behind = dashboard.behind(env)
    if behind:
        do = "dashboard.py render <folder>, then publish what it names"
        problem(env, "pages", f"behind the records: {', '.join(behind)}", do, "pages")
    held = runlog.rows(env)
    last = runlog.last_run(held)
    if last and last["result"] == "started":
        runlog.append(env, {"step": "run", "result": result})
        print("\n".join(filter(None, (runlog.funnel(held), f"run finished ({result})"))))
    else:
        print("no run was open: nothing to end")
    found = runlog.problems(held)
    print("\n".join([f"problems: {len(found) or 'none'}", *(f"- {runlog.problem(row)}" for row in found)]))
    return 1 if behind else 0


def log(env, step, result, note):
    """a step of the run and how it went"""
    runlog.append(env, {"step": step, "result": result, "note": runlog.text(env, note)})
    print(f"logged: {step} {result}")


def noted(env, step, what, do):
    """something that went wrong, and what the person can do about it"""
    problem(env, step, what, do, f"{step} {what}")


def due(env):
    """whether today's run is still to be done (SEARCH_DAYS, SEARCH_TIME)"""
    now, names = datetime.datetime.now(), ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    days, at = settings.value(env, "SEARCH_DAYS"), settings.value(env, "SEARCH_TIME")
    wanted = {"daily": names, "weekdays": names[:5], "none": ()}.get(days, days.split(","))
    last = (runlog.starts(runlog.rows(env)) or [""])[-1]
    if names[now.weekday()] not in wanted:
        print(f"not due: no run on {now:%a} (SEARCH_DAYS={days})")
    elif f"{now:%H:%M}" < at.zfill(5):
        print(f"not due: today's run is at {at}")
    elif last[:10] == model.today():
        print(f"not due: today's run started at {last[11:16]}")
    else:
        print(f"due: today's {at} run has not started")


def last(env):
    """when the run before this one started: what happened since is this run's to read"""
    held = runlog.rows(env)
    before = runlog.starts(held)[: -1 if runlog.open_run(held) else None]
    print(before[-1] if before else "no run yet")


def main(argv):
    parser = argparse.ArgumentParser(prog="run.py", description=__doc__)
    parser.add_argument("--env", help="the job-search.env to use")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    calls = {
        "start": (start, {"how": ("by-hand", "scheduled")}),
        "checks": (checks, {}),
        "finish": (finish, {"result": runlog.RESULTS[1:]}),
        "log": (log, {"step": None, "result": runlog.RESULTS, "note": ""}),
        "problem": (noted, {"step": None, "what": None, "do": ""}),
        "due": (due, {}),
        "last": (last, {}),
    }
    for name, (act, words) in calls.items():
        p = commands.add_parser(name, help=act.__doc__, description=act.__doc__)
        for word, given in words.items():
            p.add_argument(word, choices=given or None, nargs="?" if given == "" else None, default="")
    a = vars(parser.parse_args(argv))
    act, words = calls[a["command"]]
    return act(jsenv.load(a["env"], __file__), *(a[w] for w in words))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
