# The master record from schema 1 to 2

Read by the session that migrates the master record with the person. `career_view.py migrate` does it; nothing
else sets `meta.schema`. Every line it prints is counts, key names and paths, never a value of the record.

## The dry run, on a copy first

- A copy at a short path: the record file alone, its `career-migrate.json` beside it when there is one, and an
  env of path keys only (`CLAUDE.md`, "Checks"). Example: `C:/t/mg/career-records/career.json` and
  `C:/t/mg/job-search.env` with `MASTER_RECORD=career-records/career.json` and `TRACKER=apply/targets.json`.
- The copy also holds the person's `career-parts.json` and `answer-keys.json` when they have them: the "leave the
  parts" lines and the vocabulary count read them. Example: `C:/t/mg/career-records/career-parts.json`.
- `python -I career_view.py migrate --env <copy>/job-search.env` writes nothing, anywhere. Example line: `answers:
  would move 35 keys to answers, 4 to long, 9 with typed words to the log`.
- `not taken:` names the top-level keys no step takes, largest first, with their sizes. Example: `not taken:
  cv_revision_history 78,000 characters, conversion_notes 20,000`.
- `facts: the lines of <holder> leave the parts <parts>`: those parts show no facts at schema 2. Example: `facts:
  the lines of profile.facts leave the parts fit, form: their set at schema 2 shows no facts`.
- `schema 2: <n> places ... would not pass`: `--apply` refuses until each is fixed with the person. Example: a
  form answer whose `source` is no text.
- `--apply would be refused: <place>: not the shape of schema 2`: a key the record holds already that no reader at
  schema 2 takes; settle it with the person first. Example: `answers.why_acme`, a plain text.
- The last line is `career_view.py check` as it would read after. Example: `check: 0 values over 80 characters, ...`.
- The copy is deleted after. Example: `rm -rf C:/t/mg`.

## What the person's career-migrate.json may name

- It sits beside the master record; its lists are added after `templates/career-migrate.json`'s. Example:
  `{"version": 1, "log": ["conversion_notes"], "archive": ["cv_revision_history"], "fact_holders": ["notes"],
  "log_key_patterns": ["_words$"]}`.
- `log`: top-level keys to `career-log.jsonl`, one line a list item, `{at, migration, path, value}`. Example:
  `learnings[3]`.
- A decision stays when its scope is employer: case and blanks apart, and `employers` counts too (staying is the
  safe side). Example: `" Employers "` stays.
- A learning stays when it has `career_view.py learn`'s shape, `{date, source, fact}` (0.95.0); an older one is
  logged. Example: `"learned Kafka"`, a plain text, goes to the log.
- `archive`: top-level keys to `archive/<key>.json`; an existing file is never overwritten; no device name of
  Windows. Example: `archive/open_questions-2.json`; `con` is refused.
- `fact_holders`: top-level keys or dotted paths of lists whose fact lines go to `facts`. Example: `profile.facts`.
- `log_key_patterns`: regular expressions of at most 100 characters on key names, at any depth but never inside
  `meta`, `answers`, `form_answers` or `facts`; one that meets a field name of schema 2 is refused. Example:
  `_words$`; `date` is refused.
- Never named: `meta`, `answers`, `form_answers`, `facts`; their own steps move them. A key the person does not
  name stays in the record.
- A file that cannot be used is one line and exit 1. Example: `career-migrate.json: log is not a list of texts`.

## The migration

- On the real record, with the person's yes: `python -I career_view.py migrate --apply`. Example: `migrated:
  career-records/career.json is at schema 2, steps answers, log, archive, facts, bullet-ids`.
- `--steps <a,b>` runs some steps only, in the fixed order. Example: `--steps answers`, then the rest.
- The backup comes first, beside the record: `<record>.before-migrate-<stamp>.json`, a byte copy. Example:
  `career.json.before-migrate-20261130-091500.json`.
- A run cut short leaves `career-migrate.pending.json`; `--apply` again finishes it, each log line and archive
  file once. Example: `the migration 2026-11-30T09:15:00 was cut short: it is finished now`.
- A resume with other migration lists stops: put the lists back, or delete the marker to start anew. Example:
  `was cut short with other migration lists than career-migrate.json holds now`.
- A marker of another record state stops the run: the record changed after a try was cut short. Example: `a
  migration (...) is pending for the record as it was then`.
- The person decides between: keep the record as it is now (delete the marker; that try's archive files and log
  lines stay, a new run writes its own), or go back to that try's backup (copy it over the record; the changes made
  since are lost), then run migrate again.
- A second `--apply` changes no file. Example: `nothing to do: career-records/career.json is at schema 2`.

## Going back

- Copy the backup over the record. Example: `cp career.json.before-migrate-20261130-091500.json career.json`.
- That also drops every change made to the record since the migration: go back at once or not at all.
- The files in `archive/` and the lines in `career-log.jsonl` stay; nothing reads them back, so they do no harm.

## What follows with the person, each change shown

- Tags of each bullet (skills, domain, scope, years). Example: `acme-1`: `leadership`, `hiring`.
- A sentence into value and unit. Example: `about a month` -> `{"value": 1, "unit": "month"}`.
- An answer key outside the vocabulary to a vocabulary key or a key of their own. Example: `notice` ->
  `notice_period`.
- The pay rule into `preferences.pay`. Example: `{"target": {"amount": 75000, "currency": "EUR", "per": "year"}}`.
- Employer rules into the category notes of `EMPLOYER_RULES`. Example: a rule about defence employers.
- A form answer left in `form_answers` (no text, an empty one, a date not YYYY-MM-DD, a key `answers` holds,
  spaces around a long one). Example: a date `5 Nov`.
