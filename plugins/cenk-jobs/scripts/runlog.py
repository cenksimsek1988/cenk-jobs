"""The log of the runs (a library): one JSON line for each step and each problem of a run, in apply/usage-log.jsonl.
A line of step "run" with result started opens a run; ok, failed or stopped ends it. It never leaves the person's
folder."""

import datetime
import json
import os
import sys

from privacy import no_home, no_pay

RESULTS = ("started", "ok", "failed", "stopped")
RUN_HOURS = 6  # a run this old with no end did not finish
TEXT_CAP = 200


def path(env):
    return env.path("USAGE_LOG") if env.get("USAGE_LOG") else os.path.join(env.home, "apply", "usage-log.jsonl")


def rows(env):
    """The lines that can be read; one that was cut by a crash is left out."""
    out = []
    try:
        with open(path(env), "rb") as f:
            lines = f.read().split(b"\n")
    except FileNotFoundError:
        return []
    for line in lines:
        try:
            row = json.loads(line.decode("utf-8-sig"))
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("time"), str):
            out.append(row)
    return out


def append(env, row):
    """One line more, on a line of its own also when the last one was cut."""
    row = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **{k: v for k, v in row.items() if v}}
    os.makedirs(os.path.dirname(path(env)), exist_ok=True)
    with open(path(env), "ab+") as f:
        f.seek(0, os.SEEK_END)
        cut = f.tell() and (f.seek(-1, os.SEEK_END), f.read(1))[1] != b"\n"
        f.write((b"\n" if cut else b"") + json.dumps(row, ensure_ascii=False).encode("utf-8") + b"\n")


def last_run(held):
    return next((r for r in reversed(held) if r.get("step") == "run"), None)


def open_run(held):
    """The line that opened the run going on now; None when there is none, or it began over RUN_HOURS ago."""
    last = last_run(held)
    if not last or last.get("result") != "started":
        return None
    age = datetime.datetime.now() - datetime.datetime.fromisoformat(last["time"][:19])
    return last if age < datetime.timedelta(hours=RUN_HOURS) else None


def problems(held):
    """What went wrong in the newest run, oldest first; of one key the last line only."""
    start = max(
        (n for n, r in enumerate(held) if r.get("step") == "run" and r.get("result") == "started"), default=None
    )
    found = [r for r in held[start + 1 :] if r.get("event") == "problem"] if start is not None else []
    last = {r.get("key") or n: n for n, r in enumerate(found)}
    return [r for n, r in enumerate(found) if last[r.get("key") or n] == n and r.get("what")]


def count(env, stage, came, left, **more):
    """How many postings a step of the open run took and let on."""
    if open_run(rows(env)):
        append(env, {"event": "funnel", "stage": stage, "in": came, "out": left, **more})


def funnel(held):
    """How many postings each step of the newest run's screening took and let on, in one line, "" when it had none.
    Example: "screening: free 292 > 240 | cheap 240 > 110 | fit 60 > 9 (2 high)"."""
    start = max((n for n, r in enumerate(held) if r.get("step") == "run" and r.get("result") == "started"), default=0)
    steps = {r["stage"]: r for r in held[start:] if r.get("event") == "funnel"}
    shown = [f"{name} {r.get('in', 0)} > {r.get('out', 0)}" + (f" ({r['high']} high)" if r.get("high") else "")
             for name, r in steps.items()]  # fmt: skip
    return "screening: " + " | ".join(shown) if shown else ""


def text(env, words):
    """A text as the log keeps it: one line, no pay figure, no account folder."""
    words = no_pay(no_home(" ".join(str(words or "").split())))
    return words if len(words) <= TEXT_CAP else words[: TEXT_CAP - 3].rstrip() + "..."


def problem(row):
    """A problem in one line. Example: "search: Acme's board answers 503 -> read it by hand"."""
    return f"{row.get('in') or 'other'}: {row.get('what')}" + (f" -> {row['do']}" if row.get("do") else "")


def note(env, step, what, do="", key=""):
    """A problem of the newest run, unless the run holds the same one already. A script goes on whatever happens: a
    log that cannot be written is one line on stderr. An empty what takes a keyed problem back."""
    try:
        held = rows(env)
        if last_run(held) is None:
            return
        row = {"event": "problem", "in": step, "what": text(env, what), "do": text(env, do), "key": text(env, key)}
        mine = next((r for r in problems(held) if key and r.get("key") == row["key"]), {})
        if (mine.get("what") or "", mine.get("do") or "") != (row["what"], row["do"]):
            append(env, row)
    except OSError as fault:
        print(f"problem not logged ({type(fault).__name__}): {text(env, what)}", file=sys.stderr)


def runs(held):
    """[(start, end)] of the runs that ended."""
    out, start = [], ""
    for row in held:
        if row.get("step") == "run":
            if row.get("result") == "started":
                start = row["time"]
            elif start:
                out.append((start, row["time"]))
                start = ""
    return out
