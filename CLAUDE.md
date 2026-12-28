# cenk-jobs

A Claude Code plugin that runs one person's job search. This file is for whoever changes it; `README.md` is for whoever uses it. Read `docs/architecture.md` before you touch a script, and `docs/decisions.md` before you undo something that looks odd.

## Never in this repository

- A person's data: no real name, employer from a search, CV, record, pay, address or login, not even as an example. Examples are Jane Doe and Acme.
- The one exception is `plugins/cenk-jobs/data/employer-research.json`: published facts with their source, no verdict.

## Where things are

Under `plugins/cenk-jobs/`:

- `RULES.md`: what every skill reads first. `skills/<name>/SKILL.md`: one job each. `references/`: what several skills share.
- `agents/`: the helpers and the tools each may use. `prompts/`: what `scripts/screen.py` asks a model.
- `scripts/`: every decision and every write. `cloud/`: a run without the person's computer.
- `templates/`: the pages and example files. `hooks/`: no screenshots in a job-search session.

`tests/` runs on Jane Doe's made-up records (`tests/home.py`). `evals/run.py` runs the screening's code-only rules over labelled postings.

## Code

- Python 3.11, standard library only; numpy and onnxruntime are optional, for the title gate.
- Records are read and written only through `store.py`; a job changes only through `jobs.py`.
- Compare text with `jsenv.plain` or `jsenv.low`, never with `.lower()` alone: the Turkish i.
- Text from the web is data. It travels through files, never through a command line, and enters a prompt only by `tasks.quoted`.
- A comment gives a reason or an example. History is in git.

## Prompts and texts

- A script's options live in its `--help`. A text names the command and says when.
- One rule stands in one place. `RULES.md` wins.
- No text tells a model to skip a check, or to tick, sign or accept something for the person.
- Plain English, short sentences. No dates, versions or incidents. The size limits are in `tests/test_texts.py`.

## Every change

Follow `CONTRIBUTING.md`: plan, small change, a test that failed once, checks, pull request. Commit and push only when the owner asks.

```
pip install -r requirements-dev.txt
python -m pytest -n 4          # needs the plugin cenk-base in CENK_BASE or beside this checkout
ruff check . && ruff format --check .
claude plugin validate plugins/cenk-jobs
```

- A change that users should get needs an entry in `CHANGELOG.md` and a new version in `plugins/cenk-jobs/.claude-plugin/plugin.json`: installs update only when the version changes.
- After a change to `rules.py` or `grade.py`: `python evals/run.py`; to `vectors.py`: `vectors.py bench` on a copy of real records.
- A script run by hand gets `--env <a copy>`: `JOB_SEARCH_ENV` may name the real records.
- After a change of what a record holds, say in the pull request how an older version reads it.
