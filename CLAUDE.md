# cenk-jobs

A Claude Code plugin that runs one person's job search, with its own one-plugin catalog. This file is for whoever
changes the plugin; `README.md` is for whoever uses it.

## What never goes in

- A person's data: no real names, employers from a real search, CVs, records, pay, addresses or logins, not even in
  examples. Examples use Jane Doe and Acme.
- The one exception is `plugins/cenk-jobs/data/employer-research.json`: published facts about real employers, each with
  its source and the day it was read. No verdict, nobody's rules or choices, no private person. Its `_about` says more.
- Job-search sessions never edit this repository. A lesson they learn goes into `plugin-lessons.md` in the person's own
  folder.

## Layout

- `.claude-plugin/marketplace.json`: the catalog. `plugins/cenk-jobs/.claude-plugin/plugin.json`: the manifest.
- Under `plugins/cenk-jobs/`:
  - `skills/<name>/SKILL.md`: one job each. `RULES.md`: what every skill reads first, with its parts in `RULES/`.
  - `scripts/screen.py`: the screening of found postings and the application papers of the fits, one step after another.
    What a model is asked is in `prompts/*.md`; `workflows/run-tasks.js` only runs the tasks it writes, and `agents/`
    says what an agent of a task may use.
  - `references/`: what an agent reads only when it needs it. `references/sites/<site>.md`: one job site each.
  - `scripts/`: Python, standard library only; every path comes from the person's `job-search.env`.
  - `cloud/` with `references/cloud-run.md`: a run without the person's computer. A change of coordinate's "Each run"
    fails `tests/test_cloud.py` until the reference is read against it and gets the mark the failure prints.
  - `templates/`: the pages, the settings and the schemas. `hooks/`: no full-page screenshots.
- `evals/run.py`: labelled postings against the screening's code-only rules. Run it after any change to `rules.py`,
  `grade.py` or `vectors.py`; a person's own labelled cases stay outside the repository.
- `tests/`: the tests, on Jane Doe's made-up records (`tests/home.py`).

## Every change

- An entry in `CHANGELOG.md` and a new version in `plugin.json`: a GitHub install updates only when it changes.
- Code, comments, messages and texts are in English. A comment says what the code cannot: a reason or an example, never
  its history; the history is in git.
- Case is compared with `jsenv.plain` or `jsenv.low`, never `.lower()` alone: the Turkish i.
- Commit only when Cenk asks.

## Checks

```
pip install -r requirements-dev.txt
python -m pytest -n 4                     # about half a minute; needs the cenk-base plugin beside this checkout or in CENK_BASE
ruff check . && ruff format --check .
claude plugin validate plugins/cenk-jobs
```

- The same run on GitHub for every push, on Ubuntu and Windows (`.github/workflows/test.yml`).
- The tests reach no network and no real record. A script run by hand gets `--env <a copy>`: `JOB_SEARCH_ENV` may name
  the real one.
- A new check has to fail once: break the code, see it fail, put the code back.
