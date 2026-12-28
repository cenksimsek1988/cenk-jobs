# Changelog

All notable changes to the cenk-jobs plugin. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Every change gets an entry here and a new version in
`plugins/cenk-jobs/.claude-plugin/plugin.json` (the catalog entries carry none): a GitHub install updates only when
the version changes.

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
