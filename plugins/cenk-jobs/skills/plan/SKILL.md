---
name: plan
description: "Plan the applications: orders the cleared postings by deadline and fit, picks each CV and letter, lists what the person must do first. Use for 'plan my applications', 'what should I apply to today?', 'which CV for this job?', 'pianifica le candidature', 'başvurularımı planla'. Never sends."
---

# Plan: which applications, in which order

Read `../../RULES.md` first. This skill writes the plan into the tracker; it sends nothing.

## Steps

1. First `track.py regrade --apply` (no model): a fit graded before today's fit rules is graded again and, when it
   is a skip now, skipped with its reason. Example: a Go role graded normal on 21 Nov, skipped as an other-language
   role. A row the person is working on (an open to-do other than a sign-in click, or a hiring step) is held, never
   skipped: ask the person about each "held:" line, then record the role they are really in (`track.py role <id>
   "<the role>"`) or skip it with their word. Example: a talent marketplace's row in vetting for another role than
   its posting's. Then `track.py queue`: the fits not sent yet, one line each, in the apply order's three rounds
   (RULES.md), with the sign-in, the CV, the letter and what each waits on. Never `track.py list` with no option.
2. The queue's rounds are the order: 1 needs nothing from the person, 2 a sign-in first, 3 the rest; inside each,
   the best fit first; a deadline the person named goes before it. A `held:` line waits (a day's room, an employer's limit). `all weak`: no job of the
   batch is a high or normal fit: ask the person before any of it is applied to, with each job's gaps. Example:
   "Today's 3 are all weak fits (Go, staff scope, payments): apply to them?"
3. For each job, the CV version that fits the role (`CV_VERSIONS_DIR`) and the letter the funnel prepared
   (`track.py brief <id>`: its `letter:` line). A job without one gets it when its open form shows a field `LETTERS`
   fills (`LETTER_BODIES_DIR`; `apply`, "Before filling"). Its PDF is built on the day it is sent
   (`make_letter_pdf.py`).
4. Group by sign-in: one group per site or hiring system. A group needs the person signed in before it can start.
5. List what only the person can do, per job, as to-do items in the tracker (`track.py todo <id> add <kind>
   "<text>" link=<form> owner=person`): sign-ins (`click`), answers and essays (`todo`); one that a move at another
   job of the employer answers: `closes=step@employer` (RULES/run.md, "Dashboard"). Open free-text questions
   are never filled for them, unless their setting `draft_answers` is `true` (RULES.md, "Honesty and what Claude never does";
   a drafted answer: `../../references/drafts.md`, "draft_answers").
6. Propose today's batch: the groups the person can start now, high fits first, then normal, then long-shots up to
   `LONG_SHOTS_PER_DAY` a day, then weak fits up to `WEAK_PER_DAY` (0: listed with their score for the person, never
   in a batch), newest first in each (the order `track.py sync` prints); an unread posting waits for the next run's
   fit check. Every role that fits at one employer is proposed and applied to at the same time: an application
   already running there is no reason to wait. The running ones are listed beside it (role, stage, next date), as
   information. The batch is recorded with `track.py queue --plan`: each pending job of its lines becomes
   `to-apply`, which keeps the day's room on a later day too. Example: `queue --plan: 2 set to-apply (J7, J9); the
   batch: 4`. Under `APPLY=auto` the batch goes to
   `/cenk-jobs:apply` at once (or the coordinator's sessions, one per site; with `send` in `ASK_FIRST` each stops at
   the review page); under `APPLY=list` the batch is the list in the report. Refresh the dashboard.

## Report

The batch, by company and role: the CV, the letter, the sign-in it needs, and what waits on the person. Then its
Problems (RULES.md). Example: "regrade: Acme, Engineer held (a hiring step open); left out of the batch; say its
real role." Log it: `runlog.py log plan ok "<n planned>"`.

Its to-dos and the log line, where it has several, go in one file of lines: `records.py apply <file>`.
Example: `todo J7 add click "sign in to Workday" link=<form>` (its closes: `login:<site>` once `login=` names it).
A sub-session then writes its hand-off by `../../references/handoff.md`, checks it
(`records.py apply <file> --check`) and sends the coordinator one line.
Example: `plan-2026-11-29: planned 6, asked 2; handoffs/plan-2026-11-29.md`.
