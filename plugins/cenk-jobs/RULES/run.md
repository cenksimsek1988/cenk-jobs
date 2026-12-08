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
  its task item stays with its link. Example: `run.py held <own id> "held form" "type the emailed code in the held
  Acme form tonight, or it is filled again" why="an emailed code" task=other link=<the form> job=J7`.
- A search source found signed out (LinkedIn, Himalayas, another board) is in the run's first list to the person,
  not only in Problems: a sign-in task item with its link, its tab opened in their Chrome, one a site; they sign
  in themselves (`/cenk-jobs:search`).
- A first hiring step's full employer check still open, and a confirmed step from today on with no calendar event
  (`CALENDAR=auto`), are problems with a Claude to-do each (`run.py finish`, `run.py checks`).

## Dashboard

A private page: **Do now**, **Sessions**, **Calendar** (live from Google Calendar), **Logins**, **Excluded
employers**, **Hiring steps** and **All applications**, under the total count and the split by outcome.
- Do now, in this order: Urgent (a step only the person can do that expires); Answer first (one numbered row per
  session that waits on the person); In progress (Claude or a session is on it); then sign-ins, things to do, the
  Questions page's task items (each with its own link) and open questions (with the page's link), and tasks, a
  deadline first and a past one on top ("Past due":
  the person says whether it was done), then the longest wait first; last Claude's next (jobs that wait on nobody
  but Claude). Every open job has one owner there: the person, a session, the employer or Claude.
- Setup creates it from the Artifact "Dashboard" type (quickstart, intent "other"): upload the seven files from
  `export_dashboard.py <out dir>`, write the store documents as in `templates/dashboard/datasets.json` and
  `files/index.html` from `templates/dashboard/index.html`, record both (`export_dashboard.py --uploaded <out dir>
  all`, then `--uploaded <out dir> index.html`), and put its link in `DASHBOARD_URL`. Its name is
  "cenk-jobs · Job applications" (`dash/meta`), the Questions page's "cenk-jobs · Questions for you": the plugin's
  name, so a page is never just "Dashboard". Both are pinned to the claude.ai sidebar, one of the defaults setup
  offers.
- A page's icon (0.92.0) is one plain word: `question` for the Questions page, given when it is published. Never a
  favicon or an emoji: an emoji draws differently per device (seen: a chart emoji showed as a red falling line on a
  phone). A republish leaves the icon out, so the page keeps it. The dashboard's create (`create_from_type`) takes
  no icon: it shows the Data type's own, and none is added by another route.
- A page already made with an emoji keeps it: the dashboard is a typed artifact, and no tool changes its icon. Tell
  the person once that only they can change it, on claude.ai; the page works the same either way.
- A script that changes a record the pages show prints `pages behind: refresh both`: the turn ends with
  `export_dashboard.py --check`, and both pages are refreshed once when it names one (/cenk-jobs:coordinate).
  A turn the person started begins with `run.py turn`, which runs the same check: `pages: current`, or `pages:
  behind (<files>)` for the same refresh, then `checks: <k> new, <m> unchanged` and each new `check:` line.
  Example: `pages: behind (index.json actions.json; Questions page: 2 file(s))`.
- Refresh: `logins.py sync`, `build_app_folders.py`, export (the sessions record is synced once a run, at the
  handoff check: /cenk-jobs:coordinate). Upload only the files its `upload:` line names, update each one's
  `source.url` and `updated`, delete the replaced uploads; a file under `unchanged:` gets only its dataset's
  `updated.at`. Then `export_dashboard.py --uploaded
  <out dir> <the files you uploaded>`: only those are recorded as on the page, and a bare `--uploaded <out dir>` is
  refused. Example: `upload: index.json actions.json`, both uploaded: `--uploaded <out dir> index.json
  actions.json`; an upload that failed is left out and stays under `upload:` at the next export.
- `build_app_folders: a folder move is under way`: a step that failed (`run.py problem`, do="finish the folder move:
  references/migrate.md"); a run never runs `move_folders.py --apply`, which is the person's own step.
- `build_app_folders.py` exit 3 (`folder keys: not written (STALE: another session wrote the records)`): its folders,
  READMEs and index are written; the next build writes the keys: no problem, unless the run's next build ends 3
  again. Exit 1 after its lines (`folder keys: not written (REFUSED ...)`): a step that failed (`run.py problem`).
  Example: a build ends 3, the refresh's second build ends 0: nothing to log.
- The export reads the records and the folders' `index.json` (each job's folder, written by `build_app_folders.py`),
  never an `overview.md`. A job added since the last build is on the page with no folder. Example: `"folder": ""`.
  Two lines say what the folders lag, from names alone: `<n> jobs changed since the last build of the folders`
  and `folders not in the index: <n> (not on the page)`. A folder with no job id, and a second folder of one job,
  are on the page only without an index. A records' view that fails (a `REDACT_FILE` gone, a detail file half
  written) is one line, `the records' view failed (<its own line, else the error's kind>)`, and the folders are read
  for that export. Example: `the records' view failed (REDACT_FILE line 2 is no regular expression ...)`.
- Without an index (a tree an older build made, or one that cannot be read) it reads the folders, and only then
  prints the lines of a folder that lags the records: `duplicate folders`, `stale folders`, `folder stage`,
  `<n> steps in PIPELINE, <m> in its folder`. Example: `check: folder stage: J3 is in pending/, the records say
  rejected -> build_app_folders.py`. A broken index is one line: `the folders' index.json is not readable`.
- The same refresh builds the Questions page: `questions.py build <dir> --page <dir>`, write its files, delete the
  ids it lists (RULES/questions.md). A dashboard uploaded without it leaves the page a run behind. Seen 19 Nov:
  two questions open for jobs sent the day before.
- Each refresh also passes the page and the calendar: save the store's `files` (ArtifactData list with `out_dir`)
  as JSON, and Google Calendar's `list_events` from today to 60 days ahead once per run (a later refresh in the run
  passes the same file), then `export_dashboard.py <out dir> --page <dir>/files/index.html.json --calendar
  <events.json>`. "the dashboard page is not the plugin's template":
  write `files/index.html` from `templates/dashboard/index.html` in the same run, then `export_dashboard.py
  --uploaded <out dir> index.html`. Example: after a plugin update the page still lacks the Sessions tab.
- Each page's template is recorded (0.91.0): `--uploaded <out dir> index.html` after the dashboard's
  `files/index.html` is written, `--uploaded <out dir> questions-page` after the Questions page is published. With
  none recorded, or another, the export and `--check` print `the dashboard page is not the plugin's template ->
  ...` (or `the Questions page ...`) until it is written and recorded. Seen 7 Dec 2026: a page on the template
  before 0.86.0 showed the counts as plain text.
- Every export ends with one `check:` line per mismatch between the records and the page (`export_dashboard.py
  --check` prints alone the ones new since the last `--check` of the same day, then `check: 9 mismatches (2 new, 7
  unchanged)`; the first one of a day prints every line; the connector line and each page line every time;
  `--check --all` prints every one; with "the Questions page is behind the records" from `questions.py build
  --check`), and the records' own faults by id (`records.py check`: shape, sent, waits, links, dupes, steps,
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
- Logins: each person's own sites and connectors live in their `LOGINS` file; the Logins tab groups them in this
  order: Needs you (a connector, or a site jobs wait on, and not signed in; a site no job waits on is Not signed
  in), Signed in, Connected, Not signed in. A job board's rows are one row on the page ("LinkedIn Easy Apply" and
  "linkedin"), with a check line to merge them in `LOGINS`; its state is the latest check, never a row `sync` made.
  A job board is the login only for its own form (Easy Apply, Indeed Apply): a job found on a board and applied on
  the employer's site waits with `track.py wait <id> account-needed "<what>" login="<platform> · <employer>"`.
  `sync` makes a new site row "needs sign-in" and marks an excluded employer's site `excluded` (not shown there),
  whatever its last state; Claude sets `needs-sign-up` (no account yet) and `expired` (a sign-in page where a form
  was) with `logins.py set`. Example: a Workday form at Review, then its sign-in page: `expired`.
- A row's state is what the last check found, with its time. A "connected" or "signed in" from before this run
  started reads "not checked since <time>" and is not counted as working: look again before a job needs it, and
  record what the page shows (`logins.py set`). Example: Greenhouse, signed in, last checked 6 Nov 08:10, on 13 Nov.
- A row whose note asks the person to sign in or to create an account is never `signed-in`: `needs-sign-in` or
  `needs-sign-up`. The export names such a row in a `check:` line.
- A site no job waits on keeps its last state, with the reason in its note: signed in, or not signed in. Never
  "unknown". Example: a site whose offer closed: `signed-in`, note "no open job: the offer closed".
- Excluded employers have their own tab, one row each, rebuilt at every export from the person's decisions, findings
  and tracker (`employerlib.excluded_list`): employer, Excluded or Withdrawn, why (category, by their decision or
  their rules), what was found, the source, the jobs, since when. Example: "Acme · Defence industry, your rules ·
  supplies drone parts to a national army (news, 2025) · Source".
  The tab shows the person's own decisions, which can reveal their views: the dashboard is shared only with people
  they choose, and Claude says so when they share it.
- A job's own to-do items: `todo` in the tracker, written with `track.py todo <id> add <kind> "<text>"` and
  `todo <id> done <n>`, never by hand: `[{kind, text, where, link, due, since, session}]`. Kinds: `urgent`,
  `working`, `task`, `click`, `todo`, `waiting`; no kind, or an older "info", counts as `todo`.
  - `waiting`: the next move is the employer's. Never in Do now; in Hiring steps as "waiting since <date>".
    Example: `track.py todo J1 add waiting "feedback on the take-home"`.
  - `working`: Claude is on it inside the main session; set when the work starts, removed when it is recorded. A
    piece in a sub-session is in the sessions record instead.
  - A to-do names its session by id (`session=<id>`), never by a title in its text: titles change. It is then on
    that session's row, not a row of its own (an urgent or past-due one stays).
  - A job that is sent or ends loses its to-dos: `track.py set` drops and prints them. A to-do for after the end
    is added after it. Example: "send the withdrawal email", added on the day the person declined.
- No answer: `run.py checks` runs `track.py no-answer --apply` first, so a sent job never answered whose last word
  (its sent day, or a receipt mail's date) is over 14 days old is in the stage `no-answer` (folder `no-answer/`, the
  dashboard's No answer) the same day, and back in pending after a newer receipt; a by-hand session may run it too.
  Example: `J7: pending -> no-answer (last word 2026-11-01)`.
- A hiring step that is done: `track.py step <id> done <n> <date>` (n: its number, 1, 2, ...; a step that will not
  happen: `step <id> cancel <n>`). It leaves Do now and the README's next steps, and Hiring steps says Done. What is
  awaited next is a `waiting` to-do. Example: a take-home handed in on 13 Nov: `track.py step J1 done 2 2026-11-13`,
  then `track.py todo J1 add waiting "feedback on the take-home"`.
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
