# Changelog

All notable changes to the cenk-jobs plugin. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Every change gets an entry here and a new version in
`plugins/cenk-jobs/.claude-plugin/plugin.json` (the catalog entries carry none): a GitHub install updates only when
the version changes.

## [0.130.0] - 2026-12-28

The urgent faults of the whole-plugin review, before the refactor. No new feature.

### Fixed
- Cloud run: `finish.sh` deletes a moved record only after its new place is read back, writes no half file, and keeps
  the run's records whole in `scans/<run>/unsaved/` when the shared ones changed meanwhile (before: they were lost at
  the next start). `start.sh` makes its mark atomically, takes one over 6 hours old for a run that broke off, and
  fetches one known cenk-base commit.
- `old_jobs.py` notes its stand-ins before it writes them, so a command that is killed is put right by the next call
  (before: 243 empty prep files and 243 changed hashes stayed).
- `read_pages.py`: a Remote Rocketship page is named by its address. Two searches of one country shared names, and 73
  of 375 pages were never planned while their searches counted as read. A page not read keeps its search due. `sent`
  never takes out the person's own link or a job they said to apply to again.
- Ads: TypeScript or JavaScript alone never skips one (one gap of kind stack); "German is not required" and "a German
  bank" ask for no German; the place check opens no LinkedIn page.
- The fit check's part of the career record is 34,000 characters, a line a value, the person first (before: one line of
  145,000, cut before the languages). It holds no contact data.
- A brief is refused for an ended job and for an employer the person's rules exclude; its `sending:` line says "alone"
  or "ask first".
- `pages.py render` ends with exit 1 when the applications cannot be read (before: an empty page, ready to publish).
- A write of `jobs.json` removes only the files of jobs it archived; `records.py check` names a file no row names.
- `RECORDS_HOME` stops every write of a record. `for_pc.py take` accepts the answer to an older list.
- `employer_lookup.py`: Wikidata's free-text description is a lead, no finding. `track.py signed-in` for a sent job no
  longer ends in a NameError. One odd job in an agent's answer no longer ends `track.py sync`. `flow.mjs` names the model the run asks for.

### Changed
- `data/blacklist.json` is gone. `data/employer-research.json` keeps the research: 99 published facts about 82
  employers, each with its source and day; no verdict, level or mark. `employer.py check` shows them as `research`, a
  lead. No verdict changed for any of the 287 employers of the old list in the records it was tried on.

## [0.129.0] - 2026-12-28

A run without the person's computer (a cloud session, Claude on a phone) is the plugin's own run. Before: a
hand-written list of steps outside the plugin, which had lost the mail step and the saved searches.

### Added
- `references/cloud-run.md`: what differs in each step of `/cenk-jobs:coordinate`, "Each run", where there is no Chrome
  of the person's, no Workflow tool, no plugin agents and no network in the shell. It ends at the list: nothing is sent.
- `cloud/`: `start.sh` and `finish.sh` (the records copied from a shared folder and saved back, one run at a time),
  `read_pages.py` (the due searches' pages and the postings' texts, read by the session's agents, through the plugin's
  own collector), `flow.mjs` (the plugin's workflow script, unchanged, through task files), `old_jobs.py` (a script
  where old jobs' prep files are not in the copy), `print_page.py` (a letter's PDF by LibreOffice).
- The computer's weekly round (`references/pc-round.md`, `cloud/for_pc.py`): the cloud run lists what needs the person's
  Chrome (LinkedIn, sites that refuse the cloud browser, the mail's hidden folders); a session on their computer does
  only that and hands one answer back, which the next cloud run records.
- `RECORDS_HOME`: a computer whose records live elsewhere writes none (track.py, searches.py, run.py start and every
  other writer of the record files), so two copies never part ways.
- `tests/cloud_cases.py`: a change of "Each run" fails until the cloud reference is read against it.

## [0.128.0] - 2026-12-28

The dashboard is a phone page in four tabs, with its numbers first: Overview, For you, Applications, More. Cards,
status colours, two charts drawn in CSS, no library. Before: count cards nobody pressed and wide tables.

### Changed
- Overview: applications sent in the last 7 days with their results (positive, awaiting an answer, negative, and
  withdrawn when there is one) as a number, a percent and a bar; In progress, Awaiting reply and Questions for you;
  the next steps with the calendar's events in them ("in 11 days"); applications per week for 8 weeks; all applications
  with the reply rate. The parts add up to their whole, and a tap on any of them opens exactly those applications.
- For you, with a count on its tab: the open questions first with one button to the Questions page, then the tasks, a
  card each with its button. Not there any more: sign-ins at sites no application waits for (More, Logins: "10 sites
  signed out; nothing waits on them") and Claude's own work (More, Claude's next).
- Applications: a search, one filter a status with its count, then a card a row (company, role, status, day; a process:
  its next step, or what is awaited since when). It opens on Open (sent and undecided), newest first, 30 at a time. A
  list opened from Overview has a chip that names it and takes it off. A tap opens the status text, place, CV, folder,
  warning, the first of two applications to one offer, and the steps; place, CV and folder were hidden on a phone. A
  search counts every status and offers the matches outside the pressed one.
- More: Logins, Excluded employers (with a search), All hiring steps, Sessions, Claude's next and Last run, a card each
  that unfolds, its line said before it does. The top names the last run only when it did not finish.
- Days in words ("Fri 8 Jan", "in 11 days"); a status is a sign and a word, never a colour alone; 44 px targets. Light
  and dark by the device or the viewer's own choice (`data-theme`), text 4.5:1 or more in both.
- The addresses of the old tabs still work: `#logins` opens Logins, `#calendar` leads to Next up.
- A list worked out from data the page lacks says so ("Could not load this"), never "Nothing".

### Removed
- `d3`'s two stand-in functions, and the calls nothing used, from the page's frame.

### Added
- `tests/page_cases.js`: the page run whole in node on made-up data (frame, script, taps, search, addresses, colours).
- The dashboard's "Waiting after a step": a process whose last step is over a week old and that has no next one,
  apart from "Moving forward", which now holds only the ones with a step ahead (coming, proposed, or past and not
  marked) or one held in the last 7 days. The records keep one stage, `approved`. Example: a
  test sent on 22 Nov, no word since: Waiting after a step; a call agreed for 8 Jan: Moving forward.

## [0.127.1] - 2026-12-28

### Fixed
- `fitparse.py` read an ad's offer as requirements when its heading was one the table lacks ("Life at Acme": private
  health insurance, a lunch budget), so `fitscore.py` and the vector gate on the ads counted them as gaps. A line set
  as a heading (`#`, bold, a closing colon) now ends the requirements when it opens the offer, the company or the
  process, goes on for a skill ("Soft skills"), turns them nice ("An added bonus if you have") and opens them when it
  asks ("What we are looking for in you").

## [0.127.0] - 2026-12-28

### Added
- `AD_TRADE_STOP=off|on` (default off), an ad stop of its own: an ad of another trade than software goes to no model
  stage. Only on a positive sign: the title names the trade, or two or more must and duty lines name two. An IT word in
  the title keeps the ad, "engineer" in it leaves only the engineering disciplines (civil, HVAC), and an ad that names
  no technology is no sign. On two sets of old ads: 8 more of 172 not worth applying to left out, none of 88 worth it,
  none of 136 more applied to. The second set's ads were seen when the word list was written.

## [0.126.1] - 2026-12-28

`AD_CODE_STOP` (off by default) left out ads whose text did not require the language. On the same 141 ads it now leaves
out 23 of the 97 not worth applying to and none of the 44 worth it (was 30 and one). Those ads shaped the rules: on 370
others it leaves out 13 of 190 not applied to, and one of 44 graded high or normal and 4 of 136 more that were applied
to, so it stays off by default.

### Fixed
- `fitparse.py` no longer cuts a line before a last clause that names nothing of its own: "Experience with Go, Rust, or
  is a significant advantage" and "RAG, MCP and tool calling, is a plus" are one plus each, not a must and a plus.
- The ad stops read "is valued" as a plus, and "languages and frameworks such as ... or others" as open to another
  language; "Elixir experience isn't required, we'll help you learn" asks none.
- A spoken language whose own label says it is a plus is not asked for (`asked_languages`): "Spanish Fluency: a
  significant advantage".

### Changed
- An ad written in a language the records lack is no longer left out for that (`AD_STOPS`, `prefilter.py`'s stops, the
  fit check's prompt): only a line that asks for the language counts (0.108.0 to 0.126.0 read the ad's own language as
  asked). On 370 old ads that rule had left out two graded normal and one more applied to, all with no such line.
  `collect_postings.ad_language` is gone. Explicit asks in Spanish and German are read in more forms: "Español nativo",
  "Se requiere español", "Deutsch auf muttersprachlichem Niveau".
- JavaScript and TypeScript alone never stop an ad: the web part beside a backend names them. A line that offers one of
  them as an alternative ("one of TypeScript, Python, Go") stops none either; "C# and TypeScript" still asks C#.

## [0.126.0] - 2026-12-28

A search can now leave out an ad for what its own text plainly asks, before the vector gate and the model stages. The
rules only leave out, need an explicit sentence, and are off by default.

Measured on one person's records, 28 Dec 2026, on the saved text of 141 ads that had passed the place and the title
(44 worth applying to, 97 not): the language and pay rules leave out 8 of the 97 and none of the 44; the programming
language rule 29 more, and one of the 44. The place, checked before on the listing, takes far more: of 95 bad titles
that pass the vector gate about 37 are left after it. An office or hybrid sentence in the text is no rule: past the
place check it left out 3 bad ads and one good one ("hybrid" as a benefit).

### Added
- `scripts/adstops.py`, called by `workflow_args.py` after the fitscore gate. `AD_STOPS=off|on`: a spoken language
  the records do not list, or a stated pay under three quarters of `AD_PAY_MIN` (a yearly gross and its currency, in
  job-search.env alone; private, so `choices.py` neither shows nor sets it). `AD_CODE_STOP=off|on`: programming
  languages asked, none of them one used at work; a switch of its own, since it also loses a wanted change of
  language. A dropped posting is recorded skipped, `(ad stop)` in its note, and the run says how many by which rule.

### Changed
- The vector gate never leaves out a title that names a language the person has used at work (`Application
  Developer, Java/Python` stood beside a dropped `Python Developer`). On 402 read titles, the average of 20 random
  splits, it loses 3.6 of the 161 worth reading, was 4.3, and leaves out 142 of the 241 others, was 143.

## [0.125.0] - 2026-12-28

The search's title rules left out titles worth reading for one topic word, and the script score of an ad ranks at
about chance (0.124.0). A third layer now stands between the scripts and the model stages: short texts, one title or
one requirement line each, compared by meaning with the ones already judged. It only leaves out; the model stages
read and grade what is left, as before. Off by default.

Measured on one person's records, 25 to 28 Dec 2026, on 402 titles a model had read and the gate had not seen (in five
parts, each judged by the other four): of 161 worth reading the title rules lose 78, the gate with the sure words 5;
of the 241 others 27 and 96 go on to the model stages. On ads, each judged without its employer's own, the signal is
weaker (AUC about 0.7): a limit that loses no good one leaves out 11 to 17% of the rest, so an ad needs far more to be
left out than a title.

### Added
- `scripts/vectors.py`: the vector gate, with its own small word cutter; needs onnxruntime (with numpy) and a 90 MB
  model `vectors.py setup` fetches once (all-MiniLM-L6-v2, Apache 2.0, the checksum pinned). Commands: setup, seed,
  bench, show, probe. No tokens: it runs on the computer.
- `VECTOR_GATE=off|on` (default off) and `VECTOR_PROBE` (0 to 50, default 5: the percent of its drops the model stages
  read all the same, so its error is measured), `VECTOR_MODEL_DIR`.
- `title-verdicts.jsonl` and `vector-drops.jsonl` beside the tracker, both in `data-map.json`. `track.py sync` adds
  the model sift's word on each new title to the first while the gate is on, so the gate learns from each run.

### Changed
- `collect_postings.py`, only with the gate on: a topic word of the title rules (`no`, `soft_no`, `need`, `level`,
  `senior`) no longer leaves a title out; the level-too-low and work-form words and the discipline rule still do.
- `workflow_args.py`, only with the gate on: a posting whose requirement lines are like ones the person lacked gets
  `gate` and `gate_by`; the workflow drops it as `vector gate` and the sync records it skipped. Example: `left out by
  the vector gate (VECTOR_GATE=on): 5 of 40 new postings`.
- `track.py sync`'s count line says `a gate` for `the fitscore gate`: two gates now end there.
- With no model, no onnxruntime or too few judged examples, the part is off for the run, in one line, and nothing is
  left out by it.

## [0.124.0] - 2026-12-23

fitscore ranks the jobs at about chance on the person's records (fitscore alone AUC 0.51, 19 Dec 2026), and with a
handful of accepted jobs the outcome alone cannot say why. These two measures read the parts apart, before any
change to fitscore.

### Added
- `fitbench.py levels`: fitscore's level of each requirement row against the fit check's stored level, on the jobs
  whose stored fit lists its rows with a level and whose ad text is kept. Counts only: the table stored level x
  fitscore level, the same with Cohen's kappa, the rows the fit check holds and fitscore calls absent by term (the
  lexicon's names), the rows adjacent by a family alone that the fit check calls absent, and the held rows naming no
  lexicon term. Example: `the same 400 of 560 (71%), kappa 0.48`.
- `fitbench.py run --scorer fitscore`: a spread line after the filter's, on the jobs the filter passed: the
  distinct scores, the count per band (100, 80-99, 65-79, 50-64, under 50) and the accepted x rejected pairs tied,
  each tie a half in the AUC. Example: `fitscore spread: 128 scores, 14 distinct; 100: 60, 80-99: 40, 65-79: 20,
  50-64: 6, under 50: 2; accepted x rejected pairs tied 41 of 960 (4%)`.

## [0.123.0] - 2026-12-22

The full test run no longer takes the whole computer: since 0.117.0 it ran 6 parts at once, each with a pool of
max(4, CPU count) child processes inside, and nothing stopped a second run from another session. On Windows every
process start waits for the endpoint protection's scan, so the machine stopped answering for the hour the run took
(seen 22 Dec 2026, after a coordinator's landing).

### Changed
- `tests/parallel.py`: 2 parts at once by default (`CENK_TEST_JOBS`, at most 8; `--jobs` as before).
- `tests/parallel.py`: a stopped run no longer leaves its parts running. A watchdog process (`runguard.py watch`)
  stops every part with its process tree once `parallel.py` ends, a hard kill included; a TERM or HUP stops the run
  as Ctrl-C does. Measured 22 Dec 2026: the 6 parts of a killed run went on starting processes until each was killed.
- `tests/parallel.py`: one line as each part ends, with its own counts and times, so a run that dies shows how far it
  got (18 Dec 2026: two final runs killed by app restarts left empty logs). Example: `part 3 of 6 done, 2 of 6 so
  far (0.83.0 .. 0.87.0): 120 passed, 0 failed, 21.4 min; run 38.0 min`.
- `migrate_records.py`: the dry run's comparison runs 2 commands at a time (4 processes) instead of all 7 at once
  (14).
- `tests/run.sh` 0.80.0: its `parallel()` helper runs at most min(4, CPU count) jobs at a time, 2 inside a parallel
  part. It started all 12 stopped runs at once, each a migration with 14 children: 222 Python processes on 4 cores
  (measured 22 Dec 2026); alone the section now peaks at 38.
- `tests/commands.py`: a pool runs min(4, CPU count) children (was max(4, CPU count)), and 2 inside a parallel part;
  `COMMANDS_WORKERS` still wins.

### Fixed
- `tests/run.sh` 0.96.0: the fixture dates move with the calendar (`SHIFT`, the days since 2026-12-12). From
  2026-12-20 on, the steps dated "next week" were past, so the page check named them as not done and 2
  checks failed on every run (22 Dec 2026, a cloud run of the full suite).
- `tests/run.sh` 0.81.0 (`job-search.env` held open) and 0.82.0 (a read-only stale lock): skipped outside
  Windows with a `SKIP` line, as the held unlock beside them already was. Only Windows refuses a replace of
  a file another handle holds open or that is read-only; on Linux both failed as faults of the scripts.

### Added
- `tests/runguard.py`: the defaults above and one full run per computer. A second `parallel.py` run, from any
  session, ends at once with one line ("another full test run holds ..."), exit 2. A lock left by a run that ended
  is taken over. `CENK_TEST_LOCK=off` skips it.
- Tests: `tests/runguard_cases.py`, run by `tests/run.sh` (0.123.0 section): defaults, the lock, a second run refused,
  a stale lock taken over, a pool's peak under its cap, `parallel.py` refusing while the lock is held, a killed
  parent's part stopped by the watchdog, `parallel.py` killed 8 s in leaving no part, and `migrate_records`' batches.
  Each case starts a few short children and stops what is left.

## [0.122.0] - 2026-12-22

The records get a data map, checked by cenk-base, so a duplicate or an oversized eager file shows up as a fault
instead of growing unseen.

- `plugins/cenk-jobs/data-map.json`: the records folder by cenk-base's data design (cenk-base 0.6.0): `jobs.json`
  (the index, eager, 256 KB budget), `jobs/<id>.json`, `prep/<id>.json`, `employers.json`, `EMPLOYER_CHECKS`,
  `changes.jsonl` and the archive, each with the keys it holds for a job or an employer. Where an employer's decision
  sits (jobs.json while it has a live job, else employers.json) is a `placed` rule; its verdict in both the records
  and the employer checks is a `twice` entry until `employer.py one-verdict` and the person settle it.
- `records.py datamap`: the records folder against the map, through `$CENK_BASE/lib/datamap.py`: counts per check id
  and the map's names, never a value or an id; exit 1 on a fault, 2 without cenk-base 0.6.0 or on jobs.json version 1.
- A job-search session's write into the plugin's source is now denied by cenk-base's source guard too, not only by
  RULES.md and the folder's Edit rule: shell writes included.
- Tests: 0.122.0, `tests/datamap_cases.py` (lint, clean, twice, v1, no cenk-base).
- Needs cenk-base 0.6.0.

## [0.121.0] - 2026-12-22

The employer checks get one home, `EMPLOYER_CHECKS`: jobs.json's companies keep none.

### Added

- `employer.py checks-home [--apply]`: the person's one-time step. Each company check an older `track.py sync` wrote
  into jobs.json is compared with the records: same, older (an earlier history item there), move (the records lack
  the category, or hold an unknown where jobs.json holds a result), differ (the records keep their dated check). A
  dry run prints the counts and one line per company that moves or differs, names, categories and status words
  only. Example: `differ | Acme | climate | jobs.json unknown | records clear`. `--apply` writes the moving checks
  through `el.record` (dated the day of the move: jobs.json kept no date), then drops every company's checks from
  jobs.json in one save: `moved 9; checks out of 41 companies`. Run again: `nothing to move`.
- `el.checks_home_plan`, `el.checks_home_lines`, `el.as_recorded`.

### Changed

- `track.py sync` with `EMPLOYER_CHECKS` set writes a screened employer's checks into the records only, and takes an
  older copy out of its company in jobs.json; without `EMPLOYER_CHECKS` it keeps them in jobs.json as before.
- `references/layout-v2.md`: the checks' one home, and `checks-home` before `normalize_records.py apply`; the
  coordinate skill names the command.

## [0.120.0] - 2026-12-21

jobs.json version 2: the index alone in jobs.json, each application's own record in `jobs/<id>.json`, the employers'
research in `employers.json`, a note held once. A version 1 folder reads and writes as before.

### Added

- `scripts/layoutv2.py`: `split` and `join` between version 1's data and version 2's files (exact: `join(split(d))
  == d`, every part in order), `decode`, `encode` and `side_faults`. The index holds `INDEX_KEYS` (employer, title,
  status, applied, grade, process, todo, prep_hash, ...) and `detail_hash`; its employers part the decision
  (`verdict`, `verdict_found`, `screened`) of an employer with a live job, and `employers_hash`. A row's note that is
  also a history row's note is stored as that row's place. Example: `"note": 2` reads as `history[2].note`.
- `scripts/normalize_records.py plan|apply|back|done`: the move from version 1 to 2 and back. `plan` builds into a
  temp folder (or `--out`, from `--env`'s jobs.json or `--jobs <copy>`), reads it back and compares every part in
  order, writes nothing beside jobs.json. `apply` (under jobs.json's lock, its base checked) writes the side files,
  keeps version 1 as `jobs.v1.json`, then replaces jobs.json; run again: `nothing to do: jobs.json is version 2`.
  `back`: version 1 again with every write since. `done`: `jobs.v1.json` removed.
  Example on a made-up home of 3 jobs: `ok plan: 3 jobs, 4 employers; jobs.json 2128 -> 944 bytes (index); ...`.
- `references/layout-v2.md`: the files, what is held once and what not yet, reading by hand, the move. The coordinate
  skill points to it; `references/migrate.md` names it as the next step.
- `records.py check`: `layout:` lines: a side file whose bytes do not give the index's hash (it still reads; the next
  write takes it), a `jobs/<id>.json` no row names.
- Tests: `tests/layout_cases.py` (split, normalize, same, faults): the same commands (list, set, add, outcome,
  archive, show) on a version 1 and a version 2 home give the same records, lines and archive; commands.py rows for
  `normalize_records.py`.

### Changed

- `recordlib` (kind `jobs`): `load` and `checked` read a version 2 jobs.json as version 1's data; a write to a
  version 2 folder writes the side files whose bytes change (tmp plus replace each), then jobs.json, then removes
  the `jobs/<id>.json` of a job it no longer holds (an archived job: its month line holds the row). The fingerprint
  stays jobs.json's bytes, which hold every side file's hash. `newlayout.read_jobs` reads version 2 the same way.
- The version 1 files and every script above recordlib are as in 0.119.2.

## [0.119.2] - 2026-12-18

The token-free fit check also filters the search's new postings, behind the same switch.

### Added

- `FITSCORE_GATE=on` in the search's fit step: `workflow_args.py` (a daily run with the model stages) marks `gate` on
  each posting with a kept ad text that `fitscore.py` puts in skip, every must row named (`fitscore.gated`); never
  one graded unknown, with no kept text, or sent by the person. An id listed twice: each copy marked. Its line:
  `left out by the fitscore gate (FITSCORE_GATE=on): 3 of 40 new postings`.
- A posting whose gate check fails stays, with one stderr line: `R4: kept, not gated (ValueError)`. A master record
  the gate cannot read ends the run in one line before any file is written.
- `workflows/screen-and-prepare.js`: a marked posting goes to no model stage nor the full check; it is a drop of
  stage `gate`, which `track.py sync --result` records `skipped`, fit-hard. Example note: `fit: a hard gap: the title
  asks Senior Go Engineer, absent from the record; stack: backend, go... (fitscore gate)`.
- `track.py sync`'s count names the gate: `cheap fit stages: 3 jobs skipped (a place, a title, a requirement or the
  fitscore gate)`.
- `fitscore.gated(env, rows, texts, preps)`: `preps`, a dict, takes each skipped job's fit (its gaps).
- A FITSCORE_GATE value other than off or on now ends a daily run with the model stages in one line, before any file
  is written (0.119.1 ignored it).
- Off, the default: args, jobs files, record parts, prompts and the workflow's result byte for byte as in 0.119.1.
- Tests: `tests/gate_cases.py` (args, run, value, faults; both layouts) on 0.119.0's made-up bench (Jane Doe): R1, R2
  and R4 left out; U1 (unknown), N1 (no text), G1-G4 (a must row not fully named) and P9 (the person's link) stay.

## [0.119.1] - 2026-12-18

A tab opened with no tab id in the call is in the tab ledger.

### Fixed

- `hooks/tab_ledger.py` runs after the call too (PostToolUse on `navigate`, `tabs_create_mcp` and `browser_batch`): a
  `navigate` with `newTab` or with no tab, and a `tabs_create_mcp`, get their row with the tab id read from the result
  ("Opened in tab 41" or "Tab ID: 43" for a new tab, "Executed on tabId: 42" for the current one; an image's data
  left out). Before, such a tab had no row, so `run.py tabs` could not name it left open. A batch: its new-tab
  actions take the new-tab ids in order when there are as many, a current-tab navigate the one tab the result says it
  ran on; else no row (a missed row, never a wrong tab). A call that named its tab is written before it, as in
  0.116.0, never again after.
- `run.py tabs`: a tab whose last row is a `tabs_create_mcp` is open, its address `(no address)`.
## [0.119.0] - 2026-12-18

The token-free fit check reads more of an ad and ranks by the record's real years; an opt-in gate lets the daily fit
step skip a job it is sure of.

### Changed

- `fitparse.py`: the lexicon `data/skills.json` from 184 to 267 terms (software, data, cloud, DevOps, QA, management),
  aliases in Italian, German and Turkish, broad terms with `covers` (backend, frontend, cloud, databases, api) and
  `ambiguous` domain words never read alone (travel, education). Terms with a plural s or a version: `Java 17`.
  Aliases that matched unrelated words replaced: `interfacce`, `schnittstellen`, `logging`, `test cases`. Example:
  "Logging your hours" names no monitoring. Its `about` text shortened to one line.
- `fitparse.py`: headings in four languages, one that goes on for a few words, years as words; a line asking years
  of work is a row under any heading when it has a need word or a term (the company's age never). Example:
  `Esperienza almeno triennale nello sviluppo Java` -> `must_years | 3`.
- `fitparse.py`: an ad with no heading: a short line with a word of need is a row, named or not. Example: "Strong
  communication skills".
- `fitscore.py`: a bullet's years `[2017, 2021]` read as five years, not two; a row naming no term reads the
  `years_of_experience` answer; a broad term held through one it covers; no spoken language listed: no hard gap.
- `fitscore.py`: an ad with must rows and none named is graded `unknown`, never skip; an unnamed must row is shown
  `must | 0 | unknown | <text>`. Example: an ad asking only "a degree, ownership" -> `grade: unknown`.
- `fitbench.py run --scorer fitscore`: the score reads a held row of unknown years by its level, not as 0 years (the
  cause of an AUC below chance with the gap rules above); `unknown` is its own row, out of the AUC and the trend.

### Added

- `FITSCORE_GATE=off|on` (`choices.py`, the env template, `references/choices.md`), default off. On:
  `evaluate.py ungraded` leaves out each job `fitscore.py` puts in skip with every must row fully named, counted:
  `left out by the fitscore gate (FITSCORE_GATE=on): 3`; never an unknown one. `--steps-first` picks the jobs with a
  hiring step before the gate.
- Fully named: a term, a domain or a spoken language (a row asking only years is not); no technical-looking word the
  lexicon lacks (`fitparse.loose`, the lexicon's `common` words aside: "Snowflake and Acme-ETL" is not); not only
  terms marked `ambiguous` (Go, Chef, C, R, Excel, Express, Unity, Spring, Bootstrap: "Go beyond your role" is not).
  Grading is the same.
- `fitbench.py run --scorer fitscore` ends with the gate's line: `gate: accepted in skip 0 of 27, jobs skipped 140
  of 900`. The coordinator turns the gate on only when it shows accepted in skip 0 on the person's records.
- After its AUC: `fitscore alone (jobs the filter passed): AUC 0.62 (95% 0.40-0.84), accepted 8, rejected 120` and
  `filter stops graded skip: accepted 17, rejected 70`.
- Tests: a made-up bench in English, Italian, Turkish and German (Jane Doe, twelve ads, outcomes): fitparse finds 67
  of 68 stored rows (49 before), fitscore's AUC 1.00, the gate skips three rejected jobs and no accepted one.
## [0.118.0] - 2026-12-18

A recorded job judged by the search scope in force on its found date; the title stop on in the daily path.

### Added

- Earlier periods of the search scope: `preferences.locations.search_scope.periods`, each `{"until": "<last day in
  force>", "any_mode_places", "remote_regions", "not_places"}` (career schema: each an object with its until, the
  rest open); a key a period lacks is the current scope's, which applies after the last until. Periods with a fault
  are read as none: every job by today's scope, in one stdout line, and a list run goes on. Example: `scope periods
  not read (search_scope period 1: until 2026-11-31 is no date): every job judged by today's scope -> fix it
  (career_view.py scope)`.
- `career_view.py scope --until <day> --set <key>=<a,b> ...` adds a period and prints one line; refused, nothing
  written: a day that is no date or not before today, the same day twice (an overlap), another key, an empty value.
  `career_view.py scope` lists each period, and a period that cannot be read as a fault line with `-> fix`.
  Example: `scope period added: until 2026-11-16, places Rome, Milan`.
- `trackerlib.found_day`: a recorded job's found date and its source: the row's date, else found.date, else its
  earliest history or steps date, else its sent date; a stamp with an offset counts on its day here
  (`trackerlib.local_day`). Example: a row with no date whose history begins 2026-11-10 -> `2026-11-10`, history.
- `TITLE_STOP=on|off` in job-search.env (choices.py; env template), default on. Example: `TITLE_STOP=off`.
- `fitbench.py filter`: `found date from: row 120, found 30, history 10, sent 6, none 2 (detail files not readable:
  1)`; for accepted jobs, the place unclear stops by `place_verdict`'s branch (`accepted place unclear by: no place
  named 5, remote without region 4`), the employer stops by category, decision or held exclusion, never a name
  (`accepted employer stop by: defence 2`), and `employer check dated after the job was sent: 1`. Counts only.
- `tests/scope_cases.py` (periods, fallback, command, reasons, title, brief; both layouts).

### Changed

- `prefilter.py` judges each recorded job's place by the scope in force on its found date (`evaluate.py ungraded`,
  `fitbench.py filter` and `run --scorer fitscore`); a new posting and the daily search keep today's scope.
  Example: a job found 2026-11-10 in Rome passes under `{"until": "2026-11-16", "any_mode_places": ["Rome"]}`;
  found 2026-11-20, it is judged by today's scope.
- The title stop is on in the daily path: `evaluate.py ungraded` passes `TITLE_STOP`'s value (fitbench.py filter: 0
  of the accepted jobs stopped by it). With `TITLE_STOP=off` the sample keeps the titles the rules drop.
- A list run's job that the tracker holds, found under an earlier period, carries that day's places as its `scope`
  (`workflow_args.py`: its jobs file and the args' `scopes`); the workflow's hires_in rule and the fit prompts take
  it. A posting the tracker lacks (its date is the board's) and a daily run get none; the prompts are then as
  before.
- `tests/run.sh`: the 0.114.0 check "no daily path" is now "callers" (prefilter.py called only by evaluate.py and
  fitbench.py); the title stop counts in `evaluate.py ungraded <n>`. Example: `left out, as a fit check stops on them
  before the ad: 7 (..., title 1)`.
- `collect_postings.place_verdict`: an unclear verdict's why names its branch (`UNCLEAR`); the verdicts are as
  before.
## [0.117.0] - 2026-12-18

The test run's sections side by side, each part in its own throwaway folder: the same checks as `sh tests/run.sh`.

### Added

- `tests/parallel.py` (`python -I tests/parallel.py [--jobs N] [--keep] [--list | --each]`): cuts `tests/run.sh`
  into N parts (default 6) and runs them with `sh` at once, each in its own throwaway folder. A part is run.sh's
  header, what its sections need from before it, a run of sections in run.sh's order and the count line. The cut
  makes the longest part as short as it can by the sections' estimated seconds (`SLOW`, else 0.3 a line). It prints
  every part's PASS and FAIL lines in run.sh's order, `<n> passed, <m> failed` and the wall time; exit 1 when a check
  failed, a part stopped before its count line or `sh` exited wrong after it, whose output file it names. Example:
  `1736 passed, 0 failed`.
- A check counts once, in the part that owns its section (the header's in part 1): the total is `sh tests/run.sh`'s.
  A section a part borrows by `DEPS` runs uncounted, and a failure there is one line. Example: `note: part 3 runs
  0.74.0: ... uncounted, 1 failed there, first: <check>`.
- A part with a failure of its own runs once more alone; a check that passes then is `passed on rerun: <check>` and
  counts as passed (seen: `Failed to launch python.exe (0x8007001F)` only under load).
- A part still running after max(3 x its estimate, 20 minutes) is stopped with every process it started and fails,
  its limit named. Ctrl-C stops every part so, removes their throwaway folders and the part files (kept with
  `--keep`) and exits 2.
- `DEPS`, one table in `parallel.py`: what a section needs from an earlier one when its part lacks it, the section
  whole or its definitions (a function, a variable, a heredoc's file, a line). Example: 0.85.0 takes 0.79.0's
  `s79.py` and the lines that make its homes `h79` and `h79n`, not 0.74.0 to 0.79.0 whole.
- `--each`: every section alone with its rows (a row a section misses fails there); it proves no failure alone, not
  that every helper is there: a check "no X in the file" passes when the file is missing. `--list`: the parts'
  sections and the rows each adds, nothing run; `--keep`: the part files, outputs and throwaway folders kept.
- Measured on this PC, 18 Dec 2026, with other sessions' test runs at once: `--jobs 6` 63.9 minutes, `--jobs 4`
  68.4, each `1736 passed, 0 failed` with no rerun; `--each --jobs 8` about 50; `sh tests/run.sh` about 75. A
  process start took 1 to 1.4 s then (190-285 ms idle), which the parts share.
- `tests/run.sh` 0.117.0: `parallel.py` compiles, `--help` prints its usage, and `--list` holds every line of the
  sections in one part once, each section header grep finds starting a section or lying in a heredoc.

## [0.116.0] - 2026-12-18

Each Chrome tab closed as soon as its own work ends, in the coordinator, search, mail and apply sessions.

### Changed

- Rules: each tab is closed by whoever opened it as soon as its own work ends (a page read, its lines recorded, a
  Submit confirmed, a link handed over, a step failed for good), never kept for the end step, the batch or the run
  (`references/chrome.md`, "Tabs"). Example: Acme's confirmation page read and J7 recorded as sent: its tab closed
  before the next job starts. The search's browser sweep tab closes after its last page, the LinkedIn reader tab
  right after the sweep's last reader returns (the session closes it: `agents/reader.md`), the mail session's Spam,
  Trash, LinkedIn messages, portal and booking tabs once read or recorded, a link checked in Chrome once read. The
  end step only checks (`run.py tabs`); a tab it finds open is closed then and named in Problems.
- The held exception: a tab where the person must still act stays open, titled, with a to-do or task item whose
  link is the tab's page and that closes by data (`run.py held ... link=`, `track.py wait ... link=`, `track.py todo
  ... add click ... closes=`); the session closes the tab once the record shows the person's part done. An applier
  returns a held tab's `link: <the address it last navigated it to>`.
- The anchor tab is the one tab kept past its work: blank, never a job's page, while an applier or reader is still
  to start or a held tab is open (the group goes with its last tab). Before, the LinkedIn tab was kept until the
  last applier started.

### Added

- `hooks/tab_ledger.py`, a second PreToolUse hook (after the screenshot guard) on Claude in Chrome's `navigate`,
  `tabs_close_mcp` and `browser_batch`: in a job-search folder, one row per navigate and close, a batch's too, in
  `tabs.jsonl` beside the tracker: `{"at", "session", "host", "tool", "tab", "url"}` (`host` the app's session id
  when set; the address without its query and user part). Rows more than 7 days old are dropped at a write that finds
  the first row past 7 days. It never blocks and prints nothing. Example: `{"at": "2026-12-18T19:02:11", "session":
  "3f2a...", "tool": "navigate", "tab": "812", "url": "https://acme.example/jobs/7"}`.
- `run.py tabs [<session id>|all]`: each tab whose last row is a navigate and whose page is no open to-do's or
  task item's link (a draft, send or message task aside) is `check: tab left open: 812 https://acme.example/jobs/7
  -> close it (tabs_close_mcp), or hold it (run.py held ... link=)`, then `tabs: 1 left open, 1 held, 3 closed`;
  exit 0. The session: the id given, else the caller's `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CODE_HOST_SESSION_ID`;
  `all`, or neither id set: every session's. `run.py finish` prints the same check lines for its session.
- `tabs.jsonl` in `.gitignore`; `tests/tab_cases.py` (hook, check, faults; both layouts).

## [0.115.0] - 2026-12-18

To-dos that close by data: each names what takes it out, and the write that meets it removes it.

### Fixed

- A to-do met by a move at another job stayed open: only a job's sending or end, the full employer check, a
  calendar event recorded, a sign-in and a question's answer removed to-dos, each for its own job (the full check:
  its employer's). Example: three jobs at Acme with the to-do "apply on
  the post first, then the AI-interview link comes by mail", done through two jobs at Acme's alias Globex, which
  got their AI-interview steps: the three to-dos stayed open.

### Added

- A to-do's `closes` (`track.py todo <id> add ... closes=<value>`; tracker and jobs schemas): `step`, `answer`
  (a step, outcome or receipt), `status` (sent or ended; a joined job: sent), each with `@employer` (any job at the
  employer or one joined to it: the same name, one process, `employer.py alias`, a group), `login:<site>`,
  `question:<id>`, `check`, `event`, `hand`. Refused when its kind or text does not fit (`hand` on a `working` to-do
  only). Left out: `trackerlib.closes_of` gives it (`waiting` answer, `working` hand, the full check's check, the
  event's event, `login=`'s site, `question=`'s question, a sent job's step, else status); the same at read time for an
  older to-do. Example: `track.py todo J1 add waiting "the test link" closes=answer@employer`.
- The closer: `track.py step add`, `outcome`, `received`, `set`/`sent`/`end` (a sending or end) and `todo <id> met
  step|answer|status` (a move another script wrote) remove the met to-dos of the job, its process and, for
  `@employer`, its employer's joined jobs; each gets a history row (`todo_dropped`) and a line. Example: `J1: the
  to-do "the test link" is met (answer@employer: an answer recorded for J4): taken out`. `questions.py add task ...
  job=<id>` runs `todo <id> met step`. Writers name their closes: `run.py` (the event's `event`), `records.py`
  (a held form: its kind's), `track.py wait` (its question's, its site's, else its kind's).
- `track.py step add` writes the step's `added` day (jobs and pipeline schemas): the check lines date a step by
  it, else (an older step) by its date or due day, for the moved-employer line alone.
- `export_dashboard.py` check lines on a dated to-do of a job not ended: `to-do met, still open: J1 #1 (answer) ->
  track.py todo J1 done 1` (the records meet its closes: a step or answer after its since, an ended question, the
  event written); `to-do at a moved employer: J2 #1 -> J4 at Globex got a step (2026-12-14), after 2026-12-11:
  close it (track.py todo J2 done 1), or done 1 and add it again with closes=step@employer` (a to-do of its own
  job alone; another job at a joined employer got a step, an answer or was sent after its since).

## [0.114.0] - 2026-12-18

A change of the title rules, the filter's title stop included, measured on every recorded job.

### Added

- `fitbench.py filter [--folds ...]`: `prefilter.py` on every recorded job, live and archived, sent or not, with or
  without a kept ad text (then judged on its location and title), default folds all. Per outcome group (accepted,
  rejected, withdrawn, closed, other, no answer, waiting, not sent): the jobs, those stopped without the title stop,
  with it, and the title stop's own; the stops by kind; the title stop on accepted jobs against none wanted; the
  accepted jobs' stops by kind. `--split <date>` (a scope change; the records hold no such date): the accepted jobs
  found before the date and on or after it apart, by the row's found date. Read only. Example: `accepted | 8 | 0 |
  1 | 1`; `title stop on accepted: 1 of 8 stopped, none wanted: missed`; `accepted found before 2026-11-01: 5;
  stopped without the title stop 2 (place 2), with it 3 (place 2, title 1)`. The
  title stop stays out of every daily path until this shows the groups that went on do not fall.

## [0.113.0] - 2026-12-18

The fit check with no token, behind the search's cheap stops, and measured on the bench.

### Added

- `fitscore.py show <text file> [--title <job title>]`: an ad's parsed rows (`fitparse.py`) judged against the master
  record, in the stored fit's shape, then graded by `choices.regraded`. Level: hands_on when the record holds each
  of the row's terms (one, for a row that offers a choice) as a skill or a bullet's skill or text; adjacent when one
  is held or of a held term's lexicon family; else absent. Years held: the person's `years_<skill>` form answer,
  else the distinct years of the bullets naming the term; unknown, with no seniority gap, for a held term with
  neither. Gaps from must rows only: stack (a cloud term's with "warning"), domain with its closest, seniority
  (fewer years held than asked), hard (a spoken language asked that the record lacks). A row naming no term, domain
  or language is left out. Example: `must_years | 5 | hands_on, 3 years held | 5+ years of experience with Java`.
- `prefilter.py`: the search's cheap stops before any ad is parsed (employer, place, place unclear, other language,
  language), moved from `evaluate.py`, with the search's title stop last (the person's title rules, and the
  discipline rule for a software profile). `evaluate.py ungraded` calls it with the title stop off: its sample
  judges the title rules.
- `fitbench.py run --scorer fitscore`: every job with a kept ad text, graded or not, through `prefilter.py`, then
  `fitparse.py` and `fitscore.py`; a stopped job counts as a skip. The stored grade, where there is one, is the one
  compared. A last line for the filter's target (it passes every accepted job). Example: `filter (prefilter.py):
  stopped 40 of 120 (place 30, title 10); accepted passed 8 of 8 (100%, 95% 68-100%); not accepted stopped 38 of
  104`.

## [0.112.0] - 2026-12-18

An ad's requirement lines parsed and normalized with no token, and measured against the fit check's.

### Added

- `fitparse.py show <text file> [--title <job title>]`: a saved ad's requirement rows in the fit check's shape,
  read only. The title's row first; then each line under a requirements or nice-to-have heading (English, Italian,
  German, Spanish, French, Polish, Turkish), the offer and the tasks left out; an ad with no such heading gives its
  lines that ask years, or name a known term with a word of need or a plus word. Place: nice by its heading or a
  plus word (a trailing `..., German is a plus` its own nice row), must_years when it asks years, else must. Each row
  with its years, the lexicon's terms and domains, and the spoken languages asked. Example: `must_years | 5 | java,
  spring boot | 5+ years of experience with Java and Spring Boot`.
- `data/skills.json`: the lexicon, 184 technologies (kind, family, aliases, a cased form for a name that is also a
  word: Go, Rust, Spring) and 21 domains with their words in several languages. Public knowledge; no person's data.
- `fitbench.py parse [--folds ...]`: `fitparse.py` against the fit check's stored requirement rows, counts only.
  Example: `found 180 of 240 (75%) stored rows; parsed rows that find one 170 of 260 (65%)`.

## [0.111.0] - 2026-12-18

The fit check's bench: the fits measured against what came of them, with no token.

### Added

- `fitbench.py run [--scorer replay|stored] [--settings <file>] [--folds 1-4|0|all]`, read only. replay: the stored
  fits that name their gaps, graded again by `choices.regraded` under the fit settings or a copy's, every grade
  kept: a change of weights, soft kinds or bands judged with no token. stored: the fit check's own grades, and an
  ungraded job's from `regrades.jsonl`. Outcomes come from `hiring.py`. Five outlier rules, fixed before any number
  on a person's records was read, take a job out of every outcome measure: closed, rejected within a day with no
  step, rejected for a place, permit or pay, another role than the posting's, accepted though its title names only
  languages the person has no work use of. Then per grade the jobs, answered, accepted, no answer and the rate; the
  trend; the guard (accepted jobs graded below normal); the score's AUC; the targets (high accepted 20% of answered,
  normal 10%, high 1.5 times normal, no accepted job below normal), each with its count and 95% interval, met or
  missed, beyond chance only when the interval clears it; how far each answered job went against its grade
  (Kendall's tau-b, a permutation p). A job's fold is its id's sha1 mod 5; fold 0 is held out, read once a release.
  Example: `target normal: 2 accepted of 15 answered, 13% (95% 4-38%), 10% wanted: met, not beyond chance`.

### Changed

- `evaluate.regrades`: one reader of `regrades.jsonl`, for `evaluate.py ungraded` and the bench.
  `choices.fit_settings` takes a file's path: the bench's copy.

## [0.110.0] - 2026-12-18

Every count of what came of the applications reads one reader over every store.

### Fixed

- `hiring.py`, new: what came of each sent job, for `evaluate.py grades`, `ungraded`, `track.py replies`,
  `feedback.py silent` and `usage.py report` alike. It reads the live and the archived jobs, and a job's steps from
  PIPELINE and from its application folder's step folders (`01 2026-11-20 Technical interview`, or `02 Final
  interview` with no date). A step folder numbered past the recorded steps is a step the records lack. Before,
  `replies`, `silent` and the usage report counted no step kept only as a folder, and `silent` listed such a job as
  silent. Found on 18 Dec 2026: a count of hiring steps missed most of the jobs that had one.
- A job the person withdrew after a hiring step counts as accepted: the employer took the CV. One withdrawn before
  any step is its own column, `withdrawn`, out of accepted, rejected and no answer; a closed role is `closed`.
  Before, both were counted as waiting.
- One rule for a sent job everywhere: submitted, an applied date, or a PIPELINE entry of its own. Before, `track.py
  replies` counted a submitted job only. `usage.py report` and `stats` count a withdrawal after a step from the step
  folders too. A step folder that cannot be listed is named in one line (`step folders not readable: 1`).

### Added

- `evaluate.py grades` adds the columns `withdrawn` and `closed`, then two lines. Example: `hiring steps: accepted
  12: archived 5, steps only in step folders 2 (3 folders), withdrawn after a step 1` and `no grade with a hiring
  step: 4`.
- `evaluate.py ungraded <n> --steps-first` puts the ungraded jobs with a hiring step first in the grading sample, in
  a shuffled order, and counts the ones a stop leaves out or that have no kept text.

## [0.109.0] - 2026-12-18

A job's link is read and kept only when it is an http or https link.

### Security

- Every script that reads the web (`fetch_jd.py`, `collect_postings.py`, `employer_lookup.py`, `fx.py`) opens
  through `web.urlopen`: http and https only, on every redirect too; a `file:`, `ftp:` or `data:` link raises before
  any request. Before, urllib's own opener read `file:` links, so `fetch_jd.py <job> --posting` on a link an agent
  wrote from an untrusted page (`file:///C:/<folder>/job-search.env`) saved that local file as the posting's text,
  which the letter and form agents read. Medium: it needs a prompt injection; no code runs. Found by a manual review,
  18 Dec 2026.
- A link of another scheme is never kept: `track.py set` and `add` refuse `url=`, `apply_url=` or `other_urls=` of
  one with one line (example: `apply_url= is no web link (file:): only http and https are kept`); `sent` and
  `add --file` leave it out with that line; `sync` keeps no such apply link from a prepared job;
  `collect_postings.py` tracks no posting whose link has one. A link with no scheme is kept as before.
- `fetch_jd.py` neither reads nor hands to Chrome a stored link of another scheme (`left out: <link> is no web
  link`); `--missing` names none on a `chrome |` line.

## [0.108.0] - 2026-12-18

A grading sample leaves out an ad written in a language the person lacks.

### Fixed

- `evaluate.py ungraded <n>` counts an ad mostly written in a language the records do not list under the stop
  `language`, though no line in it asks for one. Seen 18 Dec 2026: a sample picked an ad written in a language the
  records lack. `collect_postings.ad_language`: each sentence is in the language with the most of its frequent
  short words (a word two languages share counts for neither; a tie names none), and the ad is in one language when
  its sentences hold 40 words or more and 3/4 of the words in sentences with a language. Example: an ad in Spanish,
  German, Turkish, Italian, Polish or Portuguese names its language; an English ad with one German line names
  English; two thirds Spanish and a third English names none. Norwegian and Danish share most short words: an ad in
  either is seldom named. The search does not use it.

## [0.107.0] - 2026-12-17

A grading sample of the jobs no fit check judged holds only jobs a fit check reads in full.

### Fixed

- `evaluate.py ungraded <n>` never picks a job a fit check stops on before it reads the ad, and counts each by its
  stop: an employer the records exclude, a place outside the person's (a city, a hybrid office, or no place stated:
  `place unclear`), a title naming only another language, a language the kept text asks that the records do not
  list. A title rule's drop stays in: the sample judges the title rules. No pay stop: the posted pay is in the ad
  alone. Example: `left out, as a fit check stops on them before the ad: 70 (place 60, language 10)`, then `sample 5
  of 50`. Seen 17 Dec 2026: a sample of 5 was skipped for its place, job after job, and measured no fit check.
  Without `<n>` the counts are as before. A file a stop needs that cannot be read (the employer checks, the master
  record, the fit settings) turns that stop off, with one line on stderr.
- `collect_postings.asked_languages` and `language_asked_out`: a language an ad's text asks for: a level in its
  sentence (`C1`, `fluent`, `native German`), or a word that makes it needed in its own comma part (`required`,
  `sehr gute`), and no word there that makes it a plus; "polish" and "romana" only with a level. Example: "Fluent
  German required, English is a plus" asks German; "German is a plus" and "React Native or Flutter" ask none.

## [0.106.0] - 2026-12-17

A job reply in Gmail Spam is found and handled; a place passes under any of its names; one rule says whether a job
keeps its ad text; each new grade keeps when and how it was made; whole days can be kept free of hiring steps;
`offers.py check` shows how each stored join is made.

### Added

- Each mail check also opens Gmail Spam and Trash in the person's Chrome (the connector never shows them): a job
  reply in Spam gets "Not spam" on that message alone and is handled as any mail; one in Trash is named in the digest.
  Nothing else moves and no Gmail filter is made. Setting `spam_replies`: `not_spam` (default) or `list` (named only).
  Example: `from Spam: 1, Acme`. Seen 17 Dec 2026: an application reply sat in Spam.
- Setting `no_step_days`: dates kept free of hiring steps, with commas; booking and the slots a reply offers skip
  them. Example: `profilelib.py set settings.cenk-jobs.no_step_days "2026-12-21" --common --yes`.
- A new grade is stored with its day, the plugin version and how it was made (`graded`: `fit check` in sync,
  `regrade`); the same prep synced again keeps its first stamp. `evaluate.py grades --month` groups by it; a grade
  from before has none (`before 0.106.0`). A job's own `date` is its posting's date, never when it was graded.
- `fetch_jd.kept_text`: a job keeps its ad text when its postings file or its application folder's
  job-description.md (on either layout) holds 300 characters or more, its header left out.

### Changed

- Against a job applied to, a brief and the check after a fit check refuse a job only by a rule on the pair itself:
  the person's word, one job number, or 80% or more alike with the same title. A job the offers file alone makes one
  offer with it (joined through another of its jobs, or held) is one question on the Questions page, as any doubt
  (decided 17 Dec 2026, reversible). Example: `J9 may be the same offer as R1 (applied 2026-10-18): one offer in the
  offers file alone, no rule on the pair itself: asked (...)`.

### Fixed

- A place under another of its names passes every place check: Turkey and Turkiye, Czechia and Czech Republic,
  Praha and Prague, each country and city of `COUNTRY_NAMES` and `CITIES` (the collector's place rule, a page's place,
  a search row's scope, the hires_in rule; the workflow gets the scope with every name). Example: `Remote, Turkiye`
  passes the places `Turkey`.
- `offers.py build` counts a saved text by `kept_text`, and `evaluate.py` grades, sample and ungraded too: three
  counts of one fact (a postings file of any size, 40 words, 300 bytes of either file) are one. An old layout's
  application folder is now read for the comparison too.
- `offers.py check` puts every job the offers file joins to an earlier one in one group, by the rule that joins it to
  its offer's first job today: the person's word, one job number, 80% or more alike with the same title, through
  another job of its offer (a chain), or none (the file alone); with how many sit in an offer with a job applied to,
  and the open jobs a brief refuses that way. Before, its repeat line counted only the search's repost rows, so
  most joins were in no group (seen 17 Dec 2026). Example: `open jobs not sent that a brief refuses as one offer
  with a job applied to: 1; by the rule: through another job of its offer 1`.

## [0.105.0] - 2026-12-17

The title rules are judged on the fit results: refine proposes a title word only when its jobs are clearly worse than
the rest, and writes it only on the person's yes. `evaluate.py` shows the numbers behind each proposal, judges the fit
check on what came of the applications, measures a repeat test's agreement and counts the jobs no fit check judged.
All of `evaluate.py` is read only: it grades nothing, calls no model and writes no record.

### Added

- `evaluate.py words`: each title word's judged jobs, good fits (high, normal) and p, one-sided Fisher exact against
  the rest, clearly worse by Benjamini-Hochberg at 5%; a word too rare to reach 5% is not tested (Tarone). A judged
  job is a graded one, or a fit skip with no gap kind or a title kind; a skip for the place or pay is left out.
  Example: `sales: 20 judged, 0 good, p 0.0089, clearly worse`.
- `evaluate.py rules <file>`: the judged jobs a changed rules file would drop or keep against today's, with their good
  fits and up to 20 titles a side. Example: `dropped by the file 12 (good 0): Sales Engineer; ...`.
- `searches.py rules learn "<word>"`: the person's yes to a proposed title rule: into `no`, with its judged jobs,
  good fits and p. Example: `learned: the title rule "sales" (domain, 20 judged, none good, p 0.0089): in "no"`.
- `evaluate.py grades [--month]`: per fit result (high, normal, long-shot, weak, skip, no grade) the jobs, those with a
  kept text, sent, accepted (a step with a person: call, interview, task, offer), rejected, no answer and waiting, and
  the accepted rate of the answered; then the trend over the grades (Cochran-Armitage, one-sided, scores 3 to 0).
  `--month` adds a row per month of the job's date. Example: `trend over the grades: z 2.10, p 0.018 (answered 30)`.
- `evaluate.py sample [<n>] [--seed <n>]`: job ids for a repeat test, drawn per grade (10 by default) from the
  jobs with a kept text, shuffled, with no grade shown. Example: `sample 37: high 10 of 52, normal 10 of 80, ...`.
- `evaluate.py alpha [<file>]`: Krippendorff's ordinal alpha (skip lowest, high highest) of a repeat test's lines in
  `regrades.jsonl` beside the tracker, per method and model; a job graded once is left out, a run graded again keeps
  its last line. Reliable from 0.80, tentative from 0.667. Example: `fit check, sonnet: 40 jobs, 120 gradings, alpha
  0.815, reliable`.
- `evaluate.py ungraded [<n>] [--seed <n>]`: the jobs no fit check judged, those with a kept text, and those today's
  title rules drop, by rule; with n, n of those with a kept text at random for a fit check, ids only; then their
  grades since, from `regrades.jsonl` (a job's last line): good, and good among those the title rules drop. Example:
  `ungraded 900, with a kept text 120, dropped by today's title rules 300 (no 280, team lead 20)`.
- `regrades.jsonl` is a record name: git ignores it.

### Changed

- `searches.py refine` proposes and writes no title rule: a word with no good fit and clearly worse, one line each,
  at most 3 a run. Example: `title rule proposed: "sales" (20 judged, none good, p 0.0089, domain): yes: searches.py
  rules learn "sales"; no: searches.py rules remove "sales"`. Before, 5 fit skips of one gap kind in 30 days
  learned one with no question.
- A rule learned before that is no longer clearly worse, or was learned on too few jobs to test, is asked about once
  (`--apply` notes the day): `title rule no longer clearly worse: "cobol" (6 judged when learned, too few to test):
  yes takes it out: searches.py rules remove "cobol"`. It stays until the person removes it.
- `searches.py rules remove "<word>"` of a word never learned declines it: never proposed again. A word removed or
  declined before is refused, with nothing written.
- A learned rule keeps its numbers: `learned: "sales" (domain, 20 judged, 0 good, p 0.0089, 2026-12-17)`; one learned
  before keeps its old line, `(domain, 6 skips in 30 days, ...)`.
- With no title rules file, refine's line says `none proposed`.

## [0.104.0] - 2026-12-17

Every job read leaves what a later check of the rules and the fit check needs: its ad text, why it was left out, and
how each hiring step ended. A reserve of the weekly plan limit for interviews, and the letters of a title rule.

### Added

- A posting left out at the list (a title rule, the row's terms or places, a board's level or language) keeps one line
  in `drops.jsonl` beside the records: title, employer, place, rule, the word it matched, search, link, dates. It is
  kept 90 days; the first line of a posting stands; a posting a search takes later loses its line. A line that cannot
  be read goes, with one line: `drops.jsonl: 1 unreadable lines left out`.
- The ad text of every new posting is kept in `postings/`, whatever comes of it (a repeat, an excluded employer, a
  place dropped later): from the board's own answer, else read by `fetch_jd.py` at the end of the search, at most 60 a
  run. A LinkedIn text only Chrome reads is counted, not read. Example:
  `ad texts of left-out postings: 12 kept, 3 only Chrome reads`.
- A held hiring step has a `result`: `waiting`, `passed` or `failed`. The next step makes it passed, a rejection fails
  the last one, and one nobody can tell stays without. The person's word stands: `track.py step J7 set 1
  result=passed`. The steps held before this version keep no result.
- `PREP_ONLY_FROM` (default 90, also when not set; `off` turns it off): from this percent of the week's plan limit,
  search, screening, applying and tuning stop, and only interview preparation goes on, reading the mail for invitations
  and recording included. The session reads the figure before each large step and asks
  `run.py limit <session id> <percent>|none`; an application begun is finished; with no figure the run goes on. The
  person's "go on" counts for that run: `run.py limit <session id> 92 go-on`. Changed by saying so, or
  `choices.py set PREP_ONLY_FROM=85`.

### Fixed

- A title rule, a learned word and a saved search's term match a title whatever its case, accents and Turkish i:
  "gelistirici" matches "GELİŞTİRİCİ". A word of one or two letters, and a class of letters, match as written, so a
  rule for "is" leaves "İş" alone. A learned word is one word in all its spellings, kept in the most frequent one.
- An employer written with "ß" and with "ss" is one employer; two facts that differ only in accents are one;
  `token_report.py --title` finds a session whatever the letters of its title.
- A new comparison that lowers its texts by itself fails the tests (`tests/keep_cases.py own_lowering`).
- `apply-ledger.jsonl` is git-ignored like the other records.

## [0.103.0] - 2026-12-17

Seven faults found on 0.101.0, each fixed with its class, and place names kept out of the learned title rules.

### Fixed

- A place, a title, a term, a skill or an employer is compared in one way everywhere (`jsenv.plain`): any case, accents
  aside, the Turkish dotted and dotless i one letter. Before, a capital dotted I became an i and a combining dot, so a
  posting in the Turkish spelling of Istanbul never matched the person's "Istanbul". The workflow and the two search
  boxes of the dashboard compare the same way.
- A wider scope (a place, a region, a term, a title rule taken out) finds the older postings it lets through: a board's
  open postings are looked at whole, a feed's answer 14 days back, and a LinkedIn row never read, or with a new term,
  starts 14 days back. Before, each read started at the row's last one, so a posting left out once was never seen
  again. An older posting counts only when it passes and is not in the records. For a new place or region on LinkedIn:
  `linkedin.py plan` and `collect_postings.py` with `--since <a day 14 days back>` once.
- The pay figure of a remote job is that of the country it hires in: `pay-by-city.json` is read by city, then country
  (each by any of its names: "Turkey", "Türkiye"), and a general "Remote" figure counts only for a posting that names
  no place. The prompts say the same.
- Years of a skill: the form step names each skill alone (`years: Kotlin`); `track.py sync` asks nothing for a need that
  is a sentence or a list, and names its job: `years not asked: J7: ...`. Before, the first 60 characters of a sentence
  were asked as a skill.
- An optional consent (a talent pool, a newsletter, job alerts, marketing, contact about other roles) is answered "No"
  and is no open point of the person's; one stored before waits for nobody in the queue, the brief and the page. A
  required one still waits, and so does a question ("fact: ...") whatever words it holds.
- `employer_lookup.py`: an item of the same name counts as the employer only with a second sign, its official website
  named in one of the employer's posting links or texts, or given (`Acme --site acme.example`, kept with the lookup).
  Without it the line is `undecided`, nothing is recorded, and the cheap check decides if a posting fits. A lookup kept
  with no website is made again once.
- `searches.py refine` never learns a place's name as a title rule: countries (in English, Italian, Turkish, German,
  French and Spanish, most European ones in their own language too), regions, large cities and every place the
  settings, the searches and the saved jobs name. `searches.py rules` marks one learned before, with its remove
  command; it stays until the person removes it.

### Added

- A title rule that leaves out what a saved search asks for is named with the rule, the search, the term and a title, in
  the search's output and in `searches.py rules`. The rule still counts: the person changes it, or the term. Example:
  `title rule "no" (solution architect) leaves out 2 titles your searches ask for: search 12 "solution architect"`.

## [0.102.0] - 2026-12-16

No offer is applied to twice. A posting is the same offer by its job number, else by the employer, the title and its
level, the team, the place and the text of the role together; before, by the link's number, else the employer and the
title alone, which left out other jobs and missed reposts. Doubt about a job applied to is a question, never a silent
send.

### Added

- `offers.py`: `show <id>` (what a job repeats, and why), `answer <id> same|another|again <earlier id>` (the person's
  word beats every comparison; `again`: apply to the same offer once more, recorded as `repeat_of` when sent),
  `build` (`--apply`: the offer id and job numbers of every job in the records), `check` (counts of what is kept to
  compare with). Example: `J9 repeats R1 (applied 2026-10-03): the same job number`.
- New record `OFFERS` (default `offers.json` beside the tracker): per job its offer id, job numbers, team, the days its
  ad was seen, the person's word and the day its brief was written. No job row changes. Without the file the records
  themselves are compared.
- `track.py sync`: each job of the run's queue is compared with the jobs applied to and the others to send. A proven
  repeat ends (`repost` or `duplicate`); one that may repeat a job applied to waits on one question. A missing text is
  read once from the ad's page.
- `track.py brief` writes no brief for a job applied to, for the same offer as one applied to or one whose brief is out,
  nor for one that may be; exit 1 after the other briefs. The number is read from the job's link, its apply link and
  its prepared link; a hiring system's number stops the job whatever its title or the employer's spelling. A brief
  lists the employer's job numbers applied to before, and an applier that meets one, or "you have already applied",
  stops. A brief with no `--out` is only looked at: it is not "out".
- `questions.py add job same_as=<id>`: "is this the job you applied to?"; "The same job, leave it out" ends it as a
  repost, "Another job" and "The same job, apply again" let it go on, and each is kept.
- `track.py set <id> <status> apply_url=<link>` names the job applied to when the new link shows its number.
- The search keeps the text, job numbers (with Greenhouse's internal job id and the requisition number) and team of
  every new posting, and the text of one left out as a repeat.

### Changed

- The search compares offers after the place and the title. Two teams with one title both go on, and an ad in an
  excluded place no longer hides the same role in a wanted one.
- A fit skip has no 30-day end: the same offer stays out until its requirements or the person's rules change. Other
  jobs of that title are no longer left out with it.
- "Applied twice" on the dashboard and in `records.py check` reads the offer id where both jobs have one.

### Removed

- `reposts.py` as a command (its list by employer and title); it stays a module.

### Not proven

- The two limits (80% and 60% of the role's text alike) were set on made-up ads; `offers.py check` counts real ones.
- Two teams of one employer, place and title whose ads differ by one line, with no team name and no job number, are
  taken for one offer.
- A job applied to with no text kept, posted again under a translated title ("Product Manager", "Responsabile di
  prodotto") and another link, is taken for another job: only its job number would tell.

## [0.101.0] - 2026-12-16

Both pages are refreshed after every mail check, and the Refresh button is gone. Every script was read whole: its
faults are fixed with their class, and code proven unused is deleted.

Whole read: 2026-12-15, 55 scripts, 195 findings.

### Added

- `searches.py mail-done`: stores the time the check ended (`mail.at` in the searches file) and prints `pages behind:
  refresh both`. The dashboard shows `Mail checked: <time>`, so every check, also one that recorded nothing, puts the
  published page behind its records. Example: `pages: behind (dashboard page: mail check 14:05 not on the page)`.
- `run.py finish`: with the dashboard behind its records, `FAILED pages: ...`, a problem of the run and exit 1. The
  hand-off and the unlock still run.
- The Mail session sends its digest after every check; the coordinator refreshes the pages, never Mail.
- The Calendar tab keeps an event a job's step records by its id, whatever its colour. Example: a company's own
  invitation, recorded with `track.py step J7 set 1 event=<id>`.
- `variants.py funnel --session <id>`: a model stage's tokens are that session's agents' alone; without it, every
  session's.

### Changed

- `track.py wait` on a sent job: the job stays `submitted`; only its wait and to-do are written. `signed-in`, the
  question's answer and `todo <id> done` end the wait. `set` refuses a waiting status on a sent job. Example: `wait J7
  needs-person "add your top skills"` after the sending.
- `track.py set`, `end` and `set --file` refuse an ended status on a sent job: its outcome goes through `track.py
  outcome`.
- The shared employer list: a quick check never replaces a full one. A stored finding with no level is a lead, not a
  direct finding.
- A posting skipped for fit keeps its title out for 30 days (`FIT_CACHE_DAYS`), not for good.
- `tune.py winner` leaves the saved LinkedIn rows and the rows the person turned off as they are, and names the latter.
- One figure for a Sonnet fit check, 60,000 tokens (`choices.FIT_TOKENS`): `choices.py` and `tune.py` gave two.
- An employer at a hiring step, or with a second check due, is checked also when all its postings wait in the cascade.
- `init_career_folder.py` on a folder with an env makes only what the env names.
- `cheat_sheet.py --open` keeps its Chrome profile in the user's cache folder, outside the (synced) main folder. The old
  `.cheat-sheet-chrome` folder is named, never deleted.
- A name's sharp s is `ss` in a new file name; files under the older form are still found. Example: `Jane-Gross-CV.pdf`.
- `records.py apply`: a `sent` line of a job the tracker lacks is refused alone (`no job J99 in the tracker`); before, the
  whole file was read as prose and nothing ran.
- `REDACT_FILE`: a line that is neither a comment nor `<regex> => <replacement>` is refused by its number; before, it
  was skipped and its text stayed in every file.
- A `run-due` run is run by the coordinator itself: the scheduled task's text only wakes it.
- The dashboard's run line during a run: `Run started <time>, still running when this page was made`; `Running now` stayed
  on the page after the run's end.
- `fx.py`: rates that cannot be read end with exit 1 (2 stays for a wrong amount).
- `practice.py`: an employer's accents are folded (`muller`; before, `mller`), and a name in another script has its own
  folder. A folder under the older form is used as long as it is the only one.
- `employer.py outgoing`, `merge --from-checks` and the usage report leave out an employer named after the person, and a
  check whose source link holds private text. A two-letter part of the name is masked only as written, never in a link.

### Removed

- The dashboard's Refresh button and its `comments` declaration, `pages.py render --refresh`, and the `requests:` line of
  `run.py turn`. "Refresh the dashboard" in the chat stays.
- Unused: `cost.py context --log`, `workflow_args.py --person`, the workflow's `recheck` and `ties`, and 12 functions,
  constants and parameters nobody read. Example: `trackerlib.collapse_company`.

### Fixed

- Employer records: two sessions' writes no longer lose one check; `decide` keeps the stored verdict right; `outgoing`
  masks every part of the person's name and leaves out what `merge` would drop.
- Fetching: a closed posting's page never replaces the saved text, and no reader is sent to it; a page's declared charset is read; a posting open to
  Europe and the US is not taken as US only.
- Saved searches: a learned rule joins a list-shaped `no` or `need`; two sessions' rule writes are told apart (exit 3);
  `terms add` keeps `ROLE_TERMS`; the mail query starts the day before the last check (Gmail reads a date as Pacific
  time).
- `sessions.py order` with no argument prints the order; before, it cleared it.
- The new layout: a job taken back never loses its prepared file; a file held by another program is waited for, then
  named; archive lines are checked on reading. A split tracker's detail files are written only when the tracker is.
- `logins.py sync` no longer fails on a Workday row named by its host; the latest check's note wins, also when empty.
- The pay mask reads more forms (a range, `gross`, `RAL`, salary words in six languages) and keeps years and counts.
- The screenshot guard also denies the desktop's `app_*` and a linked computer's screenshot tools.
- The exported rows keep an employer whose name holds " - " whole; a calendar file with a bad row is one line.
- `pages.py`: a `pages.json` that cannot be read no longer makes a second dashboard.
- `build_app_folders.py` keeps a folder whose overview names no job.
- The class behind many of the findings, in every script: output in UTF-8 on any console; a whole file written through a
  temporary file and a replace; an unknown option or argument refused by name, nothing written; a file that cannot be
  read is one line.

## [0.100.0] - 2026-12-15

The dashboard's Refresh button works with a local coordinator. Each page declares what it uses, once. A fact with
spaces and a new answer key go through a hand-off line. A skill's years are asked before the application. A held
form survives a site that takes Claude's tab group.

### Added

- `pages.py render`: a `declare: <page> -> read_declaration slug=<slug>, then declare_capabilities with <JSON> added
  to what it holds` line for each page whose capabilities `pages.json` does not note: before an existing page's
  publish line, after a new page's. `pages.py published` notes it. The declarations live in one map in `pages.py`
  (the dashboard: `comments`; the Questions page: its owner-only `db`, `user` and `comments`). Example: the dashboard
  published in 0.99.0 had `comments` undeclared.
- `records.py apply`: `new-fact form_answers.<key>=<value>` makes an answer key the record does not hold
  (`career_view.py set ... --new-key`), the coordinator's only. A held key is refused (a fact line changes it), and
  so is a `<skill>_years` key (years are `years_<skill>`).
- `track.py sync`: one `ask: questions.py add fact "Years of <skill>?" key=years_<skill> job=<id> --new-key` line per
  listed job and `years: <skill>` need the record has no answer for; the search skill runs it. Example: `C++` gives
  `years_cpp`.
- `run.py turn`: with `DASHBOARD_URL`, a last line `requests: read_comments slug=<DASHBOARD_URL>: ...`: the open
  Refresh requests together are one refresh, each replied to and resolved.
- The anchor tab (`references/chrome.md`): from the first held form to the end step, one blank tab of the session
  keeps its group. A held tab outside the group is the person's task (Chrome's tab search, then Add tab to group),
  since no tool moves a tab into a group. An applier names a site whose Apply opened its own tabs
  (`opens own tabs: <site>`), and the session fills it last.

### Changed

- The dashboard's Refresh button: a page wakes only a cloud session, so with no session listening it posts the
  request as a plain comment, which the coordinator reads at its next turn. It still sends to Claude when a session
  listens. Each state and refused call has its own hint, with the call's code. Example: `(code: consent_required)`.
- `records.py apply`: a `fact` line's value is the rest of the line, spaces and brackets kept. Example:
  `fact form_answers.years_cpp=0 (a university course only)` was refused as a bare form. A missing answer key now
  names `new-fact` as its route.
- The prepare step reads the record's `years_<skill>` answers beside the `years_of_experience` line.
- The setup skill and the coordinate skill name the render's `declare:` line and the turn's `requests:` line in
  place of the page watch.

## [0.99.0] - 2026-12-15

A run's report reaches the coordinator even when it does not accept the run's message. LinkedIn's place ids are
found with no typing, and the reader writes its own files. A missing mail date floor is said. A daily read-only
check finds the sites that signed the person out.

### Added

- `logins.py daily`: the site rows to open in today's sign-in check (signed-in, expired or needs-sign-in, with a
  link, not checked today), `<id> | <link>`, and a count line naming the rows with no link.
- `logins.py daily-done <id>=in|out|blocked ...`: one write, note "daily check". `in` gives signed-in. `out` gives
  expired when the row was signed in or expired, else needs-sign-in. `blocked` gives blocked. A wrong pair writes nothing.
- Search's daily run starts with the check: one reader opens each site once with `get_page_text`, with no click,
  form or retry, 8 to 20 s apart.
- `fx.py --on <YYYY-MM>`: the ECB rate of that month's last listed day (its history file); `--step 100`: the typed
  figure rounded up to a multiple of 100 instead of paylib's rule.
- `searches.py mail-done <day> [<message id> ...]` (Cenk, 15 Dec 2026): a completed mail check, stored in the
  searches file's `mail` (`last`, `pending`). `mail-query`'s `after:` is the later of `GMAIL_SINCE` and that day.
  The mails a check left pending, whatever their date, follow on a `pending: <id> ...` line and are read by id.
  An earlier day or an id that is no Gmail id writes nothing.
- The setting `current_salary` (choice, default `pay_rule`; Cenk, 15 Dec 2026): `last_salary` gives a form's
  current-salary field the master record's `preferences.pay.last_salary` (amount, currency, per, gross, until),
  converted to the field's period, then by `fx.py --on <until> --step 100` to its currency at the rate of the
  month the role ended, rounded up to a multiple of 100; `pay_rule` keeps the pay rule's figure. The funnel gets it as
  `currentSalary`; a missing figure under `last_salary` puts the field into needs. Never on CVs, letters or shared
  documents.
- A pay decision has a structured route: a setting key or a master-record pay key. `records.py learn` still refuses
  pay, and its line now names that route.
- The dashboard has a Refresh button (Cenk, 15 Dec 2026). It sends one message to the Claude sessions watching the
  page, as the Questions page's "Send my answers to Claude" does. The coordinator watches the dashboard too: it
  reads the calendar, runs `pages.py render <out dir> --calendar <file> --refresh`, publishes what render lists and
  runs `pages.py published`. The header says "Last refreshed from your job-search folder on <time>": the render's
  time, left out of the page's digest as before, so the same records still give the same digest. `--refresh` lists
  the dashboard to publish even when only that time differs.
- `run.py turn` names the handoffs waiting in the main folder: `handoffs: 2 waiting (run-2026-12-14, ...)`. With
  none waiting there is no line.

### Changed

- The scheduled task's session does no job-search work (Cenk, 15 Dec 2026): it messages the person's coordinator,
  which starts the run and wakes Mail, Search and Apply, and records it with `run.py wake <own id> <coordinator id>
  delivered`. `run.py start --coordinator` (the waker, 0.94.0) and the scheduled takeover of a held lock are gone.
- `run.py wake ... refused "<what the app said>"`: a coordinator not found, or a message not delivered, held or
  refused, writes `handoffs/run-<date>.md` and one Questions page item ("open your job-search coordinator"), and
  prints the fix. A held or refused message is a session in another permission mode: /cenk-jobs:schedule says the
  task runs in the mode of the person's job-search sessions, set by the person.
- The scheduled task's prompt (`run.py prompt`) asks for the wake's three actions only: one message to the
  coordinator, the usage log and one Questions page item, a hand-off file. A task with the older line gets the
  Questions page's "replace it?" at the coordinator's next run (`run.py prompt <file> --session`). A refused wake
  logs a `wake failed` row; with neither the hand-off nor the Questions item written it exits 1.
- A digest or report the coordinator does not accept from Mail or Search is written as `handoffs/mail-<date>.md` or
  `search-<date>.md`.
- `linkedin.py plan`: a row with no geo gets a lookup address, `/jobs/search/?location=<place>`, whose landing
  address holds the geoId. The reader no longer types a place: a page showing another place is `no place`.
- `searches.py set <id> geo=` clears the geo, so the next plan looks the place up again.
- The reader agent has Write. It writes its hand-back to `<row id>.hand.json` (the plan line's file) and a posting's
  extract to the chrome line's file, and returns one line. The run saves the file without reading it.
- The reader takes each card's id and lines from the same card element, in one page script.
- `linkedin.py save` refuses a posting with no title, or one id twice: one line, nothing written.
- An empty `GMAIL_SINCE` is a WARN of the setup check. With no mail check recorded either, `searches.py
  mail-query` says on stderr that it has no date floor. /cenk-jobs:setup asks for the date.
- An expired site is a Do now row whether or not a job waits on it ("Sign in again to <site>"), and in `logins.py
  show --open`.

### Fixed

- The reader's examples gave geoId 103350119 as Rome; it is Italy.

## [0.98.0] - 2026-12-14

The export reads no folder's overview.md, a step is done only by its `done`, and a session's transcript is found by
its id. The run's Gmail search is one printed query that also finds alerts from sites with no saved row. A job
platform's own profile has its page and its pay setting.

### Added

- `searches.py mail-query`: the run's one Gmail query: `-from:me`, the three labels left out, `after:` from
  `GMAIL_SINCE` when set, and any of the keywords, the alert subjects ("job matches", "new vacancies", "new offers",
  "job alert", "jobs for you"), each saved alert row's sender and each login site's mail domain, each once. The
  hiring steps, the prepare and setup skills show it instead of a hand-written query.
- A job-alert mail from a sender no saved row names: Mail leaves it unread for Search, which adds its row and screens
  its leads in the same run.
- The setting `pay_on_profiles` (bool, default false): on a job platform's own profile, Claude keeps or fills the pay
  expectation; never on a CV, letter or shared document. `references/platform-profiles.md`: a platform profile is
  no form; its pay fields by the setting (false: empty, a figure there left as it is); MyGreenhouse overwrites
  education and employment on a CV upload, so both are read again and corrected after it.
- `references/chrome.md`, "Uploads": a field that opens the browser's own file picker (`showOpenFilePicker`) gets a
  hidden file input from one page script, filled by `file_upload`; then a reload and a check. Example: Indeed's
  profile photo.
- A setting choice of the person's is a settings key (`settings.<topic>.<key>` with `profilelib.py set`), never prose
  in CLAUDE.md, a hand-off or a note; a choice with no key is a key request to "Coordinator · workbench". A hand-off
  names a setting by its key.
- `sessions.py` stores the calling session's transcript id (`CLAUDE_CODE_SESSION_ID`) on the row its
  `CLAUDE_CODE_HOST_SESSION_ID` names, or on the coordinator recorded by id, at every call that writes;
  `cost.py context` opens that transcript, and falls back to the title when it has none or the file is gone.
- `migrate_records.py --records-2 --apply` prints the step it leaves: `delete: the Questions page's old documents
  questions and status (ArtifactData), once the new page is published`.
- tests/run.sh: a failing check whose output shows an interpreter crash (exit 139, 0xC0000005, a fatal Python
  error) prints `CRASH (exit 139): the interpreter, not an assertion`, and the last line counts crashes apart
  (`1406 passed, 1 failed (1 crash)`); the records apply checks run with `-X faulthandler`. No retry.

### Changed

- The export with no folders' index, or one that cannot be read: the same rows from the records with no folder
  links, and one line (`the folders' index.json is missing: no folder links on the page -> build_app_folders.py`;
  none when the records hold no job).
  No overview.md is read; the lines `duplicate folders`, `stale folders`, `folder stage` and `<n> steps in PIPELINE,
  <m> in its folder` are gone. A records' view that fails: one line, and no applications or steps on the page.
- Every step row comes from PIPELINE.
- A step is done only by its `done`: a "done" in its how is no longer read by the pages, the plan or the checks.
  `migrate_records.py --records-2` moves it to `done` (the date after the word, else the step's date), on records
  already at 2 too; `records.py check` names such a step with that command.
- A session's title naming an employer is no check line: only `jobs=` links a session to jobs. The state-prefix line
  stays.

## [0.97.0] - 2026-12-12

A good fit reaches preparing by any route: title rules only find and filter. Answers, runs and employer checks follow
one source each. The dashboard's Do now says whose each item is: For you, then For Claude.

### Added

- A LinkedIn reader's `"fit": true` on a posting whose text is one of the person's roles: the title rules and the
  sift's title question pass it; the place, the requirements and the fit check still apply. Example: a "Solutions
  Architect" text whose duties are Java backend design, for the role "java".
- `run.py start` prints a wake line after every start, by hand too: `wake: mail local_ab12; search none: report to
  local_cd34 (...)`.
- `GMAIL_SINCE=YYYY-MM-DD` in job-search.env, optional: the Gmail step's `after:`; empty reads every job-search mail.
  `check_setup.py` warns on a value that is no date.
- The applier's brief has a `years:` line (the record's years line and its `years_<skill>` answers), and `NEED: total
  years` when the line has no total.
- `references/pieces.md` and the handoff check in `references/handoff.md`: moved from the coordinate skill, which
  keeps a pointer to each.
- The dashboard's Do now in two groups: For you, then For Claude (in progress and Claude's next), folded under its
  line with a count until clicked or picked by its chip. Every row: kind, what to do, the application, a Due column
  (`was due <date>` once passed), the link.

### Changed

- `linkedin.py plan` reads due rows oldest first, city or remote alike (remote rows were ranked last and never read
  under the 10-page cap).
- `ROW_TERMS=filter` keeps a title another due row's terms or ROLE_TERMS hold.
- The reader hands back an extract in its own words (title, employer, location, pay, requirements, nice to have,
  duties, how to apply, deadline) instead of the whole text. The search session opens its tab group before the
  first reader (`createIfEmpty`, once more on a failure).
- `questions.py add fact` refuses a key the record already answers, or whose question was answered: a new fact takes
  its own key (`years_kotlin`), `--replace` asks the answered one again.
- `run.py problem` from a session that is not the run's keeps it as `by` on the row; Mail and Search log their
  problems this way.
- The workflow's second employer check follows `employerlib.second_check_due`: the categories `workflow_args.py`
  names as due, and no second check of an undecided finding.
- A login's note no longer decides or blocks its status: `logins.py set` takes any note, and `migrate_records.py
  --records-2` no longer changes a login.
- A step named for a request of documents is a `task` ("Detailed CV requested"); `track.py step add` prints a hint
  when the kind is `other`.
- Chrome: a page that loads in waves (a booking page's slots) is read with `find` and short waits, never a page-wide
  script.
- Every script that adds a to-do names its owner: `run.py`'s ask, `records.py`'s held form and draft, `track.py
  wait` are `owner=person`, also when the same wait comes again on an older to-do; a `working` to-do is always
  `owner=claude` (`owner=person` refused) and stays an In progress row, not Claude's next.
- `migrate_records.py --records-2` also gives a `working` to-do owner claude; on records already at 2, a second run
  changes only those.

### Fixed

- `track.py sync`'s script check no longer reports "an answer has no key" for an answer from outside form_answers.
- A found or pending job with no owner was the person's Do now row ("Waits on you: unknown, ask Claude"), so search
  and apply work read as theirs: it is one Claude's next row now (`queued:noowner`), with its check line.
- `records.py` says "replaced a value" only when an old text was there and differs.
- `linkedin.py messages` and `handled` take a conversation id that ends in "=" or holds "+" or "/".

## [0.96.0] - 2026-12-12

Both pages are rendered by a script from the records: no model writes their content. The records the pages read hold
strict fields, so no reader matches words.

### Added

- `pages.py render <out dir> [--calendar <file>] [--now <ISO time>]`: the dashboard and the Questions page as whole
  HTML files with their data inside, the same bytes for the same records; then `publish: <page> -> publish_files ...`
  or `unchanged: <page>`. `pages.py published <out dir> <page>... [url=<link>]` records a publish. Example:
  `publish: dashboard -> publish_files slug=<DASHBOARD_URL> as=index.html path=<file>`.
- The calendar snapshot: a render with `--calendar` keeps its job-search events (id, title, times, the tag of the
  description) in `dashboard-calendar.json`; one without shows the kept ones.
- `migrate_records.py --records-2 [--apply --session <id>]`: to-dos of kind info or none become todo, a "Claude:" to-do
  becomes owner claude, each step gets its kind (the ones left "other" listed), a rejection that says the role closed
  becomes closed, a signed-in login whose note asks a sign-in becomes needs-sign-in (the dry run lists those login
  ids). A `.bak-<date>` of each file it changes; a second run changes nothing. `check_setup.py` warns while changes are left.
- A step's `kind` (`call`, `interview`, `task`, `test`, `ai-interview`, `offer`, `other`): `track.py step <id> add
  ... kind=`; with none, taken from the name once and stored. A to-do's `owner` (`person`, `claude`).

### Changed

- The dashboard is a plain artifact published from files (title "cenk-jobs · Job applications", icon chart): the
  first render after the update prints a new page; its link goes into `DASHBOARD_URL` and to the person, who deletes
  the old Data page. The Questions page keeps its link and its answers; its questions and status are in the page,
  and the old `questions` and `status` documents are deleted once.
- The writers refuse a loose record: `track.py todo add` a text starting "Claude:" (owner=claude instead), `track.py
  outcome <id> rejected` a reason that says closed or filled (closed instead), `logins.py set` signed-in or connected
  with a note asking a sign-in. Claude's own to-dos (the employer check, a calendar event) are owner claude.
- A calendar event belongs to a job only by its tag or by its id on a step; one with neither is a `calendar:` line.
  Example: `calendar: 2026-12-20 "Acme call" names no job -> add "[job-search: J1]" ...`.
- Do now and the urgent steps read a step's kind, Claude's next a to-do's owner; the actions order ends on the row
  key, a total order.

### Removed

- `export_dashboard.py --uploaded` and `--page`, its `upload:` lines, and its word checks (a rejection that says
  closed, a login note that asks a sign-in, the company names in a calendar title); `questions.py build --page`;
  the to-do kind `info`; `templates/dashboard/datasets.json`.

## [0.95.0] - 2026-12-12

Career facts learned in any session reach the master record at once, and the fit check, letters and reviews read
them. Four lessons of the first standing Search run.

### Added

- `career_view.py learn "<fact>" --source <name>`: a career fact with no key of its own, appended to `learnings` in
  the master record as `{date, source, fact}`; the same fact again is unchanged; over 200 characters, a first-person
  word, a quote or a pay figure is refused. The fit, facts, letter and review parts carry date and fact. Example:
  `learn "Led the move to Kafka at Acme, 2021" --source write-acme`.
- `records.py apply` takes `learn "<fact>" [source=<name>]`, the coordinator's line as a fact is. A sub-session sends
  it by message at once and keeps it in its hand-off; the second apply is unchanged. The schema 1-to-2 migration keeps
  these items and logs only older ones.

### Changed

- A hybrid or on-site posting is judged by its office places alone: remote words, a remote region in its text and a
  remote search row no longer pass it. Example: "Milan, Italy (Hybrid)" with the scope's places Rome is out.
- A second employer check that is due runs even when the full check is under 90 days old: one rule
  (`trackerlib.screen_need`) for `workflow_args.py --screen`, `track.py step` and `employer.py recheck-running`.
  Example: `screened on 2026-12-02: Acme Corp: second check due: defence`.
- A run the coordinator starts itself (by message, or the person's word) begins with `run.py start <own id>
  by-hand`; with no run open, `run.py held`, `problem` and `checks` name that start.
- LinkedIn rows are due on any day, weekends too; other site searches still wait for Monday.

### Fixed

- `logins.py`: the read before a write retries a Windows PermissionError while another writer replaces the file
  (a traceback in the 0.83.0 writers check).

## [0.94.1] - 2026-12-11

The person's coordinator is found by its session id, whatever its title.

### Changed

- `sessions.py set <id> role=coordinator` records the coordinator by id: no row, any title; `sessions.py role
  coordinator` prints it. A new coordinator records its own id at start (/cenk-jobs:coordinate). Example: `sessions.py
  set local_c1 role=coordinator` -> `coordinator -> local_c1`.
- The daily run looks up that id, checks in `list_sessions` that it is there and not archived, and messages it. A run
  that is the day's coordinator records its own id only when none is recorded or the recorded one is archived.
- `sessions.py sync` skips the recorded coordinator by id and keeps its title, and clears one the list shows
  archived; `cost.py context` finds its transcript by that title. The title "Job search coordinator" is the fallback
  only when no coordinator is recorded. A run whose message to the open coordinator failed keeps its task's title.

## [0.94.0] - 2026-12-10

Three standing sessions, Mail, Search and Apply, do the daily work; the scheduled run only wakes them. Every mail the
plugin reads gets exactly one label, and a final mail goes out only after the person's yes on its exact text.

### Added

- `references/standing-sessions.md`: the set-up (once, in a turn the person started), the run as a waker, the
  coordinator's turns on each report, what Mail does and what it passes on, sending, and context.
- `sessions.py set <id> role=mail|search|apply|none` and `sessions.py role <role>` (prints the id, or `none`, exit 1).
  One row a role: a recreated session takes it over. A standing row is never set done or dropped, `stale-handoffs`
  leaves it out, and `sync` names an archived one ("standing session gone: role search (local_ab12)").
- `run.py start <id> scheduled --coordinator <its id>`: the run as a waker when the person's coordinator is open
  (listed, not archived, the run's message to it delivered): no lock, no coordinator role; the "run started" row is
  the coordinator's ("scheduled; waker <id>"), so every problem logged meanwhile is its run's. The coordinator runs
  `checks` and `finish` when Search reports.
- Task kinds `draft` (a mail with the coordinator, its draft in `detail=`) and `send` (a final Gmail draft, with
  `draft=` and `sha=`). `questions.py list task kind=<kind>`, `questions.py close <id> done|read|send` (a draft task;
  prints the mail's label change), `questions.py sha <file>|-` (the hash of the draft read back as one block: To,
  Cc, Bcc, Subject, attachment names, then the body). A send task's Done, or `answer <id> done` for the person's
  own words, is printed under "send" and kept on the task; Mail sends only what `questions.py list task kind=send
  --approved` lists, then `close <id> sent`. A draft task's Done is refused.
- Label `cenk-jobs/Read` (`GMAIL_READ_LABEL`): read, nothing to do (a job alert once its postings are added, a
  matched mail that is no job-search mail, an emailed code once used).

### Changed

- RULES.md: "Messages and emails: drafts; one goes out only after the person's yes on that exact final text (a
  `send` task), sent by the Mail session." Mail sends with the draft id only when the draft read back gives the same
  hash; never a mail that accepts an offer.
- Every job-search mail the plugin reads gets exactly one of Done, Waiting and Read; a mail passed to the
  coordinator gets Waiting and a `draft` task at once. The work search, prepare's step and the Chrome fallback leave
  out all three; Search's alert queries add `-label:"cenk-jobs/Read"` when read. Setup creates the three labels and
  says the Gmail search for the mails never read (`-from:me` and the three labels, with the work terms and alert
  senders).
- The Questions page shows a draft task as "with the coordinator", with no button, and counts only the person's
  items; Do now leaves it out; a send task is a click row.
- `cost.py context` judges by size alone (the coordinator and the standing sessions are kept for days), and adds a
  line for each standing session with a transcript.
- The coordinate skill: two small cases moved to `coordinator-cases.md`, "Small cases".

### Landing steps (the person's word)

- `"env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "35"}` in the job-search folder's `.claude/settings.local.json`.
- The `cenk-jobs/Read` label created in Gmail.

### Tests

- Roles, the waker start, draft and send tasks (refused shapes, list, sha, close, the send line), the page and
  dashboard leaving a draft task out, and the context verdict by size; a text check of the new rules. The older
  context check now keeps a coordinator started before today under the limit.

## [0.93.0] - 2026-12-09

Every browser session closes its tab group's tabs at its end and names the tabs it can no longer reach.

### Changed

- A session keeps a tab list in its own context, one line per tab it or its appliers opened (`<tab id> | <site> |
  <title>`); no file, no script. Each applier's returned block carries its tab as `tab: <id> | <site> | <title> |
  open|closed`.
- The end step, before the final report or hand-off (apply, the search sweep, every sub-session; chrome.md "Tabs"):
  `tabs_context_mcp`, then every tab in the group closed except held `>>>` tabs. The report names each held tab
  with its link, and each listed tab that is neither closed nor in the group as `Stray tab: "<title>", <site>`, for
  the person to close (Chrome's tab search, Ctrl+Shift+A). Strays go in the report only, never on the dashboard.
- A broken group at the end (no group, or none of the listed tabs still open in it): nothing is closed, no
  `createIfEmpty` repair (it opens a new window and group), and every listed open tab is named as a stray. No tool
  can see or close a tab outside the session's group: the tab list is its only trace. A group gone before an
  applier starts: every listed open tab becomes a stray first, then the `createIfEmpty` for that applier.

### Tests

- A text check that chrome.md, the applier, the filling references and the apply and search skills name the tab
  list, the end step, held tabs with their link, strays and the broken-group case.

## [0.92.0] - 2026-12-08

cenk-jobs reads settings only through cenk-base's checked read, and its pages get a plain icon word.

### Changed

- Breaking: cenk-base 0.3.0 or later is required. Its raw `setting()` (deprecated in cenk-base 0.4.0, which a later
  version removes) is no longer called: every setting read goes through `read_setting` with cenk-jobs' key list. A
  cenk-base without `read_setting` cannot be used: each profile read says so, and the setup check's line is `FAIL
  Profile reader (base plugin cenk-base) - cenk-base is not loaded (<path> cannot be used (no read_setting,
  settings_report)): update cenk-base (claude plugin update cenk-base@cenk), then start a new session in Git Bash`.
  Before, such a base was read as before 0.88.0, with the required consent ticked by default; now no setting is
  granted until it is updated (drafts off, no contact channel, no consent ticked).
- The Questions page is published with one plain icon word, `question`, never a favicon or an emoji: an emoji draws
  differently per device (seen: a chart emoji showed as a red falling line on a phone). The dashboard's create
  (`create_from_type`) takes no icon, so it shows the Data type's own. A dashboard is a typed artifact: no tool
  changes the icon of one already made, so the person is told once that only they can change it, on claude.ai
  (RULES/run.md, Dashboard).
- The message for a cenk-base too old to use gives only the cause and the update command, without the install
  advice for a missing cenk-base.

### Tests

- `--uploaded <out dir> index.html` with the plugin's template not readable: exit 1, `dashboard-uploads.json`
  unchanged (the 0.91.0 refusal had no case).

## [0.91.0] - 2026-12-07

A page left on an older template is named at every check until it is written again and recorded.

### Fixed

- The dashboard's `files/index.html` and the Questions page were written again only by hand, on a plugin version
  that changed them, and no script said when that was missed: only an export given the saved page (`--page`)
  compared it, and `--check` is never given it. Seen 7 Dec 2026: a dashboard on the template before 0.86.0 showed its counts
  as a paragraph of plain text. `export_dashboard.py --uploaded <out dir> index.html` (or `questions-page`) now
  records the sha256 of the page's template in `dashboard-uploads.json` (`pages`), and the export and `--check`
  print one page line, at every call, while none is recorded or another is: `the dashboard page is not the
  plugin's template -> write files/index.html from templates/dashboard/index.html (RULES/run.md, Dashboard), then
  export_dashboard.py --uploaded <out dir> index.html`. An install from before 0.91.0 gets the line at its first
  check. The Questions page's line comes only when the questions file exists; with no `dashboard-uploads.json`
  (no page uploaded) neither comes. `run.py turn`: `pages: behind (dashboard page: not the plugin's template)`.
- `--page`'s line is now the same line, ending with the command that records the page. A template the plugin
  cannot read is its own line: `the plugin's <file> is not readable -> install the plugin again`.

## [0.90.0] - 2026-12-07

A record read while another session replaces it waits for that write in every script, not only in recordlib's own
readers; `move_to_profile.py` writes the old private record under its lock; a stopped test run stops.

### Fixed

- A script that opened a record itself (the master record in `career_view.py get` and `answer`, `careerlib.record`,
  `check_setup.py`, `trackerlib.scope_of`, `move_to_profile.py` with PERSONAL_RECORD; `check_setup.py`'s tracker, jobs, pipeline and logins; a tracker's detail
  files in `trackerlib.read_detail`; the questions file in `export_dashboard.py`) read it with `open`: during
  another session's replace on Google Drive for desktop it found no file and said the record was missing or
  unreadable (cenk-base measured 3 of 53 reads during writes, 2 Dec 2026). Each now reads through
  `recordlib.read_json`, which waits for a write under way (0.88.0's `_read`), with the same faults as before
  otherwise. A detail file waits on its tracker's lock, the one its write holds. A lock held for the whole wait
  raises `recordlib.Busy` (an OSError), so each reader says it with its own line and exit: `check_setup.py` a FAIL
  line `being written by another session: run the check again`, the export a warning and no questions, a tracker
  script one line naming the file.
- `move_to_profile.py --remove-old` wrote PERSONAL_RECORD with no lock, through one `<file>.tmp` for every writer, and
  with no retry while Windows held the file. It now writes under the file's lock, its base checked there, through a
  tmp of its own process, the replace tried again for about a second. A file changed since the read, or a lock
  held for the whole wait, is STALE: `not removed from <file>: its write ended (exit 3 ...)`, its backup removed,
  exit 4, as the master record's write already did. Example: `PERSONAL_RECORD: nothing removed (above).` A record
  emptied by the move is deleted under the same lock and base check (before: deleted with neither).
- `tests/run.sh`: a run stopped by INT, TERM or HUP removed its throwaway folder and went on, failing every later
  check (3 Dec 2026). It now ends there, exit 2.

### Added

- `recordlib.read_raw(file, owner=None)` and `recordlib.read_json(file, owner=None)`: a record's bytes or JSON for a
  script with its own lines for a fault; `recordlib.Busy` when another session held the lock for the whole wait.
  owner: the record whose lock covers the file. Example: `recordlib.read_json(detail, tracker_path)`.

## [0.89.0] - 2026-12-03

The fit check runs cheapest first: an excluded employer, the place and the title by script, then a cheap sift and a
requirements check by model, and the full check last, at most `MAX_NEW_PER_RUN` a run. A saved search's terms are
made from the master record for each source, each with its state, and what each term found retires it or keeps it
and teaches title rules; the requirements stage's drops count as its term's skips. A sign-in ask of a posting that
ends comes first, naming the end, and the run closes the job once the end passed.

### Added

- The fit check in stages, cheapest first (`scripts/cascade.py`, RULES.md "The fit check"): a, an employer the
  records exclude (`employer.py check`'s rule, one call `employerlib.check_inputs`), left out before the run's limit
  with code `employer-excluded`; b, the place of every finder's posting (script, agent, by hand, `track.py add
  --file`): its labels, then its saved text's location lines and remote mode, in, out or unclear; c, the title: the
  person's rules and, for a software profile (`work_languages`, or a programming language in the master record's
  skills), a non-software engineering discipline (civil, mechanical, electrical, structural, chemical, HVAC) as a
  no, never a long shot. Example: "Civil Engineer" from an agent, PLACES Rome, profile Rust and Go: left out,
  `fit-hard`.
- The model stages in `workflows/screen-and-prepare.js`: the sift (agent `cenk-jobs:sifter`, Haiku, one call per 50
  postings: an unclear place in, out or unclear, the title go or no), the requirements check (agent
  `cenk-jobs:requirements`, Sonnet at low effort, 10 a call: the requirement lines cut by script, at most 1,500
  characters, against a short fit record; a hard gap drops), then the full check with the requirements check's
  must-haves and gaps. Only a clear no drops.
- `track.py sync <journal> --result <the workflow's result>` records exactly the drops the workflow returns
  (`cascade.drops`: id, stage, reason, why) as fit skips (`fit-hard`, "fit: a hard gap: domain: load calculations
  (requirements check)"); without `--result` it records none and says so in one line.
- A posting that waits keeps its sift and requirements answers on its job (`stage_answers`, both layouts): the next
  run asks neither again for 30 days (d's row: `reused`).
- A funnel row a stage in the usage log (`event` cascade: run, stage a, b, c, b-model, c-model, d or e, in, out,
  dropped by reason, three examples, a model stage's tokens by agent kind from the run's transcripts); `run.py
  finish` prints `cascade: a 412>190 | b 190>120 | c 120>45 | d 45>18 | e 18>6 (2 high)`; a stage a to d that drops
  over 80% of over 50 postings for one reason is one problem row (step `cascade`) with its examples and the fix
  "check the <stage> rule's reason on these examples". `variants.py funnel` logs b-model, c-model, d and e: "cascade
  rows logged: b-model, c-model, d, e".
- `track.py add <id> "<employer>" "<title>" <link> found_by=person`: a link the person sends skips the place, title
  and requirements stages, the repost check, the 30-day fit-skip cache and the employer's application limit; an
  excluded employer still keeps it out, with one line ("your link stays out: K2 | Initech | Civil Engineer |
  employer excluded: ...").
- `found.term` (tracker `found_term`): the search term whose page returned the job, else the row's term its title
  holds, else an agent's `found_term=<term>`. `ends` (both layouts): the posting's end date from its source's field,
  its page's JSON-LD `validThrough`, else a date after "apply by", "closing date" or "deadline" in its text; a date or
  a date-time with its offset. Both job schemas say both.
- A saved search's terms each have a state (`terms` on the row: on, retired by the plugin, removed by the person,
  with by, since and reason); `query` stays the live terms, and a row without `terms` reads as before.
  `searches.py terms <id>` lists them; `terms <id> add|remove "<term>"` is the person's, `retire` the plugin's; a
  term the person removed is never generated or added by the plugin again. Example: `searches.py terms 12 remove
  "go developer"`.
- `searches.py terms <id>|--all --generate [--apply]`: each row's terms from the master record (the CV versions'
  titles split at the middle dot, the profile's past roles, skills by level and recency, the forms engineer/developer
  and lead/team lead), shaped for the row's source within its budget (a page a term: Remote Rocketship, Remotive and
  Workable search 8, Himalayas search 4; LinkedIn's OR query 200 characters; a board's title words 8; an agent row
  5). First line: `from the record: 13 role terms, 3 skills (CV titles 2, past roles 2, skills 3)`. An alert, a row
  off or gone: one line, `search 6 LinkedIn alert: left out (an email alert)`.
- `searches.py add "<site>" --generated [key=value ...]`: a row whose terms come from the record, none asked.
  Example: `searches.py add "Mercor" --generated alert=no`.
- `searches.py rates --terms [<id>]`: per row and term, the jobs found in 30 days, their grades and skips by reason
  code and gap kind; a requirements-stage drop counts with its stage's gap kind. Example: `1 Remotive | "go" (on) |
  found 10 | ... | skipped 10: fit-hard 10; gaps domain 10`.
- `searches.py refine [--apply]`, after the fit results (the search skill, after `employer.py recheck-running`): a
  term with a high or normal fit stays; one with 10 or more graded and none is retired and the row's next generated
  term added (`terms: search 12 "go developer" retired (11 graded, no good fit; mostly seniority) -> "go engineer"
  added`), not generated again for 90 days; a title word in 5 or more skips of one gap kind becomes a learned `no`
  rule (`title rule learned: "sales" (6 skips in 30 days, domain)`), at most 3 a run. `searches.py rules` lists the
  learned rules; `rules remove "<word>"` takes one out for good.
- `track.py ends [--apply]`: a job not sent whose posting's end (`ends`) passed with its sign-in ask open is closed
  (posting closed), one line each; `run.py checks` runs it and logs the step "posting ends".
- A sign-in ask (a sign-in or sign-up task item, a click to-do whose text names a sign-in, account-needed) of a job
  with `ends` is first on the Questions page and in Do now, the soonest end first, its line naming the end (`Sign in
  to Acme's portal: posting ends today 20:00`); within 24 hours of it Urgent on both pages (the Questions page's
  `urgent` chip); past it, the page reads "posting ended".

### Changed

- `MAX_NEW_PER_RUN` (30) limits the full check, not the collector: the search file holds every posting that passes
  a, b and c (`{"cascade": true, "companies": [...]}`), the full check takes the person's links first, then no gap,
  then newest; the rest wait for the next run. The collector prints "45 postings for this run's fit stages; the full
  check takes at most MAX_NEW_PER_RUN=30 of them, the rest wait for the next run"; without `--add` it names how many
  new postings past the limit are not kept (they are in no tracker).
- Stage c's row counts a LinkedIn remote posting with no text saved as waiting (`c 45>40 (5 wait)`), not as passed.
- The person's title rules file reads a list value, its entries a regular expression or a learned rule `{"pattern":
  "surveyor", "reason": "skipped 6 times"}`, as one rule.
- `agents/fitter.md`: for a software profile (RULES.md, The fit check), a non-software engineering discipline is a
  gap of kind domain, never a long shot.
- `searches.py query <id> "<terms>"`: each term it leaves out is removed by the person; `by=auto reason=<why>` is
  the plugin's form (a term left out retired, a removed one refused). `suggest` prints its query commands so.
  Another word after the terms: exit 2 with the usage (was exit 1).
- A row's last live term is never taken off (`terms remove`, `query <id> ""`): one line, exit 1, nothing written
  (`"staff engineer" is the last term of search 2: a row with none searches ROLE_TERMS; searches.py every 2 off
  turns the row off`); refine adds the next term before it retires the last. The plugin's add of a term it retired
  within 90 days is refused; the person's is not.
- A term the person removed on any saved row of a source is never generated for another row of it (one rule,
  `searchterms.removed_terms`, in the seeding, the generator, refine's next term and `tune.py winner`). Example: "go
  engineer" removed on RR Italy is not added to RR Spain; a Remotive row still gets it.
- `tune.py winner --apply`: no term the person removed; a candidate row whose every term he removed is dropped
  (`a remotive row (Remotive) left out: the person removed each of its terms`); added terms on by auto; the learned
  title rules carried.
- `searches.py sites --add` with no ROLE_TERMS: the record's terms. The setup skill asks for ROLE_TERMS only when the
  record gives no term.
- `searches.py rules` names its file relative to the folder (`apply/search-rules.json: ...`), as the other lines do.

### Fixed

- An agent's or a hand-added lead on site outside the person's places, with no remote stated, reached the fit check:
  the place check ran only on postings a script found.
- The postings the row's terms and places left out were counted nowhere: stage b's row counts them.
- A `MAX_NEW_PER_RUN`, `LONG_SHOTS_PER_DAY` or `WEAK_PER_DAY` of digits that are no decimal digits (`²`) passed the
  setting's check and ended `workflow_args.py` in a traceback: refused in one line.
- An employer whose postings all wait for a later run got its screen (and a failure when the screen answered
  nothing): no screen, no verify, no failure.
- `track.py add --file` left an unreadable `ends` out silently: one line with the job's id.
- `init_career_folder.py` after a folder move made every stage folder again: only not-applied/ now (appview.moved).
- `check_setup.py` did not require no-answer/ before a folder move.
- `track.py` imported subprocess a second time inside a function.
- `track.py`'s usage: the `show` and `end <id> <reason>` lines start their descriptions in the usage column.

### Tests

- `# --- 0.89.0: the fit check, cheapest first ---`: 20 checks: stages a, b and c, the person's link, the limit at
  the full check, `--out` without `--add`, a limit of no decimal digits, stage a's one call, a waiting LinkedIn
  posting, the requirement lines, `ends`, `found.term`, the 80% row, the model stages on a stub agent (no model),
  an employer whose postings all wait, `sync --result`, the funnel rows and the cascade line, the answers carried
  and reused, the docs.
- `# --- 0.89.0: generated search terms, the end date ---`: 28 checks: the four fixes; terms with their state,
  add, remove, retire and query; the generator per source, its budgets, a removed term; `add --generated`; `rates
  --terms`; refine (terms, 90 days, title rules); `tune.py winner`; the last term; the plugin's re-add; `rules`'
  path; line widths; the end-date ask on the Questions page and Do now, `track.py ends`, urgent, a click to-do, the
  order across a fall-back night; the docs; the page's rules by node.
- `# --- 0.89.0: the two parts together ---`: 3 checks on one made-up run each: the collector's `found.term` and a
  requirements-stage drop recorded by `sync --result`, read by `rates --terms` and refine (gap kind domain, the
  title rule learned); the collector's `ends` ordering and naming the sign-in ask on both pages; a term removed on
  one row of a source not generated for another.
- Existing checks changed to the new behaviour: 0.34.1 (the collector's line and every posting in the search file),
  0.46.2 (suggest's query commands with `by=auto reason=suggest`), 0.70.0 (`searches.py` opens the store 7 times:
  `rates --terms` and refine). `tests/commands.py`: rows for `track.py add ...
  found_by=person found_term=... ends=`, `set ... ends=`, `track.py ends --apply`, `searches.py terms`, `--generate`,
  `add --generated`, `rates --terms`, `refine`, `rules remove`, `query ... by=auto`; a size in bytes is normalised
  at any number of digits.

## [0.88.0] - 2026-12-02

A run's problems are one row a cause, each with its fix, and what a run holds back is put where the person sees it.
The hiring steps get their own commands (not held, answered, proposed with no date, the calendar event, the first
step's full employer check); LinkedIn is read by a reader agent by each row's place id, and its messages each run;
settings are read through cenk-base 0.3's strict get, with the job-search folder's own layer; the Questions page is
the person's task list. Fixed first: a record read while it is written on a cloud drive.

### Added

- `run.py held <session id> <kind> "<the action held>" why="<cause>" [job=<id>] [employer="<name>"]
  [question="<text>"] [options="a:A|b:B"] [link=<url>] [task=<kind> link=<url>]`: an action a run holds back, of any
  cause (the task's text, a scheduled run, a cost choice, the person's word needed), put where the person sees it and
  logged as one problem (step `held`, keyed by kind, job or employer, and the action: the same action twice in a run
  is one row, two actions of one kind on one job two): with `job=` and no `question=`, a Do now row, the job's to-do
  (`click` with `link=`); with `task=` (sign-in, sign-up, ai-interview, test, message, other) a task item; else a
  Questions page item (`questions.py add general`, options "yes:Yes, do it|no:No, leave it" when none are given).
  Example: `run.py held local_ab12 booking "send the interview slots on the booking page" why="a warned employer"
  job=J7 employer=Acme` prints `held: booking: Do now: J7's to-do; problem logged: 3 in this run`, the to-do "Acme:
  send the interview slots on the booking page (booking held: a warned employer)". A text over its cap (to-do 120,
  question 200) is refused before any write, exit 1.
- `run.py prompt <file> --session <id>`: another prompt is one problem row (step `start`) naming the write actions
  the plugin's line names that its text lacks, read by this version's words (`ACTIONS`), and its question on the
  Questions page: `asked: questions.py add general "The scheduled run's prompt is not the plugin's line; replace it?"
  detail="It lacks: records, ..." ... -> Questions page: q-...`. The row: `the scheduled task's text is not the
  plugin's line; it holds back: records, hand-offs, lessons, schedule keys, title, messages, calendar, prompt, drafts,
  urgent notices, applications, report`. The plugin's line clears it; a file that cannot be read is that row too
  (`the scheduled task's prompt file is not readable (FileNotFoundError): ...`), exit 0. Without `--session`: as
  before (a file not readable: one line, exit 1).
- `track.py step <id> not-held <n> [<date>]`: a past step that never took place keeps its date and gets `not_held`;
  the process stays open for a new date. done, cancelled and not held are one state at a time: the newest written
  stands, the other two go (before, done on a cancelled step kept both). Every reader asks one rule,
  `trackerlib.step_closed`: `records.py check` no longer names it, the overview reads `1. **Call** - 2026-11-29, not
  held`, Hiring steps "Not held"; `records.py q steps`, the hand-off, the cheat sheet, the sessions' dates and the
  archive's sweep take it as closed. Example: `track.py step J7 not-held 1 2026-11-29` prints `J7 step 1 Call: not
  held 2026-11-29`.
- `track.py step <id> answered <n> mail|link|form|portal [<date>]`: the person's answer to the step's message went
  out by that channel (today when no date; a later day is refused): `{"answered": {"by": "link", "date": ...}}`.
  Example: slots sent on a booking page: `track.py step J7 answered 1 link`.
- `track.py step <id> add name="<step>" proposed=yes` with no `date=` or `due=`: a step whose date the employer has
  not set ("slots asked"): `J7 step 1: Interview, proposed, no date yet`; Hiring steps "Proposed, no date yet".
- `track.py step ... event=<calendar event id>` (add and set): the step's calendar event; `set <n> event=` takes the
  to-do "Claude: calendar event for step <n>" off the job, and so does the step's done, cancel or not-held.
- A first hiring step at an employer with no full check in 90 days (its tracker company's `screened`, which `track.py
  sync` writes): `track.py step add` prints `J7: Acme has no full employer check (last: never): run it before the
  step: workflow_args.py --screen "Acme" --out <dir>, the workflow, then track.py sync <journal>` and puts the to-do
  "Claude: full employer check before the step" on the job, once; sync takes it out when the check completes (`J7:
  the full employer check of Acme is done: its to-do taken out`); `run.py finish` logs one problem a job whose to-do
  is still open, and clears it once the check is done. One rule, `trackerlib.screened_on` and `screen_fresh`, read by
  `workflow_args.py --screen` too.
- `run.py checks`' last part, `CALENDAR=auto`: each step with a confirmed date and time from now on (not proposed,
  not closed, its process running; a step of today whose time passed is none) and no event recorded is one line, one
  problem (step `calendar`) and the to-do "Claude: calendar event for step <n>" (once): `calendar: J7 step 1
  "Interview" 2026-12-05 10:00: no calendar event recorded -> look the step up in the calendar by its link and record
  its event's id (track.py step J7 set 1 event=<event id>), else create the event` (the first run names every booked
  step: most have their event, its id not recorded). A row whose step has its event since is cleared at the next
  checks. The list is `records.no_event`; it is no line of `records.py check`, whose lines feed the export.
- `track.py wait <id> needs-person "<what>" question=<question id>`: the wait names the Questions page's question (on
  `waits_on` and its to-do). `questions.py record` ends every wait on the question, found by the question's id on the
  jobs (a question added with no job=, and a task item's Done, end theirs too), with the answer, allow, exclude or
  discuss, in the same save: the to-do out, the job back to the status it waited from (`trackerlib.waited_from`, one
  rule with `track.py signed-in`), both in a history row; `go on with: J7`. An allow while another category still
  excludes the employer ends no wait: `Allowed for Defence industry; Acme Corp stays excluded by Climate.`, the job
  waiting, its to-do kept.
- `searches.py no-page <id> <run start> ["<title>" ...]` and `release <id> "<title>"`: a Remote Rocketship title with
  no page (a 404 or the generic list) is counted once a run on its row (`no_page`, in searches.json); two runs in a
  row hold it: `held: search 146 "principal engineer": no Remote Rocketship page in 2 runs in a row: not fetched; ask
  the person`. The collector asks once: `Search 146: Remote Rocketship has no page for "principal engineer". Give
  other titles, or drop it?` (options `titles:I give other titles|drop:Drop that title`), and fetches and logs it no
  more. `searches.py list` (`| held: "principal engineer" since 2026-12-02`) and `due` (a `held:` line) show it;
  `query` with other terms, or `release`, takes it out. A count that fails is a problem row, `nothing now: the next
  run counts them again`, and the collection goes on; a held title whose question could not be added is released.
- `linkedin.py messages <id>=<time> ...` (`new <id>` or `handled <id>`, then the counts; writes nothing) and
  `linkedin.py handled <id> <time>` (kept in `linkedin-messages.json` beside the tracker; an earlier time changes
  nothing): each run reads the person's LinkedIn messages in their signed-in Chrome
  (`references/sites/linkedin-messages.md`) right after Gmail, handles each new one as a mail, and marks every
  conversation read handled, a sales or network message left as it is too.
- `track.py sent <id> cv=<variant>` with no `letter=`: recorded as sent, as before, and one problem of the run
  (outside a run, a stderr line): `J7: sent with no letter= named: the letter is not on record -> track.py set J7
  submitted "" letter=<the letter file>, or letter=none when none went out`.
- A reader agent, `agents/reader.md` (`cenk-jobs:reader`, Haiku, effort low): reads LinkedIn's search pages and
  posting texts in the person's Chrome; tools Read, ToolSearch and Chrome's tabs_context_mcp, navigate,
  get_page_text, find, javascript_tool (no Bash, no Write). It hands back what it read in one shape, `{"row": 12,
  "place": "Rome, Lazio, Italy", "geo": "103350119", "postings": [{"id", "title", "company", "place", "date",
  "text"}]}`, a `geo: 12 103350119` line, a posting's text alone, or `no place:`, `no geo:`, `no text:`, `blocked:`;
  the session saves it. One at a time in LinkedIn, 8 to 20 s between pages (a page script); 10 pages and 60 texts a
  run, counted by the run.
- `linkedin.py save <hand-back file> --dir <dir>`: a reader's hand-back, checked and written as the row's page
  (`saved: 12 25 cards 9 texts -> <dir>/12.json`); another shape, a row of no LinkedIn search, an id or a geo that is
  no number: one line, exit 1, nothing written.
- `linkedin.py plan --done <n>`: the pages read in this run so far, off the run's 10. Example: after 4 `needs geo`
  lines and 6 pages, `plan --done 10` plans none: `every page of this run is read (10 LinkedIn pages a run)`.
- `searches.py set <id> geo=<digits>`: a LinkedIn row's place id, its search address's `geoId`; `list` shows it
  (`1 LinkedIn Rome | engineer | every 1 days | script | last never | geo 103350119`). Another value, key, row or a
  row of another source: one line, exit 1, nothing written (`geo is LinkedIn's id of a place, digits only: got
  '12a'`). Schema: `geo`, digits.
- `fetch_jd.py --missing <search file>`, before the fit check: each posting of the run's search file with no full
  text saved is fetched once by script and saved as `--posting` saves it, or named for the reader agent, `chrome |
  P1a2b3c4d | https://www.linkedin.com/jobs/view/4123456789/ | <outDir>/texts/P1a2b3c4d.txt`; a saved posting, or
  one unread in the tracker (the collector fetched it this run), is never fetched again. Last line: `missing: 5
  postings without a full text: 2 saved now, 3 for Chrome`. A search file that cannot be read: one line, exit 1.
- `track.py sync`: a job graded unread in two runs in a row, counted by its own reads (its `unread` mark is the open
  run's id, its start in the usage log; outside a run, the day; a full grade takes it away; two syncs of one run count
  once), gets one question, written by `questions.py add job "Acme · Engineer: the posting could not be read in two
  runs. Prepare it unread, or skip it?" job=P1 options="apply:Prepare it unread|skip:Skip it"`, printed `asked:
  job-p1-acme-engineer-the-posting-c -> P1`. Example: unread in the run of 1 Dec, a run on 10 Dec that read other
  rows, unread on 20 Dec: asked. One asked before, open or answered, is asked nothing again. Answered "Prepare it
  unread": prepared, grade unread, `prepared unread (your answer): P1 Acme · Engineer` (`workflow_args.py --search`
  marks it `prepare_unread` and lists it in the args' `unreadOk`; the workflow's grade lets it on; the v2 fit prompt
  takes its variant and letter field from its title and card). `trackerlib.unread_answers` is the one reader of that
  question's answers.
- `cli.child(<script>, *args)`: the one form of a child Python, `[<python>, "-I", "-B", "-X", "utf8", <script>,
  ...]`, in every script that starts one (collect_postings, employer, export_dashboard, migrate_records, questions,
  records, track, tune, workflow_args); the workflow starts its own as `"<python>" -I -B -X utf8`.
- `setting-keys/cenk-jobs.json`: cenk-jobs' key list in cenk-base 0.3's format: `draft_answers` (true or false,
  default false) and `form_facts` (any of birth_date, address, references, criminal_record, relatives, health;
  default none), both permissions that full mode sets (`profilelib.py full --common`, then `--yes`). No key for a
  password, an ID number, a CAPTCHA or an account.
- `questions.py add task "<what>" link=<url> kind=sign-in|sign-up|ai-interview|test|message|other [job=<id>]
  [mail=<message id>]`: the Questions page as the person's task list: each step only they do is a task item, listed
  first ("To do") with its page and a Done button, and in Do now as its own row (a sign-in a click, an AI interview
  or a test a task) with its link, from one record. Their Done is recorded at once; with a mail: `finish (...):
  t-take-acme-s-ai-interview | Take Acme's AI interview | mail 18c2b: cenk-jobs/Done on, cenk-jobs/Waiting off`; a
  wait on it ends. Example: `questions.py add task "Sign in to Acme Careers" link=https://example.com/acme
  kind=sign-in job=J7` prints `t-sign-in-to-acme-careers -> J7`.
- `GMAIL_WAITING_LABEL` (default `cenk-jobs/Waiting`): a job-search message read whose task waits on the person gets
  it and its task item (`mail=`); the Done label only once the task is truly finished, by any channel, and Waiting
  comes off then. The Gmail search leaves out both labels; setup creates both.
- A warned employer's first step booked: `track.py step <id> add` puts one item on the Questions page, never a
  to-do: `Acme Corp: Interview booked (2026-12-05); warned for Defence industry (indirect). Seen, or exclude?`, each
  finding in words with its source. Seen closes it, nothing decided; Exclude excludes the employer as an "Allow, or
  exclude?" answer does. `employerlib.findings` (verdict, asks, warnings) is the one rule for it and the dashboard.
- `references/sites/mercor.md`: Mercor as a source of its own (its explore list in the person's signed-in Chrome,
  `searches.py add "Mercor" "<terms>" alert=no`); a Himalayas link that lands on Mercor is a Mercor posting, never a
  blocked form.

### Changed

- One problem row a source and cause, with its count, every id and one fix: the collector's `no Remote Rocketship
  page: 14 pages of searches 146, 177 and 180 -> searches.py query <id> "<the other titles>" for each` (before, a
  row a page) and `read in part: 2 searches of remoterocketship (12, 14); each stays due` (before, a row a search).
  The lines printed a page or a search are as before.
- Standing lines (`variants.log_lines`, one implementation): a setup check line (`run.py checks`) and a dashboard
  check kind (`export_dashboard.py`) the last run logged with the same key and text are one row of the step, each
  named by its first words, never cut: `setup check: 5 standing warnings: job-search.env repeats the profile; Setting
  draft_answers; career part fit; ... -> check_setup.py`, `dashboard: check lines: 2 standing kinds: no owner 6;
  records 1 -> export_dashboard.py --check --all: each line with its fix`. A new or changed line is a row of its
  own; a standing line fixed is no row. The export's check lines are one row a kind (`check lines: no owner 6`,
  keyed `check: no owner`) in place of one row for all. The first run after this version: the setup lines keep
  their keys and are compared at once (a line this version reworded is new, once); the dashboard's kinds are new
  keys, each one row, once. A usage log that cannot be read: one stderr line (`standing lines not read
  (PermissionError): each line its own row`).
- Every problem row has its fix: each WARN and FAIL line of `check_setup.py` reads `<what>: <fix>` (example: `FAIL
  CVS_DIR - missing: create it, or correct CVS_DIR in job-search.env: <path>`), as do `run.py`'s FAILED rows (`run
  token_report.py --days 1 alone and fix what it says`; a read of the records inside run.py: `run records.py check
  and fix what it says`), a main folder that was away, the usage log's mend, a lock not held, the collector's own end.
- A warned employer: one rule, in `RULES/employers.md`, "What stops an application", pointed to from `RULES.md`: warn
  goes on, a booking included; the warning reaches the person as the Questions page item above and a line of the
  run's report; "discuss" as before.
- The Gmail step takes every job-search mail without the done label, whatever its age: no date window in the search
  (`-label:"cenk-jobs/Done" (interview OR availability OR application OR assessment)`), in the connector's search and
  in Chrome's; an old unlabelled mail is handled as a new one. A message is done when its action is done by any
  channel (`track.py step ... answered`), then labelled.
- Every held action of a run goes through `run.py held` (coordinate and prepare skills); a scheduled run reads its
  task's text at its start with `run.py prompt <file> --session <own id>` (coordinate and schedule skills).
- Usage lines say what the script does with the part left out (behaviour unchanged): `track.py set <id> <status>
  ["<note>"]`, `track.py brief [<id> ...]` (the settings alone), `track.py sync [<journal.jsonl> ...]` (the overrides
  applied, the queue again), `logins.py set <id> <status> ["<note>"]`, `sessions.py order [<id|name> ... | auto]`
  (the order printed), `statusline.py [--out <file>]` (without `--out`: the line printed, no file written; with its
  flags given it never ends other than 0).
- `records.py apply` takes the new step lines (`not-held`, `answered`) and `wait ... question=`.
- `linkedin.py plan`: the signed-in search page, `https://www.linkedin.com/jobs/search-results/?keywords=...&geoId=
  <the row's geo>&f_TPR=r...&sortBy=DD`: no `location=`, no `f_WT` (the page takes neither; a remote row's cards are
  judged by their place, as the other sources'). Each line ends with the row's place, for the reader's check: `12 |
  LinkedIn Rome | <address> | <dir>/12.json | Rome`. A row with no geo: `12 | needs geo | Rome`, no address,
  counted among the 10 pages; then `1 LinkedIn rows need their place id first (needs geo): ...`.
- `collect_postings.py --linkedin`: a card's `id` makes its link (`/jobs/view/<id>/`); "Selected, " before a title
  and " (Verified job)" after it are the page's (`Selected, Backend Engineer (Verified job)` -> `Backend Engineer`).
  A saved page records the place and the geoId it showed; a geo that is not the row's, or with no geo on either a
  place that is not the row's, is not read, one line, the row stays due: `search 4 LinkedIn Milan: not read (4.json:
  the page showed 'Rome, Lazio, Italy', not the row's place 'Milan'); it stays due`. A page of the row's own geoId
  is read, and its place name counts as the row's for its cards: a row München (geo 100000001), its page "Munich,
  Bavaria, Germany": a Munich card passes `PLACES=München`. A page that records neither is read as before.
- `track.py sync`: each job it records unread is a problem row of its own with its link, `not read in full: P1
  https://www.linkedin.com/jobs/view/4123456789/ (no text, linkedin)` (before: one row of counts and ids); its fix
  the Chrome read, or for an asked job `asked on the Questions page: prepare it unread, or skip it`.
- `questions.py record` and `answer`: a job question with a `skip` option is a decision about the job, like one with
  `decline`: "skip" ends the job skipped (`track.py end <id> other`), "apply" puts it under `go on with`; neither
  writes a form answer.
- `workflow_args.py --search`: a job with no `text_file` whose `<id>.md` is in POSTINGS_DIR (saved by `--missing` or
  the reader after the collector wrote the search file) gets it as its text_file.
- The skills search, apply, plan, prepare, setup and write end their report with its Problems (RULES.md,
  "Problems": one line a problem, the step, the line as printed, what was done in its place, the person's fix, or
  `Problems: none`; never a count with samples). Example: `fill: Acme's Workday form timed out twice at the review
  page; held in its tab; press Submit there.`
- The search skill and `references/sites/linkedin-search.md`: the run gives each LinkedIn line to a reader agent and
  opens no LinkedIn page; the reader checks the place beside the result count and sets it in the page's dropdown
  when it differs; the run plans again after the `needs geo` lines with `--done`; `fetch_jd.py --missing` before the
  funnel, its `chrome` lines to a reader. `references/chrome.md`: `javascript_tool` cuts its result at about 1,000
  characters. RULES.md lists the reader among the agents; RULES/tools.md names `searches.py set`, `linkedin.py
  plan`'s lines and `--missing`.
- Chrome is found by CHROME, then the PATH (google-chrome, chrome), then its standard install places (before: the
  install places before the PATH), in one lookup, `build_cv.chrome_of`, which check_setup.py takes too; Google
  Drive for desktop by the PATH (GoogleDriveFS), then its install places.
- hooks/no_screenshot.py: its deny reasons start "Job search · ", printed as UTF-8.
- Settings are read through cenk-base 0.3's strict get, with cenk-jobs' key list and the job-search folder named: a
  value in its `cenk-settings.json` wins over the profile's (a work address, WhatsApp). A stored `true` turns drafts
  on (before, only the text "yes" did, so `true` turned them off); a stored "yes" still reads. `profilelib.py` passes
  the key list and the folder to every command: a setting's `set`, `erase` and `full` say `--common` or `--here`;
  `list` and `full` work through it; `get cenk-jobs form_facts` prints `none` for no item.
- `check_setup.py`: `WARN  Setting draft_answers - not set, so no essay is drafted: ask the person (true: ...), then
  profilelib.py set settings.cenk-jobs.draft_answers true --common --yes (false: off)`, a hint that works as typed;
  the same line for `consent.required_to_apply`; each problem of the settings in the topics cenk-jobs reads, with its
  fix and never its value (`WARN  Setting cenk-jobs.form_facts - holds a value the key does not take (common), so
  reading it fails: set it again ...`). A cenk-base older than 0.3.0: `WARN  cenk-base settings - older than 0.3.0,
  so the settings read as before 0.88.0 ...: update it (claude plugin update cenk-base@cenk), then start a new
  session`; every read as before 0.88.0 until then.
- The applier's brief (`track.py brief --out`): `contact:` names only the allowed channels (`contact.allowed_channels`,
  default email and phone), each with its address, and `preferred=`; `consent: required=yes|no optional=no` from
  `consent.required_to_apply` (unset: no). The applier ticks a form's required consent only with `required=yes`, else
  returns it; an optional consent never; a contact field only by a named channel. Example: `contact: name=Jane Doe |
  email=jane@example.com | phone=+39 06 0000 0000 | preferred=email`.
- The Questions page: the person's tasks first, each with its page and Done; a link in any item's text is a link.
- An applier on a wait page waits about 60 s and reloads once before it reports "blocked"; a challenge that asks
  for an action (a checkbox, a puzzle, a CAPTCHA) is never answered.
- The apply skill makes the session's Chrome tab group (`tabs_context_mcp` with `createIfEmpty`) before the first
  applier: appliers started without one stopped at once.
- A form held for the person's step is a task item with its link and a line of the evening's report, both saying
  "do it tonight, or it is filled again": held tabs do not survive the night. A held form whose tab is gone the next
  morning is filled again by the next run from the records, with no question; its task item stays.
- A search source found signed out (LinkedIn, Himalayas, Mercor) is asked as an apply sign-in: one tab a site, a
  sign-in task item, in the run's first list, not only in Problems.
- LinkedIn messages: a sign-in page, and a message whose task waits on the person, are task items with their link.
- `trackerlib.held_titles`: the one reader of a search row's held titles (`collect_postings.py`, `searches.py`).
- `RULES/employers.md` stays under its 7,000 bytes: the warn rule and the full check said shorter, and "One verdict"
  moved to `RULES/employers-judging.md` (a decision). The coordinate skill stays under 25,000 bytes, its run steps 4,
  5 and 11 and the held paragraph said shorter.

### Fixed

- A record read while it is written on a cloud drive: on Google Drive for desktop a replace leaves a moment with no
  file, and a reader then saw the record's empty default (the dashboard export, `questions.py build`,
  `build_app_folders.py`, `track.py sync`). A read that finds no file while another process holds its lock now waits
  for that write and reads again (`recordlib._read`, which the store's reads and `loginlib.read` use too); with no
  writer, a missing file is missing at once. A write whose base was read as missing ends STALE, exit 3, the file
  unchanged.
- `build_app_folders.py` on a home whose folder move ended (its done marker, `appview.moved_home`) makes no stage
  folder of a sent stage: one the person removed after the move stays gone (before, all six came back at every
  build); a new job gets its fixed folder, as in 0.87.0; `not-applied/` stays for its README.md, the list of the jobs
  not applied yet; a job left in a stage folder makes that one. Before a move, every stage folder as before. Nothing
  deletes a folder: removing the empty ones is the person's own step. `check_setup.py` there requires no stage folder
  but `not-applied/` (before, six FAIL lines, `FAIL  applications/pending - missing: ...` and the others).
- `collect_postings.py`: a Remote Rocketship posting's required language given as a code (`en`, `en-US`) is that
  language (`CODES`, beside the native names): a person who lists English keeps it (before, every such posting was
  left out, `en: a required language the records do not list`); one who lists German alone still leaves it out, in
  the same line.
- `check_setup.py` ends with its count line where it stopped without one: a CV version file named another way is one
  line, `WARN  CV version 1-backend.json - not named '<n> <Variant>.json', so its PDF is not looked for: rename it
  (example: '2 Backend Lead.json')`; a required key left out of job-search.env is its FAIL line alone, each part that
  reads it passed over (before, a traceback).
- `track.py step <id> set <n>` refuses what `step add` refuses, nothing written: a confirmed step left with no date
  (`proposed=no` on a proposed step with none), a name or a date emptied (`J7 step 1: a step keeps its name, and a
  date (or a due date, or proposed=yes while the employer has set none): nothing written`).
- `run.py finish`: a job whose employer is not named gets `name J7's employer in the records (track.py set), then its
  full employer check` as its fix (before, `workflow_args.py --screen ""`); a tracker that cannot be read is a FAILED
  row with its fix (before, no row).
- `run.py checks`: steps that cannot be read are a FAILED row whose fix is a command (`run records.py check and fix
  what it says`).
- A held action whose job's to-dos cannot be read says so on stderr (`run.py: the to-dos of J7 not read (...): a
  to-do may be added twice`); the export's check kinds the same (`check kinds of this run not read (...): a kind gone
  stays logged`); the collector's count of titles with no page the same (`the usage log not read (...): no Remote
  Rocketship title counted in this run`).
- `employer.py check` with no name, `searches.py done <id>` with no `found=` and `searches.py seen` with no link are
  refused, one usage line, exit 1, nothing written (before: `[]`, a search marked read with no count, nothing
  printed). The texts that named `employer.py check` bare name the employer: `employer.py check "<name>"`.
- The `handoffs/` setup line's fix is its own: `WARN handoffs/ holds only hand-offs - 2 other (old-reports/,
  data.csv): move each out of handoffs/, ...; example: a folder old-reports/ to the main folder's archive/` (before,
  the names stood where the fix is read, and its row had none).
- Lesson 261: `track.py step <id> set <n> <key>=` with an empty value takes that key out, any key (a hand edit's
  `feedback=` too): one rule for an empty value; records.py check's shape line for it has a way out by script.
- A question's answer no longer leaves the to-do of its wait in Do now (`wait ... question=`).
- hooks/no_screenshot.py sets stdout and stderr to UTF-8 first: its deny line is whole on a cp1252 console.
- Every child Python runs with -B (no bytecode beside the plugin's scripts) through `cli.child`; workflow_args.py's
  `python` arg is started by the workflow with -I -B -X utf8 (before: -I alone, its output in the console's code page).
- The nine reads of a text file as utf-8 read utf-8-sig: the plugin's own templates, cost table, schemas, manifest
  and workflow (none holds a BOM), and job-search.env in `choices.py set` (its bytes read once, the BOM still written
  back).
- No absolute path in scripts/ but the operating systems' install places of Chrome and Drive, each the last
  fallback on a line marked `check-plugin: allow`; the docstring examples of newlayout.py and variants.py are
  relative (`twin/apply`, `<home>/x.json`).

### Tests

- `# --- 0.88.0: a run's problems and the mail ---`: 27 checks: prompt --session, held, one cause, the held title
  over three runs, standing lines over three runs and the export over two, every row's fix on three made-up homes and
  an AST read of every problem call, an empty value, not held, the ten calls, the step commands, an answer clearing
  its ask, the first step's check, the calendar event, LinkedIn messages, the texts; then the calendar's first run
  and its faults, two held actions on one job, the full check at finish, a usage log not read, the notes, an allow
  while another category excludes, the collector's titles, `step set`'s refusals, `check_setup.py`'s count line, the
  suite's normal form of a path's length, a LinkedIn page of the row's own geoId, a required language as a code.
  Each failed on the tree before its change first.
- `# --- 0.88.0: settings, the task list, five lessons ---`: 16 checks (the key list; strict reads and the folder's
  layer; the setup hint as typed; contact and consent in the brief; an older cenk-base; a task item, its Done, a wait
  ended by its question's id, `run.py held task=`; a warned booking: item, Seen, Exclude; the page's texts and its
  script on a stand-in DOM; the lessons' texts; a record read during a write, a base read as missing ends STALE, no
  writer no wait).
- `# --- 0.88.0: the six warnings, the suite's dates, a posting's text ---`: the hook on a cp1252 console for a
  folder outside cp1252; one child form; no utf-8 read left (each call read with ast) and job-search.env with a BOM;
  Chrome's lookup order; `searches.py set` and its seven refusals; `linkedin.py plan` with and without geo and
  `--done`; the reader's hand-back saved; the collector on made-up cards; `--missing` twice on a made-up search file;
  unread in two runs by the job's own reads (a run between asks, the same run twice does not), prepared unread.
- Existing checks changed to the new behaviour: the searches part (`done` with `found=0`), 0.47.0 (Fit settings'
  line), 0.59.0 (the CLAUDE.md and handoffs lines), 0.60.0 (each problem line with its fix; run.py's command list),
  0.61.0 (not valid JSON), 0.65.0 (Master record shape twice, the schema 2 parts line), 0.82.0 (the collector's rows,
  the export's rows a kind and its name, export2's keyed rows, a setup row's masked fix, a lock that failed, sync's
  row a job), 0.50.3 plan and address, 0.81.0 F13 (`needs geo`), the three child-flag checks, the profile section
  (settings written with `--common`), 0.56.0's brief contact line, 0.81.0's page807.js stand-in DOM. The eight that
  compared with today's date (0.44.1, 0.46.8, 0.59.0, 0.63.0 twice, 0.79.0, 0.85.0, the to-dos) compare with the day
  before their command or today: a run across midnight passes. Changed to this version's behaviour too: 0.55.0 (the
  tracker size line's fix), 0.58.0, 0.71.0 and 0.77.0 (a first step's to-do: one more tracker write), 0.63.0 (the
  workflow's `-I -B -X utf8`), 0.70.0 (run.py's and fetch_jd.py's store reads), 0.73.0 (the stop rule's required
  consent; the reader's screenshot line).
- `# --- 0.87.0: one fixed folder a job ---`: a moved home with its emptied stage folders removed: a build makes
  none again and a new job, sent too, gets its fixed folder; an unmoved one: each removed stage folder made again.
  check_setup.py on it: no line for them; with `not-applied/` gone, one; an unmoved home's missing `closed/`, its
  FAIL as before.
- `tests/commands.py`: the ten owner rows are ordinary (`for the owner: 0 calls`); rows for `run.py held` (and
  `task=`), `prompt --session`, `track.py step not-held|answered|set <key>=|add proposed=yes|set event=`, `wait
  question=`, `sent` with no letter, `searches.py no-page|release|set`, `linkedin.py messages|handled|save|plan
  --done`, `fetch_jd.py --missing`, `questions.py add task`, `profilelib.py list` and `full --common`; skill calls
  for them; the made-up home seeds in/task.md and linkedin-messages.json. A path's length in characters is
  normalised at any number of digits: a case folder one digit longer made `99 characters` into `100` and failed the
  "files new" case of `move_folders.py` now and then. `prompt --session` has no missing-path case: that file is the
  start's row, exit 0.

## [0.87.0] - 2026-12-02

One fixed folder a job: `APPLICATIONS_DIR/<id> <employer> - <title>/` (the id first, cut as the build cuts a name),
made once and never moved or renamed when the job's stage changes; its row's `folder` key names it, on the new layout
always. A run on a real
folder is the person's own step, after a backup and after the dry run's counts were shown to them
(`references/migrate.md`): no skill or run applies the move.

### Added

- `move_folders.py --env <env>`: the dry run; it writes only `<records>/move-folders/`: `map.tsv` (id, kind: move,
  merge, in place or blocked, first, second, to, files, bytes, longest path), `files.tsv` (each file of a job in two
  folders: only in one, in both with the same bytes, with other bytes, or by rule), `links.tsv` (file, line number and
  old path of each line of the person's text files naming a folder that moves; never rewritten). It prints counts
  only: `folders: 17 with a job id; jobs: move 15, merge 1 (2 folders), blocked 0, in place 0; unknown id 0 (stays);
  no job id 0 (stay); files 58; other bytes 4; links to old paths 1 in 1 files`.
- `--cases`: one line a file with other bytes: `case 1: J7 files.tsv line 4: first 16 bytes, 2026-11-20; second 25
  bytes, 2026-11-28`. The person's coordinator session writes `decisions.tsv` from them, a line a case with its
  reason (tab-separated): `J7 notes.md keep-both both edited, on different days`; a case with no line: keep-both,
  the second renamed `notes (from not-applied).md`. A line naming no case, another word, no reason or a case twice:
  one line, exit 1, nothing moved.
- `--apply --session <id>`: every check first (decisions, the map made again equal to the dry run's, every target
  free, every path at most 259 characters), then the coordinator's lock and `move.pending.json`; a job at a time: its
  files counted, a journal line (one write, synced), the renames, every file the plan moved checked at its place (a
  file the person saved under the target meanwhile is counted in one line and stops nothing), a journal line. A run
  cut short goes on from the journal, a line a kill cut short passed over wherever it stands; nothing is deleted or
  written over (a rename onto a name that exists is a fault line). A blocked job is left and named last (`left: J7
  blocked: 3 folders name it`): three folders or more, two names that differ only in case, a name that is a file in
  one folder and a folder in the other, a target name that cannot start with the id, a fixed folder the person
  renamed (never renamed back). Faults go to stderr; exit 0, 1, or 3 (STALE). Last, one write of the rows' keys
  (an archived job's in its archive line, still archived) and the marker `move.done.json`: `folders: moved 15, merged
  1, in place 0; files 58 before, 58 after; folder keys 16 (2 archived)`. A second run: `nothing to move: 16 jobs have
  their folder`, nothing written. A home with no folder gets the done marker the same way.
- After the move a new job gets its fixed folder at once: `build_app_folders.py` makes it and writes its key at the
  end of the build (`folder keys: 1 written (each new job's own folder)`); another session's write since the build
  read the records: `folder keys: not written (STALE: ...)`, exit 3, and the next build finds the folder and writes
  the key.
- `jobstore`: `st.set_folders({id: name})`, one lock, every check before the first file, then jobs.json, then the
  month files. A row's `folder` value of another form is kept in its history (`{"until": <day>, "folder": <old>}`).

### Changed

- `build_app_folders.py`, new layout: a row with a valid `folder` is built in that folder at every stage, marker or
  not (no placing, moving, renaming or stale pass; links go `../` up; the READMEs link `<folder>/overview.md` and say
  a job's folder stays where it is); `index.json` names it by its name alone (version 1). A stage folder left beside
  it: `J7: a stage folder is left beside its fixed folder: move_folders.py merges it`. With no done marker (no move
  ran, or `move-folders/` was deleted) a new job gets a stage folder, and, when rows hold keys, one line says how to
  bring the marker back. Before any move no row holds a key: every byte as before.
- `build_app_folders.py`, `fetch_jd.py` and `cheat_sheet.py` (each writes into a job's folder), while
  `move.pending.json` is there: `<script>: a folder move is under way (apply/move-folders/move.pending.json): nothing
  written -> move_folders.py --apply`, exit 1 (before: no marker existed).
- `export_dashboard.py`: a row's fixed folder wins over the index; the cell is `job-applications/J7 Acme - Engineer`;
  one lags only when gone (its cell then empty, also without an index). `cheat_sheet.py`, `fetch_jd.py`, `track.py
  get J7 folder` and `records.py show` take the fixed folder; when it is gone, each its own "no folder", never a stage
  folder in its place: fetch_jd `J7 NO FOLDER (its folder ... is not there: run build_app_folders.py first)`,
  cheat_sheet its `no keywords.md for step 2 of J7` line, `track.py get` `folder=-`, `records.py show` no `folder:`
  line. While a move is under way the last two give no folder and say so: `track.py: a folder move is under way
  (apply/move-folders/move.pending.json): no folder given -> move_folders.py --apply`. `safe` and `id_in` moved to
  `appview.py`, and the root's own folders of an id (`root_folders`, the find-again rule) live there (one rule each).
- `build_app_folders.py`: a keyed job whose folder the person renamed at the root is built there, its key unchanged,
  no second folder: `J7: its folder is at the root under another name: built there; move_folders.py lists it`; a
  stage folder beside a keyed job, sent or not, one line a job.

## [0.86.0] - 2026-12-02

The dashboard's top panel laid out: its counts as cards, and the last run's problems folded under the run line. A
new stage, No answer: a sent job never answered whose last word is over two weeks old, in the records, the folders
and the dashboard, set by the daily run; the Gmail step records receipt mails.

### Added

- The PIPELINE stage `no-answer` (open: not in `ENDED_STAGE`), on both layouts (`process.stage` on the new one):
  a sent job, never answered (no hiring step, no outcome), whose last word (its sent day, or its receipt mail's
  date, the later) is more than 14 days old. One rule, `trackerlib.no_answer(job, entry, today)` beside
  `WAITING_STAGE = ("pending", "no-answer")` and `NO_ANSWER_DAYS = 14`; no script counts days of its own. Example:
  sent 2026-11-01, no receipt, no step: No answer from 2026-11-16; a receipt mail of 2026-11-10: from 2026-11-25.
- `track.py no-answer [--apply]`: each sent job whose stage the rule changes today, both ways, one line each, then a
  count line; `--apply` writes them in one write of PIPELINE (`jobs.json` on the new layout). Example: `J7: pending
  -> no-answer (last word 2026-11-01)`, then `no-answer: 1 moved`; a newer receipt: `J7: no-answer -> pending (last
  word 2026-11-25)`. An entry that is no object is left out in one line. Jobs that share one process (`same_as`)
  share its stage (the design): its wait counts from the latest last word across them, each one's sent day and the
  receipt, so the newest application restarts it and no job is No answer before its own sent day is 14 days old.
  Example: J1 sent 30 days ago, J2 (same_as J1) 3 days ago: nothing moves; both 30: J1's process moves, J2 with it.
  A process is judged when any of its jobs is sent, on its sent jobs, and moves on the entry that holds it (its
  owner's), also when the owner itself was never sent or is closed: J1 closed, J2 (same_as J1) sent 30 days ago:
  `J1: pending -> no-answer`. `trackerlib.process_jobs` is the one way to a process's jobs, for the move and the
  overview, whose last word is the move's: J1 sent 2026-11-01, J2 sent 2026-11-12: both say `last word 2026-11-12`.
- `run.py checks` calls `track.py no-answer --apply` first, under its lock, logged as the step `no answer` (`2
  moved`); it prints the moved lines and the count, nothing when none moved; a "left out" line is printed as it is
  and never counted (`0 moved`); a failed call is a FAILED line and a problem of the run. The design: checks is
  the run's step after Gmail, which records the receipts and answers,
  and before the folders and the pages, so they show the stage the same day (`run.py finish` comes after the export,
  a day late); `build_app_folders.py` stays a view that writes no record. A session by hand may run it too.
- `track.py received <id> <date> [mail=<message id>]`: an automatic receipt of an application ("we received your
  application"), from the employer or its job site, on its PIPELINE entry, `receipt: {date, mail}`, with the mail's
  own date; one no later than the receipt kept changes nothing; a kept date that is no day of the calendar (a hand
  edit, `2026-13-01`) counts as none: replaced, with one line. Example: `track.py received J7 2026-11-10 mail=18c2a`
  prints `J7 receipt 2026-11-10`. No command kept a receipt before: "a confirmation is recorded" named no record.
  RULES/hiring-steps.md ("Mail") and the prepare skill's Gmail step record each one and label the mail done.
- The folder `no-answer/` ("sent, no answer for 2 weeks"): `build_app_folders.py` moves a job's folder there and back
  as for the other stages; the README counts it and lists it in a table of its own; the overview's status reads
  `sent, no answer for 2 weeks (last word 2026-11-01)`. `init_career_folder.py` makes it; the cheat sheet and
  `fetch_jd.py` look in it.
- The dashboard: the stage `No answer` (`export_dashboard.py` STAGES, the index row `stage:No answer`), its tile `No
  answer (2+ weeks)` beside `Waiting for a reply`, its part of the outcome bar beside the wait in a seventh color
  (violet, light `#6250d6`, dark `#9085e9`; the seven validated in the bar's order with the palette validator,
  light and dark: worst adjacent CVD 9.1 and 8.4, the six's own), its chip in All applications, its pill muted (a
  wait, not the amber "needs action"). Example: the bar reads Moving forward, Waiting for reply, No answer, Not sent.

### Changed

- The header's count sentence is a row of cards in the stage tiles' look (`.ja-tile ja-count`): label above, number
  large, each count once, by its drawing as before, in this order: Urgent (it expires), Answer first, Past due,
  Sign-ins and clicks, Questions, Tasks on a deadline, Other things to do, In progress (wait), Waiting on an employer,
  Claude's next. A card whose number is 0 is greyed (`zero`); the number still says 0. The long explanations stay in
  the Do now tab's note; "Built from your job-search folder on <date>; ..." is one muted line under the cards. The
  tile row below is as it was.
- The run line's drawing (`h-run`) draws the last run's problems too, folded: the line, then a `Show the 25
  problems` button (`aria-expanded`, closed at first; open, it reads `Hide the 25 problems`; a redraw keeps it open
  once opened). Opened: one group a step,
  in the order the steps first come, headed with the step and its count (`Search: 14`), then its lines, oldest first;
  each the problem in normal text and its fix after it in smaller grey text (`.ja-fix`). No problems: the line alone.
  Long words and links wrap inside the panel (`overflow-wrap: anywhere`). The list of its own (`h-problems`) is gone.
- `export_dashboard.py`: each problem row of `index.json` carries its parts beside its label, `step`, `what` and `do`
  (`""` for no fix), from `variants.problem_parts`, which `problem_line` now builds the label from; the label is
  unchanged. Example: `{"key": "problem:2", "group": "problem", "label": "apply: Acme's form asked for a phone
  number", "n": 2, "step": "apply", "what": "Acme's form asked for a phone number", "do": ""}`. A row of an older
  export (its label alone) shows whole under `Other`.
- "The employer answered" is one rule, `trackerlib.answered(entry)`: a hiring step, or a stage other than empty,
  `pending` or `no-answer` (Moving forward, rejected, closed, declined). `questions.py build` and the export (without
  a questions file) ask "Allow, or exclude?" about a discuss employer only then, `feedback.py silent` and `track.py
  replies` count a reply only then. A receipt mail or the No answer stage is no answer: before, a PIPELINE entry
  that had not ended counted as one, and `no-answer` and `received` write such entries. Example: Gamma Inc in
  discuss, its job sent 20 days ago and moved to No answer: nothing is asked; a hiring step added: it is.
- Any answer moves a `no-answer` job on as it moves a `pending` one: `track.py step <id> add` makes either approved,
  an outcome replaces either. A `no-answer` job counts as sent and waiting wherever `pending` does: the export's
  running jobs (a reminder is a date, the job is not ended), `track.py replies` (its `no reply` column),
  `feedback.py silent` (its silence line as it is), `usage.py` (the report names the stage, and the step `no
  answer`). `records.py check` takes the stage and the receipt (the schemas). `check_setup.py` does not ask for the
  `no-answer/` folder: the first build makes it.
- PIPELINE's writers, in its schema, `_about` lines and RULES: `track.py step`, `outcome`, `received` and
  `no-answer`.

### Fixed

- `track.py step`, `outcome` (and `received`): a PIPELINE entry that is no object ended in a traceback; now one
  line, exit 1, nothing written. Example: `N2: its PIPELINE entry is str, not an object: put it right from its last
  good copy (records.py check); nothing written`.

### Tests

- `tests/run.sh` 0.86.0, the top panel: the export of a made-up finished run of fixed dates (three problems of two
  steps, one with no fix) gives each problem row step, what and do and its label as before; a node check runs the
  page's drawings with a
  stub of the runtime and a fake document and reads the tree: the ten cards in their order, a zero one greyed and no
  longer once its count is 1, the dash while not loaded, the style of `zero`, `.ja-fix` and the wrap; the fold closed
  with `Show the 3 problems`, `Search: 2` then `Apply: 1`, each fix in its own grey element; an older export's rows
  whole under `Other: 2`; no problems: the line alone; not loaded: the dash; the export's own `index.json`; a click
  opens it (`Hide the 3 problems`), a redraw keeps it open, a second click closes it; No answer: the tile beside
  Waiting for a reply, the bar's seven parts in order
  with No answer in `s7`, the seventh color in both modes, the chip, the muted pill. Without node: one SKIP line.
- The 0.82.0 check of the dashboard's script reads the run line's drawing (`h-run`) in place of `h-problems`.
- `tests/run.sh` 0.86.0, No answer: the rule on a fixed day (sent 15 days before: No answer; 14: not; a receipt 10
  days before: not; a hiring step: not; and nine more cases, the docstring's example days); on a made-up home, old
  layout and its
  new-layout twin, dates counted back from the day of the run: a dry run lists both jobs past the two weeks and writes
  nothing, `run.py checks` (old) or `--apply` (new) moves them first (its lines, its step row), the stages and
  folders follow, run again nothing moves, the export's `stage:No answer` and the row's stage, `records.py check` with
  no shape line, a newer receipt moves one back, a step moves the other on; `received`: an older receipt kept, a date
  after today, a job not sent, a wrong key, an entry that is no object (step, outcome, received, no-answer): one line,
  nothing written.
- `tests/commands.py`: rows for `track.py received` and `track.py no-answer --apply`.
- `tests/run.sh` 0.86.0, answered and one process: `answered` on nine entries; one process sent 30 and 3, then 30 and 30 days before a
  fixed day; a discuss employer with a finding, its job moved to No answer, then with a receipt: the Questions page
  and the export ask nothing; a hiring step: both ask; `run.py checks` with an entry that is no object and nothing to
  move: the left-out line, `0 moved`; a kept receipt `2026-13-01`: replaced, one line; one process on a made-up home:
  nothing moves, then it moves with its second job; PIPELINE's schema names four writers. The daily checks compare
  the dates their fixture wrote (a run over midnight passes) and take a date after today two days ahead.
- `tests/run.sh` 0.86.0, shared processes: P1 sent 2026-11-01, P2 (same_as P1) 2026-11-12: the move and P1's
  overview both say `last word 2026-11-12`; P1 closed, P2 sent 30 days ago: P1's entry moves to no-answer, P2 with
  it; P2 sent 3 days ago: nothing moves; `usage.py --help` names no-answer among the outcomes' stages.

## [0.85.0] - 2026-12-02

One verdict per employer: on a new-layout folder the person merges with `employer.py one-verdict --apply`, a company's
verdict is the employer records' alone (EMPLOYER_CHECKS), which `track.py`, the workflow's args and the folders read.
Before the merge every command gives the answers and writes the bytes it gave before (C4 aside).

### Added

- `employer.py one-verdict [--apply]` (the person's one-time step, `references/migrate.md`): a dry run prints `one
  verdict: 8 companies; 8 rows: 3 equal, 1 held, 0 found again, 1 never checked, 2 one entry, 0 override, 1 differ`
  (an override name of no company: `8 companies and 1 override name with no company; 9 rows: ...`), then one
  line per listed employer, names and verdict words only (`held | Omega Co | tracker exclude | records none`, `one
  entry | Zeta Labs, Zeta Labs Cloud | tracker exclude, allow | records exclude`, `differ | Kappa Co | tracker allow |
  records exclude`, `found again`, `override`). `--apply`: backups of both files (`.before-one-verdict-<date>.json`),
  EMPLOYER_CHECKS in one save (each held exclusion, its top `one_verdict`; nothing for an override), then jobs.json in
  one save (the merged companies' `verdict`, `decided`, `rule_reasons`, `verdict_history` out, by one helper,
  `employerlib.drop_tracker_keys`, and its own top `one_verdict`); `merged 4; left
  3 (listed above)`. A cut between the two saves leaves jobs.json unmarked and every company its tracker word (every
  reader as before); run again, it finishes. On a merged folder a run lists only the companies that still hold a
  tracker word: `one verdict: 8 companies (4 merged); 4 rows: 0 equal, ...`, the left ones, `nothing to merge`,
  nothing written. A line's tracker word for a company that holds none: `no company`, `merged` or `no word`. The old
  layout, no EMPLOYER_CHECKS, a jobs.json with no employers part, or a `verdict_overrides` value that is no [verdict,
  why] pair (as sync checks it): one line, exit 1.
- `held` in an employer's entry, two kinds: `{verdict: exclude, date, from: screen | tracker, categories}`, an
  exclusion no check carries, or the part of a tracker exclude the records do not carry; `{verdict: discuss, ...}`, the
  middle state below; both: the exclude kind with a `discuss` part `{date, from, categories}`. `decide` reads it after
  the person's whole decision: it stands until the person allows the employer as a whole, or every category it names
  (none named: only the whole allow). Its reason: `held: exclude from the screen of 2026-12-01`. It sets no opinion,
  and the usage report and `merge --from-checks` carry the verdict without any held that counts for the name, its own
  or its group's. Schemas: `held`, the top `one_verdict` of both files; jobs.json's employers name the keys a merged
  company lacks.

### Changed

Which jobs get prepared or checked (each pinned by its check in `tests/run.sh`, section 0.85.0):

- Merged folder, a screen's exclusion on the master record whose checks do not exclude: `track.py sync` writes it into
  the records as held (from screen), so `recheck-running` keeps it excluded and the workflow no longer fit-checks it
  (`workflow_args.py` leaves it out), the Excluded tab lists it ("when screened") and `export_dashboard.py --check`
  names its jobs. Example: `excl-screen:Acme Corp` exclude, defence clear: `check "Acme Corp"` exclude (before: allow
  after `recheck-running`, the tracker exclude). Checks "0.85.0 case 1", "the prepared set" (Tau Co, Upsilon Co).
- The one rule for WHEN a tracker exclude leaves jobs.json (`employerlib.may_take_out`; the merge, `track.py sync`,
  `employer.py decide`'s settle): only onto something that keeps the employer excluded without help from a finding
  (the middle state, (iii), aside), or by this command's own lifting decision: (i) the person's whole exclude in
  force, or their category excludes the exclude's reasons name, each still in force; (ii) a held exclusion that
  stands now (the name's own or its group's), kept and widened by the exclude's own cause (its `rule_reasons`'
  categories, none named for a screen's on the master record), or that cause written as one; (iii) the middle
  state below; (iv) this command is `decide <name> allow <category>`, the category is one the exclude names, and the
  person's allows cover every one it names; and a whole `decide` typed under their whole allow. Else it keeps its
  word, listed `differ` (their whole allow in force; a cause their allows lift). A held that would not stand is never
  written; the merge writes one held per entry, widened also at write time; one helper takes the keys out
  (`employerlib.drop_tracker_keys`, called by the merge and the settle) and its guard asks again: the person's whole
  exclude or an exclude kind that stands (a finding is no reason, the middle state's own condition aside), else the
  keys stay with one line. Examples: Beta Ltd
  (tracker exclude, records discuss) held at the merge: the workflow leaves it out; a screen's exclude beside a
  flagged defence check, then `decide Vexa Co allow defence`: still excluded; Maple Co, a whole allow, a later
  screen's exclude, `exclude climate` then `allow climate`: still excluded; Fir Co, climate allowed before the merge,
  a defence finding cleared after it: still excluded; a unit out on its group's held keeps it with an entry of its
  own, also one marked `--group` (Teak Cloud, Yew Cloud); two names of one employer with no entry at the merge share
  one widened held (Elm Inc, Elm). The held of every group entry that covers a name counts, each judged by its
  holder's own decisions, never a group's that covers the holder (Sumac and Sumac Cloud for Sumac Cloud Labs; Wych
  Cloud's held stands after `decide Wych allow --group`); a unit's own held is lifted only by decisions on the unit
  itself (Hemlock Cloud: `decide Hemlock allow --group` leaves it excluded). The guard checks the reason it is given:
  the middle state only where every category named is excluded by the records now, a lifted decision only where it is
  in force, a whole decision only when typed now. Checks "every row of the table", "a tracker exclude's own cause
  stays held", "a category allow never settles a tracker exclude it does not lift", "the prepared set", "a wrong
  out (a test double)", "no script writes or removes a company's tracker keys".
- Merged folder, the middle state: an exclusion that rests on findings (a tracker exclude whose named categories the
  records exclude by, at the merge, and a rules exclude of sync) leaves a held of verdict `discuss` for those
  categories. Once they no longer exclude it (cleared, taken back by a shared-list update, the rule changed) and the
  person decided nothing since, the employer is `discuss`: its jobs are prepared and sent again, and once one of them
  has a process (it answered with a hiring step, as for any discuss employer) it is on the Questions page, "Allow, or
  exclude?", with the reason `held: was excluded for Defence (tracker, 2026-12-02); that finding no longer excludes
  it: allow, or exclude?` (`employerlib.middle_ask`, read by questions.py and by the dashboard with no Questions
  file; a unit in its group's middle state is asked under the group's name, so the answer lifts it, in the group's
  one ask; a category the holder allowed is asked no more). Their whole
  allow, or their allow of every category it names, lifts it; their exclude excludes. One entry with both kinds: one
  `held`, the exclude kind with a `discuss` part. Example: Rowan Co, defence flagged, merged, then defence clear:
  `check` discuss (before: the tracker's exclude stayed). Checks "every row of the table" (Rowan Co, Olive Co, Oak
  Co, Poplar Co, Quince Co), "a cleared finding gives discuss", "one entry, both kinds", "the dashboard with no
  Questions file", "a unit in its group's middle state", "a group's held never reaches the usage report", "the
  middle state's ask leaves out a category the holder allowed", "a unit's middle state joins its group's own ask".
- Merged folder, `employer.py decide "<name>" allow <category>`: an exclusion that rests on that category alone is
  lifted (the person's own decision), whatever its jobs' archive. Example: Beta Ltd, defence alone (its
  `rule_reasons`), every job archived: `check` allow, its next found job prepared (before: the tracker kept exclude).
  With climate excluded by the person too, or a held exclusion with no category: exclude. Check "0.85.0 case 3". A
  merged company: EMPLOYER_CHECKS alone is written. A company the merge left with a word of that name's keys: each
  is settled, one line and one save of jobs.json, or keeps its word by the rule above; one an override touches is
  never settled: its keys stay, one line (take the override out of the settings, one `track.py sync`, then decide);
  a whole exclude typed on it excludes it at once by the records, its keys wait. An older label's word (`verifying`,
  `incomplete`, `uncertain`: none of `employerlib.ATTACHED_WORDS`) is settled by a whole decision alone: a category
  decision keeps it, one line; sync attaches nothing to a company with such a word whose records say exclude.
  Example: Thuja Co `verifying`, `exclude climate`, `allow climate`: still `verifying`; `decide "Thuja Co" allow`:
  settled.
- Merged folder, `decide <name> exclude <category>` and a later `decide <name> allow <category>` cancel out, per
  category: the employer is back once no category the person excluded is still excluded, `discuss` if another
  category says discuss by their rules, else allowed; a kept tracker word stays kept. Example: Spruce Co, `exclude
  climate`, `allow climate`: allow (before: the tracker's exclude stayed until the whole allow). An exclude that rests
  on their category decision alone leaves no held when a screen result meets it in a sync (Larkspur Co); a screen's
  own exclusion on the master record still does (Lupin Co). Checks "every row of the table" (Spruce Co, Thorn Co,
  Thuja Co, Larkspur Co, Lupin Co; Alder Co: a reason naming a category the person allowed since is no decision).
- Every folder (C4): an entry with no finding (flagged or clear, its own or its group's), no decision and no held
  exclusion is never checked: one made by `limit`, `environment`, `import-tracker`'s unknowns or `recheck-running`
  alone. `employer_lookup.py` looks it up (before: "known") and the cheap check may run; `workflow_args.py` gives it
  no `verdict`; `check --brief` counts it never checked. Example: `limit Initech 3`: `check Initech`
  `"never_checked": true`. Check "0.85.0 case 4".
- The merge and overrides: a company an override touches (TRACKER_SETTINGS' `verdict_overrides` or
  `exclude_overrides` names it, or its keys hold `override`; a `verdict_found` alone is an ordinary key, since sync
  restores it only beside `override`) is never merged and never settled:
  listed `override`, it keeps every tracker key and works as before the merge; nothing is recorded for any override,
  an exclude one included, nor for one that names no company. Examples: Epsilon Co, Kappa Co, Laurel Co and Ash Co
  (an allow over a tracker exclude: taken out of the settings later, the exclude comes back as before), Willow Co,
  Lime Co (a category decide does not settle it), Zed Co (an override taken out of the settings before the merge,
  no sync since: still listed). The person settles one: the override out of the settings, one `track.py sync`, then
  `decide "<name>" <exclude|allow>` or the next `one-verdict`. Checks "overrides at the merge and at sync", "every row
  of the table".
- Merged folder, `track.py sync`: an override naming a merged company unlike the person's decision in force (or with
  none) is applied as before the merge: the company holds its tracker word again, with one line, exit 0; one equal to
  the decision needs nothing. A run whose verdict is stricter than the records' (an exclude they do not give: the
  person's whole allow against a screen's exclusion), or one from an older screen label, keeps the company's tracker
  word too: `one verdict: Acme: kept in jobs.json as exclude (the records say allow): employer.py one-verdict lists
  it`. Where the records are the stricter, they stand (the job is not attached).
- Merged folder (jobs.json's `one_verdict`) whose EMPLOYER_CHECKS is missing, unreadable or holds no marker (put back
  from its backup, an older synced copy): `track.py sync`, `show` and `summary`, `workflow_args.py`,
  `build_app_folders.py`, `export_dashboard.py` and `employer.py decide` and `one-verdict` end in one line, exit 1,
  before any write: `apply/jobs.json says its verdicts were merged on 2026-12-01 (employer.py one-verdict), but
  apply/employer-checks.json holds no one_verdict (a copy from before the merge): put EMPLOYER_CHECKS back from its
  last good copy, or put jobs.json back from its .before-one-verdict backup and run employer.py one-verdict --apply
  again: nothing written` (sync on an unreadable file: its own read's line, as before). `track.py queue` reads no
  verdict and goes on (an unreadable EMPLOYER_CHECKS ends it in its own read's line, as before). jobs.json put back
  from its backup alone: not merged, each company its tracker word, the records stricter or equal (their held
  exclusions). Check "jobs.json's own marker".

Printed words, merged folder only:

- A company's word `clear` prints `allow` (summary, show, sync's `verdicts:` line, company.md's "Screening verdict"),
  so each folder of a merged company is built once more (its fingerprint holds the company's keys).
- `track.py summary`: a merged company's why is the records' excluding reasons (`exclude: Defence (direct): Beta
  makes radar`, the person's decision, or `held: exclude from the tracker of 2026-12-01`), else its screen's hits
  (before: rule_reasons).
- `track.py show`: a found-again company's verdict is the records' (`"verdict": "exclude"`, before null).
- `employer.py check` and `--brief`: the held reason; a job excluded by `--record` for it: `employer excluded: when
  screened`.

### Tests

- A check bound to 1 Dec 2026 failed from 2 Dec on every tree ("0.81.0 documents folders: moves that fail"): its step
  date is 2099-12-01 now.
- Check "no script writes or removes a company's tracker keys outside the listed places": every form (a
  subscript write, pop, del, update, setdefault, either quote, a key from a variable, clear(), a company dict built
  again, update( of a company with any dict), each allowed line by its file and exact text, once; "the tracker-keys
  grep names a line of each form" plants one line of each form in a copy.

### Fixed

- An employer found again with no tracker row (case 2): on a merged folder it comes back with the records' verdict
  (`track.py show`, the attach, the queue); before, a new company had none, and a fit for it was prepared and queued
  although the person had excluded it. Check "0.85.0 case 2".
- An entry nobody checked (case 4): it answered "known", so it was never looked up or checked; now it is never
  checked (above).

## [0.84.0] - 2026-12-01

The write cut between a prep file and jobs.json: a write of jobs.json with other records is one step under one lock,
and a writer that meets a cut write refuses.

### Changed

- `questions.py` (record, answer) and `track.py signed-in` write jobs.json with their other records (QUESTIONS and
  the master record; LOGINS) as one write of the store (`st.save_with(others, ids)`), under the lock of every file
  from the first base check to the release: every base, every check (the changed rows, each other file's change, every
  encoding, the release's own check), then the prep files, jobs.json and the other records, then the release. A
  fault in a check writes no file. Good input gives the same files, bytes, change-log lines, printed lines and exits
  as 0.83.0, on both layouts.
- A write that would replace or take away a job's prep file whose bytes do not give its row's `prep_hash` (a write
  cut between that file and jobs.json, or a hand edit) is refused before any file, exit 1: `REFUSED: apply/jobs.json:
  J7: its prep file holds a change its row lacks (a write cut short, or a hand edit): run the cut command again, or
  records.py prep J7 keep (records.py check)`; several jobs: one line naming each. Taken away: `track.py role`, a row
  left with no prep. Not refused, as before: the same content again (the cut command run again heals it), a prep file
  no row names, a job taken back from the archive, a prep taken away while its file gives the row's hash.
- `questions.py` (answer, record): the same answer to a job's question recorded again keeps the date it was first
  recorded with in the job's prepared answers (before: today's date), so a cut answer run again on another day gives
  the prep file's own content and heals. Example: `{"question": "Can you travel?", "answer": "Yes", "date":
  "2026-11-30"}` stays when `Yes` comes again on 2026-12-01; another answer is written with today's date.
- A fault after the first prep file of a write is one line naming the files already written, never a traceback or
  "nothing written": a prep file held open, `STALE: apply/prep/E1.json cannot be written now (PermissionError; another
  program may hold it open): not written; written: apply/prep/J1.json: run the command again`, exit 3; another fault
  of a prep file or a record's tmp file: `<file>: cannot be written (...): not written; written: ...`, exit 1.
- A run that meets that line runs the cut command again when it knows it; else it logs the line as a problem for the
  person (`run.py problem`), never `records.py prep <id> keep` (`RULES/run.md`).
- `records.py check` names the second way out: `prep: 1 prep file(s) not matching the row's prep_hash: J7 -> a write
  cut short: run its command again, or records.py prep <id> keep; a hand edit: put the file back`.
- `jobstore`: `st.save_with` in place of `st.plan` and `st.saved` (`st.save` is `save_with((), ids)`);
  `recordlib.save_many` is `checked` then `written`, which `newlayout.save` calls around the prep files;
  `recordlib.encodable` is gone (nothing called it but `plan`).

### Added

- `records.py prep <id> keep`: a live job's prep file taken as it is, for a cut write whose command is not known: the
  row's `prep_hash` set to the file's, under the lock, one change-log line naming the id. Example: `J7: prep file kept:
  its row's prep_hash is the file's; a row change of the cut command (a status, a note, a history line) is not there:
  look at the job (records.py show J7)`. Refused in one line, exit 1, nothing written: no live job (an archived one
  too), a row naming no prep file, a file missing or held open, no JSON or not a prep file; `J7: its prep file gives
  its row's prep_hash: nothing to keep`, exit 0. The old layout: `this folder holds no prep files (...): nothing
  kept`, exit 1.

### Fixed

- `questions.py` on the new layout: another session's write of jobs.json between this one's prep files and jobs.json
  ended this one STALE with its prep files written; now the other waits for the lock and this one is whole.
- `questions.py` on the new layout: a refused QUESTIONS or master record (`REFUSED: apply/questions.json: ...`) came
  after the prep files were written; now no file is written. `track.py signed-in` takes the same one write (it
  writes no prep file).

### Not yet

- A command that writes the job with the prep content its file already holds takes the file, whoever was cut: it
  cannot be told from the cut command run again. The file's content is never written over or lost; the cut command's
  row change (a status, a note, a history line) can be. Example: after a cut `track.py set J7 pending "hybrid"
  setup=hybrid`, `track.py set J7 to-apply "planned"` goes on: J7's row takes the file's hash (setup hybrid) and
  to-apply; the cut set's note `hybrid` is not there. `track.py signed-in` writes no prep of its own: it is always
  this case.
- `track.py regrade --apply` stamps the day into a job's prep (`regraded`): cut and run again it heals the same day
  only; a day on it is refused (the line above), and `records.py prep <id> keep` is the way out. Cut after a grade
  change, its run again reads the cut file's grade as the stored one and writes nothing for that job: `records.py
  check` keeps naming it until `keep`.

## [0.83.0] - 2026-12-01

The suite runs every command on bad input: one table of every script's commands, and checks over it that need nobody
to read the code. First noticed: 85 of the 205 faults of 30 Nov were a broken file, a wrong argument, the console's
code page or two writers at once, and none had a test that ran its trigger.

### Added

- `tests/commands.py`: one row a command of every script that runs as a program (a `__main__` line, or `cli.helped`
  or `sys.argv` at its top level: `build_app_folders.py` and `move_to_profile.py` too), its arguments on a made-up
  home, the files it reads, whether it writes and prints; a skip names its reason (`build_cv.py`: needs Chrome). The
  suite fails for a script or a command its `--help` lists with no row, a row's file that is not on the made-up home,
  and a file the row's own call reads that its row does not list (an audit hook on `open`, in `tests/commands.py`).
- Rows for the calls the skills make as they make them, on a made-up home as a first run and as a normal run meet it.
  Example: the search skill's `collect_postings.py --linkedin <outDir>/linkedin --out ... --add` with no LinkedIn
  page saved ends 0.
- Checks over the table, on both record layouts, in parallel on copies of the made-up home: each file a command reads
  missing, empty, cut, with a BOM, not UTF-8, of the other shape or null (a broken file read as an empty answer
  with exit 0 fails too, unless the command names the file); no argument, its last argument dropped, a
  flag last, `--help`, a word for a number or a date, a path that is not there; a cp1252 console with names outside
  it; two writers of each record kind at once, and two takes of the coordinator's lock (alone, before the other
  cases, a minute's lock wait). A failing case is one line:
  `track.py add | TRACKER null | a traceback: TypeError: ...`. The table check lists the 10 wrong calls a script
  takes and the owner keeps (`for the owner: ...`).
- What the checks leave out, for their time (about 7 minutes): the change log's broken copies run on each script's
  first writing command only, the wrong arguments on the old layout only, the cp1252 console on commands that read
  the tracker only.
- Greps over `scripts/`, each with its allowed lines: a whole file written outside `recordlib.write_file`, a person's
  file read or bytes decoded as `utf-8` (not `utf-8-sig`), `json.load` with no `ValueError` caught, a script that
  prints with no `reconfigure`.

### Changed

- The screenshot guard takes every MCP tool named `computer`, `browser_batch`, `computer_batch`, `screenshot` or
  `zoom` (`^mcp__.+__(...)$`): the desktop's screenshot and zoom, a desktop batch that holds one, and the linked
  computer's browser. A session is a job-search session when its folder or its project (`CLAUDE_PROJECT_DIR`), or a
  folder above either, holds `job-search.env`: a session in a scratchpad whose project is the main folder is guarded.
  A call that cannot be read is denied only in such a session (another project's passes); a desktop tool's deny
  names no Chrome tool.
- A CV or letter file built from now on keeps the capitals of a name's word of mixed case: `Jane-McDoe-CV-Backend.pdf`,
  where it was `Jane-Mcdoe-CV-...`; a word in capitals alone is written as before (`JANE DOE`: `Jane-Doe`). No file is
  renamed: `check_setup.py`, `career_view.py cvs` (and so `workflow_args.py`), `appview` and `build_app_folders.py`
  find either form, the new first; `build_cv.py` and `make_letter_pdf.py` build again under the name the folder holds;
  both there: `WARN  Two PDFs for 1 Backend.json - Jane-Mcdoe-CV-Backend.pdf is the older name of ...`. The
  application folders' settings keep the older form while a CV of it is there: no folder is built again for it.
- `questions.py add` (and the build's decision ask) over an answered question opens it again and keeps the answer and
  its date: `"earlier": [{"answer": "allow", "date": "2026-11-20"}]`; the Questions page shows `answered before:
  allow, 2026-11-20` under it. A recorded answer stays on its question in the questions record and reaches only the
  person's own Questions page (a fact the profile keeps, or a personal question: no answer kept, and no earlier
  entry: a note is no answer).

### Fixed

- A record file that is JSON of another shape (a list, null) went on to an AttributeError or a TypeError in 64
  commands: it is one line, exit 1 (`apply/logins.json is no record file (a list at the top, not a JSON object): put
  it right from its last good copy`), through `recordlib.parse_object` in every read of a record (`recordlib.load`,
  the store, `loginlib.read`, the migration's check). recordlib, jobstore, loginlib, migrate_records, check_setup,
  export_dashboard (the questions), career_view (get, answer).
- A record file that is empty, cut or not UTF-8 was a traceback where its reader caught nothing (28 commands): `recordlib.load_or_exit`
  gives the store's line. employer (split, repair-clear, record, own, environment), employerlib, loginlib (track.py
  signed-in, logins.py), questions, sessions, tune (its run files and journals), migrate_records, cost (calibrate).
- A required record file that is not there was a FileNotFoundError traceback in 17 commands (`logins.py sync`,
  `searches.py rates`, `export_dashboard.py`, `fetch_jd.py`, `reposts.py`, ...): `apply/targets.json does not exist:
  TRACKER in job-search.env names no record file`, exit 1 (jobstore).
- A command that ended on a broken file had written another first: `employer.py decide` and `limit` wrote
  EMPLOYER_CHECKS before the tracker's line, `track.py sync` the tracker before EMPLOYER_CHECKS', `workflow_args.py`
  its rules, record parts and jobs files before a stop (now written once every stop has passed, through
  `recordlib.write_file`, its `jobs/` folder made as before). Each reads first.
- A wrong call: `profilelib.py --help` ended in cenk-base's usage line, exit 2; a usage line took the description's
  bracket line under it (`searches.py import <profile.json> [{location, remote, queries}],`, cli); `--from` (saved
  answers in place of every fetch) naming no folder read every source as answering nothing (collect_postings,
  employer_lookup, searches suggest; `--linkedin` with no folder is still no page saved yet);
  `tune.py score` with a journal that is not there was a traceback; `init_career_folder.py` took a flag after the
  folder as the person's name and made the folder.
- A whole file written beside recordlib, through one `<file>.tmp` every writer shared: the env file (`choices.py
  set`, and `cheat_sheet.py`'s key through that one writer, its BOM kept), the export's check lines and uploads, the
  reply feedback log, a letter's write-back: five writes, each through `recordlib.write_file`.
- 46 reads of a file a person may edit took a BOM as text (`encoding="utf-8"`): each reads `utf-8-sig`. Example: a
  master record saved with a BOM was `not readable JSON` for `track.py reopen` and 10 other commands.
- `fx.py` printed with no `reconfigure`; `build_cv.py` with no CV versions folder was a traceback; the migration's
  blocker for files that are no JSON names them (before, `(ids.tsv)` alone).
- `records.py check` names the tracker's rows with no id in one line, their count and each one's employer and title,
  cut, or its place: `shape: tracker: 3 rows with no id: Acme Corp - Engineer; Analyst; jobs[5]` (before, `tracker
  None has no id`, whatever their number).
- `fetch_jd.py <id> --text <file>` takes a posting's text only: a file that is JSON (`--text: s.json is JSON (an
  object), not a posting's text: nothing saved`) or under 300 characters is one line, exit 1 (before, "only 159
  characters found, not saved", exit 0).
- `tune.py` counts the postings of one title whose employers are one employer by `employerlib.same` as one job,
  grouped once over each pool, in chains ("Acme", "Globex" and "Acme (Globex)" are one in any order); two postings
  with no employer name are two (before, the employer's first whole key: two, and one).
- A tracker whose `jobs`, `companies` or a company's jobs is there and no list (a number, true, null) ends in the
  store's line in every reader (`apply/targets.json is no record file (its jobs is null, not a list)`), where each
  reader of the rows ended in a TypeError; `records.py check` names it. A key that is not there is as before.
- A tune run's own files (`run.json`, `round-<n>.json`, `cands-<n>.json`, the pool, a journal) of another shape, or
  held open by another program, an entry of them that lacks its keys (`cands-2.json: an entry lacks found, other,
  unread: put it right, or make it again`; a pool line with no id, `run.json` with no cache), a candidate's row that
  is no object, `statusline.py read` on a status file that is no object or whose `at` is no text, `statusline.py
  --log` on a log whose last line is no object, and `move_to_profile.py` on a master record that is a list: one line
  each, exit 1 for tune, where a traceback ended them; `tune.py score` reads the round before it writes
  `fit-results.json`; `move_to_profile.py --help` prints its text (exit 2 before).
- `questions.py record` names each answer file that is no JSON object (a list, null, cut, empty, not UTF-8, held
  open): `c-cut.json: no answer file (a JSON object with answer): left out`, and records the others; before, a list
  or null read as no answer in silence and the others ended the round in a traceback.
- `records.py state` (the coordinator's hand-off) names a sessions record that is there and broken in place of its
  list: `- apply/sessions.json is no valid JSON (line 1 column 2): put it right from its last good copy`; before, it
  read as `Open sessions (0)`.
- `cheat_sheet.py` writes its two keys (`CHEAT_SHEET_SPOT`, `CALL_MONITOR`) in one write before the page file, and a
  held-open env file says `run cheat_sheet.py again` (before, `run choices.py set again`).
- The screenshot guard's call that cannot be read and names no folder is judged by the hook's own current folder, as
  a readable one: denied in the main folder (it passed before).

## [0.82.0] - 2026-12-01

A run tells its problems: each is logged when it happens, `run.py finish` lists them, the report and the dashboard
carry them. First noticed: a scheduled run met 19 problems and its report named 6 in full.

### Added

- `run.py problem <own id> <step> "<what happened>" [do="<what the person can do>"]`: one usage log row of the open
  run (`variants.log_problem`), each text masked (pay, the home folder as `~`) and cut at 200 characters with
  "...". Example: `problem logged: 3 in this run`; no run open: `no run open: nothing logged`, exit 1; a run
  started over 6 hours ago (it died): `the run started 2026-11-30 19:02 is over 6 hours old: problem not logged`, for
  `run.py problem` and a script's own row alike; an id that is not the open run's session: one more line. A row that
  cannot be logged is one stderr line, `problem not logged (PermissionError): <what>` (`variants.note`).
- Scripts log their own problems in a run: every `FAILED` line of `run.py` (one met before the start row is
  logged right after it; `sessions.py lock` failing too), each WARN and FAIL line of the setup check (its fix as
  the do; one row a line's head, whatever the number of checks, cleared when a later check no longer prints the
  line), `lock not held: another coordinator took the
  lock` or `lock not held: sessions.py lock failed`; `collect_postings.py`'s HELD source, "no Remote Rocketship
  page" (do: `searches.py query <id> "<the other titles>"`), a search read in part, an end by one of its own exits,
  and the new line `saved LinkedIn pages: 1 posting left out by its row's terms: "Product Designer" (row 12)` (a
  posting whose place passes); the export's check lines as one row a run (`check lines: 15: folders not in the
  index 15, no owner 6`; a line counts the job ids it names, else its leading number, else once); `track.py sync`'s
  unread jobs as one row a journal (`not read in full: 17: 8 no text, 9 a summary only; linkedin 6, acmeboard 11:
  P1, ...`). `collect_postings.py`'s last line is its own time: `took 742 s`.
- `run.py finish` prints `problems: <n>` and one line each, oldest first (`- search: HELD jobicy: ... -> searches.py
  release jobicy once it answers again`), or `problems: none` (`problems: not readable (<error>)` for a log that
  cannot be read), before its last line; twice, the same list; the log read without its unreadable lines, so a
  line cut during the run costs neither the list nor the token line. Its sweep in one line, its counts then its
  ids: `archived: 7 jobs (B1, D1, ...); prep files removed: 3 (B1, D1, D2)`, in place of the two lines `archive: 7
  job(s) moved (...)` and `archive: 3 prep file(s) of archived jobs removed, ...`.
- The usage report and `usage.py stats` count problems by step (`"problems": [{"step": "search", "count": 2}]`,
  `Problems logged: search 2, apply 1.`), never their text.
- The dashboard: the run line counts the last run's problems (`Last run 2026-11-30 20:47 to 21:40: finished, 5
  problems.`; none on the "no start recorded" line: the count would be another run's), and the page lists them
  under it (`index.json` rows of group `problem`).
- `run.py prompt`: the scheduled task's text, which names each write action a run takes (the app lets a scheduled
  run take only those), the two it takes after the person's yes with that condition (deleting a calendar event,
  replacing the task's prompt); `run.py prompt <file>`: `prompt: the plugin's line` or `prompt: another prompt`.

### Changed

- The coordinate skill's report: what was sent, then **Problems** (finish's lines as they stand, `Problems: none`),
  what waits, what is next, the links; each funnel count names where the rest went.
- A step that fails, is skipped, cut short, retried or done another way is logged at once (coordinate, RULES.md's
  lesson line, RULES/run.md: each setup WARN and FAIL, every connector row by its own id, the check lines).
- The search skill starts `collect_postings.py` in the background and never pipes it into `tail`.
- A session that starts appliers keeps one tab and calls `tabs_context_mcp` with `createIfEmpty` right before each
  (`references/chrome.md`).
- `collect_postings.py` keeps a posting text a source's answer holds: the description of Himalayas, Himalayas
  search, Workable search, Remotive, RemoteOK, Arbeitnow, Jobicy's `jobDescription`, as `<id>.md` in
  `POSTINGS_DIR`, once (a summary or a text under 300 characters never; a file that exists is never written over:
  a shorter text saved earlier stays). A source's list that is null or no list leaves the search not read and due,
  as before (now by a ValueError of `feed_postings`, before by the TypeError the caller caught); an item that is no
  object is passed over (before, the whole search was not read).
- `EMPLOYER_CHECKS`: a check that `employer.py record --person` writes holds `"by": "person"`, kept when a screen
  records the same finding again.

### Fixed

- `employer.py shared-update` asked about an employer the person excludes at each run (37 asks on 30 Nov): a change
  whose level is unchanged (`flagged direct -> flagged direct`) asks nothing, and the changes of one version that
  keep an excluded employer excluded, judged together, are updates. Example: Acme Arms, excluded, gets a climate
  finding: no ask, recorded; two flagged categories both cleared: asked. A finding the person stated
  (`record --person`) is always asked, never replaced unasked.
- `run.py start` ended in a FileNotFoundError when the main folder was gone for a minute (a Drive drop): while the
  main folder does not exist it looks every 5 s, 120 s at most (`RUN_PY_WAIT`), with one line when the wait begins
  (`the main folder is not there (~/jobs): looking every 5 s, 120 s at most`), then starts and logs `the main folder
  was not there for 55 s`, or ends in one line naming the path, exit 1. A folder without its env file, an env file
  that cannot be read, and a call naming no env file with none around it end at once with jsenv's line.
- Two `run.py start` in the same moment could both start a run: `sessions.py lock` read the lock, then wrote it, and
  both read no holder. Its read, decision and write (lock, unlock, `--wait`, a stale lock taken over) are one step
  under the OS lock (`recordlib.locked` on `.coordinator.lock`): of the starts of two sessions one goes on, the other
  is refused (exit 1), or ends 2 when it reads the winner's start row. Two starts of one session: the open-run check
  again and the start row are one step under the usage log's OS lock: the second ends 2. The main folder keeps
  `.coordinator.lock.lock` (empty, never removed); the take writes `.coordinator.lock.<pid>.tmp`, then replaces.
  The OS lock not had in 10 s: `STALE: .coordinator.lock is being written by another session: run the command
  again`, exit 3. On a disk that takes no file lock the take is a read, then a write, as before. An unlock's remove is
  tried again for a second while a reader holds the file; a stale lock's "taken over" is said after the write.
  `CENK_JOBS_LOCK_PAUSE` (tests) and `CENK_JOBS_LOCK_WAIT` with a value that is no number: no pause, 10 s.
- A start that took the lock and could not write its start row kept the lock (the next start waited 30 minutes):
  it frees it, says its held FAILED lines on stderr, and ends 1.
- One usage log line that is no JSON object (a write cut by a crash) stopped every later `run.py start` (`FAILED
  usage log: not readable (JSONDecodeError): no run started`) until a person mended the file. `run.py start` reads
  the log without such lines, and under the lock, for a start that goes on, moves each to `usage-log.broken.jsonl`
  beside the log (kept; a line among the file's last lines is not appended again), writes the log again without it
  (started over when the log changed between its reads, 3 times), prints `usage log: 1 line that could not be
  read moved to apply/usage-log.broken.jsonl`, logs a problem and starts; a move that fails is the problem `the usage log's unreadable lines could not be moved
  (PermissionError)`, and the run starts. `recordlib.write_file` tries a replace again while the file is held open,
  as a record's write does (`recordlib.retried_replace`). A log that is a folder is one `FAILED usage log:` line,
  exit 1; `usage.py log` on it one line (before, a traceback). The 0.81.1 rule that ends a cut last line before a
  new row lives in the log's one append (`variants.append_row`).
- The usage report counts a problem by one of the plugin's step words; any other word (`run.py problem` takes any
  two) counts as "other".
- `hide` (the home and transcripts folders out of a line) and `projects_dir` are `recordlib`'s, which run.py,
  token_report.py, the export and the problem rows use: a script that logs a problem no longer loads run.py.

## [0.81.1] - 2026-11-30

The follow-ups of the bug hunt: what a fix of 0.81.0 needed in another owner's file, and the faults it listed and
left. First noticed: an archived job with an older fault can be reopened; a part in brackets alone joins no employers.

Whole read: 2026-11-30, 50 scripts, 205 findings.

### Fixed

- A take-back of an archived job (`records.py reopen`, `track.py step`, `track.py set` on it) was refused when its
  archive row held an older fault (`REFUSED: apply/jobs.json: E1 is made submitted with no applied date`): the job
  could never be reopened or changed. Its row is compared with the archive line's (`recordlib.save` and `save_many`
  take `was={id: row}` for ids the file lacks), and only what the command changed is checked, as for a live row.
- Two employers joined by a part in brackets alone ("Acme Recruiting (agency)", "Beta Staffing (agency)") are two
  employers in `records.py check` (an excluded employer's open jobs), `records.py q employer`, `track.py list
  --employer`, the queue's held line and the applied titles of `workflow_args.py` (`employerlib.same`), and in every
  key index of "the same employer": `reposts.py` (a repost, a fit skip), `collect_postings.py`'s twins, `tune.py`'s
  known jobs and `track.py reopen`'s cut list. Their one rule is `employerlib.stored_keys` for a job the index holds
  and `employerlib.lookup_keys` for a posting looked up, the two halves of `employerlib.same`: a job applied at
  "Acme (Globex)" is found by "Globex" and by "Acme", not by "Initech (Globex)", as in 0.81.0; "Beta Staffing
  (agency)" no longer finds "Acme Recruiting (agency)". A re-application pair (`repeat_of`, the dashboard's
  "re-application of") is two sent jobs of one employer by `employerlib.same` with the same title words, the later
  one paired with the first such earlier one, a job already paired among them: "Acme" (R1), "Acme (Globex)" (R2),
  "Globex" (R3) are (R1, R2) and (R2, R3), and `records.py check` asks for `repeat_of=R2` on R3 (before, the first
  sorted key of each name had to be equal, and a paired job was no earlier one). A calendar event or a session's
  title names an employer (`employerlib.named_in`) by a whole key of its name, or by a part in brackets of its name
  that no other tracked employer holds (the same employer under another name is no other: "Globex" and "Acme GmbH
  (Globex)" leave "Globex" to "Acme (Globex)"): "Globex interview" is the event of a job at "Acme (Globex)";
  "agency call" is nobody's while "Acme Recruiting (agency)" and "Beta Staffing (agency)" are both tracked, and Acme
  Recruiting's when it alone is (before, any employer's part in brackets). The title is read as names are read:
  accents folded and dots dropped, so a title with "Müller" names "Müller GmbH" (before, the word was cut at the
  accented letter). tune.py groups the postings of one job by the employer's first whole key; a job
  with no employer name is no known job of a posting with none (before, both had the key ""). The person's saved
  entries were already matched by this rule (names.json's keys are read against each entry's own whole and
  bracket keys).
- A decision covers its category on the dashboard's discuss list and in `usage.py stats` (`waiting_on_discuss`), as
  on the Questions page: a decided category, a flagged check with no source and a second check's `none` are not
  listed. `run.py`'s ask line of a shared-list update that changes two categories asks with both
  (`category=defence,climate`).
- A PIPELINE `same_as` that is a list names no entry: `records.py check` names it (`links: same_as naming no PIPELINE
  entry: J1 (['J3'])`) where it ended in a TypeError; so do the exclusion list, `track.py step` (the job's own entry),
  `build_app_folders.py` and the folders' overview.
- A usage log line cut while written, no JSON object, or not UTF-8 (a byte 0xFF) is left out by
  `export_dashboard.py` and `usage.py` (`due`, `last-run`, `run-due`, `report`), through the one reader `run.py`
  uses, and named once (`apply/usage-log.jsonl: 1 line(s) not a JSON object: left out`); before, a traceback. A
  log saved with a BOM is read. `run.py start` still stops on such a line. `usage.py log` writes its row on a line of
  its own after a last line cut while written (it ends that line first; the row was glued onto it and lost). `run.py`'s
  help shows the lock's beat with its offset.
- `PAY_TABLE` saved with a BOM is read; one that is no JSON object, or no JSON, is one line on stderr naming it
  (`apply/pay-by-city.json: no JSON object of city -> pay figure: no pay table read`), and `collect_postings.py` and
  `tune.py` go on without a table (a list was a traceback, a broken file `{}` in silence).
- `workflow_args.py`: a run that prepares applications with no CV version built stops: `no CV version is built
  (career_view.py cvs lists none): build one with build_cv.py, then run this again; args.json not written`, exit 1. A
  `--list` run and `--screen` alone go on.
- `tune.py` keys a known job by its own title and its prepared one, as `reposts.py` and `collect_postings.py` do (the
  own title alone before); a job whose title has no word (empty, or filler words alone) is no known job of a posting
  with no title word either (before, the two matched); a posting whose place is null is `""` (a traceback in the
  place check before).
- A tracker row with no id (added by hand) is passed over where it ended in a KeyError: `export_dashboard.py`,
  `sessions.py show` and `add`, `questions.py build`, `build_app_folders.py`, `usage.py report`, `reposts.py`,
  `fetch_jd.py`, `logins.py remove` (an account-needed row with no id keeps no login) and `sync`, the sync of the
  logins file, the backlog of `collect_postings.py --out`, and the exclusion list, where an excluded job with no title
  and no id reads `a job with no title`; `records.py check` names it (`shape: tracker None has no id`).
- `export_dashboard.py`: a records' view that ends in its own line prints it, and `records.py check failed (...)`
  prints the check's own line, each with the home folder as `~` and pay figures as `[private]`, as run.py's FAILED
  line (`the records' view failed (REDACT_FILE names ~\jobs\gone.txt, which does not exist ...)`, where
  `(SystemExit)` said nothing); an application whose overview has no company (`#  - Engineer`) has company "" and
  role "Engineer" (company `- Engineer` before); a check that is no object is passed over on the discuss list (an
  AttributeError before).
- `check_setup.py` names a CV's PDF as `build_cv.py` does: the version's name, else the profile's, through
  `job-search.env` (`Jane-Doe-CV-Backend.pdf`, where it looked for `Candidate-CV-Backend.pdf` and warned `No PDF`).
  A profile whose name cannot be read is one line, `WARN  CV file names - the profile's name not read (OSError)
  ...`; another fault ends the script as before.
- A value with a lone surrogate (a JSON escape) is one line naming the file, exit 1, nothing written:
  `apply/logins.json: cannot be written (UnicodeEncodeError: surrogates not allowed at character 41): nothing
  written`; before, a traceback at the tmp's write. On the new layout jobs.json's text is checked before the first
  prep file, also when another file is written with it (`track.py signed-in`, `questions.py`): no prep file is
  written for a refused write. A sweep checks the month files it writes and the index before its first write
  (`archive/2026-11.jsonl: cannot be written ...`, `archive/index.tsv: cannot be written ...`, nothing written; a
  month it leaves as it is is not checked; the index is, from every month); a take-back checks, before jobs.json,
  exactly what its release writes: each month it rewrites (the taken line out; a line that stays, a second line of
  the id and every other line kept) and the index without the taken rows (one line, nothing written; before,
  jobs.json and the prep file were written, then the month's or the index's rewrite failed);
  `records.py check` compares the index with the month files as text and says nothing of writing. The writers
  outside the records' save (the employer records, a detail file, the folders' index, the pay table, the fit
  settings, the answer keys, the lookup cache, the tune cache, the settings line of `cheat_sheet.py`) take the same
  line and leave no tmp file; each writes a tmp of its own process, `<file>.<pid>.tmp` (before, one `<file>.tmp`
  for every writer, so one that failed removed another's), and a killed writer's tmp of the file is removed once a
  minute old.
- `"employers": null` in EMPLOYER_CHECKS or the shared list reads as none in every reader and writer (`employer.py
  check`, `record`, `merge`, `shared-update`, `split`, `repair-clear`); `employer.py check --file` reads a search file
  saved with a BOM, reads a `companies` that is null as none, passes an entry that is no object, and ends a
  `companies` that is a text or an object in one line (`--file: <file> is not a search file (companies is no list)`,
  exit 1).
- `run.py`'s ask line takes the item's categories that are text, else the changes' (`categories: [null]` printed an
  empty `category=`).
- `workflow_args.py`: a sent job with no title adds no empty title to an employer's `applied_jobs`.

## [0.81.0] - 2026-11-30

A bug hunt over every script: eight read-only reviews of all 27,300 lines found 205 faults (11 of them high), each
fixed test first and reviewed again. First noticed: two sessions that write one record at once lose no change (the
operating system's lock, then STALE, exit 3); a record file that is empty, cut, saved with a BOM or held open is read,
or named in one line, never a traceback; a cp1252 console prints `?` where a script ended; a job keeps its application
folder when another job of its name comes or its own name changes; the usage report holds no word of the person's own.

### Changed

- An empty `<file>.lock` now stays beside each record file a script writes, and is never removed (example:
  `apply/targets.json.lock`): the operating system's lock on it, held by `recordlib.save_many`, by every write of the
  new layout's `jobs.json` (a save, the sweep, a take-back, `records.py archive --reindex`) and by `feedback.py`'s
  reply log. A second writer waits up to 10 s, then ends `STALE: <file> is being written by another session`, exit 3:
  run the command again; the same line on the next run is named in the run report. Two writes of one record at once:
  the second waits, then ends `STALE: ... changed since it was read`, exit 3, and no change is lost. A killed writer's
  lock is free at once; a disk that takes no file lock: the write goes on without one. The byte the operating system
  locks lies far past the empty file's end, so a copy, a backup or the sync client can read `<file>.lock` while a
  write holds it (with byte 0 locked, such a read was a PermissionError on Windows).
- New lines of a record write: `STALE: <file> cannot be written now (...): not written; written: <files>: run the
  command again`, exit 3, when another program held the file open for a second (the files named were written; the same
  line every time: the file is read-only); `<file>: cannot be written (<error>): nothing written`, exit 1 (a full
  disk, a read-only folder, a path too long); `written, not logged: <file>` (the file is written, its `changes.jsonl`
  line is missing). `RULES/run.md` names each with what to do.
- `records.py apply`: the ledger row gains `mtime_ns`; a file counts as applied only with the same text and the same
  mtime, so a new file with the same text (the same signed-in line a second time) is applied again, where it was
  skipped; a line the records already hold reads `unchanged`.
- `move_to_profile.py --remove-old` writes MASTER_RECORD through `recordlib` (a change-log row; STALE when it changed
  meanwhile). A STALE or REFUSED write is the new exit 4: `not removed from <MASTER_RECORD>: its write ended ...`,
  PERSONAL_RECORD still done, the summary ending `MASTER_RECORD: nothing removed (above).`
- `names.json` gains `older_form` (`{"names": [...], "not_same": [...]}`): the keys and not-same pairs written before
  this release, read in their own form. A read never rewrites the file; the first save adds the field; an alias or a
  not-same pair given now is written in today's form and holds.
- A decision that names a category covers that category; one with none covers the employer (`employer.py decide`, the
  exclusion check, the Questions page's text). A page answer decides each category its question lists, and a decided
  category is not asked again; `questions.py add decision` takes `category=a,b` (Allow on `category=defence,climate`
  is two decisions). A unit's category allow never lifts its group's exclude. When another category still excludes,
  the allow note of `questions.py` says so and sets no job back.
- `"indirect": "exclude"` is a setting of a category in EMPLOYER_RULES: an indirect tie in that category excludes, in
  `employerlib`, the workflow's `decide` and the cheap check of `track.py sync`; it was read as `discuss` without a
  word. `templates/employer-rules.json`, `RULES/employers-judging.md` and the setup skill name it.
- A hiring step's `how` reads as done only at its start, after "," ";" or ":", or with a date after "done": `phone,
  done 2026-11-10` and `done 2026-11-12 by phone` are done; a "done" inside a sentence (after "when", "once", "if",
  "to be") is not.
- `collect_postings.py`: a place word on a posting's own page counts only when it names a known place (a country, a
  region, a US state, or a word of PLACES, NOT_PLACES or the remote regions) as its match's last comma part; another
  word says nothing and the fit check reads the posting. "Remote-First", "Remote, Full-Time", "Remote - Acme GmbH",
  "located in CET" and a bare city ("Remote - Berlin") no longer leave a posting out. "Turin, Italy" is one place
  (`location on its own page: Remote, Turin, Italy`); a list with a member the check cannot name ("Remote - Lisbon /
  India") says nothing; Worldwide, Global or Anywhere is never outside.
- `searches.py owe <id> <YYYY-MM-DDTHH:MM>`, new, and the saved search's new key `since`: a row left due before it was
  ever read whole (read in part, not read, not the source's JSON) keeps the window start it still owes, the earliest
  kept; `done` clears it; `collect_postings.py` and `linkedin.py` start such a row there. A row without the key reads
  as before.
- The saved search's new key `region` (`eu`, Greenhouse or Lever only): an EU board (`jobs.eu.lever.co`,
  `job-boards.eu.greenhouse.io`) keeps it through `add`, `sites --add` and `import` and is read from its EU API;
  `discover` prints `new lever acme <link> region=eu`. A saved EU board without it gets it from `discover` or `sites
  --add`, is due again and no longer gone: `search 7 Acme: region=eu set (an EU board, read from its EU API); due
  again`. `discover` quotes a board name with a space: `new ashby "Acme Labs" <link>`. The searches schema and
  `references/weekly.md` name both.
- The tune cache has its own folder: a run's answers go to `<TUNE_CACHE>/cenk-tune/<date>` (by default in the system's
  temp folder), and `tune.py clean` and `winner --apply` delete that folder alone, then `cenk-tune` when empty;
  before, they deleted the whole folder TUNE_CACHE names (the person's own when set so). A cache of an earlier
  version, in TUNE_CACHE itself, is left with one line. The `job-search.env` template says so.
- `track.py sync`: `exclude_overrides` and `verdict_overrides` store `verdict_found` (the verdict before them) beside
  `override`; removing an override brings that verdict back, and the override's hits line goes.
- The application folders: a job keeps the folder the index names for it while it is there, whatever its row's order
  or another job of its employer and title; a job whose name another job's folder holds (by the index, else its
  `overview.md`), or a hand-made folder, takes its id: `not-applied/Acme Corp - Lead (C1)`. When the index does not
  place a job (no index, or a folder that is gone), it takes the folder whose `overview.md` names it and whose name is
  the row's, its own stage first, else the only one; two or more and none of that name: nothing moves, `H1: 2 folders
  name it: approved/<a>, approved/<b>: left as they are`, and the job is built at its own name. A job's folder moves
  (`os.rename`, never a copy) when its title, employer or applied date changes, and a step folder when its date or
  name changes; before, a new empty folder was made beside the old one. A folder whose name differs only by case stays
  the job's. A job with hiring steps of its own keeps them in its own folder, also when it names another's process
  (`same_as`); only one with none links the owner's, at `../../<stage>/<folder>/overview.md`, where the owner's folder
  is after its move.
- CV and letter file names are ASCII: a CV's name part is `job-search.env`'s `file_prefix` (accents folded, Đ and Ð as
  D, Þ as Th, the rest dropped, `Candidate` when nothing is left: "Jiří Doe" gives `Jiri-Doe`), the variant folded the
  same; a letter's employer is folded (`...-Cover-Letter-Muller.pdf`), with `-<8 hex>` when a letter or digit has no
  plain form, and punctuation and signs outside ASCII dropped with no hash.
- `fx.py` takes only an amount with one reading, in the digits 0 to 9: digits, one or two decimals after "." or ",",
  thousands marks in two groups or more or with a decimal part (60000, 62.5, 62,50, 1.234.567, 1,234.56, 60.000,00).
  One mark followed by three digits is refused, exit 2: `fx: 60.000 can be 60000 or 60: write it without a thousands
  mark` (also 1,234, 0.125, 6,667); other text, other digits too, is the usage, exit 1.
  `references/filling-session.md` and `RULES/tools.md` show amounts without a thousands mark, and the refusal.
- The usage report holds step counts and dates, no step names: `outcomes[].steps` is a count and `step_dates` the
  dates; a stage outside pending, approved, rejected, closed, declined is `other`. `usage.py log` refuses a step that
  is not one or two lower-case words, or a result outside started, ok, failed, stopped: the usage line, exit 1
  (example: `usage.py log "call Jane Doe" ok`). An older row's other step counts as `other`.
- `usage.py report`: the report file's path is only on the last line, after an empty one: `attach: <name>; Report
  file: <path>; ...`; with `--print-json`: `Report file: <path> (no part of the email: the text above holds the
  JSON)`. The email text never holds it.
- `sessions.py lock` writes the beat with its offset (`2026-11-29T18:02:10+01:00`), so 30 minutes are real time across
  a clock change; an older beat without one reads as local time; a beat more than 5 minutes ahead is stale.

### Fixed

**Records and their writes.**

- `recordlib.save_many`: two processes writing one record at once both ended 0 and one change was lost; the lock above
  stops it. Every tmp file of a write is now made before the first replace; the tmp is `<file>.<pid>.tmp`, removed on
  any exit between write and replace; a killed writer's tmp is swept under the lock, a bare `<file>.tmp` only when
  older than 60 s. A replace refused for a moment by another program ended in a traceback; it is tried again for about
  a second. A `changes.jsonl` line that cannot be written is tried for about a second. A record read while another
  writer replaces the file is read again for about a second; before, one of two writers of one record could end in a
  traceback at the read.
- `records.py check`: a record file that is empty, no JSON, not UTF-8 or unreadable is one line and the other checks
  go on (example: `questions: apply/questions.json is no valid JSON (line 1 column 1)`); the old layout's missing
  tracker: `tracker: apply/targets.json does not exist`; an EMPLOYER_RULES or checks file that is no JSON: `employer:
  the employer rules cannot be read (JSONDecodeError): nothing compared`, also where `employerlib` ends such a read in
  its own line; a tracker row with no id: its shape line, the other checks on the rest; a question's or session's
  `jobs` is read only as a list.
- `records.py q employer` cut the verdict after 30 jobs; it prints the first 30 jobs, then the verdict and the count
  of jobs.
- `records.py apply`: a fact line with no master record file is refused: `refused: no readable master record
  (MASTER_RECORD)`.
- `migrate_records.py`: in the dry run a PIPELINE that is no JSON is one blocker, no second one for its keys, and the
  `.lock` files beside the tracker are not counted among the person's other files; its own writes into its
  `migrate-<date>/` folder remove no other writer's tmp file.
- `move_to_profile.py`: a referee's `title` was dropped beside its `role`, and `typed` beside `words`; both stay (a
  title goes only when it became the role). A birth date written with letters is found in files; the new layout's
  `archive/` is not read; a referee whose `agreed_on` was set in the profile after `--apply` counts as done (only the
  keys the row gave are compared); with no cenk-base the dry run lists the moves, then the cenk-base line, no
  traceback.
- `init_career_folder.py` on a folder with its `job-search.env` makes only the paths that env names and lacks; after
  the migration it makes no `targets.json` or `pipeline.json` again.
- A file saved with a BOM (PowerShell's `utf8`) is read: every record through the store and the records' view
  (tracker, PIPELINE, LOGINS, QUESTIONS, sessions), `job-search.env`, REDACT_FILE (its first rule was lost),
  TRACKER_SETTINGS, the files of `track.py set`, `end` and `add --file`, `searches.json`, the links files of
  `searches.py seen` and `discover`, the search file of `reposts.py`, SEARCH_RULES and a saved posting text in
  `collect_postings.py`, `employer_lookup.py`'s `--file` and cache, `fetch_jd.py --text`, `workflow_args.py --search`
  and `--lookup`, the funnel's result file and the fit settings, EMPLOYER_RULES, EMPLOYER_CHECKS and the shared list,
  `questions.py answer --file`, the records `check_setup.py` reads, the page of `export_dashboard.py --page`, the
  master record and pay table of `career_view.py`, a letter's body, and `keywords.md` in `cheat_sheet.py`.
- A JSON file's fault names its place: `not readable JSON (JSONDecodeError at line 3 column 5)` in `searches.py`,
  `collect_postings.py` and `employer_lookup.py`; `JSONDecodeError at line L, column C` in `career_view.py` and
  `make_letter_pdf.py`.
- `--env` as the last argument (in `sessions.py`, `usage.py`, `export_dashboard.py` and `check_setup.py` also before a
  flag) is the usage line, exit 1, in `records.py`, `track.py`, `reposts.py`, `searches.py`, `employer.py`,
  `logins.py`, `questions.py`, `sessions.py`, `usage.py`, `export_dashboard.py`, `check_setup.py` and
  `build_app_folders.py`; so are `--since`, `--out`, `--into` and `questions.py build --page` as the last argument,
  `usage.py report --out` last, `track.py add` with fewer than four arguments, `track.py show` with no id,
  `questions.py note` with no text, `logins.py set` with no status, `check_setup.py` with an unknown flag, and
  `init_career_folder.py` with a first argument starting with "-".
- A console on cp1252 ended a script in `UnicodeEncodeError` at a character it lacks (`track.py sent` left the job
  unsent); it now prints `?` there in `track.py`, `reposts.py`, `move_to_profile.py`, `init_career_folder.py`,
  `searches.py`, `fetch_jd.py`, `collect_postings.py`, `linkedin.py`, `employer_lookup.py`, `choices.py`,
  `variants.py`, `employer.py`, `logins.py`, `questions.py`, `check_setup.py` and `usage.py` (whose `report` writes
  UTF-8: its text goes into the email). A row "München" of `searches.py due` no longer reads as no row.
  `career_view.py`, `practice.py`, `build_cv.py`, `make_letter_pdf.py` and `build_app_folders.py` print values, names
  and paths as stored, in UTF-8 (a lone surrogate as `\ud800`); `statusline.py` reads stdin and the `--then` output as
  UTF-8 and writes UTF-8.
- A child script on another code page failed or was misread, and a None output ended the caller in a traceback:
  `collect_postings.py`, `tune.py`, `workflow_args.py`, `questions.py`, `employer.py` (`record_excluded`),
  `export_dashboard.py --check` (the Questions page's child) and the commands `migrate_records.py` compares (a
  non-ASCII value was "fails on both, not compared") start each child in UTF-8 mode (`-X utf8`), decode with
  `errors="replace"` and count a None output as a failed call; `searches.py due --json` prints ASCII JSON.

**The store and the archive.**

- New layout: a sweep between a take-back's write (a write to an archived job, `records.py reopen`) and its release
  lost an ended job with no prep. Every write of `jobs.json` now holds its lock from the read of the bases to the last
  file, a take-back releases only ids still live on disk, and `records.py archive --reindex` reads `jobs.json` and its
  live ids inside the lock. A write killed before its replace leaves `<file>.<pid>.tmp`: the next write in that folder
  removes it, and a bare `<file>.tmp` older than 60 s, once per folder per process.
- A tracker, PIPELINE, LOGINS or QUESTIONS file that is empty, cut or not UTF-8 is one line, exit 1, in every read
  mode: `<file> is no valid JSON (line 1 column 1): put it right from its last good copy`; before, a traceback, or
  `nothing waits to be sent` and `total 0`. A record file held by another program (the tracker, PIPELINE, `jobs.json`,
  a prep or month file, the index) is tried again for about a second, then one line, exit 1: `apply/targets.json
  cannot be read (PermissionError)`, `apply/jobs.json cannot be read: PermissionError`. Another session's write of a
  few milliseconds no longer ends a reader, and a prep, month or index file held a moment while it is replaced is
  written once it is let go (`write_raw`'s replace is tried again the same way). A missing file keeps its reader's
  default.
- A `jobs.json` that holds `version` or `jobs` and has a fault names the part and says "put it right from its last
  good copy" (example: `apply/jobs.json: employers.Acme is null, not an object`); only a file with neither, or an old
  `{"jobs": [...]}` tracker at that path, gets "move it away".
- A `job-search.env` that is missing, a folder or not UTF-8 is one line, exit 1: `<path> is not a readable
  job-search.env (FileNotFoundError): pass its path with --env or set JOB_SEARCH_ENV`. JOB_SEARCH_ENV may name the
  folder.
- `records.py archive --reindex` makes a damaged index (a BOM, CRLF, another header, 0 bytes, a cut row) again from
  the month files: `archive --reindex: the old archive/index.tsv was not this plugin's archive index: made again from
  the month files; N of its old row(s) could not be read`. The rows it can still read take part in its lost check, so
  it still refuses when the damaged index names a job no month file holds, a cut row included. A held index:
  `archive/index.tsv cannot be read: PermissionError`, exit 1.
- `records.py show` lost its `cv: ... | letter: ...` line when the job had eight other lines; it is kept. It reads the
  questions from `apply/questions.json` when the env file has no QUESTIONS line.
- `records.py q steps` and the hand-off list a step with no date last, printed `-`, and a shared process's steps once,
  under its owner (its first live sharer when the owner is no live job).
- `records.py q stale` counts only dated changes (YYYY-MM-DD): a posting date in words no longer hides a stale job.
- One id on two rows: `records.py show`, `q` and the store's file list read the first row, as the dashboard does.
- A REDACT_FILE rule, or a TRACKER_SETTINGS `cv_names` phrase, that is no regular expression is one line naming its
  place, never its text: `REDACT_FILE line 2 is no regular expression (nothing to repeat): escape it or fix it`.
- `reposts.py` and the funnel's repost check match a posting under the job's own title or its prepared one, on every
  layout; `collect_postings.py` passes the store's own title, with no file read per sent job. Titles in any script
  (Greek, CJK, Devanagari with its vowel signs; accents in NFC or NFD) get their own keys: two such titles at one
  employer are no longer one job.
- `reposts.py`: a search file that is missing, no JSON or of another shape is one line, exit 1.
- `track.py --help sent` no longer prints a wrapped prose line as a second usage line; a usage whose description
  starts with a bracket, or whose argument is in brackets, stays a usage line.

**track.py and the tracker.**

- `track.py sync`: a `verdict_overrides` entry is the employer's verdict, read last, also after a cheap check and for
  an employer the run did not check; its jobs are attached only for clear, allow or discuss. Before, a person's
  exclude after a cheap check became allow and its job was queued.
- `track.py sync`: a flagged check of a category of the person's own is recorded and decides; only the eight shared
  categories were kept.
- `track.py sync`: a `verdict_overrides` value that is no `[verdict, why]` pair is one line naming it, exit 1, nothing
  written.
- `track.py sync`: a missing journal, a bad line inside it, or a merge file that is no JSON or no `{companies:
  [{name}]}` is one line, exit 1; a cut last line is left out with one line; a found job that is no object is named as
  a job with no id.
- `track.py summary`: an employer excluded by the person's rules shows its `rule_reasons`; a later verdict drops stale
  ones.
- The pay mask (the dashboard, the usage report) missed pay: it now takes spaced and `'` thousands, euro spelled out,
  PLN, NOK, DKK, CZK, HUF, AUD, JPY and their signs; TL, CAD, INR only beside a large figure; after pay, paid, offer,
  asked or band a figure with a thousands mark, five digits, or four with k, a currency or a unit (`pay 4500 EUR`),
  but no year or date (`asked 2026-11-20`, `offered 2026`, `offer 2026/27` stay); `<n>k gross|net|base`. The pay word
  stays, its figure goes: `pay 90 000 EUR a year` reads `pay [private]`, where "90" stayed readable. "90k users",
  "team of 12" and "3 CAD models" stay.
- A note's date over about six months old was read as next year's and written into `applied`; it is now never after
  today (the newest such day, or the year written, 19xx or 20xx), and a day before the row was found is no sent date.
- `track.py set` and `sent`: `note=` was dropped; it is the note and its history row's.
- `track.py set` to a status that is not waiting moves `waits_on` into the history row.
- Dates are days of the calendar: `outcome`, `step`, a to-do's due and since, and `add`'s `applied=` refuse
  `2026-02-30`; on an event `applied=` is left out with one line.
- `details=` is no key of `track.py add` or `set`: on a wish it is refused, nothing written.
- `track.py todo <id> done <n>` after the to-dos were dropped: `removed 0` and where they are, exit 0; past a list
  that holds to-dos: its count, exit 1, as before.
- `track.py brief` and the `apply:` line of `records.py show` take the job's own apply link first, then the prepared
  one, then its url. `brief` prints an answer or need that is no text as it is, and names an id no row holds, exit 1,
  after the briefs it wrote.
- `track.py step` and `outcome` on the new layout need no PIPELINE key.
- A tracker row with no id ended `track.py` and `records.py` in KeyError: `list` shows `-`, and `add`, `add --file`,
  `show`, `brief`, `reopen`, `sync`, `summary`, `queue`, `get`, `list --open` and `records.py show` and `q` pass it
  over; writes to other jobs work.
- TRACKER_SETTINGS that is no JSON object is one line, exit 1: `TRACKER_SETTINGS <path>: not readable JSON (...)`.
- `track.py set --file`, `end --file` and `add --file`: a lines file that cannot be read is one line; an `add --file`
  company or job that is no object is left out with one line.
- A split row's detail file that is no JSON object (half written, a list), or an old tracker cut short, is one line
  naming the file, exit 1: `the detail file <file> of <id> is no JSON object (...)`.
- A CV variant with a dot in its name ("Sr. Frontend") is its own variant: only a file extension is cut, and `.odt`,
  `.rtf`, `.tex`, `.htm` and `.html` map too.
- `track.py signed-in` and the logins: "company site · LinkedIn" or "Workday · Acme" are the employer's own sites, not
  the board's; a row's id is read only when it has no name; a shared `myworkdaysite.com` host is one site per tenant.
- `track.py wait` skips LOGINS rows that are no object or have no id; a LOGINS that cannot be read is one line, and
  the records' login is kept.
- `track.py get <id> todo` prints `2 (click, todo)`, not the raw list; `get <id> login` gives the site and its state.

**Searches and postings.**

- `employer_lookup.py`: two Wikidata items of the employer's exact name were decided by the first (an arms maker's
  finding recorded for a software firm); now undecided, nothing recorded: `Acme | undecided | no single Wikidata item
  matches the name: 2 items share the name`.
- `collect_postings.py`: a feed or board read in part (a later page refused or down, SmartRecruiters' page cap) keeps
  its postings and stays due: `search 12 Remotive: read in part (HTTP 429); it stays due`; a 429 there counts toward
  the hold.
- `collect_postings.py`: an answer that is no source's JSON (a maintenance page, another shape) ended the run; it
  costs its own row: `search 12 Acme jobs: not read (not the source's JSON: JSONDecodeError); it stays due`. A null
  title, company, place or link reads as "".
- `collect_postings.py`, `employer_lookup.py` (and `searches.py suggest`): a cut answer or a bad link (IncompleteRead,
  InvalidURL) is `not read (IncompleteRead ...)`, never a traceback; the location check leaves the posting in.
- `collect_postings.py`: one day of margin on a posting's date (a source dates in its own zone): a night read no
  longer loses what was published between local midnight and it; a Himalayas search reads its pages with the same
  margin.
- `linkedin.py`: the search window reaches 2 hours before the row's last read: a day's `f_TPR` is about 93600, was
  86400.
- `collect_postings.py`: a LinkedIn remote search's posting carried from an earlier run goes to its text check, as a
  new one: "Milan, Lombardy, Italy" for a row place Italy is no longer "outside your places".
- `collect_postings.py`: a SmartRecruiters board is read page by page to its `totalFound` (100 a page, at most 20
  pages, paced); postings left at the cap: `smartrecruiters: acme: 50 postings left after 20 pages; 20 page(s) kept`.
- `searches.py`, `collect_postings.py` and `linkedin.py` read `searches.json` through one reader: an empty file, a
  bare list or no "searches" list ends in one line: `apply/searches.json: not saved searches (a JSON object with a
  "searches" list)`; `"holds": null` is no holds.
- `collect_postings.py`, `linkedin.py`: a broken usage log line (half written, no object, a run row with no time) is
  left out and the window comes from the rows that read; a log that cannot be read at all: `usage log: not readable
  (...): the window starts 7 days back`. It was `--since takes a date`.
- One rule for a link's fragment (`trackerlib.route_key`) in `searches.py` (`seen`, a posting's key) and `track.py` (a
  tracked link's key, `add --file` too): a fragment that starts with "/" or "!/" is a route and stays in the key, cut
  at "?", when something is left after it (`#/jobs/101`, `#!/jobs/7`); `#/` alone and any other fragment (`#apply`)
  name no job.
- `collect_postings.py`, `searches.py`: a LinkedIn link's job is the last number of its `/view/` segment:
  `.../view/engineer-r-123456-at-acme-4012345678/` is job 4012345678.
- `searches.py`: an Ashby board name with an encoded character is kept whole; a link's trailing `)`, `">` or `&utm` is
  no part of the board.
- `collect_postings.py`: "US hours" counts only as "US" or "U.S." in capitals, on one line with its word: "saves us
  hours" and "CONTACT US / Hours of work" are not US hours; "eastern time zone" still is.
- `collect_postings.py`: a board's second 404 prints the gone line only, no "it stays due".
- `employer_lookup.py`: a state category matches the state by its common names (China, PRC; USA, US; UAE; UK, Britain;
  Holland; Burma; DPRK; Ivory Coast), whole names only; "Republic of China" is no China; a setting "Korea" names no
  single state: undecided, the setting named.
- `searches.py`: `hold` and `release` take only a source's name (`source is one of ...`); typed values end in one
  line: `every=weekly`, `found=x` or `²`, `import` of a missing or broken file, `seen --file` of a missing file,
  `query ""` on a script row with no ROLE_TERMS. `collect_postings.py --rows` and its number settings take ASCII
  digits only.
- `employer_lookup.py --wait` takes 0 seconds or more (`--wait takes seconds`); a negative one ended the run in a
  traceback at the first 429, before the cache was written.

**Screening, tuning and the workflow.**

- `variants.py current` and `models` inside a run answered the next variant (with two, every run was measured for the
  other one); they answer that run's own variant.
- `variants.py count` reads a split tracker's history from its detail files; a detail file not read is one line,
  `<id>: history not read (its detail file): no run counted now`, and no run is counted until it reads.
- A run closed by the next start was measured up to that start; `token_report.py` and `variants.py count` measure it
  up to 6 hours after its own start.
- A broken `variants.json`, usage-log line or funnel result file is one line, never a traceback (a cut last line of
  the log is skipped); `variants.py order` and the funnel run without `variants.json`; `variants.py count --days`
  takes ASCII digits only.
- `choices.py set` rewrites `job-search.env` through a tmp file, replaces every line of the key, keeps a CRLF line's
  CR and changes no other byte; a key on the first line after a BOM is replaced, not added again; a file held open by
  another program is tried again for a second, then `<env file>: held open by another program for a second: not
  written; run choices.py set again`, exit 1.
- A value in `job-search.env` that is not one of its key's was taken; it is one line naming the file and the fix: `KEY
  in <env file> is one of ...: got '...': choices.py set KEY=<value>`. `choices.py show` marks each such key and ends
  1.
- `choices.py grade`: a missing or broken prepared-jobs file is one line, exit 1; a job that is no object is left out
  with one line.
- `workflow_args.py` reads `--search` and `--lookup` files of one shape (a company with no jobs list too) and refuses
  others in one line; it passes on `career_view.py`'s `no PDF for ...` lines.
- `workflow_args.py --screen` with `--search`: the employer's full check was skipped when no new posting fit, its fit
  check failed, or on a list run; it runs whatever its postings' fit.
- The workflow's counts named a screen-only employer whose check ended, and missed a hiring-step employer whose check
  failed; both are right now, and a result keeps `fit_failed`.
- `tune.py`: a broken source answer is `not read: <site> | <query> (not the source's JSON: <type>)`, not cached, and
  the round goes on; a weak fit is counted weak; a turned-off search holds its date; `score` names the table's first
  line as the best.
- `tune.py score` printed the stop line before the counted model had checked the round; it says `re-check due: tune.py
  fit <n> --recheck` until it has, and a refused or failed re-check is named on the best line: `(round <n> not
  re-checked)`.
- `tune.py winner --apply` runs a STALE `track.py` call once more and names the next step when a step fails (example:
  `then: track.py sync <journal> --no-funnel`); `fit` and `winner` print a called script's stderr when it ends 0.

**Employers, sign-ins and questions.**

- An employer's name finds its entry with accents folded ("Mueller" and "Moeller" two, "Velle" with and without its
  accent one), a legal form cut only at the end ("SE Quorix" and "Quorix AG" two), a sign or superscript ignored, and
  a part in brackets alone never joining two employers (it joined "Beta Staffing (agency)" to another agency's entry).
- A one-letter or non-Latin employer name keeps its entry: decisions and records add to it.
- What is said about a unit a group covers ("Acme Cloud" under "Acme") goes to the unit's own entry; a lookup takes
  the group's check for a category the unit has none in.
- A flagged finding with no source link, or no level, counted; it is recorded as unknown with its fact and counts for
  nothing. A source with several links keeps its first link, whole (commas, an apostrophe, a closing ")").
- `employer.py merge` refuses a missing report, and leaves out a check with no link, no level, a date after today or a
  number as date, a non-finite rating or scale, and an employer with no name; a fact is cut at 500 characters. A
  direct finding is never replaced by a newer indirect one.
- `employer.py record` refuses a source that is no link and says `kept: <name> has a <category> result already
  (<status>)` when a result already holds.
- `employer.py decide ... exclude` names the running applications of an alias and of a group's units; a unit with its
  own allow is left.
- `employer.py import-tracker` read any criterion starting with A or B as a code ("Animal testing" as defence); a code
  counts only as a whole token. It no longer overwrites a saved verdict, and sees an entry it wrote a moment before.
- `employer.py repair-clear --apply` twice in a day overwrote the first backup; each run keeps its own, numbered.
- A category of the person's own with "state" counts; one with neither "custom" nor "state" is named by `employer.py
  rules` on stderr (`left out: category ...`).
- An EMPLOYER_RULES, EMPLOYER_CHECKS or shared list that is no JSON or no object is one line, exit 1; a category that
  is no object is skipped, `"categories": null` is none.
- `questions.py record <dir>` counted an answer to a question no longer open as recorded; only the ones recorded
  count. A folder that is not there: one line, exit 1; there with no answers folder: `no answers`, exit 0; an answer
  file that is no JSON: one line.
- `questions.py answer --file`: a UTF-16 file is one line, exit 1.
- A typed job answer goes into every job of the question.
- Two questions of one id start (two texts, two employers of one slug) are two questions: the second gets `-<6 hex>`.
- A questions file of another shape, a question with a missing field, or a `noted_at` with no time zone is one line
  naming the id and the field, never a traceback.
- The Questions page keeps typed, unsaved text, the focus and the cursor when it reloads its cards, shows an answer
  changed elsewhere, and a Discuss marks only its own answer sent; Clear empties its box.
- `logins.py`: a row with no kind is a site; a site a job waits on again gets its earlier note back (the sync note
  only on a row sync made); a job board's or a platform's row is never an excluded employer's site.
- `logins.py`: `show` reads a row with no status or note; version 1 rows with no id or one id twice are one line; a
  file with no "logins" list: `apply/logins.json: no "logins" list: nothing read`.
- A job whose company is null was a traceback in `employerlib`, `questions.py`, `logins.py sync` and `track.py`'s
  sign-in lookup; it counts under "".

**The dashboard, sessions and the usage report.**

- The usage report held words of the person's own; now a decline's why outside ethics, relocation, pay, other is
  `other`, a category not the plugin's is `custom` (status only, no name, fact or source), and an employer with none
  of the plugin's categories and no environment is left out.
- `usage.py report`: a REDACT_FILE that is set and missing, or unreadable (UTF-16, a bad pattern), is one line, exit
  1, no report written.
- `usage.py stats` and `report` read the shared list and EMPLOYER_CHECKS once per call.
- `usage.py run-due`: a range in SEARCH_DAYS ("Mon-Fri", "mon to wed") is every day in it; a text with no day: `not
  due: SEARCH_DAYS=<text> names no day ...`.
- `usage.py last-run` during the first run ever: `no run started yet`.
- A session's urgency follows Do now's rule: a dated to-do, a task, or a hiring step due (or task-like and dated)
  today or tomorrow. Example: an "Online test" tomorrow with no due is Urgent in Do now and `urgent` in `sessions.py
  show`.
- Do now: a hiring step's kind comes from the date written as its due, so the export's counts equal the page's the
  same day.
- A shared process (PIPELINE `same_as`, either way, a cycle too) is checked once, on its first job that has not ended:
  one `calendar: no event for ...` line, and an event tagged with any job of it counts; an application sharing a
  process with a coming step gets no "moving forward, nothing since" line.
- `export_dashboard.py`: an unreadable `dashboard-uploads.json` is one line at every call (`dashboard-uploads.json is
  not readable (<error>): ...`), never a traceback; `--uploaded <dir> all` replaces it, a list of names refuses it;
  the record is written through a tmp file.
- `export_dashboard.py --page`: a page with the person's own `<h1>` heading, or saved with a BOM, is the template.
- The export masks pay in a row's For text and in `excluded.json`'s job titles and job-note facts: "Java Engineer -
  EUR 400 a day" reads `Java Engineer - [private]`; a fact that is a finding stays.
- The export: a PIPELINE `same_as` that is a list names no entry; a `records.py check` that fails is one check line
  with its own line (`records.py check failed (SystemExit: ...)`).
- `statusline.py install`: the copy in the main folder failed with `No module named 'cli'`; it runs alone, and `read`
  or `install` from the copy is one line, exit 1.
- `feedback.py add` and `silent --add` lost a line another session added meanwhile: the reply log is written whole
  through a tmp file under its lock; a log changed since the read is STALE, exit 3, nothing lost; a line that cannot
  be read is kept; a company name with U+2028 stays one line.
- `feedback.py add` reads only its job's files, `silent` only the sent ones'; a sent job whose PIPELINE holds an
  outcome, Moving forward or a step is not silent, on both layouts.
- `sessions.py set name=`: a name another row has (ignoring case), or an empty one, is refused as in `add`.
- `sessions.py sync`: a prefix whose dot was lost ("You ? Acme", or U+FFFD) is read as its state and stored with "·";
  a title with another lost letter is refused, nothing written (lines and JSON list); a row with no state reads as
  ready in `show`, `sync` and the export.
- `check_setup.py --needs`: no questions file, or no QUESTIONS line, gave a "cannot read QUESTIONS" line; it is no
  fault now.
- `check_setup.py --help` prints its docstring. A record in UTF-16, or a folder, is one `FAIL ... not readable
  (<error>): <path>` line, and the check goes on.

**Folders, CVs, letters and the cheat sheet.**

- `build_app_folders.py`: a job took over another job's not-applied folder of the same name, with that job's files; a
  folder whose `overview.md` names another job is never written into.
- A folder move that fails (a file open in a viewer) prints `not-applied/Acme Corp - Tester: not moved to
  not-applied/Acme Corp - Lead (Access is denied): its files stay; the next build tries again`; both folders stay as
  they were, and the next build moves it. The same line ends `(its overview.md cannot be read)` when the job's own
  indexed folder's `overview.md` cannot be read: the job keeps that folder for this run, and no second folder is made.
  A failed step rename is tried again at the next build.
- A file the build cannot write or copy (a PDF open in a viewer): `<folder>/<file>: not written (<reason>): the next
  build tries again`; the run goes on, and README and the index are still written.
- A stale folder's file that cannot move is kept where it is (`kept, as they hold other files: Acme Corp - Engineer
  (job-description.md not moved: <reason>)`); before, it was copied, two copies, the folder kept for good.
- A not-applied folder whose `overview.md` cannot be read was removed as generated; it is kept whole: `<folder> (its
  overview.md cannot be read)`.
- `cv=none`: the overview's `CV sent: none sent`, the README's CV column `none`.
- README: a "|" in a company, title, place or reason shows as "/"; the sent span leaves out undated jobs; each row and
  each Next steps line links the folder that is there.
- `build_app_folders.py` with no person name built every folder for "Candidate"; it ends `no name for the folders:
  ...; nothing written`, exit 1. A missing SENT_CVS_DIR: `SENT_CVS_DIR: no folder <path>: ...`, exit 1. `--help` ran
  the build; it prints the usage. CVS_DIR on another drive gets an absolute link.
- A company row with no name: `build_app_folders.py` reads it as "" (it ended the build in a KeyError), and the
  records' view works with no line.
- `career_view.py answer <key>` at schema 1 on a pending answer: `not in the records`, exit 1.
- `career_view.py pay "<city>"` and `--set` on a table that is no JSON: `<path>: not readable as JSON (JSONDecodeError
  at line 1, column 45): fix or move the file; nothing written`, exit 1; the table is written through a tmp file.
- `career_view.py scope --set` writes as `set` does: a change-log line, the file's line ends kept, nothing when
  unchanged, STALE when the record changed meanwhile.
- `career_view.py set` on a missing master record ends `no master record (MASTER_RECORD in job-search.env)`, exit 1. A
  broken record is one line for `scope` too.
- `career_view.py evidence`: a tag with "-" or "_" meets the must-have written either way (`event-driven`).
- `career_view.py cvs`: a version file that cannot be read, or is no object, is named on stderr and left out.
- `fx.py`: a rates file missing or no XML, or a rate "N/A": `fx: ECB rates not read from <file>: ...`, exit 2.
- `make_letter_pdf.py`: an empty body, a body not UTF-8, a prepared file or CV version that is no JSON, or a prepared
  file with no jobs list: one line, exit 1, nothing built.
- `build_cv.py`, `make_letter_pdf.py` and `cheat_sheet.py` find Chrome the same way (CHROME, else the usual paths,
  else PATH); none: `Chrome not found: set CHROME in job-search.env`, exit 1; a Chrome that fails or hangs is one
  line.
- `build_cv.py`: a version with no name, title, contact, summary or education, a file name with no space, a file that
  is no object, or a part not as the page reads it (a skills entry that is no pair) is one line, exit 1; the temp
  folder is never left; `--help` prints the usage.
- `cheat_sheet.py`: a job that shares a process read its owner's steps in its own folder; it reads the owner's step
  folder, else its own; with no index it finds the job's folder by the build's rule above, an `overview.md` that
  cannot be read skipped. A refused `call=` was saved to `job-search.env`; it is not.
- `release.py`: the `.plugin` holds the files of HEAD, whatever the git index holds.

## [0.80.1] - 2026-11-30

One id rule for a job that comes in, on both layouts.

### Fixed

- `track.py sync` on today's layout (the tracker) added a found job of a merge file whose id was another employer's
  (a second row of that id), came twice in one run under one employer, was no file name for `prep/<id>.json`, or
  equalled another id (a row's, a PIPELINE entry's) ignoring case: ids the new layout and `migrate_records.py` refuse.
  It now refuses each with the new layout's line, adds the file's good jobs and goes on. Example: `sync: A1 in
  found.json is already Acme Corp's job: not added`.
- `track.py add` on today's layout took an id no file name or another id's case twin; it now ends with the new layout's
  line, nothing written. Example: `job id a1 equals A1 ignoring case: on Windows prep/a1.json is prep/A1.json: give the
  job another id; this job is not written`.
- `track.py add --file` (and `tune.py winner --apply`, which runs it): such an id was added on today's layout and ended
  the whole file on the new one; on both it is now left out with `add --file: left out: <the line>`, the other jobs
  added. `tune.py winner --apply` prints such a line whole, also when it is before the last 1,500 characters it shows.
- `track.py sync`, both layouts: a found job with no id, or an id that is no text, ended sync with a traceback (on the
  new layout since 0.79.0); it is now not added, with one line. Example: `sync: None in found.json is no job id the
  records take (a file name, no other id ignoring case): not added`. That line no longer names `jobs.json`, which
  today's layout does not have. A tracker row with no id no longer stops the merge.
- `track.py sync`, both layouts: a new company whose found jobs were all refused was added with no job; it is no
  longer added. A company found with no job at all is added as before.

## [0.80.0] - 2026-11-30

`migrate_records.py`: the migration of a person's application records to the new layout. Commit 15 of the token
refactor's plan, stage S8. A dry run on a copy, safe any time, and `--apply` in nine steps that each can be repeated;
nothing is deleted, nothing of the old layout is renamed before the switch. A company's own keys stay in
`jobs.json`'s `employers` part, as `convert` writes them since 0.79.0: no employer entry or file is written. No folder
is migrated by itself: `init_career_folder.py` still starts a folder in today's layout.

### Added

- `migrate_records.py --env <job-search.env> [--to <an empty folder>] [--keep]`: the record files only are copied
  (into a new folder in the system's temp folder by default) with a job-search.env of relative paths; the copy is
  converted (`newlayout.convert` with the added codes, then the first sweep by 0.78.0's rules, the day of the run as
  today; LOGINS version 2; `"version": 1` in QUESTIONS, SESSIONS, SEARCHES, EMPLOYER_CHECKS) and compared with the
  old files: every job's full form, the PIPELINE form, the status counts, seven read commands on both copies (a split
  tracker's copy read unsplit). The report prints counts only; the copy is deleted, also when the run fails, unless
  `--keep`. A `--to` that is not empty, the main folder or inside it is refused in one line.
- `migrate_records.py --env <job-search.env> --apply --session <id>`: the coordinator's lock, then: 1 `nothing to
  migrate` on the new layout; 2 the dry run's build and compare, its files into `migrate-<date>/` (each written only
  when its bytes differ; one the build lacks moved into `stale-<stamp>/`); 3 the marker `migrate.pending.json`; 4 a
  `.bak-<date>` of each file step 5 changes, read back (a taken name: `-2`; never written over); 5 LOGINS, QUESTIONS,
  SESSIONS, SEARCHES, EMPLOYER_CHECKS through recordlib; 6 the fingerprints of the tracker, PIPELINE and `details/`
  again (moved: one line; the next run starts at step 2); 7 `prep/`, `archive/`, then `jobs.json` renamed into the
  records folder; 8 the tracker, PIPELINE and `details/` renamed to `.bak-<date>`; 9 the marker renamed to
  `migrate.done-<date>.json`. A run cut after any step goes on where it stopped.
- The report's lines: jobs (live, archived, every id once), status counts before and after, keys (row, prep file, no
  rule), the added codes, prep files and archive lines by month, the ended jobs that stayed live (to-do, step to
  come, same_as pair, prep file form, no date), PIPELINE, employers, logins, versions, history rows that hold a prep,
  views and commands, sizes (the `employers` part apart), blockers. Report files `keys.tsv` (part, key, place,
  count) and `ids.tsv` (id, what, key): names and ids, never a value or an employer's name.
- Blockers, one line each with its count and what clears it: an id on two rows (ignoring case), a job with no id, a
  file that is no JSON, a key with no rule, a view or a command that differs, an id that is no file name, an id
  equal to a PIPELINE entry of no job ignoring case, two companies of one name, a prep that is no object, a PIPELINE
  entry convert cannot place, a logins row version 2 cannot hold, a step 5 file its schema refuses.
- `newlayout.reason_from_note`, `added_codes`, `key_report`; `convert(..., codes=<CV variants>)` adds `reason` to an
  ended row without one (employer-excluded, posting-closed, person-declined, failed), and `platform_key`,
  `mode_key`, `cv_variant` by trackerlib's mappers, each beside its free field. Without `codes`, convert is as in
  0.79.0.
- A skip's code, by its own note: the fit check's (`trackerlib.is_fit_note`): `fit_reason`'s code; the older
  "weak fit" note: none (`track.py reopen --weak` reads it); any other: `other`. No reader of a code (else the
  words) reads otherwise: reposts.Index, `choices.setting_cut`, `track.py reopen`. `cv_variant` is added too, now
  that `track.py set ... cv=none` no longer reads it (below).
- Before step 8 the new layout is proved there: `jobs.json` a file, the store of the new layout, every live row's
  full form and the archive's index read, and after a switch the same run made, `jobs.json`, `prep` and `archive`
  the build of step 2. Otherwise one line, nothing renamed. Each `.bak` name is noted in the marker before its
  rename, and each old file's fingerprint is read again right before its own rename.
- The marker says `"switching": true` before step 7's first rename: a run cut between `jobs.json`'s rename and the
  marker's save goes on (step 7 counted done), also after a session wrote `jobs.json` meanwhile. A `jobs.json` this
  migration did not rename in: one line, nothing renamed.
- A `prep` or `archive` of the person's own beside the tracker is a blocker while no migration is under way; one a
  cut run left is renamed aside as `<name>.stale-<stamp>` with one line, and named again at the end.
- A rename or write that fails at steps 2 to 9 ends in one line (the step, the path, the error's class); the lock is
  taken again before step 4 and before step 7; a marker that is no JSON or no marker of this script: one line.
- `references/migrate.md`: the two commands, the report's lines, the blockers, the three rules; the coordinate skill
  routes the person's request there.
- `"version": 1` allowed at the top of the questions, sessions, searches and employer-checks schemas.

### Fixed

- `check_setup.py` on the new layout with LOGINS at version 2: the logins rows get the store's live jobs (as
  `usage.py` gives them); before, it read `jobs.json`'s own rows as job rows and stopped with a traceback. A store
  that cannot be read gives `loginlib.UNKNOWN`. Today's layout reads as before.
- `track.py set <id> submitted cv=none`, both layouts: a row that held a `cv_variant` (and a prepared PDF of it) got
  the PDF as its `cv`; now `cv` is `none` and the row's `cv_variant` goes (no CV was sent). `cv=<variant>` takes the
  prepared PDF as before. Example: `set J7 submitted "sent" cv=none` -> cv none.
- reposts.py's fit cache (`collect_postings.py` leaves out a posting the funnel skipped for fit in the last 30 days),
  both layouts: a row with no reason code counted as a fit skip only when its last history note started with
  "fit:", while the fit check also writes its words without it ("a hard gap: on-site"), and the older "weak fit"
  note; on a split tracker it found none, its summary rows holding no history. Now the row's own note decides
  (`trackerlib.is_fit_note`: "fit: ...", words `fit_reason` knows, "weak fit"), dated by its last history row, which
  a split row's detail file gives through the store's `full` (both callers pass it; read only for a skip that can
  be a fit skip). Example: a split tracker's 8 fit skips are found, as on its unsplit twin.
- `records.py q steps` on today's layout with an `_about` line in PIPELINE stopped with a traceback
  (`trackerlib.pipeline_entry` read the text as an entry); a line that is no entry now gives none, for every reader.
- `.gitignore`: the record names of the new layout and of the migration are ignored anywhere, as the older ones are
  (`questions.json`, `sessions.json`, `searches.json`, `changes.jsonl`, `prep/*.json`, `archive/*.jsonl`,
  `archive/index.tsv`, `migrate.pending.json`, `migrate.done-*.json`, `*.bak-<date>`).

## [0.79.0] - 2026-11-30

`track.py sync`, `employer.py decide`, `tune.py winner --apply` and a decision answer (`questions.py record` and
`answer`) run on a folder in the new layout. A company's facts stay what they are since 0.74.0: the `employers`
part of `jobs.json`, in the tracker's order, also for a company with no job; every write now keeps it as the form's
companies hold their keys. Commit 15 of the token refactor's plan, stage S6. EMPLOYER_CHECKS is unchanged. No folder
is in the new layout yet: only the tests make one. A folder in today's layout reads, writes and prints as before.

### Changed

- `NewStore.save_tracker(data)`, sync's write: one file, one base. Each job of the tracker placed: a new one added
  (at the end of its employer's rows), one under another employer moved there (its stored row to the end of the
  rows, so it reads last under its new employer), a changed one put; a live job the tracker lacks stays; no other
  row moves. Then each company's own keys (every key but `name`, `jobs`, `details`) into the form, and the steps of
  `save`. A refusal (STALE, REFUSED, an id fault) comes before the first prep file. `tracker(expanded=True)` gives
  a writer a copy: every row joined, each company's keys as stored.
- Every write on the new layout writes the form companies' own keys into the `employers` part where they differ: a
  new company last, the part's order kept, a company with no job kept. So `employer.py decide` writes a company's
  `verdict` and `decided` there, as it writes them into an old tracker.
- `save_tracker` gives each company of the tracker its home of exactly its name first, in the tracker's order, and
  places its jobs there: a found job of `ACME` never lands under `Acme`, and a new company with no job keeps the
  place today's tracker gives it.
- `track.py sync` on the new layout counts the archived jobs from the index as the old tracker's ended rows: a found
  job whose id is archived is known, and a sent archived job counts against an employer's application limit. A found
  job is not added, and sync goes on, with one line, when its id is another employer's job (live or archived), comes
  a second time in this run, or is no id `jobs.json` takes (no file name, or another id ignoring case): `sync: A1 in
  found.json is already Acme Corp's job: not added`. Today's layout adds such a row, which a later write refuses.
  So no found job stops the write of a run.
- The twin of a `{jobs}` tracker (a `jobs.json` with no `employers` part) is that shape: `sync` ends with today's
  line (`sync works on the {companies: [...]} tracker, where screening verdicts belong to companies`) before it
  reads anything more, `tune.py winner` takes no sync there, and `decide` writes EMPLOYER_CHECKS alone. No write
  creates the part; one that meets a company's own key and no part ends with one line, nothing written.
- A journal result for an archived job (an older journal synced again after a sweep) changes nothing on the new
  layout, where today's layout writes it into the ended row: taking ended jobs back at every re-sync would undo the
  archive.
- The refusals of 0.77.0 go: sync, decide and tune winner (`not on the new layout in this version: ...`) and a
  decision answer (`... which the new layout does not take in this version`).

### Tests

- `tests/run.sh` 0.79.0: one journal of every kind (a clean screen, a screen and its second check, a judge, an
  agent's exclude with no checks, a quick check alone, a second check alone on a known employer, a due second check,
  prep-fit results, an excluded and an allowed employer found again, a company with no job, an employer at its
  application limit) on the old home and its twin, and on a swept twin: the same lines, records and queue, then
  again; recheck-running, overrides and another employer's id on both; STALE, REFUSED and a cut before `jobs.json`;
  `save_tracker` with a job added and moved; decide (allow on a category, a company with no job) and import-tracker
  on both, also after a sweep; tune winner on both; the read run of 0.74.0 and the write run of 0.77.0 after the
  journal, before and after a sweep; names only case apart, bad found ids, a new company with no job; the twin of a
  `{jobs}` home (sync, decide, tune winner); an archived job's result, a missing index, a `save_tracker` of an
  archived id; the order of the part and the rows; a sync of one company leaving every other entry byte for byte.
  With `CENK_JOBS_OLD_SCRIPTS` naming the earlier release's scripts: today's
  layout gives their bytes and change log (else one SKIP line).
- The 0.74.0 and 0.77.0 sections: the checks of the refusals of sync, decide, tune winner and a decision answer now
  check that they run (logins.py sync alone; split's line alone; a decision answer as on today's layout).

## [0.78.0] - 2026-11-30

The ended jobs of a folder in the new layout move into an archive, so the daily commands read a small `jobs.json`;
a command that writes to an archived job takes it back. Commit 15 of the token refactor's plan, stage S5. No folder
is in the new layout yet: only the tests make one. A folder in today's layout reads, writes and prints as before.

### Added

- `records.py archive` (the sweep): a row whose status is skipped, excluded, failed, closed or declined, and a
  submitted row whose outcome is older than 7 days (by its outcome's date, else its newest history date; with no
  valid date it stays live), none with a to-do, a hiring step to come or a part in a `same_as` pair, move out of
  `jobs.json` into `archive/<yyyy-mm>.jsonl` (the month of the end date: the outcome's date, else the last history
  row with the row's status, else the newest history date, else `0000-00-00`) and `archive/index.tsv`. A job whose
  prep file does not match its row stays live and is named. Example: `archive: 7 job(s) moved (B1, B2, D1, D2, D3,
  D4, D9); 0000-00 3, 2026-10 1, 2026-11 3`. The sent jobs kept live for want of a date are named in one line:
  `archive: 1 sent job(s) with an outcome and no date kept live: B2` (the first 8 ids, then the count).
- An archive line: `{"id", "row" (the stored row), "prep" (the prep file's content, or null), "end": {"kind",
  "date"}, "archived"}`. The index: a header, then one line a job: id, employer, company, title, own_title, url,
  apply_url, end_kind, end_date, file, status, reason, reason_detail, applied, grade, repeat_of, search, last,
  in_pipeline, stage, stage_date, urls; no note, no pay field; made from the month files alone. Both are read as
  strict UTF-8: a damaged byte ends its reader in one line.
- The order of a sweep: the index and the month files read; the base of `jobs.json` checked (STALE, exit 3: nothing
  written); a job the index names that is not live and no month file holds ends the sweep in one line, exit 1,
  nothing written: `archive: D9 is in archive/index.tsv but in no month file (archive/2026-10.jsonl): put the month
  file back from its last good copy; to give those jobs up, remove archive/index.tsv by hand first: nothing
  written`; each prep file written again from its line (below); each month file, STALE when
  another writer moved it since the read, read back; the index, read back; `jobs.json` without the moved rows (one
  change-log line naming them; every other row as stored); the base of `jobs.json` checked again; then each prep
  file of a job archived and not live as of that check, removed only when its line reads back with the same content.
- A line of a job live in `jobs.json` is dropped when the live row is its row or its continuation (the line's history
  not empty and a prefix of the row's) and, when the line holds a prep and the row a `prep_hash`, the prep file on
  disk gives that hash. A live job whose prep file is gone (`jobs.json` restored from before a sweep) while the line's
  prep gives the hash gets its prep file written again from the line first: `archive: D1: its prep file written
  again from its archive line`. Otherwise neither is changed, the sweep goes on with the others and exits 1:
  `archive: B2 is live and archived with different rows: neither is changed -> two jobs under one id, or an index
  that was lost: compare them by hand, keep the right one, remove the other by hand (its row in jobs.json, or its
  line in the month file), then records.py archive --reindex`, or `archive: D1 is live and archived, and its prep
  file does not give its row's prep_hash: neither is changed -> ...`. An id on two lines keeps both, named, and is
  never taken back: `D9 is on two archive lines (archive/2026-10.jsonl, archive/2026-11.jsonl): compare them by
  hand, remove one, then records.py archive --reindex; nothing taken back`, exit 1. A prep file no row and no line
  names is kept and named.
- A take-back (`set`, `step`, `outcome`, `wait`, `todo`, `reopen --apply`, `questions.py` answers, ... on an archived
  job, or `records.py reopen <id>`): its prep file from the line, `jobs.json` with the row, its month file without
  the line, the index without its row (each STALE when another writer moved it); only its own months are read; a
  line that holds a prep stays while the prep file does not give the row's hash. A command that leaves the job
  unchanged (a `set --file` line equal to its saved state, a step set to its value, an answer it holds) takes
  nothing back and names it in no change-log line; `records.py reopen` writes it unchanged. A fault in the last two
  writes (a bad line, STALE, a file another program holds) is one stderr line and the command ends as it would:
  `archive: D1 live again; their archive lines could not be removed (STALE): the next records.py archive drops each
  line its live row continues and names the others`.
- `records.py archive --reindex`: the index made again from the month files, byte for byte; refused like the sweep
  while the index names jobs no month file holds.
- `records.py check` on the new layout: `prep: 3 prep files of archived jobs: B1, D1, D2 -> left by a sweep cut
  short: ...`; `prep: 1 prep file of archived jobs differ from their lines: D1 -> a take-back cut short: run its
  command again`; `archive: 7 job(s) both live and archived: ... -> ... records.py archive drops their lines`;
  `archive: 1 job(s) live and archived with different rows: B2 -> ...`; `archive: 1 job(s) in the index but in no
  month file: D9 (archive/2026-10.jsonl) -> put the month file back from its last good copy`; `archive: 1 id(s) on
  two archive lines: D9 -> ...`; `archive: the index is not the month files' own -> records.py archive --reindex`;
  an archive file that cannot be read: its line, and the other checks go on with the live rows.
- `jobstore.py`: `scope="all"` gives every archived job's row too (each month file read once); `known()` and
  `archived()` (new) from `jobs.json` and the index alone, each id once; `job(id)` and `find(id)` by the index (one
  month file); `archive(today)`, `unarchive(id)`; `tracker(scope=)`. No index while `archive/` holds a month file:
  `add`, `add --file`, `list` and the other readers of the index's rows, and a write to an id that is not live, stop
  in one line (`archive/index.tsv is missing while archive/ holds month files: records.py archive --reindex makes it
  again`); every write on a live job (`sent`, `set`, `end`, `wait`, `set --file` of live ids, `regrade --apply`,
  `questions.py`, `sessions.py` with live ids), the readers of full rows (the export, `summary`, ...: every month file
  there) and queue, `list --open`, `get`, `q waiting` answer. The queue then holds each waiting job of an employer
  with a stated limit (`held: A4 | Acme Corp | its limit cannot be counted: the archive's index cannot be read
  (records.py archive --reindex)`), the fault's line once on stderr. `add`
  refuses an archived id: `job id B2 is an archived job's: records.py reopen B2 brings it back; this job is not
  written`. The old side: `archive` and `unarchive` do nothing, `archived()` is empty. `known()` holds `employer`,
  `apply_url`, `stage` and `stage_date` too.

### Changed

- `run.py finish` runs `records.py archive` on the new layout before the hand-off and passes on its first line when
  it moved a job and every other line always; a failing sweep never stops the hand-off or the unlock. On the old
  layout there is no call and no line.
- On the new layout these read the index alone for the archived jobs: `track.py add --file` (ids, links), `set
  --file` and `end --file` (ids), `list`, `list <status>`, `list --count`, `list --employer`; `records.py q
  outcomes` (by the entry's own stage and date, as before), `q employer`, `apply`'s id check; `searches.py seen` and
  `sites`; `sessions.py`'s job ids; `workflow_args.py`'s sent titles. `track.py queue`, `list --open`, `get`,
  `records.py q waiting`, `steps`, `stale` and `state` read the live jobs; `track.py brief`, `cheat_sheet.py` and
  `fetch_jd.py` read an archived job they are given by the index (one month file). The readers of full rows read
  the archive too (scope all): `track.py summary`, `replies`, `reopen`, `regrade`; `records.py check`; the export;
  `questions.py add`, `build`, `record` and `answer` (an archived job reads as ended); `reposts.py`;
  `collect_postings.py` (its tracked keys, its repost index, the employers' limits); `tune.py`; `usage.py report`;
  `feedback.py`; `career_view.py evidence`. A job's id is refused when it equals an archived one ignoring case.

## [0.77.0] - 2026-11-30

The application records in the new layout (`jobs.json`, `prep/<id>.json`) are written too. Commit 15 of the token
refactor's plan, stage S4. No folder is in it yet: only the tests make one. A folder in today's layout reads and
writes as before.

### Added

- `jobstore.py`, `NewStore`: the writer. `ready`, `find`, `put`, `add`, `save`, `save_tracker` (the jobs; a
  company's own keys stay refused until stage S6), `save_pipeline`, `plan` (with `before`: the other files' bases,
  checked before a prep file is written), `saved` and `files` give the callers what the old side gives them: the
  same form rows in memory; `put(row, job)` stages the job's prep file and makes the row its new summary in place;
  `full(row)` gives a writer its own copy. A row nobody changed is never rewritten or logged.
- `newlayout.py`: `stage` (a job split as `convert` splits it), `prep_bytes`, `updated` and `save`. The order of a
  write (design 15, 2.7): the base of `jobs.json` checked (STALE, exit 3: no file written); the changed rows checked
  against the schema (REFUSED: no file written); each prep file whose content changed, through a tmp file and a
  replace; then `jobs.json` through `recordlib.save`: one change-log line, `file: apply/jobs.json`, the changed ids.
  A prep file holding the same content (its canonical text: 1, 1.0 and true differ; indent and key order do not)
  keeps its bytes and its row's `prep_hash`; one that is no JSON is written anew with one line. The rows, the top
  keys and the `employers` and `processes` parts keep their order; a new job comes last, its new employer last in
  `employers`; a PIPELINE entry of no job (a `same_as` names it) is a `processes` item, and a job added under its id
  takes it, as on today's layout.
- A row is rebuilt only when it was put, its employer changed, or its form row or PIPELINE entry differs from the
  one read: every other row keeps its stored bytes, whatever it holds (`"own": {}`, step numbers, an unknown key).
  A rebuilt row or `processes` item holding a part the form has no place for is refused by name: an unknown key on
  it or inside `found`, `own`, `process` or its outcome, an outcome kind that is no ended stage, an outcome kind
  beside `process.stage` (the stage is read first). Example: `REFUSED: apply/jobs.json: D7: its stored found.extra
  has no place in the form, so this write would drop it: put the row right by hand`.
- An outcome's `by` (in `jobs.schema.json`) is carried as `mail` and `why` are: in the PIPELINE form, and kept by
  a put on its job.
- A job id a write may not take there, refused before anything is written: no safe file name for `prep/<id>.json`,
  a Windows device name, or another id (a job's or a `processes` item's) ignoring case. Example: `job id a1 equals
  A1 ignoring case: on Windows prep/a1.json is prep/A1.json: give the job another id; this job is not written`.
  `newlayout.convert` refuses by the same rule, and a job id equal to a PIPELINE entry of no job ignoring case.
- A cut between two files leaves a prep file newer than its row: every read goes on, `records.py check` names it
  (`prep: 1 prep file(s) not matching the row's prep_hash: A2 -> a write cut short: run its command again; a hand
  edit: put the file back`), and the command run again heals it. A prep value moved onto a row key the stored row
  lacks yet (`set ... apply_url=`) stays in the prep file too until the row has it.
- `records.py check` on the new layout names a prep file no row names (a write took the job's prep away, or an add
  was cut short): `prep: 2 prep files no row names: A4, R2 -> ...`. Nothing deletes it; the next prep written for
  that id replaces it.
- `newlayout.history_note(row)`: the note of a stored history row (its `outcome` when it holds both keys).

### Changed

- On the new layout these commands now write, each leaving the records as on today's layout: `track.py` add, add
  --file, set, set --file, end, end --file, sent, wait, todo add|done, role, step add|done|set|cancel, outcome,
  queue --plan, signed-in, reopen --apply, regrade --apply; `questions.py record` and `answer`; `records.py apply`;
  `collect_postings.py --add`.
- `questions.py record` and `answer` there: answers holding a decision (allow or exclude, which calls
  `employer.py decide`) end with one line before anything is written, naming the question: `decision-gamma: a
  decision answer calls employer.py decide, which the new layout does not take in this version: nothing recorded;
  the other answers can be recorded without it`.
- Still one line before any print or write there, exit 1: `track.py sync`, `employer.py decide` (refused whole: the
  company's verdict is in `jobs.json` until stage S6, so EMPLOYER_CHECKS alone would leave the verdict the readers
  take behind it) and `tune.py winner --apply`: `not on the new layout in this version: this command writes the
  employers' keys, which move there in a later one`. `track.py split` there: `nothing to split: the records are in
  the new layout`.
- A `jobs.json` row whose parts the mapping cannot read (`"process": "x"`, `"found": 5`, `"employer": []`, a step
  that is no object), or an id that is both a job and a `processes` item, ends a read with one line naming it.
  Example: `apply/jobs.json: job A5: process is string, not an object: put the row right (records.py check names
  it)`. `records.py check` names it by the schema (`shape`) and that line, in place of dying.
- `jobs.json` or a prep file that is no JSON says so, never "move it away" (on a migrated folder that would read
  the old files). Example: `apply/jobs.json is no valid JSON (line 1 column 2): put it right from its last good
  copy`. Before: `... is not this plugin's jobs file (version 1 with jobs): move it away`.

## [0.76.0] - 2026-11-30

A guarded or private value may reach the session's own applier in a message, for the one field that asks. The
person's choice on contradiction 6 of the review (0.73.0 kept the safer reading until they chose). Text only: no
script changes; `track.py brief --out` writes the same file.

### Changed

- The rule, for the whole list (date of birth, street address, references, criminal record, relatives at the
  company, health; the private answers: gender, demographic, EEO): the session that fills a form may give such a
  value to its own applier in the message that starts or resumes it, for that one field. The applier types it there
  and nowhere else and never repeats it in what it returns. Before: only the session typed it, in the held tab.
- Unchanged: a brief's file never holds one; never in a CV, letter, prepared answer, note, hand-off, report, shared
  file or a message to another session; never to a screen-and-prepare agent; never an ID number, a password or a
  card number, whoever types.
- `RULES.md`, "Honesty and what Claude never does": "never into a CV, letter, prepared answer, note, handoff,
  brief, report or shared file" is now "never into a CV, letter, prepared answer, note, handoff, report, shared file
  or a brief's file; the session that fills the form may give it to its own applier in the message that starts or
  resumes it, for that one field".
- `references/filling-session.md`: "the session types the value from the profile into the applier's held tab, in
  the form's own field; never invented, never in a file, a brief or a message." is now "the session reads the value
  from the profile and types it into the applier's held tab, in the form's own field, or gives it to that applier
  in the message that resumes it, for that field only; never invented, never in a file (the brief's file too), a
  hand-off or a message to another session."; "never handed to a screen-and-prepare agent or an applier" is now
  "never handed to a screen-and-prepare agent; to its own applier only in the message for the field that asks".
- `references/filling-applier.md`: "private answers are never in a brief: stop at the field and return it; the
  session types the value in your held tab." is now "private answers are never in your brief's file: stop at the
  field and return it; the session types the value in your held tab, or sends it to you for that field: type it
  there and nowhere else, and never repeat it in what you return."
- `skills/apply/SKILL.md`: "It never holds a guarded or private value: the session types those in the held tab."
  is now "The file never holds a guarded or private value: the session types those in the held tab, or sends one
  to its applier for the field that asks."
- `agents/applier.md`: one new line, "A guarded or private value the session sends you for a field (in a message,
  never in your brief's file): type it into that field and nowhere else; never write it to a file, a tab title or
  what you return." Its returned block names such a field "by its name, never the value".
- `references/filling-applier.md`, `OPTIONAL_FIELDS=fill`: "(the session types the person's answer in your held
  tab)" is now "(the session types the person's answer in your held tab, or sends it to you for that field)".
- `tests/run.sh`: the 0.73.0 checks and the 0.56.0 check that pinned the old sentences pin the new ones; a section
  for this release.

## [0.75.0] - 2026-11-29

The logins file in two versions. Commit 15 of the token refactor's plan, stage S7: no change of behaviour for
today's file; no command writes a version 2 file from a version 1 one, and no folder holds one yet.

### Added

- `scripts/loginlib.py`: LOGINS by its own `version` (absent or 1: today's rows; 2: each row's `id` its site's
  stored id, `name` the name it is shown by, `aliases` the names it had, `listed` the jobs a version 1 row listed
  that wait naming no site, no `jobs`). `load`, `read`, `rows_of`, `content` give today's row shape on both (a
  version 2 row: `id` the name it is shown by, unique in the file; `site` its stored id; `jobs` made at the read
  as `logins.py sync` files them, from the live jobs the caller gives); `find` (exact id, name, alias, stored id,
  then a site row's site key; a connector only by its own id, name or alias); `save` and `plan` write the file's
  own version through recordlib (STALE, exit 3; one change-log line) and never drop a row. One site is
  `trackerlib.site_key` plus sync's Workday host rule: a connector keeps its id, a job board its name
  (`linkedin`), any other site `site:<slug of its site key>`, with `~<8 hex>` when the slug loses a character.
  `to_v2`: the version 2 content, the rows of one site as one row with the state `merge_logins` shows (a sync row
  never gives it; the latest check, its `origin` with it; the plainest name; beside a row named by its Workday
  host, the named row's state, as `sync` folds it), the others' names into `aliases`, their keys into one `was`
  history item; a row with no place is refused by name. A loaded row is one site by its stored id; two rows of
  one stored id are refused; `"version": null` is version 1; a reader that cannot give the jobs passes
  `UNKNOWN` and the listed jobs are kept. An unknown version is refused in one line by every
  reader. Example: `logins version 3 is not known (this plugin reads 1 and 2)`.
- `logins.schema.json`: `version`, `aliases`, `listed`, `site`.

### Changed

- Through loginlib: `logins.py` (every command; on a version 2 file `set`, `seen`, `remove` find a row by its name, an
  old id, an alias or its stored id, never by another name of its site, and print the id as typed; sync files a job on
  its site's row as version 1 does), `export_dashboard.py` (`build`'s login block: a job naming an alias finds its
  row), `views.py` (`Records.logins`, `login`), `check_setup.py` (both LOGINS reads; an unknown version or a version 2
  row it refuses is one FAIL line, a tracker that cannot be read is named as TRACKER), `records.py` (`load_all`'s
  LOGINS read), `track.py` (wait's LOGINS read; `signed-in`), `usage.py report`. Each keeps its own default for a
  missing, unset or broken file. A version 2 file's rows take their jobs from the caller's own store or read.
- `logins.py` reads the tracker and PIPELINE through `jobstore.open(env, ...)` (stage S1a's port, for its last
  reader): `sync` with the defaults it had (`"all"` for the hosts, the excluded employers and their sites,
  `"live"` for the waiting jobs), `remove` with `unset={"tracker": {}}`, each file read once. The 0.70.0 lists:
  `logins.py` left `ALLOWED`, its two opens are in `OPENS`. On the new layout of the application records (0.74.0,
  read only) `logins.py sync` and `remove` now work: they read the jobs through the store and write only LOGINS
  (0.74.0 named them as not yet).
- `tests/run.sh`, the 0.74.0 equivalence run: the export's own time (its `meta:generated` row, to the minute) is
  set aside when two exports' files are compared; two exports on both sides of a minute failed the check.
- `tests/run.sh`: a version 1 home and its version 2 twin (`to_v2`): show, show --open, `q logins`, records.py check,
  check_setup --needs, usage stats and report, the export's logins; set (by name; by the old id), seen, remove, wait,
  signed-in, sync: the same lines but the listed ones. On version 1, as 0.73.0: the printed lines of the reads and the
  writes, the change log and the file byte for byte; STALE for set and signed-in; a missing file, a BOM, no `logins`
  key; `sync` and `remove` with TRACKER unset, missing or broken and PIPELINE unset or missing. On version 2: rows of
  other site keys stay apart, two rows of one name keep both, a listed job is freed by signed-in, sync files jobs as
  the read does, an unknown version is refused by every reader with nothing written; the second review's cases (origin
  with the state, a board only in the old id, a lone row named by its Workday host, set and remove by name, the host
  fold, crossing names and stored ids, listed kept with TRACKER unset, check_setup on a bad row, a null version).

## [0.74.0] - 2026-11-29

The application records in a second layout, read only: `jobs.json` and `prep/<id>.json` beside the tracker. Commit
15 of the token refactor's plan, stage S3. No folder is in it yet: only the tests make one. A folder in today's layout
reads and writes as before; a tracker file that is itself named `jobs.json` (no `JOBS` key) is today's layout too.

### Added

- `scripts/newlayout.py`: the new files and their mapping to the form the scripts hold today: `to_form`,
  `to_stored`, `read_jobs`, `read_prep`, `entry_of`, `process_of`, `form_tracker`, `form_pipeline`, and
  `convert(old_store, target)`, which writes every job of an old-layout store as the new files into another folder.
  It never writes into the folder it reads, deletes nothing, leaves a file holding the same bytes as it is (twice
  equals once) and refuses, by name and before any write, a target file with other bytes and a key or row it has no
  place for. A history row's note is `note` when stored and `outcome` in the form. Example: `{"jobs": 20, "prep":
  11, "employers": 5, "entries": 9, "processes": 1, "not_carried": []}`.
- `templates/schemas/jobs.schema.json` (`{version, employers, processes, jobs: {id: row}}`, the row's keys closed;
  `processes`: PIPELINE's entries of no job, which a `same_as` may name) and `prep.schema.json` (`{version, id,
  prep, job, _split}`). The vocabularies stay in `tracker.schema.json` and `pipeline.schema.json`: `recordlib` reads
  a `$ref` into another kind's schema.
- A `jobs.json` or prep file that is not this plugin's ends every read, in every read mode, with one line, exit 1.
  Example: `apply/jobs.json is not this plugin's jobs file (version 1 with jobs): move it away`. So does a `JOBS`
  naming the tracker itself.
- `recordlib.py`: the kind `jobs` (`JOBS`, default `jobs.json` beside TRACKER; not in the env template).
- `jobstore.py`: the switch (`layout_of(env)`: new when `jobs.json` exists; `open(env, layout="old")` reads the old
  files although it exists) and the new side of every read: `tracker`, `jobs`, `pairs`, `full`, `prep`,
  `has_prep`, `title`, `job`, `pipeline`, `known`, `verdict`, `files`, `base`, `layout`, `note_key`,
  `company_shape`, and `held_prep` (both layouts: a summary row's prep from its detail or prep file). The form is a
  `{companies}` tracker of split-style rows. Every job is live (no archive yet).
- On the new layout every write of the store (`ready`, `put`, `add`, `save`, `save_tracker`, `save_pipeline`,
  `plan`, and a writer's expanded tracker) ends with `the new layout is read only in this version`, exit 1, nothing
  written. `jobstore.refuse_writes(env)` says it first, alone, before any print or write: in `track.py` (add, set,
  end, sent, wait, step, outcome, role, signed-in, sync, `queue --plan`, `todo add|done`, `split`, `reopen` and
  `regrade --apply`), `employer.py decide`, `questions.py record` and `answer`, `records.py apply` (after
  `--check`), `tune.py winner --apply` and `collect_postings.py --add`. A dry run stays a read.
- `records.py check` on the new layout: `shape` checks `jobs.json` (its top level and its rows) in place of the
  tracker and PIPELINE; `prep` names a prep file that no longer matches its row's `prep_hash`, is missing or cannot
  be read. Example: `check: prep: 1 prep file(s) not matching the row's prep_hash: A2 -> a hand edit: put the file
  back`.

### Changed

- `check_setup.py`: on the new layout the Tracker and Hiring stages lines read `jobs.json`, and no "Tracker in one
  file" warning.
- `track.py split` (the dry run) on the new layout: `nothing to split: the records are in the new layout`, exit 1.
- "no job J7 in <file>" (`jobstore` find, `views.py`) names `jobs.json` on the new layout.
- Readers of a flat row's prep read a summary row's through `st.held_prep` (an unsplit row's own, as before):
  `searches.py rates` and `suggest`, `records.py check` (`sent`: a split row naming no cv is checked now, no longer
  left out), `collect_postings.py`'s backlog. Example: on a split tracker `searches.py rates` counts the fits it
  counts on the unsplit one. A detail or prep file that is missing or broken counts as no prep in `rates`,
  `suggest` and the backlog, as such a row did before, and leaves the row out of `sent`: none of them stops on it.
- `move_to_profile.py`: on the new layout its scan for repeated profile values skips `jobs.json` and `prep/`, as it
  skips the tracker and `details/`.
- `records.py check` on the old layout reads no `jobs.json` (a folder of that name changed nothing).
- `.gitignore`: `jobs.json`.
- `tests/run.sh`: h15, a made-up `{companies}` home with a job in every status and every row key, and its twin made
  by `convert`: `to_stored(to_form(row)) == row` (history notes of each kind); `st.full` and the store's reads equal;
  convert's refusals; the read equivalence run (`eq.py`: 43 commands and 4 file steps, each line with both exits and
  the prep files the twin's command opened; a pass needs the old home's exit 0 with output, or its written exit, and
  no stderr; the ones that cannot be equal listed with their exact difference); the writes refused with the one line
  alone, no file changed; `jobs.json` and prep files of another shape; a hand-edited row key and prep file named by
  `records.py check`; a split home's `searches.py rates`; a small twin of a `{jobs}` home.

### Not yet

- `logins.py sync` and `remove` read the tracker themselves: on the new layout they end with a traceback, nothing
  written (`tests/run.sh` lists it). Stage S7 ports them to the store. Writes on the new layout: stage S4; the
  archive: S5; the employers' verdicts in EMPLOYER_CHECKS: S6.

## [0.73.0] - 2026-11-29

Each rule in one place, read when its case starts. Commit 16 of the token refactor's plan (finding F11; the
review's section 5). Text only: no script, template, agent or hook changes; no rule's meaning changes, except the
contradictions below, each settled by the review's proposed owner.

### Added

- `RULES/employers-judging.md`: the categories and levels, the person's rules, the state lists and sanctions,
  recording a finding, the withdrawal. Read for a hand check, a level to judge, a finding, a decision or a
  withdrawal.
- `references/drafts.md`: `draft_answers`, an employer's AI rule, a form's question on AI, text the person wrote,
  a posting that closes while answers are drafted. Read by apply, write and plan where each drafts.
- `references/chrome.md`: the extension, reading a page, one browser, pages for the person, tabs. Read before the
  first Chrome call.
- `references/coordinator-cases.md`: a refused lock and the scheduled takeover, a fresh coordinator, the lesson
  route, a forwarded go-ahead, a hand-off's printed lines, the usage report. Each read at the line where its case
  starts.

### Changed

- `RULES/employers.md` -> `RULES/employers-judging.md`: the categories, levels, own rules, actions, one list, state
  categories, sanctions, records, recording a finding, the quick check, the withdrawal and a draft's recipient.
  `RULES/employers.md` keeps the run part, each under its own heading: the lookup order, a possible match, what
  stops an application, employee reviews, shared list updates, running applications.
- `RULES.md` "Honesty and what Claude never does" -> `references/drafts.md`: the `draft_answers` setting, the AI
  rule, AI questions, text the person wrote; the line on open free-text questions stays, with the pointer.
- `RULES.md` "Claude in Chrome" -> `references/chrome.md`: the extension, reading a page, one browser, profiles,
  pages for the person, held tabs, tabs and tab groups. The screenshot ban, the picture-only page, the bot check
  and "Never the Claude desktop app's built-in browser pane ..." stay in `RULES.md`, word for word; the file is
  read before the first Chrome call and before a page or a link is handed to the person.
- `RULES.md` "Keep learning about the person": the profile's refusals in one line, "A refused profile write: follow
  the refusal's own text.", with what the refusals' texts do not say.
- `RULES.md` "Honesty and what Claude never does": `APPLY=auto`, `send` in `ASK_FIRST` and `APPLY=list` as a table
  of three rows, then one line on where Claude always stops.
- `RULES.md`: the list of skills at the top goes (the plugin's listing shows them); the dated lines go, each rule
  kept as a fact line with an example. "Outcomes" sends to `RULES/hiring-steps.md` only for a sent job's outcome; a
  job not sent is one `track.py set` command.
- `skills/coordinate/SKILL.md` -> `references/coordinator-cases.md`: the scheduled takeover, a fresh coordinator,
  the lesson route, the forwarded go-ahead, the hand-off's printed lines, the usage report. Repeats of cenk-base's
  `coordinator.md` (a busy coordinator loses messages), of `RULES/run.md` (a to-do names its session by id; a
  sub-session's jobs in the sessions record; a hiring step done; `tab` and `steps`) and of `RULES.md` (the profile
  is any session's) go; dated lines go. 30,194 -> 24,436 bytes.
- `skills/coordinate/SKILL.md` "Pieces" -> `references/drafts.md`: an essays round checks the posting is open.
- `skills/cheat-sheet/SKILL.md`: the page opens before `RULES.md` is read; two rules stand in the skill: pay never
  on the page (it was there), and a new line, "The sheet is the person's: a local file on their own screen, never
  uploaded, shared or sent." (the skill sent nothing before; the line says so).
- The screenshot rule stands in `RULES.md`, `agents/applier.md` and the hook only; the copies in the apply, search,
  setup, coordinate and cheat-sheet skills, `filling-applier.md`, `install.md` and the Dover and LinkedIn search
  notes become pointers.
- `prepare` reads `RULES/hiring-steps.md` where its case starts: the Gmail step and a draft ("Mail"), a calendar
  event, a sent job's outcome; the coordinate skill keeps "never starts one alone" beside the fresh coordinator's
  pointer; `search`
  and `write` point to `RULES/employers.md` "Employee reviews" and `RULES/employers-judging.md` "Recording a
  finding".
- Contradictions (the review's section 5): the coordinator starts one session per piece (RULES.md, coordinate; a
  Plan row in "Pieces"); any session runs `questions.py add`, the page write stays the coordinator's
  (`RULES/questions.md`, RULES.md); "Every employer is checked before anything is prepared" goes; the application
  folders and page files are named views of the records; the name `send_mode` goes; RULES.md names the skills that
  read it at another point (coordinate, practice, cheat-sheet); a run's session is no fresh coordinator of the
  person's choice.
- `tests/run.sh`: a section for this release; the existing text checks that read a moved sentence read its new
  file.

## [0.72.0] - 2026-11-29

The folder and page scripts read the tracker and PIPELINE through the store. Commit 15 of the token refactor's plan,
stage S1b: no change of behaviour. Every script prints and writes what it did.

### Changed

- Read through `jobstore.open(env)`: `export_dashboard.py` (`build`, `records_view`; `dashboard-uploads.json` and
  `dashboard-checks.json` by `records_dir`), `build_app_folders.py` (its loads and pairs, `unset={"pipeline":
  jobstore.RAISE}`: an unset PIPELINE still stops the build), `cheat_sheet.py`, `fetch_jd.py`.
- `appview.Records(env, data, pipeline, store)`: a split row's detail through `st.full`. A company's detail file
  still through `expand_company`, which the store has not.
- Scopes: `"all"` in the export and the build (ended applications, the Excluded tab, repeats; a sent job's folder
  after it ended), `"live"` in the cheat sheet and fetch_jd.
- `tests/run.sh`: each ported load's old read and the store's give the same value or raise on the company, flat
  and split homes, faults too (a folder at the PIPELINE path among them); each script opens TRACKER and PIPELINE
  as often as before, and the store gives the same row objects at each call. Example: fetch_jd.py opens TRACKER
  once and PIPELINE never. The 0.70.0 lists: the four scripts left `ALLOWED`, `appview.py` names its
  `expand_company` reason, `OPENS` has their opens.

## [0.71.0] - 2026-11-29

The writers of the tracker and PIPELINE go through the store. Commit 15 of the token refactor's plan, stage S2: no
change of behaviour. Every command prints and writes what it did, in the same order, with the same exit codes.

### Added

- `scripts/jobstore.py`, the writer for the old layout: `jobstore.open(env, write="<script>")` reads as `record`
  and keeps each file's fingerprint (`st.base()`); `ready`, `find`, `put`, `add`, `save`, `save_tracker`,
  `save_pipeline`, `plan`, `saved`, `files`. Each is the code its script had, moved, or a call of recordlib's or
  trackerlib's own function. Example: `st.put(row, job)` is `check_base` (unless `ready()` checked), then
  `collapse_row`. Every `jobstore.open(...)` of 0.70.0 reads as before.

### Changed

- `track.py`: `load`, `save`, `ready`, `find`, `add_job` and `pipeline_load` are store calls; each `expand_row`,
  `collapse_row`, `expand`, `collapse` and PIPELINE save of `set_one`, `wait`, `todo`, `role`, `reopen`, `regrade`,
  `sync`, `step`, `outcome`, `brief`, `show`, `replies`, `queue --plan`, `sent`, `signed-in` and `end` is the
  store's; `regrade` reads PIPELINE through a store of its own (a plain JSON read, as before). `split`, `summary`'s
  company detail, `sync`'s company loop and the LOGINS reads keep their own code.
- `questions.py record` (its rows, its tracker write in `flush`), `employer.py decide` (its tracker write) and
  `records.py apply` (the files a line's command may write: `st.files`) through the store.
- The store's plain read takes a path that names a folder as a missing file (`os.path.isfile`; 0.70.0: it raised):
  `track.py regrade` and `sessions.py show` read such a PIPELINE as `{}` again, as before the store. Example: a
  folder `apply/pipeline.json`: `regrade` goes on.
- `tests/run.sh`: through the store, a tracker, a detail file or PIPELINE changed between a writer's read and its
  write still ends with STALE, exit 3, nothing written; the change log of a fixed list of commands names the same
  script and ids; `records.py apply` tells an applied line from an unchanged one; `add`, `set`, `wait`, `todo add`,
  `step add`, `outcome` and `end` leave the files as before on the company, flat and split homes. The 0.70.0 lists:
  `questions.py` and `records.py` name no tracker path now; `track.py`, `questions.py` and `employer.py` open
  writers.

## [0.70.0] - 2026-11-29

The readers of the tracker and PIPELINE go through one store. Commit 15 of the token refactor's plan, stage S1a:
no change of behaviour. Every script prints and writes what it did; the files keep their layout.

### Added

- `scripts/jobstore.py`: `jobstore.open(env)` and `records_dir(env)`; the store's `tracker(expanded)`, `jobs`,
  `pairs`, `full`, `prep`, `has_prep`, `title`, `job`, `pipeline`, `known`, `verdict`, `layout`, `note_key`,
  `company_shape`. Each calls trackerlib's or recordlib's own function. Example: `st.jobs()` is
  `flat_jobs(tracker)`. `read` (`json`, `record`, `lenient`), `missing` and `unset` keep each reader's own read and
  default. Example: `usage.py report` keeps its exit on an unset PIPELINE.

### Changed

- Read through the store: `views.py` (`Records`), `records.py` (`load_all`, `Batch.job`), `sessions.py`,
  `searches.py`, `collect_postings.py`, `reposts.py`, `tune.py`, `usage.py`, `variants.py`, `workflow_args.py`,
  `feedback.py`, `career_view.py evidence`, `questions.py add` and `build`, `employer.py` (`check --record`,
  `recheck-running`, `decide`, `limit`, `import-tracker`), `check_setup.py --needs`. The files kept beside the
  tracker are found by `records_dir`: searches.json, apply-ledger.jsonl, `.collect-links.txt`, `.collect-left.tsv`,
  searches-due.json.
- Each reader asks `scope="all"` where it reads ended jobs, else `"live"`; on this layout both are every job.
- `tests/run.sh`: the store equals trackerlib's form on the company, flat and split homes; each reader's default
  for a missing, unset or broken file and a BOM is its own; `env.path("TRACKER")` and `env.path("PIPELINE")` only
  in a listed set of scripts, each with its reason; each script's `jobstore.open(...)` arguments are listed, so a
  reader's read or default changes on purpose only. Example: `usage.py` opens with `unset={"pipeline":
  jobstore.RAISE}` twice.

## [0.69.0] - 2026-11-29

The application folders are a view of the records; the pages read the records. Commit 14 of the token refactor's
plan, part three (finding F16). The export's seven files are byte for byte the same with the index, without it and
with the job folders gone (the export time apart; tested on two made-up searches, both tracker shapes).

### Added

- `build_app_folders.py` writes `APPLICATIONS_DIR/index.json`, whole at the end of a build (a temporary file, then
  a replace): `{"version": 1, "built", "jobs": {<id>: {"folder", "fingerprint"}}}`. The fingerprint covers the
  job's row and detail, its PIPELINE entry (and the one it shares), its company's row and detail and employee
  reviews, its folder's name and file names, the stats of the CV and letter it copies, and the build's settings.
  Example: `{"J1": {"folder": "pending/2026-11-20 Acme - Engineer", "fingerprint": "9f86d0..."}}`.
- A job whose fingerprint is the index's, with its folder there, is left alone: no file of it is opened or
  written. One more printed line. Example: `212 applications: 9 written, 203 unchanged`.
- `appview.py`: a job's folder from the records (which jobs have one, the stage, the overview's head and step
  lines) and the index's reading; the folder labels (`OPEN`, `open_label`) moved here from `build_app_folders.py`.
- `overview.md`: a `## Fit check` section, the fit and its reason, which `role.md` showed, pay figures masked line
  by line (a reason of three paragraphs stays three).

### Changed

- `export_dashboard.py`, `cheat_sheet.py` and `fetch_jd.py` take a job's stage, steps and folder from TRACKER,
  PIPELINE and the index, never from an `overview.md`. With no index (a tree 0.67.0 built) each reads the folders
  as before. A job the index does not name is read from the records alone and has no folder until the next build.
  Example: `"folder": ""` on the page; `G1 NO FOLDER (run build_app_folders.py first)`.
- The lines of a folder that lags the records print only without an index: `duplicate folders`, `stale folders`,
  `folder stage`, `<n> steps in PIPELINE, <m> in its folder`. Every other `check:` line is unchanged.
- A broken or half-written index counts as none, with one line: the export's `check: the folders' index.json is
  not readable (JSONDecodeError): ...`, the build's `index.json: not readable (JSONDecodeError): every folder is
  built again`; the next build writes it again.
- With the index, two lines in their place, from folder names alone: `check: <n> jobs changed since the last build
  of the folders -> build_app_folders.py` and `check: folders not in the index: <n> (not on the page): <8 names at
  most> -> build_app_folders.py, or move them`. A folder with no job id, and a second folder of one job, are on the
  page only without an index.
- A records' view that fails on the index road (a `REDACT_FILE` that names no file or holds no regular expression,
  a `TRACKER_SETTINGS` missing or no JSON, a detail file missing or half written, a company row without a name) is
  one line, `check: the records' view failed (<error>): the folders are read instead`; the export goes on, exit 0.
- The fingerprint holds the sha256 of `build_app_folders.py`, `appview.py` and `trackerlib.py`: a release that
  changes them builds every folder once.
- One id on two tracker rows: the first row's folder and page row, on both roads.
- `role.md` and `prep.md` in a stale not-applied folder count as the build's only with its heading (`# Role: `,
  `# Prep: `); another is a session's own file and keeps the folder.
- An index that cannot be written (Windows refuses the replace while a reader holds it): `index.json: not written
  (PermissionError): the next build writes it`; no temporary file is left.
- A moved or deleted job folder is built again at the next build; so is one a file was moved into after its build.
- An unchanged job's generated file edited by hand stays until its records change.

### Removed

- `role.md` and the application-level `prep.md` are no longer written: nothing read them, and `prep.md` held the
  whole letter and the pay figure. Existing files stay; a step folder's `prep.md` is never touched.

## [0.68.0] - 2026-11-29

One command an event, a writer for `to-apply`, caps on free text. Commit 14 of the token refactor's plan, part two.
A command that records what already happened (an application sent, an ending, an outcome, a sign-in) is never
refused by this release's caps: its text is cut and the record written. `sent` and `set` to submitted or an ending
are never refused for a key or a key's value either: the key is left out and named.

### Added

- `track.py queue --plan`: each pending job of the queue's batch (its rounds' lines, never a held one) becomes
  `to-apply`, its note kept, a history row `planned: today's batch` with `planned` beside it; a job waiting on the
  person keeps its wait. The lines printed are `queue`'s own, then a count of at most ten ids. Example: `queue
  --plan: 2 set to-apply (J7, J9); the batch: 4`.
- `track.py sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]`: the row `set <id> submitted` writes,
  `cv_variant` beside `cv`; a variant whose PDF the prep holds records that PDF as `cv` (`set submitted` too). An
  argument is a pair when its key is one of `set`'s or it holds no space. Example: `sent J7 cv=Backend "ref=AB12
  confirmed"` keeps the note.
- `track.py signed-in "<site>"`: the site's login row (a site's, never a connector's) signed-in, origin person,
  through `trackerlib.set_login`, which `logins.py set` now uses; each job waiting on that sign-in back to the
  status it waited from, its wait and its to-dos naming the site into that history row; a click to-do naming no
  site stays and is counted. Each file's base is checked before the first write, then both are written. Example:
  `signed-in Acme Careers: 2 jobs back: J7 pending, J9 found, 2 to-dos removed`; again: `unchanged`; a site no row
  names: exit 1, nothing written.
- Caps on free text at the write (`trackerlib.CAPS`): note 120, to-do 120, wait 80, step name 60, outcome reason
  120, question 200, a session's waits 80, a login's note 120, not_fit 120. A plan or a wish (`add`, `set` to a
  status that is no event, `wait`, `todo add`, `step add|set`, `questions.py add`, `sessions.py set waits=`,
  `logins.py set`, `feedback.py add`) over its cap is refused in one line, nothing written. Example: `the note is
  163 characters, the cap is 120: shorten it`. An event (`set` to submitted or an ending, `sent`, `end`, `set
  --file` and `end --file` lines of those, `outcome`'s reason) is cut at a word's end with `...`, never after a
  digit or inside a link, and written. Example: `the note was cut to 120 characters (it had 163)`; one word over
  the cap: `..., inside its one word`.
- Known keys for `key=value` (`trackerlib.known_pairs`): `track.py add`, `set`, `sent` (the row's keys the scripts
  read), `logins.py set` (name, kind, fix, link, account, origin), `questions.py add` (its ten), `feedback.py add`
  (not_fit). A plan's other key is refused with the list; `sent` and `set` to an event leave it out and name it,
  a stray word too (masked for pay), and so a `platform_key=`, `mode_key=` or `cv_variant=` outside its list.
  `outcome` refuses a key it does not take, as before. Example: `left out: bogus= is no key of track.py sent
  (known: cv, letter, ...)`.
- `records.py apply`: the actions `sent` (a line whose first word after `sent` is a job) and `signed-in`; a `set`
  line to submitted or an ending that names a job is passed on whatever follows; a line's cut text or left-out key
  is printed with its number (`line 3: the note was cut to 120 characters (it had 300)`); an over-long plan line
  is refused alone. `references/handoff.md` names both lines.

### Changed

- `to-apply` is listed, counted and sent as `pending` is: `track.py sync`'s queue lines list both (before:
  pending only); `queue` gives a day's long-shot and weak room to a `to-apply` job first, lines and held lines
  printed in the order of before; a `to-apply` job whose fit says no apply (set by hand, or a skip since) is a
  held line, never in the batch (before: in the batch). Example: `held: J7 | Acme | to-apply, its fit is no apply`.
  `records.py q stale` and `variants.py`'s good-fit count leave out the plan's history row.
- `track.py outcome`: the line that refuses a key masks a pay figure in it. Example: `got 'offer=[private]'`.
- `track.py sync`: a planned job (its last row the plan's) whose new fit is a skip goes back to `pending`, with a
  history row `plan undone: the fit is a skip now`.
- `track.py end` and `end --file`: a detail over 60 characters is taken as the note, the detail left empty (before:
  refused).
- `set --file` and `end --file`: a line whose note was cut equals the saved one on a second run: twice writes once.
- `track.py set` and `add` take the row's keys the scripts read, `login`, `posted`, `country`, `other_urls` (a
  comma-separated list), `grade`, `salary`, `salary_target_eur` and `company` among them.
- `check_setup.py --needs`: "sign in to <site>: <n> planned" only for a site whose login row needs a sign-in, as
  `track.py queue` reads it; a site with no row takes no account.
- The sentences a script writes itself are shortened to the note's cap: `track.py sync`'s skip, `regrade`'s,
  `collect_postings.py --add`'s, `employer.py check --record`'s (a row holding the whole one is unchanged),
  `questions.py record`'s, `records.py apply`'s held to-do.
- `skills/plan` names `queue --plan` for the batch; `skills/apply` names `sent` after a submission and
  `signed-in` after a sign-in; `RULES/tools.md` the three and the caps.

## [0.67.0] - 2026-11-29

Status groups named once, a reason code for an ended job, three enums. Commit 14 of the token refactor's plan, part
one (finding F16). No file changes its shape: each new field stands beside the field it will replace, and a row
without it is read as before. A job ended by an older command carries no code and is read by its note's words.

### Added

- `tracker.schema.json`: the status groups `status_open`, `status_waiting`, `status_to_send`, `status_ready`,
  `status_sent`, `status_ended`; `trackerlib.py`: `is_open`, `is_waiting`, `is_to_send`, `is_ready`, `is_sent`,
  `is_ended`, `is_over` read from them. Example: `is_ended("skipped")` is true.
- An ended job's `reason` (15 codes) and `reason_detail` (a job id, a setting's key, a range; at most 60
  characters), on the row and its history row, beside the note. Example: `reason: repost`, `reason_detail: J7`.
- `track.py end <id> <reason> [<detail>] ["<note>"]`: the code's status (skipped, excluded, closed, declined or
  failed), the code and the detail; an unknown code or a detail over 60 characters is refused. `end --file`: many
  in one write. Example: `track.py end J8 pay-band "EUR 50-60k"`.
- The codes written by the scripts that end a job: `track.py sync` and `regrade` (a fit skip: `fit-hard`,
  `fit-cut-apply-fits`, `fit-cut-long-shots`, else `fit-skip`), `collect_postings.py --add` (`repost`,
  `duplicate`, `location`, `fit-hard`, `employer-limit`, else `other`), `employer.py check --brief --record`
  (`employer-excluded`), `questions.py record` (`employer-excluded`, `person-declined`).
- `platform_key`, `cv_variant` and `mode_key` (`trackerlib.platform_key`, `cv_variant`, `mode_key`; a text none
  matches, or a negation such as `not remote`, gives `other` or `unknown`): `track.py sync` writes them into a
  prepared job beside `platform`, `variant` and `setup`; the form step's schema takes `platform_key`. An agent's
  key outside the list is mapped and counted, a job without a platform's too (`other`). Example: `LinkedIn to
  company site` gives `company-site`.

### Changed

- The nine status lists of the review's 3.1 call the helpers; each answers every status as before (the tests
  compare them), and so does `views.py`'s queue list (`is_to_send`). `variants.py`'s `PASSED` and `DROPPED`,
  `views.py`'s needs-person and needs-captcha pair and `tune.py`'s skipped, closed and declined stay their own
  lists: none is a group.
- The readers of a note's first words read the code first and fall back to the words: `reposts.py`'s fit cache,
  `choices.setting_cut` (with it `track.py reopen` and `collect_postings.py`'s tracked jobs), `choices.regraded`.
  An unknown code (a newer plugin's), or one whose status is not the row's, falls back to the words. Example:
  `reason: repost` on a `found` row is read by its note.
- A cut's key is its sentence's first word, by words and by code: `weak` is `WEAK_PER_DAY`, else
  `LONG_SHOTS_PER_DAY`.
- `track.py set` writes no code; a new status or note it sets removes one. `reopen` and `wait` remove it.
- `track.py add` and `set`: `platform_key=`, `mode_key=` and `cv_variant=` take a key of their list (`other` too),
  else are refused with it; `cv=` and `platform=` also write `cv_variant` and `platform_key`. `mode=` stays free
  text. Example: `mode="Hybrid, 2 days"`.
- An unknown code is echoed masked and cut to 40 characters (`end`, `end --file`).
- A question's status `done` is read as `answered` and written as `answered` at the next save of `questions.py`.
- `employer.py check --record` says `(track.py end --file)` in its line; a line `end --file` refuses is printed
  and not counted as recorded, as `collect_postings.py --add` prints it. Example: `end --file: line 1, X1, not
  changed: the id is on 2 rows`.
- `references/filling-session.md`: a form's pay band is `track.py end <id> pay-band "<range>"`; `RULES/tools.md`
  names `end`; `RULES.md` (a paid plan) and `skills/apply` (an employer's limit) name `track.py end <id> paid-plan`
  and `employer-limit`.

## [0.66.0] - 2026-11-29

The master record's migration. Commit 13 of the token refactor's plan, part two (finding F17):
`career_view.py migrate` moves a master record from schema 1 to 2 and is the only writer of `meta.schema`. Built
and tested on made-up records only; its first run is a dry run on a copy, with the person.

### Added

- `career_view.py migrate [--apply] [--steps <a,b>]` (`scripts/migratelib.py`): a dry run by default that writes
  nothing and prints counts and key names only, never a value; steps in this order: `answers` (`form_answers` to
  `answers`, a text over 80 characters to `long`, `date` to `as_of`; `typed`, `question` and `history` to the log),
  `log` (named keys and keys by pattern to `career-log.jsonl`, one line an item; `decisions` only the items whose
  scope is not employer, when one carries a scope), `archive` (named keys to `archive/<key>.json`, an existing file
  never overwritten), `facts` (fact lines of the named holders to `facts` as `{key, value, as_of}`), `bullet-ids`
  (`e<n>` and `<item id>-<n>`, an id never given twice). Example: `answers: would move 35 keys to answers, 4 to
  long, 9 with typed words to the log`. Also printed: the size before and after, the keys no step takes with their
  sizes, the parts a holder's fact lines leave, and `check`'s line as it would read after.
- `--apply`: the backup `<record>.before-migrate-<stamp>.json` (a byte copy, read back), the marker
  `career-migrate.pending.json`, the archive files, the log lines, then the record through `recordlib.save`
  (`meta.schema` 2, `meta.migrated` `{step: date}`), then the marker goes. A run cut short is finished by the next
  `--apply` (each log line and archive file once); a marker of another record state, or other migration lists,
  stops it; a second `--apply` changes no file. Each file is synced before the next step. Refused before the first
  write, nothing written: a record changed since it was read (STALE), a place the steps write that would not pass
  `career.schema.json`, a planned record one of careerlib's readers at schema 2 refuses (the dry run names the
  place). A STALE stop after the marker removes this run's marker; its archive files and log lines stay. When
  `recordlib.save` replaced the record but could not write its change-log row, the line says the record is
  migrated.
- `templates/career-migrate.json`: the moves of the keys the plugin writes: `log` learnings and decisions,
  `archive` open_questions and sources. The person's `career-migrate.json` beside the record adds to its lists. A
  file that cannot be used is one line and exit 1. Example: `career-migrate.json: log is not a list of texts`. So
  is a `log_key_patterns` entry that meets a field name of schema 2 or a key the steps own (example: `date`), and
  an archive key that is a device name of Windows (example: `com1`).
- `references/career-migration.md`: the road for the session that migrates with the person: the dry run on a copy,
  what their file may name, `--apply`, going back, the steps that follow.

### Changed

- `recordlib.py` reads `patternProperties`; `career.schema.json` lets a key of `answers` that starts with `_` (a
  note, carried over by the migration) be any value.
- `RULES/tools.md`: the `career_view.py` lines name `migrate`.
- `career_view.py answer` at schema 2: an answer that is no text (one left in `form_answers`) prints as JSON, as
  at schema 1. Example: `true`, not `True`.

## [0.65.0] - 2026-11-29

The master record in two shapes. Commit 13 of the token refactor's plan, part one (finding F17): the readers of
the master record take schema 1 (no `meta.schema`, or 1) and schema 2 (`meta.schema` 2), and its writers write
the shape the record is in. Nothing sets `meta.schema`: `career_view.py migrate` does, in the next release. On a
record at schema 1 the parts, `get`, `answer`, `set` and `questions.py` give what 0.63.0 gave; the collector's
languages do not (see Changed).

### Added

- `careerlib.py`: one reading layer for both shapes: `schema_of`, `answers_given`, `answer_entries`,
  `stored_answer`, `put_answer`, `bullets`, `never_claims`, `answer_keys`. An answer at schema 2 is
  `answers.<key>`, `{value, unit, long, as_of, source}`; its text is the value with its unit, else `long`. Example:
  `{"value": 2, "unit": "month"}` reads `2 months`, `{"value": 75000, "unit": "EUR"}` reads `75000 EUR`. A key of
  schema 1 on a record at 2 (a migration step not run yet) is read where the new key is missing; a top-level
  never-claim list and `rules.never_claim` are joined.
- Any other `meta.schema` is one line and exit 1 (a refused line in `records.py apply`, a FAIL line in
  `check_setup.py`) for `career_view.py`, `questions.py`, `records.py`, `check_setup.py`, `workflow_args.py`,
  `move_to_profile.py`, `searches.py` and `collect_postings.py`. Example: `MASTER_RECORD is at schema 3: this
  plugin reads 1 and 2; update the plugin`. `track.py sync`'s script check reports that the master record cannot
  be read. A broken entry at schema 2 is one line too. Example: `MASTER_RECORD answers.notice_period: not the
  shape of schema 2 (templates/schemas/career.schema.json)`.
- `templates/schemas/career.schema.json`: schema 2 (answers, experience bullets with tags, skills, scope, facts,
  rules, a structured pay rule); only `meta.schema` is required. `recordlib.py` checks the parts a write changes
  against it on a record at 2, as for the other records.
- `templates/answer-keys.json`: the answer keys with type, unit and aliases (notice_period, work_permit, relocation,
  start_date, years_of_experience, heard_from, pay_expectation, languages); the person's own `answer-keys.json`
  beside the master record is read after it.
- `templates/career-parts.json`: a `"schema 2"` set of parts with budgets (fit 10,000 characters, form 8,000,
  letter 24,000, review 32,000, screen 8,000, facts none), used for a record at 2; the person's parts file may hold
  its own. A file without one: its parts apply at schema 2 as written, and `check_setup.py` says so in a WARN line.
  A part at 2 prints the answers as `form_answers`, each `{answer, date}` with `long` when the record holds both,
  and never `typed`, `question` or `history`.
- `career_view.py check`: counts only, on either schema. Example: `check: 12 values over 80 characters, 3 with
  first-person words, 40 facts as one string, 5 keys outside the vocabulary, 9 items with no id`.
- `career_view.py evidence --job <id> --limit <n>`: at schema 2, the bullets whose skills or domain tags meet the
  job's must-haves, gaps and requirements, most matches first, as `[{id, text}]`. A record at 1, or a job with no
  fit result: one line, exit 1.

### Changed

- `career_view.py get`, `answer` and `set` at schema 2: `form_answers.<key>` names `answers.<key>`. `set
  form_answers.notice_period '"2 months"' --old '"1 month"'` compares `--old` with the answer's text and stores the
  new text (`value`, or `long` over 80 characters; a number keeps the unit; today as `as_of`); the replaced entry
  goes to `career-history.jsonl` under `answers.<key>`.
- `career_view.py set meta.schema` and `set meta` are refused at both schemas, and so is a hand-off's `fact
  meta.schema=...` line: `meta.schema is set by career_view.py migrate only`.
- `questions.py` at schema 2: `add fact` refuses a key outside the answer keys (`--new-key` adds it to the person's
  `answer-keys.json`; an alias names its key) and says when the record already holds the answer; `answer` writes
  `answers.<key>`, the replaced entry to `career-history.jsonl` and `typed=` to `career-log.jsonl` (`{at, key,
  typed}`), never into the record.
- `records.py apply`: a hand-off's `fact form_answers.<key>=...` line reads `answers.<key>` on a record at 2.
- `collect_postings.py`, at both schemas: a posting's required language is now checked against the profile's
  `person.languages` too, then the record's `languages`, so a posting can be kept or left out differently than at
  0.63.0. A profile that cannot be read is one line on stderr. Example: `the profile's languages are not read
  (ValueError): the master record's alone`.
- `check_setup.py`: the career-part lines use the schema-2 budgets on a record at 2.
- `RULES/tools.md`, `RULES/questions.md`, `skills/apply/SKILL.md`, `references/filling-session.md`: where an answer
  is stored at schema 2.

## [0.64.0] - 2026-11-29

The search prints counts and exceptions. Commit 12 of the token refactor's plan (finding F14). Every command,
option and workflow argument of before keeps working; each shorter default names the option that prints the rest.

### Added

- `employer.py check --file <search.json> --brief`: the search file's employers, each by `check`'s own view; one
  line for each that is exclude, a possible match or due a recheck, then one counts line. Example: `checked 25: 1
  exclude, 1 possible, 2 recheck, 9 never checked`. `--record`: each excluded employer's jobs of the file become
  `excluded` with the note `employer excluded: <category>`, by `track.py set --file`, and one line counts them; a
  job already so, sent or ended is left, so a second run writes nothing. Without `--record` nothing is written.
- `track.py sync` logs the run's funnel row, once a journal, with the journal's path, counted as the workflow counts
  them: fit checks and fit stops by employer (after the person's cut, as the workflow's `fits`), cheap checks
  started and those whose result excludes the employer (the workflow's `decide` on the cheap check's result). A
  journal with no fit or cheap check logs none; `--no-funnel` logs none (`tune.py winner --apply` passes it).
  Example: `funnel row logged: fit 3 of 5 stopped, employer check 1 of 2`.
- `track.py sync` prints one count line per grade. Example: `this run: 9 jobs fit-checked at 4 employers: 2 high, 1
  normal, 6 skip`.
- `workflows/screen-and-prepare.js`: every return holds `employers`, `fit_ran`, `quick_ran`, `fit_stops`,
  `quick_stops`, `failed` and `grades`: a run script's as before, the list of employers as its last item, marked
  `counts: true`.
- `collect_postings.py --list`: the per-posting lines of before.
- `searches.py due --all`: every line, nothing kept.

### Changed

- `skills/search`: step 3 is `employer.py check --file <outDir>/search.json --brief --record`, the lookup writes
  `--out <outDir>/lookup.json`; step 4 runs the funnel by its run script (`workflow_args.py --search ... --lookup
  ... --script <outDir>/run.js`, then the Workflow tool with `scriptPath`); the report is the counts and the
  exceptions (an excluded employer, a possible match, a held source) and the jobs to apply to.
- `collect_postings.py` prints counts by default: per source the searches read and the new postings, per reason the
  postings left out. Example: `left out 14: 9 title rule, 3 seen before, 2 other language`. Kept whole: `HELD`, a
  search or page not read, the other-language filter's notice, no Remote Rocketship page, every text to save from
  Chrome. `--out` writes the same file.
- `searches.py due`: a `held:` or `outside the scope:` line is whole at the day's first `due` and when new or
  changed; later the same day one counts line. Example: `held 1, outside the scope 2: searches.py due --all`. The
  lines are kept in `searches-due.json` beside the tracker, by `export_dashboard.py`'s `seen_lines` and
  `keep_seen` (a `path` argument added); `due --all` and `due --json` write nothing. The due rows and `due --json`
  are unchanged.
- `track.py sync` lists the queue's jobs of its own journals only, then one line counts the others. Example: `3
  pending jobs of earlier runs not listed: track.py sync <journal> --all, or track.py queue`. `--all`: every line.
- `variants.py funnel` after a sync that logged the same run (the newest funnel row, written by sync today, with
  the result's `fit_runs` and `quick_runs`): no second row, nothing written, one line. Example: `track.py sync
  logged this run's funnel row (journal.jsonl): no second row`. Anything else appends a full row, as before. The
  usage log is only appended to. A list result's counts item is no employer.

## [0.63.0] - 2026-11-29

The form step names its keys; a script check, reported only. Commit 11 of the token refactor's plan (finding F12),
without its saving: the review agent reviews every prepared application, as before. A keyed answer that equals the
record does not prove that its key fits the question, so `track.py sync` only reports what a script finds. The fit
step, the fit prompts and every record's format are unchanged.

### Added

- `workflows/screen-and-prepare.js`, the form step: an answer that is the value of `form_answers.<key>` word for
  word carries that key (`answers[].key` in the prepared file); any other answer has none. Example: `{"question":
  "Notice period", "answer": "1 month", "key": "notice_period"}`. Its reply is the file's path, as before.
- `workflow_args.py`: each job with a pay figure gets `pay_typed` beside `pay` in its employer's jobs file, the
  figure rounded by `paylib.py` in its own currency and period; `pay` stays. Example: `"pay": "73200 EUR gross a
  year", "pay_typed": 75000`. A figure that is not one amount, one currency and one period gets none, and one line
  counts those jobs. Example: `pay_typed not set for 1 job: the pay figure is not one amount, one currency and one
  period; the form step rounds it with fx.py`. No pay figure is in a printed line or in `args.json`.
- `paylib.py`: `figure(text)` reads a pay figure's text and `typed_of(text)` rounds it. Example: `6,667 EUR a
  month` gives 7000; `70-80k EUR a year` is not read.
- `make_letter_pdf.py --job-file <file> --job <id> --write-back`: writes `letter_txt` and `letter_pdf` into that job
  of the file, with forward slashes, and says so in a second line. A second run changes nothing. Example:
  `unchanged: job J7 of acme-1.json already holds both paths`. A file that is no JSON any more once the PDF is
  built: one line and exit 1, the paths not written. Every call form of before works as before.
- `track.py sync`, a script check of the prepared files' apply jobs, reported only. One count line. Example: `script
  check (reported only; the review agent decides): 6 apply jobs, 4 would pass, 2 would not`. Then one line a job
  that would not pass, with the key or the reason and never a value. Example: `J7: form_answers.notice_period
  differs from the record`. It finds: a letter or a draft answer (no script reads one); a pledge answered (a
  question the fit check marked `pledge`, or a statement that starts "I certify" and the like); a guarded item
  answered with a value, by its key or by the question's words (date of birth, age, street address, references,
  criminal record, an arrest, a background check, relatives or knowing anyone at the company, health,
  accommodations); a select's answer that is not one of its options; an answer with no key, with a key the record
  lacks (a pending answer counts as none) or holds as no text, or that differs from the record (blanks apart); a
  salary that is neither 0 nor the job's own pay figure rounded by `paylib.py`. It changes no job's `review`,
  holds and releases nothing, writes no file and never changes the exit code. "Would pass" is no review. Example: a
  visa question answered "Yes" with the key `willing_to_relocate` equals the record and is wrong.

### Changed

- The form step: the salary is the job's `pay_typed`, with no `fx.py` call, where the fit check's salary is the pay
  figure's amount and the form asks pay in that figure's currency: the number `fx.py` gave before. Any other salary
  (another amount, another currency, a job with no `pay_typed`) is rounded with `fx.py`, as before. Example: a job of
  a call that passes no jobs file is rounded with `fx.py`.
- The write and review prompts build a letter with `--write-back` and no longer type its paths into the JSON.
- No prompt asks an agent to prove that the prepared file parses. The form and write prompts no longer name the
  Edit tool, which `agents/former.md` and `agents/writer.md` do not list; the review prompt keeps it
  (`agents/reviewer.md` lists it).
- `track.py sync` holds every job of a prepared file that is no JSON. Example: `T1: not reviewed: held for the next
  run`. Before, such a file ended the sync with a traceback.
- `track.py sync` holds an apply job whose `review` is anything but exactly `done`. Before, only `due` was held,
  and `Done`, an empty text or `null` went on to a prep. A job with no `review` at all is decided as before: held
  after a form step of the same run, prepared from a fit result alone or an older file.

## [0.62.0] - 2026-11-29

Commit 10 of the token refactor's plan (finding F6; lessons 246, 247): the fit check reads a posting's saved form
in place of the board's API, and a second version of its prompt is built only for a variant that names it. With no
variant the fit prompt is the one of 0.61.0, to the byte; no record changes its format. Not part of this release:
`v2` as the default (the comparison days decide), and a saved form for Ashby.

### Added

- A Greenhouse posting's form is saved beside its saved text, as `<job id>.questions.json` in `POSTINGS_DIR`:
  `{"open": "yes", "letter_field": "yes|no", "questions": [{"question", "kind": "fact|select|free_text",
  "options": []}]}`, from the job's JSON with `?questions=true`. A text field is `fact`, a textarea `free_text`, a
  select `select` with its labels; a cover letter field sets `letter_field` and is no question (by its label only a
  file field or a textarea: "Did you attach a cover letter?" as a select stays a question); another file field is a
  `fact` named `<label> (file upload)`; a hidden field is left out. The file holds the form's own words only.
- `fetch_jd.py --posting` saves it with the text. Example: `G1 form saved: 6 questions -> G1.questions.json`. A
  form that cannot be read writes no file and stops nothing. Example: `G1 form not read <link> - HTTPError HTTP
  Error 404: Not Found`.
- `collect_postings.py` saves it from the answer its location check reads (the same call, now with
  `?questions=true`), and passes a form read in the same run as the job's `questions_file`, as it passes
  `text_file`; a file of an earlier run is not passed. Example: `2 posting forms saved for the fit check
  (Greenhouse)`.
- `workflow_args.py`: an employer's entry names each saved form, `questions_files: {job id: file}`; none on a
  list run. A call without it runs as before.
- `workflows/screen-and-prepare.js`: a second fit prompt, built only when the run's variant gives its fit step
  `"prompt": "v2"`. Example, in the variants file: `"fit": {"model": "sonnet", "effort": "low", "prompt": "v2"}`.
  In it: the record part, the jobs file and every text and form file are read in one first message; a job with
  `questions_file` copies `open`, `letter_field` and `questions` from it and fetches no API; WebFetch is loaded
  only for a job that lacks its text or its form; a hard gap or a closed posting returns `gaps`, `reason` and
  `must_haves` only, while a job to apply to still carries its `requirements`; the gap rules are a numbered list,
  one kind a line, in the first version's words; the clues file is not read. Rule 1 holds one more hard case
  (lesson 246): a role of another kind than the record's, judged by its must-haves and not by its title. Example:
  a "Team Lead" whose must-haves are payments advisory and compliance, for an engineer's record.
- The second prompt has its own schema: the first one's, with `requirements` and `questions` not required. The
  first prompt's schema is unchanged: every field of 0.61.0 is required.
- `variants.py models` passes the fit step's `prompt` on, `v1` (the default) or `v2`; another value, or a prompt
  on another step, is refused. Example: `variant a: step fit: prompt 'v3': only the fit step takes a prompt, v1 or
  v2`.

### Changed

- The grade, in the workflow and in `choices.py grade` alike: a job to apply to that holds its `must_haves` and no
  `requirements` list is not graded and never prepared, since the title rules read the requirements; the next run
  checks it again. Example: `unread: no requirements returned; the next run checks it again`. A hard gap or a
  closed posting needs none. Example: a hard gap with no `requirements` is skipped by `track.py sync` as "fit: a
  hard gap: on-site in Oslo". A result that holds the list, an empty one too, is graded and synced as before.
- `LETTERS=always`: a job whose form the fit check could not read (no letter field known and no question) gets a
  letter prepared, as a job with a letter field does (lesson 247), when its posting is open, has an apply link and
  is no LinkedIn Easy Apply. With `asked` or `never` nothing changes. Example: a JOIN job with `letter_field`
  "unknown" and no question gets one; an Easy Apply job gets none, as before.
- A variant's `prompt` is not passed to the fit agent as an option: only its model and effort are.

## [0.61.0] - 2026-11-29

Commit 6 of the token refactor's plan (finding F3): the parts of the master record that `career_view.py` prints
are data, each with a size budget. With no parts file of the person's, `screen`, `fit` and `facts` print what they
printed, to the byte; no record changes its format. The person's own parts file and its budgets are not part of
this release: the job-search side writes them with the person.

### Added

- `templates/career-parts.json`: the default parts, `{"version": 1, "drop_keys": [], "drop_key_patterns": [],
  "parts": {"<name>": {"budget", "paths", "person", "extra"}}}`. `paths`: what the part holds of the master
  record; `person`: the keys of the profile's person it shows; `extra`: computed lines by name (`never_claim`,
  `form_answers`, `employment`, `form_facts`); `budget`: its size limit in characters, `null` in every default.
- The person's own parts file narrows the defaults: `career-parts.json` beside the master record, or the file
  `CAREER_PARTS` names (new and optional, declared in `job-search.env.template`). A part it names keeps each
  field the file does not give; a new name is a new part. Example: `{"parts": {"fit": {"budget": 10000}}}` keeps
  fit's paths.
- A path: dotted keys; `[]` every item of a list, or every value of an object; `[key=value]` the items whose
  field is that value; a last `{a,b}` keeps only those fields of each item. Two paths into one list add up.
  Examples: `skills.levels`; `experience[].achievements[]{id,text,status}`; `decisions[scope=employer]`.
- `drop_keys` and `drop_key_patterns` (regular expressions, compiled once and matched against key names only)
  leave those keys out of every part, at any depth. Example: `"drop_key_patterns": ["_words$"]` leaves out
  `typed_words`. A pattern over 100 characters is a fault of the file.
- `career_view.py form`, `letter` and `review`, each with `--out <file>` as the older parts. `form`: the fit
  part's paths, the form answers as `{key: answer}`, the never-claim lists, the person keys of facts,
  `employment`, `form_facts`. `letter`: facts without the form answers. `review`: facts, each form answer as its
  `answer` and `date` only.
- `career_view.py sizes`: one line a part, numbers only. Example: `fit 32,619 characters (budget 10,000): over`;
  within the budget `: ok`; a part with no budget: `facts 25,104 characters`.
- `check_setup.py`: a WARN for a part over its budget and for any part over 90,000 characters, which one Read
  cannot return whole; with `--all` an OK line a part. Example: `WARN  career part fit - 32,619 characters, budget
  10,000: narrow its paths or drop keys in the person's career-parts.json (career_view.py --help)`. A parts file
  that cannot be used, or a `CAREER_PARTS` that names no file: `FAIL  Career parts file - <file>: <fault>`,
  whether or not the master record can be read.
- `workflow_args.py` writes `form.json`, `letter.json` and `review.json` beside the three older parts and passes
  `formRecord`, `letterRecord` and `reviewRecord`; every older argument stays. An employer's entry names each
  posting's saved text where one was saved, `text_files: {job id: file}`; none on a list run.
- `scripts/careerlib.py`: the code behind the parts, shared by `career_view.py`, `workflow_args.py` and
  `check_setup.py`.

### Changed

- What a part leaves out: `form`, `letter`, `review` and a part with a new name leave out each item whose
  `status` is `pending` and print a form answer as its `answer` and `date` only. `screen`, `fit` and `facts` do
  the same once the person's file exists; with none they print the record as stored, as before.
- A person's file never widens what a part shows of the profile: its `person` keys and the lines `employment` and
  `form_facts` stay within the default part of its name (a new part: within facts), and a path that starts with
  `person`, `private` or `contacts` is refused, as `get` and `answer` refuse those keys.
- A parts file that cannot be used is one line and exit 1, never a traceback or a value of the record: not JSON,
  an unknown key, a path or a regular expression that cannot be read, a `CAREER_PARTS` that names no file, and,
  with the person's file present, a word that is no part. Example: `<file>: part fit: path
  'experience[.achievements' cannot be read: [] or [key=value] is expected at character 11`.
- `workflows/screen-and-prepare.js`: the form prompt reads `formRecord`, the write prompt `letterRecord`, the
  review prompt `reviewRecord`, each listing what its part holds. A call that passes none of the three reads
  `factsRecord`, listed as before. The never-invent and guarded-items sentences are the same words in all three.
- With `draftAnswers` on, the write prompt reads `reviewRecord` in place of `letterRecord`: its free-text drafts
  need the form answers, which the letter part leaves out.
- The write prompt gets, for each letter job, the posting's saved text file and the must-haves and gaps the fit
  check read (`LETTER JOBS`, after the prompt), and reads a posting from "the text file first; WebFetch only when
  it has none". A `pay_below` gap is left out of it: its words hold a pay figure.
- `workflow_args.py` builds the six parts in its own process, the record and the profile read once, where each
  part was a `career_view.py` call of its own. With no readable profile it says so once on stderr, in the words
  `career_view.py facts` prints, and still writes the six files. A part's file that cannot be written ends in
  one line and exit 1. Example: `form.json: cannot be written (PermissionError)`.
- A part of a master record that is missing or no JSON object ends with one line, `<file>: no readable master
  record: <the error's name>`, where a traceback came before.
- `skills/write`: the person's background is `career_view.py letter --out <file>`, read once. `RULES/tools.md`
  names the six parts, `sizes`, the parts file and `careerlib.py`.
- A session that holds the older text calls `career_view.py facts` and passes `factsRecord`: both work as before.

## [0.60.0] - 2026-11-29

Commit 4 of the token refactor's plan, part two (findings F4, F9, F18): the run's script steps in four commands.
No called script prints anything it did not print before, and no record changes its format.

### Added

- `run.py`: four commands, one call each with the coordinator's own session id. `start`, `checks` and `finish`
  take or refresh that session's lock (`sessions.py lock`); `turn` only reads and takes none. Each runs the
  plugin's scripts as they are, as subprocesses on the same env file, and prints only the lines that need action,
  a pay figure in them masked. It writes no record itself. A script that fails prints `FAILED <script> <step>:
  <its first error line>` and the others still run; in that line the home folder reads `~` and the transcripts
  folder `<transcripts>`. Example: `FAILED employer.py shared-update: EMPLOYER_CHECKS is not set in
  job-search.env`.
- No call can hang: a script may take 300 seconds (`token_report.py` and `export_dashboard.py` 600), then it is
  ended and named, and the later steps still run. Example: `FAILED token_report.py --days 1: timed out after 600
  s`. `RUN_PY_TIMEOUT=<seconds>` in the environment replaces both limits (the tests set it low).
- `run.py start <id> by-hand|scheduled`: first the usage log, before any lock. A run started under 6 hours ago
  with no end row: one line, exit 2, nothing locked or logged. Example: `a run started 2026-11-29 15:02 has no
  end row (under 6 hours ago): no new run started`. A log that cannot be read: `FAILED usage log: not readable
  (JSONDecodeError): no run started`, exit 1. Then the lock (refused: the refusal, exit 1, nothing logged),
  `variants.py current`, `usage.py log run started "<by hand|scheduled>" [variant=<name>] session=<id>`,
  `choices.py show`, `statusline.py read`, and one line. Example: `run started 19:02 (scheduled); apply: auto,
  high fits, sent alone; plan used: 5 hours 23%, 7 days 41%; variant default`. A part no script gives is left out
  (no status line file: no `plan used`). An open run of 6 hours or more is logged `run stopped` first, and the
  line ends with `; the run of 2026-11-28 19:02 had no end row: logged stopped`.
- `run.py checks <id>`: `employer.py shared-update` as a dry run, `check_setup.py --needs` (`needs: <its line>`)
  and `check_setup.py` (its WARN and FAIL lines, then its count; ended with no count line: the WARN and FAIL
  lines it printed, then `FAILED check_setup.py setup check: ...`). Each is logged as a step: `shared list`,
  `needs`, `setup check`. The dry run: an `updated:` line per item, then the `--apply` that is due; nothing while
  the list is the one taken in last. Example: `shared list: 1 to ask, 2 updated -> each ask on the Questions
  page, then employer.py shared-update --apply`.
- `run.py checks`, the `ask:` lines: one line an employer, as the Questions page keeps one question an employer,
  with its `questions.py add decision` command. An item with several changed categories names each one's
  category, fact and source in the detail; the command's category and source are the first change's. A double
  quote inside a value is printed as a single one. Example: `... | questions.py add decision "..."
  employer="Acme" category=climate detail="climate: fined for dumping (https://example.com/a); defence: sells
  'dual-use' parts (https://example.com/b)" source=https://example.com/a`.
- `run.py turn <id>`: `usage.py run-due`, one read of the coordinator's transcript, `export_dashboard.py
  --check`: at most four lines, then the check lines that name no page; it logs no row. Example: `run: not due:
  today's run is at 19:00`, `context: 140k since 2026-11-29: keep`, `pages: current`, `checks: 2 new, 9
  unchanged`. A context that says hand off carries its cost: the median W of the transcript's last 10 requests
  and of its first 10. Example: `context: 245k since 2026-11-23: hand off (30k W a call; fresh 14k)`. No
  transcript with the coordinator's title: `context: no coordinator transcript`, and no folder's path. A page
  behind the records: `pages: behind (index.json actions.json; Questions page: 2 file(s))`. The check's
  `connectors not checked` line is left out: the run's setup check reads the connectors.
- `run.py finish <id> ok|failed|stopped`: `usage.py log run <result> session=<id>`, `token_report.py --days 1`,
  `variants.py count`, `records.py state --write`, `sessions.py unlock`, `usage.py due`. Example: `run finished
  21:40 (ok)`, `tokens: run 2026-11-29T19:02 default 38 min main 1.23M agents 0.50M ...`, `counted: run
  2026-11-22T19:02 variant default: 3 good-fit jobs`, `hand-off written; lock freed; usage report: not due`. The
  lock is another coordinator's by now: its refusal, then the end row, the token line and the count all the same,
  no hand-off and no unlock, last `lock not held: no hand-off written; usage report: not due`, exit 1.

### Changed

- `coordinate`, "Each run": step 1 is `run.py start`, steps 4 to 6 read `run.py checks`, step 11 is `run.py
  finish`; `usage.py log` is asked only for the steps `run.py` does not log. Step 1 loads the app tools a run uses
  in one ToolSearch call and each connector's tools in one keyword search (measured: 60 ToolSearch calls by a
  coordinator in 7 days, each at its whole context).
- `coordinate`: a turn the person started begins with `run.py turn`, one call, for the run due, the context and
  the pages; a turn a message or a trigger started keeps `usage.py run-due`. The once-a-day hand-off line carries
  its cost. Example: "This coordinator holds 245k tokens since 23 Nov: each call costs about 30k W, a fresh one
  about 14k. Hand off?" The choice stays the person's.
- `coordinate`: the lock is taken and refreshed by `run.py start`, `checks` and `finish` and by `records.py apply
  --session`; a single write command outside them takes `sessions.py lock <id>` first, as before. A development
  or test session, which writes no record, runs none of the three.
- `schedule`, `RULES/run.md` and `RULES/tools.md` name the four commands.
- `records.py`: `run_script()` takes `timeout=<seconds>` and passes it on; `records.py apply` gives none, as
  before.
- `cost.py`: the coordinator's transcript is found and read by `coordinator()`, its verdict given by `verdict()`,
  so `run.py turn` reads that file once, in its own process. `cost.py context` prints what it printed.
- A session that holds the older text calls the scripts one by one: each works as before.

## [0.59.0] - 2026-11-29

Commit 4 of the token refactor's plan, part one (findings F4, F9, F18; lessons 216, 230, 231, 248): the sessions
record kept by id, and checks that print only what is new or needs a look. Part two is `run.py`.

### Added

- `sessions.py add <id> name=<short name> [title="<title>"] [state=ready|you] [jobs=<ids>]`: a session's row right
  after its start, since today (state: the title's prefix, else `ready`); a known id gets the name and, when
  given, the title. A name another row holds is refused. Example: `sessions.py add local_ab12 name=apply-acme
  jobs=J1,J2` prints `added: apply-acme`; again, `known: apply-acme (state and jobs: sessions.py set)`, since
  `add` changes neither on a known id; with neither given, `known: apply-acme`.
- `sessions.py drop <id|name>`: an archived session's row goes, from the order too; refused while `tab=yes`.
  Example: `dropped: apply-acme`.
- `sessions.py sync` takes lines: a file that does not start with `[` or `{`, or `-` for stdin, one line a
  session: `id<TAB>title<TAB>running yes|no[<TAB>archived yes|no[<TAB>last activity]]`. A line is a session of
  this folder; a known row keeps its link; the last activity (the app's time, any zone) is kept as `active`, as
  from the JSON list. `--partial`: a session the list leaves out stays and is not named. Example: `sessions.py
  sync - --partial` with `local_ab12<TAB>You · Acme open questions<TAB>no<TAB>no<TAB>2026-11-29T17:02:00Z`
  prints `3 sessions: 0 added, 0 archived and dropped`.
- `sessions.py stale-handoffs`: one line per session not done whose `handoffs/<name>.md` is missing or older than
  its last activity, then the count; it writes nothing. Example: `local_ab12 | apply-acme | active
  2026-11-29T18:02 | handoff older`, then `1 stale hand-off`. A row with no name has no such file and is not
  counted: `local_cd34 | (no name) | active 2026-11-29 | no name -> sessions.py add local_cd34 name=<short name>`.
- `export_dashboard.py --check --all`: every check line, then `check: <n> mismatches`; nothing is written.
- `export_dashboard.py --calendar <file>` reads the calendar tool's answer as it came (lesson 230): JSON however
  it wraps the events (the first list of objects with `start`, at any depth, also inside a tool result's JSON
  text), or one line an event: `id<TAB>summary<TAB>start<TAB>colorId<TAB>tag`. Example line:
  `e1<TAB>Acme interview<TAB>2026-12-01T10:00:00+01:00<TAB>3<TAB>J1`.
- `check_setup.py --all`: every line, the OK ones too. Two new WARN lines: the main folder's `CLAUDE.md` over
  5,000 characters, and anything in `handoffs/` that is no hand-off (a subfolder, or a file that is not `*.md`).
  Example: `WARN  handoffs/ holds only hand-offs - 2 other: data/, report.csv: ...`.
- `logins.py seen <id> [<id> ...]`: the connectors that answered become `connected`, checked now, in one write.
  An id that is no connector row: nothing is written, and the connector rows are named. Example: `logins.py seen
  gmail calendar` prints `connected: gmail, calendar`.
- `usage.py report --print-json`: the report's JSON under the summary lines, for a mail tool that takes no file.

### Changed

- `export_dashboard.py --check` prints a check line only when it is new since the last `--check` of the same day,
  then `check: <n> mismatches (<k> new, <m> unchanged)`; the first one of a day prints every line; the connector
  line (`connectors not checked`) and each page line (behind the records, or not the template) every time. The
  lines are kept in `dashboard-checks.json` beside the tracker, the one file it writes; a write that fails prints
  `check: the seen lines were not kept: <the error's name>` and the exit code stays 0. A calendar line stays kept
  while a call passes no `--calendar`; a line that went and came back is new. Example: a second call the same day
  prints `check: 9 mismatches (0 new, 9 unchanged)`. The export itself prints every line, as before.
- The folders not counted are one check line a kind, each job with its folder (lesson 231): under `--check` the
  count and at most 8 jobs, under `--check --all` and in the export every job. Example: `stale folders: 106 (not
  counted; the job is sent or ended): J1 in not-applied (submitted), ..., and 98 more`, and `duplicate folders: 1
  (the second is not counted): J7 in pending and not-applied`.
- `--calendar`: an event outside the category (no colour, prefix or tag) whose title names the step's company, on
  the step's date, is that step's event, never "no event" (lesson 248): the name as whole words, and never a name
  of 3 characters or fewer. Example: "Alphabeta lunch" is no event of Beta. A tag written `[job-search:<id>]`,
  with no space, is read too.
- The session check line and `sessions.py`'s own messages name today's commands: `the sessions record was synced
  3 days ago -> sessions.py sync - --partial (...)`; a name two rows share: `more than one session 'apply-acme' in
  the record: name it by its id: local_ab12, local_cd34`; no such session: `sessions.py add <id> name=<short
  name>`.
- `check_setup.py` prints only the WARN and FAIL lines, then one count line. Example: `setup check: 38 ok, 1 warn,
  0 fail`. The env file and main folder lines go with `--all`.
- `questions.py record` prints only the lists that hold something; with none, `no answers`. `answer` prints each
  list, as before.
- `usage.py report` prints To, Subject, the report file's path and the email's text, the summary lines, whose last
  line names the file by name only: `The full report (JSON) is the file usage-report-2026-11-29.json, attached to
  this email.` Then, after an empty line and no part of the email: `attach: usage-report-2026-11-29.json (the
  Report file above); a mail tool that takes no file: usage.py report --print-json, and draft that text`.
- A session row's `active` is local time (before: the app's UTC time, cut to the minute); from a line it is the
  fifth field, and without one the time of the sync that saw the session running.
- `coordinate`: the sessions record by id (`add` after a start, `drop` after an archive, `set` for a state); one
  sync a run, at the handoff check (`list_sessions` with `linked: true`, then `sessions.py sync - --partial`, each
  line with the list's last activity); the handoff request goes to the ids `sessions.py stale-handoffs` prints,
  and an id whose message cannot be delivered is dropped. The usage report's draft gets the report file attached.
- `RULES/run.md`: the four connector reads, then one `logins.py seen`; a connector that does not answer is
  `needs-reconnect` (lesson 216); the refresh no longer syncs the sessions. `RULES/tools.md` and `setup` name the
  new commands and options. `RULES/hiring-steps.md`: a calendar line printed earlier the same day is not printed
  again; `--all` prints every line.
- A session that holds the older text: `sessions.py sync <list.json>`, `logins.py set` and every other command it
  names work as before.

## [0.58.0] - 2026-11-29

Commit 3 of the token refactor's plan, part two (findings F7, F10, F13): a batch of record writes in one call, and
a sub-session's hand-off as lines the coordinator applies.

### Added

- `records.py apply <file|-> [--session <id>] [--check]`: one action a line (`set`, `wait`, `todo`, `step`,
  `outcome`, `login`, `log`, `question`, `fact`), each run by its own command, so every write keeps its checks and
  the stale-base refusal. Every line is checked first; a bad line is named with its number and the others still
  run. Example: `line 4: refused: no job J99 in the tracker`, then `applied 7, refused 1, unchanged 2`.
  `--check` writes nothing and exits 1 on a bad line; `--session` refreshes the coordinator's lock once. Without
  it a `fact` that would be written and a `weak` line are refused: the master record and the study notes are the
  coordinator's. A pay figure is masked in every printed line, a command's refusal too.
- The hand-off lines of `apply`: `held` and `draft` (a to-do on the job; `held` also sets the session's
  `tab=yes`), `weak` (a line into the study notes), `fact` (written when the master record holds the key, else
  printed with its command), `ask`, `open`, `note` and `done` (printed for the coordinator).
- `apply` names what a line took away: `fact <key>: replaced a value (the old one: career-history.jsonl)`, and
  `line 3: dropped 2 to-do(s): ...` when a `set` removed the to-dos of a sent or ended job.
- `apply-ledger.jsonl` beside the tracker, the sha256 of each applied file: the same file again prints `already
  applied <time>: nothing changed`. A file whose lines were only printed is not in it. A file in prose prints
  `not a line file: read it by hand` and exits 2.
- `references/handoff.md`: what a hand-off holds, one line an item, each with an example.

### Changed

- A sub-session's hand-off is a file of lines: the session checks it (`records.py apply <file> --check`), and the
  coordinator records it in one call, then handles the printed `fact`, `ask` and `open` lines. A hand-off in prose
  is still read by hand.
- The Report sections of `apply`, `search`, `plan` and `prepare`: several writes in one `apply` file, the hand-off
  by `references/handoff.md`, then one line to the coordinator. Example: `apply-acme: sent 2, held 1, asked 1;
  handoffs/apply-acme.md`.
- `write`, `practice`, `references/study.md`, `references/filling-session.md`, `RULES.md` and `RULES/urgent.md`
  name the hand-off's lines (`fact`, `note`, `weak`, `held`) and point to `references/handoff.md`.
- `RULES.md`, "One main session": a sub-session writes the shared records through their scripts and reports the
  rest by its hand-off; the master record, the study notes and the pages stay the coordinator's alone.
- `coordinate`: a lesson a run cannot send (a scheduled run reaches no other session) is marked `(not sent)` in
  `plugin-lessons.md`; the next coordinator opened in the app sends it (lesson 215).

## [0.57.0] - 2026-11-29

Commit 3 of the token refactor's plan, part one (findings F7, F10): one value of the master record written by a
command, and the coordinator's hand-off from the records. Part two is the batch write (`records.py apply`).

### Added

- `career_view.py set <dotted key> <json value> [--old <json value>] [--new-key]`: one value of the master record;
  the key must exist unless `--new-key`; a wrong `--old` is refused (exit 3). The replaced value goes to
  `career-history.jsonl` beside the record. Example: `career_view.py set form_answers.notice_period '"2 months"'
  --old '"1 month"'` prints `ok form_answers.notice_period`.
- `records.py state [--write]`: the coordinator's hand-off from the records, at most 1,500 characters (what waits
  on the person, the next steps with employers, the open sessions); `--write` saves it as
  `handoffs/job-search-coordinator.md`.

### Changed

- The master record is written through `recordlib` (kind `career`): a write on a moved base is refused, and the
  change log names the top-level key that changed, never a value. `questions.py record` writes the tracker, the
  questions and the master record together, every base checked before the first write.
- The coordinator ends a run with `records.py state --write` instead of writing its hand-off by hand, and writes a
  new fact with `career_view.py set`.

## [0.56.0] - 2026-11-29

Commit 5 of the token refactor's plan (findings F8, F20), built ahead of commits 3 and 4 because it depends on
neither and saves the most: applying. Lessons 221 (the brief's contact values) and 242.

### Added

- `track.py brief <id> ... --out <dir>`: an applier's brief as a file a job, `<dir>/<id>.txt`: every prepared
  answer whole, the letter's text file, and the name, email and phone a form asks for; never a guarded or private
  value. It prints only each file's path. Without `--out` the output is unchanged.
- `references/filling-applier.md` (what an applier does on a page and where it stops) and
  `references/filling-session.md` (the briefs, what an applier returns, a form that waits on the person).
  `references/filling.md` points to both.

### Changed

- Every form is filled by a `cenk-jobs:applier`, a single one too: the apply session opens no form itself. It
  builds the briefs, starts the appliers, records each returned block and does the steps only a session can
  (a letter written now, a guarded value typed in the held tab, the Questions page).
- The applier takes three calls a page: one read, one `browser_batch` with every fill, one read-back; its page text
  is cut at 5,000 characters; it reads a held tab's title back before it returns; its report names only the fields
  whose value did not come from the brief.
- A guarded or private value is never in a brief: the applier stops at the field and the session types it.
- The apply skill names a site's note by the site, with no list of names.

## [0.55.0] - 2026-11-29

Commit 2 of the token refactor's plan (findings F10, F15, F22, F27): one call per fact. Lessons 219, 222, 238, 243.

### Added

- `records.py show <id> ...`: a job's context in at most 8 lines (the row, its link, hiring process, to-dos,
  sign-in, open questions, folder, CV and letter). `records.py q waiting|steps|outcomes|employer|logins|stale`:
  a named list, tab-separated, at most 30 rows and the count.
- `track.py get <id> <field>,...`: one line. Example: `track.py get J7 status,pipeline` -> `status=submitted |
  pipeline=approved, next technical interview 2026-12-02`.
- `track.py queue`: the fits not sent yet in the apply order's three rounds, with each job's sign-in, CV, letter
  and what it waits on; `held:` lines; `all weak` when no job of the batch is a high or normal fit.
- `track.py list --open | --count | --employer "<name>"`; `logins.py show --open`; `usage.py last-run` (the start
  of the last run before this one).
- `career_view.py get <dotted key>` and `career_view.py answer <key>`: one value of the master record; a form
  answer the person never gave prints "not in the records" and exits 1.
- `<script> --help <command>` prints only that command's lines (`scripts/cli.py`).
- `check_setup.py`: a warning when the tracker is over 1 MB in one file, with the split command.

### Changed

- `track.py show <id>` prints the summary row on every tracker shape: no prep, history or earlier; `--full` as
  before. On an unsplit tracker it printed them: what is left out is named on stderr, with the two commands.
- `token_report.py` never opens a transcript last written before its window (the first run on a real folder read
  1.8 GB for 7 days).
- A wrong call of any script prints its own usage line and where the rest is, never the whole docstring (27
  scripts; `track.py`'s was 15,445 characters). Example: `usage: usage.py log <step> <started|ok|failed|stopped>
  ...`.
- Rules: a record file is read through its script, never with `cat`, `sed` or inline Python; a fact the records
  lack is asked on the Questions page, a yes/no fact too, never inferred.
- The plan skill takes the batch from `track.py queue` and asks before an all-weak batch is applied to; the apply
  and coordinate skills read a job with `records.py show`; the search skill opens no record for the person's
  rules; prepare reads the scheduling rules with `career_view.py get`.

Commit L of the token refactor's plan: the practice skill (the brief of 27 Nov, lesson 251), a cost choice for
study and practice sessions, and lessons 213, 218, 220, 224, 235-237 and 239-241.

### Added

- Skill `practice` (`/cenk-jobs:practice`): coding tasks as a task class and a test class, and a theory quiz, in
  its own session; Claude never writes the solution. `references/practice.md` holds the two shapes and the review.
- `practice.py where <job>` and `practice.py set project=<folder> package=<base package>`: every task lives in the
  person's practice project (`PRACTICE_PROJECT`, `PRACTICE_PACKAGE`), never in the project that is open. Example:
  `practice.py where acme` -> `folder: <project>/src/test/java/io/github/janedoe/practice/acme`.
- `STUDY_MODEL=main|sonnet` (default main): the model a study or practice session starts with. Example cost line:
  "on the main model, about 26k W a turn in a long session, or on Sonnet, about 40% less".
- `employer_lookup.py --help` prints the usage; before, "--help" was looked up as an employer's name. An unknown
  option is refused.
- Site notes: `sites/workable.md` and `sites/careers-page.md` (a form in a shadow root, its upload, its public
  field list); `sites/marketplaces.md`: a top-skills "Add" button that stays disabled, micro1's prefilled rate,
  Askable's public form and its sign-in check; `sites/linkedin.md`: the Easy Apply dialog in a shadow root, "Follow
  company" ticked by default, the resume read again by name, the file input made only on "Upload resume".

### Changed

- `prepare` hands coding tasks and the quiz to a practice session, through the coordinator; its description no
  longer answers "let's practise".
- Study: one topic a session; at each pause the hand-off, and the next topic starts a fresh session.
- `fetch_jd.py`: a Workable posting that answers 404 on the v3 route is read from
  `apply.workable.com/api/v2/accounts/<account>/jobs/<code>`.

## [0.53.0] - 2026-11-29

The first commit of the token refactor (finding F19 of the review of 29 Nov): the plugin measures itself by step,
session and tool, so each later commit is judged by numbers.

### Added

- `token_report.py --by session|tool|step|agent`: per session its requests, first and largest context, W, and the
  characters read and typed; per tool its calls and characters (the sessions' own calls as `tool` lines, their
  agents' as `agent-tool` lines); per plugin script named in a shell call its calls and characters read
  ("(inline python)" and "(other)" for the rest); per step of a run its minutes, requests and W; per agent kind its
  requests, start context and characters read. `--title` and `--session` narrow it.
  Example: `token_report.py --by tool --days 3 --title "Job search coordinator"`.
- `token_report.py --compare <older json>`: before, after and difference per tool and per agent kind.
- Numbers and the names of tools and scripts only: no report line holds a call's input or a result's text, and
  the `--json` file holds no session title.
- `usage.py log <step> started session=<id>`: a `started` row opens a step's time; `session` names who did it.
- `cost.py context --log`: appends the coordinator's context to `context-log.jsonl` beside the usage log.

### Changed

- `token_report.py` and `cost.py calibrate` count a message that stands in two transcripts once (a forked session
  copies its history): in the file of the session that wrote it, by the session id its lines carry.
- The run's token report comes after its end row (`usage.py log run ok`), so a run is in its own report.

## [0.52.0] - 2026-11-29

Lessons 189, 190 (fetch_jd), 197, 199, 200, 202 and 204 of the job search: the search.

### Added

- `fetch_jd.py <id> --text <file>`: saves a posting's text the session read in the person's Chrome, in the usual
  form. A page no script reads (BambooHR, Zoho Recruit, Dover, Himalayas) prints "<id> chrome | <link> | ..." and
  makes no call; so does any link that gave no text.
- `reposts.py`: the same vacancy id of Greenhouse, Lever, Workable or Ashby in both links is a repost, whatever the
  employer's spelling or the title. Example: `boards.greenhouse.io/acme/jobs/4567` and `?gh_jid=4567`.
- `collect_postings.py`: one line on stderr per source as its first search starts, and a 429 is tried once more
  after 20 s before it counts as a refusal.

### Changed

- Fit grade: a title whose technologies are all absent from the record is a hard gap (before: at least a
  long-shot); a title with one held and one absent stays at least a long-shot. `track.py regrade` applies it to the
  fits waiting to be sent. Example: "Senior Kafka Engineer" for a record without Kafka is a skip.
- A found job no script found (added by hand, from a file, by an agent) is never left out by its place label: the
  fit check reads where the posting itself hires, and takes `hires_in` from the posting's text only.
- Search skill: no title-only weak skip on an ambiguous title; the posting is read first.
- `variants.py funnel` reads the counts of a `--script` run, which now carry `fit_stops`, `quick_ran` and
  `quick_stops`.

## [0.51.0] - 2026-11-29

Lessons 190b, 191, 193, 198, 201 and 211 of the job search: records scripts.

### Added

- `logins.py remove <id>`: a wrong or duplicate login row and its history go; refused while a job waits on it.
- `track.py replies`: sent jobs per fit grade: invited (a hiring step), rejected, closed, no reply.
- `WEAK_PER_DAY` (default 0): weak fits auto-sent a day; `LONG_SHOTS_PER_DAY` now counts long-shots only. A weak
  cut written before under `LONG_SHOTS_PER_DAY=0` reopens with `WEAK_PER_DAY` above 0.
- `employer.py limit "<name>" <n> [<days>]`: an employer's stated application limit and its window; while its jobs
  submitted in those days reach it, the funnel leaves its other roles out and `track.py sync` holds them from the
  send queue. Without `<days>` every sent job counts; 0 removes it. Example: `limit "Acme" 3 90`.

### Changed

- `track.py set --file`: a line equal to the saved status and note adds no history row.
- Years of experience have one source: the master record's `form_answers.years_of_experience` line, read by the
  prep step, the apply skill and the filling rules; a skill it does not name is a question, never a count.
- `build_app_folders.py`: a name over 70 characters is cut and always gets its id, so cuts never collide; a stale
  not-applied folder holding only Drive's `desktop.ini` (or thumbs.db) beside generated files is removed.

## [0.50.4] - 2026-11-28

Lessons 181, 183-188, 192, 196, 203 and 209-210 of the job search: what forms on five sites do, and one applier per
site batch.

### Added

- `references/sites/zoho-recruit.md`: a silent Submit (sent only after "Success! Thank you"), French salutations, a
  City typeahead that fills State and Country.
- `references/sites/breezy.md`: the CV parser's garbled work rows, fixed before Submit.

### Changed

- Greenhouse: text typed with the keyboard (a script value can drop from React's state); the first keystroke's
  autofill undone; a react-select picked by focus, keyboard filter, the focused option read, then a click in
  `.select__menu`, never Enter; the form's own Submit is the last of two.
- Himalayas: "Apply now" shows `himalayas.app/apply/<code>`, read after about 3 s; that route is the apply_url.
- Dover: the Turnstile shows on some forms only; "Please complete the CAPTCHA verification" is the person's step.
- `filling.md`: a Radix select set with the native value setter and a `change` event, saved on blur; a site's
  prefilled answers from earlier forms checked against the brief.
- apply: several forms on one site go to one applier, resumed with the next posting in its own tab. Seen 24 Nov: five
  Easy Apply forms, one applier.
- Mail: Gmail's search lags new mail by minutes: search again after a minute before calling a receipt missing.

## [0.50.3] - 2026-11-27

Lessons 249 and 250 of the job search: LinkedIn is read in the person's signed-in Chrome, and a blocked source is
held and asked about at once.

### Added

- `linkedin.py plan --dir <dir>`: the due LinkedIn searches' addresses for Chrome, at most 10 a run, with the file to
  save each page as; `linkedin.py wait`: a random gap of 8 to 20 s between two reads.
- `references/sites/linkedin-search.md`: one search page per row, each posting's text from the list's detail view, at
  most 10 pages and 60 texts a run, the page saved as `{"postings": [...]}`.
- `collect_postings.py --linkedin <dir>`: takes those pages in; each text becomes the posting's text file, so the fit
  check never opens LinkedIn. A row without its page stays due.
- `searches.py hold <source> "<cause>"` and `release <source>`: a held source's rows leave `due` until the person
  fixes it or says skip; `due` names it. Example: `held: linkedin since 2026-11-27: a security check on every page`.

### Changed

- No script reads LinkedIn: the guest search, the guest job texts (`collect_postings.py`, `fetch_jd.py`) and the
  fit check's guest page are gone, and `TEXT_FETCHES` with them. Seen 27 Nov: the guest pages answered 429 after
  about 46 calls, on every row.
- A blocked source stops only itself: 2 refusals in a row hold it and print `HELD <source>`, which the session tells
  the person at once, in the chat and on the Questions page ("fixed" releases it for this run, "skip" for the next
  day). Before, it was tried again at every run.
- tune-search reads no LinkedIn rows: their postings count as "LinkedIn unread".

## [0.50.2] - 2026-11-27

Lessons 205-207 of the job search: a fresh coordinator only on the person's yes, and "setup check".

### Changed

- The coordinator never starts a fresh coordinator alone: when `cost.py context` says "hand off", it adds one line
  to its answer, once a day, and goes on. Example: "This coordinator holds 420k tokens since 22 Nov: hand off to a
  fresh one?" On yes: the hand-off, unlock, and a fresh session whose brief holds the person's request. Seen 24 Nov:
  one started after a one-line answer.
- A coordinator it started that waits at a prompt cannot be stopped from there: the older one takes the lock back
  and names that session to the person, with its link, to close.
- "Health check" is "setup check" in every text: the person read "health check" as a check of their own health.

## [0.50.1] - 2026-11-24

The shared employer list takes the findings of one person's search since the plugin began, quick checks marked.

### Changed

- `data/blacklist.json`: 52 employers, 75 findings merged (19 employers and 30 categories new, 3 clear results now
  flagged, 36 findings newer or stronger); 32 findings marked "from a quick check". A quick finding kept the full one
  already listed (6). Findings whose level is undecided were left out, as merge requires.

## [0.50.0] - 2026-11-24

Lessons 208 and 212 of the job search: every exclusion found goes on the shared list, quick checks marked.

### Added

- `employer.py outgoing [--since <date>] [--out <file>]`: the person's findings for the shared list as a report file
  that `employer.py merge` reads: every flagged, sourced check with a settled level, quick ones included, the person's
  name masked, never a decision, verdict or second check. Default file: `EMPLOYERS_DIR/outgoing-<today>.json`.
  Example: `12 employers, 15 findings (defence 6, israel 9), 6 from a quick check`.
- `"quick": true` on a check found by the quick check alone (`excl-quick:`, at most 2 searches): `track.py sync`
  sets it when no screen, second check or judge ran for the employer; by hand `employer.py record ... --quick`.

### Changed

- `employer.py merge`, the usage report and `shared-update` keep the quick flag; a shared-list question names "from
  a quick check". On the shared list a full finding of the same level replaces a quick one, and a quick one never
  replaces a full one, however new. In the records a full screen finding the same keeps the second check.
- The fingerprint of a shared check includes the flag; a check without it keeps its fingerprint.

## [0.49.2] - 2026-11-23

Lessons from the job search of 20-23 Nov: the 19:00 run that stood aside, and a hand-off's stale "not sent".

### Added

- `sessions.py lock <id> --wait <minutes>`: one try a minute until the lock is taken (exit 0) or the minutes are over
  (exit 1), the refusal printed once. Example: `sessions.py lock local_ab12 --wait 45`.
- The hand-off's `Draft:` line: one per email draft left for the person, with its Gmail thread. Example: `Draft: J7,
  reply to the recruiter at Acme, thread <id>`.

### Changed

- The scheduled run's takeover: after its message to the holder, the run waits for the lock in the background
  (`--wait 45`) and runs once it holds it: on the reply, or when the holder unlocks or its beat is 30 minutes old.
  The wait over: one notification to the person. A lost or held reply skips no day.
- The scheduled task's prompt is the plugin's one line, "Run /cenk-jobs:coordinate for today's run.": no rule of its
  own, no version, no one-off step. The health check reads it each run; another prompt becomes one question, and on
  yes the task gets the line. Seen 16-23 Nov: a prompt's own "a coordinator is active: write nothing, stop" ended
  five weekday runs before /cenk-jobs:coordinate loaded, so the takeover (0.41.0) never ran.
- Before recording a hand-off's "not sent" or "waiting", the coordinator checks its source: the draft's Gmail thread
  (a message from the person after the draft means sent), the tracker for a form, `PIPELINE` for a hiring step. Seen
  23 Nov: a reply recorded as waiting was already in Sent.

## [0.49.1] - 2026-11-23

A lesson from the job search of 23 Nov: what `track.py regrade --apply` saved.

### Changed

- `track.py regrade --apply` ends with what it saved, before the pages line, as `track.py set` names each row it
  writes: "regrade --apply: saved 1 row(s): 1 grade(s) changed, 0 set to skipped", with "; 1 held, not changed" when
  rows are held. Seen 23 Nov: a grade raised alone printed only the pages line, so the write could not be told from a
  dry run. A dry run and an --apply with nothing to write print no such line.

## [0.49.0] - 2026-11-23

The tune-search skill: candidate searches compared by high fits over one fixed week. Seen 23 Nov 2026: the first
run, done by hand, found a set of searches with 42 high fits in the week where the saved ones found 9.

### Added

- `skills/tune-search`: candidates (saved-search rows with title rules; never the person's places) run as filters
  over one pool of postings per round; each job fit-checked once; the counted model (`FIT_MODEL`) decides, the screen
  (Sonnet) checking every job and the counted model re-checking its highs; 3 rounds in a row without a new best end
  the run; the winner replaces the saved searches and title rules without a question, and its new high fits go in
  with their own fit results attached, each a pending high fit. The coordinator's session table names it.
- `tune.py`: start, round (`--offline`), fit (`--recheck`), score, winner (`--apply`), clean. Raw answers are cached by
  link in `TUNE_CACHE` (new key; default the system's temp folder; a later round reads them free) and deleted at the
  end; a call waits 3 s after the last one to its host, 6 s on LinkedIn; a run makes at most 600 LinkedIn and 650
  Himalayas calls; every fit result is kept whole (`fit-results.json`) and graded again under today's rules; `fit`
  refuses past `TUNE_TOKENS` (new key, default 35000000).
- `workflow_args.py --list --fit-model <model> --script <run.js>`: a list run's args, and the run script with them
  written in; the workflow's new arg `countsOnly` returns the counts only (employers, fit checks run, the employers
  whose check failed, grades), for the Workflow tool's scriptPath.

### Changed

- `collect_postings.py`: `employer_of` and `found_by` name a posting's employer and finder for the collector and
  tune.py alike. `trackerlib.as_result` reads a journal's result for track.py sync and tune.py alike (moved from
  track.py).

## [0.48.0] - 2026-11-23

The collector part of the tune-search bundle: what the first tune run found the search losing. Seen 23 Nov: over
one week's postings, the saved searches found 9 high fits and the tuned ones 42.

### Added

- We Work Remotely as a source: `source=weworkremotely board=<category>` (no board: the whole feed); its region is
  the posting's place and its description the text. Jobicy by tag: `tag=java,backend` reads one page per region and
  tag.
- `searches.py rules [--write]`: the title rules in use, checked; `--write` puts the default in place once. The
  default (`templates/search-rules-example.json`) is now an engineering role's: another language's title forms, low
  levels and other roles out, an engineering word needed, no level word (seen 23 Nov: a level-word rule kept 5 of 26
  high fits). The setup skill writes it and adapts it to the person's roles.

### Changed

- A row that searches by its terms (LinkedIn, Himalayas, Remotive and Workable search, Remote Rocketship, Jobicy
  tags) needs none of them in the title when the title rules name an engineering word (`need`): those rules filter its
  titles. Without such rules, and on a board, the terms still filter. Seen 23 Nov: a LinkedIn row "java" dropped
  "Senior Backend Developer"; the same sources with one title rule set found 17 high fits a week, against 9.
  `ROW_TERMS=filter` in job-search.env keeps every row's terms as its title filter, for rows tuned that way (measured
  23 Nov on such rows: the new rule added 93 fit checks a week and no high fit).
- Flutter titles join the platform-title rule of 0.47.0 (a mobile platform like Android and iOS); React Native stays
  with the fit check.
- Every place a board names counts (Ashby's secondary locations, Lever's allLocations, Greenhouse's offices): the
  first that passes is the posting's place.
- A Himalayas search reads up to 3 pages a term while a page holds postings from the window's start on. Seen 23 Nov:
  reading deeper took one week's high fits from 9 to 19.
- A LinkedIn remote search's posting placed in the row's country itself, no city, goes on without a text read.
- The location check reads a list of places whole: "Remote - India / Europe", "must be based in Germany or
  Austria" (a comma joins none: "Turin, Italy" is one place); its "hires only in" reason names every place. Seen 23
  Nov: such a list read as India alone left out a high fit.
- `searches.py add` takes `tag=` only for Jobicy, and `source=weworkremotely` without a board.

## [0.47.0] - 2026-11-23

The tracker and fit-check part of the tune-search bundle, and the real role of a talent marketplace's row. Seen 23
Nov: the first tune run's lessons, and a regrade that skipped a row the person was in the vetting of.

### Added

- `track.py add --file <search file>`: every job of a search file (the funnel's form) as found, in one tracker
  write, with its found_by, date, location, apply_url and search; a job whose id or own link the tracker holds is
  named and left out (an apply link counts only when one tracked job alone has it). Example: a tune run's new high
  fits.
- `track.py role <id> "<the real role>"`: the role the person is really in (a talent marketplace's vetting) becomes
  the job's title; the posting's title and stored fit move into its history row, so no regrade, reopen or sync
  grades the row by the posting again; the status stays and no fit check runs. Its applications folder, named by the
  old title, moves to the new name when its overview names the job (`build_app_folders.py`).
- A posting that hires only in countries outside the person's places is a hard gap on every fit model: the fit check
  lists the countries a remote worker must live in (`hires_in`, required in its schema), and both graders skip it
  when none is a place or remote region of the person's, as the search's place rule reads them
  (`choices.py hires_elsewhere`, the workflow's `hiresElsewhere`, the places in `args.fit.scope`); a region entry
  (Europe, EMEA, Worldwide) always passes. Example: "remote, Poland only" for a person whose places are Rome and the
  EU. Seen 23 Nov: one fit model graded 9 such roles high, another 1.
- A listing that is no job (lessons or tutoring on a marketplace, a course, a referral scheme) is a hard gap in the
  fit prompt. Seen 23 Nov: a tutoring marketplace's listing graded high on two fit models.
- `references/sites/marketplaces.md`: a marketplace's posting advertises its talent pool; the role comes from the
  vetting and is recorded with `track.py role`.

### Changed

- The other-language rule covers platform titles too (Android, iOS, SAP, Salesforce, ServiceNow, Frontend): a job
  title that names only languages or platforms outside the work languages is a skip; a platform counts in the title
  only, and a work language in the title keeps the role. A framework is no platform here: "Senior React Developer"
  goes to the fit check. `work_languages` may name a platform (an Android developer's). Seen 23 Nov: 12 such titles
  graded weak or long-shot for a Java record. The fit settings' `platforms` list has the languages' form;
  `check_setup.py` checks its patterns.
- `track.py regrade` holds a row the person is working on (an open to-do other than a sign-in click, or a PIPELINE
  entry): it is named on a "held:" line and never skipped; the plan skill asks the person about each one.
- The funnel's backlog takes a found job that was never prepared from any finder, not only a "script:" one
  (`collect_postings.py`): a job added by `track.py add --file` or by hand reached no run before.

## [0.46.8] - 2026-11-23

An other-language role is a skip at every level, and a fit waiting to be sent is graded again under today's rules.
Seen 21-22 Nov: four Go roles, graded normal to weak on 0.46.4, were sent to a Java record.

### Added

- An other-language role is a hard gap, whatever the level: the job title names only main programming languages
  (Go, C#/.NET, Python, Rust, Java, Kotlin, C++, JavaScript/Node, TypeScript, Ruby, PHP, Swift, ...) outside the
  person's work languages, whatever the must-haves; or the must-haves do, while neither the title nor another
  must-have names a work language. A Java role that asks Python too stays a fit, with a stack gap. A hands-on
  must-have ("Go or similar") and nice-to-haves never count. Both graders apply it (`choices.py other_language`, the
  workflow's `gradeOf`, one language list in `args.fit`), and the fit prompt names it as a hard gap. Example: "Lead
  Golang Engineer" for a Java record: "a hard gap: other-language role (title: Go; must-haves: Go): no work use in
  the record".
- `work_languages` in the fit settings, set with `choices.py fit --set work_languages=Java` (stored by the list's own
  names: "golang" is "Go"); without it the rule runs only through the fit check's own reading, and `check_setup.py`
  warns. A fit settings file of the wrong shape is refused by name.
- `track.py regrade [--apply]`: every fit waiting to be sent (pending, to-apply, account-needed, needs-*) graded again
  from its stored fit under today's rules: a skip now is skipped with its reason, a changed grade is written; a sent
  job never changes, and its hard gaps today are counted. The plan and apply skills run it first.
  `choices.regraded` grades one stored fit again (for tune-search too).
- `collect_postings.py` leaves out a posting whose title alone makes an other-language role (with work_languages
  set), recorded skipped with the fit check's reason and no fit check; an unreadable fit settings file turns only
  this filter off, with one line.

### Changed

- `track.py reopen` leaves skipped a cut whose stored fit is a hard gap under today's rules ("N left skipped: a hard
  gap under today's fit rules").
- The title-stack rule of 0.46.6 (two soft gap kinds, at least a long-shot) now covers a framework or platform the
  title names; a language there is the other-language rule's.

## [0.46.7] - 2026-11-21

The rest of the catch-up's lessons of 21 Nov: applying and records.

### Changed

- The same job under two links: a title's "Stack" names nothing of the role, so "Engineering Manager (Java/Kotlin
  Stack)" and "Engineering Manager (Java/Kotlin)" are one job (`reposts.title_key`).
- `track.py set --file` writes every line it can and names each one it cannot (an unknown id, an id on two rows, no
  such status), instead of stopping all; with none writable it changes nothing.
- `build_app_folders.py`: of the applications whose names cut to one folder name (case aside), the first by id keeps
  that folder, so nothing is left behind in the person's Drive, and each other one gets its job id at the end
  (example: "... - Engin (I1121b07)"); every other folder keeps its name.
- `track.py set --file` ends with a count when it leaves lines out ("3 lines written, 1 not changed").
- `check_setup.py` warns when `draft_answers` is not set: unset, the funnel drafts no essay.
- Applying: an employer's stated application limit ("up to 3 applications in 60 days") is kept, best-graded roles
  first, each role left out recorded with the limit; a pay band only the form shows, more than 10% under the pay
  rule, is a hard pay gap recorded as a fit skip.
- A sub-session asks the person nothing in chat before the apply order's last round: its questions go to the
  coordinator for the Questions page; a form held for that round is titled `>>> Jane: Acme end list <<<`.
- The applier never calls `tabs_context_mcp` with `createIfEmpty` (it opens a new window and tab group).
- Site notes: Himalayas (403 to scripts, texts saved from Chrome; its Apply opens the employer's form: that is the
  apply_url), Indeed (one-click apply sends the stored CV: never used), BambooHR (pages drawn by script: texts saved
  from Chrome), Dover (Turnstile on Apply is the person's; a channel group that toggles together), SmartRecruiters
  (combobox fields need an option click; ";" refused in text).
- The tests use made-up places only.

## [0.46.6] - 2026-11-21

More fits from the catch-up's lessons of 21 Nov, and fewer fit checks spent on postings the person cannot take.

### Added

- `track.py reopen --weak`: also the skips the old score graded weak before 0.46.0 ("weak fit: ..."), inside the
  person's places, back to found for a fresh fit check by the kinds of gaps, at `--per-day` pace. Example: "48 to
  reopen", "179 left skipped: outside the person's places now".
- `collect_postings.py --rows <id,id>`: a widening round reads only its own new search rows (seen 21 Nov: about 160
  rows, 30-40 minutes a round); a listed row not due is named. The search skill gets the stop rule: stop widening
  after 3 rounds in a row below the best round's real fits.

### Changed

- Remote Rocketship: a posting's place is the countries it hires in (its own `locationCountries`, else `location`),
  not the board's ("Remote, Europe"), so one open only in another country is left out before any token (seen 21 Nov:
  36 such hard skips in one catch-up); a posting whose `requiredLanguages` holds a language the master record does
  not list is left out too, counted in one line (9 language skips).
- A LinkedIn remote search's posting in a place the person takes in any work mode (the scope's any_mode_places,
  example Lisbon) no longer needs the word remote in its text.
- "Full Remote", "Fully remote" and "100% remote" read as "Remote" in the place check; they were dropped.
- The grade: a stack the job title names that the record shows no use of counts as two gap kinds, so such a job is
  at least a long-shot (Python and the workflow alike); the fit prompt marks such a title stack "absent", never
  "adjacent". Example: a C#/.NET role for a Java record, normal before.

## [0.46.5] - 2026-11-21

Every pay figure typed into a form is rounded up until its significant part ends in 0 or 5 (a lesson of 21 Nov).

### Changed

- The significant part is the figure counted in its currency's salary unit (thousands a year, hundreds a month,
  tens a day, ones an hour; TRY thousands a month too, and JPY, KRW, INR, HUF, CZK, SEK, NOK, DKK and RUB in the
  units they are usually counted in, `paylib.COUNTED_IN`), rounded up to a whole number; it then goes up to the next
  whole number ending in 0 or 5 (`paylib.py`). Examples: 87,920 USD a year -> 90,000; 6,667 EUR a month -> 7,000;
  14,700 EUR a month -> 15,000; 220,000 TRY a month stays 220,000.
- `fx.py` takes `--per year|month|day|hour` (required) and prints the typed figure after "typed:"; the same
  currency twice gives it with no rate and no network. Example: "87920 USD a year; typed: 90000 USD".
- The funnel's prep turns the fit check's salary, and every pay figure in a form answer, into the typed figure with
  `fx.py`; the review checks it. `references/filling.md` holds the rule for the session and the applier's brief.

## [0.46.4] - 2026-11-21

The last two of the ten lessons of 20-21 Nov: the tracker's ids and to-dos, and a faster folders build.

### Changed

- `track.py` refuses an id that is on two rows, naming both, and writes nothing: a change never lands on the wrong
  job. Example: "job D7 is on 2 rows (Eta: Lead; Iota: Manager)".
- `track.py todo <id> done` that removes nothing says where the to-dos are: dropped into the job's history when it
  was sent or ended (with the date), or on another row at the same employer.
- `build_app_folders.py` reads a row's detail file only for a job that gets a folder, indexes the CV and letter
  folders once instead of once per file, looks up each employer's working environment once, and writes a file only
  when its text changed, so an unchanged one keeps its time and Google Drive syncs nothing. Example: a tracker of
  1,400 rows of which 300 make a folder reads 300 detail files, not 1,400. Not yet: skipping the jobs that did not
  change since the last build.
- `track.py show <id>` prints every row that holds the id, so a duplicate can be looked at before it is fixed.

## [0.46.3] - 2026-11-21

Seven of the ten lessons of 20-21 Nov: letters only where a form takes one, no paid plans, drafts read back, bot
checks and refused Submits left to the person, a vanished form checked in the mail first, and the employer's AI rule
followed.

### Changed

- Letters: the funnel writes one only for a form whose fields the fit check read with a field that takes one (a
  cover-letter field; with `LETTERS=always` a file field too); "unknown" (Easy Apply, a form not read) gets none, and
  the apply session writes one only when the open form shows a field. An application by email counts as a letter
  field. The writer is given the ids of the jobs that take one (its file holds no `letter_field`), and an applier
  that meets a letter field with no letter returns `needs-person` "letter". Before, `always` and "unknown" wrote
  letters no form took.
- Paid plans: never bought or started on any site (RULES.md); a job that applies only through one is skipped
  "applies only through <board> (paid plan)". The fit check's rule covers RemoteOK and freelancermap
  (`references/sites/freelancermap.md`).
- Drafts (RULES/hiring-steps.md, "Mail"): a posting named by company, role and reference, never by a link (the Gmail
  connector rewrites links); after `create_draft`, the stored draft is read back (`get_draft`) for its links and
  attached files; a draft with files is never changed with `update_draft` (it drops them). The apply skill gets the
  path for applying by email; the withdrawal template points to the rule.
- A bot check is the person's: `logins.py set "<site>" blocked`, asked in the sign-in round, tried again in the
  same Chrome profile after they pass it.
- A refused Submit click is the person's step: the tab stays held with that step in its title, its plain link and
  the draft fact; never the Enter key, a script click, `submit()` or another tab. The applier returns
  `needs-person` "Submit refused".
- A held form whose tab is gone: Gmail is searched for the employer's confirmation since it was held before any
  refill; found: `track.py set <id> submitted`.
- The employer's AI rule (posting, form, its own AI-in-hiring page) is quoted and followed: Claude does only what
  it allows (example: the person writes, Claude refines); a Yes/No on the AI policy stays the person's. The write
  skill reads the three sources and checks the live page with `fetch_jd.py <id> --force`; the writer writes no
  draft a rule forbids.

## [0.46.2] - 2026-11-21

Remote Rocketship searches read only real title pages, and `searches.py suggest` proposes the titles and countries
the rows lack.

### Added

- `searches.py suggest [--days <n>]`: for the Remote Rocketship rows, one page each (at most 60, 3 s apart): each
  row's titles with no title page on its own country, the titles of the last n days' fits (default 30) that no row
  searches, and the countries of the scope's remote regions that no row reads (EU: european-union, EMEA: europe,
  anywhere: worldwide). It prints the `searches.py query`, `add` and `every <id> off` (a row left with no title)
  commands, with titles in letters, digits and & + . # - only, and changes nothing: each waits for the person's yes.
  Example: "add country: europe (31 new a week for "engineering manager")".

### Fixed

- A title Remote Rocketship does not know answers 200 with the country's generic list (the 20 newest remote jobs of
  any title), not a 404 (seen 21 Nov: germany/jobs/tech-lead): `collect_postings.py` now skips such a page like a
  404, with a line naming the title to drop, instead of reading it as that title's postings.

## [0.46.1] - 2026-11-21

A form held for the person is never lost with its session, and `track.py reopen` brings back only fits inside the
person's places now.

### Changed

- Held forms: each one is named the same way in the question, its to-do and the handoff's new `Held:` line: the tab
  title, the plain link marked "open in Chrome", and whether the site keeps a draft. A session with `tab=yes` is never
  stopped, ended or archived; `sessions.py set` refuses `state=done` while `tab=yes`, and `sessions.py sync` names a
  session archived while it held a form. Every site note starts with a "Draft:" line (unknown: "no draft known").
- `track.py reopen`: a fit cut by a setting is read from the fit check's own message, with or without "fit: " before
  it (0.46.0 missed the unprefixed form: 18 of 64 found on a copy); a note the person wrote never counts. A cut fit
  outside the person's places now (job-search.env, then the search scope) stays skipped, as the funnel would leave
  it out. Example: "4 to reopen", "60 left skipped: outside the person's places now".
- `collect_postings.load_places` sets the places for both scripts.

## [0.46.0] - 2026-11-21

The fit check grades by the kinds of soft gaps, and more postings reach it: boards' remote flags and region-only
places, LinkedIn's pages without gaps, a board's first read whole, and the posting texts saved at collect time.

### Added

- `track.py reopen [--apply [--per-day N]]`: the fits skipped only by a setting's cut the person's settings no longer
  make (`APPLY_FITS=high` on a normal fit, `LONG_SHOTS_PER_DAY=0` on a long-shot or a weak one), never sent; `--apply`
  sets them back to found with the old fit result in the history row, and the funnel takes them, whoever found them,
  from their "reopened" day: with `--per-day N` the newest N the next run, N more each day after. Example: "reopened
  64: the next run takes 15, then 15 a day until 2026-11-25". Only a skip note starting "fit:" counts, and one whose
  job is in the tracker under a newer row (a repost) stays skipped. A weak fit skipped before 0.46.0 ("weak fit:
  score N") names no setting and is not reopened.
- `FIT_MODEL=sonnet|opus|opus-max` (default sonnet): Opus runs the fit check at medium effort (about 100k W an
  employer against 60k W on Sonnet) or at max effort (about 150-300k W, estimated).
- Gap kinds `stack`, `domain` (with `closest`, or "none"), `scope` and `relocation`, all soft; one list of soft kinds
  (`choices.SOFT`), passed to the workflow as `args.fit.soft`.
- `fetch_jd.py`: a page's JSON-LD JobPosting, Workday's public job JSON, Workable links without the account; LinkedIn
  3 s apart with one 60 s retry after a 429; a text under 300 characters is never saved as the posting.

### Changed

- The grade is the count of soft gap kinds (the 19 Nov reply analysis' gap groups): 0 high, 1 normal, 2 long-shot,
  3 or more weak; two stack gaps count once, a domain kind with no adjacent fact twice. Only a hard gap skips. A
  weak fit goes on within `LONG_SHOTS_PER_DAY`, after the long-shots; the weighted score stays as information. A
  read posting with no must-haves and no requirements is never high ("no evidence"). The workflow and `choices.py
  grade` give the same grade.
- The fitter reads a LinkedIn job with no saved text at its public guest page (`jobs-guest/jobs/api/jobPosting/<n>`):
  seen 21 Nov, two of three LinkedIn postings came back unread from the view link and gave their full text there.
- The fitter reads the person's level from the record's largest scope: a staff, principal, head or director role is
  one `scope` gap, never hard; inside a grade, a job with a scope gap goes after one without in the sync queue. A
  cloud or Kubernetes must-have the record lacks is a `stack` gap with a warning.
- `collect_postings.py`:
  - LinkedIn: newest first (`sortBy=DD`); the row's terms (else `ROLE_TERMS`) joined with OR, a term of two or more
    words quoted; up to 5 pages, each from the posting after the last one read. Seen 21 Nov: the guest search gives
    10 postings a page, so steps of 25 skipped postings 10-24 and 35-49.
  - A board's own remote flag (Ashby, Lever, Workable, SmartRecruiters) makes the place "Remote - <place>"; a place
    that names only regions ("EMEA") is checked against the remote regions, not as an office.
  - "Some overlap with US hours" no longer leaves a posting out; "works US hours" still does.
  - A board row's first read takes every open posting, whatever its date; later reads keep their window.
  - The posting text a board's list carries (Greenhouse with `content=true`, Lever, Ashby) is saved in
    `POSTINGS_DIR` and passed as `text_file`: the fit check reads it whole, with no fetch.
  - The same employer and title in the tracker no longer blocks a posting when that job closed, or was skipped only
    by a setting's cut no longer made; the fit cache passes such a cut too.

## [0.45.1] - 2026-11-21

The person's name and contact line come from their profile; `job-search.env`'s lines only override them.

### Changed

- Letters, the CV and letter file names, the form brief's first name and the usage report's redaction read the name
  and contact from the profile (`profilelib.person`): `person.name`, that name in capitals on top of letters, and the
  contact line "<city> · <phone> · <email> · <LinkedIn>" from `person.location`, `phone`, `email` and
  `links.linkedin`, never the home address. `PERSON_NAME`, `NAME_ON_CV` and `CONTACT_LINE` in `job-search.env` still
  win where set: an install that sets them sees no change, and an empty `CONTACT_LINE` now gives the profile's line.
- The usage report and `employer.py merge --from-checks` mask every spelling of the name and contact, from
  `job-search.env` and the profile together (`profilelib.identity`), and write nothing when no name is known.
- `check_setup.py` no longer requires the three lines, and names one that only repeats the profile (remove it); a line
  with another wording stays.
- `init_career_folder.py` takes only the main folder; the env template's name lines are commented overrides; setup
  fills the profile instead. A letter with no name known stops with the command that sets it.

## [0.45.0] - 2026-11-21

Phase 1 of the data redesign: every write to the shared records goes through one library that refuses a stale base,
checks what it writes and logs it; one check script names every record fault; three facts read from free text become
fields: a waiting job's `waits_on`, a login row's `origin` and a hiring step's `done` date. The file layout does not
change.

### Added

- `recordlib.py`: the one way to write the seven record files (tracker, PIPELINE, logins, questions, sessions,
  employer checks, saved searches). A file changed since the command read it is not written ("STALE: ... run the
  command again", exit 3); a value the command writes wrong is refused ("REFUSED: ...", exit 1): a status outside its
  vocabulary, a job made submitted with no applied date, a job made waiting with no `waits_on`. Older rows never
  block a write. Every write appends `{rev, at, script, file, ids}` to `changes.jsonl` beside the tracker
  (`CHANGES_LOG`). A command that writes two files checks both bases first; collect_postings.py and questions.py run
  a STALE subprocess once more.
- `templates/schemas/<kind>.schema.json`: each file's shape and vocabularies (statuses, to-do kinds, stages, login
  origin), each vocabulary listed once; trackerlib.py and logins.py read theirs from there. The `.schema.json` names
  keep `.gitignore`'s guard on a person's own `pipeline.json`, `logins.json` and `employer-checks.json`.
- `records.py check`: one `check: <id>: ...` line per fault, rows with the same fault on one line: shape, sent,
  waits, links, dupes, steps, employer. `export_dashboard.py --check` prints them; its own lines for an unknown
  status, a repeated role, a wait with no site or no to-do, a sign-in on a job board and a past-due step moved there.
- PIPELINE's writer: `track.py step <id> add name= date= [time= due= with= how= link= mail= proposed=yes]`,
  `step <id> done|cancel <n> [<date>]`, `step <id> set <n> key=value`, and `track.py outcome <id>
  rejected|closed|declined|withdrawn <date> [reason= mail= why= category=]`. Steps keep their number; an entry with
  `same_as` writes into the entry it names; an earlier outcome goes into the entry's history.

### Changed

- A waiting job's `waits_on` `{kind, login, since}`: `track.py set` writes it for a waiting status, `wait` names the
  site (and takes needs-captcha); a sent or ended job keeps it only in its history row. It replaces the job's own
  `login` field, still read on older rows.
- A login row's `origin` (sync, claude, person) replaces reading the sync note's text; `logins.py set` takes
  `origin=person`.
- `track.py set` refuses a status outside the vocabulary (it accepted any `needs-<word>` before).
- Rules and skills: the shared records change only by their scripts, never by hand; a STALE refusal means run the
  command again; PIPELINE changes only by `track.py step` and `outcome`; a sub-session's own script call is safe, and
  the coordinator keeps the other files alone.

### Fixed

- `track.py wait` on the older `{companies}` tracker named a Workday site "Workday · " with no employer.

No Claude tab groups left behind in Chrome, and one order for finishing the open applications.

### Changed

- Chrome tabs: a session works in one tab (an applier in its own), navigated for each page, closes it once its
  piece is done, and closes every own tab before its final report or handoff, except a held `>>>` tab. Every
  sub-session's brief ends with that line, and the run closes its own tabs before its report. Seen 21 Nov: 14 tab
  groups left by sessions that ended with tabs open. A group is its session's alone (its subagents share it) and
  goes with its last tab.
- The run's health check reads Claude in Chrome without `createIfEmpty`, so it opens no window and no tab group.
- On the first run of the week, when no session is open, the report says that Claude tab groups with no `>>>` tab
  can be closed.
- Apply order: first every application that needs nothing from the person; then one round asking for all sign-ins,
  and those applications; last, one list of what the person must do or do with Claude (essays, codes, CAPTCHAs,
  decisions, go-aheads). The run asks at its start only for a missing program or connector, no longer for sign-ins.
  A form whose Submit sends a code is filled and waits for the last list, and so does an expiring step on a held
  form. A finished search's questions join the last list (each is still on the Questions page at once). plan orders
  by these groups first.
- A scheduled run starts no session: it runs the scripts, the workflow, plan and the Gmail step in its own context,
  applies through `cenk-jobs:applier` subagents, and proposes any other piece as a card. "Run my job search now" in
  a coordinator with a conversation behind it starts a fresh session for the run.

### Fixed

- The coordinator no longer submits a sub-session's form itself, since that session's tab is in a group it cannot
  see: it forwards the person's go-ahead, quoted, and the session submits.

## [0.44.3] - 2026-11-20

Four lessons from the 20 Nov search, and the follow-ups of the 0.44.1 commit review.

### Added

- `career_view.py scope [--set remote_regions=<a,b> any_mode_places=<a,b>]`: shows and writes the search scope, so a
  scope the person states reaches the search scripts (it never did: 89 of 103 postings of one run were out of
  scope). An older list of places is kept as `preferences.locations.places`.
- `searches.py scope-ok <id>` (keep a row outside the scope) and `searches.py query <id> "<terms>"` (a row's terms).
- `references/sites/dover.md`: a Dover posting page is drawn by script; the search session saves its text from Chrome.

### Changed

- A search row's own place narrows the person's places, never widens them: an office or hybrid posting must also be
  in the scope. A remote search or a remote posting keeps its own places; a place that names a hybrid or office part
  is not remote.
- `searches.py due` leaves out a script row whose every place is outside the scope, with an "outside the scope" line
  for the Questions page (turn it off, or keep it).
- Remote Rocketship: a title or stack with no page (404) is skipped with one line; the row fails only when every page
  does. Before, one dead title marked the whole row gone after two runs.
- `collect_postings.py` names each unread posting whose text it could not save ("no text saved"), with the file the
  next fit check reads; the fit check reads a dover.com page without that file as "none" instead of fetching it.
- Board discovery uses WebSearch's `allowed_domains`, one board kind per search; `site:` in the query is often ignored.
- The full employer check before a hiring step runs again when the last is over 90 days old.

### Fixed

- An apply job the form step left out of its file, or every apply job when the step wrote no readable file or no
  review, was queued without form answers or review: it is held for the next run like an unreviewed one. Only a form
  step of the same run counts.
- An employer was dated "screened" when its second check or judge failed: only a completed check (a clean screen, or a
  second check after it in the same run) dates it.
- A form step's reply with a Git Bash path (`/c/...`) counted as form-failed, and sync could not read it.
- `--screen` for an employer with new postings and a due second check ran only that check, never the full screen.

## [0.44.2] - 2026-11-20

Smaller rules and skills with one owner per fact, and a hook that holds the no-screenshot rule.

### Added

- `hooks/no_screenshot.py`, a PreToolUse hook on the `computer` and `browser_batch` tools of Claude in Chrome and of
  the app's built-in browser: it denies a screenshot or a zoom in a job-search session (a folder that holds
  `job-search.env`, or one below it), and an unreadable call that names one. Clicks, typing and every other folder
  pass.
- Parts read only when their reader needs them: `RULES/start.md` (a session outside the main folder),
  `RULES/tools.md` (one line per script, `fx.py` and `jsenv.py` added), `references/install.md` (setup step 1),
  `references/choices.md` (setup step 4 and any change of a choice), `references/study.md` (study and after-a-step
  sessions), `references/weekly.md` (the first run of the week) and `references/saved-searches.md` (none saved, an
  alert decision, tuning).

### Changed

- The run's order is one numbered "Each run" list in /cenk-jobs:coordinate; RULES.md, RULES/run.md and the schedule
  skill point to it.
- One owner per fact: the question rule and the profile writes in RULES.md, not in each skill; the lesson route,
  "I'm at my PC" and the start-of-run line in coordinate; the code-on-Submit rule in `references/filling.md`; the
  guarded items in one bullet.
- A step due within 24 hours: one rule in RULES/urgent.md: one notification for all of them at the end of the run
  that finds them, or at once outside a run.
- Page reads are capped: `read_page` with `max_chars` 5000, or `javascript_tool` returning JSON; `get_page_text`
  only on a short page; a booking page with `find` or `read_page`. The link check says how a page is read; a
  SuccessFactors link opened signed out lands on the site's home page.
- `references/filling.md` says each rule once (screenshots, true answers, consents, guarded items); its "(session)"
  marks are fixed for uploads (the session builds and copies the letter, the applier uploads) and for the Greenhouse
  and Ashby question reads.
- Setup says what it needs in one sentence first, asks for `ROLE_TERMS` and `REMOTE_REGIONS` with the places, takes
  its cost lines from `cost.py table`, ends with a report and starts a fresh main session for the first search.
  Prepare ends with a report.
- The calendar's `list_events` and the connector reads run once per run, not before every refresh.
- The search skill's account of `collect_postings.py`'s internals is in the script's docstring, with its LinkedIn
  pacing corrected there (4.5 s; after a refusal 60 s, then 8 s).

### Removed

- The end-of-run message asking every open sub-session to write its handoff.
- `variants.py models` passed by hand to the workflow: `workflow_args.py` already passes it.

## [0.44.1] - 2026-11-20

Four lessons from the job search, the workflow fixes from the workbench review, and the full employer check before a
first hiring step.

### Added

- The full employer check before an employer's first hiring step (RULES/employers.md promised it; nothing called it):
  `workflow_args.py --screen "<name>" --out <dir>`, the coordinator's "Employer check" piece, and prepare waits for
  it. An employer with no new posting runs only the screen (`screen_only`). `track.py sync` marks each screened
  employer with the date, so the check runs once.
- `make_letter_pdf.py --job-file <prepared file> --job <id>`: the company and the role come from the file.
- `references/sites/remoteok.md`.

### Changed

- The prepared-jobs file holds only the jobs to apply to, with the form's fields; `track.py sync` merges it with the
  fit check's result by job id. The form step no longer copies every job's requirements, which saves output tokens and
  copy errors.
- A letter is written once, by the funnel's writer: plan and apply use the prepared one, and only a job without one
  gets it then. Its PDF is still built on the day it is sent.
- The workflow's agents write and change JSON with the Write and Edit tools; Python in the shell mangled accented
  letters (Git Bash on Windows).
- Each step's model comes from its agent's front matter; the workflow names only the judge's and the plain review's.
- A RemoteOK posting is applied to on the employer's own page (Apply there needs a paid plan), else skipped. Before
  filling, the employer's own posting page wins over a job board's "remote" label.
- Workday: a page is never reloaded (a reload can sign the tab out; the saved draft keeps only steps 1 and 2), and
  the go-on-without-AI choice goes to the person at once.

### Fixed

- The writer's and reviewer's letter command took the company and role from posting text inside a shell line, where
  a `$(...)` would run.
- Any reply from the form step counted as a written file; now the reply must name the file, else the route is
  `form-failed`. A reply such as "Wrote <path>" is read by `track.py sync` too.
- A failed writer or reviewer left an unchecked job queued: a job keeps `review: "due"` until the reviewer marks it
  "done", and sync holds a due one for the next run.
- Two companies could share one prepared file (accents, or names alike in their first 40 letters).
- A failed cheap check read as "not needed"; a fit check that failed after it dropped its result.
- The employer prompts carried an argument no caller built (`decided`); the categories were hard-coded instead of
  read from the person's rules.
- `apply: list` still ran the employer checks.
- In the full check: a category the screen left out counted as clean; a judge's partial answer dropped the other
  categories; the verified route merged ties the second check had dropped. A failed judge is `judge-failed`.

## [0.44.0] - 2026-11-20

Write free texts with the person, plain links instead of hidden tabs, both pages kept current, five fixes to the
dashboard and Questions page, and the first fixes from a review against the workbench rules.

### Added

- `/cenk-jobs:write`: one essay, motivation answer or letter, written with the person. The order is the
  employer's AI rule in one line, the company and role in a few sourced lines, the person's matching background and
  gaps, "Why this role for you?", a draft in their voice (a gap mid-paragraph, the end on a strength), then only
  the changed parts. It fills no form; the essays round runs it.
- `questions.py answer <id> --file <text file>`: a long answer from a UTF-8 file.
- `questions.py build --check`: says when a build would now write other files than the last build did (the
  Questions page is behind); `export_dashboard.py --check` prints it, so one check covers both pages. Each build
  records a fingerprint of the files it writes; files built and never written to the page are not caught.
- `track.py wait <id> account-needed ... login=<site>`, kept on the job; `track.py set ... repeat_of=<earlier id>`.
- Every script that changes a record the pages show prints `pages behind: refresh both`.

### Changed

- A page the person only has to look at or act on is given as its address, marked "open in Chrome", and Claude
  closes its own tab: a tab in Claude's tab group is hard to find. Only a tab holding a filled form stays held.
- A turn that changed a record ends with `export_dashboard.py --check`, and both pages are refreshed once when it
  names one. A refresh that writes a page template or uploads every file goes to a fresh session.
- A dropped question shows under Done for 7 days with a note naming what happened, like a closed one.
- Every agent has a `maxTurns` cap (about 2-3 times a long run), and its description ends with `Internal:` and
  the skills that start it.
- The applier loads its Chrome tools in one ToolSearch, reads pages with `read_page` (`max_chars` 5000) or
  `javascript_tool`, and uses `get_page_text` (no size limit in Chrome) only on a short page.
- `/cenk-jobs:setup` starts only when typed (`disable-model-invocation`): it installs programs and changes
  settings. Its description leaves every session (about 75 tokens).
- Safety rules that lived only in a part now stand in RULES.md:
  - a one-time code is masked;
  - military-service answers are private;
  - a private value never goes into a handoff, brief or report;
  - a calendar event is deleted only after the person's yes.
- The coordinator's run ends with `usage.py log run ok` and `sessions.py unlock`. A sub-session's brief names
  `${CLAUDE_PLUGIN_ROOT}` paths.
- The manifest's description is one sentence (the skill list is in the README); it gains `repository`. The catalog
  entry's description and keywords match it.

### Fixed

- A job found on a job board and applied on the employer's own site no longer asks for the board's sign-in: a board
  is the login only for its own form (Easy Apply, Indeed Apply), and `wait ... account-needed` needs `login=` when
  the records name no site. `logins.py sync` files a job under the row of its site, never a second one, and a merged
  row takes its state from the latest check, never from a row `sync` made.
- A login row set by hand that no job waits on says "no application waits on it (since <date>)" instead of an old
  "Sign in ..." note.
- A question the person chose to discuss is no longer dropped when its jobs end; `questions.py add` refuses several
  posting links with one `job=`.
- The Questions page's "to discuss" count is counted at each build, not copied from the last record.
- A re-application recorded with `repeat_of=` is no longer a check line at every run.
- `track.py sync` could record one employer's check for another: a workflow label cut the name at 20 characters,
  and "Acme" matched "Acme Defence". Labels carry the whole name, and sync matches it exactly (a cut label from an
  older run still matches by prefix).
- The apply skill named its filling rules and site notes from its own folder, where none exist: they are the
  plugin's (`../../references/`).
- Contradictions in the rules and skills:
  - a sub-session's new facts go into its handoff, never the master record;
  - pay goes only into a form's pay fields;
  - under `APPLY=auto` a planned batch is applied without a per-batch OK;
  - a run with no end row for 6 hours no longer blocks the next run;
  - a hiring step's Do now row links to its email;
  - an empty `SESSION_MODEL` is Sonnet;
  - an unsure employer-name match goes to the Questions page.
- Privacy:
  - the apply report names the fields answered, never a profile, private, guarded or pay value;
  - a degree example that read like one person's record is replaced with a made-up one;
  - the developer's blacklist merge moves from a job-search rule to the repository's CLAUDE.md.

## [0.43.0] - 2026-11-19

Interview study notes, weekly board discovery, and a coordinator that stays free for messages.

### Added

- Interview study notes: `INTERVIEW_LESSONS_DIR` (default `career-records/interview-lessons`) with `technical.md`,
  `screening.md` and `roadmap.md`. Study and after-a-step sessions read them first and end their handoff with
  `Weak answers:` lines; the coordinator writes them in. Never read for the master record, CVs, letters, forms or
  essays, never in an agent's brief (RULES.md). `init_career_folder.py` creates the three files empty; an older
  folder gets them at the coordinator's first write.
- Weekly board discovery (search, step 8): 8 web searches (Greenhouse, Ashby, Lever, Workable x the remote regions
  and the person's places); `searches.py discover --file <links>` prints each board not saved yet; after the free
  employer checks, each one not excluded becomes a weekly script row. Cost: about 50-100k W a week, 1-2% of a run.
- `searches.py every <id|source> off`: a row never due again, listed as off; a number turns it back on.

### Changed

- The coordinator sends every long piece to a fresh session (searches, workflows, analyses, page-check and
  publish-and-verify rounds, requests from other sessions) and only records and answers: a busy session loses a
  message it does not answer within 20 s (19 Nov: 8 lost in about 1 h of dashboard rounds). The exception for one
  form whose sign-in would expire is gone; a scheduled run still does its pieces as subagents.

## [0.42.1] - 2026-11-19

### Fixed

- `export_dashboard.py --check` no longer says the page is behind on every run: the export time (`meta:generated`)
  is left out of the recorded digest, so `upload:` names index.json only when its other rows change. An upload
  recorded by 0.42.0 or earlier lists index.json once more, until the next `--uploaded`.

## [0.42.0] - 2026-11-19

The dashboard review: the empty tabs fixed, states worked out for today, one row per site, the check lines the
records needed; the Questions page kept current; and the form settings (emailed codes, optional fields).

### Fixed

- Do now, Sessions and Hiring steps were empty: the Dashboard runtime hands a row's list (`apps`, `also`) to the
  page as JSON text, and `.map` on it failed. The page reads both forms (`jaIds`). Seen 19 Nov.
- The page works out each row for the viewer's day: a due date passed is late, a task due today or tomorrow urgent,
  an upcoming step whose day passed is past; the header counts come from those rows (`do_counts`). A step with no
  date is "Proposed, no date yet", never "Past". The summary bar is stored empty, as the runtime asks.
- Claude's own to-dos ("Claude: ...") and a job's note are no longer the person's to-dos: Claude's to-dos, jobs
  ready to send (long-shots held named) and unread postings are Claude's next; a job waiting on the person with no
  to-do shows "Waits on you: <note>" with a check line.
- Logins: a job board's rows are one row (the latest check wins, jobs summed), with a check line to merge them;
  "Needs you" is one rule, the export's `needs` flag. Example: "LinkedIn Easy Apply" and "linkedin".
- Whole words: "Platform architecture interview" is no form task, and the pay mask leaves "Moderate" whole.
- A job whose folder lists no step takes its steps from PIPELINE; a step's detail has no leading ", ".
- The Calendar tab uses `CALENDAR_COLOR` and `CALENDAR_PREFIX`, all-day events first on their day, 250 events.
- A run with no end row for 6 hours reads "no end recorded", never "Running now".
- The Questions page hides Done items older than 7 days itself; every dashboard refresh also builds it.
- From the Job search coordinator's check of the live pages:
  - a to-do with a due date counts as a task on a deadline;
  - the header reads "label: number", so "1 sessions" is gone;
  - the last-run line pairs an end only with its own start, and keeps the end's date;
  - a merged site keeps its plainest name ("LinkedIn");
  - a site no job waits on is never "Needs you";
  - a call with only a meeting link reads "Video call" in Where;
  - an older "done" question is shown under Done;
  - "last answer recorded" moves only when an answer is recorded, and comes from the questions when no round
    recorded one.

### Added

- Check lines: a folder in another stage than the records; the same employer and role sent twice (also a flag on
  the later row, never hidden); a status the plugin does not know (`needs-<name>`); a session that names an employer
  with a running job and has no jobs; a reminder that is not a date or on an ended job; Moving forward with nothing
  for 7 days; the older `rejected.reason` shape. `--check` says when the page is behind the records.
- Tables say "Nothing here" or why a source did not load; Hiring steps shows the due date; session rows link.
- `EMAILED_CODES=off|on` (default off): the session reads an application's emailed code or confirmation link in
  Gmail (the form just submitted, its own sender, 15 minutes); sign-in codes, CAPTCHAs and passwords stay the
  person's. `OPTIONAL_FIELDS=off|fill` (default off): demographic and EEO fields from the profile.
- `fx.py <amount> <from> <to>`: any pay field in another currency at the day's ECB rate, rounded up.
- `track.py brief` starts with the `filling:` line (LETTERS, EMAILED_CODES, OPTIONAL_FIELDS, first name);
  `choices.py show` names essays ask or auto.
- Tabs that wait on the person are titled `>>> <first name>: <company> <action> <<<`; a form is read back before
  it is handed over and refilled without a reload; a refused Submit click is retitled and said, never worked around;
  only the opener closes a tab. An optional letter field gets the letter unless `LETTERS=never`. A number recalled
  with no record never goes into an essay; an employer that forbids AI stops the job even with essays on auto.
- The coordinator never starts an apply session from an automated turn: it proposes a card.

### Changed

- Index row `actions:waiting` counts the jobs waiting on an employer; `meta:generated` has `n` 0.

### Removed

- Dead export fields: `applications.letter`, `steps.upcoming`, `sessions.name` and `due`, index rows `logins:ok`,
  `excluded:n` and `sessions:*`.

## [0.41.0] - 2026-11-19

The fit check as a weighted score, new search sources and a location check before the funnel, employer replies as
fit clues, and a scheduled run that takes over (19 Nov search, 163-reply analysis, 18-19 Nov lessons).

### Added

- Fit score: the fitter returns each requirement in the posting's words with its place (title 4, must-have with
  years 3, must-have 2, nice-to-have 1) and its match (years held / asked, capped at 1; else hands-on 1, adjacent
  0.5, absent 0); code computes the score, the same in the workflow and `choices.py grade`. Example: 72 -> normal.
- Grades: 80+ high, 65-79 normal, 50-64 long-shot, under 50 weak (a skip, listed). A posting not read in full is
  `unread`: it stays found, and the next run's fit check reads its text saved by `fetch_jd.py --posting`.
- `LONG_SHOTS_PER_DAY` (default 0): long-shots sent a day after high and normal; `track.py` holds the rest.
- `FIT_SETTINGS` (`apply/fit-settings.json`, `templates/fit-settings-example.json`): weights, grade bands and
  channel notes per place, which go into the reason line and never change the grade. `choices.py fit` shows them.
- The fitter rates scope, never skips for it: one team's EM is the person's own level; senior or group EM,
  managers of managers, staff or principal, head or director are adjacent (0.5). A domain requirement names the
  record's closest fact or "none". Requirements, score and grade stay with every job, skips too.
- Sources: `remoterocketship` (board=<country>, a term is a title slug, `tech=`; read daily), `himalayas-search`
  (board=<country>; discovery only: `apply_url` empty with an `apply_note`, the fitter finds the employer's page;
  the `himalayas` feed too), `workable-search` (remote, with a place or region of the person's).
- A location check before the funnel (`LOCATION_CHECKS`, default 60 a run): Ashby and Greenhouse locations, the
  page text ("Remote - Poland", "must be based in", US hours); outside the person's places: left out, no tokens.
- `feedback.py`: a line per employer reply (`FEEDBACK_LOG`), silence after 14 days, clues for the fit check
  (`FIT_CLUES`, passed as `fitClues`), and an analysis by score band with proposed grade bands; scripts only.
- `searches.py every <id|source> <days>`.

### Changed

- Two soft gaps (a job from before 0.41.0) is grade `weak`, a skip with that grade; a normal fit cut by
  `APPLY_FITS=high` keeps grade `normal`. The grade output has a score column.
- Feeds wait 3 s between calls; 2 refusals (429) in a row stop a source for the run, its rows stay due.
- Boards and `workable-search` rows are read every 7 days by default; older rows keep theirs
  (`searches.py every greenhouse 7`).
- A posting already in the tracker under another link (the same employer and title) is left out. A "team lead"
  title needs an engineering word.
- No LinkedIn sweeps and no board discovery by guessed names (search skill).
- The coordinator never runs a search, workflow or analysis itself: a piece the app will not start is a card or a
  question. Exceptions: a scheduled run's own session does its pieces as subagents; one form whose sign-in would
  expire runs as a subagent.
- A scheduled run that finds a coordinator active takes over: it asks for its handoff and runs as the day's
  coordinator (16-18 Nov the run stood aside and never ran).
- Each employer reply read from Gmail gets its feedback line (prepare); the search runs `feedback.py silent --add`,
  `clues` and `analyse` weekly.

## [0.40.0] - 2026-11-19

The cost per Claude plan, from the token study of 5-18 Nov (554M W in 14 days; one coordinator session 51%, cache
reads 68%).

### Added

- `data/plan-costs.json`: the static table. Plans as a multiple of Pro (Pro 1, Max 5x 5, Max 20x 20), each step's
  W with its source (setup 5-10M, an estimate; a search run 3.6-8.4M, an application 0.18-1.1M, a hiring step's
  prep 2-11M, measured), a steady week, the 30% target. `pro_week_w` stays null until a calibration week is in.
- `cost.py table [<plan>]`: each step's W and its share of the plan's week ("share unknown" before a calibration);
  `cost.py calibrate [<plan>]`: W per 1% of the week, from the status line log and every transcript on this
  computer; `cost.py context`: the coordinator's context and start day, "hand off" or "keep".
- `statusline.py --log <file>`: a row each time the 7-day share changes (`PLAN_USAGE_LOG`, default
  `apply/plan-usage-log.jsonl`); `statusline.py install` adds it to the setting. A status line set up before
  0.40.0 logs nothing until `statusline.py install` runs again.
- `COORDINATOR_CONTEXT` (default 200000 tokens).

### Changed

- A fresh coordinator per day: at the start of a turn the person started, a coordinator begun before today or past
  `COORDINATOR_CONTEXT` writes its handoff and starts a fresh one (`coordinate`).
- Sub-sessions start on Sonnet by default (`SESSION_MODEL=sonnet`, now a cost choice); an essays round and study
  take the main session's model. An empty `SESSION_MODEL=` (every folder set up before 0.40.0) now means Sonnet
  too; `choices.py set SESSION_MODEL=opus` keeps the larger model.
- `RULES.md` "Cost": subagents are only the plugin's own agents, never general-purpose or Explore.
- `PLAN` takes pro, max5, max20 or other (max: an older max5). Setup shows `cost.py table` before it starts, the
  setup week apart.

## [0.39.0] - 2026-11-18

The coordinator reads the shared coordinator rules from cenk-base.

### Added

- `profilelib.py coordinator`: the path of `$CENK_BASE/references/coordinator.md`; exit 1 with the line to run when
  cenk-base is not loaded or older than 0.2.0 (`claude plugin update cenk-base@cenk`).

### Changed

- `coordinate` reads the shared rules first and keeps only the job search's own part; its copies of one coordinator
  per folder, titles, briefs, quoted go-aheads, hand-off files and archiving are gone. Its step 0 checks the shared
  rules file, so a missing or older cenk-base stops the coordinator before it writes any record.

## [0.38.0] - 2026-11-18

The daily search from the 17-18 Nov experiment's real fits: boards and remote feeds first, rules before any model.

### Added

- Remote job feeds as script sources: `source=remotive|remoteok|jobicy|himalayas|arbeitnow` (no board); a feed's
  posting passes only with a region of the scope in its own location field (none named: it does not pass).
- `searches.py add ... mode=remote|any`: LinkedIn's remote filter for `remote`; `searches.py rates` (real fits per
  row, from the funnel's high and normal grades; a row with 20 screened and none is asked about, never dropped);
  `searches.py import <profile.json>` (LinkedIn blocks, boards, feeds; saved rows kept).
- Title rules before any text is read: `SEARCH_RULES` (default `apply/search-rules.json`;
  `templates/search-rules-example.json`), with forms_out, low, level, senior, senior_need, senior_no, no, soft_no,
  need. The same lists filter boards and feeds.
- A LinkedIn remote search's posting goes to the funnel only when its own text speaks of remote work (`TEXT_FETCHES`
  texts a run, default 40); one unread waits for the next run.
- Fit cache: a posting whose employer and title match one the funnel skipped for fit in the last 30 days is left out;
  the same job from two sources in one run is screened once (the board's link kept).
- The search scope from the master record's `preferences.locations.search_scope`: its `remote_regions` stands for
  `REMOTE_REGIONS` and its `any_mode_places` for `PLACES`, each when present.

### Changed

- collect_postings.py reads boards and feeds first, then LinkedIn by city, then LinkedIn remote searches, and fills
  `MAX_NEW_PER_RUN` in that order. The tracker keeps each posting's search row (`search`).
- LinkedIn: 4.5 s between calls (was 4), a job text 6 s; a refusal (429) pauses 60 s and slows to 8 s; a second
  stops LinkedIn for the run (was the first).
- coordinate, schedule, RULES/run.md: Gmail runs first in every run, right after the handoff check, and is never
  dropped for other work.
- RULES/hiring-steps.md: a message readable only after a sign-in is opened in the signed-in Chrome in the same run,
  else an Urgent to-do.
- references/sites/linkedin.md: Easy Apply's CV upload works through the hidden file input with `file_upload`.
- search: a variant of the searches wins by real fits after the full screening, never by a cheap first pass.

## [0.37.0] - 2026-11-17

Every question reaches the Questions page; a keyword sheet for the call, on the other monitor.

### Added

- `questions.py add general "<question>"`: a question with no job or answer key; `record` prints its answer under
  "act on". Example: "Which monitor holds the call?".
- `questions.py add ... keep=yes`; set by itself when a job was already sent or ended at `add`: the build keeps the
  question open until it is answered. Example: withdraw from a sent application.
- `usage.py run-due [at=<time>]`: "due" on a `SEARCH_DAYS` day after `SEARCH_TIME` with no run started today.
- `cheat_sheet.py call=<n>` (kept as `CALL_MONITOR`) and `--monitors`: on Windows the page opens on a monitor other
  than the call's, placed and sized to the spot, in its own Chrome app window (profile `.cheat-sheet-chrome` in the
  main folder).
- `employer.py decide <name> exclude` prints the employer's running applications (`running: <id> | ...`).
- `export_dashboard.py --calendar <events.json>`: `calendar:` check lines for an event of an ended job, a coming
  step with no event on its date, and a step whose event is at another time. Example: "Job search · Acme: reply
  due 19 Nov" for a job rejected on 16 Nov.
- `export_dashboard.py --page <files/index.html>`: a first check line when the dashboard's page code is not the
  plugin's template. RULES/run.md: each refresh passes both.
- A check line for a sent job recorded `rejected` whose reason says the role was filled, closed or put on hold.

### Changed

- Every skill that asks the person (coordinate, apply, plan, prepare, cheat-sheet, setup): each question goes on the
  Questions page as it is asked, in a run or in chat; a sub-session sends it to the coordinator, which adds it.
- `record` is followed by `build` and the page write in the same turn; `record` prints that as its last line.
- Options separate with `|`, so a label may hold a comma: `options="fix:Yes, I correct them|no:No"`.
- Questions page: the Send bar sits under the questions; sent answers are marked `sent` and shown at once under Done,
  greyed, without buttons; a section "Other questions" for `general`. The coordinator publishes the page again.
- coordinate: fact answers (residence and the like) come only from the records, never from memory; `usage.py
  run-due` at each turn, and the active coordinator starts a fresh session for a due run, never runs it in its own
  context (a run inside the coordinator cost 1.4M tokens). schedule: a scheduled run refused by the lock messages the
  active coordinator.
- prepare writes `keywords.md` (the keyword sheet for the call) beside `cheat-sheet.md` (the study sheet);
  `cheat_sheet.py` builds the wide page from `keywords.md`. cheat-sheet opens the page in the same turn with the
  kept or default spot (top), and asks afterwards.
- `job-search.env.template`: a `CALL_MONITOR` key; `build_app_folders.py` links a step's `keywords.md` in its
  overview; the Questions page's Send message counts the "other" questions too.
- The wide page: coloured heading bands, larger keywords (from 34 px down), spacing, higher contrast.

### Fixed

- A board search's site "Examplia (ashby)" gave the employer "Examplia (ashby)", which `employer.py check` matched to
  the excluded employer "Ashby": `collect_postings.py` drops the board from the name, and employer name keys ignore a
  board in brackets.
- `recheck-running` printed "nothing moved" right after `decide <name> exclude`, which had already saved the verdict:
  `decide` now names the running applications itself.
- Dashboard Calendar tab: times in the viewer's local time (an invitation stored with another zone's offset showed
  that zone's clock), and an event tagged with a job that ended (rejected, closed, declined) is left out.
- The dashboard kept an older copy of its page, which reads fields the export no longer writes (no Sessions tab;
  Hiring steps read `upcoming`): the new `--page` check names it, and the refresh writes the template again.

## [0.36.0] - 2026-11-15

The person's profile moves to the shared base plugin cenk-base.

### Changed

- `plugin.json`: `dependencies` `cenk-base` from the `cenk` catalog; installing cenk-jobs installs it. The catalog
  `cenk-jobs` allows it (`allowCrossMarketplaceDependenciesOn: ["cenk"]`); a clone's install adds the `cenk` catalog
  first.
- `profilelib.py`: no own reader or writer; loads cenk-base's `lib/profile.py` by path from `CENK_BASE` and keeps only
  `form_facts`, cenk-jobs as the default plugin for a setting, and the list of move backups after an erase. Commands
  as cenk-base's: `home`, `path`, `get`, `set`, `erase`, `create [<folder>]`, `pin <folder> --yes`.
- Lookup: cenk-base's. `CENK_HOME`, then `cenk/profile.json` in "My Drive", then `cenk/` in the Claude config folder.
  Old places (`claude/profile.json`, the workbench setting `profile_path`, a `PROFILE` line in `job-search.env`) are
  read with a note to move; `create` copies the profile to the cenk folder. Example: `PROFILE=own/profile.json` is
  read only while `G:/My Drive/cenk/profile.json` does not exist.
- `job-search.env.template`: no `PROFILE` line.
- Setup asks for the profile first, then suggests the main folder `<cenk folder>/jobs/` for a new person. An
  existing main folder stays.
- Setup and the coordinator's handoff check: cenk-base missing stops with the line `claude plugin install
  cenk-jobs@cenk` (a plain update does not install it). `check_setup.py` FAILs on it.
- README: Way 2 adds the `cenk` catalog first.
- Scripts that read the profile run in the Bash tool only: PowerShell does not get `CENK_BASE`.

### Removed

- `profilelib.py create` adding a `PROFILE` line to `job-search.env`, and its check that the other plugins find the
  same file.

## [0.35.1] - 2026-11-15

Fixes from the first real run of 0.35.0: 19.25M W (cost-weighted Opus tokens) for 6 applications; 14 of 21 high
fits were reposts of roles already sent.

### Added

- `reposts.py`: a posting whose employer (its keys and saved names) and title words match a role already applied to
  or declined. `collect_postings.py --out` leaves it out and records it `skipped` "repost of <id>". Example: "Software
  Engineer - Senior" at "Acme" after "Senior Software Engineer (m/f/d)" at "Acme (Parent)".
- `workflow_args.py`: the funnel's args from the scripts (about 8 KB), the person's rules in `rules.json` for the
  agents; an excluded employer is left out and named. The args with the rules and known checks inline were 45 KB.
- `PLACES`, `NOT_PLACES`: the accepted places and the cities ruled out, for every posting, carried ones included,
  and for a search with no place; a ruled-out city is refused inside an accepted country.
- `PAY_TABLE` and `career_view.py pay "<city>" [--set]`: one private pay figure per city; each posting gets its
  city's figure, never the home city's.
- `track.py set --file`: many status changes in one tracker write.
- `sessions.py lock` and `unlock`: one coordinator per main folder writes records; a second is refused while the
  first's beat is under 30 minutes old.

### Changed

- Each fit check reads only its employer's postings (`<outDir>/jobs/<employer>.json`, written by
  `workflow_args.py` with a unique name per employer) and the fit record once:
  measured, each fit check read the whole search file, about 246k characters of tool results.
- Role terms match whole words and phrases: "lead" no longer passes "Leadership Coach".
- The workflow counts the grades before the `APPLY_FITS` cut: high, normal, weak, hard, and how many passed.
- The coordinator title is only the person's own main session's; the handoff file is
  `handoffs/job-search-coordinator.md` and lists every open sub-session with its own handoff file.

### Fixed

- `track.py sync`: the plugin's labels always count; a person's `sync.labels` adds older ones. Seen: older labels
  in a settings file hid every `prep-fit:` result (203 of 239 jobs stayed "found").
- `track.py sync`: a fit's skip sets a job still `found` to `skipped` with its reason, an apply to `pending`.
- `employer_lookup.py`: a 429 is a pause and a second pass (at most 5 a run), not the end of the lookups; a name
  holding " | " is printed with " / ".
- `employer.py alias --not`: the other employer is not offered by any of its keys, an alias key included.
- `searches.py sites --add`: no search for an excluded employer; each new row gets `PLACES`.
- `collect_postings.py --since`: a script search read earlier the same day is read again over the window given.
- `sessions.py sync`: a scheduled run's session is a coordinator, never a piece.

## [0.35.0] - 2026-11-15

Setup asks each cost choice with its token cost; the person's answers decide what a run spends.

### Added

- `choices.py`: the cost choices in `job-search.env`, one key each: `WRITER_MODEL` (opus, sonnet), `EMPLOYER_CHECK`
  (cheap, free), `APPLY` (auto, list), `APPLY_FITS` (normal, high), `LETTERS` (asked, always, never), `ASK_FIRST`
  (send, free_text, interview; empty: all alone), `CALENDAR` (auto, self), `PLAN` (pro, max, other: suggests only).
  `show`, `set` (checks each value), `workflow` (the workflow's args), `suggest <plan>` and `grade`.
- Setup's "The cost choices": ten questions, each with its measured cost in W. Example: "Letters by Opus, about 68k
  W a letter, or the cheaper model, about 40k W".
- The fit grade, in code: the fit check returns the posting's must-haves and its gaps; no gap is high, one soft gap
  (a must-have missing, pay up to 10% under, seniority one step off) is normal, a hard gap or two soft gaps is a
  skip. `APPLY_FITS=high` applies to high fits only. The person reads only "high" and "normal".
- `statusline.py`, opt-in: a status line script that saves the plan's usage share (5 hours, 7 days) to
  `PLAN_USAGE`; `read` gives the run report's line. Claude Code gives the share to no other place.

### Changed

- `ASK_FIRST` replaces `APPLY_MODE`: `send` in it is the old review mode. A folder without the key keeps what it did:
  drafts wait for approval, and applications are sent alone unless `APPLY_MODE=review`.
- A new setup's default is `ASK_FIRST=send,free_text`: an application waits for the person's go-ahead until they
  drop `send`.
- `track.py sync` grades each prepared job and prints the queue high fits first, then the newest.
- `APPLY=list` stops the workflow after the fit check; `EMPLOYER_CHECK=free` runs no cheap check; `LETTERS` and
  `WRITER_MODEL` set the writer's work and model; `CALENDAR=self` books no slot and writes no event.

### Fixed

- Waits the dashboard did not show (16 jobs stayed "found" with no to-do for two days): `track.py wait <id>
  needs-person|account-needed "<what>"` records the status and one to-do with its link together, and the coordinator
  uses it as soon as a wait is known.
- A found or pending job nobody owns is a Do now row of its own ("Waits on you: unknown, ask Claude"), not only a
  check line.
- Workday sign-ins: one row per tenant host. A job on `<tenant>.wd5.myworkdayjobs.com` is "Workday · <Employer>";
  `logins.py sync` matches it to the row of the same host, and renames a row named by its host.
- A data question asked in the chat also goes on the Questions page: a compacted chat loses it.

## [0.34.1] - 2026-11-15

Fixes from the first real run of 0.34.0.

### Added

- `searches.py sites --add`: a script search for every employer whose job links are on a board the script reads,
  named by the employer; setup runs it. `searches.py fail`: a board that answers 404 twice is marked gone, no longer
  due, and listed.
- `collect_postings.py --since`; keys `ROLE_TERMS`, `REMOTE_REGIONS` and `MAX_NEW_PER_RUN` (default 30).
- `career_view.py cvs`: the CV list for the workflow, only versions whose PDF exists.
- `references/sites/smartrecruiters.md`.
- `employer_lookup.py`: the free public-data lookup (Wikidata: founding, headquarters, owners, industry) for an
  employer never checked; one request every 2 seconds (it was throttled at one a second); cached in
  `EMPLOYERS_DIR/public-lookup.json` with the facts found, which are judged again under the person's rules of the
  day. Only an item whose name is the employer's own decides; a prefix match (one item whose name only starts with
  it) is a lead for the cheap check. An exclusion it finds stops the job before any token; what only the person's
  notes can decide goes to the cheap check.
- The cheap employer check: agent `checker` (Sonnet, low effort, at most 2 web searches), label `excl-quick:`, run
  for an employer the lookup could not decide. Measured on 10 real employers: 18.3k W each, against 60.4k W for the
  fit check.
- `variants.py order` and `funnel`: the fit check or the cheap employer check runs first, whichever stops the most
  employers per token for this person; it starts from the measured defaults and follows each run's numbers.
- `career_view.py fit`: a smaller view for the fit check (31 KB against 86 KB for the facts view on a real record).

### Changed

- The plugin's levels: an employer founded in a state, or headquartered there, has a direct tie to it.

### Fixed

- The search window starts at the last finished run (it kept every open posting of a new search, and LinkedIn
  always looked 7 days back); a search's own later check wins; `last_checked` holds date and time.
- A remote posting passes only with one of the search's places or `REMOTE_REGIONS`, or as a bare "Remote" (220 of
  497 were US or Canada remote). A search without terms uses `ROLE_TERMS`; with neither it is skipped.
- A board's postings carry the employer's name from the search row (`employer`, else the site without a trailing
  "jobs" or "careers"), not the board's slug. A search read before starts at its own last read.
- At most `MAX_NEW_PER_RUN` postings enter the funnel per run, newest first; the rest wait in the tracker.
- LinkedIn: up to 3 pages a search over the run's window; a refusal stops LinkedIn for the run and leaves its
  searches due.
- `employer.py check` says "unknown, never checked" for an employer the list does not know (`never_checked`); it
  still goes on, as the person decided.
- The fit check sets salary for each job's own city and never guesses "no letter field" for a form it did not read;
  the form step keeps the fit check's salary and CV file.
- `token_report.py` shows "-" for a run's good-fit figures until they are counted.

## [0.34.0] - 2026-11-14

Fewer tokens per run: search by script where it can, a funnel that checks fit before employers, one agent per kind
of work with its own model, and tools to measure and compare.

### Added

- `collect_postings.py`: every saved search a script can read (Greenhouse, Lever, Ashby, SmartRecruiters and
  Workable boards, LinkedIn's guest search) without a model; filters titles and places by the search's terms, drops
  what the tracker has, `--add` records each new posting with `found_by=script:<source>:<board>`, `--out` writes the
  workflow's search file. Saved searches get `method` (script or agent), `source`, `board` and `place`, and
  `searches.py due --json`. The search skill: a source an agent found without an alert is added as a script row when
  a script can read it.
- Agents `fitter` (fit, open check, pay rule, form questions), `former` (the easy form answers) and `writer` (cover
  letters, and free-text drafts when the person allows them); `preparer` is removed, its work split between them.
- `references/filling.md` (the rules an applier needs) and `references/sites/<site>.md` (Greenhouse, Ashby,
  LinkedIn, SuccessFactors, Workday, Eightfold): the applier reads these two instead of all of `RULES.md` and the
  apply skill.
- `variants.py` and `VARIANTS` (`apply/variants.json`, off until `"on": true`): a named model and effort per step,
  rotated over runs; `models` for the workflow; `count` logs each run's good-fit jobs 7 days after it.
- `token_report.py`: tokens per run and per agent kind from this computer's transcripts, numbers only, sends nothing;
  `--json` for a person who wants to share them. `usage.py log ... variant=<name>`.

### Changed

- The screen-and-prepare workflow is a funnel: the fit check first; the employer check only for an employer passed
  with `screen: true` and a posting that fits; the second employer check only on a hit or an unknown (Opus); then
  the form answers, the writer and the review (Opus only where a letter or a draft was written). Each step's model
  and effort come from the run's variant, else the defaults.
- Only an excluded employer stops an application: unknown, warn and "discuss" employers are applied to, and the
  person is asked about a "discuss" employer (or an undecided level) only once it answers with a hiring step.
  `track.py sync` attaches their prepared jobs, also an unscreened employer's, and its queue takes an unset verdict;
  `questions.py build` asks only then.
- The screener runs on Sonnet by default (was Opus); the reviewer at medium effort.
- The applier returns the fields it filled by name only.
- The dashboard is checked by `export_dashboard.py --check`; a page is read only when a check line or the person
  points at something on it.

## [0.33.0] - 2026-11-14

The upload record holds only what was uploaded; a sent job without a letter says so; lessons from applying.

### Changed

- `export_dashboard.py --uploaded <out dir> <file> ...` records only the files named as on the page and keeps the
  others' earlier record; `all` in place of the names records every file. A bare `--uploaded <out dir>` is refused
  (it recorded every export file found there, also one never uploaded).
- Plan, search and apply: every fitting role at one employer is proposed and applied to at the same time; an
  application running there is no reason to wait (0.31.0 only showed the running ones).
- Plan: open free-text questions are filled when the person's setting `draft_answers` is `yes` (the plan skill had
  missed the 0.31.0 exception).
- Coordinate: `APPLY_MODE` is read at the start of every run and named in the first report line; a finished
  search's questions go to the person at once, in one ordered list.
- Apply, Greenhouse: the plain embed form first, the employer's careers form when the embed fails; the location is
  filled early and the whole form is read again before Submit.

### Fixed

- `build_app_folders.py` listed and copied the prepared cover letter for a sent job whose form had no letter field.
  Now `track.py set <id> submitted ... letter=none` (which apply records for such a form) says no letter was sent:
  the folder lists none and copies none. A record without it keeps its letter line as before.

## [0.32.0] - 2026-11-14

A hiring step's keyword cheat sheet as one page beside the call.

### Added

- The skill `cheat-sheet` and `cheat_sheet.py <job id> [step=<n>] [spot=top|bottom|left|right|corner] [--open]`:
  writes `cheat-sheet-wide.html` in the step's folder from its `cheat-sheet.md` (a heading starts a block, every
  other line is a keyword line) and opens it in a new Chrome window. Columns by the spot: top or bottom half 3, a
  side 1, a corner 2. The top line holds the step, the employer, the date and the call link from `PIPELINE`. The
  page shrinks its own text until it fits the window without scrolling (down to 6px) and shows the size.
- `CHEAT_SHEET_SPOT` in `job-search.env`: the spot, asked once and written by `cheat_sheet.py`.

### Changed

- `build_app_folders.py` lists `cheat-sheet-wide.html` with a step's other files; `prepare` offers the page before a
  call.

## [0.31.0] - 2026-11-14

An undecided finding asks the person instead of excluding; one browser, the person's Chrome; answers drafted for
approval when the person allows it; lessons from applying, preparing and employer checks.

### Added

- A finding's level may be `undecided` (`employer.py record ... flagged level=undecided`, and the screen agents):
  a detailed search could not settle direct or indirect. It excludes nothing and holds nothing up: the Questions
  page asks "Allow, or exclude?", and the search and the applications go on meanwhile.
- The setting `draft_answers` (the profile's `settings.cenk-jobs`, off by default): with `yes`, Claude writes each
  open free-text answer in full from the person's records, shows it and fills it only after their approval. An
  employer's no-AI rule opens the draft as one warning line; a question on AI use is answered truthfully; a "no AI"
  pledge is never ticked by Claude.
- `CHROME_PROFILE` in `job-search.env`: the Chrome profile the job search uses; a page in another profile is named
  with its profile.

### Changed

- `employer.py record ... flagged` without `level=` is refused (it was saved as direct, which could exclude an
  employer on a level nobody judged). An undecided finding never enters the shared blacklist (`employer.py
  merge`) or a usage report.
- One browser: every job site, job board, alert and the mail fallback in the person's Chrome; never the Claude
  desktop app's built-in browser pane (reading and job alerts used it). A browser step names the held tab and how
  to find it; its address is text marked "open in Chrome", and the same address is the to-do's link.
- Lessons: the main session sends new `plugin-lessons.md` lines to the session titled "Coordinator · workbench"
  (0.30.0 named "Coordinator · cenk-jobs" first).
- Apply: read a job's status and pipeline before saying it only needs a yes; read a select field's own options
  before advising a value; replace the stored resume and the capitalised name on every Greenhouse form; Ashby's
  field handling; rank and percentile picks are compared with the evidence text and the records; picks the person
  makes themselves are made in the form, in a named tab; a form in another session's tab group is filled again;
  contractor pay by the contract's length, rounded up, at the day's ECB rate.
- Coordinate: a rebuilt CV is uploaded again by every session that holds a filled form, before any Submit.
- Prepare: the step's date and time are checked against now first, and the next step is named with its time.
- Plan and search: a posting at an employer where applications already run is shown with them, as information;
  several at one employer may run side by side.
- Employers: state lists (the person's country's, the EU's, the UN's, another) are offered as options for a state
  tie.

## [0.30.0] - 2026-11-14

The dashboard shows only what the person does, lists the sessions in the order to answer them, and every export says
what disagrees with the records; searches are saved and read from where the last one stopped.

### Added

- `track.py todo <id> add <kind> "<text>" [where= due= link= login= session= since=]`, `todo <id> done
  <n>|all|kind=<kind>|session=<id>`, `todo <id> list`: to-dos are no longer edited by hand. The kind `waiting`: the
  next move is the employer's; never in Do now, shown in Hiring steps with since when.
- `sessions.py` and the record `SESSIONS` (default `apply/sessions.json`): `sync <list.json>` (the app's session
  list), `set <id|name> state= waits= jobs= due= tab= steps= name=`, `order <id|name> ...|auto`, `show`. The order of
  the sessions that wait on the person: the ones `order` names, urgent, the nearest fixed date, a form held open in
  a browser tab, the fewest steps left, the longest wait.
- The dashboard's Sessions tab and dataset (`sessions.json`, the seventh file), and one numbered "Answer first" row
  per waiting session in Do now; a to-do with `session=<id>` is on its session's row.
- The cross-check: every export ends with one `check:` line per mismatch between the records and the page, then
  `check: <n> mismatches`; `export_dashboard.py --check` prints them and writes nothing. Example: `check: to-do on
  an ended job: J3 (rejected 2026-11-10), 2 to-do(s) -> track.py todo J3 done all`.
- `export_dashboard.py --uploaded <dir>` records what is on the page (`dashboard-uploads.json`); every export ends
  with `upload:` and `unchanged:`, so only a changed file is uploaded.
- Do now kinds `late` ("Past due", never Urgent) and `queued` ("Claude's next": open jobs nobody owns).
- `searches.py sites` (the tracker's sites with no saved search), `add ... note="<text>"`, `--today <date>`; `due`
  with no saved search prints one line that says so.
- `SEARCH_DAYS` in `job-search.env` (`weekdays`, `daily`, `none`, or the days as text), `SESSIONS`, `SESSION_MODEL`
  (the model new sessions start with).
- A hiring step with `"proposed": true` in `PIPELINE` reads "Proposed" and is no task; `"done": "<date>"` marks a
  step done.
- `questions.py build` writes `checked` and `open` into `status/run.json`: the Questions page shows when Claude last
  checked, also before any answer.

### Changed

- The scheduled run is on weekdays at 19:00 by default ("Job search: weekday run", cron `0 19 * * 1-5`); every day
  only when the person asks. The dashboard header reads `SEARCH_DAYS` and `SEARCH_TIME` ("Next: weekdays at 19:00."),
  and each run corrects the two keys from the task's real schedule. A task that runs every day stays so.
- Search: every search has a saved row, created by the plugin (none saved: one per site and query; a person with a
  tracker and no rows: from `searches.py sites`). Each site is checked once for a free email alert and the person is
  asked in one question for all of them. A site without an alert is searched at every weekday run, newest first,
  up to its last check, and never on a weekend (`every=7` makes it weekly; it was every 7 days). An alert email
  that only links to the site starts a search of that site in the same run.
- Logins: a "connected" or "signed in" last checked before the run started reads "not checked since <time>" and is
  not counted as working, connectors too (no run recorded: older than 3 days). The coordinator re-checks each
  connector before every export.
- `track.py set` into submitted or an ended status drops the job's to-dos, prints them and keeps them in the
  history row (`todo_dropped`).
- The export: one application row per job id; a step's date, due, done and cancelled come from `PIPELINE`; no to-do
  of an ended job, except one set on or after a sent job's end date; an open step of a job that is over is "ended",
  never upcoming or past due; an excluded employer's own site leaves the Logins tab (`employerlib.excluded_site`).
- Hiring steps tab: the State column (Upcoming, Proposed, Done, Past, Cancelled, Ended, Waiting since); what is
  ahead first, the nearest first; the steps behind only under "All steps", the latest first.
- Coordinate: keeps `SESSIONS`; a sub-session's title follows its state at once; the person may answer a session's
  one-line question in the main chat; each run compares the calendar with the records and reads every dashboard
  tab in the browser.
- Lessons: the main session sends new `plugin-lessons.md` lines, with their line numbers, to the session titled
  "Coordinator · cenk-jobs" when one is open; a job-search session never starts a session in the plugin's
  repository. A lesson line names no employer and quotes nobody.
- Apply, prepare and the essays round: a later answer beats a prepared one; a hypothetical form question is
  explained first; a public form gets no keep-alive tab; a code step in a held tab is found by the tab's new title;
  a form left at the review page says that Submit sends it as it is; a prep is reread when the study starts; a
  session that drafts answers checks the posting is open before each round of approvals.
- Mail while the connector is down: read and labelled in the person's signed-in Chrome, one-time codes masked.

### Fixed

- A sent job with a kept `not-applied` folder was counted twice.
- A step already done, or due last week, stayed Urgent.
- `logins.py sync` never matched a per-employer site ("Workday · Acme") to its excluded employer.
- A `same_as` application without its own stage was filed under Waiting for a reply.
- With no saved search, a run searched every site again: `searches.py due` printed nothing.

## [0.29.0] - 2026-11-12

The person's own facts live in one profile, shared with the other cenk-* plugins; four lessons from applying.

### Added

- `profilelib.py`: the person's profile (`claude/profile.json` in their Google Drive's "My Drive", or `PROFILE` in
  `job-search.env`): `path`, `get <key>` (`[n]` picks a list item), `get <plugin> <key>` (a setting), `set <key>
  <json|-> [--old <json>]` (compare-and-set: another value there changes nothing and exits 3), `erase <key>` (the value
  and its history; then the earlier versions Google Drive keeps), `create <path>` (only at the path the person chose).
  The writing rules match the workbench's `profile.js`. A key under `settings` changes only with `--yes`, given after
  the person's yes to that key and value: without it, nothing is written, it exits 1 and names the key and both values.
  `erase` also names the backups `move_to_profile.py --remove-old` left, which may still hold the value. With no
  `job-search.env`, `create` refuses a path no lookup finds; after pinning `PROFILE`, it says the other cenk-* plugins
  need the workbench setting `profile_path`.
- `move_to_profile.py`: the one-time move of the person's facts from `MASTER_RECORD` and `PERSONAL_RECORD` into the
  profile. A dry run by default; `--apply` adds what the profile lacks and never writes over another value;
  `--confirm <key>` for a field to confirm (`pronouns_on_linkedin`); `--remove-old` after the person's OK removes
  what the profile holds unchanged, after a backup. Field names and paths only, never a value. It lists for a hand
  move the experience rows' true dates, referees without `agreed_on`, history entries about moved fields, and the
  main-folder files that repeat a profile value.
- The setting `form_facts` (`settings.cenk-jobs`, else `settings.common`, in the profile): the guarded items a form
  may answer from the profile (`birth_date`, `address`, `references`, `criminal_record`, `relatives`, `health`).
  Default none: each goes into the job's needs, as before. ID numbers never.
- `check_setup.py`: the profile (found, readable, `person.name`), `form_facts` names that are no guarded item, and
  old copies (`PERSONAL_RECORD`, person facts or referees in `MASTER_RECORD`); `--needs` names a missing profile. It
  warns when `PROFILE` names another file than the one the other cenk-* plugins find.
- `apply`: SuccessFactors behind a Career Site Builder front end lands on the portal's home page after sign-in: the
  job is opened by its requisition id inside the signed-in portal.
- `apply`: LinkedIn Easy Apply sends only a CV stored on LinkedIn (no file input behind its upload buttons): the
  stored CV's date is checked, and the person is asked once to upload the current CVs.
- `apply`: Easy Apply blocks Next on a work-experience entry without dates: no date is invented and no entry deleted;
  the person fixes it.

### Changed

- `questions.py`: a private answer goes to the profile's `private.<key>` (`typed` is kept as `words`), a
  `key=person.*` answer to `person`; never over another value (listed under "ask the person"; `answer ...
  replace=yes` after the person chose) and never without a profile (listed under "no profile").
- `career_view.py facts` adds the profile's `person` (only name, pronouns, contact, location, languages, links,
  nationality and work authorisation: never address, birth date or a key added later), `employment` and the
  `form_facts` names; never `private` or `contacts`.
- The preparer marks a guarded item that `form_facts` names "from the profile", with no value; the session that fills
  the form types it from the profile.
- A form's questions are read before Chrome opens, from Ashby's `non-user-graphql` (`ApiJobPosting`) or Greenhouse's
  `?questions=true`: `apply`, `plan` and the preparer write a letter only for a form with a letter field, and the
  preparer puts each essay question into needs, so it reaches the Questions page in the same run.
- `PROFILE` replaces `PERSONAL_RECORD` in the env template; the new folder's `career.json` has no person facts or
  references. Setup, coordinate, apply, `RULES.md` and `RULES/questions.md` name the profile: any session saves a fact
  about the person there at once, and a handoff names the key.

## [0.28.0] - 2026-11-11

Lessons from the job-search sessions of 11 Nov 2026: apply sites and the Questions page.

### Added

- `apply`: SuccessFactors uploads a CV through the `span.addAttachments` icon (the "Upload a CV" label does nothing),
  then the dialog's `input[type=file]` (`fileData1`), one upload at a time.
- `apply`: an Eightfold dropdown option takes pointerdown, mousedown, pointerup, mouseup and click, in that order.
- `apply`: Workday can end the session after about 25 minutes on one application: each step is saved as soon as it is
  filled, and the sign-in is checked before the next step.
- `questions.py build` ends a job question whose jobs all ended, so nobody answers it for nothing: `closed`, with a
  note saying when, if one was sent; `dropped` if none was (excluded, declined, skipped, closed, failed).

### Changed

- The run order in `schedule`, `coordinate` and `RULES/run.md` names the shared-list update after the handoff check.
- `questions.py record` records button answers at once and lists every typed answer under "read first": Claude reads
  it, records a plain answer with `answer` (spelling and grammar fixed, meaning unchanged) and replies to a question
  or remark ("did we already send this?") without recording it.

## [0.27.0] - 2026-11-11

A new version of the shared blacklist reaches the person's own records.

### Added

- `EMPLOYERS_DIR/shared-seen.json`: per employer and category, a fingerprint of the shared list the person last took
  in (the status and a sha256 of the fields as found, 12 hex; 37 KB against 128 KB for a copy). The first time, only
  the fingerprints are saved.
- `opinion` (its date) on an employer the person gave an opinion on: a decision (`employer.py decide`, or an answer on
  the Questions page) or a finding they stated (`employer.py record ... --person`); an older entry with a decision
  counts too. `employer.py check` shows it.
- `employer.py shared-update [--from <file>] [--apply]`: per changed check, an employer the person never gave an
  opinion on follows the new version, a retraction too (the old finding goes to the history; one line each in the
  run report); an employer with their opinion gets one `ask` item, with every changed category, and a question for
  the Questions page ("Allow, or exclude?"); a change its record already holds needs none. A check that `merge` would
  refuse (no source on a finding, an unknown level or status, another category) never enters the records. A dry run
  without `--apply`; `--apply` backs the records up first. Only an exact own entry takes an update; a group entry
  covering a unit keeps its record.
- The coordinator runs it each run after the handoff check: a dry run, the questions, then `--apply` (so a stopped run
  loses no question), then `recheck-running`.
- `apply`: signing in to SuccessFactors from a job's Apply link can submit at once by quick apply from the stored
  profile: upload the CV to the profile first, or sign in from the site's home page.

### Changed

- README: eight categories, the first "ties to the state of Israel"; the second check and shared-list updates.
- A note that limits which employers are acceptable ("Western countries only") never lowers a finding's level in the
  second check: the level stays as found and the category's action decides, exclude or ask.

### Fixed

- `recheck-running` and `track.py sync` saved the "discuss" of a due second check as the employer's verdict, so after
  the second check an employer still at "discuss" for a real reason looked unchanged and was never listed. They now
  save the verdict from the findings and levels alone; the jobs still wait while a second check is due.

## [0.26.0] - 2026-11-11

Employer levels per category, a second check against the person's own rules, and running applications checked again.

### Added

- Levels per category in `templates/employer-rules.json`. Defence: direct = a defence offering (a product line, or a
  defence sales team or page); indirect = named sales to the defence industry, armed forces or a defence ministry,
  with no defence line; a general product open to anyone is no tie (`clear`, with that fact).
- State categories (`state_category`): direct = HQ in the state, an owner from it, operating only there or only for
  it, selling to a state body or a state-owned company (police included), or a hit on the category's lists;
  indirect = an own office, R&D team or subsidiary there, selling there itself or through a reseller, an investor or
  another firm between them; self-service users are no tie. `israel` is the only default state, with its four lists;
  another is added only when the person names it.
- A second check against the person's own rules (a category's `notes`), only for a finding in that category:
  `own_level` direct, indirect or none, `own_why`, `own_checked` and `own_rules` beside the finding, which stays as
  found. The workflow runs it as `excl-own:` (one agent per employer); `track.py sync` records it, only for a
  category whose second check was due; verdicts, the Questions page, the Excluded tab and the usage report's counts
  use it. A failed or missing second check gives "discuss", never "allow".
- A change to a category's notes makes its second checks due again: each keeps a fingerprint of the notes it was
  judged against (`own_rules`, sha256 of the notes, 12 hex); the earlier one counts until then.
- `employer.py check` lists `recheck` (second checks due) and says "discuss" instead of "allow" while one is due.
- `employer.py own "<name>" <category> <direct|indirect|none> why="..."`, `employer.py recheck-running` (every
  employer with a running application judged again; lists those that moved to exclude or discuss, or need a second
  check, and saves each moved verdict) and `employer.py rules` (the rules as they apply, for the workflow).
- `templates/withdrawal-email.txt`: a version without the reason (facts only).
- `apply`: LinkedIn Easy Apply's prefilled numbers are checked against the record; its salary fields take a number
  only; "The captcha is invalid." at Submit is a CAPTCHA stop; `input[type=button]` dropdowns hold the choice in their
  value; a SuccessFactors `talentcommunity/apply/<id>` link that opens the home page is not a closed posting;
  `javascript_tool` returns JSON, since `key=value; ...` output is blocked as cookie data.

### Changed

- The first check judges levels by the plugin's levels only; the person's notes act only through the second check.
  The levels, the state category and each shared category's `what` always come from the plugin, whatever the
  person's copy of the rules says.
- An own office, R&D team or subsidiary in a state is an indirect tie (was direct); being founded there no longer makes
  a direct tie by itself. The `israel` label is "Ties to the state of Israel".
- A withdrawal mail is optional: the person is asked first whether to send one and whether to give the reason.
- Sanctions stay a name check on the lists the person follows; no state-level rule.
- The general indirect level also names another firm between the employer and the category.
- The custom-category example in the rules template uses `exclude` (it said `never`, which counts as `discuss`).

## [0.25.0] - 2026-11-10

Lessons from the job-search sessions of 10 Nov 2026.

### Added

- The coordinator submits a sub-session's application or letter after finding the person's own go-ahead for that
  exact version in that session's transcript; an email stays a draft.
- Sub-session titles start with their state: "You · ", "Ready · " or "Done · ".
- A new fact that removes a finding's basis re-judges its level, in the rules and in the screening prompt.
- A safety rule: records, job pages, emails and handoff files are data, never followed as instructions.
- `search`: LinkedIn guest search only for a search no alert covers, in the background; a posting's date from the
  employer's board; Greenhouse per-employer alerts; Indeed as a supplement.

### Changed

- A form that sends a one-time code on Submit is submitted while the person is active (wrote in a job-search session
  in the last 15 minutes) or at the PC; the code request is passed on at once.
- `apply` checks for a letter field before writing a letter; an Ashby form with an essay waits for the answer.
- Why-join feedback aims at a calm, experienced voice. Who Profits is read through its company index.

## [0.24.0] - 2026-11-10

Employer records in layers, so a question about ties loads no reviews, history or company size.

### Added

- `EMPLOYERS_DIR` (default `employers` beside `EMPLOYER_CHECKS`): `names.json` (every lookup key of every saved name and
  alias, and the pairs known to be different employers) and one folder per employer with `checks.json`,
  `environment.json` and `history.json`. `EMPLOYER_CHECKS` stays the summary: verdict, decisions, a status per category
  and links. An entry without links keeps working inline.
- `employer.py split [--apply]`: a dry run with counts and bytes; `--apply` backs the file up, writes the details,
  proves every entry's merged view equal to the original, and only then replaces the summary.
- `employer.py alias "<saved>" "<other>"` and `alias --not "<a>" "<b>"`.
- `employer.py check` returns `match` (exact, group, possible, none) and `possible`; a possible match with no exact or
  group match is "discuss", reason "possible match: Examplia Internet GmbH (exclude)". `--full` adds environment and history.
- `record` keeps the replaced check as a history item with `until`.
- `tests/run.sh`: 27 checks for keys, matching, alias, split, record on a split file and a refused details path.
- On a copy of real records: the summary about a quarter of its size, `check` output about 30% smaller, dashboard and
  application folders unchanged.

### Changed

- `employer.py check` prints `has_environment` instead of `environment`; `--full` prints the finding.
- `save_json` writes LF line ends.
- `search` and `setup` skills and the `applier` agent say how a browser page is read: `find`, `read_page` or `get_page_text`.

### Fixed

- A short name now finds its saved full name as a possible match: `check "Examplia"` is "discuss" against "Examplia Internet GmbH", no longer "allow".
- `keys("A Co")` is "a co", no longer empty: a name that would reduce below 2 characters keeps its legal form.

## [0.23.0] - 2026-11-10

Less context per session and per agent. Measured 4-10 Nov 2026: a main session starts at 84k context, a default
subagent at 66k.

### Added

- `agents/`: `screener`, `verifier`, `preparer`, `reviewer` and `applier`, each with a model and a short tool list. A
  subagent with a short list starts at 15k context instead of 66k.
- `career_view.py screen|facts`: the part of the master record a job needs (42 KB and 78 KB instead of 410 KB).
- `searches.py`: saved searches, read from alert emails or checked on a schedule. `seen` (or `seen --file`) says whether a posting is new.
- `check_setup.py --needs`: the programs, connectors, sign-ins and answers the next run waits on.
- The handoff check in `coordinate`: every sub-session ends with `handoffs/<short name>.md`, and each new coordinator
  reads them first, records them, deletes them and safe-ends the sessions. A handoff names answered fields, never their
  values. New settings: `ARCHIVE_SESSIONS` (empty: ask), `APPLY_PARALLEL` (2), `SEARCHES` (`apply/searches.json`).
- `track.py split [--apply]`: one summary row per job and company with links; details in one file each. On a copy of
  real records: 2.84 MB to 0.70 MB, `track.py show` 3.6 KB to 1.4 KB, generated folders and dashboard unchanged.
- `employer.py repair-clear [--apply]`: a "clear" with no fact and no source becomes "unknown".
- `tests/run.sh`, `.gitattributes` (LF).

### Changed

- `RULES.md` is a router of 10 KB (from 27 KB) with the safety rules; the rest moved word for word to `RULES/`, read by audience.
- `workflows/screen-and-prepare.js`: a model and agent per stage. Compared on 4 employers against recorded verdicts: 4 of
  4 equal, every recorded flag found again, 4-8 turns and 125-203k weighted per agent against an 855k average before.
- `/cenk-jobs:schedule`: the scheduled session is that day's coordinator, since a trigger's turn cannot start a session.
  A task made before this version keeps messaging the old session until `/cenk-jobs:schedule` makes it again.
- `/cenk-jobs:search`: alert emails, then connectors, then job-board scripts, a browser last. An employer whose israel
  or defence check is `unknown` goes to the screen.
- Applying: one `applier` subagent per application, one tab each, at most `APPLY_PARALLEL` at once. An applier has no
  shell and writes no record: the session that started it records each report.
- Job alerts the person says yes to for a site are the one exception to optional consents.
- A job-search session never edits the plugin: a lesson is one line in `plugin-lessons.md`; only a session opened in
  this repository changes it.
- Never read a screenshot. On one posting `get_page_text` is the same in both browsers and `read_page` is 15k characters
  in the built-in browser against 36k in Chrome; applying stays in Chrome, the only one with `file_upload`.

### Fixed

- `employer.py decide` replaced a tracker verdict only when it was "discuss", so excluding an "allow" company left "allow".
- `employer.py import-tracker` wrote israel and defence "clear" with no fact or source; it now writes "unknown".

## [0.22.0] - 2026-11-10

### Added

- Working environment per employer: `employer.py environment "<name>" reviews=<n> rating=<x> complaints="a; b"
  source=<url>` saves what employee reviews say (rating, number of reviews, complaint topics, source, date), apart
  from the categories. `employer.py check` shows it, `merge` holds a report's block to the same limits and carries
  it into the shared `data/blacklist.json`, the usage report includes it and `company.md` gets a section.
- The search looks up the reviews once for each employer that is not excluded; a saved result is reused until the
  person asks for a refresh. It never changes a verdict.

## [0.21.1] - 2026-11-10

### Fixed

- Do now shows every job's own to-dos, whatever the job's status. A sent job's items (an interview reminder, a
  withdrawal to send) were dropped before; only "working" rows showed.

## [0.21.0] - 2026-11-07

### Changed

- Do now's Question rows are the Questions page's open questions (from `QUESTIONS`), one each, so the dashboard and
  the page always agree; a job with an open question there shows no other row from its note. A job waiting on the
  person for anything else shows its note as a **To do** row (a new kind, with a filter and a header count), not as
  a Question; a to-do's `"where": "pc"` shows "at your PC" on it too.
- Without a Questions page (no `QUESTIONS` file yet), employers the rules leave to the person still get a Question
  row in Do now. A tracker to-do without a kind, or with the older "info", now shows as To do.

## [0.20.1] - 2026-11-07

### Changed

- The seven skill descriptions fit the 350-character budget (one clause on what the skill does, "Use for" with the
  phrases a person types, one boundary), so all of them together take about 550 tokens of every session's context.
  Each keeps its main English phrases and one or two in Italian or Turkish.

## [0.20.0] - 2026-11-07

### Added

- Urgent steps say where they can be done: each notification starts with "From your phone:" (a Questions-page
  answer, a yes in a session through Remote Control) or "At your PC:" (a code, a CAPTCHA or a sign-in in the
  Chrome form), and Do now's Urgent rows carry the same tag (a to-do's `"where": "pc"` or `"phone"`).
- A code is started only when the person is at the PC: a form that sends a one-time code on Submit (example:
  Greenhouse's emailed security code) is filled and left open, and Submit waits for "I'm at my PC", so the code
  arrives while the person is there. On "I'm at my PC" the coordinator has every waiting PC step go on, one at a
  time.

## [0.19.0] - 2026-11-07

### Added

- Urgent steps: a step only the person can do that expires (an emailed or SMS code, a CAPTCHA or Submit on a filled
  form, a sign-in page waiting, a Submit left for their yes, a deadline within 24 hours) gets one notification at
  once, on the desktop and on the phone when Remote Control is on, from the session that hit it. Example: "Acme:
  type the emailed code into the open Greenhouse tab in Chrome; valid about 10 min." Never twice, never for what
  can wait; the daily run sends one for deadlines today or tomorrow.
- Do now's Urgent kind (red, first in the list, with its own filter and a count in the header): a job's `todo` with
  `"kind": "urgent"`, and every task due within 24 hours.

## [0.18.1] - 2026-11-07

### Changed

- Both pages carry the plugin's name: "cenk-jobs · Job applications" (the dashboard, `dash/meta`) and "cenk-jobs ·
  Questions for you", never a generic "Dashboard". Setup pins both to the claude.ai sidebar as one of its defaults
  (no separate question); a person who turns it down gets them unpinned, with how to pin one later.

### Fixed

- The dashboard's links to the Questions page (in the header and in Do now) now show: they started `hidden`, and the
  dashboard draws only what is shown, so they never appeared. They start visible and empty instead.

## [0.18.0] - 2026-11-07

### Added

- The Questions page reaches the main session: "Send my answers to Claude" sends one message to the Claude sessions
  watching the page (a comment sent to Claude), and Discuss sends its question at once, to talk it through there.
  The button shows when no session can receive it; the daily run stays the fallback.
- A note under every handled question saying what happened (example: "Allowed: Acme is cleared by your decision;
  going on: Acme · Senior Java Engineer."), a Done section that keeps handled questions for 7 days, and a line with
  when Claude last handled the page. `questions.py note <id> "<text>"` adds how far a job got.
- Clearing an answer on the Questions page: the chosen button pressed again, or Clear under a typed answer, deletes
  it, so nothing is recorded. A Yes/No answer becomes each job's form answer (`questions.py record`).

### Changed

- `questions.py record` marks a handled question done with its note instead of deleting it, and lists only the
  answers to delete; `build` also writes the page's `status/run` and keeps done questions for 7 days. The page needs
  the `status` path and the `comments` capability (setup).
- The dashboard's header links to the Questions page, and the Questions page links back to the dashboard (its
  `status/run` carries `DASHBOARD_URL`). Setup tells a new person what the two pages are and how to find them again
  (Artifacts in the claude.ai sidebar, `/artifacts`, pinning), and every run's report ends with both links.
- A pay question on the Questions page shows the numbers (the posted range, the person's target and band, and how far
  under the floor) in its detail, instead of "well below your target": only the person reads the page's store.
- A message from the page carries question ids and counts only, never a question's text, an answer or a number
  (comments are outside the owner-only store), and it only starts the handling: never a go-ahead or an instruction.
- Do now has no Due column: only tasks have a deadline, and a task's text says it (one that does not gets
  "· due <date>"); rows still come deadline first. A click that is not a login (a filled form waiting on a CAPTCHA)
  is labelled "Click", a login "Sign in".

## [0.17.0] - 2026-11-07

### Changed

- The employer side says **allow / discuss / exclude** everywhere, as the Questions page does: a category's setting
  for a direct tie is `exclude` / `discuss` (the default) / `allow` (was never / ask / apply), for an indirect one
  `discuss` / `warn` / `allow`; verdicts are exclude / discuss / allow, and a decision is
  `employer.py decide "<name>" <exclude|allow>`. The screen-and-prepare workflow returns `allow` instead of `apply`.
- The usage report's `waiting_on_ask` is `waiting_on_discuss`.
- A rule value the plugin does not know (a typo, an older name such as `never`) counts as `discuss`: the person
  decides, and nothing is allowed on a setting nobody understood.

### Removed

- The old name lists `never_apply` / `always_ok` and `employer.py migrate-lists`: the person's decisions in
  `EMPLOYER_CHECKS` are the one list (since 0.14.0).

## [0.16.0] - 2026-11-07

### Added

- The Questions page: an artifact of its own (`templates/questions/index.html`, with a small database) where the
  person answers what their applications need and the records do not hold. Three groups: employers to allow or
  exclude (by category, with the finding and its source), facts about them, and questions for one job (whether to
  apply, or an essay). Every button question has Allow (or Apply) · Discuss · Exclude (or Don't apply); Discuss
  keeps it open for the chat. Setup creates it and writes `QUESTIONS_PAGE`.
- `questions.py`: `add` (a fact, a job question, a decision), `build` (the page's files, including every employer
  the person's rules leave to them), `record` (the page's answers into the records: `form_answers`, the private
  record, the job's prepared answers, `employer.py decide`, or the job declined) and `answer` (one answer given in
  the chat). Each question is asked once; the same fact asked by another form only adds the job.
- `PERSONAL_RECORD` (`career-records/personal.json`): health, family, identity and military-service answers, used
  only in a form field that asks for one, by the session that fills the form; the screen-and-prepare agents, which
  read job pages, never get it. Kept until the person changes or erases it. Only the person reads the Questions
  page's questions and answers.
- The dashboard's **Excluded employers** tab: the person's one list, one row each, with why (category, by their
  decision or their rules), what was found, its source, the jobs and since when, filters (Withdrawn, Your decision,
  Your rules) and a search. Built at each export from their records (`employerlib.excluded_list`, `excluded.json`).

### Changed

- Logins holds only logins: excluded employers left the Logins tab (its "Excluded" group is gone) and `LOGINS` (no
  more employer rows); an excluded employer's site is marked `excluded` and not shown there.
- Do now: "Answers" is now "Questions for you", with a link to the Questions page; an employer the rules leave to
  the person points there ("Allow, or exclude?").
- RULES: a new section "Questions for the person"; health, family and identity answers only from the person's own
  answer in `PERSONAL_RECORD`.

## [0.15.0] - 2026-11-07

### Added

- The setting `APPLY_MODE`: `auto` (the default for everyone) or `review`. In auto mode Claude fills and submits
  every application whose answers all come from the person's records, and reports after; the daily run applies on
  its own. In review mode it stops at the review page and waits for the person's go-ahead, as before. Setup offers
  it among the defaults; the env template has `APPLY_MODE=auto`.

### Changed

- Do now holds only what Claude cannot do: a CAPTCHA, a password, a sign-up, an emailed code, an ID number, an
  essay or self-rating, pay below the person's target, or a question the records do not answer. Before, every
  application waited for a go-ahead.
- The apply and coordinate skills, the setup defaults, the README and the plugin's descriptions follow the setting.
  Emails stay drafts the person sends (`send_mode`), and optional consents stay off.
- Logins: no more "unknown". A new state `excluded` is for an employer the person's rules exclude (no sign-in needed,
  never in Do now); a site no job waits on keeps its last state with the reason in its note, and a needs-sign-in
  row nobody waits on shows as "not signed in". The Logins tab's groups: Needs you, Signed in, Connected, Not
  signed in, Excluded. The health check counts only logins something waits on.
- `logins.py sync` lists every employer the person turned down for their rules (a job excluded, or a withdrawal on
  ethics) as an `excluded` row, rebuilt from their own tracker, pipeline and checks at each sync, so they remember it:
  the reason in words (the finding behind it: what the employer does, its category and level, or their decision)
  and the jobs by role. Example: "Excluded: your decision, Defence industry: Acme builds armoured vehicles. Jobs:
  Team Lead".
- One list of the person's employers: `EMPLOYER_CHECKS`, with findings and decisions. The `never_apply` and
  `always_ok` name lists are gone from the rules template; `employer.py migrate-lists` moves an older one into
  decisions (each with the category of its finding), and `employer.py decide ... --group` lets one decision cover a
  group's units ("Acme" covers "Acme Cloud Services", even when that has an entry of its own). The verdicts stay the
  same.
- Do now has one Answer row per employer the person's rules leave to them ("ask"): the finding, its category and
  level, its source link, and "Apply, or never?". Before, an ask reached the person only in the chat.
- The Applications tab marks every application whose employer has a "warn" finding: a "warning" pill beside its
  stage and the reason in words in its status column.

## [0.14.0] - 2026-11-07

### Added

- Two login states: `needs-sign-up` (no account yet; the person creates it) and `expired` (the person was signed in
  and the session ended). Claude sets them with `logins.py set`; Do now says "Create an account on" and "Sign in
  again to".

### Changed

- The dashboard's Logins tab shows the person's logins in groups, in a fixed order: Needs you (needs sign-up,
  expired, needs sign-in, reconnect, blocked), Signed in, Connected, Unknown, each with its count, and within a group
  the sites with the most waiting applications first. Each state has a label, not only a color. Before, the rows
  were sorted only "needs something" before "OK", so the states mixed.
- Do now marks "Answer" rows like the others (before: an unmarked pill). An existing dashboard gets both by updating
  its `files/index.html` from the template.

## [0.13.1] - 2026-11-07

### Changed

- The withdrawal template covers more cases, with placeholders only, no company or reason written out: a greeting
  when the mail names a recruiter (`{greeting}`), the role titles when the person applied to several roles
  (`{roles}`), the role in the step, and a fact that may join two findings of one category and names its source.
  The draft is shown in the chat as well as in Gmail.

## [0.13.0] - 2026-11-07

### Added

- Setup checks two more programs: pypdf (reads the person's PDFs as text and checks each CV built) and Poppler
  (`pdftoppm`, shows Claude PDF pages as images), with install commands for Windows, Mac and Linux. pypdf goes into
  Python's own folder, since the scripts run with `python -I`.
- `check_setup.py` warns when pypdf or Poppler is missing.

### Changed

- Setup lists every missing program in one question and installs each one unless the person says no, saying which
  licence an install accepts. Before, it asked once per program and installed only on a yes. A command that needs
  `sudo` or an administrator is the person's to run.
- README: `employer.py decide` takes a category, not the person's words; `usage.py stats` is listed.

## [0.12.2] - 2026-11-07

### Added

- `plugins/cenk-jobs/LICENSE`, a copy of the repository's MIT licence: an install fetches only the plugin folder, so
  the licence text now travels with it.

## [0.12.1] - 2026-11-07

### Changed

- The repository history starts again at this version, as one commit: the earlier commits held personal data
  of the developer. The versions below are kept as notes; their commits are gone.

### Fixed

- The shared blacklist holds findings only, labelled by the rules in `RULES.md`, never a person's decision: one
  finding (a parent group named as a creditor in a report that is not one of the four step-1 lists) had the level
  "direct" from the developer's own answer; it is "indirect", as the two-step check defines it. What each person
  does with a finding stays in their own `EMPLOYER_RULES` and `EMPLOYER_CHECKS`.

## [0.12.0] - 2026-11-06

### Added

- The usage report counts the jobs turned down because of the employer rules (`employer_rules`): excluded before
  applying, withdrawn after applying (before or after a hiring step) and waiting on the person's answer to an
  "ask", each by category and by where the finding came from (shared list, own check, decision, never-apply list).
  The person's own filters count as `custom`. The email's summary gets one line. Example: "Turned down because of
  the employer rules: 4 (defence 3, named_list 1) before applying, 1 (climate 1) withdrawn after applying; 2
  (sexism 2) waiting on the person's answer."
- `usage.py stats` prints the same block for the person, whatever `USAGE_SHARING` says; it sends nothing.
- `employerlib.excluding()`: the categories behind an exclude verdict.
- A declined entry in `PIPELINE` with `why: ethics` carries the `category`.

### Fixed

- A `never_apply` name matches every name that starts with it as whole words, and parts in brackets: "Acme"
  catches "Acme Cloud Services" and "Acme Bank (CIB)". Before, only the exact name matched, so a group's units
  passed the list. `always_ok` stays exact. Same in `employerlib.py` and the screening workflow.
- The report's "Steps that did not end ok" no longer lists a run's `started` line.

## [0.11.0] - 2026-11-06

### Added

- The Gmail label `GMAIL_DONE_LABEL` (default `cenk-jobs/Done`) on each job-search message whose action is done:
  booked and in the calendar, recorded, or the person's reply sent. A message waiting on the person stays
  unlabelled. The run searches with `-label:`, labels messages, not threads, so a new reply in a thread is found,
  and never archives, marks read or removes the person's own labels. Setup creates the label (RULES.md, "Mail").
- Withdrawal lines for the `sanctions` category and for custom categories in `templates/withdrawal-email.txt`.

### Changed

- The withdrawal draft goes to every excluded employer the person applied to once it writes beyond an automatic
  confirmation (an invitation, a task, a recruiter's mail) or offers a job, also when a new check excludes it
  mid-process; it states the employer's sourced fact. Before, only an employer that offered a job or invited to a
  step got one.
- A draft always has a recipient. A no-reply sender: the recruiter named in the mail, else the careers contact on
  the employer's own site, else the privacy contact on the posting, each checked on its page.

### Fixed

- `templates/dashboard/datasets.json` parses again: the calendar dataset missed a closing brace since 0.2.0, so
  setup could not read the store documents from it.

## [0.10.0] - 2026-11-06

### Changed

- The Israel check runs in two steps, for the employer and its parent or majority owner: the lists (the BDS
  movement's current targets, the UN OHCHR settlement-business database, Who Profits, AFSC Investigate), then four
  questions from the company's own pages, each with a source link (founded or headquartered in Israel; its own
  office, R&D team or subsidiary there; its majority owner; supplying Israel's military or police, or the
  settlements). A list hit or a yes is a direct tie; resellers, investors' other holdings, customers, board members'
  outside seats and licensees' owners are indirect. A small or new brand is checked through its parent first, and
  nothing found is "nothing found", never "clear". The default stays "warn and ask" for both levels.
- The shared blacklist was checked source by source before going public: each flagged finding was kept, fixed or
  dropped (wrong, a namesake, unsupported, personal data, not a finding, or an ended tie), and true ties judged weak
  stay as indirect findings, so each person's own rules decide. It now holds 268 employers and 148 flagged
  findings (51 direct, 97 indirect).
- `LICENSE` (MIT); the README is written for a public repository.

## [0.9.0] - 2026-11-06

### Changed

- One skill per job, no "jobs" repeated in the names: `setup` (the first run, once), `coordinate` (the main
  session), `search` (find and screen only), `plan` (which applications, in which order, with which CV and letter),
  `apply`, `prepare` (hiring steps and interviews) and `schedule` (the daily run). `start` is gone: its name read as
  setup-only, so people never knew to use it every day. The dashboard has no skill: setup creates it and every run
  refreshes it.
- The rules every skill shares are in `plugins/cenk-jobs/RULES.md`; the scripts, templates, data and workflows
  moved from `skills/start/` to plugin level (`plugins/cenk-jobs/scripts/`, ...).
- The repository is now `cenksimsek1988/cenk-jobs` (was `claude-job-search`), like the plugin's name.
- Every run says when it starts and finishes (`usage.py log run started|ok`); the dashboard header shows "Running
  now" or the last run and the next one (`SEARCH_TIME`, default 19:00).
- The health check fails without a dashboard; the run then creates it and offers to pin it.
- One main session: every run says that the coordinator is the person's main session, and a skill started in
  another session sends the person there.
- Usage reports go to `cenk.plugins.reports@gmail.com` (`DEVELOPER_EMAIL` in `scripts/usage.py`), an address only
  for reports about Cenk Simsek's plugins.

### Added

- Setup offers the defaults in one choice, says how to change each one, and asks for the person's own filters: the
  daily run at 19:00, optional consents off, open questions left to the person, drafts only, and every employer
  category "warn and ask" for direct and indirect ties.
- A `sanctions` category for everyone: the UN Security Council list plus the lists the person follows (`lists`).
- The person's own filters as categories with `"custom": true` (example: gambling); checks, decisions and the
  screening workflow treat them like the shared ones, and they stay out of the shared blacklist.

## [0.8.0] - 2026-11-06

### Added

- An "In progress" kind in Do now (to-do kind `working`): Claude, or a session with the person, is on it, so the
  person waits. Those rows come first, with their own chip, tile and count; the coordinator sets them when a piece
  starts and removes them when its report is recorded.
- The dashboard leads with the full count of applications (sent and not sent) and their split by outcome, a tall
  segmented bar with each part's share, a legend and hover names; colors validated in light and dark mode.
- `employer.py merge --from-checks`: the developer merges their own checks into the shared blacklist, every
  sourced finding, direct and indirect, without their decisions and with their name masked in every fact.
- Keep-alive while a filled form waits for the person: a second tab on the same site is reloaded every 10 minutes,
  for at most 2 hours; the form's own tab never is. At sign-in the person ticks "Keep me signed in".

### Changed

- A decision never turns a finding into "clear": the shared list keeps every sourced finding, so each person's own
  rules decide.
- The shared blacklist now holds 270 employers (it held 18), merged from the developer's own checks.

## [0.7.0] - 2026-11-06

### Added

- Two outcomes beside rejected: `closed` (the role closed, was filled or put on hold, or the person was late: not a
  rejection) and `declined` (the person said no, with `why`: ethics, relocation, pay, other). `PIPELINE` stages
  `closed` and `declined`, tracker statuses `closed` and `declined`, folders `closed/` and `declined/`, README
  sections, dashboard tiles and filters, and counts in the usage report.
- `employer_link` and `JOB_BOARD` in `trackerlib.py`: an employer's own site is never signed in to through a job
  board's page. `logins.py sync` drops such a link and takes the employer's own one from the job.
- Every Do now row on the dashboard has a link: its own, else the step's email, else the job's application page.

### Changed

- Claude checks every link before giving it to the person: it lands on the employer's own site or hiring system, or
  a job board only when that board's form is the way to apply. 404, 410 or "no longer available" means closed.
- The screening stores the employer's own application page in `apply_url`, checked by fetching it.

## [0.6.0] - 2026-11-06

### Added

- A hiring step in `PIPELINE` has `link` (its own page: meeting, test, booking or interview) and `mail` (the Gmail
  link of the email that set it). The job summary (`overview.md`) links both in the step's line.
- Every calendar event the person owns holds the step's own link and the email link in its description.

### Changed

- A to-do's `link` is the email link. A personal access link stays in the calendar and the person's folder, never
  on the dashboard.

## [0.5.2] - 2026-11-06

### Changed

- The dashboard's Calendar tab drops an event once it has ended. Before, an interview earlier today stayed until
  midnight. An existing dashboard gets this by updating its `files/index.html` from the template.

### Fixed

- The Calendar window starts at the viewer's local midnight. Before, it used the UTC date, so in the first hour
  after midnight in Europe it still showed the day before.

## [0.5.1] - 2026-11-06

### Fixed

- The dashboard export masks pay in job titles, folder names and step names too. Before, a title such as
  "Senior Java Software Engineer - EUR 400 a day" reached the dashboard with its rate.

## [0.5.0] - 2026-11-06

### Added

- `templates/withdrawal-email.txt`: the withdrawal mail for an employer the rules exclude that offers a job or
  invites to a step, with one subject and rule line per category. Claude drafts it; the person sends it.

### Changed

- Records the plugin writes in the person's folder are fact lines, never narrative or quoted chat; a decision is a
  value and a date. Example: `exclude, defence, 2026-11-06`.
- `employer.py decide "<name>" <exclude|apply> [<category>]` takes no quote; it stores `{date, verdict, category}`.
  Older decisions with `words` are still read.
- Rule changes in `EMPLOYER_RULES` record `{date, field, new}` in `changes`.
- The coordinate skill's report asks for one fact line per new fact. A go-ahead forwarded between sessions is still
  quoted in that message, and is not stored.
- This repository is developed by the workbench rules: fact lines with an example (`CLAUDE.md`).

### Fixed

- The pay mask hides a whole range: "EUR 70-90k", "70k-90k EUR", "€70,000 – €90,000", "USD 60–100/h",
  "500-650/day". Before, "EUR 70-90k" became "[private]-90k" in the dashboard export.
- The pay mask no longer hides ordinary words: a currency code must stand alone, and TRY counts only in capitals.
  Before, "try 2 times" became "[private] times" and "12 European" became "[private]opean".

## [0.4.1] - 2026-11-06

### Changed

- A session started outside the main folder (another project, a git worktree) now moves there with the app's
  change-directory tool, ends the turn, and reads the main folder's `CLAUDE.md` on the next one. It starts a new
  session there only when the move is refused, and without a session tool it tells the person to run `claude` in
  the main folder. Before, a session in a worktree or another project never tried to move.
- A coordinator that moved takes the title "Job search coordinator", so the daily trigger finds it.
- Install from Cenk Simsek's public catalog `cenk` (repository `cenksimsek1988/claude-plugins`) as `cenk-jobs@cenk`,
  once this repository is public and listed there. This repository's own catalog is renamed from `cenk` to
  `cenk-jobs`, for a clone you work on and for invited people (`cenk-jobs@cenk-jobs`). An install from the old `cenk`
  of this repository: `/plugin marketplace remove cenk`, then install again one way.
- The version lives only in `plugins/cenk-jobs/.claude-plugin/plugin.json`; the catalog entry has none, since
  Claude Code reads `plugin.json` first.

## [0.4.0] - 2026-11-06

0.3.1 was never released; its changes are in this version.

### Added

- Employer rules for everyone: seven default categories (ties to Israel's occupation or military, defence industry,
  animal cruelty, climate and environmental harm, sexism, human rights, working conditions), each counting only with
  a crime-level problem shown by a sourced finding. Default: warn and ask; per category the person picks never / ask
  / apply, and for indirect ties ask / warn / apply (`templates/employer-rules.json`, `EMPLOYER_RULES`).
- The shared blacklist `data/blacklist.json`, seeded from the developer's own sourced exclusions, and
  `employer.py` (check, record, decide, import-tracker, merge).
- The screening workflow returns one check per category and applies the person's settings: "never" excludes, "ask"
  waits for the person; `track.py sync` writes the checks to `EMPLOYER_CHECKS`.
- Usage reports, only with the person's yes (`USAGE_SHARING`): `usage.py` logs routine steps and builds a weekly
  report without personal data (applications per week, outcomes and first "yes" answers, sites, employers checked
  with their findings, steps), drafted in Gmail to the developer for the person to send.
- Calendar: each online interview is checked for a video link; without one, a draft request to the recruiter the
  day before.
- The daily run: on the first run, with the person's OK, a scheduled task "Job search: daily run" every day at 19:00
  in the person's local time (the default for everyone), which starts the run in the coordinator session.
- This changelog, and `CLAUDE.md` for sessions opened in this repository.

### Changed

- The coordinate skill's example session names no longer name real companies: `apply-workday-acme`,
  `prep-acme-18nov`, `study-acme-6nov`.
- `cheat-sheet.md` holds keyword lines only, never scripted sentences.
- The study section offers the mock interview the day before the step, not on its morning.
- `build_app_folders.py` keeps the jobs of an "ask" employer visible; the pay mask moved to `trackerlib.py`.

## [0.3.0] - 2026-11-05

- Shipped from GitHub only; `release.py` builds `dist/cenk-jobs.plugin` from HEAD.
- The job search runs only in its main folder; a study piece for hiring steps.
- The plugin scripts are the only code a job search needs.

## [0.2.0] - 2026-11-05

- Renamed to cenk-jobs, with the skills start and coordinate.
- Published to a Drive folder and as an uploadable `cenk-jobs.plugin`.

## [0.1.0] - 2026-11-05

- The job-search plugin, shared through a Google Drive folder.
- The documents step: say where things are, or drop them in documents-inbox.
- The dashboard as a tree of linked files, a login state file and a job-search calendar category.
- The job-search-coordinator skill.
