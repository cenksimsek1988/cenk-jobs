"""The log of the runs: one JSON line for each step and each problem, beside the tracker (usage-log.jsonl). It never
leaves the person's folder.

python -I runlog.py log <step> <started|ok|failed|stopped> ["<note>"] [session=<id>]
    one line for a step of a run (setup check, mail, search, ...); step "run" with started, then ok, failed or stopped,
    marks a whole run (the dashboard shows it)
python -I runlog.py last-run
    the start of the run before this one: what happened since then is this run's to read
python -I runlog.py run-due
    "due" when today is a SEARCH_DAYS day, it is past SEARCH_TIME and no run started today; else "not due: <why>"
Add --env <job-search.env> anywhere to pick the env file. The scripts import the rest: note, open_run, run_problems.
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import no_pay  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

RESULTS = ("started", "ok", "failed", "stopped")


def usage_log(env):
    return env.path("USAGE_LOG") if env.get("USAGE_LOG") else os.path.join(env.home, "apply", "usage-log.jsonl")


def usage_rows(env):
    """(path, rows) of the usage log. A line that is no JSON object is left out: a cut last line (a write stopped
    mid-line) silently, any other named once on stderr. A line that is not UTF-8 is such a line (0.81.1: a
    UnicodeDecodeError ended every reader)."""
    path = usage_log(env)
    if not os.path.isfile(path):
        return path, []
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"\xef\xbb\xbf"):  # a BOM
        raw = raw[3:]
    lines = [line for line in raw.split(b"\n") if line.strip()]
    rows, broken = [], 0
    for n, line in enumerate(lines, 1):
        try:
            row = json.loads(line.decode("utf-8"))
        except ValueError:  # no JSON, or not UTF-8 (UnicodeDecodeError is a ValueError)
            row = None
            if n == len(lines):
                continue  # a cut last line
        if isinstance(row, dict):
            rows.append(row)
        else:
            broken += 1
    if broken and path not in NOTED:  # once a process (0.82.0: a run's problems read the log at each row)
        NOTED.add(path)
        print(f"{recordlib.shown(env, path)}: {broken} line(s) not a JSON object: left out", file=sys.stderr)
    return path, rows


NOTED = set()  # the usage logs whose unreadable lines this process named


def append_row(env, row):
    """One row at the usage log's end, on a line of its own, its bytes by recordlib.utf8: the log is only appended
    to. A last line cut while written (no newline after it) is ended first (0.81.1: the new row was glued onto it,
    both lost). The log's one writer: runlog.py log, run.py problem and the scripts' problems."""
    path = usage_log(env)
    raw = recordlib.utf8(json.dumps(row, ensure_ascii=False) + "\n", recordlib.shown(env, path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "ab+") as fh:
        fh.seek(0, os.SEEK_END)
        if fh.tell():
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                raw = b"\n" + raw
        fh.write(raw)


def unreadable_line(line):
    """True for a usage log line that is no JSON object (cut while written, no UTF-8, another shape)."""
    try:
        return not isinstance(json.loads(line.decode("utf-8")), dict)
    except ValueError:  # UnicodeDecodeError is a ValueError
        return True


class NotMoved(OSError):
    """set_aside could not move the lines: the log changed under it at each try."""


def log_file(env):
    """The usage log's path, or OSError when it is there and no file (a folder): one line for each command."""
    path = usage_log(env)
    if os.path.lexists(path) and not os.path.isfile(path):
        raise IsADirectoryError(f"{path} is no file")
    return path


MEND_TRIES = 3


def set_aside(env):
    """run.py start's mend of the usage log (0.82.0), under the coordinator's lock and only for a start that goes on:
    each line that is no JSON object is appended to usage-log.broken.jsonl beside it (kept, never deleted; a line
    among the broken file's last lines is not appended again), then the log is written again without them
    (recordlib.write_file: a tmp and a replace, the replace tried again while the file is held open). The log is
    read twice: the second read, right before the write, must begin with the first one's bytes (rows appended
    meanwhile are kept), else the mend starts over, MEND_TRIES times, then NotMoved. A row appended between the
    second read and the replace is lost: that window is the time of the write itself. Returns (lines moved, the
    broken file). A log that is a folder, cannot be read or cannot be written raises OSError. Example: a line cut
    by a crash, moved; the run starts."""
    path = log_file(env)
    if not os.path.lexists(path):
        return 0, ""
    broken = os.path.join(os.path.dirname(path), "usage-log.broken.jsonl")
    for _ in range(MEND_TRIES):
        with open(path, "rb") as fh:
            raw = fh.read()
        lines = [ln.rstrip(b"\r") for ln in raw.split(b"\n") if ln.strip()]
        if lines and lines[0].startswith(b"\xef\xbb\xbf"):
            lines[0] = lines[0][3:]
        bad = [ln for ln in lines if unreadable_line(ln)]
        if not bad:
            return 0, ""
        held = []
        if os.path.isfile(broken):
            with open(broken, "rb") as fh:
                held = [ln.rstrip(b"\r") for ln in fh.read().split(b"\n") if ln.strip()][-len(bad):]
        new = [ln for ln in bad if ln not in held]  # a mend that failed before wrote these already
        if new:
            with open(broken, "ab") as fh:  # first: a line is never lost, whatever stops the rest
                fh.write(b"".join(ln + b"\n" for ln in new))
        with open(path, "rb") as fh:
            whole = fh.read()
        if not whole.startswith(raw):
            continue  # another writer rewrote the log meanwhile: read it again
        more = [ln.rstrip(b"\r") for ln in whole[len(raw):].split(b"\n") if ln.strip()]
        kept = [ln for ln in lines if not unreadable_line(ln)] + more
        recordlib.write_file(path, "".join(ln.decode("utf-8", "replace") + "\n" for ln in kept))
        return len(bad), broken
    raise NotMoved("the log changed at each of 3 reads")


# A step's name as runlog.py log takes it: one or two short lower-case words ("run", "setup check").
STEP = re.compile(r"[a-z][a-z0-9-]*( [a-z0-9-]+)?")


def step_word(step):
    return step if isinstance(step, str) and len(step) <= 30 and STEP.fullmatch(step) else "other"


# A problem of a run (0.82.0): one usage log row, {"time", "event": "problem", "in": <step>, "what", "do", "session",
# "by"?: the session that logged it when not the run's (0.97.0)},
# written when it happens by the script that sees it, or by run.py problem. It belongs to the run whose "run started"
# row comes before it; with no run open nothing is written. A row with a key stands for its kind in the run: the last
# one of a key counts, and one whose what is empty clears it. Example: the export's "check lines" row.
PROBLEM_CUT = 200
RUN_HOURS = 6  # a run started this long ago with no end row did not finish (run.py start, the export, open_run)


def problem_text(env, text, cut=PROBLEM_CUT):
    """A problem's text as logged and shown: one line, pay figures and the home folder masked (run.py's hide), cut at
    PROBLEM_CUT characters with "..." (cut=0: not cut, a standing row that names each of its lines). Example:
    "<home>/x.json gone" -> "~/x.json gone" (<home>: the person's own)."""
    text = no_pay(recordlib.hide(env, " ".join(str(text or "").split())))
    return text if not cut or len(text) <= cut else text[:cut - 3].rstrip() + "..."


def open_run(rows, now=None):
    """The open run's "run started" row (the last run row is a start, and under RUN_HOURS old, as run.py start reads
    a run: an older one died), else None."""
    last = next((r for r in reversed(rows) if r.get("step") == "run"), None)
    if not last or last.get("result") != "started":
        return None
    try:
        began = datetime.datetime.fromisoformat(str(last.get("time"))[:19])
    except ValueError:
        return None
    return last if (now or datetime.datetime.now()) - began < datetime.timedelta(hours=RUN_HOURS) else None


def run_problems(rows):
    """The problem rows of the last run (after its "run started" row), oldest first; of one key the last row only,
    left out when its what is empty."""
    start = max((n for n, r in enumerate(rows) if r.get("step") == "run" and r.get("result") == "started"),
                default=None)
    if start is None:
        return []
    found = [r for r in rows[start + 1:] if r.get("event") == "problem"]
    last = {r["key"]: n for n, r in enumerate(found) if r.get("key")}
    return [r for n, r in enumerate(found) if (not r.get("key") or last[r["key"]] == n) and r.get("what")]


def problem_parts(row):
    """A problem's parts (0.86.0: the dashboard's problem rows carry them): {"step", "what", "do"} as text, "other"
    for no step, "" for no do. Example: {"step": "search", "what": "Indeed held the search: 429", "do": ""}."""
    return {"step": str(row.get("in") or "other"), "what": str(row.get("what") or ""), "do": str(row.get("do") or "")}


def problem_line(row):
    """A problem as run.py finish and the dashboard show it: "<step>: <what> -> <do>" (no "->" without a do)."""
    part = problem_parts(row)
    return f"{part['step']}: {part['what']}" + (f" -> {part['do']}" if part["do"] else "")


def log_problem(env, step, what, do="", key="", force=False, lines=None, by=""):
    """One problem row in the open run (force: the run's end row is written already, run.py finish's own lines).
    Returns the run's problem count, or None when no run is open (nothing written). A keyed row equal to the run's
    last one of that key is not written again. lines (0.88.0): a standing row's {key: text} of the lines it stands
    for, kept on the row ("lines"), its what not cut (it names each one). by (0.97.0): the session that logged it,
    kept as "by" when it is not the run's (a standing session logging into the coordinator's run)."""
    rows = usage_rows(env)[1]
    start = open_run(rows)
    if start is None and force:
        start = next((r for r in reversed(rows) if r.get("step") == "run" and r.get("result") == "started"), None)
    if start is None:
        return None
    row = {"time": datetime.datetime.now().replace(microsecond=0).isoformat(), "event": "problem",
           "in": step_word(step), "what": problem_text(env, what, 0 if lines else PROBLEM_CUT)}
    row.update({"do": problem_text(env, do)} if do else {})
    row.update({"key": key} if key else {})
    row.update({"lines": dict(lines)} if lines else {})
    row.update({"session": start["session"]} if start.get("session") else {})
    row.update({"by": by} if by and by != start.get("session") else {})
    mine = run_problems(rows)
    if key:
        begun = next(n for n, r in enumerate(rows) if r is start)
        same = [r for r in rows[begun + 1:] if r.get("event") == "problem" and r.get("key") == key]
        if ((same[-1].get("what"), same[-1].get("lines")) if same else ("", None)) == (row["what"], row.get("lines")) \
                or (not same and not row["what"]):
            return len(mine)  # the run holds this already (or nothing to clear)
    append_row(env, row)
    return len(run_problems(rows + [row]))


def last_run_lines(rows):
    """{key: text} of the problems the last run before this one logged (the run between the last two "run started"
    rows): each key's last row, and each standing row's own lines (0.88.0). A cleared key (an empty what) holds none.
    Example: {"setup: WARN Setting draft_answers": "WARN Setting draft_answers - not set, ..."}."""
    starts = [n for n, r in enumerate(rows) if r.get("step") == "run" and r.get("result") == "started"]
    if len(starts) < 2:
        return {}
    last = {}
    for r in rows[starts[-2] + 1:starts[-1]]:
        if r.get("event") == "problem" and isinstance(r.get("key"), str) and r["key"]:
            last[r["key"]] = r
    out = {}
    for key, r in last.items():
        held = r.get("lines") if isinstance(r.get("lines"), dict) else {}
        if r.get("what"):
            out.update({str(k): str(v) for k, v in held.items()} if held else {key: str(r["what"])})
    return out


def log_lines(env, step, lines, standing_key, standing, do, force=False):
    """A step's lines as problems of the run (0.88.0): lines [(key, text, fix)]. A line the last run's rows hold with
    the same key and the same text (last_run_lines) is standing: all the standing ones are ONE row (standing_key),
    its what standing(<their (key, text)>), its do the step's fix; every other line (new, or its text changed) is a
    row of its own, keyed, with its own fix. A line that was standing and is gone: no row (the standing row is
    written again without it; none left: it is cleared). The first run after a change of keys has no last run with
    them: each line is new, once. Returns the standing keys. Example: run 1 logs 5 WARN lines; run 2 with the same 5:
    one row "5 standing warnings: ..."."""
    try:
        before = last_run_lines(usage_rows(env)[1])
    except (OSError, ValueError) as fault:
        before = {}
        print(f"standing lines not read ({type(fault).__name__}): each line its own row", file=sys.stderr)
    stand = [(key, text) for key, text, _ in lines if text and before.get(key) == problem_text(env, text)]
    for key, text, fix in lines:
        if (key, text) not in stand:
            note(env, step, text, fix, key=key, force=force)
    note(env, step, standing(stand) if stand else "", do if stand else "", key=standing_key, force=force,
         lines={key: problem_text(env, text) for key, text in stand} or None)
    return [key for key, _ in stand]


def note(env, step, what, do="", key="", force=False, lines=None):
    """log_problem for a script that goes on whatever happens: a row that cannot be written is one line on stderr
    ("problem not logged (PermissionError): <what>"), never a stop. Returns log_problem's answer, or None."""
    try:
        count = log_problem(env, step, what, do, key, force, lines)
    except (OSError, ValueError, SystemExit) as fault:
        kind = type(fault).__name__ if not isinstance(fault, SystemExit) else problem_text(env, fault.code)
        print(f"problem not logged ({kind}): {problem_text(env, what)}", file=sys.stderr)
        return None
    if count is None and not force:
        too_old = dead_run(usage_rows(env)[1])
        if too_old:
            print(too_old, file=sys.stderr)
    return count


def dead_run(rows):
    """One line when the last run row is a start over RUN_HOURS old (a run that died: no problem goes to it), else
    "". Example: "the run started 2026-11-30 19:02 is over 6 hours old: problem not logged"."""
    last = next((r for r in reversed(rows) if r.get("step") == "run"), None)
    if not last or last.get("result") != "started" or open_run(rows):
        return ""
    return f"the run started {str(last.get('time'))[:16].replace('T', ' ')} is over {RUN_HOURS} hours old: " \
           "problem not logged"


CLOSED_BY_NEXT = "no end row: closed by the next start"  # run.py start's note on the stopped row it logs


def runs(rows):
    """[(start, end, variant)]: each run from its "started" row to its ok, failed or stopped row. A run that died
    (its end row run.py start's "closed by the next start") ends RUN_HOURS after its own start: its measures stop
    there. Example: started Monday 19:02, closed by the start of Wednesday 19:00: Monday 19:02 to Tuesday 01:02. A run
    row with no time is left out."""
    out, start = [], None
    for r in rows:
        if r.get("step") != "run" or not isinstance(r.get("time"), str):
            continue
        if r.get("result") == "started":
            start = r
        elif start:
            end = r["time"]
            if r.get("note") == CLOSED_BY_NEXT:
                try:
                    cut = datetime.datetime.fromisoformat(start["time"][:19]) + datetime.timedelta(hours=RUN_HOURS)
                    end = min(end, cut.isoformat(timespec="seconds"))
                except ValueError:
                    pass
            out.append((start["time"], end, start.get("variant") or "default"))
            start = None
    return out


def run_due(env, rows, now):
    """"due: ..." or "not due: <why>" for the day's run, from SEARCH_DAYS, SEARCH_TIME and the log's started rows."""
    days = (env.get("SEARCH_DAYS") or "weekdays").strip().lower()
    names = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    wanted = {"daily": names, "weekdays": names[:5], "none": ()}.get(days)
    if wanted is None:
        # The days as text: "Mon, Wed", and a range "Mon-Fri" or "mon to fri" as every day in it.
        found = set()
        for a, b in re.findall(r"\b([a-z]{3})[a-z]*\s*(?:-|–|\bto\b)\s*([a-z]{3})", days):
            if a in names and b in names:
                i, j = names.index(a), names.index(b)
                found |= {names[(i + k) % 7] for k in range((j - i) % 7 + 1)}
        found |= {d for d in re.findall(r"\b[a-z]{3}", days) if d in names}
        wanted = tuple(d for d in names if d in found)
        if not wanted:
            print(f"not due: SEARCH_DAYS={days} names no day (daily, weekdays, none, or days like Mon, Wed or "
                  "Mon-Fri)")
            return
    at = env.get("SEARCH_TIME") or "19:00"
    hour = re.fullmatch(r"([01]?[0-9]|2[0-3]):([0-5][0-9])", at.strip())
    if not hour:  # compared as text, "7pm" read as before 00:00: due all day
        print(f"not due: SEARCH_TIME={at} is no time like 19:00")
        return
    at = f"{int(hour.group(1)):02d}:{hour.group(2)}"
    started = [e for e in rows if e.get("step") == "run" and e.get("result") == "started"
               and e.get("time", "")[:10] == now.date().isoformat()]
    if names[now.weekday()] not in wanted:
        print(f"not due: no run on {now:%a} (SEARCH_DAYS={days})")
    elif now.strftime("%H:%M") < at:
        print(f"not due: today's run is at {at}")
    elif started:
        print(f"not due: today's run started at {started[0]['time'][11:16]}")
    else:
        print(f"due: today's {at} run has not started; run it now, in this session")


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args and args.index("--env") + 1 < len(args):
        i = args.index("--env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    session = [a[8:] for a in args if a.startswith("session=")]
    words = [a for a in args if not a.startswith("session=")]
    log = words[:1] == ["log"] and len(words) in (3, 4) and words[2] in RESULTS and step_word(words[1]) == words[1]
    if not log and words not in (["last-run"], ["run-due"]):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(env_arg, __file__)
    now = datetime.datetime.now().replace(microsecond=0)
    if log:
        row = {"time": now.isoformat(), "step": words[1], "result": words[2], "note": "".join(words[3:])}
        try:
            append_row(env, {**row, **({"session": session[0]} if session else {})})
        except OSError as fault:
            sys.exit(f"{recordlib.shown(env, usage_log(env))} cannot be written ({type(fault).__name__}): not logged")
        print("logged", words[1], words[2])
        return
    rows = [r for r in usage_rows(env)[1] if isinstance(r.get("time"), str)]
    if words == ["run-due"]:
        run_due(env, rows, now)
        return
    started = [r["time"] for r in rows if r.get("step") == "run" and r.get("result") == "started"]
    ended = [r for r in rows if r.get("step") == "run"][-1:]
    if ended and ended[0].get("result") == "started":
        started.pop()  # the open run's own start
    print(started[-1] if started else "no run started yet")


if __name__ == "__main__":
    main()
