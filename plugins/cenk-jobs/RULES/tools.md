# cenk-jobs rules: tools

A part of `RULES.md`. Read when you need a script's name. One line per script; `<script> --help <command>` prints
that command's lines and `<script> --help` every command; a wrong call prints only its usage line. Run one as
RULES.md, "Where things are", says. Example: `python -I "<plugin>/scripts/track.py" show J7 --env "<main
folder>/job-search.env"`.

## Records

- `track.py`: the tracker: add (`--file` for a search file's jobs), set (`--file` for many), end (an ended job's
  reason code beside its note: `end <id> <reason> [<detail>] ["<note>"]`; example: `end J8 repost J7`), wait,
  todo (add, done, list, met; 0.115.0: `add ... closes=<on>[@employer]`, what takes it out, RULES/run.md
  "Dashboard"; `todo <id> met step|answer|status`: a move another script wrote, its met to-dos out; export's
  check lines "to-do met, still open" and "to-do at a moved employer"), show (the summary row; `--full`), get
  (`get <id> status,pipeline`: one line), queue (the fits not sent yet in the apply order's rounds), brief (`--out
  <dir>`: an applier's brief as a file), list (`--open`, `--count`, `--employer`), summary, replies, sync
  (a screening run's journal; then a script check of the prepared answers, reported only: the keyed answers
  against the record, a pledge, a select's options, the guarded items, the salary. It changes no job. Example:
  `J7: form_answers.notice_period differs from the record`), which also logs the run's funnel row once a journal
  and prints the counts per grade and these journals' jobs only (`--all`: every pending job; `--no-funnel`: no row),
  split (summary rows and detail files), reopen, regrade (the fits waiting to be
  sent, graded again under today's fit rules; a row the person is working on is held),
  role (the role the person is really in, as the title; the posting's fit into history);
  `PIPELINE`: step (add, done, cancel, not-held, answered, set), outcome. 0.88.0: `step <id> not-held <n>` (a past
  step that never took place; the newest of done, cancelled, not held stands), `answered <n> link|form|portal|mail`,
  `add ... proposed=yes` with no date, `event=<id>`, `set <n> <key>=` (empty: the key out),
  `result=passed|failed|waiting` (0.104.0: RULES/hiring-steps.md); a first step at an employer with no full check
  prints it and adds Claude's to-do "full employer check before the step". From
  0.68.0: queue --plan (the batch's pending jobs become to-apply), sent (`sent <id> cv=<variant> letter=<path|none>
  "<what was sent>"`: set submitted's row), signed-in (`signed-in "<site>"`: the login row signed-in, its waiting
  jobs back to the status they waited from, their to-dos naming the site gone).
  Caps in characters: note 120, to-do 120, wait 80, step name 60, outcome reason 120; questions.py's question 200,
  sessions.py's waits 80, logins.py's note 120, feedback.py's not_fit 120. A plan over its cap or with a key it does
  not take is refused, nothing written. Example: `the note is 163 characters, the cap is 120: shorten it`. An event
  (sent, set submitted or an ending, end, outcome, signed-in) is written with its text cut; on sent and set it also
  leaves out, and names, a key or a key's value it cannot take, and end takes a detail over 60 as its note.
  outcome still refuses a key it does not take.
- `records.py`: show (a job's context in at most 8 lines), q (waiting, steps, outcomes, employer, logins, stale),
  check (the records' faults by id: shape, sent, waits, links, dupes, steps, employer): each writes nothing; state
  (the coordinator's hand-off from the records; `--write` saves it in `handoffs/`); apply (a file of writes, one
  action a line, each run by its own command: a session's several writes, or a hand-off's lines,
  `references/handoff.md`; `--check`: only the lines' shape; `--session`: the coordinator's lock); prep `<id>` keep
  (0.84.0: a job's prep file taken as it is after a write cut short, its row's prep_hash set to the file's; the cut
  command's row change is given up: the person's call, never a run's; a file in another text, a BOM or CRLF, is
  written in the plugin's own first, its content unchanged, so `records.py archive` can move the job).
- `recordlib.py` (a library): every write of the seven record files: STALE refusal, the changed rows checked,
  `changes.jsonl`.
- `questions.py`: the Questions page: add, list, note, answer (`--file`), build (`--check`), record (only the
  lists that hold something; none: `no answers`). A question answered before and asked again is open again and keeps
  that answer and its date in `earlier`; the page shows `answered before: <answer>, <date>` under it. An answer
  ends the wait its question put on a job (`track.py wait <id> needs-person "<what>" question=<id>`), in the same
  save: to-do out, the job back, `go on with: J7` (0.88.0); a sent job stays submitted.
- `questions.py` at schema 2: `add fact` takes an answer key of `templates/answer-keys.json` or the person's
  `answer-keys.json` (`--new-key` adds one); `answer` writes `answers.<key>`, `typed=` to `career-log.jsonl`.
  Example: `questions.py add fact "Shift work?" key=shift_work --new-key`.
- `logins.py`: login state: set, seen (the connectors that answered, in one write), sync, show (`--open`: the rows
  that need the person), remove (a wrong row; refused while a job waits on it), daily (the site rows to open in
  today's sign-in check: `<id> | <link>`), daily-done (`<id>=in|out|blocked ...`, in one write).
- `sessions.py`: the open sessions and the order to answer them: add (after a start), drop (after an archive),
  sync (the app's list as JSON or as lines, a line's fifth field the last activity; `-`: lines from stdin;
  `--partial`: a list of some sessions), stale-handoffs (the sessions to ask for a hand-off; a row with no name
  is named with its `add` line), set, order, show, lock, unlock.
- `employer.py`: employer checks: check (`--full`; `--file <search.json> --brief`: a line for each exclude,
  possible match or due recheck, then the counts, and with `--record` the excluded employers' jobs recorded
  excluded. Example: `checked 25: 1 exclude, 1 possible, 2 recheck, 9 never checked`), own, record, environment,
  decide, alias (`--not`), rules, recheck-running, shared-update (`--apply`), outgoing (`--since`), limit (the
  employer's stated application limit), split, repair-clear, import-tracker, merge, one-verdict (`--apply`: the
  person's one-time step, `references/migrate.md`; example: `merged 9; left 3 (listed above)`).
  - `repair-clear`: run it once on records `import-tracker` filled before it stopped writing a bare "clear": an israel
    or defence "clear" with no fact and no source becomes "unknown" (`--apply` writes). Example: `2 employers;
    defence: 2`.
  - `import-tracker`: run it once when the person brings an older `{companies: [...]}` tracker and `EMPLOYER_CHECKS`
    lacks its screening results; it adds, never overwrites. Example: `imported checks for 12 employers into ...`.
- `searches.py`: saved searches: add, list, due (a `held:` or `outside the scope:` line whole once a day and when
  new, later one counts line; it keeps the day's held and outside-the-scope lines in `searches-due.json` beside
  the tracker; `due --all`: every line, and `due --all` and `due --json` write nothing), done, fail, sites
  (`--add`), seen, rates, import, every, discover, scope-ok, query, suggest, rules (the title rules, checked;
  `--write` puts the default in place once), hold and release (a blocked source, until the person fixes it or says
  skip), set (`set <id> geo=<digits>`: a LinkedIn row's place id, listed as `| geo <id>`; `geo=` clears it, looked
  up again), mail-query and mail-done (the mail step's floor and pending mails, 0.99.0), no-page (a Remote
  Rocketship title with no page, counted a run; two runs in a row hold it: not fetched, asked once; `release <id>
  "<title>"` fetches it again). done needs `found=` and seen a link (else a usage line). Terms (0.89.0): `terms
  <id>` lists each term's state (on, retired by auto, removed by the person), `terms <id> add|remove "<term>"` is
  the person's (a row's last term is not removed: `every <id> off` turns the row off), `terms <id>|--all
  --generate [--apply]` adds terms from the master record, `add "<site>" --generated` asks the person for none,
  `rates --terms` counts each term's fits, `refine --apply` (after `track.py sync`) retires a term with 10 graded
  and no good fit and proposes a title rule for a word clearly worse on the fit results (never a place's name),
  `rules learn "<word>"` writes a proposed one on the person's yes, `rules remove "<word>"` drops a learned one or
  declines a proposed one for good, `rules` also names each search term a title rule drops. Example: `terms: search
  12 "go developer" retired (11 graded, no good fit; mostly seniority) -> "go engineer" added`.
- `evaluate.py`: read only. The title rules judged on the fit results: words (each title word's judged jobs, good
  fits and p; clearly worse by Benjamini-Hochberg at 5%), rules <file> (the judged jobs a changed rules file would
  drop or keep). The fit check judged on what came of the applications: grades [--month] (per fit result: sent,
  accepted, by a person, rejected, withdrawn, closed, no answer, waiting, by `hiring.py`; where the accepted jobs'
  steps came from; the jobs with no fit result and a hiring step; the trend over the grades; --month: by the month and
  plugin version a grade was made in, its prep's `graded`, 0.106.0), sample [<n>] [--seed <n>]
  (job ids with a kept text for a repeat test, shuffled, no grade shown), alpha [<file>] (Krippendorff's ordinal
  alpha of the repeat test's `regrades.jsonl`, per method and model; reliable from 0.80), ungraded [<n>
  [--steps-first]] [--seed <n>] (the jobs no fit check judged: with a kept text, dropped by today's title rules; n of
  them for a fit check, never one a fit check stops on before the ad (`prefilter.py`),
  counted by stop: employer, place, place unclear, other language, language, 0.107.0 (one a line asks, never the
  one the ad is written in, 0.126.1), and title, unless `TITLE_STOP=off`, 0.118.0; a job's
  place by the search scope in force on its found date; --steps-first, 0.110.0: the ones with a hiring step
  first; their grades since, from `regrades.jsonl`; with `FITSCORE_GATE=on`, 0.119.0, nor one `fitscore.py` puts in
  skip with every must row fully named, counted: `left out by the fitscore gate (FITSCORE_GATE=on): 3`;
  --steps-first picks the jobs with a hiring step before the gate).
  Example: `sales: 20 judged, 0 good, p 0.0089, clearly worse`; `trend over the grades: z 2.10, p 0.018 (answered
  30)`.
- `fitbench.py`: read only, no token: the fit check's bench. run [--scorer replay|stored|fitscore] [--settings <file>]
  [--folds 1-4|0|all] (replay: the stored fits that name their gaps, graded again under the fit settings or a copy's;
  stored: the fit check's grades, an ungraded job's from `regrades.jsonl`; fitscore, 0.113.0: every job with a kept
  ad text through `prefilter.py`, `fitparse.py` and `fitscore.py`, and the filter's line: the accepted jobs it
  passed; 0.119.0: the grade unknown its own row, out of alpha, the trend and the AUC, and the gate's line, the
  parsed jobs `FITSCORE_GATE=on` would skip, outliers in: `gate: accepted in skip K of N, jobs skipped S of M`, the
  coordinator turning the gate on only when that line shows K 0 on the person's records; against what came of them
  through `hiring.py`, after the outlier rules O1 to O5, fixed before any number was read: per grade, the trend, the
  guard of accepted jobs below normal, the score's AUC, the targets with their 95% intervals and how far each
  answered job went; fold 0, a fifth of the jobs by id, held out and read once a release; 0.111.0). parse [--folds ...]
  (`fitparse.py` against the fit check's stored requirement rows of the jobs with a kept ad text: the rows found, the
  place and years the same, the rows the lexicon names nothing in; 0.112.0). filter [--folds ...] (`prefilter.py`
  on every recorded job, sent or not, per outcome group: stopped without and with the title stop, the title stop's
  own, the accepted jobs' stops by kind; --split <date>: the accepted jobs found before and on or after it apart;
  default folds all; a title-rule change is measured here before any daily use; 0.114.0; 0.118.0: each job's place
  by the scope of its found date, the found dates by source and the detail files not readable, the accepted jobs'
  place unclear stops by branch and employer stops by category, decision or held exclusion, and those dated after
  the job was sent). Example: `target high: 3 accepted of 10 answered, 30% (95% 11-60%), 20% wanted: met, not
  beyond chance`; `found 180 of 240 (75%) stored rows`; `accepted | 8 | 0 | 1 | 1`; `found date from: row 120,
  found 30, history 10, sent 6, none 2 (detail files not readable: 1)`; `accepted place unclear by: no place named
  5, remote without region 4`; `gate: accepted in skip 0 of 27, jobs skipped 140 of 900`. After the AUC (fitscore,
  0.119.0): fitscore's AUC on the jobs the filter passed, and the filter's stops, graded skip unparsed, by outcome.
  Example: `fitscore alone (jobs the filter passed): AUC 0.62 (95% 0.40-0.84), accepted 8, rejected 120`;
  `filter stops graded skip: accepted 17, rejected 70`. Then (0.124.0) the score's spread on those jobs: the
  distinct scores, the count per band and the accepted x rejected pairs tied (a tie counts a half in the AUC).
  Example: `fitscore spread: 128 scores, 14 distinct; 100: 60, 80-99: 40, 65-79: 20, 50-64: 6, under 50: 2; accepted
  x rejected pairs tied 41 of 960 (4%)`. levels [--folds ...] (0.124.0): fitscore's level of each requirement row
  against the fit check's stored level, the rows found as parse finds them: the table, the same with Cohen's kappa,
  the rows the fit check holds and fitscore calls absent by term, the rows adjacent by a family alone that the fit
  check calls absent. Example: `the same 400 of 560 (71%), kappa 0.48`; `held by the fit check, absent by fitscore,
  by term: kafka 12, graphql 5`.
- `fitparse.py`: read only, no token: an ad's requirement rows in the fit check's shape. show <text file> [--title
  <job title>] (place title, must_years, must or nice by the ad's headings and plus words, a trailing plus clause its
  own row; the years asked; the terms and domains of the lexicon `data/skills.json`, the spoken languages asked;
  0.112.0; 0.119.0: headings in English, Italian, German and Turkish, a heading that goes on for a few words, a line
  asking years of work with a need word or a term under a heading the table lacks (the company's age never), years
  such as `triennale`, `5 yıllık`, `5-jährige` (read without accents); terms
  with a plural s or a version, `Java 17`; broad terms with what they cover, `backend` for Java; ambiguous domain
  words read only inside a longer name; an ad with no heading: a short line with a word of need is a row, named or
  not). Example: `must_years | 5 | java, spring boot | 5+ years of experience with Java and Spring Boot`;
  `must_years | 3 | java | Esperienza almeno triennale nello sviluppo Java`.
- `fitscore.py`: read only, no token: the fit check from an ad's parsed rows and the master record. show <text file>
  [--title <job title>] (each row's level, hands_on, adjacent or absent, by the record's skills and bullets and the
  lexicon's families, and its years held from the `years_<skill>` answers, else the bullets' years; the gaps, stack,
  domain, seniority or hard for a spoken language the record lacks, from must rows only; the grade by
  `choices.regraded`; 0.113.0; 0.119.0: a bullet's years as the span from its first to its last, `[2017, 2021]` five
  years; a row naming no term by the `years_of_experience` answer, else the bullets' years, else unknown; a broad
  term held through one it covers; no hard gap when the records list no spoken language; a must row naming nothing
  shown `must | 0 | unknown | <text>`, a row asking only years named by none; an ad naming none of its must rows:
  `grade: unknown`, never skip; the score for fitbench with a held row of unknown years matched by its level;
  library: `gated(env, rows, texts)`, the jobs `FITSCORE_GATE=on` skips, a skip with every must row fully named: a
  term, domain or spoken language, no technical-looking word the lexicon lacks (`Acme-ETL`), not only terms marked
  ambiguous (`Go beyond your role`, `Dein Chef`); grading the same; `preps`, a dict, takes their fits, 0.119.2).
  Example:
  `must_years | 5 | hands_on, 3 years held | 5+ years of experience with Java`; `grade: normal (gaps: seniority)`.
- `vectors.py` (0.125.0): the vector gate (`VECTOR_GATE=on`; RULES.md, "The fit check"): setup (fetches the model,
  90 MB, to this computer; onnxruntime is installed apart), seed (titles a reader judged, `Sales
  Engineer<tab>drop`), bench (read only: how well it does on the person's records), show (one title's or ad's score
  and nearest examples), probe (what the fit check said of the drops let through). It needs 40 read titles of each
  verdict, and for ads 50 kept fits graded high or normal and 300 requirement lines; short of these, or with no
  model or onnxruntime, that part is off for the run, in one line, and nothing is dropped by it.
  The title limit keeps 98% of the titles worth opening, each judged without itself; the ad limit drops no kept fit
  graded high or normal, each judged without its employer's lines. Records: `apply/title-verdicts.jsonl` (the sift's
  word on each new title is added by `track.py sync` while the gate is on), `apply/vector-drops.jsonl`. Example:
  `titles: 230 open, 256 drop, AUC 0.90; keeps 226 of 230, leaves out 146 of 256; the title rules keep 123 of 230,
  leave out 229 of 256`.
- `adstops.py` (0.126.0): a library, no command: the ad stops (RULES.md, "The fit check"), rules on a kept ad's
  text. `AD_PAY_MIN` (job-search.env, private) is read there alone and never printed.
- `prefilter.py`: a library, no command: the search's cheap stops before the fit check (employer, place, place
  unclear, other language, language, then title by the title rules and the discipline rule), moved from
  `evaluate.py` in 0.113.0; `evaluate.py ungraded` and `fitbench.py run --scorer fitscore` call it.
  The title stop in the daily path (0.118.0): on by `TITLE_STOP` in job-search.env, default on, since `fitbench.py
  filter` showed it stops no accepted job; off keeps the sample judging the title rules. Example: `TITLE_STOP=off`.
  A recorded job's place is judged by the search scope in force on its found date (`trackerlib.found_day`: the row's
  date, else found.date, else its earliest history or steps date, else its sent date; a stamp with an offset on its
  day here). Example: a job found 2026-11-10 under a period up to 2026-11-16 that took Rome passes in Rome; found
  2026-11-20, today's scope. Periods with a fault are read as none, in one line. Example: `scope periods not read
  (search_scope period 1: until 2026-11-31 is no date): every job judged by today's scope -> fix it (career_view.py
  scope)`.
- `usage.py`: the usage log and the weekly usage report: log, last-run, due, run-due, report (the summary, the
  report file's path and an `attach:` line: the draft gets the file attached; `--print-json`: the JSON in the
  text, for a mail tool that takes no file), mark-drafted, stats.
- `feedback.py`: employer replies as fit clues: add, silent, clues, analyse.
- `profilelib.py`: the person's profile through cenk-base: home, path, get, list, set (compare-and-set), erase,
  full, create, pin, coordinator (the shared coordinator rules' path); settings with cenk-jobs' key list
  (`setting-keys/`) and the job-search folder's own `cenk-settings.json` first.
- `move_to_profile.py`: once: the person's facts from the master record into the profile.

## Search and the funnel

- `collect_postings.py`: new postings from every due script search, without a model (`--out`, `--add`,
  `--linkedin`: the LinkedIn pages saved from Chrome). It prints counts by source and by reason left out, and
  every line to act on; `--list`: a line per posting too. Example: `left out 14: 9 title rule, 3 seen before, 2
  other language`. With `--add`, every new posting's text is kept in the postings folder whatever comes of the job
  (0.104.0), a left-out one's too (`ad texts of left-out postings: 12 kept, 3 only Chrome reads`: those are not
  read). A posting its title or place dropped before that has no job and no text: one line of `drops.jsonl` beside
  the tracker, for 90 days. Example: `{"date": "2026-12-17", "title": "Solution Architect", "rule": "title rule",
  "word": "Architect", ...}`.
- `linkedin.py`: plan (the due LinkedIn searches' addresses for the reader agent: the signed-in search page with
  the row's `geoId` and its place as text; a row with no geo: `<id> | needs geo | <lookup address> | <place>`;
  the file the reader writes, `<row id>.hand.json`; `--done <n>`: the
  pages read in this run so far, off the run's 10), save (a reader's hand-back as the row's page: `saved: 12 25
  cards 9 texts -> ...`), wait (8 to 20 s, random: between two readers), messages (`<id>=<time> ...`: `new <id>`
  for a conversation newer than its last handled message), handled (`<id> <time>`, kept in `linkedin-messages.json`
  beside the tracker). Example: `handled 2-AbC 2026-12-01T09:30`.
- `tune.py`: the tune-search run: start, round, fit (`--recheck`), score, winner (`--apply`), clean.
- `employer_lookup.py`: the free public-data lookup of an employer never checked (`--record`). An item of the same
  name counts only when its website is named in a posting's link or text, or given: `Acme --site acme.example`.
- `offers.py`: which postings are the same job offer, by job number, employer, title, team, place and text, so none is
  applied to twice: checked in the search, after the fit check (`track.py sync`) and right before sending (`track.py
  brief`). Doubt about a job applied to is a question on the Questions page. `show <id>`;
  `answer <id> same|another|again <earlier id>` (the person's word in the chat; `again`: apply to the same offer once
  more); `build` (`--apply`); `check` (counts; each join of the offers file and each brief it refuses, by the rule
  that joins them today, 0.106.0). Example: `answer J9 another R1`.
- `fetch_jd.py`: a posting's full text as `job-description.md` in the job's folder (by `index.json`, else by its
  `overview.md`; a job added since the build: "NO FOLDER"); `--posting`: an unread posting's text for the next
  fit check; a "chrome" line: a page no script reads, saved with `--text <file>` after it is read in Chrome (a file
  that is JSON, or under 300 characters, is refused in one line, exit 1). A job with a `folder` key: its fixed
  folder only (gone: `NO FOLDER (its folder ... is not there: ...)`). While a folder move is under way (not
  `--posting`): `fetch_jd: a folder move is under way (...): nothing written -> move_folders.py --apply`, exit 1.
  `--posting` also saves a Greenhouse posting's form beside its text, as `<job id>.questions.json`; so does
  `collect_postings.py`, which passes one read in the same run as the job's `questions_file`. Example: `{"open":
  "yes", "letter_field": "no", "questions": [{"question": "Visa needed?", "kind": "select", "options": ["Yes"]}]}`.
  `--missing <search file>`: before the fit check, each posting with no full text fetched once by script, or one
  line `chrome | <id> | <link> | <file>` for the reader agent; `workflow_args.py` passes every saved one.
- `workflow_args.py`: the funnel's args (`--search`; `--script <run.js>`: the run script for the Workflow tool's
  `scriptPath`, with `--lookup` too); `--screen "<name>" --out <dir>`: the full employer check before
  a first hiring step. Each job with a pay figure gets `pay_typed` beside `pay` in its employer's jobs file: the
  figure as a form gets it. Example: `"pay": "73200 EUR gross a year", "pay_typed": 75000`. A run that prepares
  (not `--list`, not `--screen` alone) with no CV version built stops: `no CV version is built (career_view.py cvs
  lists none): build one with build_cv.py, then run this again; args.json not written`, exit 1.
  On a `--list` run, a job the tracker holds, found while an earlier scope period was in force, carries that day's
  places as its `scope` (its jobs file and the args' `scopes`; 0.118.0), which the fit check judges it by; a
  posting the tracker lacks gets today's scope. Example: J7 found 2026-11-10 under a period up to 2026-11-16:
  `"scope": {"places": ["rome", "roma"], ...}`.
  The fitscore gate in the search's fit step (0.119.2): with `FITSCORE_GATE=on`, a daily run with the model stages
  marks `gate` on each posting with a kept ad text that `fitscore.py` puts in skip, every must row named (never an
  unknown one, nor a link the person sent); the workflow sends it to no model stage and returns it as a drop of
  stage `gate`, which `track.py sync --result` records `skipped`, its note `fit: a hard gap: <reason; gaps>
  (fitscore gate)`. Off, the default: args, jobs files and prompts as before. Example: `left out by the fitscore
  gate (FITSCORE_GATE=on): 3 of 40 new postings`. A posting whose check fails stays, one stderr line: `R4: kept,
  not gated (ValueError)`; a master record the gate cannot read ends the run in one line before any file.
  The vector gate in the same step (0.125.0): with `VECTOR_GATE=on` it marks `gate` and `gate_by` on a posting with a
  kept ad text whose lines are like ones the person lacked, never a link the person sent; dropped and recorded the
  same way, its note `(vector gate)`. Example: `left out by the vector gate (VECTOR_GATE=on): 5 of 40 new postings`.
  The ad stops in the same step, before it (0.126.0): with one of its switches on a posting whose kept ad
  text meets a rule of `adstops.py` is marked and dropped the same way, its note `(ad stop)`. Example: `left out by
  the ad stops: 4 of 40 new postings (3 language, 1 pay)`.
- `workflows/screen-and-prepare.js`: the Workflow that screens employers and prepares the cleared jobs; it never
  submits. Who reviews a prepared job: the review agent, every one, as before 0.63.0; `track.py sync` holds a job
  whose review is not `done`. Its script check only reports: an answer that equals the record under its key may
  still answer another question. Example: `script check (reported only; the review agent decides): 6 apply jobs, 4
  would pass, 2 would not`.
- `variants.py`: the run's variant, its models, the good-fit count, the funnel's numbers and the check order;
  `show`: each variant's runs, good-fit jobs and the runs still to count, for "which variant is cheaper?";
  `funnel` writes nothing after the row `track.py sync` logged for the same run: never a second row; its
  `--session <id>` counts that session's agents alone in the model stages' tokens. A variant's fit step may name the fit
  prompt's version, `v1` (the default) or `v2`. Example: `"fit": {"model": "sonnet", "prompt": "v2"}`.
- `choices.py`: the person's cost choices: show, set, workflow, suggest, grade, fit (`--set work_languages=`).

## Documents and pages

- `career_view.py`: one part of the master record (screen, fit, facts; form, letter and review for those steps),
  one key (get; set writes it, the old value kept in `career-history.jsonl`) or one form answer (answer: "not in
  the records" when the person gave none), the CV list (cvs), the pay table (pay), the search scope (scope,
  `--set`; `--until <day> --set` an earlier period, 0.118.0). sizes: each part against its budget, no value.
  Example: `fit 32,619 characters (budget 10,000): over`; `scope period added: until 2026-11-16, places Rome, Milan`.
- The parts file: `templates/career-parts.json` holds each part's paths, person keys, computed lines and budget;
  the person's `career-parts.json` beside the master record (or `CAREER_PARTS`) narrows them and drops keys
  (`career_view.py --help`). Example: `"paths": ["decisions[scope=employer]"]` in its part screen.
- A master record at schema 2 (`meta.schema` 2, `templates/schemas/career.schema.json`): the parts are the
  file's `"schema 2"` set, with budgets; `form_answers.<key>` names `answers.<key>` in get, answer and set. Example:
  `career_view.py set form_answers.notice_period '"2 months"' --old '"1 month"'` writes `answers.notice_period`.
- `career_view.py check`: counts only, never a value. Example: `check: 12 values over 80 characters, 3 with
  first-person words, 40 facts as one string, 5 keys outside the vocabulary, 9 items with no id`.
- `career_view.py evidence --job <id> --limit <n>`: at schema 2, the bullets whose tags meet the job's fit
  result, as `[{id, text}]`. Example: `evidence --job J7 --limit 5`.
- `career_view.py migrate [--apply] [--steps <a,b>]`: the master record from schema 1 to 2, the only writer of
  `meta.schema`; a dry run by default, counts and key names only; with the person, by
  `references/career-migration.md`. Example: `migrate --steps answers`.
- `build_cv.py`: every CV PDF from its JSON (`--no-photo`).
- `make_letter_pdf.py`: one cover letter PDF, on the day it is sent; `--job-file` and `--job` take the company and
  role from a prepared file; with `--write-back` it writes `letter_txt` and `letter_pdf` into that job of the file
  (a second run: `unchanged: job J7 of acme-1.json already holds both paths`).
- `build_app_folders.py`: the application folders; never deletes what the person or Claude wrote. It writes
  `index.json` there (each job's folder and a fingerprint of its records and its folder's file names) and leaves
  a job whose fingerprint did not change alone; `overview.md` holds the fit check. Example: `212 applications: 9
  written, 203 unchanged`. `role.md` and the application-level `prep.md` are no longer written; old ones stay.
  A job with a `folder` key (0.87.0) is built in `<id> <employer> - <role>/` at every stage; after a folder move a new
  job gets one at once (`folder keys: 1 written`); while a move is under way it writes nothing, exit 1.
- `move_folders.py --env <env> [--cases | --apply --session <id>]`: one fixed folder a job, from the stage folders
  (`references/migrate.md`): the dry run writes `map.tsv`, `files.tsv`, `links.tsv` in `<records>/move-folders/` and
  prints counts, never a name; `--apply` only on the person's yes. Example: `folders: moved 15, merged 1, in place 0;
  files 58 before, 58 after; folder keys 16 (2 archived)`.
- `pages.py render <out dir> [--calendar <file>]`: both pages from the records, one `publish:` or `unchanged:`
  line each, and a `declare:` line for a page whose capabilities are not yet declared (0.100.0); `pages.py
  published <out dir> <page>... [url=<link>]` after a publish and its declare (RULES/run.md, "Dashboard").
- `export_dashboard.py`: the dashboard's data files and the `check:` lines (`--check`: the ones new
  since the last `--check` of the same day, the first one of a day every line, the connector line and each page
  line every time; `--check --all`: every one; `--calendar <file>`: the calendar tool's answer as
  it came, or one line an event). It reads the records and the folders' `index.json`, never an `overview.md`;
  with no index, the rows have no folder. Example: a job added since the last build is a row with no folder.
- `cheat_sheet.py`: a step's `keywords.md` as one page beside the call; the step's folder by `index.json`, else
  by the `overview.md` that names the job. Example: `cheat_sheet.py J1` after an overview was deleted by hand. A
  job with a `folder` key: its fixed folder only. While a folder move is under way: `cheat_sheet: a folder move is
  under way (...): nothing written -> move_folders.py --apply`, exit 1.
- `fx.py`: a pay figure as typed into a form (`--per year|month|day|hour`): in another currency at the ECB's rate of
  the day, and rounded up until its significant part ends in 0 or 5 (`paylib.py`). The funnel's form step runs it
  only where the salary is not the job's pay figure, the form's currency is not that figure's, or the job has
  no `pay_typed`. Its amount has no thousands mark: `6,667` is refused, exit 2 (`fx: 6,667 can be 6667 or 6.667:
  write it without a thousands mark`); `6667` and `62.5` are read.

## Setup and cost

- `run.py`: the run's script steps, one call each with the coordinator's own session id (only the lines that need
  action; start, checks and finish refresh its lock, turn only reads): start (`by-hand|scheduled`: the "run
  started" row and one line), checks (the shared-list update's dry run, `check_setup.py --needs`,
  `check_setup.py`, each logged as a step), turn (a turn the person started, no row: the run due or not, the
  context and a hand-off's cost, the pages, the new check lines), finish (`ok|failed|stopped`: the end row, the
  run's token line, the hand-off, the unlock, the usage report's word, the run's `problems:`), problem (one
  problem of the run, logged at once), prompt (the scheduled task's text; with its file: the same or another;
  `--session <id>`: another is a problem row naming what it holds back, and the question), held (an action the run
  holds back: a problem row and a Do now to-do or a Questions page item; `run.py held local_ab12 booking "send the
  slots" why="your yes first" job=J7`), wake (0.99.0, the scheduled task's session, its own id and the
  coordinator's: `delivered`, one row; `refused "<what the app said>"`, `handoffs/run-<date>.md`, a Questions page
  item and the permission-mode fix), limit (0.104.0: may a large step start, by the week's plan use and
  `PREP_ONLY_FROM`; exit 1: interview preparation only; RULES/run.md, "The week's plan limit"), tabs (0.116.0: each
  Chrome tab left open by the calling session, the session id given, or `all`, from `tabs.jsonl`, which
  `hooks/tab_ledger.py` writes; `check: tab left open: 812 https://acme.example/jobs/7 -> close it
  (tabs_close_mcp), or hold it (run.py held ... link=)`; finish prints the same for its session;
  `references/chrome.md`, "Tabs"). A script that
  fails, or takes over 300 seconds: `FAILED <script> <step>: <line>`, and the others still run. A problem is one row
  a cause with every id; lines the last run logged unchanged are one standing row ("5 standing warnings: ..."); every
  row has its fix.
- `cloud/` (0.129.0), beside `scripts/`, only for a run on a machine that is not the person's: start.sh, finish.sh,
  read_pages.py, flow.mjs, old_jobs.py, print_page.py; each step and call: `references/cloud-run.md`. for_pc.py: what
  that run left for the person's computer and its answer (add, list, drop, make, take): `references/pc-round.md`.
- `check_setup.py`: the setup check: its WARN and FAIL lines, then the count (`--all`: every line; `--needs`: what
  the next run waits on).
- `init_career_folder.py`: the main folder and its `job-search.env` (never overwrites).
- `cost.py`: the plan cost table: table, calibrate, context.
- `statusline.py`: the opt-in status line: install, read.
- `practice.py`: where the practice project is (`where <job>`: its package, folder and test command; `set`).
- `token_report.py`: tokens per run and per agent kind from this computer's transcripts; `--by session|tool|step|
  agent` (requests, start and largest context, characters read and typed, per tool and per script name), `--json`,
  `--compare <older json>`. Numbers and tool and script names only.
- `jsenv.py`, `trackerlib.py`, `employerlib.py`, `careerlib.py` (the master record's parts), `views.py` (the
  narrow reads), `appview.py` (a job's folder from the records, and the folders' `index.json`), `cli.py` (usage
  lines), `web.py` (http and https only, 0.109.0: every script reads the web through it; a link of another scheme,
  `file:`, `ftp:` or `data:`, is never read, and `track.py` add, set, sent and sync never keep one),
  `hiring.py` (what came of each sent job, 0.110.0: live and archived jobs, the steps of PIPELINE and of the step
  folders, `NN <date> <name>`; accepted, rejected, withdrawn, closed, no answer, waiting; evaluate.py, track.py
  replies, feedback.py silent and usage.py count by it): shared code.

Older records: the scripts also read a tracker kept before the plugin (`{companies: [...]}`). Optional keys:
`TRACKER_SETTINGS`, `REDACT_FILE` (private text replaced in every application file; keep it outside shared
folders), `SENT_CVS_DIR`, `SENT_CVS_BEFORE_DIRS`, `SEARCH_TIME` (the scheduled run's time, default 19:00),
`SEARCH_DAYS` (its days, default `weekdays`).
