# Architecture

Claude Code starts a session. The session reads a skill, calls Python scripts, and gives reading and writing tasks to agents. The scripts decide, and only they write the job records.

```mermaid
flowchart TB
    Skills["skills, agents (Markdown): what a session does"] --> Commands
    Commands["commands: track, run, collect, screen, questions, dashboard, ..."] --> Domain
    Domain["domain: jobs, employers, offers, grade, rules, ..."] --> Base
    Base["base: store, model, jsenv, settings, links, places, privacy, ..."] --> Files[(the person's folder)]
```

## The modules, bottom up

All in `plugins/cenk-jobs/scripts/`. A lower layer does not import a higher one.

| Layer | Modules |
|---|---|
| Base: files, words, comparisons | `store` (read, lock, write whole), `model` (what a job is), `jsenv` and `settings` (the person's settings), `links`, `places`, `names`, `privacy`, `web`, `posting`, `profilelib`, `runlog`, `folders` |
| Domain: one topic each | `jobs` (every event of a job), `employers`, `offers` (which postings are one job), `logins`, `career`, `stories`, `documents`, `fx`, `questions` |
| Rules | `rules` (an ad's own words), `vectors` (titles by meaning), `grade` (gaps to a grade) |
| Views | `views`, `brief`, `check`, `dashboard` |
| Search | `sources`, `filters`, `searches`, `read_text`, `linkedin`, `mail`, and `collect`, which runs them |
| Screening | `tasks` (a prompt and the shape of its answer), `sift`, `vet`, `prepare`, and `screen`, which runs them |

A file with a `main` is a command and explains itself with `--help`. `track.py` records whatever happens to a job, `run.py` opens and closes a day's run.

## The files on disk

The main folder is the person's. `job-search.env` in it names the settings.

| File | Holds |
|---|---|
| `apply/jobs.json`, `apply/ended.json` | the open jobs, and the ones that are over, `{id: job}` |
| `apply/searches.json` | the saved searches and when each was read |
| `apply/employer-checks.json` | findings with their source, and the person's decisions |
| `apply/questions.json`, `apply/logins.json`, `apply/offers.json` | what was asked, the sign-ins, which postings repeat another |
| `apply/postings/`, `apply/bodies/`, `apply/letters/` | an ad's text, a letter's text, its PDF |
| `apply/usage-log.jsonl` | the log of the runs |
| `career-records/career.json`, `stories/`, `employer-rules.json` | what the person did, wants and refuses |
| `CVs/versions/*.json`, `CVs/*.pdf` | each CV as data, and printed |
| `job-applications/<id> .../` | what was sent, and a folder for each hiring step |

`with store.edit(env) as rec:` holds one lock, and writes all or nothing. Verdicts and grades that follow from other data are worked out when they are read.

## The way of one posting

1. `collect.py` asks each due search's source (`sources.py`) and gets `Posting` objects.
2. `filters.py` runs its table of rules. A posting that passes becomes a job with the status `found`; the run's search file lists it.
3. `screen.py start` takes that file. Its table `STAGES` is the whole flow; each stage plans tasks, waits for the answers, checks them against a schema and takes them into the records:
   - `sift.py`: free rules and the title gate, the texts nobody saved yet, the cheap check, then the fit check. The model quotes what the ad asks and says whether the record holds it; a quote the ad does not contain is not believed. `grade.py` turns the gaps into high, normal, long-shot or weak, or ends the job.
   - `offers.py`: the same offer as an earlier application ends here.
   - `vet.py`: an employer nobody checked gets a check; a finding that would exclude it gets a second one. `employers.py` works out the verdict.
   - `prepare.py`: the employer's page and form, the answers, the letter with the story cards its ad names, and a review of all of it.
4. The job is now `pending` with its prepared part. `track.py queue` lists it.
5. The person says yes. `track.py brief` writes one file for the applier agent, which fills the form.
6. `track.py sent` records it; mails add steps and an outcome through `track.py`; `dashboard.py render` shows it.

The state of a screening is a file in its folder. After a crash the same `screen.py next` goes on.

## Where to add

**A job source.** In `sources.py`: the address in `ADDRESS`, its name in `BOARDS` (one employer) or `FEEDS` (many), a function from one entry of its answer to a `Posting`, and its line in `parse`; more than one page in `further`. An entry in the table of sources in `tests/test_search.py` runs the common tests on it. Then `searches.py add ... source=<name>`.

**A filter that needs no model.** A function `(p, given) -> why` in `filters.py` and a row in `FILTERS`. A rule on the ad's text goes into `rules.py`. It must be certain: a wrong pass costs one check, a wrong drop loses a job. Add cases to `evals/cases.jsonl`.

**A step with a prompt.** A file in `prompts/` with `{slots}`, a plan and a take function in the module it belongs to, a `Stage` in `screen.py`, and its model in `MODELS`. The schema is built with `tasks.obj`. Outside text goes in through `tasks.quoted`. `tests/agents.py` plays the agent.

**A row or a list on a page.** The data in `dashboard.py` (`actions` for something to do), the drawing in `templates/dashboard/index.html`. The page gets JSON and works out only what depends on the reader's clock. `tests/page_cases.js` draws it.

**A setting.** One line in the tables of `settings.py`: default, allowed values, meaning. `settings.py show`, the check and a new person's file follow from it.

**A field of a job.** `model.py`, `KEYS`: a key that is not there is refused.
