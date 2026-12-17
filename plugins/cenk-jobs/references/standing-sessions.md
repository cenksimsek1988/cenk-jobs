# Standing sessions: Mail, Search and Apply

Read by the coordinator (/cenk-jobs:coordinate) at their set-up and at each report, by the scheduled task's session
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

The scheduled task's session does no job-search work: no mail, no search, no form (Cenk, 15 Dec 2026). It only
messages the coordinator, which starts the run and wakes Mail, Search and Apply, as when the person asks.

1. `sessions.py role coordinator`: the person's coordinator, by id, any title (0.94.1). `list_sessions` (archived
   included): that id, not archived, not itself; none recorded: the session titled "Job search coordinator", not
   archived, not itself. Found: one message to it, "Today's scheduled run: start it (run.py start <your id>
   scheduled) and wake Mail and Search."
2. Delivered, or queued behind that session's own work (not held for its person):
   `run.py wake <own id> <its id> delivered`, and the session ends. Example: `woke local_cd34: it starts today's
   run and its sessions; this session does nothing else`.
3. Not found, not delivered, held or refused: `run.py wake <own id> <its id|none> refused "<what the app said>"`.
   It writes `handoffs/run-<YYYY-MM-DD>.md`, which the coordinator's next `run.py turn` names (`handoffs: 1 waiting
   (run-2026-12-15)`) and its handoff check records, and one Questions page item, "open your job-search
   coordinator", so the person sees it unasked; then the session ends. It takes no lock, no title and no role.
   A held or refused message is a session in another permission mode (the app holds such a message for that
   session's person, or refuses it): the fix, `run.py wake`'s `fix:` line, is the task's permission mode equal to
   the job-search sessions', set by the person in the app's Scheduled tasks; the plugin never sets it.
4. The coordinator, on that message: `run.py start <own id> scheduled`, then its `wake:` line: one message to Mail
   ("Today's mail step; your digest to <coordinator id>") and one to Search ("Today's run: search, screen, plan;
   report to <coordinator id>"). Search starts with the daily sign-in check (/cenk-jobs:search, step 2). Apply is
   woken after Search's report.
5. A standing session gone (role `none`, archived in the list, or the message not delivered): the coordinator does
   that step itself (the mail step, or the search, screen and plan), and puts a card for the person in Do now:
   `run.py held <own id> session "recreate the Search session" why="standing session gone"` (a turn a message
   started starts no session). A message a standing session did not accept: one problem row, `run.py problem <own
   id> wake "search did not accept the run's message" do="give the job-search sessions one permission mode"`.
   A digest or report the coordinator did not accept: Mail or Search writes it as a handoff,
   `handoffs/mail-<YYYY-MM-DD>.md` or `search-<YYYY-MM-DD>.md` (references/handoff.md's lines); the coordinator's
   next `run.py turn` names it.
6. `cost.py context`: the coordinator's and each standing session's context. A line over the limit ("hand off",
   "over"): one problem row, `run.py problem <own id> context "search context 260k: over" do="say /compact in
   that session, or recreate it"`. Never blocks, never asks the person to type anything.

## The coordinator's turns

- A run the coordinator starts itself (the person's word, or the scheduled task's message): `run.py start <own
  id> by-hand|scheduled` first, then the messages of step 4 above to the ids its `wake:` line names (Mail and Search),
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
| A job reply in Spam or Trash (Chrome, 0.106.0) | Spam: "Not spam" by `spam_replies`, then as above; named in the digest | nothing |

- A `draft` task: `questions.py add task "<company>: <what>, draft for the coordinator" link=<the mail's link>
  kind=draft mail=<message id> [job=<id>] detail="<the draft>"`, with Waiting on the mail in the same step. The
  page shows it as "with the coordinator"; the dashboard leaves it out.
- The coordinator finds them with `questions.py list task kind=draft` and ends each with `questions.py close <id>
  done|read|send`, the mail's label changed in the same step (the printed line).
- The digest: one message to the coordinator after every mail check, also one that recorded nothing (0.101.0): the
  line `searches.py mail-done` printed (`mail check: 2026-12-15 recorded; 0 pending`), then one line
  per `draft` task (id, company, kind), then the counts of what Mail recorded itself. Example: `t-acme-asks-for-slots | Acme | slots`, `recorded: 2 receipts, 1
  rejection, 3 read`.
- Mail's check: `searches.py mail-query` (its `pending:` ids read by id), and at its end `searches.py mail-done
  <the day it started> <the ids left unlabelled>` (0.99.0). Mail renders and publishes no page: the coordinator does,
  at the digest.
- Mail reads LinkedIn messages, and Gmail Spam and Trash (RULES/hiring-steps.md, "Mail"), in Chrome: its tabs
  follow `chrome.md`, "Tabs".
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
