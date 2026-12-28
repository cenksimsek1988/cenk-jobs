"""The run's script steps in four commands, each called with the coordinator's own session id. start, checks and
finish take or refresh that session's lock (sessions.py lock); turn only reads and takes none. Each runs the
plugin's scripts as they are, as subprocesses on the same env file, and prints only the lines that need action. It
writes no record itself: every write is the called script's.

python -I run.py start <session id> by-hand|scheduled
    a run's start, in the coordinator's session (0.99.0: never in the scheduled task's: run.py wake). A main folder that does not exist (a Drive drop) is looked for every 5 s, 120 s at most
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
    row: logged stopped". Every start then prints the wake line (0.97.0, sessions.py role): "wake:
    mail local_ab12; search none: report to <the coordinator> (...)": one message to each id, a role none done here.
python -I run.py checks <session id>
    first (0.86.0) track.py no-answer --apply, logged as the step "no answer" ("2 moved"): each line of a job it moved
    and its count line ("J7: pending -> no-answer (last word 2026-11-01)", "no-answer: 1 moved"), nothing when none
    moved; then (0.89.0) track.py ends --apply, logged as the step "posting ends" ("1 closed"): each line of a job
    whose posting ended with its sign-in open, closed, and its count line ("J7: closed: the posting ended 2026-12-02
    20:00 with its sign-in open", "ends: 1 closed"), nothing when none closed; then the run's three checks, each
    logged as a step (shared list, needs, setup check):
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
    WARN and FAIL line is a problem of the run (below), its fix after ": " the problem's do. 0.88.0: a line the last
    run logged with the same text is standing: all of them one row, each named by its first words, fix
    check_setup.py ("5 standing warnings: job-search.env repeats the profile; Setting draft_answers; ..."); a new or
    changed line its own row; a standing line fixed: no row.
    Last (0.88.0), CALENDAR=auto: each step with a confirmed date and time from today on and no event recorded
    (records.no_event; a step of today whose time passed: none) is one line, one problem (step "calendar") and a
    Claude to-do on its job: 'calendar: J7 step 1 "Interview" 2026-12-05 10:00: no calendar event recorded -> look the
    step up in the calendar by its link and record its event's id (track.py step J7 set 1 event=<event id>), else
    create the event'. A row whose step has its event since, or is closed, is cleared at the next checks.
python -I run.py turn <session id>
    the start of a turn the person started: at most five lines (handoffs: only when one waits, 0.99.0), then the
    check lines. It only reads: no lock is taken or refreshed (the id is not used), no row is logged.
    "run: <the line of usage.py run-due>". Example: "run: not due: today's run is at 19:00".
    "context: 140k since 2026-11-29: keep", from one read of the coordinator's transcript (cost.py's own finder,
    in this process); with "hand off" its cost: "context: 245k since 2026-11-23: hand off (30k W a call; fresh
    14k)": the median W of that transcript's last 10 requests and of its first 10 (W as token_report.py counts
    it), left out when it holds no request. No transcript with the coordinator's title: "context: no coordinator
    transcript".
    "pages: current", or "pages: behind (dashboard page: behind the records; Questions page: 2 file(s))" (after a
    mail check, 0.101.0: "dashboard page: mail check 14:05 not on the page"; a
    Questions page never built: "Questions page: no build record"; 0.96.0, a dashboard not rendered by pages.py yet:
    "dashboard page: not a 0.96.0 page yet"), and "checks: 2 new, 9 unchanged" (export_dashboard.py
    --check: its own counts, the page lines and the connector line among them), then each check line it printed
    that names no page. Its "connectors not checked" line is left out: the run's setup check reads the connectors.
python -I run.py finish <session id> ok|failed|stopped
    a run's end: usage.py log run <result>, token_report.py --days 1, variants.py count, records.py archive (the new
    layout only, 0.78.0; on the old layout no call and no line), records.py state --write, sessions.py unlock,
    usage.py due. "run finished 21:40 (ok)"; "tokens: <the run's line of the token report>"; the fit check's stages
    from their usage-log rows (0.89.0, cascade.py), none without a row: "cascade: a 412>190 | b 190>120 | c 120>45 |
    d 45>18 | e 18>6 (2 high)"; "counted: <a line of
    variants.py count>" per run counted; last "hand-off written; lock freed; usage report: ask|due|not due". A run
    with no start row has no token line: "run finished 21:40 (ok); no start row: no token line". The lock is another
    coordinator's by now: its refusal first, then the end row, the token line and the count as ever (the usage log is
    this run's), but no hand-off and no unlock: last "lock not held: no hand-off written; usage report: <word>", exit
    1. A sweep that did anything, in one line, its counts then its ids: "archived: 7 jobs (B1, D1, ...); prep files
    removed: 3 (B1, D1, D2)"; its other lines as they are. A job whose first hiring step's full employer check is
    still open (its to-do "full employer check before the step", owner claude) is one problem of the run (0.88.0); one done
    since is cleared, at a second finish of the run too. Before
    the last line the run's problems: "problems: 2",
    then one line each, oldest first, "- <step>: <what happened> -> <what the person can do>" ("->" only with a do);
    "problems: none"; a log that cannot be read: "problems: not readable (IsADirectoryError)". Called twice: the same
    list. The log is read without its unreadable lines. 0.116.0: before the problems, a tab of this session left open
    is a "check: tab left open: ..." line (run.py tabs). 0.101.0: before the end row the dashboard is compared with its
    records (export_dashboard.py --check --all): behind them, "FAILED pages: the dashboard page is behind the records:
    mail check 14:05 not on the page -> refresh both pages (RULES/run.md, "Dashboard")", one problem of the run, and
    exit 1; the rest goes on, the hand-off and the unlock too.
python -I run.py problem <session id> <step> "<what happened>" [do="<what the person can do>"]
    a problem of the open run, logged at once: one usage log row (variants.log_problem), each text one line with pay
    and the home folder masked, cut at 200 characters with "...". "problem logged: 3 in this run"; no run open: "no
    run open: nothing logged -> the coordinator starts one first: run.py start <its session id> by-hand" (0.95.0;
    held and checks name the same start); the last one started over 6 hours ago: "the run started 2026-11-30 19:02
    is over 6 hours old: problem not logged"; each exit 1. An id that is not the open run's
    session (a standing session's): one more line, logged all the same, its row keeping "by": <that id> (0.97.0). The scripts log their own: every FAILED line of run.py, the setup
    check's WARN and FAIL lines, "lock not held"; collect_postings.py, export_dashboard.py and track.py sync theirs.
    Example: run.py problem local_ab12 search "Chrome did not answer" do="open Chrome and reconnect Claude".
python -I run.py prompt [<file>] [--session <session id>]
    the scheduled task's one line (/cenk-jobs:schedule); with the task's prompt file: "prompt: the plugin's line",
    or "prompt: another prompt" (its front matter aside). With --session (0.88.0), the run's start: another prompt
    is one problem row (step start) naming the write actions the plugin's line names that its text lacks ("the
    scheduled task's text is not the plugin's line; it holds back: messages, records, ..."), its fix the Questions
    page's answer or a paste of this line, and the question on the Questions page (run.py held's way), its command
    printed: "asked: questions.py add general ... -> Questions page: q-...". The plugin's line clears that row. A
    file that cannot be read: "prompt: task.md is not readable (FileNotFoundError)", exit 1; with --session that row
    too (what the run may do is not known), exit 0.
python -I run.py held <session id> <kind> "<the action held>" why="<cause>" [job=<id>] [employer="<name>"]
                      [question="<text>"] [options="a:A|b:B"] [link=<url>] [task=<task kind> link=<url>]
    an action the run holds back, of any cause (the task's text, a cost choice, a scheduled run, the person's word
    needed), put where the person sees it and logged as one problem (step held, keyed by kind, job or employer, and
    the action: two actions of one kind on one job are two rows):
    with job= and no question=, a Do now row, the job's to-do "<employer>: <action> (<kind> held: <cause>)" (click
    with link=; options= refused: a to-do takes no answer); else a Questions page item, questions.py add general (question=, else "The run held this: ...
    Do it now?"; options= else "yes:Yes, do it|no:No, leave it"; its detail the kind, employer and cause). Its do
    names the place. task=sign-in|sign-up|ai-interview|test|message|other with link= (0.88.0): an action that is the
    person's to do is a task item on the Questions page (questions.py add task: its link, a Done button; its text the
    action, question= replacing it), not a question; no options=. Example: run.py held local_ab12 "held form" "type
    the emailed code in the held Acme form tonight, or it is filled again" why="an emailed code" task=other
    link=https://example.com/apply/7 job=J7.
    "held: booking: Do now: J7's to-do; problem logged: 3 in this run". A text over its cap (to-do
    120, question 200) is refused before any write, exit 1; a place that cannot be written is a FAILED line and the
    row's do says so (exit 0, as run.py's other FAILED lines). Example: run.py held local_ab12 "shared list" "ask
    about Acme's defence finding" why="a scheduled run" employer=Acme question="Allow Acme, or exclude?".
python -I run.py wake <session id> <coordinator id|none> delivered|refused ["<what the app said>"]
    0.99.0 (Cenk, 15 Dec 2026: the scheduled job does no job-search work; it only messages the coordinator, which
    starts today's run and its sessions): what the scheduled task's session did. delivered: one usage row, step wake
    ok, "message to <id>: it starts today's run", and "woke <id>: ..."; nothing else runs here. refused (no
    coordinator found, or the app did not deliver or accept the message): the fallback the coordinator sees unasked:
    handoffs/run-<YYYY-MM-DD>.md (a "log wake failed" line and done; the handoff check records it), one Questions
    page item for the person ("open your job-search coordinator"), and the fix: the scheduled task in the permission
    mode of the job-search sessions (a session in another mode holds or refuses a message). No lock, no run row.
python -I run.py limit <session id> <percent>|none [go-on]
    0.104.0: may a large step start, by the week's use of the plan (the app's "Weekly · all models", which only the
    session can read: none when it cannot) and PREP_ONLY_FROM (choices.py; 90 without the key)? Below it: "go on: 37%
    of the week used, below 90% (PREP_ONLY_FROM)". From it on, exit 1: "interview preparation only: 92% of the week
    used, 90% or more (PREP_ONLY_FROM): no search, screening, applying or tuning; mail, hiring steps and records go
    on", one problem of the open run (keyed: once a run, with the last figure). PREP_ONLY_FROM=off: "go on: no weekly
    reserve (PREP_ONLY_FROM=off)". none: "go on: the week's use is not known". go-on (only on the person's word, for
    one run): one usage row (step limit, ok) in the open run, whose later limit calls then say "go on: 92% of the week
    used; the person lets this run go on", and the run's problem cleared; with no run open it holds for this call.
    Example: run.py limit local_ab12 92.
python -I run.py tabs [<session id>|all]
    0.116.0: the Chrome tabs a session left open, from tabs.jsonl beside the tracker (hooks/tab_ledger.py: one row per
    navigate, tabs_create_mcp (0.119.1) and tabs_close_mcp of Claude in Chrome in this main folder, the last 7 days).
    Each tab whose last row is a navigate or a tabs_create_mcp and whose page is no held item's is one line: "check: tab
    left open: 812 https://acme.example/jobs/7 -> close it (tabs_close_mcp), or hold it (run.py held ... link=)". A held
    item: an open to-do's link of a live job, or an open task item's of the Questions page (not a draft, send or
    message: a page for the person to open). Its page: one host (www. aside), one path or one under the other, the same
    fragment when both have one, the query aside. Example: the tab .../jobs/7 is held by the link .../jobs/7/apply; a
    tab on Gmail's #spam is not held by a draft task's #drafts. Then "tabs: 1 left open, 1 held, 3 closed"; the records
    are read only when a tab is open. Exit 0 either way. The session: the id given (the transcript id of the hook's
    rows, CLAUDE_CODE_SESSION_ID, or the app's, local_ab12); none given, the calling session's CLAUDE_CODE_SESSION_ID
    and CLAUDE_CODE_HOST_SESSION_ID; all, or none set: every session's. A ledger line that cannot be read is left out
    ("tabs.jsonl: 1 unreadable lines left out"); records that cannot be read: "tabs: 2 open, not checked against the
    to-dos (<why>)". finish prints the same check lines for its session (the id given and CLAUDE_CODE_SESSION_ID). A tab
    id lasts one Chrome run: after a restart a tab named may be gone already (nothing to close). A held tab is named by
    the session that held it alone: no session reaches another's tab group. Example: run.py tabs.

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
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
import types
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade  # noqa: E402  (the fit check's stages: their line in the run's end)
import choices  # noqa: E402  (PREP_ONLY_FROM: run.py limit)
import cost  # noqa: E402  (the coordinator's transcript: its finder and its verdict)
import jobstore  # noqa: E402  (layout_of: the archive runs on the new layout only)
import jsenv  # noqa: E402
import recordlib  # noqa: E402  (shown: a file's name relative to the main folder)
from export_dashboard import EVERY_CALL  # noqa: E402
from variants import RUN_HOURS  # noqa: E402  (a start this old with no end row did not finish)
from records import no_event, run_script, said  # noqa: E402
from trackerlib import CAPS, EVENT_TODO, FULL_CHECK_TODO, PAGES_BEHIND, no_pay, todo_text  # noqa: E402
import variants  # noqa: E402
from variants import usage_rows  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

HOW = {"by-hand": "by hand", "scheduled": "scheduled"}  # the word given: the note of the "run started" row
RESULTS = ("ok", "failed", "stopped")
WORDS = {"start": 3, "checks": 2, "turn": 2, "finish": 3}  # a command: how many words its call holds
PERCENT = re.compile(r"(\d{1,3}(?:[.,]\d+)?) ?%?", re.ASCII)  # run.py limit: 92, 92%, 92.4
LET = "limit"  # the usage row and the problem key of run.py limit
WAIT, LOOK = 120, 5  # seconds run.py start waits for a main folder that is not there, and between two looks
# The scheduled task's prompt (0.82.0): the app lets a scheduled run take a write action only when the task's text
# asks for it, so the line names each one its session takes: since 0.99.0 the wake alone (the coordinator, a session
# of the person's, does the run). Kept here only.
# Each write action, (its short name in a problem row, its words in the line): one list for the line and for what
# another prompt holds back (0.88.0, run.py prompt --session).
ACTIONS = (("messages", "sending one message to this main folder's job-search coordinator"),
           ("records", "writing the usage log and one Questions page item through the plugin's scripts"),
           ("hand-offs", "writing a hand-off file when the coordinator does not take the message"))
PROMPT = ("Run /cenk-jobs:schedule for today's wake: the job-search coordinator runs the day's search, this session "
          "only messages it. This task asks for each action that skill names, as it says it: "
          + "; ".join(words for _, words in ACTIONS[:-1]) + f"; and {ACTIONS[-1][1]}.")
PROMPT_KEY = "start: prompt"  # the problem row of another prompt; the plugin's line clears it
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
MOVED = re.compile(r"\S+: (pending|no-answer) -> ")  # track.py no-answer's line of a job it moved (0.86.0)
ENDED = re.compile(r"\S+: closed: the posting ended ")  # track.py ends' line of a job it closed (0.89.0)
# Then "is behind the records: 2 file(s) -> ...", "has no build record -> ...", "was rendered and not published ->
# ..." (0.96.0).
QUESTIONS_PAGE = "check: the Questions page "
DASHBOARD_PAGE = "check: the dashboard page "  # 0.96.0: "is behind the records -> ...", "is not a 0.96.0 page yet"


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


def failed(env, script, step, res, why="", fix=""):
    """A FAILED line, and its problem row with its fix (0.88.0: every row has one; fix: its own, where the failed part
    is no command to run alone): before a start's own row (NOW["held"]) it waits, and start logs it after that row; a
    start that ends before it drops it with the run that never began."""
    line = f"{script} {step}: {why or reason(env, res)}"
    print("FAILED " + line)
    fix = fix or f"run {script} {step} alone and fix what it says"
    if NOW["held"] is not None:
        NOW["held"].append((NOW["step"], line, fix))
    else:
        note_problem(env, NOW["step"], line, fix)


def note_problem(env, step, what, do="", key=""):
    """A problem of the open run in the usage log (variants.note: one stderr line when it cannot be logged): its
    count, or None."""
    return variants.note(env, step, what, do, key=key, force=NOW["force"])


FIX = re.compile(r"[a-z]{2,} ")  # a setup check line's fix starts with a word: "missing: ask the person, ..."
SETUP_STANDING = "setup standing"  # the key of the one row of the standing setup lines (0.88.0)
FIRST_WORDS = 4  # a standing line is named by this many words of its head


def setup_parts(line):
    """(key, what, fix) of a WARN or FAIL line of check_setup.py as a problem: its fix is the part after the first
    ": " of its detail, when that starts with a word; "" else. Keyed by the line's head: checks run twice in a run
    logs a line once, and clears it once fixed (0.82.0). Example: "WARN  Setting draft_answers - not set: ask the
    person" -> ("setup: WARN Setting draft_answers", "WARN Setting draft_answers - not set", "ask the person")."""
    head, _, detail = line.partition(" - ")
    what, _, fix = detail.partition(": ")
    if not (fix and FIX.match(fix)):
        what, fix = detail, ""
    head = " ".join(head.split())
    return "setup: " + head, head + (f" - {what}" if what else ""), fix


def setup_standing(stand):
    """The standing setup lines' one row (0.88.0), each named by its head's first words. Example: "3 standing
    warnings: job-search.env repeats the profile; Setting draft_answers; career part fit"."""
    heads = [key[len("setup: "):] for key, _ in stand]
    names = [" ".join(h.split()[1:FIRST_WORDS + 1]) if h.startswith("WARN ") else " ".join(h.split()[:FIRST_WORDS + 1])
             for h in heads]
    kind = "warnings" if all(h.startswith("WARN ") for h in heads) else "lines"
    return f"{len(stand)} standing {kind}: " + "; ".join(names)


def setup_problems(env, lines):
    """The setup check's WARN and FAIL lines as problems of the run (variants.log_lines): a line the last run logged
    with the same text is standing, all of them one row (fix: check_setup.py); a new or changed one is its own row
    with its own fix. Returns the keys printed."""
    parts = [setup_parts(ln) for ln in lines]
    variants.log_lines(env, "setup check", parts, SETUP_STANDING, setup_standing, "check_setup.py",
                       force=NOW["force"])
    return {key for key, _, _ in parts}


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


# 0.95.0: a run the coordinator starts itself (by message, or the person's word) logs its start first.
NO_RUN = "the coordinator starts one first: run.py start <its session id> by-hand"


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


def wake(env, sid, coordinator, outcome, said=""):
    """run.py wake (0.99.0): the scheduled task's whole work. delivered: its row. refused: the handoff file, the
    Questions page item and the fix, so the coordinator and the person see it without being asked (seen 14 Dec 2026:
    a run in auto mode reached no session, and its report reached the coordinator only when the person asked)."""
    if outcome == "delivered":
        if not logged(env, sid, "wake", "ok", f"message to {coordinator}: it starts today's run"):
            return 1
        print(f"woke {coordinator}: it starts today's run and its sessions; this session does nothing else")
        return 0
    day = datetime.date.today().isoformat()
    why = " ".join(str(said).replace('"', "'").split())[:160] or ("no coordinator found" if coordinator == "none"
                                                                  else "not delivered")
    logged(env, sid, "wake", "failed", f"{coordinator}: {why}")  # its FAILED line when the log cannot be written
    what = ("the scheduled run found no coordinator" if coordinator == "none"
            else f"the scheduled run's message was not taken by the coordinator ({coordinator}: {why})")
    folder = os.path.join(env.home, "handoffs")
    path = os.path.join(folder, f"run-{day}.md")
    try:
        os.makedirs(folder, exist_ok=True)
        if not os.path.exists(path):  # a second wake the same day keeps the first file
            recordlib.write_file(path, f'log wake failed "{what}: start today\'s run"\ndone\n')
        wrote = recordlib.shown(env, path)
    except OSError as fault:
        wrote = ""
        print(f"FAILED handoff: not written ({type(fault).__name__}: {hide(env, str(fault))}): "
              f"{hide(env, recordlib.shown(env, path))}")
    question = ("Today's scheduled run " + ("found no job-search coordinator" if coordinator == "none" else
                "was not taken by your job-search coordinator") + ": open it and say: run my job search now.")
    detail = (f"{why}. A message the session did not accept: give the scheduled task the permission mode of your "
              "job-search sessions (the app's Scheduled tasks).")
    where, fault = place(env, "", "", question, detail, "done:Done|skip:Skip today")
    print(f"not woken: {coordinator} ({why}): " + "; ".join(x for x in (
        wrote and f"handoff {wrote}", where or f"not asked ({fault})") if x))
    print(f"fix: {WAKE_FIX}")
    return 0 if wrote or where else 1  # neither place written: nobody sees the lost day


WAKE_FIX = ("the scheduled task in the permission mode of the job-search sessions (the person sets it in the app's "
            "Scheduled tasks; the plugin cannot)")


def wake_line(env, report_to):
    """0.97.0: after every start, the standing sessions to wake, by role (sessions.py role), and where they report:
    "wake: mail local_ab12; search none: report to local_cd34 (references/standing-sessions.md, step 3)". Seen 13 Dec
    2026: a start by hand woke neither."""
    ids = []
    for role in ("mail", "search"):
        got = lines_of(call(env, "sessions.py", "role", role))
        ids.append(f"{role} {got[0] if got and got[0].startswith('local_') else 'none'}")
    return (f"wake: {'; '.join(ids)}: report to {report_to} (references/standing-sessions.md, step 3; a role none: "
            "do that step in this session)")


def start(env, sid, how, waited=0):
    # The usage log first, before any lock: a log nobody can read (a folder), or a run that is still going, starts
    # nothing. It is read without its unreadable lines; they are moved out below, under the lock. Then the lock, one
    # step (sessions.py: of the starts of two sessions in the same moment one goes on, the other is refused).
    recordlib.at_home(env)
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
        for _, line, _ in held:
            print(f"problem not logged (no run started): {line}", file=sys.stderr)
        res = call(env, "sessions.py", "unlock", sid)
        if res.returncode:
            print(f"FAILED sessions.py unlock: {reason(env, res)}")
        return 1
    for step, line, fix in held:  # the FAILED lines before the start row, now that the run is open
        note_problem(env, step, line, fix)
    if waited:
        note_problem(env, "run", f"the main folder was not there for {max(waited, 1):.0f} s",
                     "keep Google Drive for desktop running and signed in while a run is due")
    if mend:
        note_problem(env, "run", mend, "nothing: the lines are kept in usage-log.broken.jsonl" if moved else
                     "close what holds the usage log open; the next run.py start moves the lines")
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
    print(wake_line(env, sid))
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


def posting_ends(env, sid):
    """The second call of checks (0.89.0): track.py ends --apply, logged as the step "posting ends" ("1 closed"): each
    line of a job closed and its count line ("J7: closed: the posting ended 2026-12-02 20:00 with its sign-in open",
    "ends: 1 closed"), the run report's lines; nothing when none closed."""
    NOW["step"] = "posting ends"
    res = call(env, "track.py", "ends", "--apply")
    if res.returncode:
        failed(env, "track.py", "ends --apply", res)
        logged(env, sid, "posting ends", "failed")
        return
    shown = [ln for ln in lines_of(res) if ENDED.match(ln) or ln.startswith("ends: ") and ln != "ends: none to close"]
    for ln in shown:
        print(no_pay(ln))
    logged(env, sid, "posting ends", "ok", f"{sum(1 for ln in shown if ENDED.match(ln))} closed")


def checks(env, sid):
    if not lock(env, sid):
        return 1
    try:  # 0.95.0: a run woken by message, with no start row
        begun = variants.open_run(usage_rows(env)[1])
    except OSError:
        begun = True  # a log that cannot be read: each step's own line says so
    no_answer(env, sid)
    posting_ends(env, sid)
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
        for ln in out:
            print(no_pay(ln))
        heads = setup_problems(env, [ln for ln in out if ln.startswith(("WARN", "FAIL"))])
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
                # Each its own row: a check cut short says nothing of the rest. A standing row an earlier checks of
                # this run wrote stays as it was (it may name lines this check never reached): accepted.
                key, what, fix = setup_parts(ln)
                note_problem(env, "setup check", what, fix, key=key)
        ended = "" if (res.stderr or "").strip() else f"it ended with no count line (exit {res.returncode})"
        failed(env, "check_setup.py", "setup check", res, ended)
        logged(env, sid, "setup check", "failed")
    calendar_checks(env, sid)
    if not begun:  # last: the steps' own lines come first
        print(f"no run open: this run's problems are not logged -> {NO_RUN}")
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


OWN_STATE = "job-search-coordinator.md"  # records.py state --write's file: the coordinator's own


def handoffs_line(env):
    """0.99.0: the handoffs waiting in the main folder (handoffs/*.md, never a *.answer.md or a subfolder), so the
    coordinator's next turn records a report it did not accept (seen 14 Dec 2026: a scheduled run's report reached it
    only when the person asked). Example: "handoffs: 2 waiting (run-2026-12-14, search-2026-12-14): the handoff
    check records them (references/handoff.md)"; none waiting: "" (no line). The coordinator's own state file
    (records.py state --write: job-search-coordinator.md, written at every finish) is for a new coordinator, never
    waiting."""
    folder = os.path.join(env.home, "handoffs")
    try:
        names = sorted(n[:-3] for n in os.listdir(folder) if n.endswith(".md") and not n.endswith(".answer.md")
                       and n != OWN_STATE and os.path.isfile(os.path.join(folder, n)))
    except FileNotFoundError:  # no folder yet: none waits
        names = []
    except OSError as problem:  # a folder nobody can read (Drive offline) may hold one: said, never "none"
        return f"handoffs: unreadable ({type(problem).__name__}): {hide(env, folder).replace(os.sep, '/')}"
    if not names:
        return ""
    return (f"handoffs: {len(names)} waiting ({', '.join(names)}): the handoff check records them "
            "(references/handoff.md)")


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
    waiting = handoffs_line(env)
    if waiting:
        print(waiting)
    res = call(env, "export_dashboard.py", "--check")
    out = lines_of(res)
    count = COUNT.fullmatch(out[-1]) if out else None
    if res.returncode or not count:
        failed(env, "export_dashboard.py", "--check", res)
        return 0
    # A page line without the command it ends with: the files behind, then what the Questions page lacks.
    behind = []
    for ln in out:
        for prefix, label in ((DASHBOARD_PAGE, "dashboard page: "), (QUESTIONS_PAGE, "Questions page: ")):
            if ln.startswith(prefix):
                what = ln[len(prefix):].split(" -> ")[0]
                behind.append(label + what.removeprefix("is behind the records: ").removeprefix("has ")
                              .removeprefix("is "))
    print("pages: " + (f"behind ({'; '.join(behind)})" if behind else "current"))
    print(f"checks: {count.group(1)} new, {count.group(2)} unchanged")
    # Left out: the page lines (above), and the lines the check prints at every call (the connectors: a run's own).
    skipped = (QUESTIONS_PAGE, DASHBOARD_PAGE) + tuple("check: " + words for words in EVERY_CALL)
    for ln in out[:-1]:
        if not ln.startswith(skipped):
            print(no_pay(ln))
    return 0


def pages_current(env):
    """finish's check (0.101.0, Cenk 15 Dec 2026: the pages are refreshed after every mail check): True when the
    dashboard shows the records at the run's end. Else a FAILED line and a problem of the run. --all: the check keeps
    no line, so the next turn still prints the new ones."""
    res = call(env, "export_dashboard.py", "--check", "--all")
    if res.returncode:
        failed(env, "export_dashboard.py", "--check", res)
        return False
    line = next((ln for ln in lines_of(res) if ln.startswith(DASHBOARD_PAGE)), "")
    if not line:
        return True
    what = line.removeprefix("check: ").split(" -> ")[0]
    fix = 'refresh both pages (RULES/run.md, "Dashboard")'
    print(f"FAILED pages: {what} -> {fix}")
    note_problem(env, "pages", what, fix, key="pages")  # pages.py render clears it
    return False


TAB_LEDGER = "tabs.jsonl"  # beside the tracker; hooks/tab_ledger.py writes it (0.116.0)
TAB_TOOLS = ("navigate", "tabs_create_mcp", "tabs_close_mcp")  # 0.119.1: create
NOT_HELD = ("draft", "send", "message")  # task items whose link is a page for the person to open, never a held tab
LEFT_OPEN = "check: tab left open: {tab} {url} -> close it (tabs_close_mcp), or hold it (run.py held ... link=)"


def page_key(url):
    """(host, path, fragment) of a web address: www. aside, the host in lower case (urllib's), a last "/" and the
    query aside; None for another address. Example: "https://www.Acme.example/jobs/7/?x=1#top" -> ("acme.example",
    "/jobs/7", "top")."""
    try:
        parts = urllib.parse.urlsplit(str(url or "").strip())
        host = parts.hostname or ""
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    return host.removeprefix("www."), parts.path.rstrip("/"), parts.fragment


def same_page(tab, link):
    """A tab's page is a held item's: one host, one path or one under the other, the same fragment when both have
    one. Example: the tab .../jobs/7 and the link .../jobs/7/apply: True; Gmail's #spam and a draft's #drafts:
    False."""
    a, b = page_key(tab), page_key(link)
    if not a or not b or a[0] != b[0] or (a[2] and b[2] and a[2] != b[2]):
        return False
    return a[1] == b[1] or bool(a[1] and b[1]) and (a[1].startswith(b[1] + "/") or b[1].startswith(a[1] + "/"))


def ledger_tabs(env):
    """({tab id: its last row, with "page": the last web address it was navigated to}, the lines that cannot be read)
    from tabs.jsonl beside the tracker; no file: ({}, 0). A row of another shape is one that cannot be read."""
    path = os.path.join(jobstore.records_dir(env), TAB_LEDGER)
    if not os.path.exists(path):
        return {}, 0
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        text = fh.read()
    tabs, bad = {}, 0
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            bad += line.strip() != ""
            continue
        if not isinstance(row, dict) or row.get("tool") not in TAB_TOOLS or not str(row.get("tab") or "").strip():
            bad += 1
            continue
        tab = str(row["tab"]).strip()
        page = tabs.get(tab, {}).get("page", "")
        if row["tool"] == "navigate" and page_key(row.get("url")):
            page = str(row["url"])
        tabs[tab] = dict(row, tab=tab, page=page)
    return tabs, bad


def held_links(env):
    """The links a held tab may be on: each open to-do's of a live job, each open task item's of the Questions page
    but a draft's, a send's or a message's (NOT_HELD: pages for the person to open)."""
    links = [t.get("link") for job in jobstore.open(env).jobs("live") for t in job.get("todo") or []
             if isinstance(t, dict)]
    data = recordlib.load_or_exit(env, "questions", {"questions": {}})[0]
    items = data.get("questions") if isinstance(data.get("questions"), dict) else {}
    links += [q.get("link") for q in items.values()
              if isinstance(q, dict) and q.get("status") == "open" and q.get("task") not in NOT_HELD]
    return [link for link in links if page_key(link)]


def tab_scope(given=""):
    """The sessions run.py tabs looks at: the id given; all: every session (()); none given, the calling session's
    transcript and app ids, or every session when neither is set."""
    if given == "all":
        return ()
    if given:
        return (given,)
    return tuple(i for i in (os.environ.get("CLAUDE_CODE_SESSION_ID", ""),
                             os.environ.get("CLAUDE_CODE_HOST_SESSION_ID", "")) if i)


def tab_lines(env, scope=()):
    """(the lines, the count line) of run.py tabs: each tab of the scope's sessions (every one's: an empty scope)
    whose last row is no close and whose page is no held link's (same_page) is a LEFT_OPEN line. The records are
    read only when a tab is open; a fault there is one line, no tab named."""
    try:
        tabs, bad = ledger_tabs(env)
    except OSError as fault:
        return [f"tabs: {TAB_LEDGER} not readable ({type(fault).__name__}): not checked -> close each tab whose "
                "work is done (tabs_context_mcp lists them)"], ""
    mine = [r for r in tabs.values() if not scope or r.get("session") in scope or r.get("host") in scope]
    left = sorted((r for r in mine if r["tool"] != "tabs_close_mcp"), key=lambda r: str(r.get("at") or ""))
    lines = [f"{TAB_LEDGER}: {bad} unreadable lines left out"] if bad else []
    held = 0
    if left:
        try:
            links = held_links(env)
        except (OSError, ValueError, SystemExit) as fault:
            said = fault.code if isinstance(fault, SystemExit) else type(fault).__name__
            return lines + [hide(env, f"tabs: {len(left)} open, not checked against the to-dos ({said}) -> "
                                      "run.py tabs again once the records read")], ""
        for row in left:
            if any(same_page(row["page"], link) for link in links):
                held += 1
            else:
                url = " ".join(str(row["page"] or row.get("url") or "(no address)").split())[:160]
                lines.append(LEFT_OPEN.format(tab=row["tab"], url=url))
    return lines, f"tabs: {len(left) - held} left open, {held} held, {len(mine) - len(left)} closed"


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
    # A second finish of this session's run (its end row the log's last run row): the full checks are read again.
    again = not began and bool(last) and last.get("session") == sid \
        and last.get("result") in ("ok", "failed", "stopped")
    if not held:  # before the end row: the run is still open; the cause as lock() saw it
        why = "another coordinator took the lock" if NOW["lock"] == "refused" else "sessions.py lock failed"
        note_problem(env, "run", f"lock not held: {why}; no hand-off written",
                     "ask that coordinator to write its hand-off (records.py state --write) and stop"
                     if NOW["lock"] == "refused" else "run sessions.py lock alone and fix what it says")
    # Before the end row, which itself changes the page's run line. A run with no start, or a lock another coordinator
    # holds, is not this session's to judge.
    shown = pages_current(env) if held and began else True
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
        try:  # 0.89.0: the fit check's stages, from their rows in the usage log
            said = cascade.run_line(env, began)
        except (OSError, ValueError) as fault:
            said = unreadable(fault)
        if said:
            print(said)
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
    if began or again:
        NOW["force"] = True  # after the end row (and, called again, after the second): still this run's problems
        first_step_checks(env)  # 0.88.0: a first step's full check still open is a problem of this run
    try:  # 0.116.0: this session's tabs left open (run.py tabs), never a stop of the end
        for line in tab_lines(env, tuple(i for i in (sid, os.environ.get("CLAUDE_CODE_SESSION_ID", "")) if i))[0]:
            print(no_pay(line))
    except (OSError, ValueError, SystemExit) as fault:
        print(f"tabs: not checked ({type(fault).__name__}) -> run.py tabs, then close each tab it names")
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
    return 0 if held and shown else 1


HELD_KEYS = ("why", "job", "employer", "question", "options", "link", "task")
# A held action that is the person's to do (0.88.0); 0.94.0: draft and send are the Mail session's, never held.
TASK_KINDS = tuple(k for k in recordlib.vocabulary("questions", "task") if k not in ("draft", "send"))
ASK_OPTIONS = "yes:Yes, do it|no:No, leave it"  # a held action asked on the Questions page, when no options are given


def own_todos(env, job_id):
    """The texts of a job's to-dos, read only (no lock): an add that is there already is not written twice. A read
    that fails is one stderr line naming the job and the fault (the add then goes on, and may be a second one)."""
    try:
        job = jobstore.open(env).job(job_id) or {}
    except (OSError, ValueError, SystemExit) as fault:
        said = fault.code if isinstance(fault, SystemExit) and isinstance(fault.code, str) else type(fault).__name__
        print(hide(env, f"run.py: the to-dos of {job_id} not read ({said}): a to-do may be added twice"),
              file=sys.stderr)
        return set()
    return {todo_text(t) for t in job.get("todo") or [] if isinstance(t, dict)}


def place(env, job, text, question="", detail="", options="", link="", task=""):
    """Where the person sees an action a run holds back (0.88.0), written by its own script: a task item (questions.py
    add task, with its link) for a step that is the person's to do; a Questions page item (questions.py add general,
    with options) for an answer of theirs, or for an action no job holds; else a Do now row, the job's to-do (track.py
    todo add: click with a link, else todo). Returns (where, fault): "Questions page: <id>" or "Do now: <id>'s
    to-do", and "" or the failed call's line. The lengths are the caller's to check (held_texts)."""
    if task:
        res = call(env, "questions.py", "add", "task", question, f"link={link}", f"kind={task}",
                   *([f"job={job}"] if job else []), f"detail={detail}")
        qid = lines_of(res)[0].split(" ")[0] if not res.returncode and lines_of(res) else ""
        return (f"Questions page: {qid}", "") if qid else ("", f"questions.py add task: {reason(env, res)}")
    if question or not job:
        argv = ["add", "general", question, *([f"job={job}"] if job else []), f"detail={detail}",
                f"options={options or ASK_OPTIONS}"]
        res = call(env, "questions.py", *argv)
        qid = lines_of(res)[0].split(" ")[0] if not res.returncode and lines_of(res) else ""
        return (f"Questions page: {qid}", "") if qid else ("", f"questions.py add general: {reason(env, res)}")
    if text in own_todos(env, job):
        return f"Do now: {job}'s to-do", ""
    # closes: left out (0.115.0): a held action's text is free, its kind's default stands: the job's next step (no
    # record shows the action done; a step is the first that shows the job moved on), or its sending or end
    res = call(env, "track.py", "todo", job, "add", "click" if link else "todo", text, "owner=person",
               *([f"link={link}"] if link else []))
    return (f"Do now: {job}'s to-do", "") if not res.returncode else ("", f"track.py todo add: {reason(env, res)}")


def held_texts(kind, what, opts):
    """(the to-do's text, the question, its detail) of a held action, or a refusal's line when one is over its cap
    (trackerlib.CAPS: to-do 120, question 200): checked before anything is written. Example: kind booking, what "send
    the slots on the booking page", why "a warned employer", employer Acme -> the to-do "Acme: send the slots on the
    booking page (booking held: a warned employer)"."""
    who = f"{opts['employer']}: " if opts.get("employer") else ""
    text = f"{who}{what} ({kind} held: {opts['why']})"
    asked = bool(opts.get("question")) or not opts.get("job") or bool(opts.get("task"))
    # A task item (task=, 0.88.0) is the action itself, done by the person on its page; a question asks for a yes.
    question = opts.get("question") or (f"{who}{what}" if opts.get("task") else
                                        f"The run held this: {who}{what}. Do it now?")
    detail = "; ".join(p for p in (f"kind: {kind}", f"employer: {opts['employer']}" if opts.get("employer") else "",
                                   f"held because {opts['why']}") if p)
    if asked and len(question) > CAPS["question"]:
        return f"the question is {len(question)} characters, the cap is {CAPS['question']}: shorten what=, or give " \
               "question="
    if not asked and len(text) > CAPS["to-do"]:
        return f"the to-do is {len(text)} characters, the cap is {CAPS['to-do']}: shorten the action or why="
    return text, (question if asked else ""), detail


def held(env, sid, kind, what, opts):
    """run.py held: one action a run holds back, of any cause (the task's text, a cost choice, a scheduled run, the
    person's word needed), put where the person sees it (place) and logged as one problem of the run, step "held",
    keyed by its kind and job or employer (twice in a run: one row, one to-do or question). Example: run.py held
    local_ab12 booking "send the interview slots on the booking page" why="a warned employer" job=J7 employer=Acme
    -> "held: booking: Do now: J7's to-do; problem logged: 3 in this run"."""
    texts = held_texts(kind, what, opts)
    if isinstance(texts, str):
        print(texts)
        return 1
    text, question, detail = texts
    where, fault = place(env, opts.get("job", ""), text, question, detail, opts.get("options", ""),
                         opts.get("link", ""), opts.get("task", ""))
    about = " ".join(p for p in (opts.get("job", ""), opts.get("employer", "")) if p)
    row = f"{kind} held ({opts['why']}): {what}" + (f" [{about}]" if about else "")
    # Keyed by the action too: two held actions of one kind on one job are two rows (the same one twice: one row).
    digest = hashlib.sha256(" ".join(what.split()).casefold().encode("utf-8")).hexdigest()[:8]
    key = f"held: {kind}: {opts.get('job') or opts.get('employer') or '-'}: {digest}"
    count = note_problem(env, "held", row, where or f"tell the person: it is in no place they see ({fault})", key)
    if fault:
        print(f"FAILED {fault}")
    print(f"held: {kind}: {where or 'not placed'}; " + (f"problem logged: {count} in this run" if count is not None
                                                        else f"no run open: no problem row -> {NO_RUN}"))
    return 0  # a place not written is the FAILED line and the row's do, as run.py's other FAILED lines (exit 0)


def prompt(path, env=None, sid=""):
    """The scheduled task's line; with its prompt file, whether that file holds it (front matter and spacing aside).
    With the run's session (0.88.0): another prompt is one problem row (step start, PROMPT_KEY) naming the write
    actions its text lacks, and the question on the Questions page (place); the plugin's line clears the row; a file
    that cannot be read is that row too (what it holds back is not known; exit 0). "Lacks" is read by the words of this
    version's line: an older line that names an action in other words is named as holding that one back."""
    if not path:
        print(PROMPT)
        return 0
    try:
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
    except (OSError, ValueError) as fault:
        print(f"prompt: {os.path.basename(path)} is not readable ({type(fault).__name__})")
        if not sid:
            return 1
        # With the run's session the run goes on (exit 0): the problem row holds it, as another prompt's does.
        note_problem(env, "start", f"the scheduled task's prompt file is not readable ({type(fault).__name__}): "
                     "what a scheduled run may do is not known", "open the task in the app (its prompt) and paste "
                     "the line run.py prompt prints", key=PROMPT_KEY)
        return 0
    body = " ".join(re.sub(r"(?s)\A\s*---\n.*?\n---\s*\n", "", text.replace("\r\n", "\n")).split())
    print("prompt: the plugin's line" if body == PROMPT else "prompt: another prompt")
    if not sid:
        return 0
    if body == PROMPT:
        note_problem(env, "start", "", key=PROMPT_KEY)
        return 0
    lacks = [short for short, words in ACTIONS if words.lower() not in body.lower()]
    what = ("the scheduled task's text is not the plugin's line; " + (
        f"it holds back: {', '.join(lacks)}" if lacks else "it adds words of its own"))
    detail = f"It lacks: {', '.join(lacks)}." if lacks else "It adds words of its own."
    question = "The scheduled run's prompt is not the plugin's line; replace it?"
    where, fault = place(env, "", "", question, detail, "yes:Yes, replace it|no:No, keep mine")
    print(f'asked: questions.py add general "{question}" detail="{detail}" options="yes:Yes, replace it|no:No, keep '
          f'mine" -> {where or "not asked (" + fault + ")"}')
    note_problem(env, "start", what, "the Questions page's answer (replace it), or paste the line run.py prompt "
                 "prints into the task", key=PROMPT_KEY)
    return 0


READ_FIX = "run records.py check and fix what it says"  # a read of the records that failed inside run.py


def clear_gone(env, step, prefix, keys):
    """Each row of this run keyed <prefix>... that is not among keys now is cleared (0.88.0, as the setup lines are):
    a step whose event is recorded, a full check done, leaves the report."""
    try:
        logged = {r["key"] for r in variants.run_problems(usage_rows(env)[1])
                  if str(r.get("key") or "").startswith(prefix)}
    except (OSError, ValueError):
        return
    for key in sorted(logged - set(keys)):
        note_problem(env, step, "", key=key)


def first_step_checks(env):
    """run.py finish (0.88.0): one problem a job whose first-step to-do of the full employer check is still open
    (trackerlib.FULL_CHECK_TODO, which track.py step add puts and sync takes out); one logged before and done since:
    cleared. A tracker that cannot be read: a FAILED line and its problem. Read only."""
    NOW["step"] = "employer check"
    try:
        jobs = jobstore.open(env).jobs()
    except (OSError, ValueError, SystemExit) as fault:
        said = fault.code if isinstance(fault, SystemExit) and isinstance(fault.code, str) else type(fault).__name__
        failed(env, "jobstore", "the records", subprocess.CompletedProcess([], 1, "", ""), hide(env, str(said)),
               READ_FIX)
        return
    keys = []
    for job in jobs:
        if any(isinstance(t, dict) and t.get("text") == FULL_CHECK_TODO for t in job.get("todo") or []):
            name = str(job.get("company") or "")
            fix = (f'workflow_args.py --screen "{name}" --out <dir>, the workflow, then track.py sync <journal>' if name
                   else f"name {job.get('id')}'s employer in the records (track.py set), then its full employer check")
            keys.append(f"full check: {job.get('id')}")
            note_problem(env, "employer check", f"{job.get('id')} {name or '(no employer named)'}: a first hiring "
                         "step with no full employer check", fix, key=keys[-1])
    clear_gone(env, "employer check", "full check: ", keys)


def calendar_checks(env, sid):
    """run.py checks (0.88.0), CALENDAR=auto: each step with a confirmed date and time from today on and no calendar
    event recorded (records.no_event) is one line, one problem and a Claude to-do on its job (EVENT_TODO, once);
    track.py step ... set <n> event=<id> takes the to-do out."""
    NOW["step"] = "calendar"  # no step row of its own: its lines, problems and to-dos say it all
    now = datetime.datetime.now()
    try:
        found = no_event(env, jobstore.open(env).pipeline(), now.date().isoformat(), now.strftime("%H:%M"))
    except (OSError, ValueError, SystemExit) as fault:
        said = fault.code if isinstance(fault, SystemExit) and isinstance(fault.code, str) else type(fault).__name__
        failed(env, "jobstore", "the steps", subprocess.CompletedProcess([], 1, "", ""), hide(env, str(said)),
               READ_FIX)
        return
    keys = []
    for pid, n, name, day, at in found:
        # The first run after 0.88.0 names every confirmed step: most have their event already, its id not recorded.
        fix = (f"look the step up in the calendar by its link and record its event's id (track.py step {pid} set {n} "
               "event=<event id>), else create the event")
        print(f'calendar: {pid} step {n} "{name}" {day} {at}: no calendar event recorded -> {fix}')
        keys.append(f"calendar: {pid} {n}")
        note_problem(env, "calendar", f'{pid} step {n} "{name}" {day} {at}: confirmed, no calendar event recorded',
                     fix, key=keys[-1])
        todo = EVENT_TODO.format(n=n)
        if todo not in own_todos(env, pid):
            res = call(env, "track.py", "todo", pid, "add", "todo", todo, "owner=claude", "closes=event")
            if res.returncode:
                failed(env, "track.py", f"todo {pid} add", res)
    clear_gone(env, "calendar", "calendar: ", keys)


def limit(env, sid, used, let=False):
    """run.py limit: 0 when a large step may start, 1 when only interview preparation goes on. used: the week's share
    of the plan in percent, None when not known; let: the person lets this run go on past PREP_ONLY_FROM."""
    from_ = choices.value(env, "PREP_ONLY_FROM")[0]
    if from_ == "off":
        print("go on: no weekly reserve (PREP_ONLY_FROM=off)")
        return 0
    if used is None:
        print("go on: the week's use is not known")
        return 0
    if used < int(from_):
        print(f"go on: {used:g}% of the week used, below {from_}% (PREP_ONLY_FROM)")
        return 0
    NOW["step"] = LET
    try:
        rows = usage_rows(env)[1]
    except OSError as fault:
        print(unreadable(fault))
        rows = []
    run = variants.open_run(rows)
    given = run is not None and any(r.get("step") == LET and r.get("result") == "ok"
                                    for r in rows[next(n for n, r in enumerate(rows) if r is run):])
    if let or given:
        if run is not None and not given:
            logged(env, sid, LET, "ok", f"the person lets this run go on past {from_}%")
            note_problem(env, LET, "", key=LET)
        print(f"go on: {used:g}% of the week used; the person lets this run go on"
              + ("" if run is not None else " (no run open: this call only)"))
        return 0
    what = f"{used:g}% of the week used, {from_}% or more (PREP_ONLY_FROM)"
    print(f"interview preparation only: {what}: no search, screening, applying or tuning; mail, hiring steps and "
          "records go on")
    if run is not None:
        note_problem(env, LET, f"{what}: search, screening, applying and tuning stopped",
                     "say go on for this run, or choices.py set PREP_ONLY_FROM=<percent>|off", key=LET)
    return 1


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
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a passed-on line may name a site as "Workday · Acme"
    if args[:1] == ["prompt"] and (len(args) == 1 or len(args) == 2 and not args[1].startswith("-")):
        sys.exit(prompt(args[1] if len(args) == 2 else ""))
    if args[:1] == ["prompt"] and len(args) == 4 and args[2] == "--session" and args[3] \
            and not args[3].startswith("-") and not args[1].startswith("-"):
        sys.exit(prompt(args[1], jsenv.load(env_arg, __file__), args[3]))
    if args[:1] == ["held"] and len(args) >= 5 and args[1] and not args[1].startswith("-") \
            and variants.step_word(args[2]) == args[2] and args[3].strip():
        opts = dict(a.split("=", 1) for a in args[4:] if "=" in a)
        if len(opts) != len(args) - 4 or set(opts) - set(HELD_KEYS) or not opts.get("why", "").strip() \
                or any(not v.strip() for v in opts.values()) \
                or ("options" in opts and "job" in opts and "question" not in opts) \
                or ("task" in opts and (opts["task"].strip() not in TASK_KINDS or "options" in opts
                                        or not re.match(r"https?://\S+$", opts.get("link", "").strip()))):
            sys.exit(cli.usage(__doc__, __file__))
        sys.exit(held(jsenv.load(env_arg, __file__), args[1], args[2], args[3].strip(),
                      {k: v.strip() for k, v in opts.items()}))
    if args[:1] == ["problem"] and len(args) in (4, 5) and args[1] and not args[1].startswith("-") \
            and variants.step_word(args[2]) == args[2] and args[3].strip() \
            and (len(args) == 4 or args[4].startswith("do=")):
        env = jsenv.load(env_arg, __file__)
        try:
            count = variants.log_problem(env, args[2], args[3], args[4][3:] if len(args) == 5 else "", by=args[1])
        except OSError as fault:
            sys.exit(f"FAILED usage log: not written ({type(fault).__name__}): nothing logged")
        if count is None:
            sys.exit(variants.dead_run(usage_rows(env)[1]) or f"no run open: nothing logged -> {NO_RUN}")
        print(f"problem logged: {count} in this run")
        begun = variants.open_run(usage_rows(env)[1])
        if begun and begun.get("session") and begun["session"] != args[1]:
            print(f"the open run is {begun['session']}'s, not {args[1]}'s: logged in it all the same, by {args[1]}")
        sys.exit(0)
    if args[:1] == ["wake"] and len(args) in (4, 5) and all(a and not a.startswith("-") for a in args[1:3]) \
            and args[3] in ("delivered", "refused") and args[1] != args[2] \
            and not (args[2] == "none" and args[3] == "delivered"):
        sys.exit(wake(jsenv.load(env_arg, __file__), args[1], args[2], args[3], args[4] if len(args) == 5 else ""))
    if args[:1] == ["limit"] and len(args) in (3, 4) and args[1] and not args[1].startswith("-") \
            and (args[2] == "none" or PERCENT.fullmatch(args[2])) and args[3:] in ([], ["go-on"]):
        used = None if args[2] == "none" else float(PERCENT.fullmatch(args[2])[1].replace(",", "."))
        sys.exit(limit(jsenv.load(env_arg, __file__), args[1], used, len(args) == 4))
    if args[:1] == ["tabs"] and len(args) <= 2 and all(a and not a.startswith("-") for a in args[1:]):
        lines, count = tab_lines(jsenv.load(env_arg, __file__), tab_scope(args[1] if len(args) == 2 else ""))
        for line in lines + [count] * bool(count):
            print(no_pay(line))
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
