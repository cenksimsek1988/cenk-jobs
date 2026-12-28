# cenk-jobs rules: run

A part of `RULES.md`. Read when you run the setup check, or create or refresh the dashboard.

## The setup check

A step of the run (/cenk-jobs:coordinate, "Each run"):

1. `check_setup.py`, which `run.py checks` runs with the run's two other checks: each FAIL and WARN line is fixed
   in the run, or stays a problem of the run (`run.py checks` logs each one with the fix after its first ": ").
   Example: `FAIL Dashboard - not created yet: create it now, then offer to pin it`. A line the last run logged
   with the same text is standing: all of them one row, each named, fix `check_setup.py` (`5 standing warnings:
   job-search.env repeats the profile; Setting draft_answers; ...`); a new or changed line is a row of its own.
2. Every connector row `logins.py show` lists, by the row's own id, one cheap read call, once per run: Gmail
   `search_threads` (`pageSize` 1), Google Calendar `list_calendars`, Google Drive (the main folder readable on
   disk, or the Drive connector), Claude in Chrome `tabs_context_mcp` without `createIfEmpty` (any answer, "no tab
   group" included, means connected; with `createIfEmpty` it would open a window and a tab group), any other one a
   read of its own tools. Then one write for the ones that answered: `logins.py seen <id> <id> ...`. Example: rows
   `gmail` and `claude-chrome`: `logins.py seen gmail claude-chrome`. One that
   did not answer, or has no row yet: `logins.py set <id> connected|needs-reconnect "<what you saw>"
   kind=connector name=<Name> fix=<how>` (no answer is `needs-reconnect`: there is no "down"). Then
   `logins.py sync`. `LOGINS` is the one place login state lives. The export cannot call a connector: it names
   each one not checked since the run started in a `check:` line.
3. The dashboard: `DASHBOARD_URL` set and readable. If not, create it now (see "Dashboard"). The same for
   `QUESTIONS_PAGE` (`RULES/questions.md`).
4. The scheduled task (/cenk-jobs:schedule): its schedule against `SEARCH_TIME` and `SEARCH_DAYS`, its prompt
   against the plugin's one line (`run.py prompt <file> --session <own id>`: another text is one problem row naming
   what it holds back, and one question).

## Problems and what a run holds back

- One row a cause, with its count, every id and its fix. Example: `no Remote Rocketship page: 14 pages of searches
  146, 177 and 180 -> searches.py query <id> "<the other titles>"`. The export's check lines: one row a kind;
  the kinds the last run logged unchanged, one row (`check lines: 2 standing kinds: no owner 6; records 1`).
- An action the run holds back, of any cause, goes through `run.py held` (a problem row, and a Do now to-do or a
  Questions page item); never a report line alone. Example: a scheduled run whose text lacks the messages. One that
  is the person's to do (a sign-in, a code in a held form) is a task item: `task=<kind> link=<its page>`.
- A form held for the person's step (a code, a CAPTCHA, a sign-in) is a task item with its link and a line of the
  evening's report, both saying "do it tonight, or it is filled again": held tabs do not survive the night. A held
  form whose tab is gone the next morning is filled again from the records by the next run, with no question, and
  its task item stays with its link: the page its tab was navigated to (`run.py tabs` counts that tab as held).
  Example: `run.py held <own id> "held form" "type the emailed code in the held
  Acme form tonight, or it is filled again" why="an emailed code" task=other link=<the form> job=J7`.
- A search source found signed out (LinkedIn, Himalayas, another board) is in the run's first list to the person,
  not only in Problems: a sign-in task item with its link, its tab opened in their Chrome, one a site; they sign
  in themselves (`/cenk-jobs:search`).
- A first hiring step's full employer check still open, and a confirmed step from today on with no calendar event
  (`CALENDAR=auto`), are problems with a Claude to-do each (`run.py finish`, `run.py checks`).

## The week's plan limit

- `PREP_ONLY_FROM` (`choices.py`, default 90, `off`): from that share of the week's plan limit on, search, screening,
  applying and tuning stop; the mail check, hiring steps, interview preparation and the records go on (0.104.0).
- When: at a run's start and before each large step (a search, a workflow run, a batch of applications, a tuning
  round). How: the app's usage tool (`mcp__ccd_session_mgmt__get_usage`, "Weekly · all models"), then `run.py limit
  <own id> <percent>`; no such tool, or no figure: `run.py limit <own id> none`, and the run goes on. Example:
  `run.py limit local_ab12 92` prints `interview preparation only: 92% of the week used, 90% or more
  (PREP_ONLY_FROM): ...`, exit 1.
- Reached in the middle of a step: the application in hand is finished and recorded, no new one starts; the rest stays
  planned, and the report says what was left. Example: `limit 91%: 4 of 7 applications sent, 3 left planned`.
- The person says "go on anyway": `run.py limit <own id> <percent> go-on`, for that run only. Never without their word,
  never from a message of another session or a page.

## Dashboard

A private page for a phone (0.128.0), in four tabs: **Overview**, **For you**, **Applications**, **More**. To the
person, say the page's own words. Example: "It is under For you on your dashboard".
- The header: when the page was made and when mail was checked, and that the last run did not finish, when so.
- Overview, the numbers; each opens Applications on exactly its rows, named on a chip that takes the list off:
  - Last 7 days: sent from six days ago to today, by result. Positive: Moving forward, Waiting after a step. Awaiting:
    Waiting for a reply, No answer. Negative: Rejected, Closed. Withdrawn: Declined, only when there is one. The parts
    add up to the number.
  - In progress (Moving forward); Awaiting reply (Waiting for a reply, Waiting after a step; No answer is its small
    line); Questions for you (the tasks are its small line).
  - Next up: each step or job-search calendar event ahead, the nearest first, the event on its job's step; a step whose
    day passed and nobody marked. Applications per week: eight times seven days, the last one ends today, so it is the
    first card's number; a tap shows a week's numbers, a second one its list. All applications: the same parts, and the
    reply rate (positive and negative of all sent).
- For you holds only what waits on the person: the open questions, with one button to the Questions page, then the
  tasks, a card each with its button. The tab's number is their count. Not there: a sign-in at a site no application
  waits for (Logins, "10 sites signed out; nothing waits on them"), Claude's own rows (Claude's next, under More), what
  an employer owes (Overview, Applications).
- Applications: a search, then one filter a status with its count; it opens on Open (sent and undecided: Moving
  forward, Waiting after a step, Waiting for a reply, No answer), newest first, 30 at a time. A process names its next
  step, or what is awaited since when. A tap opens the row's status, place, CV, folder, warning and steps. A search
  counts every status.
- More, a card each that unfolds: Logins, Excluded employers, All hiring steps, Sessions, Claude's next, Last run (its
  line and its problems).
- An address opens its tab or part: `#overview`, `#for-you`, `#applications`, `#more`, `#logins`, `#excluded`,
  `#steps`, `#sessions`, `#claude`, `#last-run`; `#do-now` leads to For you, `#active` and `#calendar` to Next up.
- Do now, in this order: Urgent (a step only the person can do that expires); Answer first (one numbered row per
  session that waits on the person); In progress (Claude or a session is on it); then sign-ins, things to do, the
  Questions page's task items (each with its own link) and open questions (with the page's link), and tasks, a
  deadline first and a past one on top ("Past due":
  the person says whether it was done), then the longest wait first; last Claude's next (jobs that wait on nobody
  but Claude). Every open job has one owner there: the person, a session, the employer or Claude.
- Both pages are rendered by `pages.py render <out dir> [--calendar <events.json>]` (0.96.0): the records and the
  templates in, `<out dir>/dashboard/index.html` and `<out dir>/questions/index.html` out, each a whole page with its
  data inside. No model writes a page's content or its data; the same records give the same bytes. Then one line per
  page: `publish: <page> -> publish_files ...` (that page's file, as `index.html`) or `unchanged: <page>`. After
  each publish: `pages.py published <out dir> <page>...` records it. Example: `publish: dashboard -> publish_files
  slug=<DASHBOARD_URL> as=index.html path=<file>`, then `pages.py published <out dir> dashboard`.
- A `declare: <page> -> read_declaration ..., then declare_capabilities with <JSON> added to what it holds` line
  (0.100.0) comes once per page, in the order printed (before an existing page's publish, after a new page's):
  `read_declaration`, then `declare_capabilities` with what it holds plus the JSON, then `pages.py published` for
  that page, which notes it. A page that sends messages works only declared; the dashboard, which only shows, has no
  such line (0.101.0). Example: `declare: questions -> read_declaration slug=<QUESTIONS_PAGE>, then
  declare_capabilities with {"comments": {}, ...} added to what it holds`.
- The dashboard is a plain artifact (0.96.0). The first render after the update, or with no `DASHBOARD_URL`, prints
  `publish: dashboard -> a new page: publish_files with no slug, title "cenk-jobs · Job applications", icon chart`:
  publish it, put its link in `DASHBOARD_URL` in `job-search.env`, run `pages.py published <out dir> dashboard
  url=<link>`, and give the person the new link in the chat. The old dashboard (a Data artifact) is the person's
  to delete, on claude.ai; Claude never deletes it. The Questions page keeps its link.
- The names are "cenk-jobs · Job applications" and "cenk-jobs · Questions for you": the plugin's name, so a page is
  never just "Dashboard". Both are pinned to the claude.ai sidebar, one of the defaults setup offers.
- A page's icon (0.92.0) is one plain word, given when it is first published: `chart` for the dashboard, `question`
  for the Questions page. Never a favicon or an emoji: an emoji draws differently per device (seen: a chart emoji
  showed as a red falling line on a phone). A republish leaves the icon out, so the page keeps it.
- A script that changes a record the pages show prints `pages behind: refresh both`: the turn ends with
  `export_dashboard.py --check`, and both pages are refreshed once when it names one (/cenk-jobs:coordinate).
  A turn the person started begins with `run.py turn`, which runs the same check: `pages: current`, or `pages:
  behind (<files>)` for the same refresh, then `checks: <k> new, <m> unchanged` and each new `check:` line.
  Example: `pages: behind (dashboard page: behind the records; Questions page: 2 file(s))`.
- Every completed mail check is followed by one refresh of both pages (0.101.0), also one that recorded nothing:
  `searches.py mail-done` prints `pages behind`, the dashboard shows `mail checked <time>`, and `--check` names it
  (`mail check 14:05 not on the page`) until that page is published. `run.py finish` with the dashboard behind its
  records: `FAILED pages: ...`, a problem of the run, exit 1. The coordinator refreshes, never Mail. The page has no
  Refresh button; "refresh the dashboard" in the chat is a render with a fresh calendar read (/cenk-jobs:coordinate).
- Refresh: `logins.py sync`, `build_app_folders.py`, `pages.py render <out dir>` (the sessions record is synced once
  a run, at the handoff check: /cenk-jobs:coordinate), then publish each page it names and `pages.py published`.
  Once per turn that changed a record, never per record. A publish that failed is left out of `published`, and the
  next render names that page again.
- `build_app_folders: a folder move is under way`: a step that failed (`run.py problem`, do="finish the folder move:
  references/migrate.md"); a run never runs `move_folders.py --apply`, which is the person's own step.
- `build_app_folders.py` exit 3 (`folder keys: not written (STALE: another session wrote the records)`): its folders,
  READMEs and index are written; the next build writes the keys: no problem, unless the run's next build ends 3
  again. Exit 1 after its lines (`folder keys: not written (REFUSED ...)`): a step that failed (`run.py problem`).
  Example: a build ends 3, the refresh's second build ends 0: nothing to log.
- The export reads the records and the folders' `index.json` (each job's folder, written by `build_app_folders.py`),
  never an `overview.md`. A job added since the last build is on the page with no folder. Example: `"folder": ""`.
  Two lines say what the folders lag, from names alone: `<n> jobs changed since the last build of the folders`
  and `folders not in the index: <n> (not on the page)`. A records' view that fails (a `REDACT_FILE` gone, a detail
  file half written) is one line, `the records' view failed (<its own line, else the error's kind>): no applications
  or steps on the page`. Example: `the records' view failed (REDACT_FILE line 2 is no regular expression ...)`.
- Without an index, or with one that cannot be read, the page has the same rows with no folder links, and one line
  (0.98.0: no overview.md is read). Example: `check: the folders' index.json is missing: no folder links on the page
  -> build_app_folders.py`.
- The render builds the Questions page too (`questions.py build`, RULES/questions.md): both pages come from one
  render, so neither is a run behind the other.
- The calendar: once per run, Google Calendar's `list_events` from today to 60 days ahead, saved as JSON and passed
  as `--calendar <events.json>`; the render keeps its job-search events (by colour, title prefix, tag, or an id
  a step records) in `dashboard-calendar.json` beside the tracker; a later render with no `--calendar` shows those.
  Example: `calendar: 3 kept events shown (no --calendar)`.
- An event belongs to a job by its tag `[job-search: <id>]` or by the event id recorded on the step (`track.py step
  <id> set <n> event=<event id>`), never by a company named in its title. Example: `calendar: 2026-12-20 "Acme
  call" names no job -> add "[job-search: J1]" to its description, or record its id on the step`.
- A template change in a plugin update changes the rendered bytes: the next render prints `publish:` for that page,
  with no step of its own.
- Every export ends with one `check:` line per mismatch between the records and the page (`export_dashboard.py
  --check` prints alone the ones new since the last `--check` of the same day, then `check: 9 mismatches (2 new, 7
  unchanged)`; the first one of a day prints every line; the connector line and each page line every time;
  `--check --all` prints every one; the page lines: `the dashboard page is behind the records`, `the Questions page
  is behind the records` (from `questions.py build --check`), `the Questions page was rendered and not published`),
  and the records' own faults by id (`records.py check`: shape, sent, waits, links, dupes, steps,
  employer). Fix each in the same run; inside a run the export (not `--check`) logs the ones left as one problem
  ("check lines: 15: ..."), which the report's Problems carries. Example:
  `check: to-do on an ended job: J3 (rejected 2026-11-10), 2 to-do(s) -> track.py todo J3 done all`.
- The shared records change only by their scripts (`track.py`, `logins.py`, `questions.py`, `sessions.py`,
  `searches.py`, `employer.py`), never by hand: each write is checked and logged (recordlib.py, `changes.jsonl`).
  "STALE: ... changed since it was read" means another session wrote it meanwhile: run the same command again.
  "STALE: ... is being written by another session": another write held it for the whole wait (10 s): run the same
  command again. "STALE: ... cannot be written now": another program (Drive's sync, an editor) held the file open;
  "written: <files>" names the files of that write already done: run the same command again. Either line again on
  the next run: name it in the run report (a file marked read-only gives "cannot be written now" every time).
  "written, not logged: <file>": the file is written, its changes.jsonl line is missing: nothing to run again.
  "REFUSED: apply/jobs.json: J7: its prep file holds a change its row lacks ...": a write of J7 was cut short; run
  that command again when it is known; when it is not known, or run again it ends in the same line (a cut `track.py
  regrade --apply` run a day on), it is a problem of the run (`run.py problem`) for the person, not run a third time,
  never `records.py prep J7 keep` by a run: keep gives up the cut command's row change.
- A run started over 6 hours ago with no end row is dead: a problem for it is not logged, and says so in one line.
- The usage log (`USAGE_LOG`): a line that is no JSON object (a write cut by a crash) is moved by `run.py start` to
  `usage-log.broken.jsonl` beside it (under the lock), kept there, and is a problem of the run; the run starts,
  also when the move fails (that is the problem then). A log that is a
  folder stops the start in one line (`FAILED usage log: not readable (IsADirectoryError)`): move it away.
- Logins: each person's own sites and connectors live in their `LOGINS` file; the page groups them in this
  order: Needs you (a connector, or a site jobs wait on, and not signed in), Signed out with nothing waiting on them, Signed
  in, Connected, Not signed in. A job board's rows are one row on the page ("LinkedIn Easy Apply" and
  "linkedin"), with a check line to merge them in `LOGINS`; its state is the latest check, never a row `sync` made.
  A job board is the login only for its own form (Easy Apply, Indeed Apply): a job found on a board and applied on
  the employer's site waits with `track.py wait <id> account-needed "<what>" login="<platform> · <employer>"`.
  `sync` makes a new site row "needs sign-in" and marks an excluded employer's site `excluded` (not shown there),
  whatever its last state; Claude sets `needs-sign-up` (no account yet) and `expired` (a sign-in page where a form
  was) with `logins.py set`. Example: a Workday form at Review, then its sign-in page: `expired`.
- A row's state is what the last check found, with its time. A "connected" or "signed in" from before this run
  started reads "not checked since <time>" and is not counted as working: look again before a job needs it, and
  record what the page shows (`logins.py set`). Example: Greenhouse, signed in, last checked 6 Nov 08:10, on 13 Nov.
- The daily sign-in check (0.99.0): once a day Search opens each site row `logins.py daily` lists (signed-in,
  expired or needs-sign-in, with a link), one page each, read only: no click, form or retry. `logins.py daily-done`
  records it: in signed-in; out expired (was signed in or expired) or needs-sign-in; blocked. An expired site is in Do now
  whether or not a job waits on it; the page has it under For you only when one does. Example: "Sign in again to
  LinkedIn".
- A row's status alone is its state; its note is free text, never read for it (0.97.0). Example: `signed-in` with
  the note "Signed in by a login link (9 Dec)".
- A site no job waits on keeps its last state, with the reason in its note: signed in, or not signed in. Never
  "unknown". Example: a site whose offer closed: `signed-in`, note "no open job: the offer closed".
- Excluded employers have their own part of the page, one row each, rebuilt at every export from the person's
  decisions, findings and tracker (`employerlib.excluded_list`): employer, Excluded or Withdrawn, why
  (category, by their decision or their rules), what was found, the source, the jobs, since when. Example: "Acme · Defence industry, your rules ·
  supplies drone parts to a national army (news, 2025) · Source".
  It shows the person's own decisions, which can reveal their views: the dashboard is shared only with people
  they choose, and Claude says so when they share it.
- A job's own to-do items: `todo` in the tracker, written with `track.py todo <id> add <kind> "<text>"` and
  `todo <id> done <n>`, never by hand: `[{kind, text, where, link, due, since, session}]`. Kinds: `urgent`,
  `working`, `task`, `click`, `todo`, `waiting`; no kind, or an older "info", counts as `todo`.
  - `waiting`: the next move is the employer's. Never in Do now; in the job's steps as "Awaiting: ..., since <date>".
    Example: `track.py todo J1 add waiting "feedback on the take-home"`.
  - `working`: Claude is on it inside the main session; set when the work starts, removed when it is recorded. A
    piece in a sub-session is in the sessions record instead. Always Claude's: `track.py` stores it owner claude.
  - Every to-do names its owner: `owner=claude` for Claude's own work (search, a fit check, apply, prepare, mail, an
    employer check), `owner=person` for what only the person does. The page lists the person's under For you
    and Claude's under More, Claude's next. Example: `track.py todo J1 add todo "read the posting's saved text" owner=claude`.
  - A to-do names its session by id (`session=<id>`), never by a title in its text: titles change. It is then on
    that session's row, not a row of its own (an urgent or past-due one stays).
  - A job that is sent or ends loses its to-dos: `track.py set` drops and prints them. A to-do for after the end
    is added after it. Example: "send the withdrawal email", added on the day the person declined.
  - Every to-do names what takes it out (`closes=`, 0.115.0); the write that meets it removes it and prints it.
    `step`: a new step; `answer`: a step, outcome or receipt; `status`: the job sent or ended (a joined job: sent);
    `@employer` after one of those three: the same on any job at the employer or one joined to it (`employer.py alias`,
    a group); `login:<site>`, `question:<id>`, `check`, `event`, `hand`: the sign-in, the question, the full check, the
    calendar event, Claude's own finish. Left out, its kind gives one: `waiting` answer, `working` hand, a sent job's
    step, else status. Example: `track.py todo J1 add waiting "Apply on the post first; the AI-interview link comes by
    mail" closes=step@employer owner=person`.
  - A to-do one move answers at several jobs (one employer, one mail) takes `closes=<move>@employer`: a step added
    to any of them takes it out at all of them. Example: three jobs at Acme, done through two at its alias Globex.
- No answer: `run.py checks` runs `track.py no-answer --apply` first, so a sent job never answered whose last word
  (its sent day, or a receipt mail's date) is over 14 days old is in the stage `no-answer` (folder `no-answer/`, the
  dashboard's No answer) the same day, and back in pending after a newer receipt; a by-hand session may run it too.
  Example: `J7: pending -> no-answer (last word 2026-11-01)`.
- A hiring step that is done: `track.py step <id> done <n> <date>` (n: its number, 1, 2, ...; a step that will not
  happen: `step <id> cancel <n>`), its result `waiting` (RULES/hiring-steps.md). It leaves Do now and the README's
  next steps, and the page's steps say Done. What is awaited next is a `waiting` to-do. Example: a take-home handed in
  on 13 Nov: `track.py step J1 done 2 2026-11-13`, then `track.py todo J1 add waiting "feedback on the take-home"`.
- Sessions: `SESSIONS` (`sessions.py`) holds every open sub-session: its state (`you`, `ready`, `done`), what it
  waits on, its jobs (the one in hand first), a date, `tab` (it holds a filled form open in a browser tab) and
  `steps` (the person's steps left). The coordinator keeps it; the export only reads it. The order to answer them:
  the ones `sessions.py order` names, then urgent, then the nearest fixed date, then a form held open in a tab, then
  the fewest steps left, then the longest wait. The coordinator's list of questions uses the same order. Example:
  1 `apply-acme` (urgent), 2 `study-beta` (by 2026-11-16), 3 `apply-gamma` (form open in a tab), 4 `answers-delta`
  (1 step left).
- Do now's Question rows are the Questions page's open questions (`QUESTIONS`), nothing else; its task items are
  rows of their own kind with their own link (a sign-in a click, an AI interview or a test a task); before the page exists,
  the employers the rules leave to the person. A job that waits on the person without a to-do or a question shows
  its note as a To do.
- A hiring step's Do now row links to its email (the step's `mail`), never the step's own page: a personal
  access link (a page that opens without a sign-in) stays in the calendar and the person's folder. Pay figures and addresses never go into the exported files.
