---
name: prepare
description: "Prepare a hiring step: notes on the company and role, a keyword sheet for the call, study of weak points, coding practice, a theory quiz, a mock interview, and what to record afterwards. Use for 'prepare my interview', 'let's practise', 'quiz me', 'open my cheat sheet', 'mülakata hazırla', 'preparami al colloquio'."
---

# Prepare a hiring step

Read `../../RULES.md` first, except when a call is about to start: then open the sheet at once ([cheat-sheet.md](cheat-sheet.md)).

A step that is not in the records yet (an invitation in the mail, a slot to book) is recorded first: `../mail/SKILL.md`.

## 1. Which step, and how much time

`track.py list steps` shows the steps to come, the nearest first. Say the time now, the step and when it is, so that two steps on one day are not mixed up: "It is 09:40. Next: Acme, tech call, today 14:00." The nearest step is prepared first.

`track.py show <id>` gives the job; `track.py get <id> folder` its folder, where each step has its own: `01 2027-01-10 Tech call/`.

An employer that answers for the first time gets a full check before the person spends time on it: when `track.py show` lists the to-do "full employer check before the step", run `screen.py start <empty folder> --check "<employer>"` and do what it prints. What it finds is told to the person first.

## 2. The notes

Read the ad (`apply/postings/<id>.md`), what was sent (the CV and letter in the job's folder), `feedback.md` of the steps before, and from the record only what this step needs:

- `career.py find "<the ad's main words, with commas>"`: the facts that name them;
- `career.py stories --topic <topic>,<topic>`: the story cards for these topics. `career.py stories` lists all of them.

Research the employer: what it sells, size, owners, recent news, how it works, each with its source. Write into the step's folder:

- `prep.md`: the company, the role, the stack with a plain line for each term, the person's strong and weak points for this role with the fact behind each, likely questions with the story card that answers it, and questions to ask them.
- `cheat-sheet.md`: what to read in the last minutes: facts, numbers, names.
- `keywords.md`: the same for the call itself, a few words a line, readable at a glance. Example: `- 12 eng / 3 teams`. A `#` line starts a block.

Facts only, no sentences to recite: the person speaks in their own words. A story card that names a repository or an internal source is not quoted. Pay goes into none of the files. Notes written days before are compared with the ad and the records again before they are used.

## 3. Study

Read `career-records/interview-lessons/` first (`technical.md`, `screening.md`, `roadmap.md`; a missing one is empty): a point that was weak before comes first.

1. A weak point at a time: what it is, what this employer means by it, the closest thing the person really did, an honest way to say so, one question to check.
2. Then likely questions, one at a time. The person answers; you give short, honest feedback: what was clear, what was missing, which fact would make it stronger. Never write the answer for them.
3. The day before: offer a mock interview, with the questions of `prep.md` and no help in between.

Coding tasks and a theory quiz: [practice.md](practice.md).

## 4. After the step

1. `track.py step <id> done <n>`, and the result when it is known: `track.py step <id> set <n> result=passed`.
2. Ask how it went while it is fresh, and fill the step's `feedback.md`: what they asked, what they told, what comes next and when.
3. Each question answered weakly is one line in the lessons file it belongs to, with day, employer and step: `- 2026-11-19 Acme, tech call: Kafka consumer groups, weak: study rebalancing`. What to study next goes into `roadmap.md`. These files are for study only: nothing in them reaches a CV, a letter or a form.
4. A thing they did and never wrote down: a story card is worth it. Show the draft (`../../templates/story.example.md`), and after their yes save it as `career-records/stories/<slug>.md`; `career.py stories --check` finds faults.
5. A promised reply or a deadline: `track.py todo <id> add waiting "<what the employer does next>" due=<day>`.

## Report

One line a step: the employer, the step and its time, what is ready, what waits on the person.
