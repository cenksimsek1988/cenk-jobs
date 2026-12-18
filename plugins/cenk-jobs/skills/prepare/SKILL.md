---
name: prepare
description: "Prepare the hiring steps: reads invitations and tests in Gmail, books slots, puts steps in the calendar, writes prep notes and study sheets. Use for 'prepare my interview', 'book the interview', 'any interview invitations?', 'mülakata hazırla'. Never accepts offers; replies are drafts."
---

# Prepare: hiring steps and interviews

Read `../../RULES.md` first; `../../RULES/hiring-steps.md` only where its case starts: the Gmail step (the done
label) and a draft ("Mail"), a calendar event ("Calendar"), a sent job's outcome ("Outcomes"). Prepare the nearest
steps first; a far-off step's prep waits.

## Mail and calendar

0. The standing Mail session does this step's reading and its mechanical writes, and passes a judgement on as a
   `draft` task; the coordinator does the rest (`../../references/standing-sessions.md`, "Mail"). No Mail session:
   the session that runs this step does all of it.
1. Gmail, every job-search message without `GMAIL_DONE_LABEL`, `GMAIL_WAITING_LABEL` or `GMAIL_READ_LABEL` since the
   last completed check, and the ones it left pending (its `pending:` line, each by id), by the one query
   `searches.py mail-query` prints (0.98.0; ended with `searches.py mail-done`, RULES/hiring-steps.md; example:
   `-from:me -label:"cenk-jobs/Done" -label:"cenk-jobs/Waiting" -label:"cenk-jobs/Read" (interview OR ...)`):
   interview invitations, availability requests, booking links, tests and forms, rejections and closed posts,
   confirmations, and replies to the person's own mails. A matched mail that is no job-search mail:
   `GMAIL_READ_LABEL`. A job alert from a sender no saved row names: left unread for Search (RULES/hiring-steps.md,
   "Mail"). An automatic receipt of an application: `track.py received <id> <the mail's date> mail=<message id>`
   (RULES/hiring-steps.md, "Mail"). Then Gmail Spam and Trash in Chrome, which the connector never shows
   (0.106.0; RULES/hiring-steps.md, "Mail"). Then the person's LinkedIn messages, each run
   (`../../references/sites/linkedin-messages.md`), each handled as a mail. Each such tab is closed once its page
   is read or recorded (`../../references/chrome.md`, "Tabs"). Example: Spam read, Acme's reply moved: tab closed.
   A warned employer's step is booked as any other; its warning goes to the Questions page as one item (Seen, or
   exclude; `track.py step add` puts it) and to the report (RULES/employers.md, "What stops an application").
   Example: Acme, warned for defence, asks for slots: booked.
2. With `CALENDAR=auto` (`choices.py show`): book slots by the person's scheduling rules (`career_view.py get
   preferences.interview_scheduling`), never on a day of `profilelib.py get cenk-jobs no_step_days` (0.106.0: dates
   with commas; a past one means nothing; the same for slots offered in a reply); with `interview` in `ASK_FIRST`,
   propose the slot and book it after their yes. With `CALENDAR=self`: book nothing and write no event; record the
   date the person gives. A reply to a recruiter is a draft until the person's yes on it (RULES/hiring-steps.md,
   "Mail").
3. With `CALENDAR=auto`, each step and deadline into the calendar (RULES.md, "Calendar"), with its own link and the email link; the same
   two and the event's id into the step (`track.py step <id> add name="<step>" date=<date> link=<url> mail=<message
   id> event=<event id>`); slots asked and no date yet: `proposed=yes` with no date, never a made-up one; a step due
   within 24 hours: RULES/urgent.md. Rejections, closed posts and declines: `track.py outcome` (RULES/hiring-steps.md).
   A mail that says a step was passed and names no next one: `track.py step <id> set <n> result=passed`.
   Each employer reply also gets its feedback line: `feedback.py add <id> invitation|rejection
   not_fit="<what did not fit, from the reply and the posting>"`. Example: `not_fit="payments domain; Kotlin"`.
4. Each message whose action is done, by any channel, gets the label `GMAIL_DONE_LABEL` (RULES.md, "Mail"): an
   answer sent on a booking page (read with `find` or `read_page`, short waits while its slots load:
   `../../references/chrome.md`, "Reading a page"), a form or a portal is recorded first (`track.py step <id> answered <n>
   link|form|portal`), then its tab closed. A reply waiting as a draft gets it on the run that finds the person's
   sent reply. A message whose task waits on the person gets `GMAIL_WAITING_LABEL` and its task item
   (`questions.py add task ... mail=<message id>`; RULES/hiring-steps.md, "Mail"); Waiting comes off when the Done
   label goes on.
5. An action held back (the task's text, a cost choice, the person's word needed) goes where the person sees it:
   `run.py held <own id> <kind> "<action>" why="<cause>" job=<id> employer="<name>"`, never a report line alone.
   Example: `run.py held local_ab12 booking "send the slots on Acme's booking page" why="your yes first" job=J7`.

## Employer check first

A first hiring step at an employer: its full employer check runs before any prep (/cenk-jobs:coordinate,
"Employer check"); the prep waits for its sync. Example: Acme invites to a first interview: the check runs, then
the prep.

## Prep notes

For each new step, in its step folder: `prep.md` (from the posting and the master record only), `cheat-sheet.md`
(the study sheet, read in the minutes before the call: keyword lines, facts, numbers, names of things; never
scripted sentences) and `keywords.md` (the keyword sheet for the call itself: the same blocks, a few words per line,
readable at a glance while listening or speaking). Example: `- 12 engineers, 3 teams` in the study sheet,
`- 12 eng / 3 teams` in the keyword sheet.

Before a call, `/cenk-jobs:cheat-sheet` shows `keywords.md` as one page beside the call, with no scrolling.

When the study starts, read `prep.md` again against the posting and the records as they are now, and correct it
first: a prep written days before goes stale. Example: a prep of 9 Nov names a CV version replaced on 12 Nov.

## Study and after a step

A study session or an after-a-step session reads `../../references/study.md` first: the study notes, studying
with the person, and what to record after a step.

Coding tasks and a theory quiz are a practice session's (`/cenk-jobs:practice`), never done here: ask the
coordinator to start one, with the step and the list of likely questions. Example: "Practice for Acme technical,
18 Nov 14:00: intervals, heaps, Kafka consumer groups."

## Report

The session ends with one line per step it handled, by company and role: the step and its date, what was booked,
drafted or prepared, and what waits on the person. Example: "Acme, Staff Engineer: technical interview 18 Nov
14:00, booked; prep notes ready. Waiting on you: send the reply draft." Before it, `run.py tabs`: each tab it
names is closed then and named in Problems. Then its Problems (RULES.md). Example:
"Gmail: the connector did not answer; Acme's invitation not read; read it in Gmail." Log it: `usage.py log prep ok`.

Its steps, outcomes and the log line, where it has several, go in one file of lines: `records.py apply <file>`.
Example: `step J7 add name="technical interview" date=2026-12-03 link=<url> mail=<message id>`.
A sub-session then writes its hand-off by `../../references/handoff.md` (a `draft` line per reply left as a draft,
a `weak` line per weak answer), checks it (`records.py apply <file> --check`) and sends the coordinator one line.
Example: `prep-acme-18nov: steps 1, drafts 1; handoffs/prep-acme-18nov.md`.
