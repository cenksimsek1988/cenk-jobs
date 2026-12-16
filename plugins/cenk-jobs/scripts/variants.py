"""Variants: which model and effort each step of a run uses, rotated over runs to compare their token cost, and the
good-fit count each run is judged by. Off until the person turns it on.

python -I variants.py current            the variant for this run: inside a run (its start row the newest run row)
                                         that run's own, else the one after the last run's in the rotation, or
                                         "default" when variants are off or not set up
python -I variants.py models [<name>]    {step: {model, effort}} of that variant (default: this run's) as JSON, for
                                         screen-and-prepare.js's args.models; "{}" for default; a fit step's
                                         "prompt" (below) goes with them
python -I variants.py count [--days 7]   for each finished run at least <days> days old and not counted yet: its
                                         good-fit jobs, logged once as a "run-result" row (variant, good_fit); a run
                                         closed by the next start is measured up to RUN_HOURS (6) after its start
python -I variants.py show               each variant's runs, good-fit jobs and the runs still to count
python -I variants.py funnel <result> [--session <id>]
                                         log one run's funnel numbers from the workflow's result (JSON): how many
                                         employers each of the fit check and the cheap employer check ran on and
                                         stopped (a "funnel" row in the usage log); the result is the list of
                                         companies, or the counts a --script run returns ({employers, fit_ran,
                                         fit_stops, quick_ran, quick_stops, ...}). After track.py sync logged the
                                         same run's row (the newest funnel row, of today, with the result's
                                         fit_runs and quick_runs) it adds no second row, writes nothing and says
                                         so; anything else appends a full row. 0.89.0: counts with a "cascade"
                                         part (the model stages) also log one row a stage, b-model, c-model, d
                                         and e, while the run is open (cascade.py); example: "cascade rows
                                         logged: b-model, c-model, d, e". --session: the run's session id
                                         (CLAUDE_CODE_SESSION_ID): a stage's tokens are that session's agents'
                                         alone; without it, or empty, every session's since the run's start
python -I variants.py order              "employer-first" or "fit-first" for this person: the check that stops the
                                         most employers per token runs first. Stops from the funnel rows, tokens per
                                         employer from this computer's transcripts (token_report.py); each starts
                                         from the measured defaults (fit 60.4k W, stops 6 in 10; employer check
                                         18.3k W, stops 2 in 10) counted as 10 employers, so a few runs move it
                                         slowly. Example: "employer-first (stops per M W: fit 9.9, employer check
                                         10.9)".
The file: VARIANTS in job-search.env, default apply/variants.json:
  {"on": true, "rotation": ["a", "b"], "variants": {"a": {"fit": {"model": "sonnet", "effort": "low"}},
   "b": {"fit": {"model": "haiku", "effort": "low"}}}}
Steps: fit, quick (the cheap employer check), screen, verify, judge, form, writer, review, review_plain (screen-and-prepare.js), main (the scheduled
run's own session: `schedule` sets that task's model). A step a variant leaves out uses the default.
The fit step may also name the fit prompt's version, "prompt": "v1" (the default) or "v2" (the files in one first
message, a saved form copied, a skip answered short); models passes it on. Another value, or a prompt on another
step, is refused. Example: {"fit": {"model": "sonnet", "effort": "low", "prompt": "v2"}}.
A run's variant is logged with it: `usage.py log run started "<how>" variant=<name>`.
A good-fit job of a run: a job whose history moves it from found to to-apply, needs-person, account-needed or
submitted on one of the run's dates, and that is not now skipped or excluded, nor declined before it was sent. A
posting that closed still counts: the fit was right. Example: 3 good-fit jobs for the run of 2026-11-17, variant b.
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import DETAILS, no_pay  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

STEPS = ("fit", "quick", "screen", "verify", "judge", "form", "writer", "review", "review_plain", "main")
FIT_PROMPTS = ("v1", "v2")  # the fit prompt's versions (screen-and-prepare.js): v1 is the default
# good_fit's own lists, no status group (tracker.schema.json): PASSED, a history status that shows the job passed
# the fit (needs-captcha is not one); DROPPED, the two verdicts that undo it (closed or failed still count).
PASSED = ("to-apply", "needs-person", "account-needed", "submitted")
DROPPED = ("skipped", "excluded")


def load_json(path, default):
    """The file's JSON object, or default when there is none; one that is no JSON object is one line and exit 1."""
    if not os.path.isfile(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = None
    if not isinstance(data, dict):
        sys.exit(f"{path}: not a readable JSON object")
    return data


def variants_file(env):
    return env.path("VARIANTS") if env.get("VARIANTS") else os.path.join(env.home, "apply", "variants.json")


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
    both lost). The log's one writer: usage.py log, run.py problem and the scripts' problems."""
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


# A step's name as usage.py log takes it: one or two short lower-case words ("run", "setup check").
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


def current(conf, rows):
    """This run's variant: inside a run (the newest run row is its "started" one), that row's; else the one after the
    last run's in the rotation. Example: rotation a, b; the run that started with b asks: b."""
    rotation = [v for v in conf.get("rotation") or [] if v in (conf.get("variants") or {})]
    if not conf.get("on") or not rotation:
        return "default"
    newest = next((r for r in reversed(rows) if r.get("step") == "run"), None)
    if newest and newest.get("result") == "started":
        return newest.get("variant") if newest.get("variant") in rotation else "default"
    used = [r.get("variant") for r in rows if r.get("step") == "run" and r.get("result") == "started"]
    last = next((v for v in reversed(used) if v in rotation), None)
    return rotation[(rotation.index(last) + 1) % len(rotation)] if last else rotation[0]


def with_history(st, job):
    """(the job with its history, read): a split tracker's summary row holds none, its detail file does (as
    reposts.fit_skip reads it). A detail file that cannot be read: the row as it is, and False."""
    if job.get("history") or not job.get(DETAILS):
        return job, True
    try:
        return dict(job, history=st.full(job).get("history") or []), True
    except jobstore.UNREADABLE:
        return job, False


def good_fit(jobs, start, end):
    days = {(datetime.date.fromisoformat(start[:10]) + datetime.timedelta(days=n)).isoformat()
            for n in range((datetime.date.fromisoformat(end[:10]) - datetime.date.fromisoformat(start[:10])).days + 1)}
    count = 0
    for job in jobs:
        history = job.get("history") or []
        # queue --plan's to-apply row (planned, 0.68.0) is no fit verdict: the job's first other row counts.
        passed = next((h for h in history if h.get("status") in PASSED and not h.get("planned")), None)
        if not passed or passed.get("date", "")[:10] not in days:
            continue
        status = job.get("status", "")
        sent = any(h.get("status") == "submitted" for h in history)
        if status in DROPPED or (status == "declined" and not sent):
            continue
        count += 1
    return count


DEFAULTS = {"fit": (60400, 6, 10), "quick": (18300, 2, 10)}  # W per employer, stops, runs: measured 15 Nov 2026
AGENT_OF = {"fit": "cenk-jobs:fitter", "quick": "cenk-jobs:checker"}


def order(env, rows):
    """The check that stops the most employers per token goes first; the defaults count as 10 employers each."""
    funnel = [r for r in rows if r.get("step") == "funnel"]
    import glob
    import token_report as tr
    cost, step_of = {}, {kind: step for step, kind in AGENT_OF.items()}
    folder = tr.projects_dir(env)
    skipped = 0
    for meta in glob.glob(os.path.join(folder, "*", "subagents", "**", "agent-*.meta.json"), recursive=True) \
            if os.path.isdir(folder) else []:
        try:
            with open(meta, encoding="utf-8-sig") as fh:
                step = step_of.get(json.load(fh).get("agentType"))
            if step:
                w = sum(tr.weight(u, m) for t, m, u in tr.messages(meta[:-10] + ".jsonl"))
                total, n = cost.get(step, (0, 0))
                cost[step] = (total + w, n + 1)
        except (OSError, ValueError):
            skipped += 1
    if skipped:
        print(f"order: {skipped} agent transcripts not read; the rest and the defaults used", file=sys.stderr)
    score, parts = {}, []
    for step, (w0, s0, n0) in DEFAULTS.items():
        runs_ = n0 + sum(r.get(f"{step}_runs", 0) for r in funnel)
        stops = s0 + sum(r.get(f"{step}_stops", 0) for r in funnel)
        total_w, n_w = cost.get(step, (0, 0))
        w = (w0 * n0 + total_w) / (n0 + n_w)
        score[step] = stops / runs_ / w * 1e6
        parts.append(f"{'employer check' if step == 'quick' else 'fit'} {score[step]:.1f}")
    first = "employer-first" if score["quick"] >= score["fit"] else "fit-first"
    return f"{first} (stops per M W: {', '.join(parts)})"


def logged_by_sync(rows, row):
    """True when track.py sync logged this run's funnel row already (0.64.0): the newest funnel row of the log is one
    sync wrote (it names its journal), of today, with the result's fit_runs and quick_runs. Prints one line; writes
    nothing: the log is only appended to, and sync's row holds all four counts. Example: "track.py sync logged this
    run's funnel row (journal.jsonl): no second row"."""
    last = next((r for r in reversed(rows) if r.get("step") == "funnel"), None)
    if not (last and last.get("journal") and str(last.get("time", ""))[:10] == row["time"][:10]
            and all(last.get(k) == row[k] for k in ("fit_runs", "quick_runs"))):
        return False
    print(f"track.py sync logged this run's funnel row ({os.path.basename(str(last['journal']))}): no second row")
    return True


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("current", "models", "count", "show", "funnel", "order"):
        sys.exit(cli.usage(__doc__, __file__))
    days = 7
    if args[0] == "count" and "--days" in args:  # checked before any file is read
        given = args[args.index("--days") + 1:][:1]
        if not given or not given[0].isdecimal() or not given[0].isascii():
            sys.exit(cli.usage(__doc__, __file__))
        days = int(given[0])
    session = ""  # funnel: the run's session, checked before any file is read
    if args[0] == "funnel":
        if "--session" in args:
            i = args.index("--session")
            if i + 1 >= len(args):
                sys.exit("variants.py funnel: --session takes the run's session id: nothing written")
            session = args[i + 1].strip()
            del args[i:i + 2]
            if session and not re.fullmatch(r"[0-9A-Za-z_-]+", session):
                sys.exit(f"variants.py funnel: {session[:60]!r} is no session id: nothing written")
        if len(args) != 2 or args[1].startswith("--"):
            sys.exit("variants.py funnel <the workflow's result, a JSON file> [--session <id>]: nothing written")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # a variant's name is the person's own text
    env = jsenv.load(env_arg, __file__)
    # Only current, models and show use the variants file: order and funnel go on without it.
    conf = load_json(variants_file(env), {}) if args[0] in ("current", "models", "show") else {}
    rotation, named = conf.get("rotation"), conf.get("variants")
    if rotation is not None and not (isinstance(rotation, list) and all(isinstance(v, str) for v in rotation)):
        sys.exit(f"{variants_file(env)}: rotation is a list of variant names: got {rotation!r}"[:300])
    if named is not None and not isinstance(named, dict):
        sys.exit(f"{variants_file(env)}: variants is an object of variant names")
    _, rows = usage_rows(env)
    if args[0] == "funnel":
        try:
            with open(args[1], encoding="utf-8-sig") as fh:
                result = json.load(fh)
        except (OSError, ValueError):
            sys.exit(f"variants.py funnel: {args[1][:80]} is not a readable JSON file")
        result = result.get("result", result) if isinstance(result, dict) else result
        now = datetime.datetime.now().replace(microsecond=0).isoformat()
        stages = None  # 0.89.0: the model stages' counts (cascade), in the counts of either form
        if isinstance(result, dict) and isinstance(result.get("fit_ran"), int):
            stages = result.get("cascade")
            # The counts a --script run returns (0.52.0): its companies do not fit a notification.
            if not isinstance(result.get("fit_stops"), int):
                sys.exit("these counts come from a run script older than 0.52.0 (no fit_stops): its fit results are "
                         "in the run's journal; track.py sync reads them")
            row = {"time": now, "step": "funnel", "result": "ok", "fit_runs": result["fit_ran"],
                   "fit_stops": result["fit_stops"], "quick_runs": int(result.get("quick_ran") or 0),
                   "quick_stops": int(result.get("quick_stops") or 0)}
        elif isinstance(result, list) and all(isinstance(r, dict) for r in result):
            # 0.64.0: the list ends with the run's counts (counts: true), which is no employer.
            stages = next((r.get("cascade") for r in result if r.get("counts") is True), None)
            result = [r for r in result if r.get("counts") is not True]
            row = {"time": now, "step": "funnel", "result": "ok",
                   "fit_runs": sum(1 for r in result if r.get("fit_ran")),
                   "fit_stops": sum(1 for r in result if r.get("fit_ran") and not r.get("fits")),
                   "quick_runs": sum(1 for r in result if r.get("quick_ran")),
                   "quick_stops": sum(1 for r in result if r.get("route") == "quick-excluded")}
        else:
            sys.exit("the workflow's result is a list of companies (or {\"result\": [...]}), or the counts of a "
                     "--script run")
        logged = cascade.log_workflow(env, stages, session) if isinstance(stages, dict) else []
        if logged:
            print(f"cascade rows logged: {', '.join(logged)}")
        if logged_by_sync(rows, row):
            return
        append_row(env, row)
        print(f"logged: fit {row['fit_stops']} of {row['fit_runs']} stopped, employer check {row['quick_stops']} "
              f"of {row['quick_runs']}")
    elif args[0] == "order":
        print(order(env, rows))
    elif args[0] == "current":
        print(current(conf, rows))
    elif args[0] == "models":
        name = args[1] if len(args) > 1 else current(conf, rows)
        if name != "default" and name not in (conf.get("variants") or {}):
            sys.exit(f"no variant {name!r} in {variants_file(env)}")
        steps = (conf.get("variants") or {}).get(name, {})
        unknown = [s for s in steps if s not in STEPS]
        if unknown:
            sys.exit(f"unknown step(s) {', '.join(unknown)}: steps are {', '.join(STEPS)}")
        # The fit prompt's version (0.62.0): only the fit step names one, and only a version the workflow builds.
        for step, setting in steps.items():
            if isinstance(setting, dict) and "prompt" in setting and (step != "fit"
                                                                      or setting["prompt"] not in FIT_PROMPTS):
                sys.exit(f"variant {name}: step {step}: prompt {setting['prompt']!r}: only the fit step takes a "
                         f"prompt, {' or '.join(FIT_PROMPTS)}")
        print(json.dumps(steps))
    elif args[0] == "count":
        st = jobstore.open(env)
        jobs, unread = [], []
        for j in st.jobs("all"):
            job, read = with_history(st, j)
            jobs.append(job)
            if not read:
                unread.append(str(j.get("id", "")))
        if unread:
            # A run counted now would be logged once with too few good-fit jobs: none is counted until they read.
            for job_id in unread:
                print(f"{job_id}: history not read (its detail file): no run counted now", file=sys.stderr)
            print("0 run(s) counted")
            return
        counted = {r.get("run") for r in rows if r.get("step") == "run-result"}
        today = datetime.date.today()
        new = []
        for start, end, variant in runs(rows):
            if start in counted or (today - datetime.date.fromisoformat(end[:10])).days < days:
                continue
            n = good_fit(jobs, start, end)
            new.append({"time": datetime.datetime.now().replace(microsecond=0).isoformat(), "step": "run-result",
                        "result": "ok", "run": start, "variant": variant, "good_fit": n})
        for r in new:  # each row whole on its own line, then its line printed
            append_row(env, r)
            print(f"run {r['run'][:16]} variant {r['variant']}: {r['good_fit']} good-fit jobs")
        print(f"{len(new)} run(s) counted")
    else:
        results = [r for r in rows if r.get("step") == "run-result"]
        by = {}
        for r in results:
            by.setdefault(r.get("variant", "default"), []).append(r.get("good_fit", 0))
        for name, counts in sorted(by.items()):
            print(f"{name}: {len(counts)} runs, good-fit jobs {counts}")
        waiting = [s for s, e, v in runs(rows) if s not in {r.get("run") for r in results}]
        print(f"this run: {current(conf, rows)} | runs still to count: {len(waiting)}")


if __name__ == "__main__":
    main()
