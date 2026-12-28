---
name: daily-run
description: "The daily job-search run: reads job mail, records answers, finds and screens new postings, refreshes both pages and ends with the list of fits; also puts the run on a schedule, or moves or stops it. Use for 'run my job search now', 'today's run', 'schedule my job search', 'run it every evening', 'stop the daily run', 'günlük turu çalıştır', 'her gün çalıştır'."
---

# The daily run

Read `../../RULES.md` first. One session does the run from start to end; agents do the parallel parts.

Which way it runs:
- On the person's computer, with their Chrome: this file.
- On another machine (a cloud session): [cloud.md](cloud.md) first. It opens and closes the run and says what differs in each step.
- The weekly round on the computer for what the cloud could not do: [weekend-pc.md](weekend-pc.md), and nothing of this file.

A run that a schedule started has nobody there. It asks nothing in the chat, sends nothing, signs nothing and books nothing: what needs the person becomes a question or a task on their page (`../../references/questions.md`) and a line of the report.

## Steps

1. **Start.** `run.py start scheduled` or `by-hand`. Refused: another run is open; say so and stop. `$RUN` below is this run's own new folder, outside the main folder.
2. **Mail.** `../mail/SKILL.md`, "The check". First, because a rejection or an invitation changes what comes after it.
3. **Checks.** `run.py checks` and `track.py check`. Each line names its fix: do it now, or carry it into the report. One connector that does not answer is a problem of the run, not its end.
4. **Answers.** The Questions page: `../../references/questions.md`, "Take the answers". Jobs they free go on in this run.
5. **Search and screen.** `../search/SKILL.md`, whole. An employer with the to-do "full employer check before the step" goes into the same screening with `--check "<employer>"`.
6. **Steps ahead.** `track.py list steps`. A step within a week that has no notes yet: `../prepare/SKILL.md`, the notes only.
7. **Applications.** The person is there: `../apply/SKILL.md`. Nobody is there: `track.py queue` is the list, and it ends here.
8. **Pages.** `../../references/pages.md`, with a fresh calendar.
9. **End.** `run.py finish ok` (`failed`, `stopped`), also after a run that broke off. It lists the run's problems. Then render once more and publish what it names, so the dashboard shows that the run ended.
10. **Report.**

Each step that failed, was skipped or was done another way is noted when it happens: `run.py problem <step> "<what>" "<what the person can do>"`. The run goes on with the next step.

## The report

Short, in the person's language, in this order:
1. What waits on them, the nearest date first: a step to confirm, a test, an answer, a sign-in. Each with its link.
2. The fits, as one numbered list in the three groups of `../apply/SKILL.md`, "The list": employer, role, place, one reason why it fits, what it lacks. The last group is what they must do themselves on the form. End with one question: which ones go out? "All" or numbers is enough.
3. One line of counts: `run.py finish` prints it as `screening: ...`.
4. The problems and what was not read, each with why. "Not read: LinkedIn, the account is signed out."

No fits and nothing to do is a good report too: one sentence.

Their answer to the list, today or tomorrow, is the word that `../apply/SKILL.md` needs.

## The schedule

- One scheduled task, in the main folder, with this prompt: "Run /cenk-jobs:daily-run, scheduled: read and label my job mail, record what it says, search and screen, put steps in my calendar, publish my two pages. Send nothing." It names what the run writes, since an app may refuse a scheduled run what its prompt does not name. No other rules in it: they would go stale; they belong in the settings. On another machine it also names the shared folder, and leaves the calendar out.
- When: `SEARCH_DAYS` and `SEARCH_TIME` (weekdays at 19:00 unless they said otherwise). The task and the two settings change together, since the dashboard shows the settings: `settings.py set SEARCH_TIME=21:00`.
- Stop: end the task, then `settings.py set SEARCH_DAYS=none`.
- Did today's run happen? `run.py due`. When it says `due`, offer to run it now.
- Say what was set in one sentence, with the next time it runs.
