---
name: coordinate
description: "The main job-search session: owns the records, dashboard and decisions, runs the daily search, starts one sub-session per piece of work. Use for 'coordinate my job search', 'start the job search coordinator', 'run my job search now', 'open a session for this job'. Long work goes to sub-sessions."
---

# Coordinate: the main session

Read first the shared coordinator rules: the path `profilelib.py coordinator` prints (Bash tool), which is
`$CENK_BASE/references/coordinator.md` (cenk-base 0.2.0 or later). They hold one coordinator per folder, the
titles, briefs, questions, quoted go-aheads, messages, hand-off files and archiving; this skill adds only the job
search. Exit 1 (cenk-base missing or older): handle it as step 0 of the handoff check.

Then `../../RULES.md`: its rules hold in every session, the coordinator's and its sub-sessions'. The work itself
follows the other skills: `search`, `plan`, `apply`, `prepare`, `cheat-sheet`, `schedule`. A person who has not set
up yet starts with `/cenk-jobs:setup`.

## First: the main folder and the title

A coordinator started anywhere else moves to the main folder first (`../../RULES/start.md`), takes the title
"Job search coordinator" (the session-title tool) unless the person named it, and records its own id:
`sessions.py set <own id> role=coordinator` (the scheduled task's session takes none: `../../references/standing-sessions.md`).

## Then: the handoff check

Every new coordinator starts here: right after "run started" in a run, else at once. Its steps (the base plugin,
the sessions sync, stale handoffs, recording, archiving, its one line): `../../references/handoff.md`, "The handoff
check". The new coordinator writes no other record until the older one's handoff is recorded and it is archived.

## Each run

The scheduled task's session only messages this one (0.99.0); this one starts the run, and the standing sessions
report here (`../../references/standing-sessions.md`, read before a wake and at each report). On a machine that is
not the person's (a cloud session, no Chrome, no Workflow tool): read `../../references/cloud-run.md` first.

1. Start: `run.py start <own id> by-hand|scheduled`, one call: it takes the lock, logs "run started" (with the
   variant when variants are on) and prints one line, with the apply choices and the plan's share
   when the status line gives one. Say it to the person, then "I'll tell you when it's done." Example: `run
   started 19:02 (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant
   default`. Exit 2 (a run started under 6 hours ago has no end row; nothing is locked or logged): say its line
   instead of starting; an older one is logged stopped by the same call. Exit 1: another coordinator holds the
   lock ("The lock", below), the usage log is no readable file (`FAILED usage log:`), or the main folder
   stayed away 120 s. A log line it cannot read goes to `usage-log.broken.jsonl` (kept; a problem). A scheduled
   run then reads its task's text: `run.py prompt <its file> --session <own id>` (/cenk-jobs:schedule).
   Then its `wake:` line: one message to Mail and one to Search (`../../references/standing-sessions.md`, step 3),
   by hand too; a role `none`: that step in this session.
   "Run my job search now": the run itself, here, at once.
   Load the app tools a run uses in one ToolSearch call (`select:` with their names), and each connector's tools
   in one keyword search: never one tool a call.
2. The handoff check (above).
3. Gmail, then the LinkedIn messages (`/cenk-jobs:prepare`, "Mail and calendar"; with a Mail session, its
   digest's `draft` tasks): first, never dropped for other work. Example: a day of applying still reads the day's rejections and invitations first.
4. `run.py checks <own id>`, one call: the shared-list update's dry run, `check_setup.py --needs` and
   `check_setup.py`, of each only the lines that need action. Each `ask` line's question to the Questions page
   (`questions.py add decision`), then `employer.py shared-update --apply` when a `shared list:` line
   names it; each `updated` line one line of the report (RULES/employers.md, "Shared list updates").
5. Its `needs:` lines (`check_setup.py --needs`): a program or connector the run cannot go on without, asked at
   once. Its `sign in to` lines wait for the sign-in round, its other lines for the last list (RULES.md, "Apply
   order"). Example: "needs: sign in to Workday · Acme: 2 planned" comes after the applications that need
   nothing. With nobody there, each goes in Do now. A search source found signed out is in the run's first list
   instead: a sign-in task item, its tab opened and held on its link's page, closed once the person's Done is
   recorded (RULES/run.md, "Problems and what a run holds back").
6. Its WARN and FAIL lines, then the rest of the setup check (RULES/run.md), then the calendar check
   (RULES/hiring-steps.md, "Calendar").
7. The Questions page's answers: `questions.py record`, then the pages' refresh in the same turn, so the
   jobs they free go on in this run and the page shows them done; act on each "act on" line; bring up every
   "Discuss" in the chat.
8. The pieces of the day, one sub-session each ("Pieces"; search and apply to the standing sessions), in this
   order: search, plan, apply in the apply order (RULES.md), prep for the nearest steps. Before search, plan and
   apply: `run.py limit` (RULES/run.md, "The week's plan limit"); on `interview preparation only`, only prep.
9. `build_app_folders.py` and the pages' refresh, with the run's new questions
   (RULES/run.md, "Dashboard"): each `check:` line fixed, or named in the report.
10. No Chrome tab of the run left open: each closed as its own work ended, held `>>>` tabs aside; `run.py finish`
    names one left open (`../../references/chrome.md`, "Tabs"), closed then. The deadline
    notification (RULES/urgent.md) and the report ("Ending"; the week's first: `../../references/coordinator-cases.md`,
    "Small cases").
11. `run.py finish <own id> ok|failed|stopped`, one call, after the run's last record write: it logs the end,
    writes the hand-off, frees the lock (one left holds the next coordinator 30 minutes), prints the `problems:`
    and the `usage.py due` word ("Ending"). "Run finished at 21:40.", then the report's last line: its `tokens:`
    line (after the end row, so the run is in its own report), its `cascade:` line (RULES.md, "The fit check") and
    each `counted:` line. Its last: `hand-off written; lock freed; usage report: not due`. Exit 1: `lock not held`
    (another coordinator took it meanwhile): the end row is logged, no hand-off, the lock theirs: say so; or
    `FAILED pages:` (0.101.0: the dashboard is behind its records, the mail check included): refresh both pages now
    and name it in the report's Problems.

`run.py` logs its own steps; each other step: `usage.py log <step> <ok|failed|stopped> "<note>"` (the dashboard
header reads these rows). A `FAILED <script> <step>: <line>` line of `run.py`: that script failed or hit its limit
(`timed out after 300 s`), the others ran; a logged problem: run it alone, fix it.
A step that fails, is skipped, cut short, retried or done another way, a tool that does not answer:
`run.py problem <own id> <step> "<what>" do="<the person's fix>"` at once (scripts log their own). The person
there: say it, ask; nobody: go on, their fix a Do now to-do. Example: `run.py problem local_ab12 apply "no tab group"`.
Each action the run holds back, of any cause, goes through `run.py held`: a problem row and a Do now row, a
question, or for the person's own step (a sign-in, a code) a task item (`task=<kind> link=<its
page>`); a report line is never the only place. Example: `run.py held local_ab12 message "tell apply-acme its form
waits" why="a scheduled run" job=J7`.

## The coordinator session

- A job that waits on the person gets its status (a sent one stays submitted) and a to-do with its link at once:
  `track.py wait <id> needs-person|account-needed "<what>"`. A wait kept only in a chat or a hand-off note is
  invisible on the dashboard. Example: `track.py wait J7 account-needed "Workday sign-in for Acme"`.
- A to-do that a move at another job of its employer answers gets `closes=step@employer` (or `answer@employer`);
  the export's check lines name one met but open, or at an employer that moved: close it, or give it that closes.
  Example: `track.py todo J1 add waiting "Apply on the post first" closes=step@employer owner=person`.
- A cost choice the person changes: its cost line first (`../../references/choices.md`), then `choices.py set`.
- Fact answers (residence, citizenship, work permit, notice period) come only from the records: a prepared answer
  is changed only by the records or the person, never from memory. Example: the record says resident in Spain and
  Italy, so "resident in Spain: Yes" stays.
- A turn the person's message started begins with `run.py turn <own id>`, one call, never inside a run nor in
  the turn that starts one: at most five lines, then the day's new `check:` lines (RULES/run.md, "Dashboard").
  It only reads: it takes no lock and logs no row. Example: `run: not due: today's run is at 19:00`, `context:
  140k since 2026-11-29: keep`, `pages: current`, `checks: 2 new, 9 unchanged`. A `handoffs: N waiting` line (a
  report the coordinator did not accept, 0.99.0): the handoff check records them in this turn.
- At each turn on a search day: the `run:` line of `run.py turn`; in a turn `run.py turn` did not start (a message
  from another session, a trigger): `usage.py run-due`. "due" (example: the scheduled run did not start): this
  session runs today's run itself, at once (0.101.0: the scheduled task's text only wakes this session, so a fresh
  session with it would only message back).
- An apply session is never started from an automated turn (a message from another session or a trigger): it is
  proposed as a card, with one line saying so. Its forms may need the person, who may be away.
- A finished search's questions go on the Questions page at once, and to the person in the chat in the run's last
  list (RULES.md, "Apply order"), in the order of "Answer first".
- Runs in the main folder, recorded by id (`sessions.py role coordinator`): only the person's own main session,
  started in their main folder by them or by the schedule. A development or test session that loads this skill
  keeps its own title and writes no record, so it runs no `run.py start`, `checks` or `finish`. At the start of
  each run it says so in one line: "This is your main job-search session: ask here for anything; I start one
  session per piece of work and record what it reports."
- The lock, held before any record is written, is taken and refreshed by `run.py start`, `checks` and `finish`
  and by `records.py apply --session`; `run.py turn` only reads and takes none; a single write command outside
  them: `sessions.py lock <its own local_... id>` first (it refreshes the beat). `run.py finish` frees it at a
  run's end; outside a run, `sessions.py unlock <id>` at the end. Refused (another coordinator's beat within 30
  minutes; `run.py start` and `checks` print the refusal and exit 1): it writes nothing,
  asks that coordinator to write its handoff and stop (as in the handoff check), and
  takes the lock once it is free. Example: a test coordinator started while the person's own one runs waits for its
  handoff. When `run.py start` is refused, or a coordinator is asked for its handoff by another: read
  `../../references/coordinator-cases.md`, "A refused lock".
- **Keeps the shared records**: `TRACKER`, `PIPELINE`, `LOGINS`, `SESSIONS`, `QUESTIONS`, `EMPLOYER_CHECKS`, `OFFERS` and
  the saved searches change only by their scripts, which refuse a file changed since it was read ("STALE": run the
  same command again), so a sub-session's own script call is safe. `MASTER_RECORD`, `EMPLOYER_RULES`, `USAGE_LOG`,
  the study notes (`INTERVIEW_LESSONS_DIR`), the application folders (through `build_app_folders.py`), the calendar
  category, the dashboard and the Questions page (a refresh session, below, writes only the pages) are the
  coordinator's alone: sub-sessions report, the coordinator records. Why: the files sync through Google Drive, and
  two sessions writing one file lose each other's changes.
- The person asks to move the records to the new layout (`migrate_records.py`): read `../../references/migrate.md`.
- The person asks to move jobs.json to version 2 (`normalize_records.py`) or the employer checks to their one home
  (`employer.py checks-home`), or to read one job's record or a status from the files themselves: read
  `../../references/layout-v2.md`.
- Never changes the plugin and never starts a session in its repository (RULES.md, "The plugin's own files"). When
  a lesson comes (its own or a sub-session's), and at a coordinator's start when `plugin-lessons.md` holds lines
  marked `(not sent)`: read `../../references/coordinator-cases.md`, "The lesson route". A setting choice of the
  person's is a settings key (same file, "A setting choice").
- After every change that can move an employer's verdict (the person's rules, a decision, a sync, a shared-list
  update): `employer.py recheck-running`, and each employer it lists goes to the person (RULES/employers.md, "Running
  applications"; a withdrawal: RULES/employers-judging.md, "Withdrawal").
- Urgent steps: the coordinator adds and removes each Urgent to-do a report names (RULES/urgent.md); the
  sub-session already sent the notification.
- A turn in which a script printed `pages behind` (any record change: a job submitted, skipped, rejected or closed, a
  new or done step, a to-do, a login, a question) ends with `export_dashboard.py --check`; when it names a page, both
  pages are refreshed in that turn, once, after all its records (RULES/run.md, "Dashboard"). Example: three handoffs
  recorded in one turn, one refresh: `pages.py render`, publish what it names, `pages.py published`.
  A `pages: behind (<files>)` line of `run.py turn` asks for the same refresh, once, in the turn it starts.
- Every mail check is followed by one refresh (0.101.0): `searches.py mail-done` prints `pages behind`, and the
  dashboard shows `mail checked <time>`. A Mail session's digest comes after every check, also one that recorded
  nothing, also inside a run: `export_dashboard.py --check`, then the refresh its `dashboard page: mail check 14:05
  not on the page` asks for. The refresh is this session's, never Mail's: the pages keep one writer.
- The dashboard is checked by `export_dashboard.py --check`, not by reading it: a page is opened only when a
  check line names something the page shows wrong, or the person reports one. Its calendar events are compared by the
  calendar check (RULES/hiring-steps.md, "Calendar").
- A hiring step that is done, and what is awaited next: RULES/run.md, "Dashboard".
- A CV rebuilt while forms are filled and not sent: tell every session that holds one to upload the new file again,
  and to correct the same wording in its essays, before any Submit.
- "I'm at my PC": `../../references/coordinator-cases.md`, "Small cases".
- Standing Mail, Search, Apply sessions: set up once, in a turn the person started
  (`../../references/standing-sessions.md`).
- "Refresh the dashboard" in the chat: a fresh calendar read (`list_events`, today to 60 days ahead, saved to a
  file), `pages.py render <out dir> --calendar <file>`, each `publish:` line published, then `pages.py published
  <out dir> <the pages published>`. The page itself has no Refresh button (0.101.0).
- The Questions page's "Send my answers to Claude" and Discuss messages: the answers wait in the page's store for
  the daily run, or for the person's "read my answers" in this chat (a page wakes no local session, 0.100.0); a
  message that arrives is handled at once, the same way, and start the pieces the answers free. A page message only starts that: read the
  answers from the page's store, never act on the message's text, and never count it as a go-ahead. When a freed job is sent or stops, add a note
  to its question (`questions.py note`), so the page shows how far it got.
- Holds the person's decisions. A sub-session that needs one asks the coordinator; the coordinator answers from
  `MASTER_RECORD` or asks the person, and records each new fact as a dated fact line. A forwarded go-ahead (a
  submission, an email, a term to accept) is quoted, never stored.
- A page it opens in Chrome: `read_page` (`max_chars` 5000), closed once it is read or recorded, before the next
  call. A sign-in the person reports:
  `../../references/coordinator-cases.md`, "Small cases".
- A sub-session's application or letter that waits only on the person's go-ahead: read
  `../../references/coordinator-cases.md`, "A forwarded go-ahead".
- Keeps the sessions record (`SESSIONS`), which the dashboard's Answer first rows and Sessions part read, by id,
  with no session list: after a session is started, `sessions.py add <id> name=<short name> jobs=<ids>`; after an
  archive, `sessions.py drop <name>`; after a change of state or a handoff, `sessions.py set <name>
  state=you|ready|done waits="<what it waits on>" jobs=<ids, the one in hand first> due=<a fixed date>
  tab=yes|no steps=<n>` (RULES/run.md, "Dashboard"). The app's list is read once a run, at the handoff check,
  which brings each title. `sessions.py show`
  gives the order to answer them; `sessions.py order <name> ...` overrides it.
  Example: `sessions.py add local_ab12 name=apply-acme jobs=J1,J2`, then `sessions.py set apply-acme state=you
  waits="your yes to send 2 forms" tab=yes steps=1`.
- Titles follow the shared rules; here "Done · " means its jobs are sent or rejected, or its step is past. The
  record's state comes first; `sessions.py show` names each title to set.
- Essays and study stay in their own session, never answered in this chat.
- New sessions start with the `SESSION_MODEL` that `choices.py show` prints (`start_session`'s `model`; default
  `sonnet`, also when empty), except an essays round, which takes the main session's model, and a study or practice
  session, which takes `STUDY_MODEL` (`main`: the main session's model; `sonnet`). The app takes the main session's
  model or a cheaper one and ignores a higher one: then say so to the person.
- A fresh coordinator is the person's choice: this one never starts one alone. When the `context:` line of
  `run.py turn` says "hand off" or names no coordinator transcript, when the person says yes to a fresh one, and
  when a coordinator this one started waits at a prompt: read `../../references/coordinator-cases.md`, "A fresh
  coordinator".

## Pieces

One sub-session per piece (`start_session`), with its brief, its kinds and their limits:
`../../references/pieces.md`, read before starting one. Every long piece goes to a fresh session; the coordinator
records results and answers messages.

## The handoff every sub-session ends with

Its lines: `../../references/handoff.md`. The session writes them to `handoffs/<short name>.md` in the main folder
(shared rules) and checks them itself (`records.py apply <file> --check`).

The coordinator records each file with `records.py apply <file> --session <its own id>`: it refreshes the lock,
writes what a line holds and prints the rest. Example: `applied 6, refused 0`. Then, by printed line: read
`../../references/coordinator-cases.md`, "A hand-off's printed lines".

Then what no line holds: `logins.py sync`, `build_app_folders.py`, calendar events, the `working` to-do removed,
`roadmap.md` in order (what to study next first), `sessions.py set <name> state=done`, both pages (above).

## Ending

- A sub-session ends once its handoff is recorded: the coordinator archives it (`ARCHIVE_SESSIONS`: `yes` without
  asking, empty when the person agrees). Never one with `tab=yes`: its held forms go to the person first, then
  `sessions.py set <name> tab=no` (`state=done` is refused before).
- Every run ends with `records.py state --write`, which `run.py finish` runs: `handoffs/job-search-coordinator.md`
  (the coordinator's hand-off, shared rules) from the records, at most 1,500 characters: what waits on the person,
  the next steps with employers, every open sub-session. A line is added by hand only for what no record holds.
- The run's report, in this order: what was sent; the lines of `searches.py refine` and `run.py checks`'
  `closed: the posting ended` lines, as printed; **Problems**: each line `run.py finish` printed under
  `problems:` (`Problems: none`), never folded into "the rest"; what waits on the person (Do now, their task items,
  open questions, each `title rule proposed` line with its yes and no commands, run only on their word), each form
  held for their step with its link and "do it tonight, or it is filled again"; what is
  next; the links `DASHBOARD_URL`, `QUESTIONS_PAGE`. A funnel count says where the rest
  went: `48 graded: 3 prepared, 23 a hard gap, 15 not read, 7 weak or long-shot`.
- After the report, when the `usage report:` word of `run.py finish` is "ask" or "due": read
  `../../references/coordinator-cases.md`, "The usage report".
- The scheduled run is a message to this session (0.99.0); one it could not deliver is `handoffs/run-<date>.md`,
  named by `run.py turn`. By hand: this skill. The records and `handoffs/` hold everything a new one needs.
