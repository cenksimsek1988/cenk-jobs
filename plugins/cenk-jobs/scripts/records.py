"""The shared records: a job's context, a few named lists, a batch of writes, and the check of every record file.

python -I records.py show <id> [<id> ...]
  what a session needs before it acts on a job, at most 8 lines a job: "<id> | <status> | <grade> | <employer> |
  <title>", then apply: (its link), pipeline: (stage and the next open step), todo: (kind and text), login: (the
  site and its state), questions: (the open question ids), folder:, cv: <variant> | letter: yes|none. A line with
  nothing to say is left out. Example: "J7 | to-apply | high | Acme | Staff Engineer".
python -I records.py q waiting | steps | outcomes | employer "<name>" | logins | stale
  a named list, tab-separated, at most 30 rows, then "<n> <name>": waiting (the jobs that wait on the person: id,
  status, kind, site, employer, title), steps (the coming hiring steps by date), outcomes (the processes ended in
  the last 14 days), employer (that employer's jobs, then its verdict), logins (the rows that need the person),
  stale (open jobs with no dated change for 7 days).
python -I records.py state [--write]
  the coordinator's hand-off from the records, at most 1,500 characters: what waits on the person (jobs by id), the
  next dated steps with employers, the open sessions; --write saves it as handoffs/job-search-coordinator.md in the
  main folder. Example line: "- J7 Acme: needs-person (essay)".
python -I records.py apply <file|-> [--session <id>] [--check]
  a batch of record writes, one action a line, quoted as in a shell (a backslash escapes: write a path with
  forward slashes); an empty line is skipped; "-" reads the lines from stdin. Every line is checked first: its
  action, its argument count, each job id (one tracker row), each status. A bad line is named and never stops the
  others. Example: "line 4: refused: no job J99 in the tracker". Then each accepted line runs its own command, in
  order; a STALE answer (exit 3) is run once more. What a line's command refuses is named the same way.
  Last line: "applied 7, refused 1, unchanged 2". applied: written, or printed for the coordinator; unchanged: the
  record already held what the line says. Before it: "pages behind" when a page row changed.
  --check: only the checks, nothing written: "checked 9, refused 1"; exit 1 when a line is bad.
  --session <id>: the coordinator's own id; its lock is refreshed once before the first write (sessions.py lock;
  refused: its line, nothing written, exit 1). A sub-session passes none: a fact that would be written, a learn
  and a weak line are the coordinator's, refused without it. Example: "line 3: refused: the master record: the
  coordinator's, a hand-off line applied with --session".
  Exit 0 when a line was applied or unchanged; 1 when every line was refused.
  A file whose first line fits no action, by its first word or its argument count (an older prose hand-off, an
  essay): "not a line file: read it by hand", exit 2, nothing changed; a first line that starts with an action is
  named before it. Example: "line 1: refused: open <job id> <status>".
  A file applied before, by the sha256 of its text in apply-ledger.jsonl beside the tracker ({sha, at, applied,
  refused, unchanged, mtime_ns}) and the file's own mtime: "already applied 2026-11-29 21:05: nothing changed", exit 0;
  a new file with the same text runs again. Lines from stdin are never in
  the ledger, nor is a file whose lines were only printed (ask, open, note, done): it prints them again. A refused
  line, once corrected, is applied alone from stdin: the corrected file would run its other lines again.
  The actions, each with the arguments of the command it stands for:
    set <id> <status> "<note>" [key=value ...]                       track.py set
    sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]    track.py sent (0.68.0)
    signed-in "<site>"                                               track.py signed-in (0.68.0)
    wait <id> <status> "<what>" [link=<url>] [login=<site>]          track.py wait
    todo <id> add <kind> "<text>" [key=value ...]                    track.py todo
    todo <id> done <n>|all|kind=<kind>|session=<id>                  track.py todo
    step <id> add|done|cancel|set ...                                track.py step
    outcome <id> <kind> <date> [key=value ...]                       track.py outcome
    login <site> <status> ["<note>"] [key=value ...]                 logins.py set
    log <step> <result> ["<note>"] [variant=<name>] [session=<id>]   usage.py log
    question <kind> "<text>" [key=value ...]                         questions.py add; its "<id> -> <jobs>" line
                                                                     is printed
    fact <key>=<value>                                               career_view.py set, when the master record
                                                                     holds the key; else printed: "fact <key>=
                                                                     <value>: no such key -> new-fact <key>=..."
                                                                     for a form_answers.<key>, "-> career_view.py
                                                                     set <key> ... --new-key" for any other. The
                                                                     value is the rest of the line, spaces kept
                                                                     (0.100.0). A profile key (person., private.,
                                                                     contacts.) takes no value and is only
                                                                     printed: "fact person.phone: the profile
                                                                     holds it"
    new-fact form_answers.<key>=<value>                              career_view.py set ... --new-key (0.100.0): a
                                                                     new answer key, the coordinator's; a key
                                                                     held is refused (a fact line changes it), and
                                                                     so is <skill>_years: years are years_<skill>
    learn "<fact>" [source=<name>]                                   career_view.py learn (0.95.0): a career fact
                                                                     with no key of its own, to the master record's
                                                                     learnings; its source the hand-off's name, else
                                                                     the --session id; the same fact again is
                                                                     unchanged. The coordinator's, as a fact: refused
                                                                     without --session. Example: learn "Led the move
                                                                     to Kafka at Acme, 2021" source=write-acme
  The hand-off lines (references/handoff.md):
    held <job id> "<tab title>" <link> draft=yes|no                  a to-do on the job: the title, the site's
                                                                     draft fact, the link (none when a to-do of
                                                                     the job names the title already); the row of
                                                                     the session named like the file (handoffs/
                                                                     <name>.md; else the --session row) gets
                                                                     tab=yes; no such row: "held <job id>: no
                                                                     session row -> sessions.py set <name> tab=yes"
    draft <job id> thread=<thread id> reply|withdrawal|application   a to-do "Send the draft: <kind> (thread <id>)"
    ask <job id> decision|essay|answer|account|code|other "<text>"   printed with the questions.py add line to run
    weak technical|behavioural|roadmap "<line>"                      appended to technical.md, screening.md or
                                                                     roadmap.md in INTERVIEW_LESSONS_DIR
    open <job id> <status>                                           compared with the tracker; a difference is
                                                                     printed: "open J7 needs-person: the tracker
                                                                     says submitted"
    note "<text>"                                                    printed
    done sent=<n> held=<n> asked=<n> open=<n>                        printed
  A held, draft or weak line the records already hold is unchanged, so an edited hand-off adds them once.
  Also printed: "fact <key>: replaced a value (the old one: career-history.jsonl)" when a fact took the place of
  another, and "line 3: dropped 2 to-do(s): ..." when a set removed the to-dos of a sent or ended job; "line 3: the
  note was cut to 120 characters (it had 163)" or "line 3: left out: ..." when an event's command cut a text or
  left out a key (0.68.0): the line is applied. A plan's text over its cap is that line's refusal alone.
  Never printed: a profile key's value, a pay figure (masked as on the dashboard, with the line's number), the
  value of a fact whose key names pay. A refused line shows its fault, never its text.
python -I records.py check [--env <job-search.env>]
  prints "check: <id>: ..." for each fault, then "check: <n> record faults"; exit 0. export_dashboard.py --check
  prints the same lines among its own. It reads every record file and writes none: safe on a copy of a folder.
python -I records.py datamap [--env <job-search.env>]
  the records folder (the folder of jobs.json) against the plugin's data-map.json, by cenk-base's datamap.py
  (0.122.0): "<check id> <count> <file> <key>" a line, then "check: <n> faults, <m> known"; counts and the map's
  names only, never a value or an id. EMPLOYER_CHECKS and CHANGES_LOG reach it where the env puts them. Exit 0 clean
  (known duplicates are the map's twice entries), 1 a fault, 2 no cenk-base datamap.py (CENK_BASE), or a folder
  still on jobs.json version 1 (normalize_records.py moves it). Writes nothing: safe on a copy and on the real folder.
python -I records.py archive [--reindex]
  the new layout (0.78.0): the ended jobs out of jobs.json into archive/<yyyy-mm>.jsonl (the month of the end
  date; one line a job: its row, its prep file's content, its end, the day) and archive/index.tsv: a row whose status
  is skipped, excluded, failed, closed or declined, and a submitted one whose outcome is older than 7 days, neither
  with a to-do or a hiring step to come; neither job of a same_as pair. Its prep file is removed once its line reads
  back equal. "archive: 7 job(s) moved (B1, ...); 0000-00 3, 2026-11 4"; a prep file no row and no line names is
  kept and named; an id on two lines keeps both, named. A job live and archived with different rows: neither is
  changed, named, exit 1 at the end. An index naming jobs that no month file holds: one line, exit 1, nothing
  written (put the month file back; to give the jobs up, remove the index by hand first). --reindex: the index made
  again from the month files alone (refused the same way). run.py finish runs it. A command that writes to an
  archived job (set, step, outcome, ...) takes it back among the live ones; one that leaves it unchanged does not.
  The old layout: "nothing to archive: the old layout keeps every job in the tracker", nothing written.
python -I records.py reopen <id>
  an archived job back among the live ones (its row, prep file and process as they were): "reopened J7: back among
  the live jobs (from archive/2026-11.jsonl)"; a live one: "J7 is live: nothing to reopen"; none: exit 1. The old
  layout: the line above, nothing written.
python -I records.py prep <id> keep
  the new layout (0.84.0): a live job's prep file taken as it is, after a write cut between it and jobs.json whose
  command is not known (the REFUSED line "J7: its prep file holds a change its row lacks"): its row's prep_hash set
  to the file's, one change-log line. "J7: prep file kept: ...; a row change of the cut command (a status, a note, a
  history line) is not there: look at the job". Refused in one line, exit 1, nothing written: no live job, a row
  naming no prep file, a file missing or held open, no JSON or not a prep file. A cut track.py regrade --apply
  run again on another day is refused (its prep holds the day): keep is its way out. "J7: its prep file gives its
  row's prep_hash: nothing to keep", exit 0. The old layout: "this folder holds no prep files ...", exit 1. The
  person's call: a run never runs it, it logs the REFUSED line as a problem.

Ids (one owner each; examples use made-up jobs). Rows with one fault share one line, which names up to 8 of them
and counts the rest, so a large tracker gives a few lines:
  <kind>    a record file that cannot be read: its rows count as none, the other checks go on (0.81.0). Example:
            "questions: apply/questions.json is no valid JSON (line 1 column 1)"; the old layout's tracker file
            missing: "tracker: apply/targets.json does not exist".
  shape     a key with spaces around it, a value of the wrong type or outside its vocabulary
            (templates/schemas/<kind>.schema.json), a PIPELINE key no reader knows. Example: "shape: tracker J7
            status: 'needs-jane' is not one of found, ..."
  sent      a submitted job with no applied date, or naming no CV (the redesign's rule: a sent job names both). A
            summary row (a split tracker, the new layout) that names no cv is looked up in its detail or prep file
            (0.74.0; before, split rows were left out of it).
  waits     a waiting job with no waits_on; a needs-* job with no to-do, open question or live session; an
            account-needed job with no site named; a wait or sign-in to-do naming a job board while the application
            is on the employer's own site (a board is the login only for its own form: Easy Apply, Indeed Apply).
  links     a question, session or PIPELINE entry naming a job the tracker does not have; a same_as or repeat_of
            naming nothing.
  dupes     one id on two tracker or LOGINS rows; the same employer and role sent twice with no repeat_of (one line
            per pair, with its command, up to 8 pairs).
  steps     a running process's step whose due date, else its date, passed with neither done nor cancelled nor not
            held (a take-home given on Monday and due Friday is not late on Tuesday); an older step whose done is
            only the word in its how (0.98.0: fix migrate_records.py --records-2). An ended process is left out: its
            past steps are history. Fix: track.py step <id> done|cancel|not-held <n> <date> (not-held: it never took
            place; the process waits for a new date).
  employer  a job not sent yet of an employer the records exclude.
  prep      the new layout (0.74.0): a prep file whose bytes no longer give its row's prep_hash, or a row naming one
            that does not exist. Example: "prep: 1 prep file(s) not matching the row's prep_hash: J7 -> a write cut
            short: run its command again, or records.py prep <id> keep; ...". There shape
            checks jobs.json's rows (templates/schemas/jobs.schema.json) in place of the tracker and PIPELINE.
            A prep file of an archived job (0.78.0: a sweep cut short) has its own line; one no row and no archive
            line names stays "prep files no row names".
  archive   the new layout's archive (0.78.0): one id live and archived (jobs.json wins), or live and archived with
            different rows; jobs in the index but in no month file; an id on two lines; an index that is not the
            month files' own; an archive file that cannot be read (the other checks go on with the live rows).
A line ends with the command that fixes it, where one does. Not here, by design: "pages behind" (export_dashboard.py
and questions.py compare what each page shows, so a write that changes no page row asks for no upload), and the
export's lines that read its merged logins or the page's rows (a sign-in with no LOGINS row, two rows for one site,
the to-do lines).
"""
import collections
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import loginlib  # noqa: E402
import recordlib as rl  # noqa: E402
from reposts import repeat_pairs  # noqa: E402
from trackerlib import (BOARD_NAME, ENDED_STAGE, ENDED_STATUS, ISO_DATE, ON_BOARD, PAGES_BEHIND,  # noqa: E402
                        PAY, STATUSES, TODO_KINDS, flat_jobs, login_of, no_pay, step_closed, step_done,
                        waits_on_person)
from trackerlib import CAPS, done_in_how, is_over, shorten  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

SHOWN = 8  # rows named on one line; the rest are counted


def listed(items, sep=", "):
    items = list(items)
    return sep.join(items[:SHOWN]) + (f" and {len(items) - SHOWN} more" if len(items) > SHOWN else "")


def record_store(env):
    return jobstore.open(env, read="record")  # the tracker: TRACKER must be set; PIPELINE unset: {}


def unreadable(env, kind, problem):
    """A record file that cannot be read, as check names it. Example: "questions: apply/questions.json is no valid
    JSON (line 1 column 1)"."""
    file = rl.shown(env, rl.path(env, kind))
    if isinstance(problem, json.JSONDecodeError):
        return f"{kind}: {file} is no valid JSON (line {problem.lineno} column {problem.colno})"
    if isinstance(problem, UnicodeDecodeError):
        return f"{kind}: {file} is not UTF-8 text"
    return f"{kind}: {file} cannot be read ({type(problem).__name__})"


def load_all(env, loaded=None, st=None, scope="all", faults=None):
    """{kind: data} of every record file; {} for a kind whose key is unset or whose file is missing. st: the store to
    read the tracker through (check passes its own, which sent() asks for a summary row's prep). A file that cannot
    be read (no JSON, not UTF-8, held, a folder) gives {} and its line in faults (0.81.0: it was a traceback)."""
    out = dict(loaded or {})
    st = st or record_store(env)
    for kind, (key, default) in rl.KINDS.items():
        if kind in ("changes", "career") or kind in out:  # the log and the master record have no row schema
            continue
        if kind == "jobs" and st.layout != "new":  # the old layout: no jobs.json is read (a folder of that name)
            continue
        try:
            out[kind] = st.tracker(scope=scope) if kind == "tracker" else st.pipeline(scope) if kind == "pipeline" \
                else rl.load(env, kind)[0] if env.get(key) or default is not None else {}
        except (OSError, ValueError) as problem:
            out[kind] = {}
            if faults is None:
                raise
            faults.append(unreadable(env, kind, problem))
        except SystemExit as problem:
            # The old layout's store ends a read of a tracker or PIPELINE that is no JSON in one line of its own:
            # check names it as any other record file and goes on. The new layout's faults are check's own to name.
            said = problem.code if isinstance(problem.code, str) else ""
            if faults is None or kind not in ("tracker", "pipeline") or not said or st.layout == "new":
                raise
            out[kind] = {}
            faults.append(f"{kind}: {said.split(': put it right')[0]}")
        if kind == "logins":  # either version of the file (loginlib): a version 2 file's rows in today's shape
            try:
                out[kind] = loginlib.content(env, out[kind], lambda: live_jobs(st))
            except SystemExit as problem:
                # loginlib's one line (an unknown version, a row that is no object or has no id, one stored id
                # twice): check names it as any other unreadable record file and goes on.
                said = problem.code if isinstance(problem.code, str) else ""
                if faults is None or not said:
                    raise
                out[kind] = {}
                faults.append(f"{kind}: {said.removesuffix(': nothing read')}")
    return out


def live_jobs(st):
    """The live rows; none when the tracker cannot be read (load_all named it)."""
    try:
        return st.jobs("live")
    except (OSError, ValueError, SystemExit):  # SystemExit: the store's one line for a file that is no JSON
        return []


def shape(records):
    # (kind, where with [n] as [], the message with its value taken out) -> [(row id, where, message, value)]
    groups = collections.defaultdict(list)
    for kind, data in records.items():
        sch = rl.schema(kind)
        checked = [(rid, row, False) for rid, row in rl.rows(kind, data).items()]
        if kind == "jobs" and data:  # jobs.json's own top level too (its rows below, once); a job may be named "top"
            checked.insert(0, ("top", data, True))
        for rid, row, top in checked:
            node = sch["$defs"]["company" if kind == "tracker" and rid.startswith("company:") else rl.ROW_DEF[kind]] \
                if not top else dict({k: v for k, v in sch.items() if k != "$defs"},
                                     properties=dict(sch["properties"], jobs={"type": "object"}))
            for where, message in rl.faults(row, node, sch, ""):
                where = where.strip()
                if kind == "tracker" and rid == "None" and (where, message) == ("", "has no id"):
                    continue  # every row with no id is one key here: no_id names them all
                value = re.search(r"'([^']*)'", message)
                bare = re.sub(r"'[^']*'", "<value>", message, count=1)
                groups[(kind, re.sub(r"\[\d+\]", "[]", where), bare)].append(
                    (rid, where, message, value.group(1) if value else None))
    out = []
    for (kind, where, bare), hits in sorted(groups.items()):
        fix = " -> track.py set <id> <the status meant>" if (kind, where) == ("tracker", "status") else ""
        if len(hits) == 1:
            rid, real, message, _ = hits[0]
            out.append(f"shape: {kind} {rid} {real + ': ' if real else ''}{message}{fix}")
            continue
        values = sorted({v for *_, v in hits if v is not None})
        named = f"; values {listed(repr(v) for v in values)}" if values else ""
        out.append(f"shape: {kind} {where + ': ' if where else ''}{bare}: {len(hits)} rows "
                   f"({listed(rid for rid, *_ in hits)}){named}{fix}")
    return out + no_id(records.get("tracker"))


def no_id(tracker):
    """The tracker's rows with no id (added by hand), in one line: their count and each one's employer and title,
    cut, or its place in the file when it has neither (0.83.0: one line "tracker None has no id", whatever their
    number). Example: "shape: tracker: 2 rows with no id: Acme Corp - Engineer; companies[3].jobs[1]"."""
    if not isinstance(tracker, dict):
        return []
    # Each list is one: on the old layout the store ends a tracker whose jobs, companies or a company's jobs is no
    # list before this is read (jobstore's line); on the new layout the form is built from jobs.json, lists only.
    places = [(f"jobs[{n}]", "", job) for n, job in enumerate(tracker.get("jobs") or [], 1)]
    for n, company in enumerate(tracker.get("companies") or [], 1):
        if isinstance(company, dict):
            places += [(f"companies[{n}].jobs[{k}]", str(company.get("name") or ""), job)
                       for k, job in enumerate(company.get("jobs") or [], 1)]
    named = []
    for place, employer, job in places:
        if isinstance(job, dict) and job.get("id") in (None, ""):
            employer = str(job.get("company") or employer).strip()[:30]
            title = str(job.get("title") or "").strip()[:40]
            named.append(" - ".join(p for p in (employer, title) if p) or place)
    return [f"shape: tracker: {len(named)} row{'s' if len(named) > 1 else ''} with no id: {listed(named, '; ')}"] \
        if named else []


def sent(jobs, st):
    out = []
    submitted = [j for j in jobs if j.get("status") == "submitted"]
    no_date = [j["id"] for j in submitted if not j.get("applied")]
    # A summary row's prep (cv_pdf) is in its detail or prep file: read only for a row that names no CV (0.74.0). A
    # detail file that is missing or broken leaves the row out, as split rows were before; the export says so itself.
    def held_cv(job):
        try:
            return st.held_prep(job).get("cv_pdf")
        except jobstore.UNREADABLE:
            return "unread"
    no_cv = [j["id"] for j in submitted if not (j.get("cv") or held_cv(j))]
    if no_date:
        out.append(f"sent: {len(no_date)} submitted with no applied date: {listed(no_date)} -> track.py set <id> "
                   "submitted \"\" applied=<date>")
    if no_cv:
        out.append(f"sent: {len(no_cv)} submitted naming no CV: {listed(no_cv)} -> track.py set <id> submitted \"\" "
                   "cv=<the CV sent>")
    return out


def named_jobs(row):
    """The job ids a question or session row names: its jobs list; another value names none (shape says it)."""
    held = row.get("jobs") if isinstance(row, dict) else None
    return [str(j) for j in held] if isinstance(held, list) else []


def waits(jobs, records):
    asked = {j for q in rl.rows("questions", records["questions"]).values() if isinstance(q, dict)
             and q.get("status") == "open" for j in named_jobs(q)}
    live = {j for s in rl.rows("sessions", records["sessions"]).values() if isinstance(s, dict)
            and s.get("state") != "done" for j in named_jobs(s)}
    gaps, nosite, boards = collections.defaultdict(list), [], []
    for job in jobs:
        status = job.get("status") or ""
        if not waits_on_person(status):
            continue
        held = job.get("waits_on") if isinstance(job.get("waits_on"), dict) else {}
        gap = ([] if held else ["no waits_on"]) + \
              (["no to-do"] if status != "account-needed" and not job.get("todo") and job["id"] not in asked
               and job["id"] not in live else [])
        if gap:
            gaps[(status, " and ".join(gap))].append(job["id"])
        named = [held.get("login") or ""] + [t.get("login") or "" for t in job.get("todo") or []
                                             if isinstance(t, dict) and t.get("kind") == "click"]
        board = next((n for n in named if BOARD_NAME.search(n) and not ON_BOARD.search(n)), "")
        if board and not ON_BOARD.search(job.get("platform") or ""):
            boards.append(f"{job['id']} ({board})")  # one line per job: the board line names its missing site
        elif status == "account-needed" and not login_of(job):
            nosite.append(job["id"])
    out = [f"waits: {status} with {gap}: {listed(ids)} -> track.py wait <id> "
           f"{status if status in ('account-needed', 'needs-captcha') else 'needs-person'} \"<what>\""
           for (status, gap), ids in sorted(gaps.items())]
    if nosite:
        out.append(f"waits: account-needed with no site named: {listed(nosite)} -> track.py wait <id> account-needed "
                   "\"<what>\" login=\"<platform> · <employer>\"")
    if boards:
        out.append(f"waits: a wait or sign-in to-do names a job board, but the application is on the employer's site: "
                   f"{listed(boards)} -> track.py wait <id> account-needed \"<what>\" login=<the employer's site>")
    return out


def links(jobs, records):
    ids, out = {j["id"] for j in jobs}, []
    for kind, fix in (("questions", ""), ("sessions", " -> sessions.py set <id> jobs=<ids>")):
        bad = []
        for rid, row in sorted(rl.rows(kind, records[kind]).items()):
            missing = [j for j in named_jobs(row) if j not in ids]
            if missing:
                bad.append(f"{rid} ({', '.join(missing)})")
        if bad:
            out.append(f"links: {len(bad)} {kind[:-1]}(s) naming jobs not in the tracker: {listed(bad, '; ')}{fix}")
    entries = rl.rows("pipeline", records["pipeline"])
    strays = sorted(p for p in entries if p not in ids)
    if strays:
        out.append(f"links: PIPELINE entries of no tracker job: {listed(strays)}")
    shared = [f"{pid} ({entry['same_as']})" for pid, entry in sorted(entries.items())
              if isinstance(entry, dict) and entry.get("same_as")
              and (not isinstance(entry["same_as"], str) or entry["same_as"] not in entries)]
    if shared:
        out.append(f"links: same_as naming no PIPELINE entry: {listed(shared)}")
    repeats = [f"{j['id']} ({j['repeat_of']})" for j in jobs if j.get("repeat_of") and j["repeat_of"] not in ids]
    if repeats:
        out.append(f"links: repeat_of naming no tracker job: {listed(repeats)}")
    return out


def dupes(jobs, records):
    out = []
    twice = sorted(i for i, n in collections.Counter(j["id"] for j in jobs).items() if n > 1)
    if twice:
        out.append(f"dupes: one id on two tracker rows: {listed(twice)}")
    rows = records["logins"].get("logins") if isinstance(records["logins"], dict) else None
    logins = collections.Counter(r.get("id") for r in rows or [] if isinstance(r, dict))
    again = sorted(str(i) for i, n in logins.items() if n > 1)
    if again:
        out.append(f"dupes: one id on two LOGINS rows: {listed(again)} -> keep one with the latest check")
    pairs = [(first, job) for first, job in repeat_pairs(jobs, records["pipeline"],
                                                         rl.rows("offers", records.get("offers") or {}))
             if job.get("repeat_of") != first]
    for first, job in pairs[:SHOWN]:
        out.append(f"dupes: the same employer and role twice: {first} and {job['id']} {job.get('company') or ''} "
                   f"\"{(job.get('title') or '')[:60]}\" -> track.py set {job['id']} {job.get('status') or 'submitted'} "
                   f"\"\" repeat_of={first}")
    if len(pairs) > SHOWN:
        rest = [f"{job['id']} (of {first})" for first, job in pairs[SHOWN:]]
        out.append(f"dupes: {len(rest)} more of the same employer and role: {listed(rest)} -> track.py set <id> "
                   "<its status> \"\" repeat_of=<the earlier id>")
    return out


def steps(pipeline, today):
    late, worded = [], []
    for pid, entry in sorted(rl.rows("pipeline", pipeline).items()):
        if not isinstance(entry, dict) or entry.get("stage") in ENDED_STAGE:
            continue  # an ended process: its past steps are history
        for n, step in enumerate(entry.get("steps") or [], 1):
            if not isinstance(step, dict) or step_closed(step) in ("cancelled", "not held"):
                continue
            if step_done(step):
                continue
            if done_in_how(step):  # 0.98.0: open until --records-2 moves the word to its done
                worded.append(f"{pid} step {n}")
                continue
            # The due date first: a take-home given on Monday and due Friday is not late on Tuesday.
            due, day = str(step.get("due") or "")[:10], str(step.get("date") or "")[:10]
            when = due or day
            if when and when < today:
                late.append(f"{pid} step {n} \"{step.get('name') or ''}\" {'due' if due else 'on'} {when}")
    out = []
    if late:
        out.append(f"steps: {len(late)} past step(s) not done: {listed(late, '; ')} -> track.py step <id> done <n> "
                   "<date>, cancel <n>, or not-held <n> <date> (it never took place)")
    if worded:
        out.append(f"steps: {len(worded)} step(s) done only in its how text: {listed(worded)} -> "
                   "migrate_records.py --records-2 (references/migrate.md)")
    return out


TIME = re.compile(r"\d{1,2}:\d{2}")  # a step's time as track.py step takes it: HH:MM[-HH:MM]


def no_event(env, pipeline, today, now=""):
    """[(job id, n, name, date, time)] of every step with a confirmed date and time from now on (today, and now: its
    HH:MM, a step of today whose time passed left out) and no calendar event recorded on it (its "event", track.py
    step ... event=): not proposed, not closed, its process running (0.88.0). [] when CALENDAR is self: the person
    keeps the calendar. run.py checks' list (each a line, a problem and a Claude to-do); no line of check: the
    export's own calendar lines compare the live calendar. Example: J7 step 1 "Interview" 2026-12-05 10:00, booked
    with no event."""
    import choices
    try:
        if choices.value(env, "CALENDAR")[0] != "auto":
            return []
    except SystemExit:  # a CALENDAR no choice takes: choices.py show names it; no step is judged by a guess
        return []
    out = []
    for pid, entry in sorted(rl.rows("pipeline", pipeline).items()):
        if not isinstance(entry, dict) or entry.get("stage") in ENDED_STAGE:
            continue
        for n, step in enumerate(entry.get("steps") or [], 1):
            if not isinstance(step, dict) or step.get("proposed") or step.get("event") or step_closed(step):
                continue
            day, at = str(step.get("date") or "")[:10], str(step.get("time") or "")
            if ISO_DATE.fullmatch(day) and day >= today and TIME.match(at) \
                    and not (day == today and now and TIME.match(at).group(0).zfill(5) < now):
                out.append((pid, n, str(step.get("name") or ""), day, at))
    return out


def employer(env, jobs, pipeline):
    import employerlib as el
    try:
        excluded = el.excluded_list(env, jobs, pipeline)
    except SystemExit as problem:
        # employerlib ends in one line on a rules or checks file that is no JSON, or no object: that is named here.
        said = problem.code if isinstance(problem.code, str) else ""
        kind = re.search(r"is not readable JSON \((\w+)\)$", said)
        if kind or said.endswith("is no JSON object"):
            why = kind.group(1) if kind else "no JSON object"
            return [f"employer: the employer rules cannot be read ({why}): nothing compared"]
        return []  # no employer rules set: nothing to compare with
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as problem:  # a broken rules file (0.81.0)
        return [f"employer: the employer rules cannot be read ({type(problem).__name__}): nothing compared"]
    out, open_jobs = [], [j for j in jobs if (j.get("status") or "") not in ("submitted",) + ENDED_STATUS]
    for row in excluded:
        names = row.get("names") or [row["id"]]
        group = row["employer"].endswith(" and its group")
        # One employer by el.same (0.81.1): a part in brackets alone never joins two ("Acme (agency)", "Beta (agency)").
        hits = [j["id"] for j in open_jobs if any(el.same(j.get("company") or "", n) for n in names)
                or (group and el.covered_by(j.get("company") or "", names))]
        if hits:
            since = f", since {row['since']}" if row.get("since") else ""
            out.append(f"employer: {row['id']} is excluded ({row['by']}{since}), not sent yet: {listed(hits)} "
                       f"-> track.py set <id> excluded \"employer excluded: {row['id']}\"")
    return out


def prep(env, data):
    """The new layout's prep files (0.74.0): a row naming one that does not exist, or one whose bytes no longer give
    the row's prep_hash (changed by hand, or a write cut short)."""
    import newlayout as nl
    folder = os.path.dirname(jobstore.jobs_path(env))
    changed, missing, unread = [], [], []
    for job_id, row in sorted(rl.rows("jobs", data).items()):
        want = row.get("prep_hash") if isinstance(row, dict) else None
        if not want:
            continue
        try:
            with open(nl.prep_path(folder, job_id), "rb") as fh:
                got = nl.digest(fh.read())
        except FileNotFoundError:
            missing.append(job_id)
            continue
        except OSError as problem:
            unread.append(f"{job_id} ({type(problem).__name__})")
            continue
        if got != want:
            changed.append(job_id)
    out = []
    if changed:
        out.append(f"prep: {len(changed)} prep file(s) not matching the row's prep_hash: {listed(changed)} -> "
                   "a write cut short: run its command again, or records.py prep <id> keep; a hand edit: put the file "
                   "back")
    if missing:
        out.append(f"prep: {len(missing)} row(s) naming a prep file that does not exist: {listed(missing)}")
    if unread:
        out.append(f"prep: {len(unread)} prep file(s) not readable: {listed(unread)}")
    # jobs.json version 2 (0.120.0): a side file whose bytes do not give the index's hash, one no row names.
    import layoutv2
    try:
        with open(jobstore.jobs_path(env), "rb") as fh:
            out.extend(f"layout: {line}" for line in layoutv2.side_faults(folder, fh.read()))
    except OSError:
        pass
    # A prep file no row names (0.77.0): a write took the job's prep away (role, reopen) or an add was cut before
    # jobs.json. Nothing reads it; nothing deletes it; the next write of a prep for that id replaces it.
    named = {job_id for job_id, row in rl.rows("jobs", data).items() if isinstance(row, dict) and row.get("prep_hash")}
    try:
        files = sorted(n[:-len(".json")] for n in os.listdir(os.path.join(folder, nl.PREP_DIR)) if n.endswith(".json"))
    except (FileNotFoundError, NotADirectoryError):  # no prep folder: no prep file
        files = []
    except OSError as problem:
        files = []
        out.append(f"prep: the prep folder cannot be read: {type(problem).__name__}")
    # The archive (0.78.0): a prep file of an archived job (a sweep cut after jobs.json: equal to its line; a take-back
    # cut after its prep file: another content); one id live and archived (a cut: jobs.json wins), or live and
    # archived with different rows (two jobs under one id); an index naming jobs no month file holds; an id on two
    # lines; an index that is not the month files' own.
    try:
        index, by_month = nl.read_index(folder), nl.read_months(folder)
    except SystemExit as fault:
        index, by_month = [], {}
        out.append(f"archive: {fault}")
    stored = {i: r for i, r in rl.rows("jobs", data).items() if isinstance(r, dict)}
    first = {}
    for month in sorted(by_month):
        for line in by_month[month]:
            first.setdefault(line["id"], line)
    archived = set(first) | {r["id"] for r in index}
    live = set(stored)
    of_archived = [n for n in files if n not in named and n in archived and n not in live]
    equal = [n for n in of_archived if n in first and nl.removable(folder, n, first[n])]
    differ = [n for n in of_archived if n not in equal]
    if equal:
        out.append(f"prep: {len(equal)} prep file{'s' if len(equal) != 1 else ''} of archived jobs: "
                   f"{listed(equal)} -> left by a sweep cut short: records.py archive removes each once its "
                   "line reads back equal")
    if differ:
        out.append(f"prep: {len(differ)} prep file{'s' if len(differ) != 1 else ''} of archived jobs differ from "
                   f"their lines: {listed(differ)} -> a take-back cut short: run its command again")
    lines = [line for month in sorted(by_month) for line in by_month[month]]
    apart = sorted({ln["id"] for ln in lines if ln["id"] in live and not nl.related(ln["row"], stored[ln["id"]])})
    both = sorted((archived & live) - set(apart))
    if both:
        out.append(f"archive: {len(both)} job(s) both live and archived: {listed(both)} -> a sweep or a take-back cut "
                   "short; jobs.json wins: records.py archive drops their lines")
    if apart:
        out.append(f"archive: {len(apart)} job(s) live and archived with different rows: {listed(apart)} -> two jobs "
                   "under one id, or an index that was lost: compare them by hand, keep the right one, remove the "
                   "other by hand (its row in jobs.json, or its line in the month file), then records.py archive "
                   "--reindex")
    lost = nl.lost_ids(index, by_month, live)
    if lost:
        out.append(f"archive: {len(lost)} job(s) in the index but in no month file: {listed(sorted(lost))} "
                   f"({', '.join(sorted(set(lost.values())))}) -> put the month file back from its last good copy")
    twice = nl.twice(by_month)
    if twice:
        out.append(f"archive: {len(twice)} id(s) on two archive lines: {listed(twice)} -> kept as they are: compare "
                   "them by hand")
    if not lost and (by_month or index) and nl.index_text(nl.index_of(by_month)) != nl.index_text(index):
        out.append("archive: the index is not the month files' own -> records.py archive --reindex")
    files = [n for n in files if n not in of_archived]
    orphans = [n for n in files if n not in named]
    if orphans:
        out.append(f"prep: {len(orphans)} prep file{'s' if len(orphans) != 1 else ''} no row names: {listed(orphans)} "
                   "-> left by a write that took the job's prep away, or by an add cut short; nothing reads them")
    return out


def check(env, today=None, loaded=None):
    """The fault lines, each "<id>: ...". loaded: {kind: data} already read by the caller."""
    today = today or datetime.date.today().isoformat()
    st = record_store(env)
    unread, bad, gone = [], [], []
    if st.layout != "new" and "tracker" not in (loaded or {}) and env.get("TRACKER") \
            and not os.path.isfile(rl.path(env, "tracker")):
        gone.append(f"tracker: {rl.shown(env, rl.path(env, 'tracker'))} does not exist")  # it read as no job (0.81.0)
    try:
        try:
            records = load_all(env, loaded, st, faults=bad)
        except jobstore.RowShape:
            raise
        except SystemExit as fault:
            if st.layout != "new" or not str(fault.code or "").startswith(jobstore.nl.ARCHIVE_DIR + "/"):
                raise
            # An archive file that cannot be read (0.78.0): named, and the other checks go on with the live rows.
            unread.append(f"archive: {fault.code}")
            bad = []
            records = load_all(env, loaded, record_store(env), "live", faults=bad)
    except jobstore.RowShape as fault:
        # The new layout (0.77.0): a row whose parts the read cannot map is named by its schema (shape), and the read's
        # own line; the other checks need the rows read.
        data = rl.load(env, "jobs")[0]
        return shape({"jobs": data}) + prep(env, data) + [f"shape: {fault}; the other checks wait until it reads"]
    # A row with no id (added by hand) is shape's line; the other checks read the rows that have one (0.81.0).
    jobs = [j for j in flat_jobs(records["tracker"]) if isinstance(j, dict) and j.get("id")]
    # The new layout: its files are jobs.json and the prep files; the tracker and PIPELINE are the form made of them.
    new = st.layout == "new"
    files = {k: v for k, v in records.items() if not (new and k in ("tracker", "pipeline"))}
    archive = prep(env, records["jobs"]) if new else []
    # A month file the index names that is gone: its own line ("in the index but in no month file") says it.
    lost = any("in the index but in no month file" in a for a in archive)
    unread = [u for u in unread if u not in archive and not (lost and "does not exist" in u)]
    return (gone + bad + shape(files) + unread + archive + sent(jobs, st) + waits(jobs, records)
            + links(jobs, records) + dupes(jobs, records) + steps(records["pipeline"], today)
            + employer(env, jobs, records["pipeline"]))


# --- datamap: the records folder against data-map.json (0.122.0) -------------------------------------------------------
DATA_MAP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-map.json"))


def datamap(env):
    """Runs cenk-base's datamap.py check on the records folder; returns its exit code (2 when it cannot run)."""
    base = os.environ.get("CENK_BASE", "").strip()
    tool = os.path.join(base, "lib", "datamap.py") if base else ""
    if not tool or not os.path.isfile(tool):
        print("datamap: cenk-base's lib/datamap.py is not there (CENK_BASE unset, or cenk-base older than 0.6.0): "
              "update cenk-base and start a new session", file=sys.stderr)
        return 2
    jobs = jobstore.jobs_path(env)
    folder = os.path.dirname(jobs)
    try:
        with open(jobs, encoding="utf-8-sig") as fh:
            version = json.load(fh).get("version")
    except (OSError, ValueError, AttributeError):
        version = None
    if version != 2:
        print(f"datamap: {rl.shown(env, jobs)} is not jobs.json version 2: move it first (normalize_records.py plan, "
              "then apply)", file=sys.stderr)
        return 2
    at = []
    for name, kind in (("employer-checks", "employer-checks"), ("changes", "changes")):
        try:
            at += ["--at", f"{name}={rl.path(env, kind)}"]
        except SystemExit:  # a required key that is not set: the map's own path stands
            pass
    done = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", tool, "check", DATA_MAP, "--root", folder, *at],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


# --- apply: a batch of record writes, one action a line -------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
FORMS = {  # an action and its line, as a refusal shows it
    "set": 'set <id> <status> ["<note>"] [key=value ...]',
    "sent": 'sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]',
    "signed-in": 'signed-in "<site>"',
    "wait": 'wait <id> needs-person|needs-captcha|account-needed "<what>" [link=<url>] [login=<site>] '
            "[question=<question id>]",
    "todo": 'todo <id> add <kind> "<text>" [key=value ...] | todo <id> done <n>|all|kind=<kind>|session=<id>',
    "step": 'step <id> add name="<step>" date=<date> [key=value ...] | step <id> done|cancel|not-held <n> [<date>] | '
            "step <id> answered <n> mail|link|form|portal [<date>] | step <id> set <n> key=value ...",
    "outcome": "outcome <id> rejected|closed|declined|withdrawn <date> [key=value ...]",
    "login": 'login <site> <status> ["<note>"] [key=value ...]',
    "log": 'log <step> <result> ["<note>"] [variant=<name>] [session=<id>]',
    "question": 'question fact|job|decision|general "<text>" [key=value ...]',
    "fact": "fact <key>=<value>",
    "new-fact": "new-fact form_answers.<key>=<value>",
    "learn": 'learn "<fact>" [source=<name>]',
    "held": 'held <job id> "<tab title>" <link> draft=yes|no',
    "draft": "draft <job id> thread=<thread id> reply|withdrawal|application",
    "ask": 'ask <job id> decision|essay|answer|account|code|other "<text>"',
    "weak": 'weak technical|behavioural|roadmap "<line>"',
    "open": "open <job id> <status>",
    "note": 'note "<text>"',
    "done": "done sent=<n> held=<n> asked=<n> open=<n>",
}
PRINTED = ("ask", "open", "note", "done")  # these lines write nothing: no lock is needed for them
PROFILE_KEYS = ("person", "private", "contacts")  # the profile's own: a line names such a key, never its value
PAY_KEY = re.compile(r"(?i)(^|[._])(pay|salary|rate|wage|compensation)([._]|$)")
ASK_ADD = {  # an ask line's kind: the questions.py add line the coordinator runs ("..." stands for the text)
    "decision": 'job "..." job={id} options="<value:Label|value:Label>"',
    "essay": 'job "..." job={id}',
    "answer": 'fact "..." key=<answer key> job={id}',
    "account": 'general "..." job={id}',
    "code": 'general "..." job={id}',
    "other": 'general "..." job={id}',
}
DRAFT_KINDS = ("reply", "withdrawal", "application")
WEAK_FILES = {"technical": "technical.md", "behavioural": "screening.md", "roadmap": "roadmap.md"}
DONE_KEYS = ("sent", "held", "asked", "open")
JOB_ID = re.compile(r"[A-Z][0-9A-Za-z]*\d[0-9A-Za-z]*")  # a job id's shape: J3, P1a2b3c4d
COORDINATORS = "{what}: the coordinator's, a hand-off line applied with --session"


def line_fault(words, known):
    """Why a line is refused, "" when its shape is right: the action, the argument count, each job id (one tracker
    row), each status. known: {job id: its tracker rows}. What only the command can judge (a step's number, a key
    it does not take) is that command's own refusal when the line runs."""
    action, a = words[0], words[1:]
    pay_line = bool(PAY.search(" ".join(words)))

    def shown(word):
        # A word the fault names: a figure of a line that holds pay is masked, as any pay figure (never its text).
        return "[private]" if pay_line and re.search(r"\d", word) else repr(no_pay(word)[:30])

    if action not in FORMS:
        return f"no action {shown(action)}"
    if "--env" in a:
        return "--env is no argument of a line"
    form = FORMS[action]

    def job(job_id):
        rows = known.get(job_id, 0)
        return "" if rows == 1 else f"job {job_id} is on {rows} tracker rows" if rows else \
            f"no job {job_id} in the tracker"

    def status(word):
        return "" if word in STATUSES else f"no status {shown(word)}"

    def pairs(items, keys=None):
        return all(key and eq and (keys is None or key in keys) for key, eq, _ in (i.partition("=") for i in items))

    if action == "set":
        # An event's line (submitted or an ending) naming a job is passed on whatever follows: track.py leaves out
        # what it cannot take and names it (0.68.0).
        if len(a) >= 2 and a[1] in STATUSES and is_over(a[1]) and not job(a[0]):
            return ""
        return form if len(a) < 2 or not pairs(a[3:]) else job(a[0]) or status(a[1])
    if action == "sent":  # a sent line: its first word after sent is a job id; the rest is the command's
        # 0.101.0: an id the tracker lacks is refused by name ("no job J99 in the tracker") and the file's other lines
        # run; any other word is prose ("sent yesterday"), as before.
        return job(a[0]) if a and (known.get(a[0]) or JOB_ID.fullmatch(a[0])) else form
    if action == "signed-in":
        return "" if len(a) == 1 and a[0].strip() else form
    if action == "wait":
        if len(a) < 3 or not a[2].strip() or not pairs(a[3:], ("link", "login", "question")):
            return form
        return job(a[0]) or ("" if a[1] in rl.WAITING else f"no waiting status {shown(a[1])}")
    if action == "todo":
        if not (len(a) >= 4 and a[1] == "add" and a[3].strip() and pairs(a[4:]) or len(a) == 3 and a[1] == "done"):
            return form
        return job(a[0]) or ("" if a[1] == "done" or a[2] in TODO_KINDS else f"no to-do kind {shown(a[2])}")
    if action == "step":
        right = (len(a) >= 3 and a[1] == "add" and pairs(a[2:])
                 or len(a) in (3, 4) and a[1] in ("done", "cancel", "not-held") and a[2].isdigit()
                 and all(ISO_DATE.fullmatch(day) for day in a[3:])
                 or len(a) in (4, 5) and a[1] == "answered" and a[2].isdigit()  # 0.88.0: the channel, its day
                 and a[3] in ("mail", "link", "form", "portal") and all(ISO_DATE.fullmatch(day) for day in a[4:])
                 or len(a) >= 4 and a[1] == "set" and a[2].isdigit() and pairs(a[3:]))
        return job(a[0]) if right else form
    if action == "outcome":
        if len(a) < 3 or not ISO_DATE.fullmatch(a[2]) or not pairs(a[3:]):
            return form
        return job(a[0]) or ("" if a[1] in ENDED_STAGE + ("withdrawn",) else f"no outcome {shown(a[1])}")
    if action == "login":
        if len(a) < 2 or not pairs(a[3:]):
            return form
        return "" if a[1] in rl.vocabulary("logins", "status") else f"no login status {shown(a[1])}"
    if action == "log":
        return "" if len(a) >= 2 else form
    if action == "question":
        if len(a) < 2 or not a[1].strip():
            return form
        if a[0] not in rl.vocabulary("questions", "kind"):
            return f"no question kind {shown(a[0])}"
        return next((job(i[4:]) for i in a[2:] if i.startswith("job=") and job(i[4:])), "")
    if action == "fact":
        key, eq, value = (a[0] if len(a) == 1 else "").partition("=")
        if not key or "" in key.split(".") or any(c.isspace() for c in key):  # a key never holds a space (0.100.0)
            return form
        if key.split(".")[0] in PROFILE_KEYS:  # never echoed with its value
            return f"fact {key}: a profile key takes no value here (profilelib.py set writes it)" if eq else ""
        return "" if value.strip() else form
    if action == "new-fact":  # 0.100.0: a new answer key, the only new key a line makes
        key, eq, value = (a[0] if len(a) == 1 else "").partition("=")
        names = key.split(".")
        if not (eq and value.strip() and len(names) == 2 and names[0] == "form_answers"
                and re.fullmatch(r"[a-z][a-z0-9_]*", names[1])):
            return form
        if names[1].endswith("_years"):
            return f"years are years_<skill>: form_answers.years_{names[1][:-len('_years')]}"
        return ""
    if action == "learn":  # 0.95.0: a career fact with no key of its own
        if not a or not a[0].strip() or len(a) > 2 or len(a) == 2 and not re.fullmatch(r"source=\S.*", a[1]):
            return form
        import careerlib  # as fact does: only a learn line needs it
        return careerlib.learning_fault(a[0])
    if action == "held":
        if len(a) != 4 or not a[1].strip() or not re.match(r"https?://", a[2]) or a[3] not in ("draft=yes", "draft=no"):
            return form
        return job(a[0])
    if action == "draft":
        return job(a[0]) if len(a) == 3 and re.fullmatch(r"thread=\S+", a[1]) and a[2] in DRAFT_KINDS else form
    if action == "ask":
        return job(a[0]) if len(a) == 3 and a[1] in ASK_ADD and a[2].strip() else form
    if action == "weak":
        return "" if len(a) == 2 and a[0] in WEAK_FILES and a[1].strip() else form
    if action == "open":
        return form if len(a) != 2 else job(a[0]) or status(a[1])
    if action == "note":
        return "" if len(a) == 1 and a[0].strip() else form
    given = dict(i.partition("=")[::2] for i in a)  # done
    return "" if len(a) == 4 and sorted(given) == sorted(DONE_KEYS) and all(v.isdigit() for v in given.values()) \
        else form


def run_script(env, script, *more, timeout=None):
    """One of the plugin's commands as a subprocess on this env file, so a line's write stays on the tested path.
    A STALE answer (exit 3: another command wrote the file meanwhile) is run once more, on the new file. --env
    comes first: every script takes the first one, so a line can name no other folder. timeout: the seconds a run
    may take (None: no limit, as apply calls it); one that takes longer is ended, and subprocess.TimeoutExpired
    is the caller's to catch (run.py)."""
    cmd = cli.child(os.path.join(HERE, script), "--env", env.file, *more)
    how = dict(capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
               timeout=timeout)
    res = subprocess.run(cmd, **how)
    if res.returncode == rl.STALE_EXIT:
        res = subprocess.run(cmd, **how)
    return res


def said(res):
    """The line of a failed command that says why: its first one, or a traceback's last; a pay figure masked."""
    lines = [ln.strip() for ln in (res.stderr.strip() or res.stdout.strip()).splitlines() if ln.strip()]
    if not lines:
        return f"exit {res.returncode}"
    return no_pay(lines[-1] if any(ln.startswith("Traceback") for ln in lines) else lines[0])[:200]


def echoed(text, n):
    """A line's own text as apply prints it: a pay figure masked, then the line that holds the whole."""
    return no_pay(text) + (f" (line {n})" if PAY.search(text) else "")


class Batch:
    """The run of a file's accepted lines, each through its own command: applied, unchanged or refused."""

    def __init__(self, env, name, session, st):
        self.env, self.name, self.session = env, name, session
        self.behind = False  # a command printed "pages behind" for a change it made
        self.out = ""  # what the last command printed
        self.printed = False  # the last line was only printed: no record took it
        self.st = st  # the store the lines were checked against: a split row's detail file comes from its rows

    def marks(self, kinds, job_id):
        """The fingerprints of the files a line's command may write: a line that moves none changed nothing."""
        files = self.st.files((), job_id)
        for kind in kinds:
            try:
                files += self.st.files((kind,))
            except SystemExit:  # a key the env file lacks: the command says so
                continue
        return [rl.fingerprint(f) for f in files if f]

    def command(self, n, script, args, kinds, job_id=""):
        """Run one line's command. kinds: the record files it may write; None: it always writes (a log row)."""
        before = self.marks(kinds, job_id) if kinds else None
        res = run_script(self.env, script, *args)
        self.out = res.stdout
        if res.returncode:
            print(f"line {n}: refused: {said(res)}")
            return "refused"
        changed = kinds is None or self.marks(kinds, job_id) != before
        self.behind = self.behind or (changed and PAGES_BEHIND in res.stdout)
        for said_line in res.stdout.splitlines():
            if changed and said_line.startswith("dropped "):  # track.py set: the to-dos a sent or ended job lost
                print(f"line {n}: {no_pay(said_line.strip())[:200]}")
            # An event's text cut at its cap, or a key it left out (0.68.0): the record was written, and says so.
            if " was cut to " in said_line or said_line.startswith("left out: "):
                print(f"line {n}: {no_pay(said_line.strip())[:200]}")
        return "applied" if changed else "unchanged"

    def job(self, job_id):
        """The job's row as the tracker holds it now; {} when it is gone since the check."""
        try:  # read again at each call: a line's command wrote; an archived job by the index (0.78.0)
            return jobstore.open(self.env, read="record").job(job_id) or {}
        except (SystemExit, ValueError, AttributeError, TypeError):
            return {}

    def todos(self, job_id):
        """The texts of the job's to-dos, as the tracker holds them now."""
        return [str(t.get("text") or "") for t in self.job(job_id).get("todo") or [] if isinstance(t, dict)]

    def session_row(self):
        """The sessions-record row of the session whose hand-off this is: the one named like the file
        (handoffs/<name>.md), else the one --session names; None when the record holds neither."""
        try:
            rows = rl.load(self.env, "sessions", {})[0].get("sessions") or []
        except (SystemExit, ValueError, AttributeError):
            rows = []
        rows = [s for s in rows if isinstance(s, dict) and s.get("id")]
        return next((s for s in rows if self.name and s.get("name") == self.name), None) \
            or next((s for s in rows if self.session and s["id"] == self.session), None)

    def fact(self, n, line, pair, new=False):
        """A fact line, or with new a new-fact line (0.100.0): a form_answers key the record does not hold yet."""
        key, _, value = pair.partition("=")
        self.printed = True  # until the line reaches its command
        if key.split(".")[0] in PROFILE_KEYS:
            print(f"fact {key}: the profile holds it")
            return "applied"
        if key == "meta" or key.split(".")[:2] == ["meta", "schema"]:
            print(f"line {n}: refused: meta.schema is set by career_view.py migrate only")
            return "refused"
        try:  # a missing file is no record either: it read as {} and every key as "no such key" (0.81.0)
            holder = rl.load(self.env, "career", None)[0] if os.path.isfile(rl.path(self.env, "career")) else None
        except (SystemExit, OSError, ValueError):
            holder = None
        if not isinstance(holder, dict):
            print(f"line {n}: refused: no readable master record (MASTER_RECORD)")
            return "refused"
        import careerlib
        try:
            names = key.split(".")
            if careerlib.schema_of(holder) == 2 and names[0] == "form_answers" and len(names) == 2:
                # At schema 2 form_answers.<key> names answers.<key>, as career_view.py set reads it.
                held, _, entry = careerlib.stored_answer(holder, names[1])
                holder = {"form_answers": {names[1]: entry}} if held else {}
        except SystemExit as shape:
            print(f"line {n}: refused: {shape}")
            return "refused"
        held = True
        for part in key.split("."):
            if not isinstance(holder, dict) or part not in holder:
                held = False
                break
            holder = holder[part]
        answer = len(key.split(".")) == 2 and key.startswith("form_answers.")
        if new and held:
            print(f"line {n}: refused: {key} is held: a fact line changes it")
            return "refused"
        if not held and not new:
            shown = f"fact {key}=<line {n}>" if PAY_KEY.search(key) else echoed(line, n)
            route = f"new-fact {key}=..." if answer else f"career_view.py set {key} ... --new-key"
            print(f"{shown}: no such key -> {route}")
            return "applied"
        if not self.session:
            print(f"line {n}: refused: {COORDINATORS.format(what='the master record')}")
            return "refused"
        self.printed = False
        if new:
            return self.command(n, "career_view.py", ["set", key, value, "--new-key"], ("career",))
        result = self.command(n, "career_view.py", ["set", key, value], ("career",))
        # 0.97.0: said only when an old text was there and differs (seen 13 Dec 2026: a pending entry with no value,
        # and an unchanged one, were reported as replaced).
        if isinstance(holder, dict):  # record 2 keeps the text under value, record 1 under answer
            old = holder.get("value") if "value" in holder else holder.get("answer")
        else:
            old = holder
        old = old if isinstance(old, str) else "" if old in (None, [], {}) else json.dumps(old, ensure_ascii=False)
        if result == "applied" and old.strip() and " ".join(old.split()) != " ".join(str(value).split()):
            print(f"fact {key}: replaced a value (the old one: career-history.jsonl)")
        return result

    def held(self, n, job_id, title, link, draft):
        # A held form is a fact: its to-do is this script's text, shortened to the to-do's cap (0.68.0).
        text = shorten(f"{title.strip()} (the site keeps a draft: {draft.partition('=')[2]})", CAPS["to-do"])
        row, result = self.session_row(), "unchanged"
        # The session names a held form in a to-do of its own (references/filling-session.md): no second one.
        def named(todo):
            return todo == text or title.strip() in todo and todo.startswith(("Held:", title.strip()))
        if not any(named(known) for known in self.todos(job_id)):
            # 0.115.0: its kind's default: status on a job not sent (its sending or end), step on a sent one
            # closes: left out (the default above stands)
            more = ["owner=person", f"link={link}"] + ([f"session={row['id']}"] if row else [])
            result = self.command(n, "track.py", ["todo", job_id, "add", "todo", text, *more], ("tracker",), job_id)
            if result == "refused":
                return result
        if row is None:
            print(f"held {job_id}: no session row -> sessions.py set {self.name or '<name>'} tab=yes")
        elif not row.get("tab"):
            res = run_script(self.env, "sessions.py", "set", row["id"], "tab=yes")
            if res.returncode:
                print(f"line {n}: sessions.py set {row.get('name') or row['id']} tab=yes failed: {said(res)}")
            else:
                result = "applied"
        return result

    def weak(self, n, which, text):
        folder = self.env.path("INTERVIEW_LESSONS_DIR") if self.env.get("INTERVIEW_LESSONS_DIR") \
            else os.path.join(self.env.home, "career-records", "interview-lessons")
        entry = text.strip() if text.strip().startswith("- ") else "- " + text.strip()
        try:
            os.makedirs(folder, exist_ok=True)
            for name in WEAK_FILES.values():  # a study session reads all three: a missing one is made empty
                if not os.path.exists(os.path.join(folder, name)):
                    rl.write_file(os.path.join(folder, name), "")
            file = os.path.join(folder, WEAK_FILES[which])
            with open(file, encoding="utf-8-sig", newline="") as fh:
                had = fh.read()
            if entry in (ln.strip() for ln in had.splitlines()):
                return "unchanged"
            end = "\r\n" if "\r\n" in had else "\n"
            with open(file, "a", encoding="utf-8", newline="") as fh:
                fh.write(("" if not had or had.endswith("\n") else end) + entry + end)
        except (OSError, UnicodeDecodeError) as problem:
            print(f"line {n}: refused: {WEAK_FILES[which]}: {type(problem).__name__}")
            return "refused"
        return "applied"

    def act(self, n, line, words):
        """One accepted line: "applied", "unchanged" or "refused" (named, with its number)."""
        action, a = words[0], words[1:]
        self.printed = action in PRINTED
        if action in ("set", "wait", "todo", "sent"):
            return self.command(n, "track.py", words, ("tracker",), a[0])
        if action == "signed-in":
            return self.command(n, "track.py", words, ("tracker", "logins"))
        if action in ("step", "outcome"):
            return self.command(n, "track.py", words, ("pipeline",))
        if action == "login":
            return self.command(n, "logins.py", ["set", *a], ("logins",))
        if action == "log":
            return self.command(n, "usage.py", words, None)
        if action == "question":
            result = self.command(n, "questions.py", ["add", *a], ("questions",))
            if result != "refused" and self.out.strip():
                print("question:", self.out.strip().splitlines()[0])
            return result
        if action in ("fact", "new-fact"):
            return self.fact(n, line, a[0], new=action == "new-fact")
        if action == "learn":
            if not self.session:
                print(f"line {n}: refused: {COORDINATORS.format(what='the master record')}")
                return "refused"
            source = a[1].partition("=")[2] if len(a) == 2 else (self.name or self.session)
            return self.command(n, "career_view.py", ["learn", a[0], "--source", source], ("career",))
        if action == "held":
            return self.held(n, *a)
        if action == "draft":
            text = f"Send the draft: {a[2]} (thread {a[1].partition('=')[2]})"
            if text in self.todos(a[0]):
                return "unchanged"
            # closes: left out (0.115.0): its kind's default stands; no record shows a reply sent, the job's
            # next step (or its sending or end) is the first that shows the exchange moved on
            return self.command(n, "track.py", ["todo", a[0], "add", "todo", text, "owner=person"], ("tracker",),
                                a[0])
        if action == "weak":
            if not self.session:
                print(f"line {n}: refused: {COORDINATORS.format(what='the study notes')}")
                return "refused"
            return self.weak(n, *a)
        if action == "ask":
            print(f"{echoed(line, n)} -> questions.py add {ASK_ADD[a[1]].format(id=a[0])}")
        elif action == "open":
            now = self.job(a[0]).get("status") or "no such job"
            if now != a[1]:
                print(f"open {a[0]} {a[1]}: the tracker says {now}")
        elif action == "note":
            print("note:", echoed(a[0], n))
        else:
            print(echoed(line, n))  # done
        return "applied"


def applied_at(ledger, sha, mtime_ns):
    """When this file was applied, from the ledger's rows; "" when it never was. A row with the file's mtime_ns
    counts only when the file's is equal (the same file; 0.81.0: a new file with an earlier file's text, such as the
    same signed-in line a second time, was never applied); an older row without it counts when the file is older than
    its at. A doubt (no mtime, a row whose at cannot be read) counts not: the lines run again, and a line a record
    already holds is unchanged."""
    try:
        with open(ledger, encoding="utf-8-sig") as fh:
            rows = fh.read().splitlines()
        made = datetime.datetime.fromtimestamp(mtime_ns / 1e9) if mtime_ns is not None else None
    except (OSError, ValueError, OverflowError):
        return ""
    for row in rows:
        try:
            entry = json.loads(row)
        except ValueError:  # a broken row hides no other
            continue
        if not isinstance(entry, dict) or entry.get("sha") != sha or made is None:
            continue
        try:
            if "mtime_ns" in entry:
                same = entry["mtime_ns"] == mtime_ns
            else:
                same = made < datetime.datetime.fromisoformat(str(entry.get("at"))).replace(tzinfo=None)
        except (ValueError, TypeError):
            continue
        if same:
            return str(entry.get("at") or "an earlier run")
    return ""


def fact_words(line):
    """A fact or new-fact line's words (0.100.0): its value is the rest of the line as written, spaces and brackets
    kept, or the one quoted word it is. [] for any other line. Example: 'fact form_answers.years_cpp=0 (a course)'
    -> ["fact", "form_answers.years_cpp=0 (a course)"] (seen 15 Dec 2026: refused as a bare form)."""
    head, _, rest = line.partition(" ")
    if head not in ("fact", "new-fact") or not rest.strip():
        return []
    try:
        one = shlex.split(rest)
    except ValueError:  # an apostrophe in the value
        one = []
    return [head, one[0] if len(one) == 1 else rest.strip()]


def apply_lines(env, source, session="", check_only=False):
    """records.py apply (see the module doc); returns the exit code."""
    try:
        if source == "-":
            raw = sys.stdin.buffer.read()
        else:
            with open(source, "rb") as fh:
                raw = fh.read()
        text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    except OSError as problem:
        sys.exit(f"apply: cannot read {source}: {problem}")
    except UnicodeDecodeError:
        sys.exit(f"apply: {source} is not UTF-8 text")
    lines = [(n, ln.strip()) for n, ln in enumerate(text.split("\n"), 1) if ln.strip()]
    import views
    rec = views.Records(env)
    # An archived job's from the index; a row with no id names none (check's shape line says it).
    known = collections.Counter(j.get("id") for j in rec.live + rec.archived() if isinstance(j, dict) and j.get("id"))
    accepted, faults = [], []  # faults: (line number, what is wrong, True when the line fits no action)
    for n, line in lines:
        try:
            words = fact_words(line) or shlex.split(line)
        except ValueError as problem:  # a quote that never closes
            faults.append((n, f"unreadable: {problem}", True))
            continue
        why = line_fault(words, known) if words else "no action"
        if why:
            faults.append((n, f"refused: {why}", not words or why == FORMS.get(words[0], why)))
        else:
            accepted.append((n, line, words))
    if faults and faults[0][0] == lines[0][0] and faults[0][2]:
        # Prose (an older hand-off, an essay): no line is run. A first line that starts with an action is named.
        if lines[0][1].split()[0] in FORMS:
            print(f"line {faults[0][0]}: {faults[0][1]}")
        print("not a line file: read it by hand")
        return 2
    ledger = os.path.join(jobstore.records_dir(env), "apply-ledger.jsonl")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    try:
        mtime_ns = os.stat(source).st_mtime_ns if source != "-" else None
    except OSError:
        mtime_ns = None
    before = applied_at(ledger, sha, mtime_ns) if source != "-" and not check_only else ""
    if before:
        print(f"already applied {before.replace('T', ' ')[:16]}: nothing changed")
        return 0
    counts = collections.Counter(refused=len(faults))
    for n, what, _ in faults:
        print(f"line {n}: {what}")
    if check_only:
        print(f"checked {len(lines)}, refused {counts['refused']}")
        return 1 if counts["refused"] else 0
    if session and any(words[0] not in PRINTED for _, _, words in accepted):
        res = run_script(env, "sessions.py", "lock", session)
        notes = [ln for ln in res.stdout.splitlines() if ln.strip() and ln.strip() != f"lock: {session}"]
        if notes:
            print("\n".join(notes))  # a stale lock taken over, or the refusal
        if res.returncode:
            if not notes:
                print(f"sessions.py lock {session}: {said(res)}")
            return 1
    name = "" if source == "-" else os.path.splitext(os.path.basename(source))[0]
    batch = Batch(env, name, session, rec.st)
    wrote = 0  # the lines a record took, or already held
    for n, line, words in accepted:
        result = batch.act(n, line, words)
        counts[result] += 1
        wrote += result != "refused" and not batch.printed
    if batch.behind:
        print(PAGES_BEHIND)
    if source != "-" and wrote:
        entry = dict(sha=sha, at=datetime.datetime.now().replace(microsecond=0).isoformat(),
                     applied=counts["applied"], refused=counts["refused"], unchanged=counts["unchanged"])
        if mtime_ns is not None:
            entry["mtime_ns"] = mtime_ns  # the file itself, not its text alone (0.81.0)
        try:
            with open(ledger, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(entry) + "\n")
        except OSError as problem:
            print(f"apply-ledger.jsonl: {type(problem).__name__}: this file is not marked as applied")
    print(f"applied {counts['applied']}, refused {counts['refused']}"
          + (f", unchanged {counts['unchanged']}" if counts["unchanged"] else ""))
    return 1 if counts["refused"] and not counts["applied"] + counts["unchanged"] else 0


def main(argv):
    args, env_arg = argv[1:], None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        env_arg = args[i + 1]
        del args[i:i + 2]
    if args[:1] == ["show"] and len(args) > 1:
        import views
        rec = views.Records(jsenv.load(env_arg, __file__))
        for job_id in args[1:]:
            print("\n".join(views.context(rec, job_id)))
        return
    if args[:1] == ["q"] and len(args) in (2, 3):
        import views
        rows = views.q(views.Records(jsenv.load(env_arg, __file__)), args[1], args[2] if len(args) == 3 else "")
        verdict = rows[-1:] if args[1] == "employer" else []  # an employer's last row is its verdict, not a job
        listed_rows = rows[:len(rows) - len(verdict)]
        print("\n".join(listed_rows[:views.LIMIT] + verdict + [f"{len(listed_rows)} {args[1]}"]))
        return
    if args[:1] == ["state"] and args[1:] in ([], ["--write"]):
        import views
        env = jsenv.load(env_arg, __file__)
        text = views.state(views.Records(env))
        if args[1:]:
            target = os.path.join(env.home, "handoffs", "job-search-coordinator.md")
            try:  # tmp + replace: a cut write leaves the last hand-off whole
                rl.write_file(target, text + "\n")
            except OSError as problem:
                sys.exit(f"state: {target.replace(chr(92), '/')} cannot be written ({type(problem).__name__}): "
                         "nothing written")
            print(f"ok state -> {target.replace(chr(92), '/')} ({len(text)} characters)")
        else:
            print(text)
        return
    if args[:1] == ["apply"]:
        rest, session = args[1:], ""
        check_only = "--check" in rest
        rest = [a for a in rest if a != "--check"]
        if "--session" in rest[:-1]:
            i = rest.index("--session")
            session = rest[i + 1]
            del rest[i:i + 2]
        if len(rest) != 1 or rest[0].startswith("--"):
            sys.exit(cli.usage(__doc__, __file__))
        sys.exit(apply_lines(jsenv.load(env_arg, __file__), rest[0], session, check_only))
    if args[:1] == ["archive"] and args[1:] in ([], ["--reindex"]):
        env = jsenv.load(env_arg, __file__)
        code, lines = jobstore.sweep(env, datetime.date.today().isoformat(), "records.py", bool(args[1:]))
        print("\n".join(lines))
        sys.exit(code)
    if args[:1] == ["reopen"] and len(args) == 2:
        code, line = jobstore.reopen(jsenv.load(env_arg, __file__), args[1], "records.py")
        print(line)
        sys.exit(code)
    if args[:1] == ["prep"] and len(args) == 3 and args[2] == "keep":
        code, line = jobstore.keep_prep(jsenv.load(env_arg, __file__), args[1], "records.py")
        print(line)
        sys.exit(code)
    if args == ["datamap"]:
        sys.exit(datamap(jsenv.load(env_arg, __file__)))
    if args != ["check"]:
        sys.exit(cli.usage(__doc__, __file__))
    lines = check(jsenv.load(env_arg, __file__))
    for line in lines:
        print("check:", line)
    print(f"check: {len(lines)} record faults")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console and a site named "Workday · Acme": in full
        stream.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv)
