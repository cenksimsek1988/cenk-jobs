"""The run's script steps in four commands, each called with the coordinator's own session id. start, checks and
finish take or refresh that session's lock (sessions.py lock); turn only reads and takes none. Each runs the
plugin's scripts as they are, as subprocesses on the same env file, and prints only the lines that need action. It
writes no record itself: every write is the called script's.

python -I run.py start <session id> by-hand|scheduled
    a run's start. First the usage log, before any lock: a run started under 6 hours ago with no end row is one
    line, exit 2, nothing locked and nothing logged ("a run started 2026-11-29 15:02 has no end row (under 6 hours
    ago): no new run started"); a log that cannot be read (a line that is no JSON) is "FAILED usage log: not
    readable (JSONDecodeError): no run started", exit 1. Then the lock, variants.py current, usage.py log run
    started "<by hand|scheduled>" [variant=<name>], choices.py show, statusline.py read, and one line: "run
    started 19:02 (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant
    default". apply: APPLY, and for auto APPLY_FITS ("high fits", or "high and normal fits") and "sent alone"
    ("sent after your yes" when ASK_FIRST holds send). A part no script gives is left out (no status line file:
    no "plan used"). An open run of 6 hours or more is logged "run stopped" first, and the line ends with "; the
    run of 2026-11-28 19:02 had no end row: logged stopped".
python -I run.py checks <session id>
    the run's three checks, each logged as a step (shared list, needs, setup check):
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
    with no count line: the WARN and FAIL lines it printed, then "FAILED check_setup.py setup check: ...".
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
    layout only, 0.78.0: its first line when it moved a job, "archive: 7 job(s) moved ..."; on the old layout no
    call and no line), records.py state --write, sessions.py unlock, usage.py due. "run finished 21:40 (ok)";
    "tokens: <the run's line of the token report>"; "counted: <a line of variants.py count>" per run counted; last "hand-off written; lock freed; usage report:
    ask|due|not due". A run with no start row has no token line: "run finished 21:40 (ok); no start row: no token
    line". The lock is another coordinator's by now: its refusal first, then the end row, the token line and the
    count as ever (the usage log is this run's), but no hand-off and no unlock: last "lock not held: no hand-off
    written; usage report: <word>", exit 1.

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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost  # noqa: E402  (the coordinator's transcript: its finder and its verdict)
import jobstore  # noqa: E402  (layout_of: the archive runs on the new layout only)
import jsenv  # noqa: E402
import token_report as tr  # noqa: E402
from export_dashboard import EVERY_CALL, RUN_HOURS  # noqa: E402  (a start this old with no end row did not finish)
from records import run_script, said  # noqa: E402
from trackerlib import no_pay  # noqa: E402
from variants import usage_rows  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

HOW = {"by-hand": "by hand", "scheduled": "scheduled"}  # the word given: the note of the "run started" row
RESULTS = ("ok", "failed", "stopped")
WORDS = {"start": 3, "checks": 2, "turn": 2, "finish": 3}  # a command: how many words its call holds
CALLS = 10  # requests at each end of a transcript that give a call's cost
LIMIT, LONG_LIMIT = 300, 600  # seconds a called script may take
LONG = ("token_report.py", "export_dashboard.py")  # they read every transcript, or every record
TIMED_OUT = 124  # the exit code that stands for a call ended at its limit
CHOICE = re.compile(r"([A-Z_]+)=(\S*)")
COUNT = re.compile(r"check: \d+ mismatches \((\d+) new, (\d+) unchanged\)")
PAGE = "check: the page is behind the records: "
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


def hide(env, text):
    """A failed script's own words without the two folders that name the person's account: this main folder's
    transcripts folder (its name holds the main folder's path) and the home folder, in any spelling of their
    separators. Example: "no such file: C:\\Users\\jane\\jobs\\x.json" reads "no such file: ~\\jobs\\x.json"."""
    for folder, word in ((tr.projects_dir(env), "<transcripts>"), (os.path.expanduser("~"), "~")):
        parts = [re.escape(part) for part in re.split(r"[\\/]+", folder) if part]
        if len(parts) > 1:  # never a bare drive, nor "/"
            lead = r"[\\/]+" if folder[:1] in ("\\", "/") else ""
            # The whole folder name only: "C:\Users\jane" is not the start of "C:\Users\janet".
            text = re.sub("(?i)" + lead + r"[\\/]+".join(parts) + r"(?![\w-])", lambda found: word, text)
    return text


def reason(env, res):
    """Why a call failed, in one line (records.said: its first error line, or a traceback's last), with the
    account's folders hidden before the line is cut."""
    return said(subprocess.CompletedProcess(res.args, res.returncode, hide(env, res.stdout or ""),
                                            hide(env, res.stderr or "")))


def failed(env, script, step, res, why=""):
    print(f"FAILED {script} {step}: {why or reason(env, res)}")


def lock(env, sid):
    """The session's lock, taken or refreshed: True, and a stale lock taken over is named. Refused (another
    coordinator's beat is fresh): its line, False."""
    res = call(env, "sessions.py", "lock", sid)
    notes = [ln for ln in lines_of(res) if ln != f"lock: {sid}"]
    if res.returncode and not notes:
        notes = [f"FAILED sessions.py lock: {reason(env, res)}"]
    for ln in notes:
        print(no_pay(ln))
    return not res.returncode


def logged(env, sid, step, result, note="", *more):
    """One row of the usage log with this session's id, by usage.py log; a failure is named. True when written."""
    res = call(env, "usage.py", "log", step, result, note, *more, f"session={sid}")
    if res.returncode:
        failed(env, "usage.py", f"log {step}", res)
    return not res.returncode


def last_run(env):
    """The usage log's last "run" row, or None. A log that cannot be read (a line that is no JSON) raises
    ValueError or OSError: unreadable() names it, and each command says what it does then."""
    rows = usage_rows(env, strict=True)[1]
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


def start(env, sid, how):
    # The usage log first, before any lock: a run that is still going, or a log nobody can read, starts nothing.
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
    closed = left_open and logged(env, sid, "run", "stopped", "no end row: closed by the next start")
    res = call(env, "variants.py", "current")
    variant = "" if res.returncode else (res.stdout or "").strip()
    if res.returncode:
        failed(env, "variants.py", "current", res)
    extra = [f"variant={variant}"] if variant not in ("", "default") else []  # off or not set up: no variant
    if not logged(env, sid, "run", "started", HOW[how], *extra):
        return 1  # no start row: no run started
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


def checks(env, sid):
    if not lock(env, sid):
        return 1
    ran, note = shared_list(env)
    logged(env, sid, "shared list", "ok" if ran else "failed", note)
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
    res = call(env, "check_setup.py")
    out = lines_of(res)
    if out and out[-1].startswith("setup check: "):
        for ln in out:
            print(no_pay(ln))
        logged(env, sid, "setup check", "ok", out[-1][len("setup check: "):])
    else:  # ended early (a missing main folder), or failed: what it found, then that it did not finish
        for ln in out:
            if ln.startswith(("WARN", "FAIL")):
                print(no_pay(ln))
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
    except (OSError, ValueError) as problem:
        print(unreadable(problem))
        last = None
    began = str(last.get("time") or "") if last and last.get("result") == "started" else ""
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
        out = lines_of(res)
        for n, ln in enumerate(out):
            if n or not ln.startswith("archive: 0 job(s) moved"):
                print(no_pay(ln))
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
    if tail:
        print("; ".join(tail))
    return 0 if held else 1


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    if not args or WORDS.get(args[0]) != len(args) or not args[1] or args[1].startswith("-") \
            or (args[0] == "start" and args[2] not in HOW) or (args[0] == "finish" and args[2] not in RESULTS):
        sys.exit(cli.usage(__doc__, __file__))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a passed-on line may name a site as "Workday · Acme"
    env = jsenv.load(env_arg, __file__)
    cmd, sid = args[0], args[1]
    if cmd == "start":
        sys.exit(start(env, sid, args[2]))
    if cmd == "checks":
        sys.exit(checks(env, sid))
    sys.exit(turn(env) if cmd == "turn" else finish(env, sid, args[2]))


if __name__ == "__main__":
    main()
