# Moving the records to the new layout: read when the person asks for it

Read by the coordinator (/cenk-jobs:coordinate) when the person asks to move the application records to the new
layout. `migrate_records.py` turns `TRACKER` (its `details/` too) and `PIPELINE` into `jobs.json`, `prep/<id>.json`
and `archive/` beside the tracker, `LOGINS` into version 2, and puts `"version": 1` at the top of `QUESTIONS`,
`SESSIONS`, `SEARCHES` and `EMPLOYER_CHECKS`. The application folders stay where they are.
The next step, from version 1 of jobs.json to version 2 (the index, `jobs/<id>.json`, `employers.json`; 0.120.0), is
`normalize_records.py`: read `layout-v2.md` for it.

## The rules

- The dry run is safe any time: it reads the folder, works on a copy and deletes the copy.
- `--apply` runs only on the person's own word in this session, never in a scheduled run, never while another
  session works. It takes or refreshes the coordinator's lock (at its start, before step 4 and before step 7) and
  keeps it: `sessions.py unlock <own id>` at the end of the run, as after any write.
- The `.bak-<date>` files stay until the person says to remove them; no script removes them. Example: the person's
  "remove the migration's .bak files" in the chat.

- One verdict (0.85.0): `employer.py one-verdict`, a dry run; show its lines; `--apply` on the person's yes (it backs
  both files up). A listed `differ` or `one entry` needs their `decide "<name>" <exclude|allow>`; a listed `override`:
  the override out of TRACKER_SETTINGS, one `track.py sync`, then that decide (nothing is recorded for an override).
- Records 2 (0.96.0, either layout): `migrate_records.py --env <env> --records-2`, a dry run of counts and job ids;
  `--apply --session <own id>` writes, with a `.bak-<date>` of each file it changes, then `sessions.py unlock <own
  id>`. It moves the live records to the fields the pages read: a to-do's kind (`info` or none: `todo`) and owner
  (`Claude: ...`, and any `working` one: owner claude), each step's kind (its listed `other` ones set by hand), a
  step done only by a word in its how to its `done` (0.98.0; its listed ones with no date set by hand), a rejection
  that says the role closed to `closed`; a login's note changes nothing (0.97.0). On records 2 already, a second run
  changes only the `working` to-dos, a `Claude:` left before a to-do claude owns, and the steps done in how (0.97.0,
  0.98.0, 0.101.0). Run in the first turn after the update, on the person's yes; then the
  pages' refresh, which publishes the new dashboard (its link to the person) and the Questions page; then the
  `delete:` line `--apply` prints.
- One folder a job (0.87.0, after the move): the person's own step. A backup of `APPLICATIONS_DIR` and the records
  first, Drive's sync paused; `move_folders.py --env <env>` (the dry run); show the person its counts; `--cases`, and
  a line a case in `<records>/move-folders/decisions.tsv` with their reason (tab-separated: `J7 notes.md keep-both
  both edited`); `--apply --session <own id>` only on their yes, then `sessions.py unlock <own id>`; then the build.
  A stop: what its one line says, then the same `--apply` again.

## The two commands

- The dry run: `python -I "${CLAUDE_PLUGIN_ROOT}/scripts/migrate_records.py" --env <main folder>/job-search.env`.
  It copies the record files only, converts the copy, compares both and prints counts. `--to <an empty folder>`
  names where the copy goes; `--keep` alone leaves it there to read (it holds the person's records: remove it
  after). Example: `--to C:/t/mig-1 --keep`.
- The migration: the same with `--apply --session <own session id>`, after a dry run with `blockers: 0`. It ends
  with the report, what step 7 moved aside, the `.bak` names, and `migrate: done: the records are in the new layout
  (<path>)`, the marker's new name by its path from the main folder. Example: `(apply/migrate.done-2026-11-30.json)`.
- `--env` is always given: the script never reads `JOB_SEARCH_ENV`. `nothing to migrate`: the folder is in the new
  layout already.

## A run that stops: what each line says to do

- Run the same command again (it goes on where it stopped; nothing is lost):
  `migrate: step <n>: <file> could not be renamed or written (<error>)` (close what holds the file: an editor,
  Drive's sync), `the tracker, PIPELINE or details/ changed since step 2 (a session wrote)` or `changed while step 2
  read them` (when that session has stopped), `<file> appeared while it was written`, `is not the build of step 2:
  run again (step 2 again)`, `STALE: <file> changed since it was read: run the command again` (exit 3, step 5: a
  session wrote the file), `stopped after step <n>` (the tests' hook).
- Put the file right, then run the dry run and the same command again: `<file> is no JSON now (it was at step 2)`,
  `holds a row version 2 cannot hold now`, `step 5: <kind>: its schema refuses <n> part(s)` (`records.py check`
  names them).
- Wait, or ask that coordinator to hand off: `another coordinator holds the lock: <id>, last beat <time>`.
- No action, the run goes on: `going on after step <n> (migrate.pending.json)`; `..., or the build changed: step 2
  again` (a session wrote since the cut run: the conversion is made again); `the report files could not be written
  (<class>)` (the printed lines hold the counts).
- Give the missing word: `--env <job-search.env> is needed`, `--apply needs --session`, `--apply takes no --to or
  --keep`, `no job-search.env at <path>`, `no tracker at <path>: nothing to migrate from`; `--to <path> is the main
  folder or inside it` or `is not an empty folder`: name another folder; `usage: migrate_records.py ...` (a wrong
  argument): the two commands above; `JOBS names the tracker itself`: set `JOBS` to another file, or remove it.
- Stop, tell the person which file the line names, and send the line to the plugin's developer; nothing more is
  renamed: `<file> changed after the switch (a write that did not go through jobs.json)`, `step 8: the new layout is
  not there as built`, `<jobs.json> is there, and this migration did not rename it in`, `<jobs.json> is there
  already and is not this migration's`, `read back differs from what was written`, `<bak> read back differs from
  <file>`.
- A marker: `migrate.pending.json is not this script's marker`: before the switch, move it away and start again;
  after it (jobs.json there), send it to the plugin's developer.
- `migrate: <path> holds a copy of the records: remove it`: the copy could not be deleted; remove that folder.
- `migrate: step 7: <prep or archive> was not this migration's build: renamed aside as <name>.stale-<stamp>`: a cut
  run's leftover; the last lines name it again; it stays until the person says.

## The report's lines (counts only)

- `jobs:` jobs read; live and archived after the first sweep (0.78.0's rules); `every id once: yes`.
- `status before -> after:` each status of the plugin's list on both layouts (any other one as `(other)`); `(all
  equal)`.
- `keys:` the job keys, how many go to the row and to the prep file, and those with no rule (`keys.tsv`).
- `codes:` the reason, platform_key, mode_key and cv_variant codes added beside their free fields; `other` or
  `unknown`: no match; `left to their words`: an ended job given none (a skip with the older "weak fit" note:
  `track.py reopen --weak` reads its words).
- `prep files:`, `archive lines:` the prep files, and the archived jobs by month.
- `stayed live:` the ended jobs the sweep left live: a to-do, a step to come, a same_as pair, a prep file in another
  form, an outcome with no date.
- `pipeline:` the entries, their steps, the steps done by a word in `how` (moved by `--records-2`), approved with no
  step, steps with no stage, entries of no job (kept), lines not carried (`_about`: in the `.bak` only).
- `employers:` the companies in jobs.json's employers part, and those with no job; no verdict changes.
- `logins:` the rows before and after (rows of one site become one), the ids changed, the jobs' sign-in names found.
- `versions:` each file's new version, and the questions marked done that became answered.
- `history rows that hold a prep:` their count and size: they stay in the rows.
- `views:` every job compared on both layouts, and seven read commands run on both: equal; one that fails the same
  way on both is counted apart (not compared), and one that fails on the old layout alone too.
- `sizes:` the old files' characters, then jobs.json's (its employers part apart), the prep files' and the archive's.
- `left as they are:` the other files beside the tracker (counted, never moved), the application folders, the
  `.bak` files.
- `blockers:` their count, then one line each.

## Blockers (`--apply` stops before it writes anything but `migrate-<date>/` beside the tracker, and the lock)

- `job id(s) on two rows, ignoring case`: give one row of each another id in the tracker.
- `job(s) with no id`: give each an id in the tracker.
- `file(s) that are no JSON`, `job(s) whose detail file is missing or no JSON`: put each right from its last good
  copy.
- `key(s) with no rule`: a tracker top key or a PIPELINE key `keys.tsv` names with place `none`; move it into a job's
  row, or remove it.
- `job id(s) that are no file name`, `equal to a PIPELINE entry of no job`: give the job another id.
- `company name(s) on two companies`: give one of each another name.
- `job(s) whose prep is no object`, `PIPELINE entr(ies) convert cannot place`, `logins row(s) version 2 cannot hold`,
  `tracker that holds neither companies nor jobs`, `tracker with a company or a job that is no object`, `PIPELINE
  that is no object`, `<kind> file its schema refuses at its new version`: put each right where `ids.tsv` or
  `records.py check` names it.
- `name(s) the new layout needs are taken beside the tracker (prep, archive)`: rename the person's own `prep` or
  `archive` (with their yes), then run again.
- `tracker named jobs.json`: set `JOBS` in job-search.env to another name beside it, or rename the tracker.
- `tracker file missing`: nothing to migrate from; check `TRACKER` in job-search.env.
- `job(s) or parts whose view differs`, `command(s) that print otherwise`, `copy where an id is not there once`,
  `fault while the keys were listed`, `refusal of convert that no check above names`, `stop inside the build`, `fault
  inside the build`: nothing to put right in the records; send the line and `ids.tsv` (job ids, key names, script
  lines only) to the plugin's developer.
- The report files: `migrate-report/` in a kept copy; `migrate-<date>/report/` beside the tracker after `--apply`.
  Example: an `ids.tsv` line holds `J12`, `on two rows (ignoring case)`, `id`.
