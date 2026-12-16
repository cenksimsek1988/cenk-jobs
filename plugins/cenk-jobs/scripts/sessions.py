"""The person's open sessions and the order to answer them (SESSIONS in job-search.env, default apply/sessions.json).

python -I sessions.py sync <list.json|lines file|-> [--partial]
                                                        take in the app's session list: its JSON saved as a file, or
                                                        lines (a file, or - for stdin), one a session:
                                                        id<TAB>title<TAB>running yes|no[<TAB>archived
                                                        yes|no[<TAB>last activity]] (the app's time, ISO, any
                                                        zone). --partial: the list holds only some sessions
                                                        (the coordinator's own family): one it leaves out stays
                                                        and is not named
python -I sessions.py add <id> name=<short name> [title="<title>"] [state=ready|you] [jobs=<ids>]
                                                        right after a session is started: a new row, since today
                                                        (state: the title's prefix, else ready); a known id: its
                                                        name and title updated. Prints "added: <name>", or
                                                        "known: <name>" (with "(state and jobs: sessions.py
                                                        set)" when one of the two was given: add changes neither)
python -I sessions.py drop <id|name>                    after a session is archived: removes its row; refused while
                                                        tab=yes or while it has a role
python -I sessions.py stale-handoffs                    the open sessions to ask for a hand-off: one line per row not
                                                        done whose handoffs/<name>.md in the main folder is missing
                                                        or older than its last activity ("<id> | <name> | active
                                                        <time> | handoff none|older"), then the count. A row
                                                        with no name has no such file: "<id> | (no name) | active
                                                        <time> | no name -> sessions.py add <id> name=<short
                                                        name>", not counted. A standing session (role=) is
                                                        never asked: left out. It writes nothing
python -I sessions.py set <id|name> [key=value ...]     keys: state=you|ready|done, waits="<what it waits on>" (at
                                                        most 80 characters, else refused: 0.68.0),
                                                        jobs=J1,J2 (the job in hand first; empty clears),
                                                        due=<date>|none, tab=yes|no (it holds a filled form open
                                                        in a browser tab), steps=<n>|none (the person's steps
                                                        left to finish it), name=<short name> (not another row's,
                                                        ignoring case; never empty), role=mail|search|apply|none
                                                        (0.94.0: a standing session; one row a role, so it leaves
                                                        the row that had it, named); state=done is refused while
                                                        tab=yes or the row has a role. 0.94.1: role=coordinator,
                                                        alone: the person's coordinator, by id (any title); it is
                                                        no row (a row of that id is removed) and replaces the one
                                                        recorded before, named; role=none on it clears it
python -I sessions.py role <mail|search|apply|coordinator>
                                                        the session of that role: its id, else "none", exit 1.
                                                        Example: `sessions.py role search` -> local_ab12
python -I sessions.py order [<id|name> ... | auto]      these first, in this order; the rule orders the rest.
                                                        auto: the rule alone; none: the order as it is, printed
python -I sessions.py show                              the order, one line per session, and each title to set
python -I sessions.py lock <session id> [--wait <min>]  before a coordinator writes any record: takes the main
                                                        folder's lock (.coordinator.lock) or refreshes its own; exit 1
                                                        while another coordinator's lock is fresh (beat within 30
                                                        minutes of real time: written with its offset; an older
                                                        beat without one is local time), naming it. A stale lock
                                                        is taken over and named.
                                                        --wait: one try a minute until it is taken (exit 0) or the
                                                        minutes are over (exit 1), the refusal printed once; a
                                                        a coordinator refused the lock runs it in the background
python -I sessions.py unlock <session id>               at the end of the run: frees its own lock
Two coordinators in one main folder write the same records (seen: two of them wrote the tracker for two and a half
hours). Example: `sessions.py lock local_ab12` prints "lock: local_ab12" or "another coordinator holds the lock:
local_cd34, last beat 18:02"; with `--wait 45` it ends with "lock: local_ab12" or "lock --wait: local_cd34 still
holds the lock after 45 min (last beat 19:40): write no record; tell the person". The read, the decision and the
write of lock and unlock are one step under the operating system's lock (0.82.0; its empty file
.coordinator.lock.lock stays in the main folder; the take writes .coordinator.lock.<pid>.tmp, then replaces): of the
takes of two sessions in the same moment exactly one gets the lock, the other is refused. A take, an unlock or a
--wait try that cannot get the OS lock in 10 s: "STALE: .coordinator.lock is being written by another session: run
the command again", exit 3. On a disk that takes no file lock the take is a read, then a write, as before 0.82.0.
The coordinator keeps this record; the dashboard only reads it (export_dashboard.py cannot call the app).
A session: {id, name, title, state, waits, jobs, due, tab, steps, role, since, active, running, link}. state: you (it waits on
the person), ready (it works alone), done (its report is recorded): the three title prefixes "You · ", "Ready · ",
"Done · ". The record's state is the source and the title follows: show prints "rename <id> to: Done · Acme open
questions" where a title's prefix differs.
sync reads the list as the app's session tool returns it: an array of {sessionId, title, cwd, isArchived,
isRunning, lastActivityAt, name, link}. Ask for 200 sessions, archived included: the tool lists 20 by default. A new
session in the main folder is added with the state of its title's prefix (none: ready); a known one gets its
title, running and last activity, and keeps its state; one the list marks archived is dropped and named (one that
held a form, tab=yes, on its own line: its tab group went with it; a standing one, role=, on its own line: "standing
session gone: role search (local_ab12)"); one missing from the list stays and is named.
The person's coordinator is no row: the one recorded by id (role=coordinator, 0.94.1; sync keeps its title in the
record), else, with none recorded, the one titled "Job search coordinator". A scheduled run's session ("Job search:
daily run") is no row either.
A list that does not start with "[" or "{" (a file, or stdin) is lines. Every line is a session of this folder (a
line carries no folder): a new id comes in without a name (`add` names it) and a known row keeps its link. A row's last
activity (active, local time) is the list's lastActivityAt: from lines the fifth field, and without one the time of
the sync that saw the session running. Example: `sessions.py sync - --partial` with the one line
"local_ab12<TAB>You · Acme open questions<TAB>no<TAB>no<TAB>2026-11-29T17:02:00Z" prints "3 sessions: 0 added, 0
archived and dropped", and the row's active is that time on this computer's clock (18:02 in Rome).
A title's prefix whose dot was lost on the way in ("You ? Acme", or U+FFFD from a cp1252 pipe) is read with its dot;
a line whose title lost another character is refused, nothing written. A row with no known state reads as ready.
The order of the sessions that wait on the person: the ones named by `order`; then urgent (an Urgent to-do, or a
dated to-do, task or hiring step due today or tomorrow, on one of its jobs, as in Do now); then a fixed date, the
nearest first (due, else the earliest coming step or to-do date of its jobs); then a form held open in a browser
tab (tab=yes); then the fewest steps left (steps=<n>); then the rest, the longest wait first. The coordinator's
list of questions and the dashboard's Do now use this one order. Example: 1 apply-acme (urgent), 2 study-beta (by
2026-11-16), 3 apply-gamma (form open in a tab), 4 answers-delta (1 step left). An older record's "quick": true
reads as one step left.
0.98.0: every call that writes (sync, add, drop, set, order) stores the calling session's transcript id on its own
row, or on the coordinator recorded by id: CLAUDE_CODE_HOST_SESSION_ID names the row, CLAUDE_CODE_SESSION_ID is the
transcript's file name (<id>.jsonl), when it changed. cost.py opens that file instead of looking for a title.
Example: the coordinator local_ab12 runs `sessions.py add local_cd34 name=prep-acme`: its own record gets
"transcript": "3f2a...".
Add --env <job-search.env> anywhere to pick the env file. Every write goes through recordlib.py (STALE, exit 3: run
the command again).
"""
import datetime
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import ISO_DATE, capped, ended, pipeline_entry, step_closed  # noqa: E402
from trackerlib import TASK_STEPS  # noqa: E402  (0.96.0: a step's kind)
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

STATES = ("you", "ready", "done")
ROLES = ("mail", "search", "apply")  # 0.94.0: the standing sessions the daily run wakes (sessions.py role)
PREFIX = {"you": "You", "ready": "Ready", "done": "Done"}
TITLE = re.compile(r"^(You|Ready|Done) · ")
# The prefix as a pipe that is not UTF-8 brings it: "?" (Windows PowerShell 5.1) or U+FFFD (a cp1252 byte B7).
LOST_DOT = re.compile(r"^(You|Ready|Done) [?\ufffd] ")
LOST = "\ufffd"
# The scheduled run's sessions (/cenk-jobs:schedule) are coordinators too: never a piece of the work.
RUN_TITLE = re.compile(r"(?i)^job search: (weekday|daily) run\b")
# 0.94.1: the coordinator's title is only the fallback, with no coordinator recorded by id (role=coordinator).
COORDINATOR_TITLE = re.compile(r"(?i)^job search coordinator\b")
COORDINATOR = "coordinator"
TRANSCRIPT = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def own_transcript(data):
    """0.98.0: the calling session's transcript id (CLAUDE_CODE_SESSION_ID, a uuid) on the row its
    CLAUDE_CODE_HOST_SESSION_ID names, or on the coordinator recorded by id, when it changed. Nothing for a session
    the record does not hold, or an id of another shape."""
    host, tid = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID", ""), os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not host or not TRANSCRIPT.fullmatch(tid):
        return
    coord = data.get(COORDINATOR) if isinstance(data.get(COORDINATOR), dict) else {}
    rows = ([coord] if coord.get("id") == host else []) + [s for s in data.get("sessions") or [] if isinstance(s, dict) and s.get("id") == host]
    for row in rows:
        if row.get("transcript") != tid:
            row["transcript"] = tid


def record_path(env):
    return env.path("SESSIONS") if env.get("SESSIONS") else os.path.join(env.home, "apply", "sessions.json")


_BASE = {}  # the record's fingerprint as load read it, by path (recordlib refuses a moved base)


def load(env):
    data, _BASE[record_path(env)] = recordlib.load_or_exit(env, "sessions", {
        "_about": "The person's open sessions and the order to answer them. Written by the coordinator through "
                  "sessions.py; the dashboard reads it.", "synced": "", "order": [], "sessions": []})
    return data


def save(env, data):
    _BASE[record_path(env)] = recordlib.save(env, "sessions", data, _BASE.get(record_path(env), ""), "sessions.py")


def split_title(title):
    """(state, the title without its prefix): ("you", "Acme open questions") for "You · Acme open questions"."""
    found = TITLE.match(title or "")
    return (found.group(1).lower(), title[found.end():]) if found else ("", title or "")


def fixed_title(title):
    """A title whose prefix's dot was lost on the way in, with its dot: "You ? Acme" -> "You · Acme"."""
    return LOST_DOT.sub(r"\1 · ", title or "", count=1)


def state_of(session):
    """A row's state; one without a known state (none, null, another word) reads as ready."""
    return session.get("state") if session.get("state") in STATES else "ready"


def title_for(session):
    return f"{PREFIX[state_of(session)]} · {split_title(session.get('title', ''))[1]}"


def kind_by_due(kind, due, today):
    """A to-do's kind in Do now (export_dashboard.py), by its due date: one that passed is "late", never Urgent: the
    person says whether it was done. A task due today or tomorrow is Urgent (RULES.md, "Urgent steps"), whether a
    hiring step or a job's own to-do. Example: ("todo", <tomorrow>) -> "urgent"; ("urgent", <yesterday>) -> "late"."""
    if due and due < today and kind != "working":
        return "late"
    if due and kind == "todo":
        kind = "task"  # a to-do with a due date is a task on a deadline (seen: three dated to-dos counted as none)
    tomorrow = (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()
    return "urgent" if kind == "task" and due and due <= tomorrow else kind


def facts(session, by_id, pipeline, today):
    """(urgent, date, sends) of a session, from its jobs: an Urgent to-do or a task due today or tomorrow; its own
    due, else the earliest coming to-do or step date; how many of its jobs are not sent yet."""
    tomorrow = (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()
    jobs = [by_id[j] for j in session.get("jobs", []) if j in by_id]
    open_jobs = [j for j in jobs if not ended(j, pipeline)[0]]
    urgent, coming = False, []
    for job in open_jobs:
        for t in job.get("todo") or []:
            if not isinstance(t, dict):
                continue
            due = t.get("due") or ""
            # Do now's own rule (kind_by_due): a to-do Urgent there ranks its session urgent; a late one does not.
            urgent = urgent or kind_by_due(t.get("kind") or "todo", due, today) == "urgent"
            coming += [due] if due >= today else []
        for step in pipeline_entry(pipeline, job["id"]).get("steps") or []:
            if not step_closed(step):
                coming += [d for d in (str(step.get(k) or "")[:10] for k in ("date", "due")) if d >= today]
                urgent = urgent or step_urgent(step, today, tomorrow)
    sends = sum(1 for j in open_jobs if j.get("status") != "submitted")
    return urgent, session.get("due") or (min(coming) if coming else ""), sends


def step_urgent(step, today, tomorrow):
    """Whether a hiring step not done is an Urgent row in Do now (export_dashboard.py's step rows): coming, not only
    proposed, a deadline or a task by its kind (0.96.0, trackerlib.TASK_STEPS), and its due (else its date) today or
    tomorrow."""
    date, due = str(step.get("date") or "")[:10], str(step.get("due") or "")[:10]
    if step.get("proposed") or max(date, due) < today or not (due or step.get("kind") in TASK_STEPS):
        return False
    return today <= (due or date) <= tomorrow


def steps_left(session):
    """The person's steps left to finish the session's work, or 0 when nobody said; an older "quick" is one step."""
    return int(session.get("steps") or 0) or (1 if session.get("quick") else 0)


def ranked(data, jobs, pipeline, today):
    """Every session as a row with its rank (1.. for the ones that wait on the person, 0 for the others), date and
    why it stands there: the waiting ones in the order to answer them, then the ones that work alone, then done."""
    by_id = {j["id"]: j for j in jobs if j.get("id")}  # a tracker row with no id is no job here (0.81.1)
    explicit = {sid: n for n, sid in enumerate(data.get("order") or [])}
    rows = []
    for s in data.get("sessions") or []:
        s = dict(s, state=state_of(s))  # a row with no state (the schema requires only its id) reads as ready
        urgent, date, sends = facts(s, by_id, pipeline, today)
        since = s.get("since") or ""
        if s["id"] in explicit:
            key, why = (0, explicit[s["id"]], "", ""), "set by Claude"
        elif urgent:
            key, why = (1, 0, date or "9999", since), "urgent"
        elif date:
            key, why = (2, 0, date, since), f"by {date}"
        elif s.get("tab"):
            key, why = (3, 0, "", since), "form open in a tab"
        elif steps_left(s):
            n = steps_left(s)
            key, why = (4, n, "", since), f"{n} step{'' if n == 1 else 's'} left"
        else:
            key, why = (5, 0, "", since), f"waiting since {since}" if since else "waiting"
        rows.append((STATES.index(s.get("state", "ready")), key if s.get("state") == "you" else (9, 0, "", since),
                     dict(s, date=date, sends=sends, why=why if s.get("state") == "you" else "")))
    rows.sort(key=lambda r: (r[0], r[1]))
    out, n = [], 0
    for state, _, row in rows:
        n += 1 if state == 0 else 0
        out.append(dict(row, rank=n if state == 0 else 0))
    return out


def find(data, word):
    rows = data.get("sessions") or []
    hit = [s for s in rows if s["id"] == word] or [s for s in rows if s.get("name") == word]
    if len(hit) > 1:
        sys.exit(f"more than one session {word!r} in the record: name it by its id: "
                 + ", ".join(s["id"] for s in hit))
    if not hit:
        sys.exit(f"no session {word!r} in the record: `sessions.py show` lists them; a new one comes in with "
                 "`sessions.py add <id> name=<short name>`")
    return hit[0]


def same_folder(a, b):
    norm = lambda p: os.path.normcase(os.path.normpath(p or "")).replace("\\", "/").rstrip("/")  # noqa: E731
    return bool(a) and norm(a) == norm(b)


YES, NO = ("yes", "true", "1"), ("no", "false", "0", "")
LINE = "id<TAB>title<TAB>running yes|no[<TAB>archived yes|no[<TAB>last activity]]"


def from_lines(text):
    """The session list from lines, one a session, as LINE says. A yes|no field may repeat its name ("running
    yes"); the last activity is the app's time (lastActivityAt), a date first; an empty line is skipped."""
    rows = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("\t")]
        flags = [p.lower().split(" ")[-1] for p in parts[2:4]]
        last = parts[4] if len(parts) > 4 else ""
        if len(parts) < 3 or not parts[0] or any(f not in YES + NO for f in flags) \
                or (last and not ISO_DATE.match(last)):
            sys.exit(f"sync: line {n} is not {LINE}")
        title = fixed_title(parts[1])
        if LOST in title:
            sys.exit(f"sync: line {n}: its title lost a character on the way in (U+FFFD): send the lines as UTF-8 "
                     "(a file, or a Git Bash heredoc); nothing was written")
        row = {"sessionId": parts[0], "title": title, "isRunning": flags[0] in YES,
               "isArchived": len(flags) > 1 and flags[1] in YES}
        rows.append(dict(row, lastActivityAt=last) if last else row)
    return rows


def read_list(path):
    """(the listed sessions, whether they came as lines): a file that starts with "[" or "{" is the app tool's JSON,
    any other text is lines; "-" reads stdin."""
    if path == "-":
        text = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")  # a title holds "·": never cp1252
    else:
        try:  # a byte that is no UTF-8 reads as U+FFFD, which a line's title then refuses
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                text = f.read()
        except OSError as e:
            sys.exit(f"sync: {path} is not readable ({type(e).__name__})")
    if text.lstrip()[:1] in ("[", "{"):
        try:
            listed = json.loads(text)
        except ValueError as e:
            sys.exit(f"sync: the list is no JSON ({e})")
        listed = listed.get("sessions", []) if isinstance(listed, dict) else listed
        rows = [r for r in listed if isinstance(r, dict)] if isinstance(listed, list) else []
        for n, r in enumerate(rows, 1):  # as a line's title: a lost letter is refused, nothing written
            if LOST in fixed_title(str(r.get("title") or "")):
                sys.exit(f"sync: session {n} of the list: its title lost a character on the way in (U+FFFD): "
                         "save the list as UTF-8; nothing was written")
        return rows, False
    return from_lines(text), True


def local_minute(stamp):
    """The app's time of a session's last activity ("2026-11-13T08:40:30.321Z") as local time to the minute, so
    stale-handoffs compares it with a file's time; one with no zone, or not a time, is cut as it is."""
    try:
        when = datetime.datetime.fromisoformat((stamp or "").replace("Z", "+00:00"))
    except ValueError:
        return (stamp or "")[:16]
    return (when.astimezone().replace(tzinfo=None) if when.tzinfo else when).isoformat(timespec="minutes")


def sync(env, data, path, today, partial=False):
    listed, lines = read_list(path)
    now = datetime.datetime.now()
    known = {s["id"]: s for s in data.get("sessions") or []}
    coordinator = data.get(COORDINATOR) if isinstance(data.get(COORDINATOR), dict) else None
    if coordinator and any((r.get("sessionId") or r.get("id")) == coordinator.get("id") and r.get("isArchived")
                           for r in listed):
        # An archived coordinator is no coordinator: cleared, so the title is the fallback until the next records its id.
        data.pop(COORDINATOR)
        print(f"coordinator {coordinator.get('id')} archived: cleared (the next coordinator records its own id: "
              "sessions.py set <id> role=coordinator)")
        coordinator = None
    seen, added, dropped = set(), [], []
    for row in listed:
        sid = row.get("sessionId") or row.get("id")
        row = dict(row, title=fixed_title(row.get("title")))
        # Lines carry no folder: they hold only this folder's sessions, so a new id comes in.
        if not sid or (sid not in known and not lines and not same_folder(row.get("cwd"), env.home)):
            continue  # another project's session
        if coordinator and sid == coordinator.get("id"):
            known.pop(sid, None)  # the person's coordinator, by id (0.94.1): no row; its title kept
            if row.get("title"):
                coordinator["title"] = row["title"]
            continue
        title = row.get("title") or ""
        if RUN_TITLE.search(title) or (not coordinator and COORDINATOR_TITLE.search(title)):
            known.pop(sid, None)  # a scheduled run's session, or the coordinator by its title: no row
            continue
        seen.add(sid)
        if row.get("isArchived"):
            if sid in known:
                dropped.append(known.pop(sid))
            continue
        s = known.get(sid)
        if s is None:
            s = known[sid] = {"id": sid, "name": row.get("name") or "",
                              "state": split_title(row.get("title"))[0] or "ready", "waits": "", "jobs": [],
                              "since": today}
            added.append(s)
        s.update(title=row.get("title") or "", running=bool(row.get("isRunning")))
        if not lines:
            s.update(active=local_minute(row.get("lastActivityAt")), link=row.get("link") or "")
        elif row.get("lastActivityAt"):
            s["active"] = local_minute(row["lastActivityAt"])  # the line's fifth field, as the JSON list's
        elif s["running"]:
            s["active"] = now.isoformat(timespec="minutes")  # a line with no last activity: it runs, so it is now
        if row.get("name"):
            s["name"] = row["name"]
    data["sessions"] = list(known.values())
    data["order"] = [sid for sid in data.get("order") or [] if sid in known]
    data["synced"] = now.replace(microsecond=0).isoformat()
    label = lambda s: s.get("name") or s["id"]  # noqa: E731
    # --partial: the list is only a part (the coordinator's own family), so a session it leaves out is not missing.
    missing = [] if partial else [s for sid, s in known.items() if sid not in seen]
    print(f"{len(known)} sessions: {len(added)} added, {len(dropped)} archived and dropped"
          + ("" if partial else f", {len(missing)} not in the list"))
    for word, rows in (("added", added), ("dropped", dropped), ("not in the list (it stays; list 200, archived "
                                                                   "included)", missing)):
        if rows:
            print(f"{word}: " + ", ".join(f"{label(s)} ({state_of(s)})" for s in rows))
    for s in dropped:
        if s.get("role"):
            print(f"standing session gone: role {s['role']} ({s['id']}): the run does its step today; a card to "
                  "recreate it")
        if s.get("tab"):
            jobs = ", ".join(s.get("jobs") or []) or "none"
            print(f"archived while holding a filled form: {label(s)} (jobs {jobs}); "
                  "its tab is gone: give the person the form's plain link and whether the site keeps a draft")


def job_ids(env, value):
    """The ids of a jobs= value; the script ends on one the tracker does not know."""
    ids = [j for j in value.split(",") if j]
    st = jobstore.open(env)
    tracked = {j["id"] for j in st.jobs() if j.get("id")}
    if any(j not in tracked for j in ids):  # an archived job's id too, from the index (0.78.0): asked only then
        tracked |= {j["id"] for j in st.archived()}
    unknown = [j for j in ids if j not in tracked]
    if unknown:
        sys.exit(f"not in the tracker: {', '.join(unknown)}")
    return ids


def name_free(rows, sid, name):
    """Exit when another row has the name: on Windows and macOS "Apply-Acme" and "apply-acme" are one hand-off file
    (handoffs/<name>.md), so the names are compared ignoring case. An empty name is refused."""
    if not name.strip():
        sys.exit("name is a short name, never empty")
    taken = [s["id"] for s in rows if str(s.get("name") or "").casefold() == name.casefold() and s["id"] != sid]
    if taken:
        sys.exit(f"the name {name} is the row {taken[0]}: `sessions.py drop {taken[0]}` once that session is "
                 "archived, or another name")


def add(env, data, sid, pairs, today):
    """A session that was just started: a new row {id, name, title, state, waits, jobs, since}; a known id gets the
    name and, when given, the title, and keeps the rest (its state and jobs change with set)."""
    given = {}
    for pair in pairs:
        key, eq, value = pair.partition("=")
        if not eq or key not in ("name", "title", "state", "jobs"):
            sys.exit(f"expected name=, title=, state= or jobs=, got {pair!r}")
        given[key] = value
    if "=" in sid or not given.get("name"):
        sys.exit(cli.usage(__doc__, __file__))
    rows = data.setdefault("sessions", [])
    name_free(rows, sid, given["name"])
    known = next((s for s in rows if s["id"] == sid), None)
    if known is not None:
        known["name"] = given["name"]
        if "title" in given:
            known["title"] = given["title"]
        # A state or jobs given for a known id is not taken: the caller is told which command changes them.
        print(f"known: {given['name']}" + (" (state and jobs: sessions.py set)" if {"state", "jobs"} & set(given)
                                           else ""))
        return
    if given.get("state") not in (None, "", "ready", "you"):
        sys.exit("state is ready or you: a session that starts is never done")
    said = split_title(given.get("title"))[0]
    rows.append({"id": sid, "name": given["name"], "title": given.get("title", ""),
                 "state": given.get("state") or (said if said in ("ready", "you") else "ready"), "waits": "",
                 "jobs": job_ids(env, given["jobs"]) if given.get("jobs") else [], "since": today})
    print(f"added: {given['name']}")


def drop(data, word):
    """An archived session's row goes; one that holds a filled form stays, as it is never archived."""
    s = find(data, word)
    name = s.get("name") or s["id"]
    if s.get("tab"):
        sys.exit(f"{name} holds a filled form (tab=yes): give the person its tab title, plain link and draft fact "
                 "first, then set tab=no; a session with tab=yes is never dropped or archived")
    if s.get("role"):
        sys.exit(f"{name} is the standing {s['role']} session: never archived; once the app lost it, `sessions.py "
                 f"set {s['id']} role=none`, then drop it")
    data["sessions"] = [x for x in data["sessions"] if x is not s]
    data["order"] = [sid for sid in data.get("order") or [] if sid != s["id"]]
    print(f"dropped: {name}")


def stale_handoffs(env, data):
    """One line per session not done whose hand-off (handoffs/<name>.md in the main folder) is missing, or older
    than the row's last activity (active, else since): the sessions to ask for one. Then the count. A row with no
    name (a line of sync added it) can have no such file: it is named with the command that names it, not counted."""
    found = 0
    for s in data.get("sessions") or []:
        if s.get("state") == "done" or s.get("role"):
            continue  # a standing session (0.94.0) keeps its context, auto-compacted: never asked for a hand-off
        name = s.get("name") or ""
        active = s.get("active") or s.get("since") or ""
        if not name:
            print(f"{s['id']} | (no name) | active {active or 'unknown'} | no name -> sessions.py add {s['id']} "
                  "name=<short name>")
            continue
        path = os.path.join(env.home, "handoffs", name + ".md")
        word = "none"
        if os.path.isfile(path):
            try:
                last = datetime.datetime.fromisoformat(active)
            except ValueError:
                continue  # no activity known: the hand-off there is the newest fact
            if datetime.datetime.fromtimestamp(os.path.getmtime(path)) >= last.replace(tzinfo=None):
                continue
            word = "older"
        print(f"{s['id']} | {name} | active {active or 'unknown'} | handoff {word}")
        found += 1
    print(f"{found} stale hand-off{'' if found == 1 else 's'}")


def set_coordinator(data, word, pairs, today):
    """0.94.1: role=coordinator records the person's coordinator by id, any title (no row; a row of that id or name
    is removed); role=none (or role=) on the recorded one clears it. True when the call was one of the two."""
    old = data.get(COORDINATOR) if isinstance(data.get(COORDINATOR), dict) else {}
    if f"role={COORDINATOR}" not in pairs and not (old.get("id") == word and pairs in (["role=none"], ["role="])):
        return False
    if len(pairs) != 1:
        sys.exit("role=coordinator (and role=none on the coordinator) takes no other key: the coordinator is no row")
    if pairs != [f"role={COORDINATOR}"]:
        data.pop(COORDINATOR)
        print(f"coordinator {word} cleared: none recorded (the title \"Job search coordinator\" is the fallback)")
        return True
    rows = data.get("sessions") or []
    hit = [s for s in rows if s["id"] == word] or [s for s in rows if s.get("name") == word]
    if len(hit) > 1:
        sys.exit(f"more than one session {word!r} in the record: name it by its id: " + ", ".join(s["id"] for s in hit))
    sid = hit[0]["id"] if hit else word
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sid):
        sys.exit(f"the coordinator is a session id (local_ab12), got {sid!r}")
    if hit:
        if hit[0].get("tab") or hit[0].get("role"):
            sys.exit(f"{hit[0].get('name') or sid} holds a form or a standing role: tab=no and role=none first")
        rows.remove(hit[0])
        print(f"row {hit[0].get('name') or sid} removed: the coordinator is no row")
    if old.get("id") and old["id"] != sid:
        print(f"coordinator was {old['id']}")
    data[COORDINATOR] = {"id": sid, "title": old.get("title", "") if old.get("id") == sid else
                         (hit[0].get("title", "") if hit else ""), "since": old.get("since", today)
                         if old.get("id") == sid else today}
    print(f"coordinator -> {sid}")
    return True


def set_fields(env, data, word, pairs, today):
    if set_coordinator(data, word, pairs, today):
        return
    s = find(data, word)
    for pair in pairs:
        key, eq, value = pair.partition("=")
        if key == "quick":
            sys.exit("quick is gone: steps=1 says one step is left, tab=yes that a filled form is open in a tab")
        if not eq or key not in ("state", "waits", "jobs", "due", "tab", "steps", "name", "role"):
            sys.exit(f"expected state=, waits=, jobs=, due=, tab=, steps=, name= or role=, got {pair!r}")
        if key == "state":
            if value not in STATES:
                sys.exit(f"state is one of {', '.join(STATES)}")
            if value != s.get("state"):
                s["since"] = today
            s["state"] = value
        elif key == "jobs":
            s["jobs"] = job_ids(env, value)
        elif key == "due":
            if value not in ("", "none") and not ISO_DATE.fullmatch(value):
                sys.exit(f"due is a date, YYYY-MM-DD, or none: got {value!r}")
            s["due"] = "" if value == "none" else value
        elif key == "tab":
            if value not in ("yes", "no"):
                sys.exit("tab is yes or no")
            s["tab"] = value == "yes"
        elif key == "steps":
            if value not in ("", "none") and not value.isdigit():
                sys.exit(f"steps is a number, or none: got {value!r}")
            s["steps"] = 0 if value in ("", "none") else int(value)
            s.pop("quick", None)
        elif key == "role":
            if value not in ROLES + ("none", ""):
                sys.exit(f"role is one of {', '.join(ROLES)}, or none")
            for other in data.get("sessions") or []:
                if value in ROLES and other is not s and other.get("role") == value:
                    other.pop("role")  # one row a role: a recreated session takes it over
                    print(f"role {value} left {other.get('name') or other['id']}")
            if value in ROLES:
                s["role"] = value
            else:
                s.pop("role", None)
        elif key == "waits":
            s[key] = capped("waits text", value, False)  # a wish: over 80 characters refused (0.68.0)
        else:
            name_free(data.get("sessions") or [], s["id"], value)  # as add: one name, one row
            s[key] = value
    if s.get("state") == "done" and s.get("role"):
        sys.exit(f"{s.get('name') or s['id']} is the standing {s['role']} session: never done or archived "
                 "(role=none first)")
    if s.get("state") == "done" and s.get("tab"):
        # Archiving a session closes its tab group: a held form would be lost (seen 21 Nov).
        sys.exit(f"{s.get('name') or s['id']} holds a filled form (tab=yes): give the person its tab title, plain "
                 "link and draft fact first, then set tab=no; a session with tab=yes is never done or archived")
    print(s.get("name") or s["id"], "->", ", ".join(f"{k}={s.get(k)}" for k in ("state", "waits", "jobs", "due", "tab", "steps",
                                                                            "role")
                                                   if s.get(k) not in (None, "", [], False, 0)))


def show(env, data, today):
    st = jobstore.open(env)  # PIPELINE unset or missing: {}
    jobs = st.jobs()
    pipeline = st.pipeline()
    rows = ranked(data, jobs, pipeline, today)
    for s in rows:
        print(f"{s['rank'] or '-':>2} {s['state']:5} {(s.get('name') or s['id']):24} {s['why']:22} "
              f"{s.get('waits', '')}" + (f"  [{', '.join(s['jobs'])}]" if s.get("jobs") else ""))
    for s in rows:
        if s.get("title") and s["title"] != title_for(s):
            print(f"rename {s['id']} to: {title_for(s)}")
    print(f"{len(rows)} sessions; synced {data.get('synced') or 'never'}")


LOCK_MINUTES = 30
WAIT_EVERY = 60  # seconds between two tries of lock --wait


def read_lock(env, now):
    """The main folder's lock: its path, its content (an unreadable one is no lock), its beat, and whether the beat
    is fresh (within LOCK_MINUTES of now)."""
    path = os.path.join(env.home, ".coordinator.lock")
    held = {}
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8-sig") as fh:
                held = json.load(fh)
        except (OSError, ValueError):
            held = {}  # an unreadable lock is no lock
        if not isinstance(held, dict):
            held = {}
    # The beat carries its offset (0.81.0): 30 minutes of real time across a clock change or a new time zone. An
    # older beat without one is local time.
    try:
        beat = datetime.datetime.fromisoformat(str(held.get("beat") or "")).astimezone()
    except (ValueError, OverflowError, OSError):
        beat = None
    # A beat ahead of now by more than 5 minutes (a dead holder's, after the clock went back) is no beat.
    age = now.astimezone() - beat if beat else None
    return path, held, beat, bool(beat) and -datetime.timedelta(minutes=5) <= age < datetime.timedelta(
        minutes=LOCK_MINUTES)


def lock(env, sid, take, quiet=False):
    """Take or free the main folder's coordinator lock; the exit code: 0 done, 1 another coordinator holds it (quiet:
    that refusal is not printed, for lock --wait's later tries). The read, the decision and the write are one step
    under the operating system's lock on the file (recordlib.locked; 0.82.0: two starts in the same moment both
    read no holder and both took it): of the takes of two sessions at once exactly one gets it, the other is refused.
    The OS lock not had in LOCK_WAIT seconds: STALE, exit 3 (recordlib)."""
    with recordlib.locked(env, os.path.join(env.home, ".coordinator.lock")):
        return _lock(env, sid, take, quiet)


def pause():
    """CENK_JOBS_LOCK_PAUSE (tests only): seconds to pause between the read and the write of a take, a number over 0
    and at most 5; another value, or none: no pause."""
    try:
        given = float(os.environ.get("CENK_JOBS_LOCK_PAUSE") or 0)
    except ValueError:
        return 0
    return given if 0 < given <= 5 else 0


def _lock(env, sid, take, quiet):
    """lock() under its OS lock."""
    now = datetime.datetime.now().astimezone()  # written with its offset: "2026-11-29T18:02:10+01:00"
    path, held, beat, fresh = read_lock(env, now)
    other = held.get("id") and held["id"] != sid
    if not take:
        if held.get("id") == sid:
            if not recordlib.retried_remove(path):  # tried again for a second while a reader holds it (Windows)
                sys.exit(f"unlock: {recordlib.shown(env, path)} could not be removed (held open): run it again")
            print(f"unlock: {sid}")
        else:
            print(f"unlock: {sid} holds no lock here")
        return 0
    if pause():
        time.sleep(pause())
    if other and fresh:
        if not quiet:
            print(f"another coordinator holds the lock: {held['id']}, last beat {beat:%H:%M}: write no record; ask it "
                  "to hand off and stop, or wait")
        return 1
    # A tmp of this process and a replace tried again while the file is held open (recordlib.write_file).
    since = held.get("since") if not other and held else now.isoformat(timespec="seconds")
    try:
        recordlib.write_file(path, json.dumps({"id": sid, "since": since, "beat": now.isoformat(timespec="seconds")}))
    except OSError as fault:  # held open past the retries, read-only: one line, nothing on stdout (no take-over)
        sys.exit(f"lock: {recordlib.shown(env, path)} could not be written ({type(fault).__name__}): run it again")
    if other:  # said once written: a write that failed says no take-over
        print(f"stale lock of {held['id']} (last beat {held.get('beat', '?')}) taken over")
    print(f"lock: {sid}")
    return 0


def lock_wait(env, sid, minutes):
    """lock --wait: one try a minute until the lock is taken (0) or the minutes are over (1); the refusal is printed
    once. A scheduled run that asked the holder to hand off runs it in the background, so the freed lock (the holder's
    unlock, or its beat LOCK_MINUTES old) wakes the run even when the holder's reply is lost or held (0.49.2)."""
    end = time.monotonic() + minutes * 60
    tries = 0
    while lock(env, sid, True, quiet=tries > 0):
        tries += 1
        sys.stdout.flush()  # the refusal readable at once in a background command's output
        left = end - time.monotonic()
        if left <= 0:
            _, held, beat, _ = read_lock(env, datetime.datetime.now().astimezone())
            when = f"{beat:%H:%M}" if beat else "?"
            print(f"lock --wait: {held.get('id') or 'another coordinator'} still holds the lock after {minutes:g} min "
                  f"(last beat {when}): write no record; tell the person")
            return 1
        time.sleep(min(WAIT_EVERY, left))
    return 0


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        env_arg = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("sync", "add", "drop", "stale-handoffs", "set", "order", "show", "lock", "unlock",
                                   "role"):
        sys.exit(cli.usage(__doc__, __file__))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a title may hold a letter outside cp1252
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(env_arg, __file__)
    if args[0] in ("lock", "unlock"):
        wait = None
        if args[0] == "lock" and "--wait" in args:
            i = args.index("--wait")
            try:
                wait = float(args[i + 1])
            except (IndexError, ValueError):
                wait = -1.0
            if not wait >= 0:  # NaN too
                sys.exit("sessions.py lock <session id> --wait <minutes, 0 or more>")
            del args[i:i + 2]
        if len(args) < 2:
            sys.exit(f"sessions.py {args[0]} <session id>")
        sys.exit(lock(env, args[1], args[0] == "lock") if wait is None else lock_wait(env, args[1], wait))
    data = load(env)
    today = datetime.date.today().isoformat()
    if args[0] == "show":
        show(env, data, today)
        return
    if args[0] == "stale-handoffs":
        stale_handoffs(env, data)
        return
    if args[0] == "role":
        if len(args) != 2 or args[1] not in ROLES + (COORDINATOR,):
            sys.exit(f"sessions.py role <{'|'.join(ROLES + (COORDINATOR,))}>")
        if args[1] == COORDINATOR:  # 0.94.1: recorded by id, no row
            sid = (data.get(COORDINATOR) or {}).get("id", "") if isinstance(data.get(COORDINATOR), dict) else ""
        else:
            sid = next((s["id"] for s in data.get("sessions") or [] if s.get("role") == args[1]), "")
        print(sid or "none")
        sys.exit(0 if sid else 1)
    if args[0] == "sync":
        partial = "--partial" in args
        args = [a for a in args if a != "--partial"]
        if len(args) < 2:
            sys.exit(cli.usage(__doc__, __file__))
        sync(env, data, args[1], today, partial)
    elif args[0] == "add":
        if len(args) < 3:
            sys.exit(cli.usage(__doc__, __file__))
        add(env, data, args[1], args[2:], today)
    elif args[0] == "drop":
        if len(args) != 2:
            sys.exit(cli.usage(__doc__, __file__))
        drop(data, args[1])
    elif args[0] == "set":
        if len(args) < 3:
            sys.exit("sessions.py set <id|name> key=value ...")
        set_fields(env, data, args[1], args[2:], today)
    elif not args[1:]:  # no argument: the order as it is, printed; nothing written
        print("order:", ", ".join(data.get("order") or []) or "auto (the rule alone)")
        return
    else:
        data["order"] = [] if args[1:] == ["auto"] else [find(data, word)["id"] for word in args[1:]]
        print("order:", ", ".join(data["order"]) or "auto (the rule alone)")
    own_transcript(data)
    save(env, data)


if __name__ == "__main__":
    main()
