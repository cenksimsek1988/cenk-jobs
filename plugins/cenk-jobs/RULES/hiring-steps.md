# cenk-jobs rules: hiring-steps

A part of `RULES.md`. Read to record an outcome, write a calendar event or handle job-search mail.

## Outcomes

| Category | When | Recorded as |
|---|---|---|
| no answer | sent, never answered (no step, no outcome), and its last word (the sent day, or a receipt mail's date) over 14 days ago | the run's `track.py no-answer --apply` (`run.py checks`, RULES/run.md); any answer moves it on as from pending; a newer receipt moves it back |
| rejected | the employer said no to the person | `track.py outcome <id> rejected <date> reason="..." mail=<message id>` |
| closed | the role closed, was filled or put on hold, or the person was late: not a rejection | sent: `track.py outcome <id> closed <date>`; not sent: `track.py set <id> closed` |
| declined | the person said no at some step | sent: `track.py outcome <id> declined <date> why=<ethics, relocation, pay or other>`, for ethics `category=` (example: `human_rights`); withdrawn: `outcome <id> withdrawn`; not sent: `track.py set <id> declined` |
| excluded | the employer rules exclude the employer | `track.py set <id> excluded` |
| skipped | the screen: the posting does not fit the rules | `track.py set <id> skipped` |

`PIPELINE` changes only by `track.py outcome`, `step`, `received` and `no-answer`, which check and log each write
(recordlib.py); a hand edit skips both. Examples: "the position has now been filled" is closed; "we will not
move forward with you" is rejected. `track.py outcome <id> rejected` refuses a reason that says filled, no longer
open, or the position (role, posting, vacancy, job) closed, cancelled, withdrawn or on hold (0.96.0): that is
`track.py outcome <id> closed <date>`.
- Each step has a kind (0.96.0): `call`, `interview`, `task`, `test`, `ai-interview`, `offer` or `other`, which the
  pages read. `track.py step <id> add ... kind=<kind>`; with no `kind=` the step takes it from its name once and
  prints it. Example: `J1 step 2: Online assessment (test), 2026-12-22`; "Coffee" is `other`: set it with `step set
  <n> kind=`.
- Each held step has a result (0.104.0): `waiting` once it is done, `passed` when a next step is added, `failed` (the
  last held one) on a rejection; the script writes it and says so. A mail or the person says it and no next step came:
  `track.py step <id> set <n> result=passed`. No result: not known, never guessed. Example: `J1 step 1 Phone call:
  passed`.

## Calendar

Every job-search event carries the category: color `CALENDAR_COLOR` (3 = Grape) and, on events the person owns, the
title prefix `CALENDAR_PREFIX` ("Job search · ").
- A company's invitation already in the calendar: only set its color (`update_event`, `notificationLevel` NONE).
- Otherwise create the event (a deadline: all-day, free, reminders 3 days and 1 day before), with the job id and
  step in the description (`[job-search: <id> step <n>]`).
- Every event the person owns holds the step's own link (meeting, test, booking, interview page) and the email's
  Gmail link; the same two and the event's id go into the step: `track.py step <id> add name="Interview"
  date=<date> time=<HH:MM> link=<url> mail=<message id> event=<event id>` (or `step <id> set <n> event=...`).
  With `CALENDAR=auto`, `run.py checks` names each step with a confirmed date and time from today on and no event
  recorded: a line, a problem of the run and Claude's to-do "calendar event for step <n>", which `event=` takes
  out. Look the step up in the calendar by its link first and record that event's id; create one only when none
  holds it. Example: a call booked on 30 Nov, held on 1 Dec, never in the calendar.
- An online interview without a video link: draft a request for it to the recruiter the day before (a draft).
- Each run, compare the category's coming events with the records: `export_dashboard.py --check --calendar
  <events.json>` prints a `calendar:` line for each event of an ended job, each coming step with no event on its
  date and each time that differs. A line printed earlier the same day is not printed again; `--all` prints every
  line. Example: `check: 6 mismatches (0 new, 6 unchanged)`. An event is a job's only by its tag or by its id on a
  step, never by a company in its title: one with neither is named (`calendar: <day> "<title>" names no job ->
  ...`); record its id on the step. An event of an excluded or withdrawn employer,
  or an invitation the person declined that still has the color, is named to the person; after their yes, an event
  they own is deleted and an invitation loses its color. Example: Acme was excluded on 12 Nov; "Job search · Acme
  interview" on 18 Nov is named.
- A date an employer proposed and nobody confirmed is a step added with `proposed=yes`: Hiring steps reads
  "Proposed", and it is no task in Do now. Confirmed: `track.py step <id> set <n> proposed=no` (with `date=` and
  `time=` when they changed). Example: a recruiter offers a call on 18 Nov at 10:00 and the person has not answered.
- A step whose date the employer has not set (slots asked) is added with `proposed=yes` and no date: never a
  made-up date. The date the employer confirms goes in with `step set <n> date=<day> time=<HH:MM> proposed=no`.
  Example: `track.py step J7 add name="Interview" proposed=yes` reads "Proposed, no date yet".
- A past step that never took place: `track.py step <id> not-held <n> [<date>]`: its date kept, the process open
  for a new date. `set <n> <key>=` with no value takes a key out (a hand edit's `feedback=` too).
- A deadline event follows its to-do or step: a new due date moves it; a step marked done, or a to-do removed,
  removes it.

## Mail

Drafts (a reply, a withdrawal, an application by email), each one a draft until the person's yes on it:
- A posting is named by company, role and its reference, never by a link: the Gmail connector rewrites the links in
  a draft. Example: "the Engineering Manager role at Acme (ref. 1234)".
- After `create_draft`, read the stored draft back (`get_draft`) before telling the person it is ready: every link
  it holds (a signature's, a booking page's) as written, and every file the text calls attached really attached.
- A draft with files is never changed with `update_draft`, which drops them: make a new draft and name the old one
  for the person to delete.

Every job-search mail the plugin reads gets exactly one Gmail label (0.94.0), so a mail with none was never read by it
and is the person's to review:
- `GMAIL_DONE_LABEL` (default `cenk-jobs/Done`): handled, its record written.
- `GMAIL_WAITING_LABEL` (default `cenk-jobs/Waiting`): waits on the person or the coordinator, with its task item.
- `GMAIL_READ_LABEL` (default `cenk-jobs/Read`): read, nothing to do: a job alert once its postings are in the
  tracker (search), a matched mail that is no job-search mail (Mail), an emailed code once used (apply).
- One label: a change puts the new one on and takes the old one off in the same step (`update_message_labels`).
  Example: a `send` task done: Waiting off, Done on.
- The standing Mail session reads the mail; a mail that needs a judgement gets Waiting and a `draft` task at once,
  which the coordinator ends with `questions.py close` (`../references/standing-sessions.md`, "Mail").
- Sending: a final text is a Gmail draft and a `send` task (`draft=`, `sha=`); the Mail session sends it only after
  the person's yes on that task and only when the draft read back gives the same `questions.py sha`
  (`../references/standing-sessions.md`, "Sending"). Never a mail that accepts an offer.
- Done: the step is booked and in the calendar, a deadline is in the calendar, a rejection, closed post or
  receipt is recorded, or the person's reply is sent (the thread has their sent reply after it).
- A message read whose task waits on the person (a sign-in, a reply only they write, an AI interview, a test; a
  LinkedIn message's notification mail too) gets `GMAIL_WAITING_LABEL` (default `cenk-jobs/Waiting`) and its task
  item on the Questions page in the same step: `questions.py add task "<what>" link=<its page> kind=<kind>
  mail=<message id> [job=<id>]` (RULES/questions.md). Done only when the task is truly finished, whatever way it was
  answered (a mail, a booking link, a form, a portal): the Done label on and Waiting off (`unlabel_message`) in one
  step, from the item's Done (`questions.py record`: its "finish" line) or the done action seen in the thread.
  Example: a recruiter asks for an AI interview: the mail labelled Waiting, `questions.py add task "Take Acme's AI
  interview" link=https://example.com/ai/7 kind=ai-interview mail=18c2b job=J7`.
- Done by any channel: an answer that went out by a booking page, a form or a portal, not a mail reply, is
  recorded on its step, `track.py step <id> answered <n> link|form|portal|mail [<date>]`; then the message gets the
  label. Example: slots sent on the booking page: `track.py step J7 answered 1 link`, the thread labelled.
- An automatic receipt of an application ("we received your application"), from the employer or its job site:
  `track.py received <id> <the mail's date> mail=<message id>`, the mail's own date, never the day it is read; the
  No answer count starts again from it. Example: a receipt of 10 Nov read on 12 Nov: `track.py received J7
  2026-11-10 mail=18c2a`.
- A message readable only after a sign-in (a portal's "you have a new message"): open it in the person's
  signed-in Chrome in the same run and act on it, its tab closed once the message is recorded; when that cannot
  happen, an Urgent to-do with its link (RULES/urgent.md). Example: an employer portal's interview invitation.
- Not done: a reply draft not sent yet, a CAPTCHA, a sign-in or an answer only the person can give. The message
  gets the Waiting label and its item (above), never the Done label.
- Label the message (`label_message`), never the thread: a new reply in the same thread arrives unlabelled.
- Search for work with the one query `searches.py mail-query` prints (0.98.0): the three labels left out, `after:`
  the later of `GMAIL_SINCE` and the day before the last completed check started (0.99.0; the day before: Gmail
  reads the date as Pacific time, 0.101.0), and any of the keywords, the
  alert subjects ("job matches", "new vacancies", "new offers", "job alert", "jobs for you"), each saved alert row's
  sender and each login site's domain. Its `pending: <id> ...` line: the mails an earlier check left, whatever their
  date, each read by its id (`get_message`). Every job-search mail without a label since then is handled; a
  Waiting message is followed by its item, and a new reply in its thread comes unlabelled. Example:
  `-from:me -label:"cenk-jobs/Done" -label:"cenk-jobs/Waiting" -label:"cenk-jobs/Read" (interview OR ... OR
  subject:"job alert" OR from:jobalerts-noreply@linkedin.com OR from:greenhouse.io)`. Seen 1 Dec 2026: two rejections
  a week old stayed unlabelled; 14 Dec 2026: alerts from senders with no row stayed unread.
- A completed check: `searches.py mail-done <the day it started> <the ids it left unlabelled>` (0.99.0; Cenk, 15
  Dec 2026: each check starts where the last one ended; the pending set is replaced). Stored in the searches file's
  `mail` (`last`, `at`, `pending`). It prints `pages behind`: both pages are refreshed after every check, also one
  that recorded nothing (0.101.0; RULES/run.md, "Dashboard"). A check that stopped records nothing: the next one starts from the same day.
- Spam and Trash (0.106.0; seen 17 Dec 2026: an application reply sat in Spam): the Gmail connector never shows
  them (`in:spam` finds nothing), so each mail check opens them in the person's signed-in Chrome (its tab closed
  once both are read and acted on), main account
  (`https://mail.google.com/mail/u/0/#spam`, then `#trash`), and reads the senders and subjects since the check's
  `after:` day. A job reply there (an employer, a recruiter, a hiring system or a job site, about an application,
  an interview or a test): with the setting `spam_replies` `not_spam` (the default; `profilelib.py get cenk-jobs
  spam_replies`), "Not spam" on that message alone, then it is handled as any mail by the connector, and the digest
  names it (`from Spam: 1, Acme`); with `list`, the digest names it and nothing moves. One in Trash is only named in
  the digest. Every other message there stays; no Gmail filter is made. Chrome not reachable: the digest says
  `Spam not read: <why>`, and the next check reads it.
- A job-alert mail from a sender no saved row names: left unread for Search, which adds its row (`searches.py add
  <site> "<query>" alert=yes gmail="from:<sender>"`) and screens its leads in the same run.
- Gmail's list shows a thread with the label when any of its messages has it; a new reply shows there as unread.
- Gmail's search lags new mail by minutes: before calling a receipt or a code missing, search again after a minute,
  or read the known thread (`get_thread`).
- Setup creates the three labels (`create_label`, purple; parents are created with it). One missing at a run:
  create it.
- The mail connector is down: read and label the mail in the person's signed-in Chrome instead (its tab closed
  once the labels are on), say so, and keep
  asking for the reconnect. Search `-label:<GMAIL_DONE_LABEL> -label:<GMAIL_WAITING_LABEL> -label:<GMAIL_READ_LABEL>`, no date window; to
  label, tick the handled rows, open
  the Labels menu, type the label, press Enter. A mail's snippet can show a one-time code: mask every code in what
  is printed. Example: `security code: ******`.
