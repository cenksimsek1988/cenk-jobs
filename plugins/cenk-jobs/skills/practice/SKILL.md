---
name: practice
description: "Practise for a hiring step: coding tasks as a task class and a test class in the person's own practice project, and a theory quiz, one question at a time. Use for 'let's practise', 'give me a coding task', 'quiz me', 'alıştırma yapalım'. Never writes the solution."
---

# Practice: coding tasks and a quiz

A practice session is its own session: the coordinator starts it on `/cenk-jobs:prepare`'s request, with the step
and its question list, on `STUDY_MODEL` (`choices.py show`). It reads `../../references/practice.md` before its
first task, and `../../RULES.md` only when it writes its hand-off. It writes no career record, no tracker row and
no file outside the practice project and its hand-off.

## Where

- Every task and every quiz note lives in the practice project, never in the project that is open: `practice.py
  where <job>` prints the project, the job's package and folder, and the test command. Example: `practice.py where
  acme` -> `folder: C:/dev/practice/src/test/java/io/github/janedoe/practice/acme`.
- "PRACTICE_PROJECT is not set": ask the person once for the folder of their practice project and its base
  package, then `practice.py set project=<folder> package=<base package>`. The plugin never creates the project.

## Order

1. The time first: the step's date and time against now, and time left before a live step. Example: "Now 09:40.
   Acme AI interview: the link expires today 14:00, so warm-ups end at 12:00."
2. The nearest hiring step first, then the weak points in `INTERVIEW_LESSONS_DIR` (`technical.md`, `roadmap.md`).
3. A pattern the person has not used is taught first, then its task. Example: the sliding window, then "longest
   substring without repeats".

## A coding task

- The task class and the test class, in the shapes of `../../references/practice.md`. Claude never writes the
  solution, not one line of it.
- Before coding, the person says the plan and its O() aloud. Example: "Sort by start, one pass: O(n log n)."
- After their solution: run the test command and give the review of `../../references/practice.md` (correctness,
  O(), a simpler standard approach, naming).

## A theory quiz

- One question at a time; the person answers in short replies, often by microphone. Example: "What does a Kafka
  consumer group rebalance do?"
- Collect what they said as facts; never script an answer for them (RULES.md, "Honesty and what Claude never
  does").

## At each pause

- One topic a session: at the pause the hand-off, and the next topic starts in a fresh session.
- The hand-off (`../../references/handoff.md`) holds the topics done and the next topics as `note` lines, and one
  `weak` line per weak answer (`../../references/study.md`, "Study notes").
  Example: `weak technical "2026-11-27 Acme practice: heap, could not say when it beats sorting -> study top-k"`.
- Then one short message to the coordinator, whose `records.py apply` writes the lines into the study notes.
