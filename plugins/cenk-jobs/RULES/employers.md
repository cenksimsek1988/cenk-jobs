# cenk-jobs rules: employers

A part of `RULES.md`. Read to check an employer in a run: the lookup order, a possible match, what stops an
application, employee reviews, the shared list's updates and the running applications. A hand check, a level to
judge, a finding to record, a decision (one verdict too) or a withdrawal: `RULES/employers-judging.md`.

## The lookup order

- **A new employer, cheapest first:** the list (`employer.py check "<name>"`), then the free public-data lookup
  (`employer_lookup.py`: founding, headquarters, owners, industry; no model; cached), then, where it cannot decide,
  the cheap check (the `checker` agent, at most 2 web searches; cached in the records). Whether the fit check or the
  cheap check runs first is the person's own numbers' choice (`variants.py order`). Example: Acme Arms AG, an arms
  maker, with a note that excludes Western arms producers: the lookup finds the industry, the cheap check applies
  the note and excludes it.
- `employer.py check "<name>"` shows what the person's earlier checks know, the verdict, and `research`: published facts the
  plugin holds (`data/employer-research.json`), leads to read again at their source, never a finding;
  `--full` adds `environment` and `history`. `match`: exact, group (a group entry covers it), possible or none.

## A possible match

- A possible match (a saved name with all of its words, or 85% alike: "Examplia" and "Examplia Internet GmbH") is
  "discuss", never an allow. Settle it once: `employer.py alias "<saved name>" "<name>"` (the same employer; refused
  when a key belongs to another) or `employer.py alias --not "<saved name>" "<name>"` (different; never offered
  again).

## What stops an application

- **Only an excluded employer stops an application.** Unknown, warn and "discuss" go on: the jobs are prepared and
  sent, and the person decides about a "discuss" employer (or an undecided level) only once it answers with a hiring
  step, on the Questions page.
- **Warn goes on, a booking included** (RULES.md points here): booked and recorded, never asked first.
  `track.py step <id> add` of the first step puts one Questions page item, never a to-do (the booking, each finding
  with its source), and the run's report says it: Seen closes it, Exclude excludes the employer. Example: "Acme:
  Interview booked (2026-12-05); warned for Defence industry (indirect). Seen, or exclude?".
- The full check (screen, then the second check on a hit or an unknown; its day: the company's `screened`, by
  `track.py sync`) runs for an employer with a finding to judge, a due second check or a recheck, and
  for one whose application reached a hiring step, before the person prepares (`workflow_args.py --screen`,
  /cenk-jobs:coordinate "Employer check"): once, and again after 90 days. Such a first step gets the to-do "Claude:
  full employer check before the step" (`track.py step add`; sync takes it out; `run.py finish` logs one left open).
  Example: Acme, never checked, two postings sent; Acme invites to an interview: the check runs first.
- When a category says discuss, or a finding that excluded the employer is cleared (0.85.0, a merged folder), the
  employer goes to the Questions page ("Allow, or exclude?") with what was found and its source, once it answers
  with a hiring step (a job of it has a process; a unit in its group's middle state: under the group's name);
  `questions.py record` writes the answer with `employer.py decide "<name>" <exclude|allow> [<category>]`.

## Employee reviews

- Working environment: what employee reviews say, apart from the categories. `employer.py check "<name>"` says in
  `has_environment` whether one is saved (`--full` shows it). When it is false and the employer is not excluded: one
  WebSearch (`"<name>" reviews glassdoor`; Glassdoor blocks WebFetch, so read the rating from the search result;
  Kununu or Indeed when Glassdoor has nothing), then `employer.py environment "<name>" reviews=120 rating=3.8
  complaints="long hours; high turnover" source=<url>`. Nothing found: `reviews=0`, saved too, so nobody searches
  again.
- A saved `environment` is reused until the person asks for a refresh (the same command replaces it; `reviews=0`
  never replaces a rating). It is shown in `company.md` and never changes a verdict: the person decides. Complaints
  are up to 6 topics of a few words that reviews repeat; never review text, never a person's name. Details go in the
  job's `notes.md`.

## Shared list updates

`EMPLOYERS_DIR/shared-seen.json` keeps a fingerprint per employer and category of the shared list the person last
took in (example: `"defence": "flagged direct 1a2b3c4d5e6f"`). Each run, in this order: `employer.py shared-update`
(a dry run; nothing to do while the plugin's list is the same), each `ask` item's `question` to the Questions page
(`questions.py add decision`, with its employer, category, fact and source), then `employer.py shared-update
--apply`, so a stopped run loses no question. The first time `--apply` only saves the fingerprints. An employer the
person never gave an opinion on follows the new version: the new check replaces their own one in that category, a
retraction too (flagged to clear), the old one goes to the history, and each `updated` item is one line in the run
report. An employer with their `opinion` (a decision, or a finding they stated: `employer.py record ... --person`)
gets one question for all its changed categories; a change their record holds, or with its level unchanged, needs
none; changes judged together that keep it excluded are `updated` items; a finding they stated is always asked. Then
`recheck-running`.
Example: "Shared list update for Acme Corp: Defence industry: flagged indirect -> flagged direct. Your setting: allow
since 2026-11-10. Allow, or exclude?"

## Running applications

After a change that can move a verdict (the person's rules, a decision, new findings from a sync), `employer.py
recheck-running` judges again every employer with a sent application that has not ended (rejected, closed,
declined). It prints those whose verdict moved to exclude or discuss, or whose second check is due, and saves each
moved verdict. A due second check runs first (the workflow with `known` and `own`, or `employer.py own`), then
`recheck-running` again. Each moved one goes to the Questions page: `questions.py add decision` with the finding,
its source and the running jobs (Allow = go on; Exclude = withdraw: `RULES/employers-judging.md`, "Withdrawal").
Example: the person sets indirect defence ties to exclude; an employer at the interview stage with one is listed.
`recheck-running` lists only moves: an exclusion the person decides (`employer.py decide <name> exclude`) is saved
at once, so `decide` itself prints that employer's running applications (`running: <id> | ...`), each one for the
withdrawal question (`RULES/employers-judging.md`, "Withdrawal"). Example: `decide Acme exclude` prints `running: J7
| Engineer | sent 2026-11-14 | stage sent`.

The withdrawal and a draft's recipient: `RULES/employers-judging.md`, "Withdrawal".
