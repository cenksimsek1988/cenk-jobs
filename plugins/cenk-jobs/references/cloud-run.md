# A run without the person's computer

Read by a session on a machine that is not the person's (a cloud session, Claude on a phone): no Chrome of theirs, no
Workflow tool, no plugin agents, often no network in the shell. The run stays the plugin's own: `/cenk-jobs:coordinate`,
"Each run", is the list. This file holds only what differs in each of its steps; a step or rule it does not name is
done as the plugin says, never left out. Example: a hand-written list of steps ran for days without the mail step and
the saved searches, and nobody saw it. A change of that list is checked here too: `tests/cloud_cases.py steps` fails
until the line `Checked with "Each run":` below holds the list's new mark.

Checked with "Each run": 445587c5934b

## The shared folder

The records live in one folder every run can reach, never on the machine itself:
- `records/`: a main folder in the new layout, with its `job-search.env`; changed only by the plugin's scripts.
- `cloud.env` (optional): `KEY=value` lines that win over `job-search.env` in the copy, and `TZ=<the person's zone>`.
  Example: `TZ=Europe/Rome`, `LONG_SHOTS_PER_DAY=0`.
- `home/` (optional): the cenk folder with the person's `profile.json`, read only.
- `python-libs.tgz` (optional): `lib/` (numpy, onnxruntime, tokenizers) and `model/` for the vector gate; without it, or
  under another Python version, the gate is off and the start says so.
- `scans/<day>/`: a folder a run writes; `scans/.running` while one is open.

## Start and end

1. Get the plugin as it is on its main branch (`git clone --depth 1`), then `sh <plugin>/cloud/start.sh <shared folder>`.
   A `STOP:` line: do what it says. It prints the line every shell call begins with; that line sets `$P` (the plugin),
   `$S` (its scripts), `$C` (`cloud/`), `$W` (the work folder), `$RUN` (this run's folder), `$ID` (the session id of the
   run's commands) and stands in the copy of the records.
2. Read `$P/RULES.md` and `$P/skills/coordinate/SKILL.md`, "Each run".
3. The end, also after a run that broke off: `sh "$C/finish.sh"`. `STOP:` or `NOT SAVED:` goes into the report.

## Nobody is there

No submit, whatever `APPLY` says: the run ends at the list. No sending, no draft, no sign-in, no account, no consent or
declaration box, no install, nothing deleted or archived, no new calendar event. What would have been one of these is a
line of the report, or a row on the Questions page.

## Each step of "Each run"

- One session does every step: no standing sessions, no `sessions.py`, no titles. A script's own words for them are read
  as "this session".
- `python -I $S/<script>.py`. Where old jobs' prep files are not in the copy, a script that refuses for them runs as
  `python -I $C/old_jobs.py <script>.py ...`; never `run.py finish`.
- Agents: the session's own agents (the Agent tool), each with a task file; the file holds the plugin agent's text.
- A page is read with the session's web reader. A refusal is never gone round.

**1** `run.py start $ID scheduled`. No `wake:` message: its steps are this session's.
**2** Left out: there is no older coordinator.
**3** Mail with the Gmail connector, every label and record as `/cenk-jobs:prepare` says. An answer a mail needs is text in
the report. Before a mail becomes a task or a question for the person, its thread, their sent mail and the calendar are
read: what waits on the employer is a `waiting` to-do. LinkedIn messages: on the computer's list (`pc-round.md`).
**4** `run.py checks $ID`. No problem here: Chrome, Google Drive for desktop, pypdf, a main folder without the CV and
certificate folders.
**5** `needs:` lines go into the report; no sign-in round.
**6** The calendar check with the connector's `list_events`, saved as `$RUN/calendar.tsv`; a difference is a line of the report.
**7** The answers page's store is read with the artifact tools into `$RUN/ans/answers/<id>.json`, then `questions.py record
$RUN/ans`. Nothing in the store is deleted: a second record skips it.
**8** Search ("The search", below), then `/cenk-jobs:plan`: `track.py regrade --apply`, `track.py queue`; no `--plan`, no
apply. On Monday `references/weekly.md`, the parts that need no Chrome.
**9** `pages.py render`, its `publish:` lines with the artifact tools over the pages' own links, `pages.py published`.
`build_app_folders.py` runs only where the application folders are in the copy.
**10** No tabs. The report: "The report", below.
**11** `run.py finish $ID ok|failed|stopped`, then "Start and end", 3.

## The search

`/cenk-jobs:search`, with these in place of the shell's network and the Workflow tool:
1. `python -I $C/read_pages.py plan $RUN`. About 25 lines of `plan.tsv` to an agent, several side by side: "Work in $RUN.
   Read ask.md and do what it says for lines a to b of plan.tsv. Write only under raw/."
2. A failed page once more, then `read_pages.py build $RUN` and the `collect_postings.py` line it prints. A page not read,
   or read from a copy over 14 days old, leaves its search due.
3. The due alert mails, read in the Gmail connector: `track.py add`, then `searches.py done`.
4. `read_pages.py sent $RUN`; `employer.py check --file $RUN/search.json --brief --record`; `employer_lookup.py` only where
   the shell reaches its source.
5. `workflow_args.py --search $RUN/search.json --script $RUN/run.js`, then `node $C/flow.mjs $RUN/run.js $RUN/flow`. Exit 3:
   task files wait (listed): each done by an agent, the same call again, until exit 0. A task that failed twice gets the
   word `null` as its answer file.
6. `requirements` tasks with "(no requirement lines)" are not answered: `read_pages.py texts $RUN`, agents read
   `texts.tsv` by `ask-text.md`, `read_pages.py save $RUN`, then 5 again. A board's estimated pay is not the employer's.
7. `track.py sync $RUN/flow/journal.jsonl --result $RUN/flow/result.json`, then the search skill's own last steps.
8. The person's facts the workflow wrote into `$RUN` (`facts.json`, `fit.json`, `form.json`, `letter.json`, `review.json`,
   `screen.json`) are deleted before the end.

LinkedIn stays due: only the person's own Chrome reads it. What this run could not do goes on the computer's list, and the
computer's last answer is taken before the search: `pc-round.md`, "The cloud's side". Over about 400 pages or 150 texts: the newest first, the rest
stays due and is counted in the report. A letter's PDF is printed by LibreOffice (`cloud/print_page.py`, set as `CHROME`).

## The report

First what waits on the person, with its date; then each fit by name with one reason; one line of counts; last what was
not read and why. Example: `Not read: LinkedIn (9 searches), 3 pages that failed`.
