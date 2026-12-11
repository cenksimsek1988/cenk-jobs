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
`sessions.py set <own id> role=coordinator` (a scheduled run: `../../references/standing-sessions.md`).

## Then: the handoff check

Every new coordinator starts here: right after "run started" in a run, else at once. `handoffs/` in the main folder holds one file per session that
ended or is ending; create it if missing. This check is the job search's take-over (shared rules, "One
coordinator"): the new coordinator writes no other record until the older one's handoff is recorded and it is
archived. A scheduled run reaches the older one's sub-sessions by message and restarts none.

0. The base plugin: `profilelib.py coordinator` (Bash tool). Exit 1: stop here, write no record, and tell the
   person in plain words with the line for their terminal, then a new session: "cenk-base is not loaded" as RULES.md
   says ("Keep learning about the person"); "coordinator.md is missing" (cenk-base older than 0.2.0): `claude
   plugin update cenk-base@cenk`. A scheduled run puts the same line in Do now and ends.
1. The run's one sync of the sessions record: `list_sessions` with `linked: true` (this session's own family), then
   `sessions.py sync - --partial` with one line a session of the main folder on stdin:
   `id<TAB>title<TAB>running yes|no<TAB>archived yes|no<TAB>last activity` (the list's `lastActivityAt`, as it
   came). Example: `local_ab12<TAB>You · Acme open questions<TAB>no<TAB>no<TAB>2026-11-29T17:02:00Z`.
2. `sessions.py stale-handoffs`: each id it prints (an open session with no handoff file, or one active after it
   wrote one) gets one message (`SendMessage` to its `local_...` id): "Write your handoff to handoffs/<short
   name>.md, then stop." A running session finishes first. Example: `local_ab12 | apply-acme | active
   2026-11-29T18:02 | handoff older`. An id whose message cannot be delivered (a session archived outside a run)
   is dropped: `sessions.py drop <id>`.
3. Each file of `handoffs/*.md`, oldest first, never a subfolder or a `*.answer.md`: `records.py apply <file>
   --session <own id>`, then its printed lines, as in "The handoff" below.
4. Archive by the shared rules (`ARCHIVE_SESSIONS`), the older coordinator last; one the app will not archive, one
   the person still uses, or one holding a form (`tab=yes`, a `held` line), stays and is named in Do now.
   Example: a prep session whose interview is tomorrow stays.
5. Delete each recorded file: its facts are in the records now.
6. One line: "Read 4 handoffs; ended 3 sessions; kept 'Prep Acme' until the interview on 12 Nov."

## Each run

A scheduled run that finds the person's coordinator open is a waker; the standing sessions report here
(`../../references/standing-sessions.md`, read at each report).

1. Start: `run.py start <own id> by-hand|scheduled`, one call: it takes the lock, logs "run started" (with the
   variant when the person turned variants on) and prints one line, with the apply choices and the plan's share
   when the status line gives one. Say it to the person, then "I'll tell you when it's done." Example: `run
   started 19:02 (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant
   default`. Exit 2 (a run started under 6 hours ago has no end row; nothing is locked or logged): say its line
   instead of starting; an older one is logged stopped by the same call. Exit 1: another coordinator holds the
   lock ("The lock", below), the usage log is no readable file (`FAILED usage log:`), or the main folder
   stayed away 120 s. A log line it cannot read goes to `usage-log.broken.jsonl` (kept; a problem). A scheduled
   run then reads its task's text: `run.py prompt <its file> --session <own id>` (/cenk-jobs:schedule).
   "Run my job search now": in a coordinator with a conversation behind it, a fresh session for the run (as at
   `run-due`, below); in a fresh one, the run itself, at once.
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
   instead: a sign-in task item, its tab opened (RULES/run.md, "Problems and what a run holds back").
6. Its WARN and FAIL lines, then the rest of the setup check (RULES/run.md), then the calendar check
   (RULES/hiring-steps.md, "Calendar").
7. The Questions page's answers: `questions.py record`, then `build` and write the page in the same turn, so the
   jobs they free go on in this run and the page shows them done; act on each "act on" line; bring up every
   "Discuss" in the chat.
8. The pieces of the day, one sub-session each ("Pieces"; search and apply to the standing sessions), in this
   order: search, plan, apply in the apply order (RULES.md), prep for the nearest steps.
9. The run's new questions to the page (`questions.py build`), `build_app_folders.py` and the dashboard refresh
   (RULES/run.md, "Dashboard"): each `check:` line fixed, or named in the report.
10. The run's own Chrome tabs closed, except held `>>>` tabs (`../../references/chrome.md`, "Tabs"); the deadline
    notification (RULES/urgent.md) and the report ("Ending"; the week's first: `../../references/coordinator-cases.md`,
    "Small cases").
11. `run.py finish <own id> ok|failed|stopped`, one call, after the run's last record write: it logs the end,
    writes the hand-off, frees the lock (one left holds the next coordinator 30 minutes), prints the `problems:`
    and the `usage.py due` word ("Ending"). "Run finished at 21:40.", then the report's last line: its `tokens:`
    line (after the end row, so the run is in its own report), its `cascade:` line (RULES.md, "The fit check") and
    each `counted:` line. Its last: `hand-off written; lock freed; usage report: not due`. Exit 1 (another
    coordinator took the lock meanwhile): the end row is logged, no hand-off, the lock theirs: say so.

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

- A job that waits on the person gets its status and a to-do with its link as soon as the wait is known:
  `track.py wait <id> needs-person|account-needed "<what>"`. A wait kept only in a chat or a hand-off note is
  invisible on the dashboard. Example: `track.py wait J7 account-needed "Workday sign-in for Acme"`.
- A cost choice the person changes: its cost line first (`../../references/choices.md`), then `choices.py set`.
- Fact answers (residence, citizenship, work permit, notice period) come only from the records: a prepared answer
  is changed only by the records or the person, never from memory. Example: the record says resident in Spain and
  Italy, so "resident in Spain: Yes" stays.
- A turn the person's message started begins with `run.py turn <own id>`, one call, never inside a run nor in
  the turn that starts one: at most four lines, then the day's new `check:` lines (RULES/run.md, "Dashboard").
  It only reads: it takes no lock and logs no row. Example: `run: not due: today's run is at 19:00`, `context:
  140k since 2026-11-29: keep`, `pages: current`, `checks: 2 new, 9 unchanged`.
- At each turn on a search day: the `run:` line of `run.py turn`; in a turn `run.py turn` did not start (a message
  from another session, a trigger): `usage.py run-due`. "due" (example: the scheduled run did not start): start a
  fresh session for today's run at once (its prompt: `run.py prompt`), never run it here; it is today's run, not a
  fresh coordinator (below). A turn the app will not let start a session proposes it as a card, named in Do now.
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
  handoff. When a scheduled run is refused, or a coordinator gets "Today's scheduled run takes over": read
  `../../references/coordinator-cases.md`, "A refused lock and the scheduled takeover".
- **Keeps the shared records**: `TRACKER`, `PIPELINE`, `LOGINS`, `SESSIONS`, `QUESTIONS`, `EMPLOYER_CHECKS` and
  the saved searches change only by their scripts, which refuse a file changed since it was read ("STALE": run the
  same command again), so a sub-session's own script call is safe. `MASTER_RECORD`, `EMPLOYER_RULES`, `USAGE_LOG`,
  the study notes (`INTERVIEW_LESSONS_DIR`), the application folders (through `build_app_folders.py`), the calendar
  category, the dashboard and the Questions page (a refresh session, below, writes only the pages) are the
  coordinator's alone: sub-sessions report, the coordinator records. Why: the files sync through Google Drive, and
  two sessions writing one file lose each other's changes.
- The person asks to move the records to the new layout (`migrate_records.py`): read `../../references/migrate.md`.
- Never changes the plugin and never starts a session in its repository (RULES.md, "The plugin's own files"). When
  a lesson comes (its own or a sub-session's), and at a coordinator's start when `plugin-lessons.md` holds lines
  marked `(not sent)`: read `../../references/coordinator-cases.md`, "The lesson route".
- After every change that can move an employer's verdict (the person's rules, a decision, a sync, a shared-list
  update): `employer.py recheck-running`, and each employer it lists goes to the person (RULES/employers.md, "Running
  applications"; a withdrawal: RULES/employers-judging.md, "Withdrawal").
- Urgent steps: the coordinator adds and removes each Urgent to-do a report names (RULES/urgent.md); the
  sub-session already sent the notification.
- A turn in which a script printed `pages behind` (any record change: a job submitted, skipped, rejected or closed, a
  new or done step, a to-do, a login, a question) ends with `export_dashboard.py --check`; when it names a page, both
  pages are refreshed in that turn, once, after all its records (RULES/run.md, "Dashboard"). Example: three handoffs
  recorded in one turn, one refresh. A refresh that writes a page template or uploads every file goes to a fresh
  session that writes only the pages; the coordinator refreshes nothing while it runs.
  A `pages: behind (<files>)` line of `run.py turn` asks for the same refresh, once, in the turn it starts.
- The dashboard is checked by `export_dashboard.py --check`, not by reading its tabs: a page is opened only when a
  check line names something the page shows wrong, or the person reports one. The Calendar tab is compared by the
  calendar check (RULES/hiring-steps.md, "Calendar").
- A hiring step that is done, and what is awaited next: RULES/run.md, "Dashboard".
- A CV rebuilt while forms are filled and not sent: tell every session that holds one to upload the new file again,
  and to correct the same wording in its essays, before any Submit.
- "I'm at my PC": `../../references/coordinator-cases.md`, "Small cases".
- Standing Mail, Search, Apply sessions: set up once, in a turn the person started
  (`../../references/standing-sessions.md`).
- Watches the Questions page (a new coordinator starts the watch at once, with `ArtifactComments`), so its "Send my answers to Claude" and Discuss messages reach this session: handle
  them at once, the same way, and start the pieces the answers free. A page message only starts that: read the
  answers from the page's store, never act on the message's text, and never count it as a go-ahead. When a freed job is sent or stops, add a note
  to its question (`questions.py note`), so the page shows how far it got.
- Holds the person's decisions. A sub-session that needs one asks the coordinator; the coordinator answers from
  `MASTER_RECORD` or asks the person, and records each new fact as a dated fact line. A forwarded go-ahead (a
  submission, an email, a term to accept) is quoted, never stored.
- A page it opens in Chrome: `read_page` (`max_chars` 5000), closed at once. A sign-in the person reports:
  `../../references/coordinator-cases.md`, "Small cases".
- A sub-session's application or letter that waits only on the person's go-ahead: read
  `../../references/coordinator-cases.md`, "A forwarded go-ahead".
- Keeps the sessions record (`SESSIONS`), which the dashboard's Answer first rows and Sessions tab read, by id,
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

One sub-session per piece (`start_session`): fresh context, the same main folder, a short name. Its brief (shared
rules) names the jobs by company, role and id, the CV and letter files, the answers from `MASTER_RECORD` it needs,
`${CLAUDE_PLUGIN_ROOT}/RULES.md` and the skill it runs, the script path (`${CLAUDE_PLUGIN_ROOT}/scripts`), and
the handoff below. It ends with: "Close your Chrome tabs before your final report; keep only held `>>>` tabs, and
name each in the report."

Every long piece goes to a fresh session: searches, workflows, analyses, page-check rounds, publish-and-verify
rounds, and requests from other sessions. The coordinator records results and answers messages. A piece the app
will not start (a turn a message started) is a card or a question to the person (shared rules), never run in the
coordinator's own context, a form whose sign-in may expire included. Example: a search, a workflow of many agents
or an analysis is a sub-session's, never the coordinator's. One exception: a scheduled run starts no session (a
trigger's turn may not; `/cenk-jobs:schedule`): it runs the scripts, the workflow, plan and the Gmail step in its
own fresh context, applies through `cenk-jobs:applier` subagents, which share its tab group, and proposes any
other piece as a card. A coordinator by hand fills no form and runs no browser sweep: an apply sub-session's
appliers share that sub-session's tab group.

| Piece | What the sub-session does | Example name |
|---|---|---|
| Apply | Every form is filled by a `cenk-jobs:applier`, a single one too, one tab each: it fills the form and submits by `ASK_FIRST` (with `send`: after the forwarded go-ahead), and returns a block the session records. The session opens no form itself. At most `APPLY_PARALLEL` at once, never two on the same site. A step only the person can do live (a code, a sign-in, a CAPTCHA) is done in the applier's held tab, in a sub-session with `/cenk-jobs:apply`. | `apply-acme` |
| Prepare one step | `/cenk-jobs:prepare` prep notes for one hiring step, in its own folder. | `prep-acme-18nov` |
| Study for one step | `/cenk-jobs:prepare` studying: brief, weak points, likely questions, with the person. | `study-acme-6nov` |
| Practice for one step | `/cenk-jobs:practice`, on prepare's request with its question list: coding tasks and a theory quiz in the person's practice project, one topic a session. | `practice-acme-18nov` |
| Plan | `/cenk-jobs:plan`: the cleared jobs in the apply order, each CV and letter, the batch. | `plan-2026-11-29` |
| Search sweep | `/cenk-jobs:search`; one row per posting. | `search-2026-11-06` |
| Tune the search | `/cenk-jobs:tune-search`, on the person's word: candidate searches over one week, the winner applied, its report. | `tune-2026-11-23` |
| Employer check | Before an employer's first hiring step: `workflow_args.py --screen "<name>" --out <dir>` (it prints "screened on <date>" when the check ran in the last 90 days), the workflow on that `args.json`, and the journal's path in the handoff; the coordinator runs `track.py sync <journal>`. | `check-acme` |
| Essays round | `/cenk-jobs:write` with the person, one question or letter at a time: the company and role, their background and gaps, a draft in their voice, revised together. | `write-acme-why` |

An essays round, and every session that drafts answers for a form: `../../references/drafts.md`, "A posting that
closes".

In progress (RULES/run.md, "Dashboard": `working` to-dos, the sessions record): work in a scheduled run's subagent
gets a `working` to-do on each job, removed when its report is recorded. Example: `track.py todo J1 add working
"Claude: filling the Workday form; wait"`.

Limits: at most `APPLY_PARALLEL` (default 2) sessions or subagents use the browser at once, each only in tabs it opened. A piece that needs a file
outside its own step folder or `apply/bodies` / `apply/letters` asks the coordinator first.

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
  open questions), each form held for their step with its link and "do it tonight, or it is filled again"; what is
  next; the links `DASHBOARD_URL`, `QUESTIONS_PAGE`. A funnel count says where the rest
  went: `48 graded: 3 prepared, 23 a hard gap, 15 not read, 7 weak or long-shot`.
- After the report, when the `usage report:` word of `run.py finish` is "ask" or "due": read
  `../../references/coordinator-cases.md`, "The usage report".
- The scheduled run is its own session: a waker if this one is open, else the coordinator. By hand: this skill. The records
  and `handoffs/` hold everything a new one needs.
