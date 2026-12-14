# Standing sessions: Mail, Search and Apply

Read by the coordinator (/cenk-jobs:coordinate) at their set-up and at each report, by the scheduled run
(/cenk-jobs:schedule) at its start, and by each standing session at each turn. `RULES.md` wins over this file.
Since 0.94.0.

## Set-up, once

- Only in a turn the person started in the coordinator (a scheduled or message turn may not start a session): three
  sub-sessions, fresh, in the main folder, titled "Job search · Mail", "Job search · Search", "Job search · Apply".
  Each brief: this file, `${CLAUDE_PLUGIN_ROOT}/RULES.md`, the script path, the coordinator's `local_...` id.
- Each one recorded with its role: `sessions.py add <id> name=mail`, then `sessions.py set <id> role=mail` (search,
  apply). One row a role: a recreated session takes the role over. Example: `sessions.py role search` prints
  `local_ab12`.
- A standing session is never archived, never set done and never asked for a hand-off (`sessions.py
  stale-handoffs` leaves it out). It keeps its context; auto-compact keeps it usable (below).
- Told apart by role, keyed by the session id, never by title; its context too (0.98.0: cost.py opens the transcript
  whose id its own `sessions.py` calls stored on its row).

## The daily run

1. `sessions.py role coordinator`: the person's coordinator, by id, any title (0.94.1). `list_sessions` (archived
   included): that id, not archived, not itself; none recorded: the session titled "Job search coordinator", not
   archived, not itself. Found: one message to it, "Today's run: waking Mail and Search; their reports come to you."
2. That message delivered: `run.py start <own id> scheduled --coordinator <its id>`: no lock, no coordinator role.
   Not found or not delivered: `run.py start <own id> scheduled` (no `--coordinator`), and the run is the day's
   coordinator as before 0.94.0 (/cenk-jobs:coordinate); it wakes the standing sessions the same way, itself as
   the report address. It takes the title "Job search coordinator" and records its own id (`sessions.py set <own
   id> role=coordinator`) only when none is recorded or the list shows the recorded one archived; else (a message
   not delivered) it keeps the task's title ("Job search: weekday run"), never a row: never over the person's open
   coordinator.
3. `sessions.py role mail`, `search`, `apply`: each id, or `none`. Then one message each to Mail ("Today's mail
   step; your digest to <coordinator id>") and Search ("Today's run: search, screen, plan; report to <coordinator
   id>"). Apply is woken by the coordinator after Search's report.
4. A standing session gone (role `none`, archived in the list, or the message not delivered): the run does that
   step itself (the mail step, or the search, screen and plan), sends its digest or report to the coordinator, and
   puts a card for the person in Do now: `run.py held <own id> session "recreate the Search session"
   why="standing session gone"`. Never an apply: the run fills no form.
5. `cost.py context`: the coordinator's and each standing session's context. A line over the limit ("hand off",
   "over"): one problem row, `run.py problem <own id> context "search context 260k: over" do="say /compact in
   that session, or recreate it"`. Never blocks, never asks the person to type anything.
6. The waker ends there, with no `run.py finish`: the coordinator runs `run.py checks` and `run.py finish` with its
   own id (below), so the run's problems are logged in this run.

## The coordinator's turns

- A run the coordinator starts itself (the person's word, or a message, with no waker today): `run.py start <own
  id> by-hand` first, then the messages of step 3 above to the ids its `wake:` line names (Mail and Search),
  itself as the report address (0.95.0; seen 11 Dec: with no
  start row a held action logged no problem). Example: `run started 10:14 (by hand); ...`, then "Today's run:
  search, screen, plan; report to <own id>".
- Search's report (a message): `run.py checks <own id>`, the report's lines recorded (as a hand-off's), the
  Questions page and both pages refreshed, then one message to Apply with the day's jobs in the apply order.
  Nothing to apply: `run.py finish <own id> ok` at once.
- Apply's report: recorded, the pages refreshed, then `run.py finish <own id> ok|failed|stopped` and the report to
  the person (/cenk-jobs:coordinate, "Ending").
- Mail's digest: each line's `draft` task finished (below); the counts in the run's report.
- Each turn a message started stays short: records and messages only, no search, no form.

## Mail

Mail does the mechanical work; any judgement is a draft task the coordinator finishes. A problem Mail or Search
meets is logged into the coordinator's open run with its own id: `run.py problem <own id> mail "<what>"` (the row
keeps `by`; 0.97.0). Example: `run.py problem local_ab12 mail "Gmail search answered 0 of 3 labels"`.

| Mail | Mail | The coordinator |
|---|---|---|
| Receipt | `track.py received`, then Done | nothing |
| Rejection, closed post | `track.py outcome`, `feedback.py add`, then Done | nothing |
| A code or confirmation Apply needs | forwarded to Apply by message | nothing |
| Invitation, availability, booking link | Waiting, a `draft` task with the dates or slots | step, calendar, booking (`run.py held` when `interview` is in `ASK_FIRST`), then `close` |
| A question to answer, a reply to the person's mail | Waiting, a `draft` task with the answer | the final text, then `close <id> send` |
| Test, AI interview, portal message | Waiting, a `draft` task with the task line | the person's task (`questions.py add task`), then `close <id> done` |
| Matched, but no job-search mail | Read | nothing |
| Job alert from a sender no saved row names | left unread; one message to Search: add its row (0.98.0) | nothing |

- A `draft` task: `questions.py add task "<company>: <what>, draft for the coordinator" link=<the mail's link>
  kind=draft mail=<message id> [job=<id>] detail="<the draft>"`, with Waiting on the mail in the same step. The
  page shows it as "with the coordinator"; the dashboard leaves it out.
- The coordinator finds them with `questions.py list task kind=draft` and ends each with `questions.py close <id>
  done|read|send`, the mail's label changed in the same step (the printed line).
- The digest: one message per run to the coordinator: one line per `draft` task (id, company, kind), then the
  counts of what Mail recorded itself. Example: `t-acme-asks-for-slots | Acme | slots`, `recorded: 2 receipts, 1
  rejection, 3 read`.
- Mail reads LinkedIn messages in Chrome: its tabs follow `chrome.md`, "Tabs".
- Apply's two reads stay Apply's (a code within 15 minutes of its Submit; the confirmation search before a refill);
  Search's alert rows stay Search's.

## Sending

- A final text: the coordinator sends it to Mail by message. Mail makes the Gmail draft (`create_draft`), reads it
  back (`get_draft`), writes it to a file as one block (`To:`, `Cc:`, `Bcc:`, `Subject:`, `Attachments:` with the
  file names, a blank line, the body), runs `questions.py sha <file>`, and adds the task:
  `questions.py add task "Send <company> <what>" link=<the draft's link> kind=send mail=<message id> draft=<draft
  id> sha=<hash> [job=<id>]`. The mail stays Waiting.
- The person's yes: the task's Done on the Questions page, or their own words in the coordinator's chat recorded
  with `questions.py answer <id> done`. `record` or `answer` prints it under `send` and keeps the yes on the task;
  the coordinator messages Mail. Never another session's word, never the coordinator's alone.
- Mail sends only what `questions.py list task kind=send --approved` lists (the yes read from the record, not from a
  message), and only when a fresh `get_draft` gives the same hash: `send_message` with `draftId` (the draft as
  stored, files included), then `questions.py close <id> sent` and the mail labelled Done, Waiting off. Another hash
  (the person edited it): not sent, a new `send` task for the new text. A yes not sent yet stays in that list, so a
  gone Mail session loses none.
- Never sent by Mail: a mail that accepts an offer, a booking held by `ASK_FIRST` before its own yes.

## Context

- Auto-compact for the folder's sessions: `"env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "35"}` in the main folder's
  `.claude/settings.local.json`, set once by the person (the plugin never writes settings); 35 is a share of the
  auto-compact window. A running session takes it at its next start.
- `cost.py context` judges by size alone (`COORDINATOR_CONTEXT`): the coordinator and the standing sessions are kept
  for days.
