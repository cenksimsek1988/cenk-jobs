---
name: mail
description: "Job mail and calendar: reads invitations, tests, rejections and receipts in Gmail and LinkedIn, records and labels them, books slots, puts steps in the calendar, writes replies and sends them on the person's word. Use for 'check my job mail', 'any interview invitations?', 'book the interview', 'reply to the recruiter', 'maillerime bak', 'rispondi al recruiter'. Never accepts an offer."
---

# Mail and calendar

Read `../../RULES.md` first. Mail is read with the Gmail connector. Commands that record are in `../record/SKILL.md`, "What happened".

## The check

1. Note today's date: the check ends with it.
2. `mail.py query` prints one Gmail query. Take all its pages (`search_threads`), then read each new message whole (`get_thread`); a preview is not enough. After `pending:` come mails an earlier check left: read each by its id.
3. The query goes by words, senders and sites, so it can miss a mail. Look once more with only `-from:me`, its three `-label:` parts and the last 14 days, and open what looks like an employer or a recruiter.
4. LinkedIn messages: `../search/linkedin.md`, "Messages".
5. Spam, which the connector does not show: in the person's Chrome, `https://mail.google.com/mail/u/0/#spam`, senders and subjects since the last check. A job reply there: with `profilelib.py get cenk-jobs spam_replies` on `not_spam`, press "Not spam" on that one message and treat it as any other; on `list`, only name it.
6. Deal with each message: below.
7. `mail.py done <the date> <ids of mails you could not deal with>`. Not after a check that broke off: the next one then starts at the same day.

## Each message

Before you turn one into work for the person, read its whole thread and look for an answer they already sent.

| It is | Do | Label |
|---|---|---|
| A receipt, a rejection, a closed post | record it with the mail's day and `mail=<message id>` | Done |
| An invitation or a question about times | record the step; answer or book (below) | Waiting, then Done when it is answered |
| A test, a form, an AI interview, a page behind their sign-in | record the step with `due=`; `questions.py add task "<what>" link=<page> kind=test job=<id> mail=<message id>` | Waiting |
| A question from an employer or a recruiter | write the answer (below) | Waiting, then Done |
| A job alert | its new postings as `../search/SKILL.md`, "Find", 3 says; `searches.py done <id> <n>`. A sender no search names: `searches.py add "<site>" "<terms>" gmail="from:<sender>"` first | Read |
| An offer | tell the person at once. Accept, decline or negotiate nothing | Waiting |
| No job mail | nothing | Read |

- One of three labels on each message read, on the message and not the thread, so that a new reply shows up again: `cenk-jobs/Done`, `cenk-jobs/Waiting`, `cenk-jobs/Read`. Changing one is one call that adds the new and removes the old. Missing in Gmail: create it.
- Waiting always has something that waits: a task, a question, or a to-do on the job (`track.py todo <id> add waiting "<what the employer owes>"`).
- Archive, delete and mark nothing as read, and leave the person's own labels alone.
- A step that must be done within a day, or a code that runs out: tell the person at once, not in the report.

## Book and put in the calendar

With `CALENDAR=self` the person does this: record the day they give, nothing else. With `auto`:

- Their rules for times: `career.py get preferences.interview_scheduling`. Never on a day of `profilelib.py get cenk-jobs no_step_days`. Look at the calendar for those days before you offer or take a time.
- `interview` in `ASK_FIRST`: propose the time and wait. Else book it on the page, then `track.py step <id> answered <n> link`.
- An employer's invitation that is in the calendar already is used; make no second event. Else create one titled "Job search · Acme, technical interview", color 3, with the meeting link and `[job-search: <job id>]` in its text, and nobody invited. A deadline is an all-day event that blocks no time, with reminders three days and one day before.
- `track.py step <id> set <n> event=<event id>` ties the two. A moved step moves its event.
- An event is deleted only after a yes.
- No meeting link the day before a call: write to ask for it.

## Write and send

A reply speaks for the person: first person, their tone, short, the facts from the records. No pay figure, no reason or promise they did not give. Name the job by role and employer, not by a link.

1. Take the addresses from the message itself. An answer that would go to another address than the mail came from is asked about first.
2. `create_draft` with `replyToMessageId`, then read it back: recipients, links, text. With files: they are on the draft when the call succeeded; `update_draft` would drop them, so write a new draft and name the old one for the person to delete.
3. Show the person the whole text and every recipient.
4. It is sent on their yes to that text: `send_message` with the draft's id, once. A changed text is shown again. Without `send` in `ASK_FIRST`, a plain answer (times, a receipt, a document they asked for) goes without a question. An offer, a withdrawal, pay, or a statement about the person always waits for the yes.
5. Afterwards: `track.py step <id> answered <n> mail` when it answers a step, and the label Done.

In a run without the person: at most the draft, and a line in the report.

## End

In the daily run, go on there. Alone: refresh the pages, then say what came, by employer, what was recorded and what waits for them.
