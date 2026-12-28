# The saved searches

`apply/searches.json`, changed only by `searches.py`. A search is one site, its terms, and how often it is read. `searches.py list` shows them, `results` what each has brought.

## What decides which postings come

- **The terms** of each search. A search with none uses `ROLE_TERMS` (`settings.py`).
- **The places**: `career.py get preferences.locations.search_scope`: `any_mode_places` (cities and countries on site) and `remote_regions`. A change the person states goes there at once: `career.py set preferences.locations.search_scope.any_mode_places '["Berlin", "Rome"]'`.
- **The words of a title**: `apply/search-rules.json`, with what a title must hold and what drops it. One of the few files edited by hand; `../../templates/search-rules-example.json` explains each key. Propose a new word, the person decides.
- **The settings** under "Screening" in `settings.py show`.

After a change, `collect.py --dry --list` shows what would be taken and left out, and writes nothing.

## Add

`searches.py add "<name>" "<terms>" ...`, cheapest first:

1. **An employer's own board.** With a link of any job there: `searches.py add "Acme" "" link=<link>`. Greenhouse, Lever, Ashby, Workable and SmartRecruiters are read by script, weekly.
2. **A job board by script**: `source=remoterocketship board=italy`, `source=himalayas-search board=Italy`, `source=jobicy tag=java`. Daily, one row a country.
3. **LinkedIn**: `source=linkedin place="Italy" mode=remote`. Few and broad, since a run reads ten pages.
4. **An alert mail**: `gmail="from:<its sender>"`. The person makes the alert on the site, or says yes and is signed in; then you make it there. Never by a tick on an application form, never with a new account.
5. **Any other site**, read by an agent: only the name and the terms. It costs the most: ask whether a board above covers it.

A search nobody reads because the site needs a sign-in is a task for the person, not a dead row.

## Change

- Other terms: `searches.py set 12 query="tech lead, java developer"`. It then looks two weeks back once.
- Less often: `set 12 every=7`. Not now: `off 12`, and `on 12` again.
- A site that refused: `hold` was set by itself or by you; `release <source>` when the person says it answers.
- `gone` in the list: its address answered "not found" twice. Look for the employer's new board, else `off`.

## Look after them

Once a week, a few minutes:

1. `searches.py results`. A search with many postings and no fit after a month: propose to turn it off. Judge by fits and what was sent, not by the number of postings. The person decides.
2. `searches.py boards`: employers' boards that known postings name and no search reads. Add the ones whose employer fits: with `link=`, or all with `--add`.
3. New boards: a web search or two for the roles and places, limited to `job-boards.greenhouse.io`, `jobs.ashbyhq.com`, `jobs.lever.co` and `apply.workable.com`. The links into a file, `searches.py boards <file>`. Add none by guessing a name.
4. A site where agents find fits: look whether a script can read it instead.
