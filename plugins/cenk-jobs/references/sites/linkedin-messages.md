# LinkedIn messages: read in the person's Chrome, each run

Read by the run's mail step (/cenk-jobs:prepare, "Mail and calendar"), right after Gmail. No script reads LinkedIn.
Recruiters and hiring managers write there as often as by mail.

- Draft: none; nothing is typed into a message box, and nothing is sent.
- One tab in Claude in Chrome, the person signed in: `https://www.linkedin.com/messaging/`. A sign-in page is the
  person's step (the apply sign-ins' rule), in the run's first list, a task item with the tab left open: `run.py
  held <own id> "linkedin messages" "Sign in to LinkedIn in Chrome" why="a sign-in page" task=sign-in
  link=https://www.linkedin.com/messaging/`; the messages wait until they have signed in.
- Read the list with `get_page_text` or `find` (`RULES.md`, "Claude in Chrome"): each conversation's id (from its
  link, `/messaging/thread/<id>/`) and its newest message's time, as YYYY-MM-DDTHH:MM. Then one call:
  `linkedin.py messages <id>=<time> ...` prints `new <id>` for each one newer than the last handled.
- Open each new conversation; a message from a person (an invitation, a question, a rejection) is handled as a mail
  (`../../RULES/hiring-steps.md`, "Mail"): a step (`track.py step`), an outcome, a reply text as a draft the person
  sends. One whose task waits on the person (a reply only they send, a test, an AI interview) is a task item with the
  conversation's link (`questions.py add task "<who>: reply on LinkedIn" link=<the conversation's link>
  kind=message [job=<id>] [mail=<its notification mail>]`), its notification mail in Gmail, when there is one,
  labelled `GMAIL_WAITING_LABEL`. A sales or network message is left as it is; its notification mail gets
  `GMAIL_READ_LABEL`.
- Then `linkedin.py handled <id> <the newest message's time>` for every conversation read, one left as it is (a
  sales or network message) too, so the next run reads only newer ones. Example: `linkedin.py handled 2-AbC
  2026-12-01T09:30`.
- `linkedin.py wait` between two conversations (8 to 20 s).
- The tab closes once the last conversation is handled (`linkedin.py handled`), before the next step
  (`../chrome.md`, "Tabs"); a sign-in page is the held exception above.
