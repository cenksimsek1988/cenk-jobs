---
name: setup
disable-model-invocation: true
description: "The first run, once: checks programs and connections, makes the main folder, reads the person's CVs into one record, asks the few choices that matter, builds the CVs and the two pages, and sets up the searches. Use for 'set up my job search', 'start using cenk-jobs', 'iş aramamı kur'. Not for daily work."
---

# Set up a job search

Read `../../RULES.md` first. Say at the start what you will need: an OK for each install, their sign-ins, their CVs and documents, and half an hour of questions. Every step can be run again: it leaves what is there. Ask few questions at a time.

## 1. Programs and connections

- `check_setup.py --all`, then [install.md](install.md) for what is missing. Ask once, with the list and what each is for.
- Connections: a small read each with Gmail, Google Calendar and Claude in Chrome. The person turns on a missing one in Claude's settings. Then `logins.py set gmail connected kind=connector`, the same for `calendar` and `chrome`.

## 2. The profile and the main folder

- The profile holds the person's own facts for all cenk plugins: `profilelib.py path`. None yet: ask where, then `profilelib.py create "<folder>"`. It is a plain file: say who can read that place.
- Fill it with what they tell you, a JSON value each: `profilelib.py set person.name '"Jane Doe"'`, then pronouns, email, phone, location, nationality, languages and links.
- Ask where the main folder goes, then `init_career_folder.py "<folder>"`. It makes the settings, empty records and folders.
- With their OK add `JOB_SEARCH_ENV=<folder>/job-search.env` to `env` in `~/.claude/settings.json`, so that every session finds it.

## 3. The choices

`settings.py show` lists every setting with its meaning and default; `settings.py set KEY=value ...` changes them. The defaults are careful. Ask only these, in plain words:

1. What do you look for, and where? `ROLE_TERMS`, `PLACES`, `NOT_PLACES`, `REMOTE_REGIONS`, `WORK_LANGUAGES`. Also into the record: `career.py set preferences.work_modes '["remote", "hybrid"]'`.
2. What waits for your yes? `ASK_FIRST` is `send,free_text`: every application and every drafted text. Without `send`, an application with an answer to every question goes out on its own when you run the search at your computer; you read it in the report.
3. Which fits do you want to see? `APPLY_FITS`, `LONG_SHOTS_PER_DAY`, `LETTERS`.
4. On which days, and when? `SEARCH_DAYS`, `SEARCH_TIME`. From which day do I read your job mail? `GMAIL_SINCE`.
5. Which employers do you not want to work for? Each category of `career-records/employer-rules.json` starts as "discuss": you see what was found and decide. For each it can be `exclude`, `discuss` or `allow`; for an indirect tie also `warn`. Go through the labels, ask for a category of their own, write the answers into that file, and check with `employer.py rules`.
6. What pay do you expect, by country or city? `career.py pay "Italy" --set "60000 EUR gross a year"`. It is typed into forms and shown nowhere else.

Permissions for forms are off until they ask: `profilelib.py list` shows them. Birth date, home address and referees from the profile: `form_facts`. Drafts of open questions: `draft_answers`. A command that changes one prints what it would change; add `--yes` only after theirs.

Say what stays theirs whatever they choose: signatures, terms and declarations, accounts, passwords, codes, human checks.

## 4. Their documents

- Ask for every CV, old letters, the LinkedIn profile, certificates, diplomas and anything the field needs. "It is in my Drive under Work" is enough: fetch it. Or they drop all of it into `documents-inbox/`.
- Read it into `career-records/career.json`; `career.py --help` names the keys. Facts only, with the documents' dates. `career.py add experience '{"id": "acme", ...}'` adds one, `career.py set` corrects one. A claim nobody confirmed gets `"status": "pending"`.
- Ask what the documents leave out: what they really did at each job, with which tools, how many people, what came of it. Each experience worth telling becomes a story card in `career-records/stories/` (`../../templates/story.example.md`).
- Answers that forms ask again and again: notice period, years of experience with a total, work permit: `career.py add form_answers.notice_period "2 months"`.
- Show what you wrote, and correct it with them. No ID, card or bank number is ever kept. Old copies elsewhere are deleted only on their word.

## 5. The CVs

One file for each kind of role, `CVs/versions/1 Backend Lead.json` in the shape of `../../templates/cv-version-example.json`. `documents.py cv` prints them. Look at every page with the person: two at most, every line in the record.

## 6. The two pages

In English, or in Turkish with `settings.py set PAGE_LANGUAGE=tr`. `dashboard.py render <a temporary folder>`, then publish both as `../../references/pages.md` says, private to the person. Keep the links: `settings.py set DASHBOARD_URL=<link> QUESTIONS_PAGE=<link>`. Then tell them what the pages are for: the dashboard shows where everything stands; on the Questions page they answer what their records do not, once.

## 7. The first search

- The searches: `../search/SKILL.md`. Two or three sites and the career pages of the employers they like are enough to start.
- The first run together, by hand: `../daily-run/SKILL.md`. Look at what was left out as well, and correct the settings.
- Only then the daily run on a schedule, as that skill says.

## 8. Check and report

`check_setup.py` until nothing says FAIL. Then in a few lines: what is set up and where, both links, their choices, what still waits on them.
