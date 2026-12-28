"""Export the job search as the dashboard's data: small JSON files, each fact in one file only. pages.py render
inlines them in the dashboard page (0.96.0); this script alone writes the files and the check lines.

Usage: python -I export_dashboard.py <out dir> [--env <job-search.env>]   write the files and the check lines
       python -I export_dashboard.py --check [--all]                       only the check lines, and of those the ones
                                                                           new since the last --check of the same
                                                                           day; --all: every line, and nothing is
                                                                           written
Every run ends with one "check:" line per mismatch between the records and the page, then "check: <n> mismatches";
the exit code stays 0. Example: "check: to-do on an ended job: J3 (rejected 2026-11-10), 2 to-do(s) -> track.py
todo J3 done all".
--check prints a line only when it is new since its last call of the same day: the lines of that call are kept in
dashboard-checks.json beside the tracker (the one file --check writes: no record, no page), and it ends with
"check: <n> mismatches (<k> new, <m> unchanged)". The first --check of a day prints every line: lines kept on
another day count for nothing, so a fault nobody fixed is named again each day. Printed at every call: each line
that names a page (behind the records, or not the plugin's template), which asks for a refresh each time, and the
"connectors not checked" line (RULES/run.md, the setup check). A calendar line stays kept while a call passes no
--calendar. A line that went and came back is new. --check --all and the export print every line and keep none.
The kept lines that cannot be written: "check: the seen lines were not kept: <the error's name>" before the count
line, and the exit code stays 0. Example: a second --check on the same records, the same day, prints only "check: 9
mismatches (0 new, 9 unchanged)".
The lines: with no APPLICATIONS_DIR/index.json, or one that cannot be read, and a job, one line and no folder links
(0.98.0: no folder's overview.md is read; "the folders' index.json is missing: no folder links on the page ->
build_app_folders.py", or "is not readable (JSONDecodeError)"); with the index, one count of the jobs changed since
the last build of the folders (not in the index, its folder gone or in another stage), the folders the index does
not name ("folders not in the index: 2 (not on the page): <8 names at most> -> ..."); a records' view that failed
("the records' view failed (<the script's own line, else the fault's kind>): no applications or steps on the page");
a to-do on an ended job, set before its job was sent, without "since", or naming a session the record does not hold;
a to-do's past due date; a job whose site is signed in and that nobody started; a found or pending job with no
owner; a job waiting on a sign-in with no row; sign-ins not checked for days; a session that is over, or whose title
differs from its state (0.98.0: only jobs= links a session to jobs, never its title); a sessions record not synced
for a day; an excluded employer without a source; two login rows for one site (merged into one row on the page); a
reminder that is not a date, or on an ended job; Moving forward with nothing for 7 days; and the records' own
faults, from records.py check ("check: <id>: ..."; shape, sent, waits, links, dupes, steps, employer).
--check also says when the dashboard page is behind the
records (pages.py behind, against pages.json beside the tracker), and when the Questions page is (questions.py build
--check, and a render not published), so one check covers both pages.
--calendar <file> (with either form): the Google Calendar list_events answer for today to 60 days ahead, saved as
it came: JSON, however it wraps the events (a list, or an object that holds the first list of objects with
"start", at any depth, also as JSON text inside a tool result), or one line an event:
id<TAB>summary<TAB>start<TAB>colorId<TAB>tag (start: a date, or a time with its zone; tag: the event's
"[job-search: <id> ...]" or the job id alone; colorId and tag may be empty). Example line:
"e1<TAB>Acme interview<TAB>2026-12-01T10:00:00+01:00<TAB>3<TAB>J1".
It adds "calendar:" lines: a job-search event of a job that ended, a coming PIPELINE step with no event of its
job on its date, or one at another time, and an event that names no job. 0.96.0: an event belongs to a job only by
its tag or by its id recorded on a step (track.py step set event=), never by a company in its title. Example:
"calendar: 2026-11-19 "Job search · Acme: reply due" is for J3 Acme, which ended (rejected 2026-11-16) -> after
the person's yes, delete the event".
0.96.0: the page's template is part of the page, so a plugin update that changes it makes the page behind too.
Writes, in <out dir>:
  index.json         the root: one row per headline count (stages, actions by kind, logins needing action) and the
                     export time. The page's tiles read only this, so it opens fast. 0.82.0: the run line names the
                     last run's problems ("finished, 5 problems"), and each is a row, group "problem" ("problem:1",
                     its label "<step>: <what> -> <do>", and 0.86.0 its parts step, what and do: "" for no do);
                     inside a run the check lines are one problem a kind (0.88.0: "check lines: no owner 6", fix
                     "export_dashboard.py --check --all"), and the kinds the last run logged with the same text one
                     row ("check lines: 2 standing kinds: no owner 6; records 1"); --check logs none.
  applications.json  one row per application, keyed by the tracker's job id: company, role, stage, applied, where,
                     CV, folder, reminder (a date, running jobs only), again ("re-application of <id>"), ended. With
                     APPLICATIONS_DIR/index.json (build_app_folders.py writes it): every job the build gives a
                     folder, from TRACKER and PIPELINE (appview.py: the overview's own lines, made from the records),
                     its folder from the index ("" for a job added since the build). Without the index the same
                     rows, with no folder (0.98.0: no overview.md is read).
  steps.json         one row per hiring step: its job id (app), name, kind (0.96.0), date, due, details and state
                     (upcoming, proposed: offered or with no date yet, done, past, cancelled, not held: a past step
                     that never took place, ended: a step left open on a job that is over) - no company or role, which
                     the page takes from applications.json by the id. Every step comes from PIPELINE (0.98.0). The page
                     turns upcoming into past after its day. also: the applications that share the process (PIPELINE
                     "same_as"). A wait on the employer (a "waiting" to-do) is on the job's last done step (awaits,
                     since), else a row of its own (state waiting).
  actions.json       one row per thing the person can do now: kind click (sign in, open a page), info (an open
                     question on the Questions page, from QUESTIONS; a task item there, 0.88.0, is a click, task or
                     todo row with its own link), todo (anything else a job waits on the person
                     for, from its note), task (a test, online tasks, an AI interview, a deadline), urgent (a step only the
                     person can do that expires: an emailed code, a filled form's CAPTCHA, a task due within 24
                     hours; first in the list), working (Claude or a
                     session with the person is on it: wait), late (a due date that passed: the person says whether
                     it was done) or queued (Claude's next: a signed-in site's jobs, one row per site with their ids
                     in apps); found or pending jobs nobody owns are one queued row (queued:noowner, 0.97.0: Claude's
                     to take, never the person's); each points at a job id (app) and/or a login id (login) instead of repeating them. A
                     "waiting" to-do is never here. An ended job's to-dos are not listed: none for a job ended by
                     its tracker status, and for one ended in PIPELINE only those set on or after that date.
                     Order: urgent, working, rows with a date (the earliest first), rows without one (the older
                     "since" first), queued.
  logins.json        one row per connector and job site (from LOGINS): status, when checked, how to fix it, and
                     how many jobs wait on it; stale "yes" for a connected or signed-in row last checked before the
                     last run started (no run recorded: more than LOGIN_CHECK_DAYS days ago). The site of an excluded employer is left out, whatever its last state: it needs no
                     sign-in.
  excluded.json      the person's one list of excluded employers (employerlib.excluded_list): employer, Excluded or
                     Withdrawn, by what (their decision or their rules), why (the category), the finding in words,
                     its source, since when, and the jobs it stopped.
  sessions.json      one row per session in SESSIONS (sessions.py; this script cannot call the app, so it only
                     reads that record): rank (1.. in the order to answer them, 0 when it does not wait on the
                     person), state (you, ready, done), title without its state prefix, what it waits on, its job
                     ids (apps), date, since, and why it stands there. Empty without a record.
Sessions in actions.json: a session that waits on the person is one row of kind session ("Answer first"), right
after the urgent rows, in rank order; one that works alone is one working row. A to-do that names a session
("session": <id>) is on that row, not a row of its own, unless it is urgent or late. Other rows of a session's jobs
come in the session order before age. A job in a session is never queued.
The calendar is not one of these files: pages.py render adds the run's snapshot of its job-search events (0.96.0).
Sources: TRACKER, PIPELINE, LOGINS, SESSIONS and the folders' index (the folders themselves without one). Pay
figures and street addresses never go into these files, since anyone who can open the dashboard can read them.
"""
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appview as av  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import loginlib  # noqa: E402
import recordlib  # noqa: E402
import records  # noqa: E402
import sessions as sl  # noqa: E402
from reposts import repeat_pairs  # noqa: E402
from trackerlib import (BOARD_NAME, ENDED_STAGE, ENDED_STATUS, ISO_DATE, employer_link, ended,  # noqa: E402
                        is_ready, login_of, no_pay, pipeline_entry, step_closed, step_done, waits_on_person)
from trackerlib import WAITING_STAGE, answered, made_by_sync, site_key  # noqa: E402
from trackerlib import open_needs  # noqa: E402  (0.103.0: without the optional consents)
from trackerlib import TASK_STEPS  # noqa: E402  (0.96.0: a step's kind, a field)
from trackerlib import SIGN_IN_TASKS, ends_at, ends_kind, ends_text, sign_in_todo  # noqa: E402  (0.89.0: the end)
from trackerlib import CLOSES_ON, closes_of, event_step, moves_of, process_owner  # noqa: E402  (0.115.0: closes)
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

# "Closed": the position closed or was filled (not a rejection); "Declined": the person said no. "No answer" (0.86.0):
# sent, never answered, its last word over 2 weeks old (trackerlib.no_answer; the stage no-answer in the records).
STAGES = {"approved": "Moving forward", "pending": "Waiting for reply", "no-answer": "No answer",
          "rejected": "Rejected", "closed": "Closed", "declined": "Declined", "not-applied": "Not sent"}
# A process with no next step (0.128.0): the page's own split of Moving forward, never a stage in the records.
HELD = "Waiting after a step"
FIELD = re.compile(r"^- \*\*(.+?):\*\*\s*(.*)$")
STEP = re.compile(r"^\d+\.\s+\*\*(.+?)\*\*\s*-\s*(.+)$")
# A markdown link; a target in <...> may hold spaces and parentheses (step folders such as "01 ... (45 min)").
LINK = re.compile(r"\[([^\]]*)\]\((?:<[^>]*>|[^)]*)\)")
OK_LOGIN = ("connected", "signed-in")
# An excluded employer (by the person's rules) needs no sign-in, so it is never in Do now.
NO_ACTION = OK_LOGIN + ("excluded",)
LOGIN_CHECK_DAYS = 3  # a sign-in older than this is a check line; with no run recorded it also reads "not checked since"
IDLE_DAYS = 7  # Moving forward with nothing done, coming or awaited for this long is a check line
from variants import RUN_HOURS  # noqa: E402  (a run started this long ago with no end row did not finish)
# Do now's kinds, in their order: (group, rank in the group). Urgent (it expires), the sessions to answer, working
# (the person waits), everything else by deadline and age, then Claude's own queue. Every kind is counted.
KINDS = {"urgent": (0, 0), "session": (1, 0), "working": (2, 0), "late": (3, 0), "task": (3, 1), "click": (3, 2),
         "todo": (3, 3), "info": (3, 4), "queued": (4, 0)}
# A Questions page task item's row kind (0.88.0, questions.py TASK_KINDS): a sign-in or sign-up is a click, an AI
# interview or a test a task, a message or another one a to-do.
TASK_ROW = {"sign-in": "click", "sign-up": "click", "ai-interview": "task", "test": "task", "send": "click"}
# 0.94.0: a draft task item is a mail with the coordinator, not the person's to do: no Do now row.
ENDS = (0, 1)  # a sign-in ask whose posting ends (0.89.0): its place in Do now, after Urgent's (0, 0)
JOB_TAG = re.compile(r"\[job-search:\s*([^\s\]]+)")
FOLDER_IDS = 8  # a folders-not-in-the-index line names this many and counts the rest
# With the page lines, the lines --check prints at every call: the setup check's step reads this one each run.
EVERY_CALL = ("connectors not checked",)


def open_job(status):
    # Jobs that wait on the person (account-needed, needs-person, needs-captcha, an older "needs-<name>"), or are
    # ready to send.
    return is_ready(status) or waits_on_person(status)


def plain(text):
    return re.sub(r"\s+", " ", LINK.sub(r"\1", text or "")).strip()


def short(text, n=220):
    text = no_pay(plain(text))
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


kind_by_due = sl.kind_by_due  # one rule for Do now and the session order (sessions.facts)


def open_questions(path):
    """The Questions page's open questions from QUESTIONS ({} when the file is missing or unreadable)."""
    if not os.path.exists(path):
        return {}
    try:
        data = recordlib.read_json(path)  # a read during a write waits for it (0.90.0)
    except FileNotFoundError:
        return {}
    except OSError as e:  # Busy: another session held its lock for the whole wait (0.90.0); no access
        print(f"warning: {path} could not be read ({e.strerror or type(e).__name__}); Do now shows no questions",
              file=sys.stderr)
        return {}
    except ValueError as e:
        print(f"warning: {path} is not valid JSON ({e}); Do now shows no questions", file=sys.stderr)
        return {}
    # 0.83.0: a list or null at the top, or a question that is no object, was an AttributeError
    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, dict):
        print(f"warning: {path} holds no questions object; Do now shows no questions", file=sys.stderr)
        return {}
    return {k: q for k, q in questions.items() if isinstance(q, dict) and q.get("status") == "open"}


def employer_view(env):
    """A function: company -> (verdict, asks, warns), each finding {label, level, fact, src}, from the person's rules,
    their own checks and the shared blacklist (read once)."""
    import employerlib as el
    rule_set = el.rules(env)
    shared, own = el.blacklist(), el.checks_file(env)
    el.blacklist, el.checks_file = (lambda: shared), (lambda e: own)
    memo = {}

    def view(company):
        if company not in memo:
            # As questions.py asks (0.81.1), one rule with track.py step add's warned booking (el.findings, 0.88.0)
            memo[company] = el.findings(env, company, rule_set)
        return memo[company]
    return view


def run_rows(env):
    """The usage log's "run" rows (started, then ok|failed|stopped), oldest first, read by variants.usage_rows (0.81.1:
    a line cut while written ended the export in a traceback)."""
    import variants
    return [r for r in variants.usage_rows(env)[1] if r.get("step") == "run" and isinstance(r.get("time"), str)]


def last_run_start(env):
    """When the last run started, or None: a login state older than that was not looked at in this run."""
    starts = [r["time"] for r in run_rows(env) if r.get("result") == "started"]
    try:
        return datetime.datetime.fromisoformat(starts[-1][:19]) if starts else None
    except ValueError:
        return None


NO_MAIL = "not yet"


def mail_checked(env):
    """When the last completed mail check ended, "2026-12-15 14:05", from the searches file's mail.at (searches.py
    mail-done, 0.101.0); "" without one: none yet, or a file that cannot be read (records.py check names it). It is on
    the page, so every mail check makes the published page differ from its records."""
    try:
        mail = recordlib.load(env, "searches")[0].get("mail")
        at = mail.get("at") if isinstance(mail, dict) else ""
        return datetime.datetime.fromisoformat(at).strftime("%Y-%m-%d %H:%M") if isinstance(at, str) and at else ""
    except (OSError, ValueError):
        return ""


def run_line(env, now=None):
    """Whether a run is going, from the usage log's "run" rows, and the next one. The latest row decides: an end is
    paired only with the start right before it (an end with none reads "no start recorded"; an end on another day
    keeps its date), and a start with no end row for more than RUN_HOURS hours reads "no end recorded", never
    "still running". The page is read after the run too, so the line says when it was true. Example: started 16 Nov 22:25, ok 22:57, then an "ok" on 18 Nov 01:34 alone: "Last run ended
    2026-11-18 01:34: finished; no start recorded"."""
    rows = run_rows(env)
    # The last run's problems (0.82.0): their count after its state. Example: "finished, 5 problems".
    count = len(run_problems(env))
    more = f", {count} problem{'s' if count != 1 else ''}" if count else ""
    # SEARCH_DAYS is what /cenk-jobs:schedule wrote from the task's real schedule: this script cannot read the task.
    days = (env.get("SEARCH_DAYS") or "weekdays").strip()
    if days.lower() == "none":
        nxt = "No run scheduled."
    else:
        nxt = f"Next: {'every day' if days.lower() == 'daily' else days} at {env.get('SEARCH_TIME') or '19:00'}."
    when = lambda r: r["time"][:16].replace("T", " ")
    rows = sorted(rows, key=lambda r: r.get("time", ""))
    if not rows:
        return "No run recorded yet. " + nxt
    last = rows[-1]
    if last.get("result") != "started":
        # The latest row ends a run: its own start is the latest start with no other end between them.
        before = rows[:-1]
        start = before[-1] if before and before[-1].get("result") == "started" else None
        word = "finished" if last.get("result") == "ok" else (last.get("result") or "ended")
        if start is None:
            return f"Last run ended {when(last)}: {word}; no start recorded. " + nxt  # no count: it is another run's
        end = last["time"][11:16] if last["time"][:10] == start["time"][:10] else when(last)
        return f"Last run {when(start)} to {end}: {word}{more}. " + nxt
    try:
        began = datetime.datetime.fromisoformat(last["time"][:19])
    except ValueError:
        began = None
    if began and now and now - began > datetime.timedelta(hours=RUN_HOURS):
        return f"Last run started {when(last)}: no end recorded{more}. " + nxt
    return f"Run started {when(last)}, still running when this page was made{more}. " + nxt


def run_problems(env):
    """The last run's problems (variants.run_problems), oldest first."""
    import variants
    return variants.run_problems(variants.usage_rows(env)[1])


JOB_ID = re.compile(r"[A-Z][0-9A-Za-z]*\d[0-9A-Za-z]*")  # a job id: J3, P1a2b3c4d (a records.py line "J3: ...")
LEAD = re.compile(r"\d+(?= |$)")  # "folders not in the index: 15 (...)": a count, never a date


CHECK_FIX = "export_dashboard.py --check --all: each line with its fix"
CHECK_STANDING = "check standing"  # the key of the one row of the standing kinds (0.88.0)


def log_checks(env, lines, calendar=True):
    """The export's check lines as problems of the open run (0.88.0, variants.log_lines): one row a kind ("check
    lines: no owner 6", keyed "check: no owner"), each with the fix CHECK_FIX; a kind the last run logged with the
    same text is standing, all of them one row ("check lines: 2 standing kinds: no owner 6; records 1"); a kind gone
    since an earlier export of this run is cleared. calendar False: this export read no calendar, so the run's
    calendar kind stays as it is (0.101.0: a render without --calendar cleared it). A row that cannot be logged: one
    stderr line (variants.note)."""
    import variants
    kinds = sorted(kinds_of(lines).items(), key=lambda kv: (-kv[1], kv[0]))
    parts = [(f"check: {k}", f"check lines: {k} {n}", CHECK_FIX) for k, n in kinds]
    held = "" if calendar else calendar_kept(env)
    if held and "check: calendar" not in [key for key, _, _ in parts]:
        parts.append(("check: calendar", held, CHECK_FIX))
    variants.log_lines(env, "dashboard", parts, CHECK_STANDING, lambda stand: f"check lines: {len(stand)} standing "
                       "kinds: " + "; ".join(text[len("check lines: "):] for _, text in stand), CHECK_FIX)
    try:
        earlier = {r["key"] for r in variants.run_problems(variants.usage_rows(env)[1])
                   if str(r.get("key") or "").startswith("check: ")}
    except (OSError, ValueError) as fault:
        earlier = set()
        print(f"check kinds of this run not read ({type(fault).__name__}): a kind gone stays logged", file=sys.stderr)
    for key in sorted(earlier - {key for key, _, _ in parts}) + ["check lines"]:  # and the one row before 0.88.0
        variants.note(env, "dashboard", "", key=key)


def calendar_kept(env):
    """The text of the open run's calendar check lines, from its own row or the standing one, or ""."""
    import variants
    try:
        rows = variants.run_problems(variants.usage_rows(env)[1])
    except (OSError, ValueError):
        return ""  # log_checks says it on stderr
    for row in reversed(rows):
        text = row.get("what") if row.get("key") == "check: calendar" else (row.get("lines") or {}).get("check: calendar")
        if text:
            return text
    return ""


def kinds_of(lines):
    """{kind: count} of the export's check lines. A kind is a line's text before ": " ("records" for a records.py
    line "J3: ..."); a line counts the distinct job ids it names before a command or a quoted text, else its leading
    number, else once. Example: 'past due: J9 "call Acme, Beta"' counts 1."""
    kinds = {}
    for line in lines:
        head, sep, rest = line.partition(": ")
        if not sep or len(head) > 60:
            head, rest = "other", ""
        elif JOB_ID.fullmatch(head):
            head, rest = "records", ""
        part = rest.split(" -> ")[0].split(' "')[0]
        named = {w for w in re.findall(r"[\w-]+", part) if JOB_ID.fullmatch(w)}
        lead = LEAD.match(rest)
        kinds[head] = kinds.get(head, 0) + (len(named) or (int(lead.group(0)) if lead else 1))
    return kinds


def parse_lines(lines):
    """An overview's title, fields (above its first section) and step lines; lines: appview.Records.overview's,
    made from the records alone (0.98.0: no overview.md is read)."""
    out = {"title": lines[0].lstrip("# ").strip() if lines else "", "fields": {}, "steps": []}
    section = None
    for line in lines[1:]:
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        m = FIELD.match(line)
        if m and section is None:
            out["fields"][m.group(1).strip().lower()] = plain(m.group(2))
            continue
        m = STEP.match(line)
        if m and section == "hiring steps":
            # The step's links (prep, cheat-sheet, feedback) are files, not details: drop them whole.
            # A part left empty ("date , who") leaves no ", " at either end.
            out["steps"].append({"name": m.group(1).strip(),
                                 "detail": plain(LINK.sub("", m.group(2))).strip(" .,;·-")})
    return out


def own_line(env, fault):
    """The own one line of a SystemExit with a text, for a check line that quotes it: the home folder as "~" and the
    transcripts folder as "<transcripts>" (run.py's hide, as its FAILED line), pay figures as "[private]"; "" for any
    other fault (its kind is named instead). Example: "REDACT_FILE names ~\\jobs\\gone.txt, which does not exist"."""
    if isinstance(fault, SystemExit) and isinstance(fault.code, str):
        import recordlib
        return no_pay(recordlib.hide(env, fault.code))
    return ""


def records_view(env, st, index):
    """[(job id, stage folder, folder under APPLICATIONS_DIR or "", parsed overview)] from the records (st: the
    build's store, every job) and the build's index, by stage and folder: every job the build gives a folder
    (appview.Records.label), its stage from PIPELINE, its overview's head and steps made from the records, never read
    from a file. A job the index does not name (added since the last build) has no folder until the next build;
    index None (0.98.0: no index, or one that cannot be read): no job has one."""
    rec = av.Records(env, st.tracker(), st.pipeline("all"), st)
    chosen, taken = [], set()
    for company, job in st.pairs("all"):
        if not job.get("id"):
            continue  # a row with no id has no folder (0.81.1: a KeyError here); records.py check names it
        sent, label = rec.label(company, job)
        if (sent or label) and job["id"] not in taken:  # one id on two rows: the first row, as the build takes it
            taken.add(job["id"])
            stage_dir, lines = rec.overview(company, job)
            # A row's own fixed folder wins (0.87.0, the record); else the index's entry.
            rel = "" if index is None else job["folder"] if st.layout == "new" and av.valid_folder(
                job["id"], job.get("folder")) else (index.get(job["id"]) or {}).get("folder", "")
            o = parse_lines(lines)
            # Employer and title apart (the title line splits at the first " - ", and a name may hold one).
            o["company"], o["role"] = rec.names(company, job)
            chosen.append((job["id"], stage_dir, rel, o))
    stage_order = list(STAGES)
    chosen.sort(key=lambda c: (stage_order.index(c[1]), c[2] == "", c[2].rsplit("/", 1)[-1], c[0]))
    return chosen


def index_checks(root, chosen, index):
    """The index road's two folder lines, from names alone (no folder's file is opened): the jobs changed since the
    last build (not in the index, its folder gone, or in another stage than the index's folder), and the folders
    the index does not name, which are not on the page. Example: "folders not in the index: 1 (not on the page):
    pending/Acme - Engineer -> build_app_folders.py, or move them"."""
    out = []
    # A fixed folder (one part, 0.87.0) lags only when it is gone: it is in no stage folder.
    lag = sum(1 for job_id, stage_dir, rel, _ in chosen
              if not rel or not os.path.isdir(os.path.join(root, *rel.split("/")))
              or ("/" in rel and rel.split("/")[0] != stage_dir))
    if lag:
        out.append(f"{lag} jobs changed since the last build of the folders -> build_app_folders.py")
    named = {v["folder"] for v in index.values()}
    loose = [f"{s}/{n}" for s in STAGES for n in (sorted(os.listdir(os.path.join(root, s)))
                                                  if os.path.isdir(os.path.join(root, s)) else [])
             if os.path.isdir(os.path.join(root, s, n)) and f"{s}/{n}" not in named]
    if loose:
        out.append(f"folders not in the index: {len(loose)} (not on the page): {', '.join(loose[:FOLDER_IDS])}"
                   + (f", and {len(loose) - FOLDER_IDS} more" if len(loose) > FOLDER_IDS else "")
                   + " -> build_app_folders.py, or move them")
    return out


def step_rows(job_id, overview, pipeline, also, today, over=""):
    """One row per hiring step of an application, all from PIPELINE (0.98.0): the overview's step lines, made from
    the same steps, give the words, and PIPELINE each one's date, due, done, cancelled, not_held and proposed. over:
    how the job ended ("rejected"), or "": a step of an ended job that was not done is "ended", never upcoming or past
    due. A proposed step is a date offered and not confirmed yet; a step with no date at all is proposed too, never
    past. A job outside approved/ (its overview lists no step) takes its own steps from PIPELINE, so they are never
    invisible."""
    lines = overview["steps"]
    p_steps = pipeline_entry(pipeline, job_id).get("steps") or []
    own = (pipeline.get(job_id) or {}).get("steps") if isinstance(pipeline.get(job_id), dict) else None
    if not lines and own:  # its own steps only: a shared process's steps stay on the job that owns them
        lines = [{"name": str(p.get("name") or "Step"), "detail": plain(str(p.get("note") or ""))} for p in own]
    rows = []
    for i, s in enumerate(lines, 1):
        ps = p_steps[i - 1] if i <= len(p_steps) and isinstance(p_steps[i - 1], dict) else {}
        date = str(ps.get("date") or "")[:10]
        due = str(ps.get("due") or "")[:10]
        done = step_done(ps)
        last = max(date, due)
        coming = bool(last) and last >= today
        closed = step_closed(ps)  # 0.88.0: "not held", a past step that never took place, is closed as cancelled is
        state = (closed if closed in ("cancelled", "not held") else "done" if done else "ended" if over else
                 "proposed" if (ps.get("proposed") and coming) or not last else "upcoming" if coming else "past")
        rows.append({"key": f"{job_id}#{i}", "app": job_id, "n": i, "step": no_pay(s["name"]), "kind": ps.get("kind", ""),
                     "date": date,
                     "due": due, "detail": short(s["detail"], 160), "state": state, "done": done if ISO_DATE.fullmatch(done) else "", "awaits": "", "since": "",
                     "also": also})
    return rows


def checked_at(row):
    try:
        return datetime.datetime.fromisoformat((row.get("checked") or "").replace(" ", "T")[:19])
    except ValueError:
        return None


def stale_login(row, now, run_start=None):
    """A "connected" or "signed in" is what the last check found. One from before the last run started was not
    looked at in this run, so nobody knows whether it still holds; with no run recorded, one older than
    LOGIN_CHECK_DAYS days."""
    checked = checked_at(row)
    if row.get("status") not in OK_LOGIN or checked is None:
        return False
    if run_start is not None:
        return checked < run_start
    return now - checked > datetime.timedelta(days=LOGIN_CHECK_DAYS)


def session_checks(record, ranked, jobs, pipeline, today, now):
    """The check lines about sessions: one whose date is past or whose jobs are all sent or ended and that is not
    done; a title whose prefix differs from the state; a record not synced for more than a day."""
    out = []
    by_id = {j["id"]: j for j in jobs}
    over = lambda j: j.get("status") == "submitted" or bool(ended(j, pipeline)[0])  # noqa: E731
    for s in ranked:
        name = s.get("name") or s["id"]
        if s["state"] != "done":
            mine = [by_id[j] for j in s.get("jobs") or [] if j in by_id]
            fix = f"-> sessions.py set {name} state=done, then rename it"
            if s.get("due") and s["due"] < today:
                out.append(f"session {name}: its date {s['due']} is past {fix}")
            elif not s["date"] and mine and all(over(j) for j in mine):
                out.append(f"session {name}: its jobs are all sent or ended {fix}")
            # 0.98.0: only jobs= links a session to jobs; a title naming an employer is no check (it guessed wrong).
        said = sl.split_title(s.get("title", ""))[0]
        if s.get("title") and said != s["state"]:
            out.append(f"session {name}: its title says {said or 'no state'}, its state is {s['state']} "
                       f"-> rename it (sessions.py show)")
    if ranked:
        try:
            age = (now - datetime.datetime.fromisoformat(record.get("synced") or "")).days
        except ValueError:
            age = None
        if age is None or age >= 1:
            # The fix is the run's one sync, at the handoff check: lines from the app's list, on stdin.
            out.append("the sessions record was " + ("never synced" if age is None else f"synced {age} days ago")
                       + " -> sessions.py sync - --partial (one line a session: /cenk-jobs:coordinate, the handoff "
                       "check)")
    return out


def merge_logins(rows):
    """(rows, {merged id: kept id}, check lines): the job-site rows of one site (site_key) as one row, so a site is
    never twice in the tab or in Do now. The row checked last gives the status, of the rows someone checked: a row
    logins.py sync made only says a job waits, so it gives its jobs, never its state. Jobs and fixes are summed.
    Each merge is a check line, so LOGINS gets one row too. Example: "LinkedIn" signed-in (checked) and "linkedin"
    made by sync later: one row, signed-in, with the jobs of both."""
    groups, order = {}, []
    for r in rows:
        k = ("site", site_key(r)) if r.get("kind", "site") == "site" else ("own", r["id"])
        if k not in groups:
            order.append(k)
        groups.setdefault(k, []).append(r)
    out, alias, checks = [], {}, []
    # A site that is no job board, linked to a board's page: its Open link leads to the wrong site.
    odd = [r["id"] for r in rows if r.get("kind", "site") == "site" and not BOARD_NAME.search(f"{r.get('name', '')} {r['id']}")
           and BOARD_NAME.search(re.sub(r"^https?://", "", str(r.get("link") or "")).split("/")[0])]
    if odd:
        checks.append(f"a site's link is a job board's page: {', '.join(odd)} -> logins.py set <id> <status> "
                      "\"<note>\" link=<its own sign-in page>")
    for k in order:
        same = groups[k]
        if len(same) == 1:
            out.append(same[0])
            continue
        # The row kept is the plainest name ("LinkedIn", the first of equals); its state is the latest check's.
        name_row = min(same, key=lambda r: len(str(r.get("name") or r["id"])))
        checked = [r for r in same if not made_by_sync(r)] or same
        last = max(checked, key=lambda r: str(r.get("checked") or ""))
        # 0.101.0: the latest check's note even when empty, as the stored merge (loginlib._merge) keeps it.
        keep = dict(name_row, **{k: last.get(k) for k in ("status", "checked", "note", "fix", "link")
                                 if last.get(k) or (k == "note" and k in last)})
        keep["jobs"] = [j for r in same for j in r.get("jobs", [])]
        keep["fix"] = keep.get("fix") or next((r["fix"] for r in same if r.get("fix")), "")
        out.append(keep)
        for r in same:
            alias[r["id"]] = keep["id"]
        checks.append(f"one site, {len(same)} login rows: {', '.join(r['id'] for r in same)} -> keep {keep['id']} "
                      f"in LOGINS with the latest check ({keep.get('status')}, {str(keep.get('checked'))[:16]}) and "
                      "the jobs of all, and remove the others")
    return out, alias, checks


def repeat_flags(jobs, pipeline, env=None):
    """{job id: "re-application of <id>"}: one offer sent twice (reposts.repeat_pairs, with OFFERS' offer ids). Both
    are facts: flagged, never hidden; records.py check (dupes) names a pair whose later job has no repeat_of."""
    try:
        held = recordlib.rows("offers", recordlib.load(env, "offers", {})[0]) if env else {}
    except (OSError, ValueError):  # a broken OFFERS: records.py check names it; the employer and title rule
        held = {}
    return {j["id"]: f"re-application of {first}" for first, j in repeat_pairs(jobs, pipeline, held)}


def steps_of(app, steps):
    """A job's steps; a shared process's steps are on the job that owns them: they count for every job of it."""
    return [s for s in steps if s["app"] == app["id"] or app["id"] in (s.get("also") or [])]


def split_forward(apps, steps, today):
    """Moving forward keeps the processes with a step ahead of them: one coming, proposed or past and not marked, or
    one held in the last IDLE_DAYS days. The others wait for the employer's word after a step: HELD (0.128.0; seen
    28 Dec 2026: 8 "Moving forward", 2 of them with a next step). Example: a test sent on 22 Nov and nothing since
    is HELD; a call agreed for 8 Jan is Moving forward."""
    limit = (datetime.date.fromisoformat(today) - datetime.timedelta(days=IDLE_DAYS)).isoformat()
    for a in apps:
        if a["stage"] == STAGES["approved"] and not any(
                s["state"] in ("upcoming", "proposed", "past")
                or s["state"] == "done" and limit <= str(s["done"] or s["date"])[:10] <= today
                for s in steps_of(a, steps)):
            a["stage"] = HELD


def idle_checks(apps, steps, today):
    """Moving forward with nothing done, coming or awaited for IDLE_DAYS days."""
    out = []
    limit = (datetime.date.fromisoformat(today) - datetime.timedelta(days=IDLE_DAYS)).isoformat()
    for a in apps:
        if a["stage"] not in ("Moving forward", HELD):
            continue
        mine = steps_of(a, steps)
        if any(s["state"] in ("upcoming", "proposed", "waiting") or s.get("awaits") for s in mine):
            continue
        # Only dates count: an overview's "undated" (sent with no applied date) sorts after every ISO date.
        dates = [s["done"] or s["date"] for s in mine] + [a["applied"][:10]]
        last = max((d[:10] for d in dates if ISO_DATE.fullmatch(str(d)[:10])), default="")
        if last and last < limit:
            out.append(f"moving forward, nothing since {last}: {a['id']} {a['company']} -> a waiting to-do "
                       "(track.py todo <id> add waiting ...) or the outcome")
    return out


def events_in(answer, depth=0):
    """The events inside a calendar answer, however it wraps them: the first list of objects with "start", looked
    for through the object's values and the list's items in their order, and inside a text that is JSON itself (a
    tool result's "text"). [] when the only list found is empty, None when there is none. Example: {"result":
    {"events": [...]}} gives the events, and so does [{"type": "text", "text": <that object as JSON text>}]."""
    if depth > 6:
        return None
    if isinstance(answer, str):
        if answer.lstrip()[:1] not in ("[", "{"):
            return None
        try:
            answer = json.loads(answer)
        except ValueError:
            return None
    if isinstance(answer, list) and any(isinstance(e, dict) and "start" in e for e in answer):
        return answer
    empty = [] if answer == [] else None
    for part in (answer.values() if isinstance(answer, dict) else answer if isinstance(answer, list) else ()):
        found = events_in(part, depth + 1)
        if found:
            return found
        empty = [] if found == [] else empty
    return empty


def start_time(text):
    """An event's dateTime as a datetime, None when it is no ISO time. Example: "2026-12-01T10:00:00Z"."""
    try:
        return datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None


def calendar_file(raw):
    """The events of a --calendar file: JSON as events_in reads it, else one line an event,
    id<TAB>summary<TAB>start<TAB>colorId<TAB>tag. A ValueError names what is wrong."""
    if raw.lstrip()[:1] in ("[", "{"):
        events = events_in(json.loads(raw))
        if events is None:
            raise ValueError('no list of events (objects with "start") in it')
        for n, e in enumerate(events, 1):
            start = e.get("start") if isinstance(e, dict) else None
            if not isinstance(e, dict) or (start is not None and not isinstance(start, dict)):
                raise ValueError(f"item {n} of its list of events is no event (an object with \"start\")")
            if (start or {}).get("dateTime") and start_time(start["dateTime"]) is None:
                raise ValueError(f"event {n}'s start is no date or time")
        return events
    events = []
    for n, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("\t")] + ["", ""]
        start = parts[2].replace(" ", "T", 1) if len(parts) > 4 else ""
        try:
            datetime.datetime.fromisoformat(start.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"line {n} is not id<TAB>summary<TAB>start<TAB>colorId<TAB>tag, start a date or a "
                             "time") from None
        tag = parts[4]
        events.append({"id": parts[0], "summary": parts[1], "colorId": parts[3],
                       "start": {"dateTime": start} if "T" in start else {"date": start},
                       "description": tag if not tag or "[" in tag else f"[job-search: {tag}]"})
    return events


def event_rows(answer):
    """[{id, title, day, at, job, colour}] from a Google Calendar list_events answer (events_in finds its events): day
    is the local date, at the local HH:MM ("" all day), job the id in "[job-search: <id> ...]" of the description."""
    rows = []
    for e in events_in(answer) or []:
        if not isinstance(e, dict):
            continue  # a note beside the events (events_in takes a list when one item is an event)
        start = e.get("start") if isinstance(e.get("start"), dict) else {}
        if start.get("dateTime"):
            when = start_time(start["dateTime"])
            if when is None:
                continue  # calendar_file refuses such a file; a caller's own answer: the event is left out
            when = when.astimezone() if when.tzinfo else when
            day, at = when.date().isoformat(), when.strftime("%H:%M")
        else:
            day, at = str(start.get("date") or "")[:10], ""
        tag = JOB_TAG.search(e.get("description") or "")
        rows.append({"id": e.get("id", ""), "title": e.get("summary") or "", "day": day, "at": at,
                     "job": tag.group(1) if tag else "", "colour": str(e.get("colorId") or "")})
    return rows


def recorded_events(jobs, pipeline):
    """{event id: the job whose step records it} (track.py step <id> set <n> event=<event id>)."""
    found = {}
    for j in jobs:
        for step in pipeline_entry(pipeline, j["id"]).get("steps") or []:
            if isinstance(step, dict) and step.get("event"):
                found.setdefault(str(step["event"]), j["id"])
    return found


def calendar_checks(env, answer, jobs, pipeline, today, days=60):
    """The calendar against the records: an event of a job that ended; a coming step with no event of its job on its
    date, or one at another time; a job-search event that names no job. 0.96.0: an event belongs to a job only by
    its "[job-search: <id>" tag, or by its id recorded on a step (track.py step ... event=); never by a name in its
    title. Only job-search events count (the colour, the title prefix or the tag): a company's invitation as it
    arrived is no step's event until it is tagged or its id recorded."""
    colour = str(env.get("CALENDAR_COLOR") or "3")
    prefix = env.get("CALENDAR_PREFIX") or "Job search · "
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    by_id = {j["id"]: j for j in jobs}
    ours = lambda e: bool(e["colour"] == colour or e["title"].startswith(prefix.strip()) or e["job"])  # noqa: E731
    rows = event_rows(answer)
    recorded = recorded_events(jobs, pipeline)
    events = [e for e in rows if ours(e) or e["id"] in recorded]

    def owner(e, among):
        job = e["job"] if e["job"] in by_id else recorded.get(e["id"], "")
        return [by_id[job]] if job in by_id and by_id[job] in among else []

    # A shared process (PIPELINE "same_as"): its steps are checked once, on the job that owns them, and an event of
    # any job of the process is theirs. Seen: the step's event tagged with J1 read as missing for J2. The process is
    # checked on its first job that has not ended: J1 closed and J2 live checks the steps on J2; J1 and J2 naming
    # each other is one process.
    group = {j["id"]: {j["id"]} for j in jobs}  # job id -> the ids of its process (one set, shared)
    for job in jobs:
        own = pipeline.get(job["id"]) if isinstance(pipeline.get(job["id"]), dict) else {}
        head = own.get("same_as") if isinstance(own.get("same_as"), str) and own.get("same_as") in by_id else ""
        if head and group[head] is not group[job["id"]]:
            merged = group[head] | group[job["id"]]
            for i in merged:
                group[i] = merged
    order = {j["id"]: n for n, j in enumerate(jobs)}
    out = []
    for e in events:
        if e["day"] < today:
            continue
        mine = owner(e, jobs)
        if not mine and today <= e["day"] <= until:
            out.append(f"calendar: {e['day']} \"{short(e['title'], 70)}\" names no job -> add \"[job-search: <id>]\" "
                       "to its description, or record its id on the step (track.py step <id> set <n> event=<its id>)")
        if mine and all(ended(j, pipeline)[0] for j in mine):
            j = mine[0]
            how, end = ended(j, pipeline)
            out.append(f"calendar: {e['day']} \"{short(e['title'], 70)}\" is for {j['id']} {j.get('company', '')}, "
                       f"which ended ({how}{' ' + end if end else ''}) -> after the person's yes, delete the event "
                       "(an invitation: remove its colour)")
    for job in jobs:
        family = sorted((by_id[i] for i in group[job["id"]]), key=lambda j: order[j["id"]])
        first = next((j for j in family if not ended(j, pipeline)[0]), None)
        if ended(job, pipeline)[0] or first is None or first["id"] != job["id"]:
            continue
        mine = [e for e in events if any(j in owner(e, [j]) for j in family)]
        for n, step in enumerate(pipeline_entry(pipeline, job["id"]).get("steps") or [], 1):
            day = str(step.get("date") or "")[:10]
            if not ISO_DATE.fullmatch(day) or not today <= day <= until or step_closed(step):
                continue
            name = f"{job['id']} {job.get('company', '')} step {n} \"{short(step.get('name') or 'Step', 50)}\""
            same = [e for e in mine if e["day"] == day]
            hit = re.match(r"\d{1,2}:\d{2}", str(step.get("time") or ""))
            at = hit.group(0).zfill(5) if hit else ""  # no time in PIPELINE: any event that day counts
            if not same:
                other = sorted({e["day"] for e in mine if e["day"] >= today})
                out.append(f"calendar: no event for {name} on {day}"
                           + (f"; its job's events are on {', '.join(other)}" if other else "")
                           + " -> create it or correct the date (RULES/hiring-steps.md, Calendar)")
            elif at != "00:00" and at and not any(e["at"] in ("", at) for e in same):
                out.append(f"calendar: {name} is at {at} in PIPELINE, its event at "
                           f"{', '.join(sorted(e['at'] for e in same))} -> correct the one that is wrong")
    return out


def question_states(path):
    """({question id: its status}, {job id: [asked days of the task items naming it]}) of QUESTIONS, every item
    whatever its status (0.115.0: a to-do's closes reads them); both empty when the file is missing or unreadable
    (open_questions names the fault)."""
    try:
        data = recordlib.read_json(path) if os.path.exists(path) else {}
    except (OSError, ValueError):
        data = {}
    held = data.get("questions") if isinstance(data, dict) else None
    states, tasks = {}, {}
    for qid, q in (held.items() if isinstance(held, dict) else ()):
        if not isinstance(q, dict):
            continue
        states[qid] = str(q.get("status") or "")
        if q.get("kind") == "task" and isinstance(q.get("jobs"), list):
            for job_id in q["jobs"]:
                tasks.setdefault(job_id, []).append(str(q.get("asked") or "")[:10])
    return states, tasks


MOVED_WORDS = {"step": "got a step", "answer": "got an answer", "status": "was sent"}


def closes_checks(env, jobs, pipeline, qpath):
    """The to-do lines of 0.115.0, on the jobs not ended, by each to-do's condition (trackerlib.closes_of) and what
    moved after its since (trackerlib.moves_of: a step by its added day, else its date; an outcome, a receipt, a task
    item, a sending; EMPLOYER_CHECKS or names.json not read: one line, the joined employers left out). "to-do met,
    still open": the records meet its condition (a write outside track.py, an older row); its own job's sending or end
    has its lines already. "to-do at a moved employer": a to-do of its job alone, and another job at its employer or
    one joined to it (the same name, one process, employerlib.joined) moved after its since. Example: 'to-do met,
    still open: J1 #1 (answer) -> track.py todo J1 done 1'."""
    import employerlib as el
    states, tasks = question_states(qpath)
    moves = {j["id"]: moves_of(j, pipeline_entry(pipeline, j["id"]), tasks.get(j["id"], ())) for j in jobs}
    owner = {j["id"]: process_owner(pipeline, j["id"]) for j in jobs}
    name = {j["id"]: str(j.get("company") or "") for j in jobs}
    held, joins = {}, {}

    def joined(one, two):
        if owner[one] == owner[two] or jobstore.same_name(name[one], name[two]):
            return True
        key = (name[one], name[two])
        if key not in joins:
            if "employers" not in held:
                try:
                    held["employers"] = el.checks_file(env).get("employers", {})
                except (OSError, ValueError, SystemExit) as fault:
                    held["employers"], held["fault"] = {}, f"EMPLOYER_CHECKS not read ({fault})"
            try:
                joins[key] = el.joined(env, name[one], name[two], held["employers"])
            except (OSError, ValueError) as fault:
                joins[key], held["fault"] = False, f"names.json not read ({fault})"
        return joins[key]

    def after(job_id, on, since, sure=True):
        """The latest (day, move) of the job's moves of on (any of CLOSES_ON for None) after since."""
        rank = {m: n for n, m in enumerate(reversed(CLOSES_ON))}  # a step before an answer, an answer before status
        found = [(day, rank[move], move) for day, move, known in moves[job_id]
                 if day > since and (on is None or move == on) and (known or not sure)]
        return max(found)[0::2] if found else None

    out = []
    for job in jobs:
        if ended(job, pipeline)[0]:
            continue
        for n, t in enumerate(job.get("todo") or [], 1):
            since = str(t.get("since") or "")[:10] if isinstance(t, dict) else ""
            if not ISO_DATE.fullmatch(since):
                continue  # an undated to-do: "to-dos without since" names it
            condition, me = closes_of(t, job), job["id"]
            on, _, scope = condition.partition("@")
            own = [j for j in moves if owner[j] == owner[me]] if on in ("step", "answer") else []
            near = [j for j in moves if j not in own and j != me and joined(me, j)] if scope == "employer" else []
            if on in CLOSES_ON:
                met = any(after(j, on, since) for j in own + near)
            elif on.startswith("question:"):
                met = states.get(on[9:], "open") != "open"
            elif on == "event":
                steps = pipeline_entry(pipeline, job["id"]).get("steps") or []
                k = event_step(t)
                met = 1 <= k <= len(steps) and isinstance(steps[k - 1], dict) and bool(
                    steps[k - 1].get("event") or step_closed(steps[k - 1]))
            else:
                met = False  # login, check and hand: their own closers and lines (signed-in, sync, run.py finish)
            if met:
                out.append(f"to-do met, still open: {me} #{n} ({condition}) -> track.py todo {me} done {n}")
                continue
            if on not in CLOSES_ON or scope == "employer":
                continue
            moved = [(after(j, None, since, sure=False), j) for j in moves if j != me]
            moved = [(m, j) for m, j in moved if m and owner[j] != owner[me] and joined(me, j)]
            if moved:
                (day, move), other = max(moved)
                out.append(f"to-do at a moved employer: {me} #{n} -> {other} at {name[other]} {MOVED_WORDS[move]} "
                           f"({day}), after {since}: close it (track.py todo {me} done {n}), or done {n} and add it "
                           f"again with closes={move}@employer")
    if held.get("fault"):
        out.append(f"to-do checks: {held['fault']} -> the to-dos at a joined employer are left out until it reads")
    return out


def build(env, now, calendar=None, log=False):
    """([(file name, rows)], [check lines], the one-line summary): the seven files and what in the records disagrees
    with them. Writes nothing; log (0.82.0): inside a run its check lines are one problem of the run (keyed: one row a
    run, written again when they change, cleared when none is left), before the index takes the run's problems."""
    checks = []
    root = env.path("APPLICATIONS_DIR")
    today = now.date().isoformat()
    run_start = last_run_start(env)

    # Every job, ended ones too: the ended applications, the Excluded tab and the repeats read them.
    st = jobstore.open(env)  # PIPELINE unset or missing: {}
    tracker = st.tracker(scope="all")
    st.one_verdict()  # 0.85.0: a merged jobs.json beside an EMPLOYER_CHECKS without its marker: one line, nothing written
    stored = st.pipeline("all")
    # A same_as that is no job id (a list: a hand edit) names no entry, as trackerlib.pipeline_entry reads it: every
    # reader below takes it so (seen: a TypeError ended the export); records.py check reads the record as stored.
    pipeline = {k: ({n: v for n, v in e.items() if n != "same_as"}
                    if isinstance(e, dict) and not isinstance(e.get("same_as", ""), str) else e)
                for k, e in stored.items()}
    # A row with no id is no application here (0.81.1: a KeyError ended the export); records.py check names it.
    jobs = [j for j in st.jobs("all") if j.get("id")]
    by_id = {j["id"]: j for j in jobs}

    # The records and the build's index: nothing reads a folder's file, so one line counts what lags them. 0.98.0:
    # with no index, or one that cannot be read, the same rows with no folder links, and one line; no overview.md is
    # read; with no job, no line. A records' view that fails (a REDACT_FILE gone, a detail file half written) is one line, and the page has
    # no applications or steps until it is fixed.
    index, problem = av.load_index(root)
    if index is None and jobs:
        checks.append(f"the folders' {av.INDEX} " + (f"is not readable ({problem})" if problem else "is missing")
                      + ": no folder links on the page -> build_app_folders.py")
    try:
        chosen = records_view(env, st, index)
    except (SystemExit, Exception) as e:  # noqa: BLE001 (any fault of the view: its own line, else its kind)
        # A SystemExit's text is the script's own one line (0.81.1: "(SystemExit)" alone said nothing).
        said = own_line(env, e) or type(e).__name__
        checks.append(f"the records' view failed ({said}): no applications or steps on the page")
        chosen, view_failed = [], True
    else:
        view_failed = False
        checks += index_checks(root, chosen, index) if index is not None else []
    known = {c[0] for c in chosen}
    again = repeat_flags(jobs, pipeline, env)
    try:  # check: <id>: lines; a fault of the check itself is one line, never the export's end
        checks += records.check(env, today, {"tracker": tracker, "pipeline": stored})
    except (SystemExit, Exception) as e:  # noqa: BLE001 (its kind, and a SystemExit's own line, masked)
        said = f": {own_line(env, e)}" if own_line(env, e) else ""
        checks.append(f"records.py check failed ({type(e).__name__}{said}): the records' own faults are not listed "
                      "here")
    shared_by = {}  # the job whose steps are shared -> the applications that share them (PIPELINE "same_as")
    for job_id in sorted(known):
        own = pipeline.get(job_id)
        if isinstance(own, dict) and own.get("same_as") and isinstance(own["same_as"], str):  # a list names none
            shared_by.setdefault(own["same_as"], []).append(job_id)
    apps, steps = [], []
    for job_id, stage_dir, rel, o in chosen:
        f = o["fields"]
        # Titles and folder names can carry a posted rate ("Java Engineer - EUR 400 a day"): mask them too.
        company, role = no_pay(o["company"]), no_pay(o["role"])
        # The reminder is a date to follow up, and only while the job runs: free text or an ended job's is a check.
        reminder = f.get("reminder", "").strip()
        running = stage_dir in ("approved",) + WAITING_STAGE
        if reminder and not (running and ISO_DATE.fullmatch(reminder[:10])):
            checks.append(f"reminder: {job_id} \"{short(reminder, 50)}\" "
                          + ("is not a date" if running else f"on a job that is {STAGES[stage_dir]}")
                          + " -> move the words to its notes and clear the reminder")
        apps.append({"id": job_id, "stage": STAGES[stage_dir], "company": company.strip(), "role": role.strip(),
                     "applied": f.get("applied", ""), "where": no_pay(f.get("where", "")),
                     "cv": re.sub(r"^.*?-CV-", "", f.get("cv sent", "")).replace(".pdf", "").replace("-", " "),
                     "status": short(f.get("status", ""), 160),
                     "reminder": reminder[:10] if running and ISO_DATE.fullmatch(reminder[:10]) else "",
                     "again": again.get(job_id, ""), "ended": "" if running or stage_dir == "not-applied" else "yes",
                     "folder": no_pay(f"{os.path.basename(root)}/{rel}") if rel else ""})
        steps += step_rows(job_id, o, pipeline, shared_by.get(job_id, []), today,
                           ended(by_id[job_id], pipeline)[0] if job_id in by_id else "")

    view = employer_view(env)
    import employerlib as el
    excluded_rows = el.excluded_list(env, jobs, pipeline)
    # Findings are public facts about the employer, never the person's pay: plain text, not pay-masked. The job
    # titles are masked, and so is a fact that is a job's own note or a withdrawal's reason (no finding recorded).
    notes = {str(j.get("outcome") or "").removeprefix("employer excluded: ") for j in jobs} | {
        str(p.get("reason") or "") for p in pipeline.values() if isinstance(p, dict)}
    notes.discard("")
    excluded = [{k: (no_pay(v) if k == "jobs" or (k == "fact" and v in notes) else v) for k, v in x.items()}
                for x in excluded_rows]
    excluded = [{k: (re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v) for k, v in x.items() if k != "names"}
                for x in excluded]

    logins_path = env.path("LOGINS") if env.get("LOGINS") else ""
    all_logins = []
    if logins_path and os.path.exists(logins_path):
        all_logins = loginlib.read(env, jobs=lambda: st.jobs("live"))  # either version
    # A version 2 row's other names (its aliases, its site id) -> its id, so a job naming one finds the row; {} for a
    # version 1 file.
    aka = loginlib.names(all_logins)
    on_site = {}  # login id -> the employers of the tracker's jobs on it
    for job in jobs:
        on_site.setdefault(aka.get(login_of(job), login_of(job)), set()).add(job.get("company", ""))
    # An excluded employer's site needs no sign-in, whatever its last state: not in the tab, in Do now or in a count.
    logins = [r for r in all_logins if r.get("status") != "excluded" and r.get("kind") != "employer"
              and not (r.get("kind", "site") == "site" and el.excluded_site(r, excluded_rows, on_site.get(r["id"], ())))]
    logins, login_alias, merged = merge_logins(logins)
    checks += merged
    login_by_id = {r["id"]: r for r in logins}
    for other, rid in aka.items():
        if login_alias.get(rid, rid) in login_by_id:
            login_alias.setdefault(other, login_alias.get(rid, rid))
    login_by_id.update({old: login_by_id[new] for old, new in login_alias.items()})
    site_of = lambda job: login_alias.get(login_of(job), login_of(job))  # noqa: E731
    # "needs": the person has something to do there (a connector, or a site a job waits on); the page groups by it.
    # A site no job waits on is "Not signed in", whatever its fix says (seen: a Workday sign-in for jobs sent).
    # 0.99.0: an expired site (it signed the person out, the daily check saw it) is a to-do with or without a job.
    needs = lambda r: r.get("status") not in NO_ACTION and bool(  # noqa: E731
        r.get("kind") == "connector" or r.get("jobs") or r.get("status") == "expired")
    login_rows = [{"id": r["id"], "name": r.get("name", r["id"]), "kind": r.get("kind", "site"),
                   "status": r.get("status", "unknown"), "checked": (r.get("checked") or "")[:16].replace("T", " "),
                   "note": short(r.get("note", ""), 160), "fix": short(r.get("fix", ""), 200), "link": r.get("link", ""),
                   "account": r.get("account", ""), "jobs": len(r.get("jobs", [])), "needs": "yes" if needs(r) else "",
                   "stale": "yes" if stale_login(r, now, run_start) else ""}
                  for r in logins]
    sites = {r["id"] for r in all_logins} | set(aka)

    # The sessions, from the coordinator's record: the ones not done take the to-dos that name them.
    record = sl.load(env)
    ranked = sl.ranked(record, jobs, pipeline, today)
    live = {s["id"]: s for s in ranked if s["state"] != "done"}
    session_ids = {s["id"] for s in ranked}
    in_session = {j for s in live.values() for j in s.get("jobs") or []}
    folded = {}  # session id -> [(job id, to-do text)]

    actions = []
    nosite = []  # account-needed jobs whose site the records do not name (records.py check: waits)
    waits = {}  # job id -> [(what the employer owes, since)], from its "waiting" to-dos
    owned = set()  # jobs with a row, a wait, a question or a session of their own
    row_job = {}  # action key -> job id, for the session order
    undated = []  # "<job id> (<n>)": open jobs with to-dos that have no "since" (older records)
    sign_ins = set()  # the keys of the to-do rows that are a sign-in ask (trackerlib.sign_in_todo)
    # Every row gets a link: its own, else the job's application page off the job boards.
    job_links = {j["id"]: employer_link(j, login_of(j)) or j.get("apply_url", "") for j in jobs}
    # The Questions page's open questions (QUESTIONS): Do now's Question rows, one each, so the two never differ; a
    # job with an open question there shows no other row from its note.
    qpath = env.path("QUESTIONS") if env.get("QUESTIONS") else os.path.join(env.home, "apply", "questions.json")
    qs_open = {qid: q for qid, q in open_questions(qpath).items()
               if not (q.get("kind") == "task" and q.get("task") == "draft")}
    asked_jobs = {j for q in qs_open.values() for j in q.get("jobs", [])}
    owned |= asked_jobs
    for qid, q in qs_open.items():
        first = (q.get("jobs") or [""])[0]
        # A task item (0.88.0) is the person's to do, with its own page: its row kind and link; a question is a
        # Question row that links to the Questions page.
        task = q.get("kind") == "task"
        actions.append({"key": f"q:{qid}", "app": first if first in known else "", "login": "",
                        "kind": TASK_ROW.get(q.get("task"), "todo") if task else "info",
                        "text": short(q.get("text", ""), 240),
                        "link": (q.get("link") if task else "") or env.get("QUESTIONS_PAGE")
                        or job_links.get(first, ""), "due": "", "since": q.get("asked", "")})
    for job in jobs:
        app = job["id"] if job["id"] in known else ""
        how, end = ended(job, pipeline)
        every = job.get("todo") or []
        todo = list(enumerate(every, 1))
        if how:
            # An ended job needs nothing it needed before: no to-do of a job ended by its tracker status, and of one
            # ended in PIPELINE only those set on or after that date (a withdrawal email still to send).
            # "closed" and "declined" name a tracker status and a PIPELINE stage alike: the status tells them apart.
            sent = job.get("status") not in ENDED_STATUS
            todo = [(i, t) for i, t in todo if sent and end and (t.get("since") or "") >= end]
            if len(todo) < len(every):
                checks.append(f"to-do on an ended job: {job['id']} ({how}{' ' + end if end else ''}), "
                              f"{len(every) - len(todo)} to-do(s) -> track.py todo {job['id']} "
                              + ("done <n> (list numbers them)" if todo else "done all"))
        else:
            applied = (job.get("applied") or "")[:10] if job.get("status") == "submitted" else ""
            before = [t for t in every if applied and t.get("since") and t["since"] < applied]
            if before:
                checks.append(f"to-do set before {job['id']} was sent: "
                              + "; ".join(f'"{short(t.get("text", ""), 60)}"' for t in before))
            undated += [f"{job['id']} ({sum(1 for t in every if not t.get('since'))})"] if any(
                not t.get("since") for t in every) else []
        for t in every:
            if t.get("session") and t["session"] not in live:
                checks.append(f"to-do of {job['id']} names session {t['session']}, "
                              + ("which is done" if t["session"] in session_ids else "not in the record"))
        # The tracker's own list of what the person must do for this job wins, whatever the job's status: a sent job
        # still has its interview reminders, and a posting being screened is "found".
        for i, t in todo:
            owned.add(job["id"])
            # A to-do is never a Question (those are the page's): no kind is To do (0.96.0: "info" is migrated).
            kind = t.get("kind") or "todo"
            if kind == "waiting":  # the employer's move: Hiring steps, never Do now
                waits.setdefault(job["id"], []).append((short(t.get("text", ""), 200), t.get("since", "")))
                continue
            shown = kind_by_due(kind, t.get("due", ""), today)
            if t.get("session") in live and shown not in ("urgent", "late"):
                # It names its session by id: one row per session, not one per to-do. Urgent and late stay rows.
                folded.setdefault(t["session"], []).append((job["id"], short(t.get("text", ""), 120)))
                continue
            row_job[f"{job['id']}:{i}"] = job["id"]
            if sign_in_todo(t):
                sign_ins.add(f"{job['id']}:{i}")  # a sign-in ask (0.89.0: its posting's end, below)
            if shown == "late":
                checks.append(f'past due: {job["id"]} "{short(t.get("text", ""), 60)}", due {t["due"]}')
            if t.get("owner") == "claude" and shown not in ("urgent", "late", "working"):
                # 0.96.0: Claude's own work (owner claude): Claude's next, not the person's. 0.97.0: working (always
                # Claude's) stays working: Claude is on it now, not next.
                shown = "queued"
            actions.append({"key": f"{job['id']}:{i}", "app": app,
                            "login": login_alias.get(t.get("login", ""), t.get("login", "")),
                            "kind": shown,
                            "where": t.get("where", ""), "text": short(t.get("text", ""), 240),
                            "link": t.get("link") or job_links.get(job["id"], ""), "due": t.get("due", ""),
                            "since": t.get("since", "")})
        if todo or how or not open_job(job.get("status")):
            continue
        if job["status"] == "account-needed":
            site = site_of(job)
            if not site:
                # A job board that only forwards is never the login (trackerlib.login_of): the site is Claude's to
                # find on the posting, then `track.py wait ... login=<site>`.
                owned.add(job["id"])
                nosite.append(job["id"])
                continue
            if site in sites:
                # One action per login, not per job: the login's row says how many jobs wait on it. A site that is
                # signed in needs nothing from the person: the job is Claude's next (below).
                continue
            # The site's name, even with no row in LOGINS yet: the dashboard labels it a sign-in, not a plain click.
            owned.add(job["id"])
            row_job[f"{job['id']}:signin"] = job["id"]
            actions.append({"key": f"{job['id']}:signin", "app": app, "login": site,
                            "kind": "click",
                            "text": f"Sign in (or create the account) on {site}, leave the profile empty, then tell Claude",
                            "link": job_links.get(job["id"], ""), "due": "", "since": ""})
        elif waits_on_person(job["status"]) and job["id"] not in asked_jobs and job["id"] not in in_session:
            # A job waiting on the person with no to-do: its note says what, as "Waits on you: ...", and records.py
            # check (waits) asks for a real to-do. A note on any other job (a hand score, a site's quirk) is Claude's,
            # never the person's to-do; a job ready to send (to-apply) is Claude's next, below.
            owned.add(job["id"])
            row_job[f"{job['id']}:todo"] = job["id"]
            note = short(job.get("outcome") or (open_needs(job) or [""])[0] or job.get("note", ""), 220)
            actions.append({"key": f"{job['id']}:todo", "app": app, "login": "", "kind": "todo",
                            "text": "Waits on you: " + (note or "unknown, ask Claude"),
                            "link": job_links.get(job["id"], ""), "due": "", "since": ""})
    # Without questions.py's file (no Questions page yet): an employer the person's rules leave to them ("discuss")
    # gets a Question row here once it has answered (trackerlib.answered, with a job of it that has not ended), as
    # questions.py build asks; with the file, build already put that employer on the page.
    asked = set()
    for job in [] if os.path.exists(qpath) else jobs:
        company = job.get("company", "")
        entry = pipeline_entry(pipeline, job["id"]) if job["id"] in pipeline else {}
        if company in asked or not answered(entry) or entry.get("stage") in ENDED_STAGE \
                or job.get("status") in ENDED_STATUS:
            continue
        verdict, asks, _ = view(company)
        if verdict != "discuss" or not asks:
            continue
        asked.add(company)
        owned |= {j["id"] for j in jobs if j.get("company", "") == company}
        a = asks[0]
        more = f" (and {len(asks) - 1} more finding{'s' if len(asks) > 2 else ''})" if len(asks) > 1 else ""
        actions.append({"key": f"ask:{company}", "app": "", "login": "", "kind": "info",
                        "text": short(f"{company}, {job.get('title', '')}: {a['label']} ({a['level']}): {a['fact']}", 230)
                                + more + (". Allow, or exclude? Answer on your Questions page." if env.get("QUESTIONS_PAGE")
                                          else ". Allow, or exclude? Tell Claude."),
                        "link": env.get("QUESTIONS_PAGE") or a["src"] or job_links.get(job["id"], ""), "due": "",
                        "since": ""})
    for a in apps:
        _, _, warns = view(a["company"])
        a["warn"] = "; ".join(short(f"{w['label']} ({w['level']}): {w['fact']}", 150) for w in warns[:2])
    # A job's own to-do with a due date already stands for its step with that due: one row, never two.
    todo_dues = {(a.get("app") or row_job.get(a["key"], ""), a["due"]) for a in actions if a["due"]}
    for s in steps:
        late = s["state"] == "past" and bool(s["due"])  # a deadline that passed with no "done": the person says
        if not late and not (s["state"] == "upcoming" and (s["due"] or s.get("kind") in TASK_STEPS)):
            continue
        if s["due"] and (s["app"], s["due"]) in todo_dues:
            continue
        # A step's email link (PIPELINE "mail"), never its own page: that may be a personal access link.
        p_steps = pipeline_entry(pipeline, s["app"]).get("steps") or []
        mail = p_steps[s["n"] - 1].get("mail", "") if len(p_steps) >= s["n"] else ""
        due = s["due"] or s["date"]  # the row's due: the page works its kind out from it, so the export does too
        actions.append({"key": f"{s['key']}:do", "app": s["app"], "login": "",
                        "kind": "late" if late else kind_by_due("task", due, today),
                        "text": s["step"] + (f" - {'was due' if late else 'due'} {s['due']}" if s["due"] else ""),
                        "link": mail or job_links.get(s["app"], ""), "due": due, "since": ""})
    for r in logins:
        if needs(r):
            verb = {"needs-reconnect": "Reconnect", "blocked": "Clear the check on", "needs-sign-up": "Create an account on",
                    "expired": "Sign in again to"}.get(r.get("status"), "Sign in to")
            waiting = len(r.get("jobs", []))
            actions.append({"key": f"login:{r['id']}", "app": "", "login": r["id"], "kind": "click",
                            "text": f"{verb} {r.get('name', r['id'])}"
                                    + (f" ({waiting} application{'s wait' if waiting > 1 else ' waits'} on it), then tell Claude" if waiting else "")
                                    + (f": {short(r.get('fix', ''), 160)}" if r.get("fix") else ""),
                            "link": r.get("link", ""), "due": "", "since": (r.get("checked") or "")[:10]})

    # One row per session that is not done: "Answer first" when it waits on the person, in progress when it works
    # alone, with its jobs (the job in hand first) and the to-dos that name it.
    session_rows, job_rank = [], {}
    for s in ranked:
        named = folded.get(s["id"], [])
        ids = list(dict.fromkeys(list(s.get("jobs") or []) + [j for j, _ in named]))
        waits_on = short(s.get("waits") or "; ".join(dict.fromkeys(t for _, t in named)), 200)
        title = no_pay(sl.split_title(s.get("title") or s.get("name") or s["id"])[1])
        session_rows.append({"id": s["id"], "rank": s["rank"], "state": s["state"], "title": title,
                             "waits": waits_on, "apps": ids, "since": s.get("since", ""), "why": s["why"],
                             "link": s.get("link", "")})
        if s["state"] == "done":
            continue
        owned |= set(ids)
        waiting = s["state"] == "you"
        if waiting:
            for job_id in ids:
                job_rank.setdefault(job_id, s["rank"])
        shown = [j for j in ids if j in known]
        actions.append({"key": f"s:{s['id']}", "app": shown[0] if shown else "", "apps": shown, "login": "",
                        "kind": "session" if waiting else "working", "rank": s["rank"],
                        "text": title + (f" · {waits_on}" if waits_on else "")
                                + (f" · by {s['date']}" if waiting and s["date"] else ""),
                        "link": s.get("link", ""), "due": "", "since": s.get("since", "")})

    # A wait on the employer: on the job's last done step ("Done ... awaiting feedback since ..."), else its own row.
    for job_id, items in waits.items():
        text = "; ".join(t for t, _ in items)
        since = min((s for _, s in items if s), default="")
        done_rows = [s for s in steps if s["app"] == job_id and s["state"] == "done"]
        if done_rows:
            done_rows[-1].update(awaits=text, since=since)
        else:
            steps.append({"key": f"{job_id}#wait", "app": job_id if job_id in known else "", "n": 0,
                          "step": "Waiting: " + text, "date": since, "due": "", "detail": "", "state": "waiting", "done": "", "awaits": text, "since": since, "also": []})

    # Claude's next: open jobs nobody owns, one row per reason, so every open job has an owner on the page. A job
    # whose site is signed in but still "account-needed"; one ready to send (to-apply, a long-shot held for a later
    # day among them); an unread posting the next fit check reads again; a found or pending job with no to-do.
    ready, new, rowless, to_send, unread, long_shots, weak = {}, [], [], [], [], 0, 0
    login_action = {r["id"] for r in logins if needs(r)}
    for job in jobs:
        if job["id"] in owned or ended(job, pipeline)[0]:
            continue
        if job.get("status") == "account-needed":
            site = site_of(job)
            # A records' view that failed knows no job: its own line says so, never "no row" on top of it.
            if (job["id"] in known or view_failed) and (login_by_id.get(site) or {}).get("status") in OK_LOGIN:
                ready.setdefault(site, []).append(job["id"])
            elif site not in login_action:
                rowless.append(job["id"])  # its site's row says nothing waits on it, or is an excluded employer's
        elif job.get("status") == "to-apply":
            to_send.append(job["id"])
            grade = job.get("grade") or (job.get("prep") or {}).get("grade")
            long_shots += grade == "long-shot"
            weak += grade == "weak"
        elif job.get("status") == "found" and job.get("unread"):
            unread.append(job["id"])
        elif job.get("status") in ("found", "pending"):
            new.append(job["id"])
    plural = lambda n: "s" if n > 1 else ""  # noqa: E731
    queued = [(f"queued:ready:{site}", ids, f"{len(ids)} application{plural(len(ids))} ready to send: "
               f"{login_by_id[site].get('name', site)} is signed in") for site, ids in sorted(ready.items())]
    if to_send:
        # Long-shots and weak fits go a few a day, each by its own setting (0.51.0: WEAK_PER_DAY).
        later = "; ".join(f"{n} {what}{plural(n)} wait for a later day: {key}" for n, what, key in (
            (long_shots, "long-shot", "LONG_SHOTS_PER_DAY"), (weak, "weak fit", "WEAK_PER_DAY")) if n)
        queued.append(("queued:send", to_send, f"{len(to_send)} application{plural(len(to_send))} prepared, "
                       "to send" + (f" ({later})" if later else "")))
    if nosite:
        queued.append(("queued:nosite", nosite, f"{len(nosite)} application{plural(len(nosite))} wait{'s' if len(nosite) == 1 else ''} on "
                       "an account at a site not named yet: Claude finds it on the posting"))
    if unread:
        queued.append(("queued:unread", unread, f"{len(unread)} posting{plural(len(unread))} not read in full: the "
                       "next fit check reads the saved text"))
    # A found or pending job nobody owns is a gap in the records: one Claude's next row and a check line (no owner),
    # so it is never silent. Seen: 16 jobs waiting on sign-ins and answers stayed "found" with no to-do for two days.
    # 0.97.0: Claude's to screen, prepare or send, never the person's ("Waits on you" listed search and apply work).
    if new:
        queued.append(("queued:noowner", new, f"{len(new)} application{plural(len(new))} found or pending with no "
                       "owner: Claude takes them in the next run (records.py check)"))
    for key, ids, text in queued:
        shown = [j for j in ids if j in known]
        actions.append({"key": key, "app": shown[0] if shown else "", "apps": shown, "login": "", "kind": "queued",
                        "text": text, "link": "", "due": "", "since": ""})
    # A sign-in ask of a job whose posting ends (0.89.0, trackerlib.ends_at): its text names the end, the soonest
    # first; within ENDS_URGENT of it Urgent, past it late (the run closes the job: track.py ends --apply), else
    # right after the Urgent rows. Its jobs: a sign-in task item's, a click to-do's, a sign-in row's, a login row's.
    clock, ending = now.astimezone(), {}  # ending: a row's end as a moment, its sort key (offsets may differ)
    for a in actions:
        key = a["key"]
        q = qs_open.get(key[2:]) if key.startswith("q:") else None
        ids = (q.get("jobs") or [] if q and q.get("kind") == "task" and q.get("task") in SIGN_IN_TASKS
               else [row_job[key]] if key in sign_ins or key.endswith(":signin")
               else (login_by_id.get(key[6:]) or {}).get("jobs") or [] if key.startswith("login:") else [])
        ends = [ends_at(by_id[j]) for j in ids if isinstance(j, str) and j in by_id
                and not ended(by_id[j], pipeline)[0]]
        if not any(ends):
            continue
        end = min(e for e in ends if e)
        state = ends_kind(end, clock)
        ending[key] = end[0].timestamp()
        a.update(ends=end[0].isoformat(timespec="minutes"),
                 text=f"{a['text']}: posting {'ended' if state == 'past' else 'ends'} {ends_text(end, clock)}")
        if state != "soon":
            a["kind"] = state if state == "urgent" else "late"
    # A row whose job has no folder yet still names it: company and role from the tracker (the page's For column).
    for a in actions:
        job = by_id.get(row_job.get(a["key"], ""))
        if not a.get("app") and job:
            a["for"] = no_pay(f"{job.get('company', '')} – {job.get('title', '')}")  # a title may carry a rate

    # The rest of the cross-check: what the records say and no row shows, or shows as something it is not.
    if undated:
        checks.append(f"to-dos without since: {', '.join(undated)} -> track.py todo <id> done <n>, then add it "
                      "again with since=<date>")
    checks += closes_checks(env, jobs, pipeline, qpath)  # 0.115.0: a to-do met, or at an employer that moved
    for site, ids in sorted(ready.items()):
        checks.append(f"ready, not started: {', '.join(ids)} ({login_by_id[site].get('name', site)} is signed in)")
    if new:
        checks.append(f"no owner: {', '.join(new)} (found or pending; no to-do, question or session)")
    if rowless:
        checks.append(f"waits on a sign-in with no row: {', '.join(rowless)} -> logins.py sync")
    age = lambda r: (now - checked_at(r)).days  # noqa: E731
    old = [f"{r['name']} ({age(r)} days)" for r in login_rows
           if r["stale"] and r["kind"] != "connector" and age(r) > LOGIN_CHECK_DAYS]
    if old:
        checks.append(f"sign-ins not checked for more than {LOGIN_CHECK_DAYS} days: {', '.join(old)}")
    cold = [f"{r['name']} (last {r['checked']})" for r in login_rows if r["stale"] and r["kind"] == "connector"]
    if cold:
        checks.append(f"connectors not checked in this run: {', '.join(cold)} -> one cheap call each, then logins.py seen <id> ...")
    checks += session_checks(record, ranked, jobs, pipeline, today, now)
    split_forward(apps, steps, today)
    checks += idle_checks(apps, steps, today)
    if calendar is not None:
        checks += calendar_checks(env, calendar, jobs, pipeline, today)
    bare = [x["employer"] for x in excluded if not x.get("source")]
    if bare:
        checks.append(f"excluded employers without a source: {', '.join(bare)}")
    if log:
        log_checks(env, checks, calendar is not None)  # a row that cannot be logged: one stderr line, and the export goes on

    # Urgent first (it expires), then the sessions to answer, in their order, then "working" (Claude or a session is
    # on it: the person waits), then by deadline (a past one on top), then the rows of a session's jobs in the
    # session order, then by age: the older "since" first, rows without one last in the tracker's order.
    # 0.89.0: a sign-in ask whose posting ends, not Urgent yet, right after the Urgent rows (ENDS), the soonest first.
    group = lambda a: ENDS if a.get("ends") and a["kind"] not in ("urgent", "late") else (  # noqa: E731
        KINDS.get(a["kind"], (3, 5))[0], a.get("rank", 0))
    actions.sort(key=lambda a: (*group(a), ending.get(a["key"], 0) if group(a) == ENDS else 0, a["due"] == "", a["due"],
                                job_rank.get(row_job.get(a["key"]), 999), a["since"] == "", a["since"],
                                KINDS.get(a["kind"], (3, 5))[1], a["key"]))  # 0.96.0: the key last, a total order

    # The page works each row's kind out again from its due date and the viewer's own day (a page opened on Monday
    # after a Friday export), and counts Do now from the rows; these counts are the export's, for a first paint.
    index = [{"key": f"stage:{s}", "group": "stage", "label": s, "n": sum(1 for a in apps if a["stage"] == s)}
             for s in (STAGES["approved"], HELD, *list(STAGES.values())[1:])]
    index += [{"key": f"actions:{k}", "group": "actions", "label": k, "n": sum(1 for a in actions if a["kind"] == k)}
              for k in KINDS]
    index += [{"key": "actions:waiting", "group": "actions", "label": "waiting", "n": len(waits)},
              {"key": "logins:action", "group": "logins", "label": "need action",
               "n": sum(1 for r in login_rows if r["needs"])},
              {"key": "meta:generated", "group": "meta", "label": now.strftime("%Y-%m-%d %H:%M"), "n": 0},
              {"key": "meta:mail", "group": "meta", "label": mail_checked(env) or NO_MAIL, "n": 0},
              {"key": "meta:run", "group": "meta", "label": run_line(env, now), "n": 0},
              # The person's own Questions page (QUESTIONS_PAGE), linked from Do now.
              {"key": "meta:questions", "group": "meta", "label": env.get("QUESTIONS_PAGE") or "", "n": 0},
              # The page's Calendar tab keeps the events in the person's job-search colour or with this prefix.
              {"key": "meta:calendar_color", "group": "meta", "label": str(env.get("CALENDAR_COLOR") or "3"), "n": 0},
              {"key": "meta:calendar_prefix", "group": "meta",
               "label": (env.get("CALENDAR_PREFIX") or "Job search · ").strip(), "n": 0}]
    # The last run's problems (0.82.0), one row each under the header's run line, masked when they were logged; the
    # page groups them by step and shows the fix apart (0.86.0: step, what and do beside the label).
    import variants
    index += [dict({"key": f"problem:{n}", "group": "problem", "label": variants.problem_line(row), "n": n},
                   **variants.problem_parts(row))
              for n, row in enumerate(run_problems(env), 1)]

    files = list(zip(FILES, (index, apps, steps, actions, login_rows, excluded, session_rows)))
    return files, checks, (f"{len(apps)} applications, {len(steps)} steps, {len(actions)} actions, "
                           f"{len(login_rows)} logins, {len(excluded)} excluded employers, {len(session_rows)} sessions")


FILES = ("index.json", "applications.json", "steps.json", "actions.json", "logins.json", "excluded.json",
         "sessions.json")
def seen_path(env):
    """Beside the tracker: the check lines of the last --check ({"at", "lines": [...]}), so the next one
    of the same day prints only the new ones. Not a record: no script reads it but this one."""
    return os.path.join(jobstore.records_dir(env), "dashboard-checks.json")


def seen_lines(env, today, path=None):
    """The lines --check kept earlier today, or None: no file, one that cannot be read or is not {"at", "lines"},
    or one kept on another day. With None every line is new and the file is written again, so a fault nobody fixed
    is printed once a day, never kept out of sight for ever. path: another file of the same shape (searches.py due
    keeps its held and outside-the-scope lines in searches-due.json, 0.64.0); default seen_path(env)."""
    try:
        with open(path or seen_path(env), encoding="utf-8-sig") as fh:
            kept = json.load(fh)
        lines = kept.get("lines")
        if str(kept.get("at") or "")[:10] != today or not isinstance(lines, list):
            return None
    except (OSError, ValueError, AttributeError):
        return None
    return [x for x in lines if isinstance(x, str)]


def keep_seen(env, now, lines, kept, path=None):
    """Write the lines of this --check, unless they are the ones kept today already (kept: seen_lines' answer).
    Returns "" or, for a write that failed, the error's name: the check is done either way, and never ends on it.
    path: as seen_lines'."""
    if kept is not None and lines == kept:
        return ""
    path = path or seen_path(env)
    import recordlib
    try:
        recordlib.write_file(path, json.dumps({"at": now.replace(microsecond=0).isoformat(), "lines": lines},
                                              ensure_ascii=False, indent=1))
    except OSError as e:  # write_file removed its tmp
        return type(e).__name__
    return ""


def questions_path(env):
    return env.path("QUESTIONS") if env.get("QUESTIONS") else os.path.join(env.home, "apply", "questions.json")


def questions_check(env):
    """The Questions page's line for --check: "" when it is up to date or the person has no questions file yet. Up
    to date: the records give the last build's files, and the last render's page is the one published (0.96.0)."""
    if not os.path.isfile(questions_path(env)):
        return ""
    import pages as pg
    record, _ = pg.read_pages(env)
    rendered = (record.get("rendered") or {}).get("questions")
    if rendered and rendered != record["pages"].get("questions"):
        return "the Questions page was rendered and not published -> pages.py render <out dir>, then publish it"
    # -X utf8: a child under -I writes the ANSI code page otherwise, and an employer's "ü" ends the read.
    res = subprocess.run(cli.child(os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.py"),
                                   "build", "--check", "--env", env.file), capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    out = (res.stdout or "").strip().splitlines()
    if res.returncode or not out:
        return f"questions.py build --check failed: {((res.stderr or '').strip().splitlines() or ['no output'])[-1]}"
    return "" if out[-1] == "the Questions page is up to date" else out[-1]


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        env_arg = args[i + 1]
        del args[i:i + 2]
    calendar = None
    if "--calendar" in args:
        i = args.index("--calendar")
        if i + 1 >= len(args):
            sys.exit("--calendar takes a saved file: a Google Calendar list_events answer (JSON, or lines)")
        try:
            with open(args[i + 1], encoding="utf-8-sig") as fh:
                calendar = calendar_file(fh.read())
        except (OSError, ValueError) as e:
            sys.exit(f"--calendar: {args[i + 1]} is not readable ({e})")
        del args[i:i + 2]
    flags, rest = {a for a in args if a.startswith("--")}, [a for a in args if not a.startswith("--")]
    every = "--all" in flags  # with --check only: every line, as the export prints them, and nothing written
    flags.discard("--all")
    if flags - {"--check"} or (every and "--check" not in flags):
        sys.exit(cli.usage(__doc__, __file__))
    if len(rest) != (0 if "--check" in flags else 1):
        sys.exit(cli.usage(__doc__, __file__))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # an employer's letter outside cp1252
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(env_arg, __file__)
    now = datetime.datetime.now()
    quiet = "--check" in flags and not every  # only the new lines
    files, checks, summary = build(env, now, calendar, log="--check" not in flags)
    # 0.96.0: the lines that name a page come first, and --check prints them at every call: each asks for a render.
    pages = []
    if "--check" in flags:
        import pages as pg
        for line in (pg.behind(env, files), questions_check(env)):
            if line:
                pages.append(line)
    checks = pages + checks
    if "--check" not in flags:
        out_dir = rest[0]
        os.makedirs(out_dir, exist_ok=True)
        for name, rows in files:  # each whole or not at all: a temporary file, then a replace
            try:
                recordlib.write_file(os.path.join(out_dir, name), json.dumps(rows, ensure_ascii=False, indent=1))
            except OSError as e:
                sys.exit(f"export: {name} was not written ({e.strerror or type(e).__name__})")
        print(f"{summary} -> {out_dir}")
    if not quiet:
        for line in checks:
            print("check:", line)
        print(f"check: {len(checks)} mismatches")
        return
    kept = seen_lines(env, now.date().isoformat())  # None: nothing kept today, so every line is new
    before = kept or []
    new = [line for line in checks if line not in before]
    for line in checks:
        if line in pages or line.startswith(EVERY_CALL) or line in new:
            print("check:", line)
    # A call without --calendar says nothing about the calendar: its lines stay kept for the next call with one.
    carried = [] if calendar is not None else [x for x in before if x.startswith("calendar: ") and x not in checks]
    failed = keep_seen(env, now, checks + carried, kept)
    if failed:
        print(f"check: the seen lines were not kept: {failed}")
    print(f"check: {len(checks)} mismatches ({len(new)} new, {len(checks) - len(new)} unchanged)")


if __name__ == "__main__":
    main()
