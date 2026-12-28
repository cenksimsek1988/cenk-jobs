# cenk-jobs

The **cenk-jobs** plugin (skills `setup`, `coordinate`, `search`, `plan`, `apply`, `prepare`, `cheat-sheet`, `schedule`, `write`, `tune-search`), with its own one-plugin catalog
`cenk-jobs`. Generic code and instructions only. The public catalog `cenk` is the repository
`cenksimsek1988/claude-plugins`, which lists cenk-jobs (since its catalog 0.2.0, 6 Nov 2026).

## Owner

- Only a session opened in this repository with cenk-workbench loaded changes the plugin: the session titled
  "Development · cenk-jobs", started by "Coordinator · workbench", and the sessions it starts. Job-search sessions
  never edit here and never start a session here: their main session writes one-line lessons into
  `plugin-lessons.md` in the person's main folder and sends the new lines, with their line numbers, to
  "Coordinator · workbench", which passes the cenk-jobs group to "Development · cenk-jobs"; each is applied with
  `/cenk-workbench:teach`.
- Lessons come in two groups: the plugin's own, built here; and the general ones (true for any plugin), which
  belong to the workbench and are never built here. One that reaches this session directly is kept and named to
  "Coordinator · workbench" in one line.
- Every question for Cenk, a plan and a commit go-ahead included, goes to "Coordinator · workbench" in one message;
  his answer comes back quoted.
- The job-search folder's `.claude/settings.local.json` denies file edits on this repository (one `Edit(...)` rule, which also covers Write). It does not cover
  edits made through a shell command: `RULES.md` forbids those, and cenk-base's source guard (0.6.0) denies any write
  into the plugin's source from a session not opened in this repository. The manifest has no workbench dependency: this
  plugin is public, the workbench private.
- A person's data never goes here: no real names, employers from a real search, CVs, records, pay, addresses or
  logins, not even in examples. Examples use made-up ones (Jane Doe, Acme).
- Develop by the workbench rules: skills, docs, CHANGELOG and the records the scripts write into the person's folder
  are fact lines with an example, never narrative or quoted chat. Example: `exclude, defence, 2026-11-06`, not a
  quote of what the person said.
- The one exception is `plugins/cenk-jobs/data/employer-research.json`: published facts about real employers, each
  with its source and the day it was read. No verdict, no level, no mark, nobody's rules or choices, no private person,
  and never who looked at an employer or why. Its `_about` says what goes in.
- Commit only when Cenk asks. Local git identity: Cenk Simsek <35446555+cenksimsek1988@users.noreply.github.com>.
  The pre-commit hook runs the workbench secret scan.

## Layout

- `.claude-plugin/marketplace.json`: the catalog `cenk-jobs`, for a clone and for invited people. Cenk's own install
  is `cenk-jobs@cenk-jobs` from this folder (6 Nov 2026): edits load at the next session, with no new version. Never
  install `cenk-jobs@cenk` beside it.
- `plugins/cenk-jobs/.claude-plugin/plugin.json`: the plugin manifest.
- `plugins/cenk-jobs/RULES.md`: the router every skill reads first, with the safety rules; `RULES/`: its parts, by
  audience; `skills/<name>/SKILL.md`: one job each; `agents/`: one short tool list and model per stage; `references/`: what an
  agent reads instead of the whole rules (`filling.md`, `sites/<site>.md`), and the parts a skill reads only on their
  trigger (example: `weekly.md`, the first run of the week); `hooks/`: the no-screenshot guard (`no_screenshot.py`)
  and the tab ledger (`tab_ledger.py`, 0.116.0: `tabs.jsonl` beside the tracker, read by `run.py tabs`).
- `plugins/cenk-jobs/scripts/` (Python; every path comes from the person's `job-search.env`),
  `workflows/screen-and-prepare.js`, `templates/` (including `employer-rules.json`, the default rules),
  `data/employer-research.json` (published facts about employers).
- `plugins/cenk-jobs/cloud/` and `references/cloud-run.md` (0.129.0): a run without the person's computer. A change of
  coordinate's "Each run" fails `tests/cloud_cases.py steps` until the reference is read against it and gets the mark
  the failure prints.
- Usage reports from users arrive by email at the developer's address in `scripts/usage.py`; merge their employers
  with `python -I plugins/cenk-jobs/scripts/employer.py merge <report.json> ...`, and Cenk's own findings with
  `employer.py merge --from-checks`, both run here, never from a job-search session.
- `release.py`: builds `dist/cenk-jobs.plugin` from HEAD; `dist/` is git-ignored.
- `.gitignore` ignores the person's record names anywhere (`career.json`, `targets.json`, `pipeline.json`,
  `logins.json`, `employer-checks.json`, `offers.json`, `drops.jsonl`, `regrades.jsonl`, `apply-ledger.jsonl`,
  `tabs.jsonl`, `title-verdicts.jsonl`, `vector-drops.jsonl`): a template or schema takes another name. Example: `pipeline.schema.json`.
- `CHANGELOG.md`.

## Every change

- An entry in `CHANGELOG.md`.
- A new version in `plugins/cenk-jobs/.claude-plugin/plugin.json` only. The catalog entries (here and in `cenk`)
  carry none: Claude Code reads `plugin.json` first. A GitHub install updates only when the version changes.

## Checks

- `claude plugin validate .`
- `claude plugin validate plugins/cenk-jobs`
- `python -I -m py_compile plugins/cenk-jobs/scripts/*.py plugins/cenk-jobs/cloud/*.py`
- `python -I "$CENK_BASE/lib/datamap.py" lint plugins/cenk-jobs/data-map.json`: the data map (cenk-base 0.6.0). A new
  record file or a key a record file holds changes `data-map.json` in the same commit, after the five questions of
  `$CENK_BASE/references/data-design.md` → "Choosing a structure that lasts". `records.py datamap` checks a folder.
- The full run: `python -I tests/parallel.py` (throwaway folders; never touches real records), in the background, on
  an export of the staged tree (`git archive <tree> | tar -x -C <scratch>/t`, then `python -I
  <scratch>/t/tests/parallel.py`): run.sh's sections in 2 parts at once (`CENK_TEST_JOBS`; 0.123.0, was 6: six parts with their pools
  kept the computer from answering), one full run per computer (a second one ends with exit 2). `sh
  tests/run.sh` stays the serial form, about 75 minutes; `sh` reads `run.sh` as it runs. A copy of `tests` and
  `plugins` alone lacks `release.py`, which a test runs.
- Two texts are compared by `jsenv.plain` (case, accents, the Turkish i), a text kept or sent is lowered by
  `jsenv.low`, never by `.lower()` alone; the same in JavaScript. Example: `tests/fault_cases.py letters`.
- `tests/run.sh` takes no part argument; `tests/parallel.py` cuts it: a section starts at a `# --- 0.NN.N` or `#
  0.NNN.N` line outside a heredoc. A section that needs an earlier one's setup gets a row in its `DEPS`: the section
  whole, or its definitions (a function, a variable, a heredoc's file, a line). Example: 0.85.0 takes 0.79.0's
  `s79.py` and the lines that make `h79` and `h79n`. `python -I tests/parallel.py --each` runs every section alone
  with its rows (`--jobs 8`: about 50 minutes): a row a section misses fails there. It proves no failure alone, not
  that every helper is there: a check "no X in the file" passes when the file is missing. A section far slower than
  0.3 seconds a line gets its seconds in `SLOW`, which cuts the parts. Example: `"0.83.0": 2233`.
- `tests/commands.py`'s rows run alone for one script with `COMMANDS_ONLY=<script>` (example: `evaluate.py`); a
  row's file argument names a file of the made-up home, or one under `{W}` that its `pre` writes.
- A script's new `jobstore.open(` call needs its count in `tests/run.sh`'s OPENS table: the 0.70.0 store check fails
  otherwise. Example: evaluate.py, 0.105.0.
- A new key sync writes into a prep is named in the 0.63.0 prep-key check and left out of the 0.79.0 comparison with
  the earlier release; a script that reads a new file lists it in its `tests/commands.py` row (the 0.83.0 files
  check). Example: `graded` and the application folders, 0.106.0.
- A failing check's output is read by running `parallel.py --keep` on an exported copy: each part's `trap` line is
  replaced by `echo "T=$T"`, which keeps its throwaway folder; delete those folders after.
- With the workbench: `sh <workbench>/scripts/check-plugin.sh --base main plugins/cenk-jobs` (the plugin folder: the
  repository root has no plugin.json). From workbench 0.23.0 its personal-data check reads the person's profile for
  the values it looks for; it prints none.
- The profile is cenk-base's (`profilelib.py` loads its `lib/profile.py` from `CENK_BASE`). `tests/run.sh` finds
  cenk-base from `CENK_BASE_SRC`, else `CENK_BASE`, else `cenk-base` beside the main checkout, and keeps `CENK_HOME`
  inside its throwaway folder. A test that unsets `CENK_HOME` passes made-up `roots` and `claude_dir`: otherwise
  `drive_roots()` looks for the real `<letter>:\My Drive\cenk\profile.json`. A session whose `CENK_BASE` is an
  installed cenk-base older than the source sets `CENK_BASE_SRC` to the cenk-base checkout: the coordinator-rules
  test fails otherwise.
- `workflows/screen-and-prepare.js` parses with `node --check` only as a copy wrapped in `(async () => { ... })()`:
  it has a top-level `return`.
- A test on a copy of a job-search folder: a short path; a deep one breaks `shutil.copytree` on Windows path length.
- `tests/run.sh` covers `export_dashboard.py`, `sessions.py`, `searches.py` and `track.py todo` on a made-up folder,
  and parses both page scripts with `node --check` on the extracted `<script>` (without node: one line, skipped).
- The dashboard page alone: `node tests/new/page_cases.js plugins/cenk-jobs/templates <case>` (0.128.0; the cases are its
  `CASES`; `problems` takes an export's `index.json` too). Example: `... plugins/cenk-jobs/templates needs`.
- `export_dashboard.py --check` writes nothing: safe on a copy of a real folder, and on the real one.
- A plugin script run by hand always gets `--env <copy or throwaway>`: `JOB_SEARCH_ENV` in the user's settings names
  the person's real `job-search.env`. Example: `python -I track.py list --env C:/t/r1/job-search.env`.
- A records check on a copy of the person's folder copies only the record files to a short path with an env of path
  keys only, prints counts per check id, never values, and deletes the copy after. Example: `records.py check --env
  C:/t/rc/job-search.env`, then `rm -rf C:/t/rc`.
- `collect_postings.py` is measured on a copy: an env with only the keys it reads (paths into the copy, an empty
  tracker, the searches file, the master record's search scope), run with `--since` and `--out`, its output kept in
  the copy and counted, never printed.
- A fixture with a non-ASCII character (the middle dot of "Workday · Acme") is written by a Python heredoc with the
  escape `\u00b7`, never passed in argv: Git Bash on Windows mangles it. A script that prints one calls
  `sys.stdout.reconfigure(errors="replace")` first: a cp1252 console raises otherwise.
- An edit that holds a backslash (a regex, `\n` in a test) is made with the Edit tool or a script file, never a
  Python heredoc in the Bash tool: the escape can reach the file as a control character (seen: `\b` as 0x08).
- A `\uXXXX` escape is the exception: the Edit and Write tools write the character itself (seen: a regex range of
  combining accents). Write it with a script that builds the backslash from `chr(92)`, then check the line with
  `ascii()`.
- The page: `python -m http.server <port>` on a made-up export with a stub of the Dashboard runtime, read as text;
  the built-in browser shows a `file://` page as a static snapshot. Stop the server afterwards.
- The Dashboard runtime gives the page a row's list field (`apps`, `also`) as JSON text: page code reads a list with
  `window.jaIds`. The live page's faults are in its store's `data/users/me/check` and `runs` (ArtifactData, read
  only), written only while something fails.
- A dev version is checked on the live pages by a sub-session the Job search coordinator starts, never by the
  coordinator itself: it publishes the worktree's templates, exports with the worktree's scripts and checks every
  part, filter and count against its records. This session sends it no values. Example: 0.42.0, 19 Nov 2026, three
  rounds.
- A scheduled run is read with the scheduled-tasks tools: `list_task_runs` gives each run's session and one-line
  summary, `list_events` its transcript, and the task's prompt is `~/.claude/scheduled-tasks/<task id>/SKILL.md`,
  which only the person changes. Example: the runs skipped 16-23 Nov 2026 stopped on the prompt's own step.

## Release

- Commit and push: GitHub installs (`cenk-jobs@cenk`, or `cenk-jobs@cenk-jobs` added from this repository's https
  address) pick up the new version.
- `python -I release.py` builds `dist/cenk-jobs.plugin` from HEAD, for an upload in the Claude desktop app.
