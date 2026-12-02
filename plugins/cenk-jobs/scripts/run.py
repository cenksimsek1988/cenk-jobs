"""The run's script steps in four commands, each called with the coordinator's own session id. start, checks and
finish take or refresh that session's lock (sessions.py lock); turn only reads and takes none. Each runs the
plugin's scripts as they are, as subprocesses on the same env file, and prints only the lines that need action. It
writes no record itself: every write is the called script's.

python -I run.py start <session id> by-hand|scheduled
    a run's start. A main folder that does not exist (a Drive drop) is looked for every 5 s, 120 s at most
    (RUN_PY_WAIT=<seconds> replaces the limit), with one line when the wait begins ("the main folder is not there
    (~/jobs): looking every 5 s, 120 s at most"): back, the run starts and logs the problem ("the main folder was not
    there for 55 s"); still gone, "the main folder is not there (~/jobs) after 120 s: no run started", exit 1. A
    folder without its env file, an env file that cannot be read, or none named nor found: jsenv's own line at once. A
    log that is a folder or cannot be read is "FAILED usage log: not readable (IsADirectoryError): no run started",
    exit 1. The usage log, before any lock, read without its unreadable lines: a run started under 6 hours ago with no
    end row is one line, exit 2, nothing locked and nothing logged ("a run started 2026-11-29 15:02 has no end row
    (under 6 hours ago): no new run started"). Then the lock (sessions.py lock: its read, decision and write are one
    step; of the starts of two sessions at once one goes on, the other gets the refusal, exit 1, or exit 2 when it
    reads the winner's row; two starts of one session: the open-run check again and the start row under the usage
    log's OS lock, the second ends 2). Under it, each line of the log
    that is no JSON object (cut by a crash) is moved to usage-log.broken.jsonl beside it, kept there
    (variants.set_aside), with one line ("usage log: 1 line that could not be read moved to
    apply/usage-log.broken.jsonl") and a problem; a move that fails is a problem ("the usage log's unreadable lines
    could not be moved (PermissionError)") and the run starts. Then variants.py current, usage.py log run started "<by
    hand|scheduled>" [variant=<name>], choices.py show, statusline.py read, and one line: "run started 19:02
    (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant default". apply:
    APPLY, and for auto APPLY_FITS ("high fits", or "high and normal fits") and "sent alone" ("sent after your yes"
    when ASK_FIRST holds send). A part no script gives is left out (no status line file: no "plan used"). An open run
    of 6 hours or more is logged "run stopped" first, and the line ends with "; the run of 2026-11-28 19:02 had no end
    row: logged stopped".
python -I run.py checks <session id>
    first (0.86.0) track.py no-answer --apply, logged as the step "no answer" ("2 moved"): each line of a job it moved
    and its count line ("J7: pending -> no-answer (last word 2026-11-01)", "no-answer: 1 moved"), nothing when none
    moved; then the run's three checks, each logged as a step (shared list, needs, setup check):
    employer.py shared-update, a dry run. Per ask item, one line: "ask: <question> | questions.py add decision
    "..." employer="<name>" category=<category> detail="<fact>" source=<link>" ("..." stands for the question;
    the Questions page keeps one question an employer). An item with several changes names each one in the
    detail, its category and source the first change's: detail="climate: <fact> (<link>); defence: <fact>
    (<link>)". A double quote inside a value is printed as a single one. Per updated item: "updated: <employer> |
    <category>: <was> -> <now> | <fact> | <source>". Then "shared list: 1 to ask, 2 updated -> each ask on the
    Questions page, then employer.py shared-update --apply"; the first time "shared list: first time ->
    employer.py shared-update --apply (it saves the list's fingerprints)"; nothing while the list is the one
    taken in last.
    check_setup.py --needs: "needs: <its line>" per line; nothing when nothing is needed.
    check_setup.py: its WARN and FAIL lines, then its count line ("setup check: 38 ok, 1 warn, 0 fail"). Ended
    with no count line: the WARN and FAIL lines it printed, then "FAILED check_setup.py setup check: ...". Each
    WARN and FAIL line is a problem of the run (below), its fix after ": " the problem's do.
python -I run.py turn <session id>
    the start of a turn the person started: at most four lines, then the check lines. It only reads: no lock is
    taken or refreshed (the id is not used), no row is logged.
    "run: <the line of usage.py run-due>". Example: "run: not due: today's run is at 19:00".
    "context: 140k since 2026-11-29: keep", from one read of the coordinator's transcript (cost.py's own finder,
    in this process); with "hand off" its cost: "context: 245k since 2026-11-23: hand off (30k W a call; fresh
    14k)": the median W of that transcript's last 10 requests and of its first 10 (W as token_report.py counts
    it), left out when it holds no request. No transcript with the coordinator's title: "context: no coordinator
    transcript".
    "pages: current", or "pages: behind (index.json actions.json; Questions page: 2 file(s))" (a Questions page
    never built: "Questions page: no build record"), and "checks: 2 new, 9 unchanged" (export_dashboard.py
    --check: its own counts, the page lines and the connector line among them), then each check line it printed
    that names no page. Its "connectors not checked" line is left out: the run's setup check reads the connectors.
python -I run.py finish <session id> ok|failed|stopped
    a run's end: usage.py log run <result>, token_report.py --days 1, variants.py count, records.py archive (the new
    layout only, 0.78.0; on the old layout no call and no line), records.py state --write, sessions.py unlock,
    usage.py due. "run finished 21:40 (ok)"; "tokens: <the run's line of the token report>"; "counted: <a line of
    variants.py count>" per run counted; last "hand-off written; lock freed; usage report: ask|due|not due". A run
    with no start row has no token line: "run finished 21:40 (ok); no start row: no token line". The lock is another
    coordinator's by now: its refusal first, then the end row, the token line and the count as ever (the usage log is
    this run's), but no hand-off and no unlock: last "lock not held: no hand-off written; usage report: <word>", exit
    1. A sweep that did anything, in one line, its counts then its ids: "archived: 7 jobs (B1, D1, ...); prep files
    removed: 3 (B1, D1, D2)"; its other lines as they are. Before the last line the run's problems: "problems: 2",
    then one line each, oldest first, "- <step>: <what happened> -> <what the person can do>" ("->" only with a do);
    "problems: none"; a log that cannot be read: "problems: not readable (IsADirectoryError)". Called twice: the same
    list. The log is read without its unreadable lines.
python -I run.py problem <session id> <step> "<what happened>" [do="<what the person can do>"]
    a problem of the open run, logged at once: one usage log row (variants.log_problem), each text one line with pay
    and the home folder masked, cut at 200 characters with "...". "problem logged: 3 in this run"; no run open: "no
    run open: nothing logged"; the last one started over 6 hours ago: "the run started 2026-11-30 19:02 is over 6
    hours old: problem not logged"; each exit 1. An id that is not the open run's
    session: one more line, logged all the same. The scripts log their own: every FAILED line of run.py, the setup
    check's WARN and FAIL lines, "lock not held"; collect_postings.py, export_dashboard.py and track.py sync theirs.
    Example: run.py problem local_ab12 search "Chrome did not answer" do="open Chrome and reconnect Claude".
python -I run.py prompt [<file>]
    the scheduled task's one line (/cenk-jobs:schedule); with the task's prompt file: "prompt: the plugin's line",
    or "prompt: another prompt" (its front matter aside).

start and checks under a lock another coordinator holds: its refusal, exit 1, nothing run and nothing logged. A
stale lock taken over is named in a first line ("stale lock of local_cd34 (last beat 2026-11-29T17:02:10+01:00) taken
over"). A script that fails: "FAILED <script> <step>: <its first error line>", and the others still run (exit 0).
Example: "FAILED employer.py shared-update: EMPLOYER_CHECKS is not set in job-search.env". In such a line the
home folder reads "~" and this main folder's transcripts folder "<transcripts>".
No call can hang: a script may take 300 s (token_report.py and export_dashboard.py 600 s), then it is ended:
"FAILED <script> <step>: timed out after 300 s". RUN_PY_TIMEOUT=<seconds> in the environment replaces both limits
(the tests set it low). A STALE answer (exit 3) is run once more. A line that is passed on has its pay figures
masked and each run of spaces as one. Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost  # noqa: E402  (the coordinator's transcript: its finder and its verdict)
import jobstore  # noqa: E402  (layout_of: the archive runs on the new layout only)
import jsenv  # noqa: E402
import recordlib  # noqa: E402  (shown: a file's name relative to the main folder)
from export_dashboard import EVERY_CALL  # noqa: E402
from variants import RUN_HOURS  # noqa: E402  (a start this old with no end row did not finish)
from records import run_script, said  # noqa: E402
from trackerlib import PAGES_BEHIND, no_pay  # noqa: E402
import variants  # noqa: E402
from variants import usage_rows  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

HOW = {"by-hand": "by hand", "scheduled": "scheduled"}  # the word given: the note of the "run started" row
RESULTS = ("ok", "failed", "stopped")
WORDS = {"start": 3, "checks": 2, "turn": 2, "finish": 3}  # a command: how many words its call holds
WAIT, LOOK = 120, 5  # seconds run.py start waits for a main folder that is not there, and between two looks
# The scheduled task's prompt (0.82.0): the app lets a scheduled run take a write action only when the task's text
# asks for it, so the line names each one the coordinate skill and its rules take. Kept here only.
PROMPT = ("Run /cenk-jobs:coordinate for today's run. This task asks for each action that skill and its rules name, "
          "as they say it: writing the job-search records, the dashboard and the Questions page through the plugin's "
          "scripts; writing and removing the hand-off files, and the lesson lines in plugin-lessons.md; correcting "
          "SEARCH_TIME and SEARCH_DAYS in job-search.env to the task's schedule; naming this session; sending a "
          "message to this main folder's job-search sessions, and archiving them; creating and changing calendar "
          "events for hiring steps, and deleting a calendar event after the person's yes; replacing this task's "
          "prompt with the plugin's line after their yes; drafting emails for the person to send; notifying the "
          "person of urgent steps; sending applications through its applier agents as the apply choices say; and the "
          "run's report with its problems.")
# The step a FAILED line's problem is logged under; force: after the end row; held: the lines met before a start's
# own row (None outside start); lock: what lock() saw ("held", "refused" by another coordinator, "failed").
NOW = {"step": "run", "force": False, "held": None, "lock": ""}
CALLS = 10  # requests at each end of a transcript that give a call's cost
LIMIT, LONG_LIMIT = 300, 600  # seconds a called script may take
LONG = ("token_report.py", "export_dashboard.py")  # they read every transcript, or every record
TIMED_OUT = 124  # the exit code that stands for a call ended at its limit
CHOICE = re.compile(r"([A-Z_]+)=(\S*)")
COUNT = re.compile(r"check: \d+ mismatches \((\d+) new, (\d+) unchanged\)")
# The sweep's two lines that say what it did: "archive: 7 job(s) moved (B1, ...); 0000-00 3, 2026-11 4" and
# "archive: 3 prep file(s) of archived jobs removed, each line read back equal: B1, D1, D2".
SWEPT = re.compile(r"archive: (\d+) (?:job\(s\) (moved)(?: \(([^)]*)\))?|prep file\(s\) of archived jobs "
                   r"(removed)(?:, [^:]*: (.*))?)")
PAGE = "check: the page is behind the records: "
MOVED = re.compile(r"\S+: (pending|no-answer) -> ")  # track.py no-answer's line of a job it moved (0.86.0)
# Then "is behind the records: 2 file(s) -> ...", or "has no build record -> ...".
QUESTIONS_PAGE = "check: the Questions page "


def limit_of(script):
    """The seconds a called script may take: RUN_PY_TIMEOUT from the environment when it is a number of seconds
    (the tests set it low), else LONG_LIMIT for the scripts in LONG and LIMIT for the others."""
    try:
        given = float(os.environ.get("RUN_PY_TIMEOUT") or 0)
    except ValueError:
        given = 0
    return given if 0 < given < 86400 else LONG_LIMIT if script in LONG else LIMIT


def call(env, script, *more):
    """One of the plugin's scripts on this env file (records.run_script), for its limit at most: one that takes
    longer is ended and answers as a failed call whose error line is "timed out after <n> s"."""
    limit = limit_of(script)
    try:
        return run_script(env, script, *more, timeout=limit)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess([script, *more], TIMED_OUT, "", f"timed out after {limit:g} s")


def lines_of(res):
    """What a command printed, without its empty lines."""
    return [ln.rstrip() for ln in (res.stdout or "").splitlines() if ln.strip()]


hide = recordlib.hide  # a failed script's own words without the account's folders (0.82.0: one place, recordlib)


def reason(env, res):
    """Why a call failed, in one line (records.said: its first error line, or a traceback's last), with the
    account's folders hidden before the line is cut."""
    return said(subprocess.CompletedProcess(res.args, res.returncode, hide(env, res.stdout or ""),
                                            hide(env, res.stderr or "")))


def failed(env, script, step, res, why=""):
    """A FAILED line, and its problem row: before a start's own row (NOW["held"]) it waits, and start logs it after
    that row; a start that ends before it drops it with the run that never began."""
    line = f"{script} {step}: {why or reason(env, res)}"
    print("FAILED " + line)
    if NOW["held"] is not None:
        NOW["held"].append((NOW["step"], line))
    else:
        note_problem(env, NOW["step"], line)


def note_problem(env, step, what, do="", key=""):
    """A problem of the open run in the usage log (variants.note: one stderr line when it cannot be logged): its
    count, or None."""
    return variants.note(env, step, what, do, key=key, force=NOW["force"])


FIX = re.compile(r"[a-z]{2,} ")  # a setup check line's fix starts with a word: "missing: ask the person, ..."


def setup_problem(env, line):
    """A WARN or FAIL line of check_setup.py as a problem: its fix (after the first ": " of its detail, when that
    starts with a word) as the do. Example: "WARN  Setting draft_answers - not set: ask the person"."""
    head, _, detail = line.partition(" - ")
    what, _, fix = detail.partition(": ")
    if not (fix and FIX.match(fix)):
        what, fix = detail, ""
    # Keyed by the line's head: checks run twice in a run logs a line once, and clears it once fixed (0.82.0).
    key = "setup: " + " ".join(head.split())
    note_problem(env, "setup check", " ".join(head.split()) + (f" - {what}" if what else ""), fix, key=key)
    return key


def lock(env, sid):
    """The session's lock, taken or refreshed: True, and a stale lock taken over is named. Refused (another
    coordinator's beat is fresh): its line, False."""
    res = call(env, "sessions.py", "lock", sid)
    notes = [ln for ln in lines_of(res) if ln != f"lock: {sid}"]
    for ln in notes:
        print(no_pay(ln))
    NOW["lock"] = "held" if not res.returncode else "refused" if notes else "failed"
    if NOW["lock"] == "failed":
        failed(env, "sessions.py", "lock", res)
    return not res.returncode


def logged(env, sid, step, result, note="", *more):
    """One row of the usage log with this session's id, by usage.py log; a failure is named. True when written."""
    res = call(env, "usage.py", "log", step, result, note, *more, f"session={sid}")
    if res.returncode:
        failed(env, "usage.py", f"log {step}", res)
    return not res.returncode


def last_run(env):
    """The usage log's last "run" row, or None, read without its unreadable lines (0.82.0: a line cut by a crash
    stopped every start; start moves such lines out, under the lock). A log that is a folder or cannot be read
    raises OSError: unreadable() names it, and each command says what it does then."""
    variants.log_file(env)
    rows = usage_rows(env)[1]
    return next((r for r in reversed(rows) if isinstance(r, dict) and r.get("step") == "run"), None)


def unreadable(problem):
    return f"FAILED usage log: not readable ({type(problem).__name__})"


def moment(stamp):
    try:
        return datetime.datetime.fromisoformat(str(stamp)[:19])
    except ValueError:
        return None


def apply_words(shown):
    """The apply choices in a few words, from the lines of choices.py show: "auto, high fits, sent alone"."""
    got = dict(m.groups() for m in map(CHOICE.match, shown) if m)
    if "APPLY" not in got:
        return ""
    words = [got["APPLY"]]
    if got["APPLY"] == "auto":
        if "APPLY_FITS" in got:
            words.append("high fits" if got["APPLY_FITS"] == "high" else "high and normal fits")
        if "ASK_FIRST" in got:
            words.append("sent after your yes" if "send" in got["ASK_FIRST"].split(",") else "sent alone")
    return ", ".join(words)


def wait_limit():
    try:
        given = float(os.environ.get("RUN_PY_WAIT") or 0)
    except ValueError:
        given = 0
    return given if 0 < given < 86400 else WAIT


def home_env(env_arg):
    """(env, seconds waited): looked for every LOOK seconds while the main folder (the env file's, or the one it
    names) does not exist (a Drive drop), wait_limit() seconds at most, with one line when the wait begins; then one
    line naming the path, exit 1. A folder that is there without its env file, a file that cannot be read, and a
    call that names no env file with none around it end at once with jsenv's own line. waited counts only after a
    look that failed (0 when the first one found the folder)."""
    began, limit, told = time.monotonic(), wait_limit(), False
    while True:
        try:
            path = jsenv.find(env_arg, __file__)  # nothing named and none found: jsenv's own line, at once
        except OSError:  # the folder this shell stood in is gone (a Drive drop): wait for it
            path = ""
        missing = os.path.dirname(path) if path else ""
        if path and os.path.isdir(missing):
            env = jsenv.load(path)  # a folder without its env file, or a file not readable: jsenv's line, at once
            if os.path.isdir(env.home):
                return env, (time.monotonic() - began if told else 0)
            missing = env.home
        shown = recordlib.hide(types.SimpleNamespace(home=missing), missing) if missing else \
            "the folder this shell stood in"
        waited = time.monotonic() - began
        if not told:
            print(f"the main folder is not there ({shown}): looking every {LOOK} s, {limit:g} s at most", flush=True)
            told = True
        if waited >= limit:
            sys.exit(f"the main folder is not there ({shown}) after {waited:.0f} s: no run started")
        time.sleep(min(LOOK, limit - waited))


def start(env, sid, how, waited=0):
    # The usage log first, before any lock: a log nobody can read (a folder), or a run that is still going, starts
    # nothing. It is read without its unreadable lines; they are moved out below, under the lock. Then the lock, one
    # step (sessions.py: of the starts of two sessions in the same moment one goes on, the other is refused).
    NOW["held"] = []  # the FAILED lines met before this start's own row
    try:
        last = last_run(env)
    except (OSError, ValueError) as problem:
        print(unreadable(problem) + ": no run started")
        return 1
    left_open = ""  # when an older run with no end row started
    if last and last.get("result") == "started":
        began = moment(last.get("time"))
        left_open = f"{began:%Y-%m-%d %H:%M}" if began else "an unknown time"
        if began and datetime.datetime.now() - began < datetime.timedelta(hours=RUN_HOURS):
            print(f"a run started {left_open} has no end row (under {RUN_HOURS} hours ago): no new run started")
            return 2
    if not lock(env, sid):
        return 1
    # 0.82.0: each line that is no JSON object (a write cut by a crash) out of the log, kept in usage-log.broken.jsonl;
    # a mend that fails (the log held open, read-only, rewritten meanwhile) never stops the run: it is a problem.
    moved, mend = 0, ""
    try:
        moved, broken = variants.set_aside(env)
        if moved:
            mend = (f"the usage log held {moved} line(s) that could not be read: moved to "
                    f"{recordlib.shown(env, broken)}")
            print(hide(env, f"usage log: {moved} line{'s' if moved > 1 else ''} that could not be read moved to "
                            f"{recordlib.shown(env, broken)}"))
    except OSError as fault:
        reason_ = str(fault) if isinstance(fault, variants.NotMoved) else type(fault).__name__
        mend = f"the usage log's unreadable lines could not be moved ({reason_})"
        print(f"usage log: its unreadable lines could not be moved ({reason_})")
    # The open-run check again and the start row, one step under the usage log's OS lock: two starts of one session
    # both pass the first check and both hold the lock (the same id); the second sees the first's row here (0.82.0).
    with recordlib.locked(env, variants.usage_log(env)):
        try:
            again = last_run(env)
        except (OSError, ValueError):
            again = None
        began = moment(again.get("time")) if again and again.get("result") == "started" else None
        if began and datetime.datetime.now() - began < datetime.timedelta(hours=RUN_HOURS):
            print(f"a run started {began:%Y-%m-%d %H:%M} has no end row (under {RUN_HOURS} hours ago): no new run "
                  "started")
            return 2  # the lock stays: it is the open run's, this session's
        closed = left_open and logged(env, sid, "run", "stopped", "no end row: closed by the next start")
        res = call(env, "variants.py", "current")  # after the stopped row: the rotation's next, not the dead run's
        variant = "" if res.returncode else (res.stdout or "").strip()
        if res.returncode:
            failed(env, "variants.py", "current", res)
        extra = [f"variant={variant}"] if variant not in ("", "default") else []  # off or not set up: no variant
        held, NOW["held"] = NOW["held"], None
        started = logged(env, sid, "run", "started", HOW[how], *extra)
    if not started:
        # No start row: no run started. Its held FAILED lines cannot be rows: said on stderr; the lock is freed, or
        # the next start would wait 30 minutes for it (0.82.0).
        for _, line in held:
            print(f"problem not logged (no run started): {line}", file=sys.stderr)
        res = call(env, "sessions.py", "unlock", sid)
        if res.returncode:
            print(f"FAILED sessions.py unlock: {reason(env, res)}")
        return 1
    for step, line in held:  # the FAILED lines before the start row, now that the run is open
        note_problem(env, step, line)
    if waited:
        note_problem(env, "run", f"the main folder was not there for {max(waited, 1):.0f} s")
    if mend:
        note_problem(env, "run", mend)
    parts = [f"run started {datetime.datetime.now():%H:%M} ({HOW[how]})"]
    res = call(env, "choices.py", "show")
    if res.returncode:
        failed(env, "choices.py", "show", res)
    elif apply_words(lines_of(res)):
        parts.append("apply: " + apply_words(lines_of(res)))
    res = call(env, "statusline.py", "read")
    if res.returncode:
        failed(env, "statusline.py", "read", res)
    elif lines_of(res):  # nothing without a status line file of the last day
        parts.append(lines_of(res)[0][:1].lower() + lines_of(res)[0][1:])
    parts += [f"variant {variant}"] if variant else []
    parts += [f"the run of {left_open} had no end row: logged stopped"] if closed else []
    print(no_pay("; ".join(parts)))
    return 0


def quoted(value):
    """A value as it stands between the double quotes of a printed command: a double quote in it is a single one."""
    return str(value or "").replace('"', "'")


def ask_line(item):
    """An ask item of the shared-list update as one line: its question, then the questions.py add decision command
    that asks it. The Questions page keeps one question an employer ("ask-<employer>", one source): the command
    names every category the update changes (category=defence,climate: the answer decides each), its source is the
    first change's, and with several changes the detail names each one's category, fact and source."""
    changes = [c for c in item.get("changes") or [] if isinstance(c, dict)] or [item]
    if len(changes) == 1:
        detail = changes[0].get("fact") or ""
    else:
        detail = "; ".join(str(c.get("category") or "") + (f": {c['fact']}" if c.get("fact") else "")
                           + (f" ({c['source']})" if c.get("source") else "") for c in changes)
    first = changes[0]
    def texts(values):
        return list(dict.fromkeys(c for c in values if isinstance(c, str) and c))
    # The item's categories, else the changes' (0.81.1: a list with no text in it gave an empty category=).
    listed = item.get("categories") if isinstance(item.get("categories"), list) else []
    cats = texts(listed) or texts(c.get("category") for c in changes)
    more = [f'employer="{quoted(item.get("employer"))}"', f"category={','.join(cats)}"]
    more += [f'detail="{quoted(detail)}"'] if detail else []
    more += [f"source={first['source']}"] if first.get("source") else []
    return no_pay(f'ask: {item.get("question") or ""} | questions.py add decision "..." {" ".join(more)}')


def shared_list(env):
    """The shared-list update's dry run: (it ran, the note for the log). Its ask and updated items, one line each,
    then the --apply that is due; nothing while the list is the one taken in last."""
    res = call(env, "employer.py", "shared-update")
    out = (res.stdout or "").strip()
    if res.returncode or not out:
        failed(env, "employer.py", "shared-update", res)
        return False, ""
    if out.startswith("the shared list is the version"):
        return True, "unchanged"
    if out.startswith("first time"):
        print("shared list: first time -> employer.py shared-update --apply (it saves the list's fingerprints)")
        return True, "first time"
    try:
        found = json.loads(out[:out.rfind("\n")])  # the JSON, then the dry run's own last line
        asks = [x for x in found.get("ask") or [] if isinstance(x, dict)]
        updated = [x for x in found.get("updated") or [] if isinstance(x, dict)]
    except (ValueError, AttributeError):
        failed(env, "employer.py", "shared-update", res, "its answer is not the JSON of a changed list")
        return False, ""
    for item in asks:
        print(ask_line(item))
    for item in updated:
        change = f"{item.get('category', '')}: {item.get('was', '')} -> {item.get('now', '')}"
        quick = " (from a quick check)" if item.get("quick") else ""
        print(no_pay(" | ".join((f"updated: {item.get('employer', '')}", change + quick, item.get("fact", ""),
                                 item.get("source", "")))))
    note = f"{len(asks)} to ask, {len(updated)} updated"
    print(f"shared list: {note} -> " + ("each ask on the Questions page, then " if asks else "")
          + "employer.py shared-update --apply")
    return True, note


def no_answer(env, sid):
    """The first call of checks (0.86.0): track.py no-answer --apply, under the lock checks took. Its moved lines and
    its count line when one moved; nothing when none did. Gmail (the run's step before) has recorded the receipts and
    answers, and the folders and pages built later in the run show the new stage."""
    NOW["step"] = "no answer"
    res = call(env, "track.py", "no-answer", "--apply")
    if res.returncode:
        failed(env, "track.py", "no-answer --apply", res)
        logged(env, sid, "no answer", "failed")
        return
    shown = [ln for ln in lines_of(res) if ln != PAGES_BEHIND and ln != "no-answer: none to move"]
    for ln in shown:
        print(no_pay(ln))
    # Only a job's move counts; a "left out" line is printed as it is, never counted.
    logged(env, sid, "no answer", "ok", f"{sum(1 for ln in shown if MOVED.match(ln))} moved")


def checks(env, sid):
    if not lock(env, sid):
        return 1
    no_answer(env, sid)
    NOW["step"] = "shared list"
    ran, note = shared_list(env)
    logged(env, sid, "shared list", "ok" if ran else "failed", note)
    NOW["step"] = "needs"
    res = call(env, "check_setup.py", "--needs")
    if res.returncode:
        failed(env, "check_setup.py", "--needs", res)
        logged(env, sid, "needs", "failed")
    else:
        needs = [ln for ln in lines_of(res) if ln != "nothing needed from the person"]
        for ln in needs:
            print("needs: " + no_pay(ln))
        logged(env, sid, "needs", "ok", f"{len(needs)} lines")
    # check_setup.py exits 1 when a line is FAIL: its count line, the last one, says that it ran to its end.
    NOW["step"] = "setup check"
    res = call(env, "check_setup.py")
    out = lines_of(res)
    if out and out[-1].startswith("setup check: "):
        heads = set()
        for ln in out:
            print(no_pay(ln))
            if ln.startswith(("WARN", "FAIL")):
                heads.add(setup_problem(env, ln))
        # A line an earlier checks of this run printed and this one did not (fixed meanwhile): its row is cleared.
        try:
            gone = {r["key"] for r in variants.run_problems(usage_rows(env)[1])
                    if str(r.get("key") or "").startswith("setup: ") and r["key"] not in heads}
        except (OSError, ValueError):
            gone = set()
        for key in sorted(gone):
            note_problem(env, "setup check", "", key=key)
        logged(env, sid, "setup check", "ok", out[-1][len("setup check: "):])
    else:  # ended early (a missing main folder), or failed: what it found, then that it did not finish
        for ln in out:
            if ln.startswith(("WARN", "FAIL")):
                print(no_pay(ln))
                setup_problem(env, ln)
        ended = "" if (res.stderr or "").strip() else f"it ended with no count line (exit {res.returncode})"
        failed(env, "check_setup.py", "setup check", res, ended)
        logged(env, sid, "setup check", "failed")
    return 0


def call_cost(weights):
    """(W of a call now, W of a call while fresh) from the W of a transcript's requests, oldest first: the median
    of its last CALLS and of its first CALLS; None when it holds no request."""
    return (statistics.median(weights[-CALLS:]), statistics.median(weights[:CALLS])) if weights else None


def context_line(env):
    """A turn's "context:" line, from one read of the coordinator's transcript: cost.py's finder gives its start,
    its last request and each request's W, so cost.py context is not run and no transcript is read twice."""
    found = cost.coordinator(env)
    if found is None:
        return "context: no coordinator transcript"
    _, first, last, weights = found
    size, word = cost.verdict(env, first, last)
    spent = call_cost(weights) if word == "hand off" else None
    return (f"context: {size // 1000}k since {first.date() if first else 'unknown'}: {word}"
            + (f" ({round(spent[0] / 1000)}k W a call; fresh {round(spent[1] / 1000)}k)" if spent else ""))


def turn(env):
    res = call(env, "usage.py", "run-due")
    if res.returncode or not lines_of(res):
        failed(env, "usage.py", "run-due", res)
    else:
        print("run: " + no_pay(lines_of(res)[0]))
    try:
        print(context_line(env))
    except Exception as problem:  # noqa: BLE001  (a transcript nobody can read: the turn's other lines still come)
        print(f"FAILED cost.py context: {type(problem).__name__}")
    res = call(env, "export_dashboard.py", "--check")
    out = lines_of(res)
    count = COUNT.fullmatch(out[-1]) if out else None
    if res.returncode or not count:
        failed(env, "export_dashboard.py", "--check", res)
        return 0
    # A page line without the command it ends with: the files behind, then what the Questions page lacks.
    behind = [ln[len(PAGE):].split(" -> ")[0] for ln in out if ln.startswith(PAGE)]
    for ln in out:
        if ln.startswith(QUESTIONS_PAGE):
            what = ln[len(QUESTIONS_PAGE):].split(" -> ")[0]
            behind.append("Questions page: " + what.removeprefix("is behind the records: ").removeprefix("has "))
    print("pages: " + (f"behind ({'; '.join(behind)})" if behind else "current"))
    print(f"checks: {count.group(1)} new, {count.group(2)} unchanged")
    # Left out: the page lines (above), and the lines the check prints at every call (the connectors: a run's own).
    skipped = (PAGE, QUESTIONS_PAGE) + tuple("check: " + words for words in EVERY_CALL)
    for ln in out[:-1]:
        if not ln.startswith(skipped):
            print(no_pay(ln))
    return 0


def finish(env, sid, result):
    # Refused: another coordinator took the lock meanwhile. The usage log is still this run's; the hand-off and
    # the lock are no longer this session's.
    held = lock(env, sid)
    try:
        last = last_run(env)
    except (OSError, ValueError) as fault:
        print(unreadable(fault))
        last = None
    began = str(last.get("time") or "") if last and last.get("result") == "started" else ""
    if not held:  # before the end row: the run is still open; the cause as lock() saw it
        why = "another coordinator took the lock" if NOW["lock"] == "refused" else "sessions.py lock failed"
        note_problem(env, "run", f"lock not held: {why}; no hand-off written")
    NOW["force"] = bool(began)  # the run's own lines after its end row are still its problems
    if logged(env, sid, "run", result):
        print(f"run finished {datetime.datetime.now():%H:%M} ({result})"
              + ("" if began else "; no start row: no token line"))
    elif not began:
        print("no start row: no token line")
    if began:
        # After the end row, so the run is in its own report.
        res = call(env, "token_report.py", "--days", "1")
        mine = [ln for ln in lines_of(res) if ln.startswith(f"run {began[:16]} ")]
        if res.returncode:
            failed(env, "token_report.py", "--days 1", res)
        elif not mine:
            failed(env, "token_report.py", "--days 1", res, f"no line for the run of {began[:16]}")
        else:
            print("tokens: " + no_pay(mine[-1]))
    res = call(env, "variants.py", "count")
    if res.returncode:
        failed(env, "variants.py", "count", res)
    else:
        for ln in lines_of(res):
            if ln.startswith("run "):  # a run counted now; its last line, the number of runs, says nothing more
                print("counted: " + no_pay(ln))
    tail = []
    try:
        new_layout = held and jobstore.layout_of(env) == "new"
    except SystemExit as problem:  # a JOBS key that names the tracker: its line; the hand-off and unlock go on
        print(no_pay(str(problem.code)))
        new_layout = False
    if new_layout:
        # The ended jobs into the archive (0.78.0: records.py archive), before the hand-off; the old layout keeps
        # every job in the tracker: no call, no line. Its first line when it moved a job, every other line always;
        # a failing sweep never stops the hand-off or the unlock.
        res = call(env, "records.py", "archive")
        done = {}  # 0.82.0: what the sweep did, in one line: the counts, then the ids; its other lines as they are
        for ln in lines_of(res):
            found = SWEPT.match(ln)
            if found:
                done[found.group(2) or found.group(4)] = (int(found.group(1)), found.group(3) or found.group(5) or "")
            else:
                print(no_pay(ln))
        if any(n for n, _ in done.values()):
            parts = []
            for kind, words in (("moved", "archived: {} jobs"), ("removed", "prep files removed: {}")):
                n, ids = done.get(kind, (0, ""))
                parts.append(words.format(n) + (f" ({ids})" if ids else ""))
            print(no_pay("; ".join(parts)))
        if res.returncode:
            failed(env, "records.py", "archive", res)
    if held:
        res = call(env, "records.py", "state", "--write")
        if res.returncode:
            failed(env, "records.py", "state --write", res)
        else:
            tail.append("hand-off written")
        res = call(env, "sessions.py", "unlock", sid)  # always, whatever failed before: the lock is this run's
        if res.returncode:
            failed(env, "sessions.py", "unlock", res)
        else:
            tail.append("lock freed" if lines_of(res) == [f"unlock: {sid}"] else no_pay(" ".join(lines_of(res))))
    else:
        tail.append("lock not held: no hand-off written")
    res = call(env, "usage.py", "due")
    if res.returncode or not lines_of(res):
        failed(env, "usage.py", "due", res)
    else:
        tail.append("usage report: " + lines_of(res)[0].split(":")[0])
    try:
        variants.log_file(env)
        listed = variants.run_problems(usage_rows(env)[1])  # the last started run's: a second finish, the same
        print(f"problems: {len(listed) or 'none'}")
    except (OSError, ValueError) as fault:
        listed = []
        print(f"problems: not readable ({type(fault).__name__})")
    for row in listed:
        print("- " + variants.problem_line(row))
    if tail:
        print("; ".join(tail))
    return 0 if held else 1


def prompt(path):
    """The scheduled task's line; with its prompt file, whether that file holds it (front matter and spacing aside)."""
    if not path:
        print(PROMPT)
        return 0
    try:
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
    except (OSError, ValueError) as fault:
        print(f"prompt: {os.path.basename(path)} is not readable ({type(fault).__name__})")
        return 1
    body = re.sub(r"(?s)\A\s*---\n.*?\n---\s*\n", "", text.replace("\r\n", "\n"))
    print("prompt: the plugin's line" if " ".join(body.split()) == PROMPT else "prompt: another prompt")
    return 0


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a passed-on line may name a site as "Workday · Acme"
    if args[:1] == ["prompt"] and len(args) <= 2:
        sys.exit(prompt(args[1] if len(args) == 2 else ""))
    if args[:1] == ["problem"] and len(args) in (4, 5) and args[1] and not args[1].startswith("-") \
            and variants.step_word(args[2]) == args[2] and args[3].strip() \
            and (len(args) == 4 or args[4].startswith("do=")):
        env = jsenv.load(env_arg, __file__)
        try:
            count = variants.log_problem(env, args[2], args[3], args[4][3:] if len(args) == 5 else "")
        except OSError as fault:
            sys.exit(f"FAILED usage log: not written ({type(fault).__name__}): nothing logged")
        if count is None:
            sys.exit(variants.dead_run(usage_rows(env)[1]) or "no run open: nothing logged")
        print(f"problem logged: {count} in this run")
        begun = variants.open_run(usage_rows(env)[1])
        if begun and begun.get("session") and begun["session"] != args[1]:
            print(f"the open run is {begun['session']}'s, not {args[1]}'s: logged in it all the same")
        sys.exit(0)
    if not args or WORDS.get(args[0]) != len(args) or not args[1] or args[1].startswith("-") \
            or (args[0] == "start" and args[2] not in HOW) or (args[0] == "finish" and args[2] not in RESULTS):
        sys.exit(cli.usage(__doc__, __file__))
    cmd, sid = args[0], args[1]
    if cmd == "start":
        env, waited = home_env(env_arg)
        sys.exit(start(env, sid, args[2], waited))
    env = jsenv.load(env_arg, __file__)
    if cmd == "checks":
        sys.exit(checks(env, sid))
    sys.exit(turn(env) if cmd == "turn" else finish(env, sid, args[2]))


if __name__ == "__main__":
    main()
