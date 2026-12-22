# jobs.json version 2: read when a status lookup, one job's record or the records' move is the work

Read by the coordinator when the person asks to move the records to version 2, and by any session that reads the
records folder's files itself (a status lookup, one application's history). Version 2 (0.120.0) keeps what version 1
holds, file for file smaller: nothing is lost, nothing is held twice, and nothing is read that the lookup does not
need. The scripts hold version 1's data in memory as before: only the files differ (`scripts/layoutv2.py`).

## The files (the records folder: the folder of jobs.json)

- `jobs.json`: the index. A row a live job with only what a status lookup reads: `employer`, `company`, `title`,
  `status`, `waits_on`, `applied`, `acknowledged`, `grade`, `reason`, `repeat_of`, `process_of`, `process`, `todo`,
  `reopened`, `unread`, `unreviewed`, `prep_hash`, and `detail_hash`. Its `employers` part: the decision (`verdict`,
  `verdict_found`, `screened`) of an employer with a live job, nothing else; `employers_hash`; `processes` and
  `one_verdict` as before. Example: `"J7": {"employer": "Acme", "title": "Backend Engineer", "status":
  "submitted", "applied": "2026-12-01", "process": {"stage": "no-answer"}, "detail_hash": "3f2a9c01b7de"}`.
- `jobs/<id>.json`: one application's own record, every row key the index lacks (history, needs, note, links,
  location, CV, letter, platform, found, folder, ...): `{"version": 2, "id": "J7", "row": {...}}`. A job with no
  such key has none.
- `employers.json`: every employer the search met, in the employers part's order, with its research (checks,
  hits, not_counted, ties, override, origin, ...); an employer with nothing left is `{}`. Read only where a
  script reads an employer's research.
- `prep/<id>.json` and `archive/`: as in version 1. A month line holds the job's whole row, so an archived job
  has no `jobs/<id>.json`: the write that archives it removes the file.

## Held once

- A row's note that is also the note of one of its history rows is held there: the row stores that row's place.
  Example: `"note": 2` in `jobs/J7.json` reads as `history[2].note`.
- An employer's research is in `employers.json` only; the index holds its decision only. A decision of an employer
  with no live job is in `employers.json`.
- Each side file's hash is in the index (`detail_hash`, `employers_hash`), so jobs.json's fingerprint covers every
  file: a write that finds any of them changed since its read is STALE, as before.

## Not yet held once (the person's decision)

- An employer's verdict can be in both `EMPLOYER_CHECKS` and jobs.json's employers part: `employer.py one-verdict`
  joins them, the records' word, and lists the ones it leaves for the person (override, differ).
- A stored `apply_url` equal to `url`, and `company` equal to `employer`: kept, since a key left out cannot be told
  from one never set.

## The employer checks' one home (0.121.0)

- `EMPLOYER_CHECKS` holds the checks (dated, with history); a `track.py sync` with it set writes none into jobs.json.
  An older sync left them in both: `employer.py checks-home` moves the ones the records lack (or hold only as
  unknown where jobs.json has a result), keeps the records' dated check where the two differ, then drops every
  company's checks from jobs.json. A dry run first, then `--apply` on the person's word; run it before
  `normalize_records.py apply`, so `employers.json` is born without them.

## The data map

- `data-map.json` at the plugin root declares these files and the keys each holds (cenk-base's data design):
  `records.py datamap` checks the records folder against it, counts only. A change of what a file holds changes
  the map in the same commit.

## Reading and writing

- Every script reads and writes through `recordlib` (kind `jobs`) and `newlayout.read_jobs`: version 2's files
  are read as version 1's data; a write writes the side files whose bytes change, then jobs.json, then removes the
  `jobs/<id>.json` of a job no longer in it. Each side file is a tmp plus a replace, under jobs.json's lock.
- A status lookup by hand reads `jobs.json` alone; one job's whole record is `jobs/<id>.json` and, when its row
  has a `prep_hash`, `prep/<id>.json`. Never write these files by hand: `track.py` and `records.py` do.
- A side file whose bytes do not give its hash (a write cut short, or a hand edit) still reads: `records.py check`
  names it (`layout: jobs/J7.json: its bytes do not give its row's detail_hash ...`) and the next write of jobs.json
  takes it as it is. A side file the index names that is gone ends every read in one line.

## Moving the records

- `python -I normalize_records.py plan --env <env>`: a dry run that builds version 2 in a temp folder, reads it
  back and compares it with jobs.json, every part in order; prints the sizes. `--jobs <copy> --out <folder>`
  builds from any copy into a folder of its own, for a look.
- `python -I normalize_records.py apply --env <env>`: on the person's own word in this session, never in a scheduled
  run, never while another session writes. It keeps version 1 as `jobs.v1.json` beside jobs.json.
- `normalize_records.py done`: removes `jobs.v1.json` once the person says the new files work.
  `normalize_records.py back`: version 1 again, with every write since `apply`.
- A version 1 folder needs nothing: every script reads and writes it as before.
