"""The log of the runs (a library): one JSON line for each step and each problem of a run, in apply/usage-log.jsonl.
A line of step "run" with result started opens a run; ok, failed or stopped ends it. It never leaves the person's
folder."""

import datetime
import itertools
import json
import os
import sys

from privacy import no_home, no_pay

RESULTS = ("started", "ok", "failed", "stopped")
RUN_HOURS = 6  # a run this old with no end did not finish
TEXT_CAP = 200


def path(env):
    return env.path("USAGE_LOG")


def rows(env):
    """The lines that can be read; one that was cut by a crash is left out."""
    try:
        with open(path(env), "rb") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and "time" in row:
            out.append(row)
    return out


def append(env, row):
    """One line more, on a line of its own also when the last one was cut."""
    row = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **{k: v for k, v in row.items() if v}}
    line = json.dumps(row, ensure_ascii=False).encode("utf-8") + b"\n"
    os.makedirs(os.path.dirname(path(env)), exist_ok=True)
    with open(path(env), "ab+") as f:
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                line = b"\n" + line
        f.write(line)


def last_run(held):
    """The newest line that opened or ended a run; None when there is none."""
    return next((r for r in reversed(held) if r.get("step") == "run"), None)


def starts(held):
    """When each run started, the newest last."""
    return [r["time"] for r in held if r.get("step") == "run" and r["result"] == "started"]


def open_run(held):
    """The line that opened the run going on now; None when there is none, or it began over RUN_HOURS ago."""
    last = last_run(held)
    if not last or last["result"] != "started":
        return None
    age = datetime.datetime.now() - datetime.datetime.fromisoformat(last["time"])
    return last if age < datetime.timedelta(hours=RUN_HOURS) else None


def newest(held):
    """The lines of the newest run, from its start on."""
    start = max((n for n, r in enumerate(held) if r.get("step") == "run" and r["result"] == "started"), default=None)
    return [] if start is None else held[start:]


def problems(held):
    """What went wrong in the newest run, oldest first; of one key the last line only. An empty "what" takes it back."""
    last = {}
    for n, row in enumerate(newest(held)):
        if row.get("event") == "problem":
            key = row.get("key") or n
            last.pop(key, None)
            last[key] = row
    return [row for row in last.values() if row.get("what")]


def count(env, stage, came, left, **more):
    """How many postings a step of the open run took and let on."""
    if open_run(rows(env)):
        append(env, {"event": "funnel", "stage": stage, "in": came, "out": left, **more})


def funnel(held):
    """How many postings each step of the newest run's screening took and let on, in one line, "" when it had none.
    Example: "screening: free 292 > 240 | cheap 240 > 110 | fit 60 > 9 (2 high)"."""
    steps = {r["stage"]: r for r in newest(held) if r.get("event") == "funnel"}
    shown = []
    for name, row in steps.items():
        high = f" ({row['high']} high)" if row.get("high") else ""
        shown.append(f"{name} {row.get('in', 0)} > {row.get('out', 0)}{high}")
    return "screening: " + " | ".join(shown) if shown else ""


def text(env, words):
    """A text as the log keeps it: one line, no pay figure, no account folder."""
    words = no_pay(no_home(" ".join(str(words or "").split())))
    return words if len(words) <= TEXT_CAP else words[: TEXT_CAP - 3].rstrip() + "..."


def problem(row):
    """A problem in one line. Example: "search: Acme's board answers 503 -> read it by hand"."""
    return f"{row.get('in', 'other')}: {row['what']}" + (f" -> {row['do']}" if row.get("do") else "")


def lines(found):
    """The problems a line each; of more than three with one remedy, the first two and how many more."""
    out = []
    for (step, do), same in itertools.groupby(found, key=lambda row: (row.get("in", "other"), row.get("do", ""))):
        same = list(same)
        shown = same if len(same) <= 3 or not do else same[:2]
        out += [f"- {problem(row)}" for row in shown]
        out += [f"- {step}: {len(same) - 2} more like it"] if len(same) > len(shown) else []
    return out


def note(env, step, what, do="", key=""):
    """A problem of the newest run, unless the run holds the same one already. A script goes on whatever happens: a
    log that cannot be written is one line on stderr. An empty what takes a keyed problem back."""
    try:
        held = rows(env)
        if last_run(held) is None:
            return
        row = {"event": "problem", "in": step, "what": text(env, what), "do": text(env, do), "key": text(env, key)}
        same = next((r for r in problems(held) if key and r.get("key") == row["key"]), {})
        if (same.get("what", ""), same.get("do", "")) != (row["what"], row["do"]):
            append(env, row)
    except OSError as fault:
        print(f"problem not logged ({type(fault).__name__}): {text(env, what)}", file=sys.stderr)
