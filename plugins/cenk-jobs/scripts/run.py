"""One run of the day: its start, its checks, its end, and what went wrong in it. Example: run.py start by-hand."""

import argparse
import datetime
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cascade  # noqa: E402
import check  # noqa: E402
import choices  # noqa: E402
import cli  # noqa: E402
import dashboard  # noqa: E402
import jobs  # noqa: E402
import jsenv  # noqa: E402
import model  # noqa: E402
import recordlib  # noqa: E402
import runlog  # noqa: E402
import store  # noqa: E402
from privacy import no_pay  # noqa: E402

LIMIT = 600  # seconds a script the run calls may take


def call(env, script, *words):
    """(what a script of the plugin printed, whether it ended well)."""
    command = cli.child(str(jsenv.SCRIPTS / script), *words, "--env", env.file)
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return [f"it took over {LIMIT} s"], False
    said = (done.stdout or "") + (done.stderr if done.returncode else "")
    return [line.rstrip() for line in said.splitlines() if line.strip()], not done.returncode


def problem(env, step, what, do="", key=""):
    print("PROBLEM " + no_pay(recordlib.hide(env, what)) + (f" -> {do}" if do else ""))
    runlog.note(env, step, what, do, key)


def start(env, how):
    """open a run; refused while another one is open"""
    recordlib.at_home(env)
    held = runlog.rows(env)
    if runlog.open_run(held):
        sys.exit(f"a run started {held and runlog.open_run(held)['time'][:16]} has no end: no new run started")
    last = runlog.last_run(held)
    if last and last["result"] == "started":
        runlog.append(env, {"step": "run", "result": "stopped", "note": "it had no end"})
        print(f"the run of {last['time'][:16]} had no end: logged as stopped")
    runlog.append(env, {"step": "run", "result": "started", "note": how})
    settings = " ".join(f"{k}={choices.value(env, k)[0]}" for k in ("APPLY", "ASK_FIRST", "APPLY_FITS", "LETTERS"))
    print(f"run started ({how}); {settings}")


def checks(env):
    """what the days changed by themselves: ended postings, steps with no calendar event; then the setup"""
    with store.edit(env) as rec:
        ended = jobs.posting_ended(rec, rec["questions"].get("questions") or {})
        events = check.no_event(env, rec)
        for job_id, n, _ in events:
            words = model.CALENDAR.format(n=n)
            if words not in [t["text"] for t in rec.jobs[job_id].get("todo") or []]:
                jobs.todo_add(rec, job_id, "todo", words, owner="claude", closes="event")
        quiet = [i for i in rec.jobs if model.stage(rec.jobs, i) == "no-answer"]
    print("\n".join([*(no_pay(line) for line in ended), f"no answer for {model.NO_ANSWER_DAYS} days: {len(quiet)}"]))
    for job_id, n, step in events:
        what = f"{job_id} step {n} {step['name']} {step['date']} {step['time']}: no calendar event on record"
        do = f"create it, or find it and record its id: track.py step {job_id} set {n} event=<id>"
        problem(env, "calendar", what, do, f"calendar {job_id} {n}")
    said, _ = call(env, "check_setup.py")
    for line in said:
        if line.startswith(("WARN", "FAIL")):
            head, _, detail = line.partition(" - ")
            problem(env, "setup check", " ".join(line.split()), key=f"setup {head}")
    print(said[-1] if said else "PROBLEM the setup check said nothing")


def finish(env, result):
    """close the run: ended jobs put away, the pages checked, its problems listed"""
    held = runlog.rows(env)
    open_since = (runlog.last_run(held) or {}) if (runlog.last_run(held) or {}).get("result") == "started" else {}
    with store.edit(env) as rec:
        moved = jobs.archive(rec)
        for job_id, job in rec.jobs.items():
            if any(t["text"] == model.FULL_CHECK for t in job.get("todo") or []):
                do = f'workflow_args.py --screen "{job["employer"]}" --out <dir>'
                runlog.note(env, "employer check", f"{job_id}: a hiring step with no full employer check", do, f"full {job_id}")
    print(f"{len(moved)} ended job(s) put away")
    behind = dashboard.behind(env)
    if behind:
        do = "dashboard.py render <folder>, then publish what it names"
        problem(env, "pages", f"behind the records: {', '.join(behind)}", do, "pages")
    if open_since:
        runlog.append(env, {"step": "run", "result": result})
        stages = cascade.run_line(env, open_since["time"])
        print("\n".join(line for line in (stages, f"run finished ({result})") if line))
    else:
        print("no run was open: nothing to end")
    found = runlog.problems(runlog.rows(env))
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
    days, at = (env.get("SEARCH_DAYS") or "weekdays").lower(), env.get("SEARCH_TIME") or "19:00"
    wanted = {"daily": names, "weekdays": names[:5], "none": ()}.get(days) or [d for d in names if d in days]
    began = [r["time"] for r in runlog.rows(env) if r.get("step") == "run" and r.get("result") == "started"]
    if names[now.weekday()] not in wanted:
        print(f"not due: no run on {now:%a} (SEARCH_DAYS={days})")
    elif f"{now:%H:%M}" < at.zfill(5):
        print(f"not due: today's run is at {at}")
    elif began and began[-1][:10] == model.today():
        print(f"not due: today's run started at {began[-1][11:16]}")
    else:
        print(f"due: today's {at} run has not started")


def last(env):
    """when the run before this one started: what happened since is this run's to read"""
    held = runlog.rows(env)
    began = [r["time"] for r in held if r.get("step") == "run" and r.get("result") == "started"]
    began = began[:-1] if runlog.open_run(held) else began
    print(began[-1] if began else "no run yet")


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
