---
name: apply
description: "Apply to planned jobs in the person's Chrome: fills each form from their records with the right CV and the prepared letter, submits by ASK_FIRST and records it. Use for 'apply to these jobs', 'send the applications', 'candidati per me', 'başvuru yap'. Stops at codes, CAPTCHAs, passwords, essays."
---

# Apply: fill, review, send

Read `../../RULES.md` first: never an ID number, password, verification code or CAPTCHA; optional consents off, a
required one only by `consent.required_to_apply`; open free-text questions stay the person's. The standing Apply
session applies the jobs the coordinator's message names and reports to it by message
(`../../references/standing-sessions.md`). Read `../../RULES/urgent.md` and `../../RULES/questions.md` when a form
waits on the person, and `../../references/drafts.md` before a drafted answer (`draft_answers` `true`) or a form's
question on AI.

## Before filling

- `run.py limit <own id> <percent>|none` first and before each further batch (RULES/run.md, "The week's plan limit"):
  on `interview preparation only`, the application in hand is finished and no new one starts.
- First `track.py regrade --apply` (no model): a fit graded before today's fit rules is never sent; one that is a
  skip now is skipped with its reason (an other-language role, a hard gap). A "held:" row (the person is working on
  it) is not sent before the person answers about it (the plan skill, step 1).
- Check the posting is still open and its link lands on the employer's own form (RULES.md, "Links"). The site's
  own note is the file in `../../references/sites/` named after the site (example: `greenhouse.md`; a talent
  marketplace: `marketplaces.md`): the applier reads it; the session names it in the brief. A site that asks for
  its own profile first (Indeed, MyGreenhouse): `../../references/platform-profiles.md`.
- The letter is the one the funnel prepared (`track.py brief <id>`: its `letter:` line); the funnel writes one only
  for a form whose fields it read with a letter field, and with `LETTERS=always` for a form it could not read
  (an open posting with an apply link; never Easy Apply). A job without one gets it now, only when the open form
  shows a field, by `LETTERS`: `asked` (the default) a cover-letter field (many have none: often Workable,
  Rippling, HiBob, Ashby, Lever, Easy Apply); `always` also a file field that takes one; `never` none. An
  application by email counts as a letter field. Its PDF is built on the day it is sent
  (`../../references/filling-session.md`).
  Each essay question goes to the Questions page before filling.
- Check the employer again if the last check is old (`employer.py check "<name>"`).
- Before telling the person a job "only needs a yes", `records.py show <id>` (its status and hiring process, one
  call): a job already sent or rejected needs nothing. Example: a form marked ready whose job was rejected two days
  earlier.
- Before advising a value for a select field, read the field's own option list; the board's question API gives it
  without touching the form. Example: a count of 3 is no option where the list starts at 5.
- A job's prepared answers go stale after the person's later answers: fill the newer answer from the records and
  correct the prepared answers with it. Example: the prep says 6 years of Java, a later answer says 8: fill 8 and
  update the prep.
- Years of experience (in total or of a skill) have one source: the master record's
  `form_answers.years_of_experience` line (at schema 2 `answers.years_of_experience`; example: "Java 9, Spring 7,
  total 12") and its per-skill answers `years_<skill>`, read for every form (the brief's `years:` line); never
  counted from the dates per job. A skill neither names goes to the Questions page as its own key (`questions.py
  add fact ... key=years_<skill> --new-key`; example: `years_kotlin`), never `years_of_experience` (0.97.0; seen 13
  Dec 2026: a new question on that key overwrote the line).
- The person must be signed in to the site: sign-ins are asked in one round, after every application that needs
  nothing from the person (RULES.md, "Apply order"). Ask them to tick "Keep me signed in" or "Remember me" where
  the site offers it, and to keep Chrome's "clear cookies when you close all windows" off. A sign-in that expired
  before its site's turn is asked again in the last list. Once the person is signed in: `track.py signed-in
  "<site>"`, which frees the jobs waiting on it. Example: `signed-in Acme Careers: 2 jobs back: J7 pending, J9
  found, 2 to-dos removed`.
- Every fitting role at one employer is applied to at the same time: never wait for one application there to
  finish before sending the next. An employer that states an application limit (its careers page or form: "up to
  3 applications in 60 days"): count its sent jobs in that window, apply to the best-graded roles within it, and
  record each role left out: `track.py end <id> employer-limit "" "<employer>'s limit: 3 applications in 60
  days"`. Save the
  limit on the employer with its window in days (`employer.py limit "<employer>" 3 60`): while its jobs sent in
  those days reach it, the search leaves its other roles out and `track.py sync` holds them ("held: <id> |
  <employer> | ... (its limit)"). A limit with no window stays until `limit "<employer>" 0`.
- Before the first applier starts: `tabs_context_mcp` with `createIfEmpty`, so the session's Chrome tab group is
  there; an applier started with none stops at once (seen 2 Dec 2026) and may not make it (`../../references/chrome.md`,
  "Tabs"). While one is still to start, a blank anchor tab keeps the group, never a job's page.
- Every form is filled by a `cenk-jobs:applier`, a single one too. The session opens no form itself: it builds the
  briefs, starts the appliers (at most `APPLY_PARALLEL` at once, default 2, never two on one site), records each
  returned block, and handles what an applier returns as `needs-person`. A step only the person can do live (a
  code, a sign-in, a CAPTCHA) is done in the applier's held tab; every other tab is closed by the applier as its
  work ends. Example: three jobs on three sites: three briefs, two appliers at once, the third when one returns.
- The brief is a file: `track.py brief <id> --out <dir>` writes `<dir>/<id>.txt` (every prepared answer whole, the
  `filling:` line with the first name for tab titles, the letter's text file, the name, email and phone a form
  asks for); add the CV and letter copies and the site's note, and give the applier the file's path. The file
  never holds a guarded or private value: the session types those in the held tab, or sends one to its applier
  for the field that asks.
- An exit 1 with `no brief: <id> ...`: that job is not sent.
  - `is the same offer as R1 (applied ...)`: `track.py end <id> repost R1`. The person's yes in the chat: `offers.py
    answer <id> again R1` (apply to it again: recorded as `repeat_of` when sent) or `another R1` (it is another job);
    then brief again. One ended already goes back first: `track.py set <id> pending`.
  - `may be the same offer as R1 (applied ...)`: it waits on its question.
  - `... as J4, whose brief is out`: send or end J4 first, then brief again.
- An applier writes no record: this session records each block as it returns, one at a time ("After each
  submission"). Several forms on one site (example: Easy Apply): one applier for the batch, resumed with the next
  posting's brief (`SendMessage` to its id) once its block is recorded.

## Filling

The session's part is in `../../references/filling-session.md`: read it before the first brief. What an applier
does on a page is in `../../references/filling-applier.md`, which the applier reads, not this session. A page the
session reads itself (a posting, a confirmation): `find` or `read_page` (`filter: interactive`, `max_chars` 5000;
RULES.md, "Claude in Chrome").

## Sending

- `send` not in `ASK_FIRST` (`choices.py show`): submit every form whose answers all come from the person's
  records, then report; a form that sends a one-time code on Submit is filled and held before Submit, and its
  Submit goes in the last list (RULES.md, "Apply order"; `../../references/filling-session.md`).
- `send` in `ASK_FIRST` (or the older `APPLY_MODE=review`): stop at the review page; submit after the person's
  go-ahead for that job or batch.
- `APPLY=list`: no form is filled; the fitting jobs are listed with their links.
- A form left filled at the review page for the person: the applier read it back; then the tab's title and
  the question both say that Submit sends the form as it is now (example title: ">>> Jane: Acme review, Submit
  sends it <<<"), with its plain link and the site's draft fact (`Held:` in `filling-session.md`), and its to-do with
  the tab's page as its link (`../../references/chrome.md`, "Tabs": a held tab). A change asked later
  waits until the person confirms they have not pressed Submit. After a
  go-ahead, read the page first: a form already sent is recorded as sent, never changed.
- If the permission check refuses a submit click: it is the person's step (`../../references/filling-session.md`);
  try no other way.
- A posting that applies by email: a draft to the address the posting names, the role and its reference in the
  subject, the CV and the letter PDF attached, by the draft rules (RULES/hiring-steps.md, "Mail"); the person sends
  it. Recorded as submitted once the sent mail is in the thread. Example: "Application: Engineering Manager (ref.
  1234)".
- `EMAILED_CODES=on` (`choices.py show`): after a Submit that emails a code or a confirmation link, this session reads
  it in Gmail (the site's own sender, within 15 minutes, this form only) and types it in the held tab or opens it,
  then labels that mail `GMAIL_READ_LABEL` (RULES/hiring-steps.md, "Mail"). A sign-in or sign-up code, a CAPTCHA and
  a password stay the person's.
- After each submission: `track.py sent <id> cv=<variant> letter=<path> "<what was sent>"`; a form without a
  letter field: `letter=none`, so its folder lists no prepared letter. A long text is cut, never refused. Example:
  `track.py sent J7 cv="Backend Lead" letter=none "sent on Greenhouse"`. Then `fetch_jd.py
  <id>` for every job sent, while the posting is live (the next reply analysis reads it), `build_app_folders.py`, and the dashboard refresh.

## Report

- The session's writes, where it has several, go in one file of lines: `records.py apply <file>` (`records.py
  --help apply`). Example: `set J7 submitted "sent" cv=<path> letter=none`, then `log apply ok "2 sent"`.
- A sub-session then writes its hand-off by `../../references/handoff.md` (a `held` line per form left in a tab,
  an `ask` line per open question), checks it (`records.py apply <file> --check`) and sends the coordinator one
  line. Example: `apply-acme: sent 2, held 1, asked 1; handoffs/apply-acme.md`.
- A report to the person: one block per job, by company and role: status (submitted, ready at review,
  needs-person and which field, closed, failed), the CV and letter sent, the fields answered by name (a value only
  from the master record's form answers; never a profile, private, guarded or pay value), the next step seen.
- Before the report, the end step (`../../references/chrome.md`, "Tabs") only checks: each applier closed its tab as
  it returned, a confirmation tab right after its Submit, the session's own as each piece ended. The session's tab
  list, each applier's `tab:` line added, and `run.py tabs`: a tab it names is closed then and named in Problems;
  the report names each held tab with its link and each stray. Example: `Stray tab: "Senior Engineer - Acme",
  acme.example`.
- Then its Problems (RULES.md). Example: "fill: Acme's Workday form timed out twice at the review page; held in its
  tab; press Submit there."
- Log it: `usage.py log apply ok "<n sent>"`.
