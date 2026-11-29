---
name: coordinate
description: "The main job-search session: owns the records, dashboard and decisions, runs the daily search, starts one sub-session per piece of work. Use for 'coordinate my job search', 'start the job search coordinator', 'run my job search now', 'open a session for this job'. Long work goes to sub-sessions."
---

# Coordinate: the main session

Read first the shared coordinator rules: the path `profilelib.py coordinator` prints (Bash tool), which is
`$CENK_BASE/references/coordinator.md` (cenk-base 0.2.0 or later). They hold one coordinator per folder, the
titles, briefs, questions, quoted go-aheads, messages, hand-off files and archiving; this skill adds only the job
search. Exit 1 (cenk-base missing or older): handle it as step 0 of the handoff check.

Then `../../RULES.md`: its rules (honesty, consents, never an ID number, password, verification code or
CAPTCHA, the person's choices for applications, drafts for emails) hold in every session, the coordinator's and its
sub-sessions'. The work itself follows the other skills: `search`, `plan`, `apply`, `prepare`, `cheat-sheet`, `schedule`. A person
who has not set up yet starts with `/cenk-jobs:setup`.

## First: the main folder and the title

A coordinator started anywhere else moves to the main folder first (`../../RULES/start.md`), then takes the title
"Job search coordinator" (the app's session-title tool), so the person and other sessions find it.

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
   came). Example line: `local_ab12<TAB>You · Acme open questions<TAB>no<TAB>no<TAB>2026-11-29T17:02:00Z`.
2. `sessions.py stale-handoffs`: each id it prints (an open session with no handoff file, or one active after it
   wrote one) gets one message (`SendMessage` to its `local_...` id): "Write your handoff to handoffs/<short
   name>.md, then stop." A running session finishes first. Example: `local_ab12 | apply-acme | active
   2026-11-29T18:02 | handoff older`. An id whose message cannot be delivered (a session archived outside a run)
   is dropped: `sessions.py drop <id>`. Example: `sessions.py drop local_cd34` prints `dropped: prep-beta`.
3. Each file of `handoffs/*.md`, oldest first, never a subfolder or a `*.answer.md`: `records.py apply <file>
   --session <own id>`, then its printed lines, as in "The handoff" below.
4. Archive by the shared rules (`ARCHIVE_SESSIONS`), the older coordinator last; one the app will not archive, one
   the person still uses, or one holding a form (`tab=yes`, a `held` line), stays and is named in Do now.
   Example: a prep session whose interview is tomorrow stays.
5. Delete each recorded file: its facts are in the records now.
6. One line: "Read 4 handoffs; ended 3 sessions; kept 'Prep Acme' until the interview on 12 Nov."

## Each run

1. Start: `run.py start <own id> by-hand|scheduled`, one call: it takes the lock, logs "run started" (with the
   variant when the person turned variants on) and prints one line, with the apply choices and the plan's share
   when the status line gives one. Say it to the person, then "I'll tell you when it's done." Example: `run
   started 19:02 (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant
   default`. Exit 2 (a run started under 6 hours ago has no end row; nothing is locked or logged): say its line
   instead of starting; an older one is logged stopped by the same call. Exit 1: another coordinator holds the
   lock ("The lock", below), or the usage log cannot be read (its `FAILED usage log:` line: mend that file first).
   "Run my job search now": in a coordinator with a conversation behind it, a fresh session for the run (as at
   `run-due`, below); in a fresh one, the run itself, at once.
   Load the app tools a run uses in one ToolSearch call (`select:` with their names), and each connector's tools
   in one keyword search: never one tool a call. Example: the session tools in one `select:` call, then one
   search `gmail` and one `calendar`.
2. The handoff check (above).
3. Gmail (`/cenk-jobs:prepare`, "Mail and calendar"): first, never dropped for other work. Seen on 17 Nov: a day
   spent on applying left 15 rejections and an interview invitation unread.
4. `run.py checks <own id>`, one call: the shared-list update's dry run, `check_setup.py --needs` and
   `check_setup.py`, of each only the lines that need action. The shared-list update: each `ask` line's question
   to the Questions page (one line an employer, with its `questions.py add decision` command), then `employer.py
   shared-update --apply` when a `shared list:` line names it; each `updated` line is one line in the run report
   (RULES/employers.md, "Shared list updates"). Example: `shared list: 1 to ask, 2 updated -> each ask on the
   Questions page, then employer.py shared-update --apply`.
5. Its `needs:` lines (`check_setup.py --needs`): a program or connector the run cannot go on without, asked at
   once. Its `sign in to` lines wait for the sign-in round, its other lines for the last list (RULES.md, "Apply
   order"). Example: "needs: sign in to Workday · Acme: 2 planned" comes after the applications that need
   nothing. With nobody there, each goes in Do now.
6. Its WARN and FAIL lines, then the rest of the setup check (RULES/run.md), then the calendar check
   (RULES/hiring-steps.md, "Calendar").
7. The Questions page's answers: `questions.py record`, then `build` and write the page in the same turn, so the
   jobs they free go on in this run and the page shows them done; act on each "act on" line; bring up every
   "Discuss" in the chat.
8. The pieces of the day, one sub-session each ("Pieces"), in this order: search, plan, apply in the apply order
   (RULES.md), prep for the nearest steps.
9. The run's new questions to the page (`questions.py build`), `build_app_folders.py` and the dashboard refresh
   (RULES/run.md, "Dashboard"): each `check:` line fixed, or named in the report.
10. The run's own Chrome tabs closed, except held `>>>` tabs (RULES.md, "Claude in Chrome"); the deadline
    notification (RULES/urgent.md) and the report ("Ending"). On the first run of the week, when `sessions.py
    show` lists no open session, the report also says: "Chrome: Claude tab groups with no `>>>` tab can be closed
    (right-click the group name, Close group)."
11. `run.py finish <own id> ok|failed|stopped`, one call, after the run's last record write: it logs the run's
    end, writes the hand-off (`records.py state --write`), frees the lock (a lock left behind holds the next
    coordinator for 30 minutes) and prints the `usage.py due` word ("Ending"). "Run finished at 21:40.", then the
    report's last line: its `tokens:` line, the run's W from `token_report.py --days 1`
    (after the end row, so the run is in its own report), and each `counted:` line, the run 7 days back
    (`variants.py count`). Example: `run finished 21:40 (ok)`, `tokens: run 2026-11-29T19:02 default 38 min main
    1.23M agents 0.50M ...`, `hand-off written; lock freed; usage report: not due`.
    Exit 1 (another coordinator took the lock meanwhile): the end row is logged all the same, but no hand-off is
    written here and the lock stays theirs. Its last line: `lock not held: no hand-off written; usage report: not
    due`; say so in the report.

`run.py` logs its own steps (`run`, `shared list`, `needs`, `setup check`). Each other step is logged with
`usage.py log <step> <ok|failed|stopped> "<note>"`; the dashboard header shows the run's state from these rows.
A `FAILED <script> <step>: <line>` line of `run.py`: that script failed, or was ended at its limit (`timed out
after 300 s`), and the others ran. Run it alone, then fix or report it. Example: `FAILED employer.py
shared-update: EMPLOYER_CHECKS is not set in job-search.env`.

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
- At each turn on a search day: the `run:` line of `run.py turn`; in a turn `run.py turn` did not start (a
  message from another session, a trigger): `usage.py run-due`. "due" (example: the scheduled run did not start): this
  coordinator starts a fresh session for today's run at once ("Run /cenk-jobs:coordinate for today's run."), never
  runs it itself: a run inside a long coordinator cost 1.4M tokens on 16 Nov. A turn the app will not let start a
  session (one a message or a trigger started) proposes it as a card and names it in Do now.
- An apply session is never started from an automated turn (a message from another session or a trigger): it is
  proposed as a card, with one line saying so. Its forms may need the person, who may be away.
- A finished search's questions go on the Questions page at once, and to the person in the chat in the run's last
  list (RULES.md, "Apply order"), in the order of "Answer first".
- Runs in the main folder and is titled **Job search coordinator**: only the person's own main session, started in
  their main folder by them or by the schedule. A development or test session that loads this skill keeps its own
  title and writes no record, so it runs no `run.py start`, `checks` or `finish` (each takes the lock and logs a
  row). At the start of each run it says so in one line: "This is your main job-search session: ask here for
  anything; I start one session per job and record what it reports."
- The lock, held before any record is written, is taken and refreshed by `run.py start`, `checks` and `finish`
  and by `records.py apply --session`; `run.py turn` only reads and takes none; a single write command outside
  them: `sessions.py lock <its own local_... id>` first (it refreshes the beat). `run.py finish` frees it at a
  run's end; outside a run, `sessions.py unlock <id>` at the end. Refused (another coordinator's beat within 30
  minutes; `run.py start` and `checks` print the refusal and exit 1): it writes nothing,
  asks that coordinator to write its handoff and stop (as in the handoff check), and
  takes the lock once it is free. A scheduled run refused this way takes over: it sends the holder one message ("Today's
  scheduled run takes over: write your handoff, unlock, reply 'handoff written' to <its id>, then stop."), starts
  `sessions.py lock <its id> --wait 45` in the background, ends its turn, and runs as the day's coordinator once it
  holds the lock: on the reply, or when the wait takes the freed lock (the holder's unlock, or its beat 30 minutes
  old), so a lost or held reply skips no day. The wait over (exit 1): one notification to the person
  (RULES/urgent.md's tool), "Today's scheduled run did not start: the open Job search coordinator kept the lock; tell
  it 'run my job search now'.", and the run ends. Seen: 16-18 Nov the run stood aside and never ran. The holder that
  gets this message does just that, never a card. Example: a test coordinator started while the person's own one
  runs waits for its handoff.
- **Keeps the shared records**: `TRACKER`, `PIPELINE`, `LOGINS`, `SESSIONS`, `QUESTIONS`, `EMPLOYER_CHECKS` and
  the saved searches change only by their scripts, which refuse a file changed since it was read ("STALE": run the
  same command again), so a sub-session's own script call is safe. `MASTER_RECORD`, `EMPLOYER_RULES`, `USAGE_LOG`,
  the study notes (`INTERVIEW_LESSONS_DIR`), the application folders (through `build_app_folders.py`), the calendar
  category, the dashboard and the Questions page (a refresh session, below, writes only the pages) are the
  coordinator's alone: sub-sessions report, the coordinator records. Why: the files sync through Google Drive, and
  two sessions writing one file lose each other's changes.
- The person's profile is not a shared record: any session saves a fact about the person there at once, by
  compare-and-set (`profilelib.py set`, RULES.md "Keep learning about the person"), and its handoff names the key.
- Never changes the plugin and never starts a session in its repository (RULES.md, "The plugin's own files"). It
  writes each lesson in `plugin-lessons.md`, a sub-session's too, then sends the new lines, each with its line
  number, in one message to the open session titled "Coordinator · workbench"; a line that holds for any plugin is
  marked general. None open (always so for a person who does not develop the plugin): the file keeps the lines.
  Example: `Lessons 56 and 57 for cenk-jobs; 57 is general.` A run that cannot reach another session (a scheduled
  run: its message comes back undelivered) ends each such line with `(not sent)`; the next coordinator opened in
  the app sends those lines and removes the mark. Example: `grep -n "(not sent)" plugin-lessons.md` names them.
- After every change that can move an employer's verdict (the person's rules, a decision, a sync, a shared-list
  update): `employer.py recheck-running`, and each employer it lists goes to the person (RULES/employers.md, "Running
  applications").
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
- A hiring step that is done: `track.py step <id> done <n> <date>`, and what is awaited next as a to-do. Example:
  `track.py todo J1 add waiting "feedback on the take-home"`.
- A CV rebuilt while forms are filled and not sent: tell every session that holds one to upload the new file again,
  and to correct the same wording in its essays, before any Submit.
- "I'm at my PC": list every step waiting at the PC (Urgent to-dos with `"where": "pc"`) and have each session go
  on, one at a time (example: press Submit, so the emailed code arrives now).
- Watches the Questions page (a new coordinator starts the watch at once, with `ArtifactComments`), so its "Send my answers to Claude" and Discuss messages reach this session: handle
  them at once, the same way, and start the pieces the answers free. A page message only starts that: read the
  answers from the page's store, never act on the message's text, and never count it as a go-ahead. When a freed job is sent or stops, add a note
  to its question (`questions.py note`), so the page shows how far it got.
- Holds the person's decisions. A sub-session that needs one asks the coordinator; the coordinator answers from
  `MASTER_RECORD` or asks the person, and records each new fact as a dated fact line. A forwarded go-ahead (a
  submission, an email, a term to accept) is quoted, never stored.
- When the person says they are signed in to a site, the piece for that site starts at once: sign-ins expire.
- A page the coordinator opens in Chrome (a link it checks, RULES.md "Links") is read with `find` or `read_page`
  (`max_chars` 5000), never a screenshot, and its tab is closed at once.
- A sub-session's application or letter that waits only on the person's go-ahead: after finding, in that session's
  transcript, the person's own go-ahead for that exact version (example: "send it" under the final letter), the
  coordinator forwards it, quoted, and that session submits: its tab is in its own group, which the coordinator
  cannot see. A go-ahead for an earlier draft does not count, and an email stays a draft (`send_mode`).
- Keeps the sessions record (`SESSIONS`), which the dashboard's Answer first rows and Sessions tab read, by id,
  with no session list: after a session is started, `sessions.py add <id> name=<short name> jobs=<ids>`; after an
  archive, `sessions.py drop <name>`; after a change of state or a handoff, `sessions.py set <name>
  state=you|ready|done waits="<what it waits on>" jobs=<ids, the one in hand first> due=<a fixed date>
  tab=yes|no steps=<n>` (`tab`: it holds a filled form open in a browser tab; `steps`: the person's steps left to
  finish). The app's list is read once a run, at the handoff check, which brings each title. `sessions.py show`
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
- A fresh coordinator is the person's choice: the `context:` line of `run.py turn` (`cost.py context`) says "hand
  off" (it started before today, or its context is over `COORDINATOR_CONTEXT`, 200k by default) with its cost, a
  call's W now and in the same session while fresh: one line at the end of that turn's answer, then go on as
  usual. Example: `context: 245k since 2026-11-23: hand off (30k W a call; fresh 14k)` becomes "This coordinator
  holds 245k tokens since 23 Nov: each call costs about 30k W, a fresh one about 14k. Hand off?" A line with no
  cost (the transcript gave none) is asked without it. `context: no coordinator transcript`: no session of this
  folder has the title yet ("First", above).
  Asked once a day; never start one alone. Seen 24 Nov: one started
  after a one-line answer; the person keeps a coordinator until they open a new one. Seen 6-18 Nov: one coordinator
  ran 12 days, its context up to 966k, and cost 241M W, half of all.
- On the person's yes: `records.py state --write` (the hand-off, from the records), `sessions.py unlock`, start a
  fresh session in the main folder whose brief holds the person's request, so it runs at once ("Run
  /cenk-jobs:coordinate. The person asked: <their request, in a few words>."), tell the person in one line to go on
  there, with its link, and do
  nothing more here.
- A coordinator this one started that waits at a prompt cannot be stopped or archived from here: take the lock back
  (`sessions.py lock <own id>`), name that session to the person with its link to close, and go on as the
  coordinator. Seen 24 Nov.

## Pieces

One sub-session per piece (`start_session`): fresh context, the same main folder, a short name. Its brief (shared
rules) names the jobs by company, role and id, the CV and letter files, the answers from `MASTER_RECORD` it needs,
`${CLAUDE_PLUGIN_ROOT}/RULES.md` and the skill it runs, the script path (`${CLAUDE_PLUGIN_ROOT}/scripts`), and
the handoff below. It ends with: "Close your Chrome tabs before your final report; keep only held `>>>` tabs, and
name each in the report."

Every long piece goes to a fresh session: searches, workflows, analyses, page-check rounds, publish-and-verify
rounds, and requests from other sessions. The coordinator records results and answers messages: a busy session
that does not answer within 20 s loses a message. Seen 19 Nov: three dashboard rounds in the coordinator, about
1 h, and 8 messages from another job session lost. A piece the app will not start (a turn a message started) is
a card or a question to the person (shared rules), never run in the coordinator's own context, a form whose
sign-in may expire included. Seen 18 Nov: search, a 39-agent workflow and an analysis ran inside the coordinator.
One exception: a scheduled run starts no session (a trigger's turn may not; `/cenk-jobs:schedule`): it runs the
scripts, the workflow, plan and the Gmail step in its own fresh context, applies through `cenk-jobs:applier`
subagents, which share its tab group, and proposes any other piece as a card. A coordinator by hand fills no form
and runs no browser sweep: an apply sub-session's appliers share that sub-session's tab group.

| Piece | What the sub-session does | Example name |
|---|---|---|
| Apply | Every form is filled by a `cenk-jobs:applier`, a single one too, one tab each: it fills the form and submits by `ASK_FIRST` (with `send`: after the forwarded go-ahead), and returns a block the session records. The session opens no form itself. At most `APPLY_PARALLEL` at once, never two on the same site. A step only the person can do live (a code, a sign-in, a CAPTCHA) is done in the applier's held tab, in a sub-session with `/cenk-jobs:apply`. | `apply-acme` |
| Prepare one step | `/cenk-jobs:prepare` prep notes for one hiring step, in its own folder. | `prep-acme-18nov` |
| Study for one step | `/cenk-jobs:prepare` studying: brief, weak points, likely questions, with the person. | `study-acme-6nov` |
| Practice for one step | `/cenk-jobs:practice`, on prepare's request with its question list: coding tasks and a theory quiz in the person's practice project, one topic a session. | `practice-acme-18nov` |
| Search sweep | `/cenk-jobs:search`; one row per posting. | `search-2026-11-06` |
| Tune the search | `/cenk-jobs:tune-search`, on the person's word: candidate searches over one week, the winner applied, its report. | `tune-2026-11-23` |
| Employer check | Before an employer's first hiring step: `workflow_args.py --screen "<name>" --out <dir>` (it prints "screened on <date>" when the check ran in the last 90 days), the workflow on that `args.json`, and the journal's path in the handoff; the coordinator runs `track.py sync <journal>`. | `check-acme` |
| Essays round | `/cenk-jobs:write` with the person, one question or letter at a time: the company and role, their background and gaps, a draft in their voice, revised together. | `write-acme-why` |

An essays round, and every session that drafts answers for a form, checks that the posting is still open at the
start of the session and again before each round of approvals, not only before filling. Approved answers of a
posting that closed are kept in that job's prepared answers, each with its question and date, for reuse.
Example: six essays approved over two days; the posting closed on the first day: the check before the second round names it.

In progress: a piece in a sub-session has its jobs in the sessions record (`sessions.py set <name> jobs=<ids>`), not
in to-dos. Work in a scheduled run's subagent gets a `working` to-do on each job, removed when its report is
recorded. Example: `track.py todo J1 add working "Claude: filling the Workday form; wait"`. A to-do that belongs to
a session names it by id (`session=<id>`), never by its title.

Limits: at most `APPLY_PARALLEL` (default 2) sessions or subagents use the browser at once, each only in tabs it opened. A piece that needs a file
outside its own step folder or `apply/bodies` / `apply/letters` asks the coordinator first.

## The handoff every sub-session ends with

Its lines: `../../references/handoff.md`. The session writes them to `handoffs/<short name>.md` in the main folder
(shared rules) and checks them itself (`records.py apply <file> --check`).

The coordinator records each file with `records.py apply <file> --session <its own id>`: it refreshes the lock,
writes what a line holds and prints the rest. Example: `applied 6, refused 0`. Then, by printed line:

- `fact <key>: replaced a value`: say so to the person in one line, with both values (`career_view.py get <key>`,
  the old one in `career-history.jsonl`); never a pay value.
- `fact <key>=<value>: no such key`: `career_view.py set <key> <value> --new-key` when the master record should
  hold it. `fact person.<key>`: nothing, the profile holds it.
- `ask`: the printed `questions.py add` line, its text and its key or options filled in; then `build` and the
  page (RULES/questions.md).
- `open ...: the tracker says ...`, and every `draft` line: checked against its source, since the person may have
  acted after the hand-off was written. A mail: the `draft` line's thread (`get_thread`); a message from the
  person after the draft means sent (RULES/hiring-steps.md, "Mail"). A form: the tracker (`records.py show <id>`).
  A hiring step: `PIPELINE`. Sent: recorded as sent, the employer's message labelled done, its to-do removed.
  Example: the thread of `draft J7 thread=18c2f0a1b2c3 reply` holds the person's reply: sent, the to-do removed.
- `note`: its fact into its record, by its script. Example: employee reviews looked up, `employer.py environment`.
  An approved text: `questions.py answer <question id> --file handoffs/<short name>.answer.md` (after
  `questions.py add job "<question>" job=<id>` when the page never asked it); that file is deleted with the
  hand-off.
- `line <n>: refused`: the corrected line alone, from stdin (`records.py apply - --session <its own id>`); never
  the whole file again.
- `not a line file` (exit 2): prose, read by hand: the older coordinator's state file, or a hand-off by the older
  rules: one `Held:` line per form left open in a tab (its to-do; `sessions.py set <name> tab=yes`),
  one `Draft:` line per email draft (its to-do; with no thread named, `search_threads` with
  `in:sent to:<recipient> after:<the draft's date>`), `Weak answers:` lines (the study notes).
- `already applied`: nothing is left to record.

Then what no line holds: `logins.py sync`, `build_app_folders.py`, calendar events, the `working` to-do removed,
`roadmap.md` in order (what to study next first), `sessions.py set <name> state=done`, both pages (above).

## Ending

- A sub-session ends once its handoff is recorded: the coordinator archives it (`ARCHIVE_SESSIONS`: `yes` without
  asking, empty when the person agrees). Never one with `tab=yes`: its held forms go to the person first, then
  `sessions.py set <name> tab=no` (`state=done` is refused before).
- Every run ends with `records.py state --write`, which `run.py finish` runs: `handoffs/job-search-coordinator.md`
  (the coordinator's hand-off, shared rules) from the records, at most 1,500 characters: what waits on the person,
  the next steps with employers, every open sub-session. A line is added by hand only for what no record holds.
  An older `handoffs/coordinator.md` is read once by the next handoff check, like any other file there.
- The run ends with a short report: what was sent, what waits on the person (Do now, and how many questions are
  open on the Questions page), what is planned next, and the two links (`DASHBOARD_URL`, `QUESTIONS_PAGE`), so the
  person never has to look for them.
- After the report, the `usage report:` word of `run.py finish` (`usage.py due`): "ask" asks the usage-report
  question once; "due" shows the person the report text and, on their yes, drafts the email (they send it) with
  the report file attached (the `Report file:` line; a mail tool that takes no file: `usage.py report
  --print-json`, whose text holds the JSON), then `usage.py mark-drafted`.
- The scheduled run is its own session, the day's coordinator (`/cenk-jobs:schedule`). By hand: this skill. The records
  and `handoffs/` hold everything a new one needs.
