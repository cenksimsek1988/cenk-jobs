# Changelog

All notable changes to the cenk-jobs plugin. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Every change gets an entry here and a new version in
`plugins/cenk-jobs/.claude-plugin/plugin.json` (the catalog entries carry none): a GitHub install updates only when
the version changes.

## [0.137.0] - 2026-12-31

A letter said that the person had only reviewed work which their record says they had done.

### Fixed
- The letter and its review read one part of the career record, and its first line called that part the whole record. Now
  they also get what was learned of each skill a gap names (`career.about`), and the line no longer says so.
- A draft for a form that asks how the text was made never says that the person wrote, checked or approved it.
- A letter names no other application of the person's.

## [0.136.0] - 2026-12-30

Without the person's computer nobody read the boards of which the web reader has only an old copy: 45 of them, most for
over two weeks.

### Added
- The session's own browser reads such boards as they are today, ten a run, the longest unread first: `read_pages.py`
  writes them to `live.tsv`, and `prompts/read-live.md` says how to read one. Greenhouse and Ashby only: Lever refuses
  such a browser, so its boards still wait for the computer. A run without a browser goes on as before.

### Fixed
- "Home based" and "home office" in a place count as remote. "Home based - Worldwide" had been left out as a place of
  its own.

## [0.135.1] - 2026-12-30

The plugin on a claude.ai account, where a session starts in an empty folder with a browser of its own.

### Fixed
- The screenshot guard also sees the cloud browser (`browser_take_screenshot`): a look at a whole page is refused, a
  picture of one element or region and one saved for the person are not. While a run of `cloud/start.sh` is open on the
  machine (6 hours at most), the session counts as a job search wherever it started; before, no folder told the guard
  so.
- `cloud/start.sh` tries a cenk-base that `CENK_BASE` names before it uses it, as it does with `stable`. The account's
  cenk-base sets it in every session, so the check was skipped there.

## [0.135.0] - 2026-12-29

What the first full run of 0.132.0 showed.

### Added
- `screen.py start --prepare <id>` takes any job of the records the person asks for: one only just added, or one a check
  had left out. Only a hard gap or an excluded employer still ends it (`asked_for` in its record).
- `employer.py own ... excluded=yes`, and the same answer from the second check: the person's own notes on a category can
  exclude an employer whose level alone would only be discussed.

### Changed
- A posted pay in another currency is compared with the pay rule at a rough rate: far under it (25%) ends the job. TRY is
  not compared. Where a place has no figure of its own, the lowest one of the pay table counts.
- Without network the Greenhouse boards are read without their ads' texts: 34 of 41 had come back cut.
- Remote Rocketship's technology filter is asked only on the page of that title, the one place the site heeds it: the
  same pages were read twice.

### Fixed
- An ad whose text breaks off before its requirements is read again in the next run, not graded on what is there.
- A form that asks for "your rate" with no period gets an hour's; a figure whose form names neither currency nor period
  is written with both.

## [0.134.0] - 2026-12-29

The pages in another language. No record changes. Both pages count as changed once after this update, because their
HTML did: the next refresh publishes them again.

### Added
- `PAGE_LANGUAGE`: the dashboard, the Questions page and the cheat sheet in English (`en`, the default) or Turkish
  (`tr`). The records' own texts (questions, to-dos, notes, facts) stay in English on them.
- `templates/texts/en.json` and `tr.json` hold every text of the pages. A further language is one more file.

### Changed
- The scripts give the pages codes and values (`rejected`, a day), and the page finds the words.
- Days, percents, plurals and "in 11 days" are written by the browser for the page's language. In English that changes
  "Sep" to "Sept", "22–28 Dec" to "22 – 28 Dec" (with both years over New Year), and "Fri 8 Jan 2027" to
  "Fri, 8 Jan 2027". Days inside a sentence read "Mon 9 Nov" in place of 2026-11-09: a status, the last run, the end of
  a sign-in's posting, an earlier answer, the cheat sheet's top line.
- The Questions page writes its times the same way whatever language the browser is in.

### Fixed
- A sign-in's posting on the Questions page says "ends today" by the reader's day, not by the day the page was made.

## [0.133.0] - 2026-12-29

### Changed
- The rules every cenk plugin shares are read from cenk-base (`rules/common.md`, 0.8.0) and no longer repeated in
  `RULES.md`, which keeps what a job search needs. An older cenk-base: `/plugin update cenk-base@cenk`.
- A cloud run takes cenk-base's newest version that this plugin's tests passed with (its branch `stable`), tries it on a
  made-up profile first (`cloud/base_fits.py`), and falls back to the last commit known to fit. Until now one commit was
  fixed by hand, so a change in cenk-base never reached a run.

## [0.132.0] - 2026-12-29

The refactor: the same daily run on a much smaller plugin. **The records change shape**: `apply/jobs.json` and
`apply/ended.json` in version 3. An older plugin refuses them, and this one refuses version 2.

### Added
- Story cards: one experience a file, with references to what proves it (`career.py stories`). A letter draws on the
  ones its ad names; a card with `use: interview` stays out of letters.
- `INTERVIEW_TRANSCRIPT`: whether the optional permission to transcribe an interview is answered yes.
- `docs/architecture.md`, `docs/decisions.md`, `CONTRIBUTING.md` and a pull request template.
- `track.py add` makes the job's id itself and refuses a link that is there already.

### Changed
- One file for the open jobs and one for the ended ones; a command writes all of a change or none of it.
- The search is one command (`collect.py`) with an ordered list of named filters, and the screening one
  (`screen.py start`, then `next`): Python plans the tasks, agents answer them, Python decides.
- An employer's verdict is worked out from the findings and the person's rules at each reading, never stored.
- Settings come from one table (`settings.py show`).
- Nine short skills and one rules file, in place of the coordinator and its standing sessions.
- The employer rules in `templates/` are a neutral example; each person's own are in their folder.

### Fixed
- Pay figures no longer reach the review's prompt or the problem log.
- A question about health or disability is never answered from the records, also when the form offers a list.
- An employer whose check failed waits for the next run instead of going on unchecked.
- A renamed job is still seen as the offer it was posted as, so nobody applies twice.
- A run on another machine saves the person's profile too.
- A `CHROME` that is not there is said, in place of another Chrome being used.

## [0.131.0] - 2026-12-29

The first half of the refactor: what goes. No record changes, and nothing the daily run uses is lost.

### Added
- New tests on a made-up person's records, in half a minute, on GitHub too (Ubuntu and Windows).
- `runlog.py`: the log of the runs (`log`, `last-run`, `run-due`), before in `usage.py` and `variants.py`.

### Changed
- The cheap employer check always runs before the fit check.
- The vector gate judges titles only.

### Removed
- The old tests (75 minutes), the desktop bundle's builder, and the one-time moves to the new records.
- The script score and its gate, the reply clues, the search tuning, model variants, token and cost reports, the status
  line, the weekly usage report, the list of open tabs, and the update of a shared employer list.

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

Earlier versions: [docs/history/CHANGELOG-0.x.md](docs/history/CHANGELOG-0.x.md).
