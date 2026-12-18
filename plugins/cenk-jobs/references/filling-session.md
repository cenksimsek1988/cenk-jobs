# Filling a form: what the session does around its appliers

Read by a session that applies (/cenk-jobs:apply). Every form is filled by a `cenk-jobs:applier`, a single one
too: the session opens no form itself. It builds the briefs, starts the appliers, records what each returns, and
does the steps below. What an applier does on the page is in `filling-applier.md`. `RULES.md` wins over both.

## Before an applier starts

- Read the employer's own posting page (`fetch_jd.py`): its location and remote terms win over a job board's
  "remote" label, and a place outside the person's places stops the job (skipped, "on-site per the employer's
  page"). Example: a board says "Remote", the employer's page says "Hybrid, Berlin".
- Build the letter on the day it is sent (`make_letter_pdf.py --company .. --role .. --body <body file> --variant
  "<CV variant>" --out-dir <letter folder>`), and copy it and the CV the plan chose into the session's scratchpad:
  Claude in Chrome `file_upload` reads only files this session may read. The brief names both copies.
- A site's own profile (Indeed, MyGreenhouse) is no form: `platform-profiles.md`, its pay fields by `pay_on_profiles`.
- The brief is a file: `track.py brief <id> ... --out <dir>` writes `<dir>/<id>.txt` (every prepared answer whole,
  the letter's text file, the contact values a form asks for); the applier gets its path. It never holds a guarded
  or private value.
- An exit 1 with `no brief: <id> ...`: that job is not sent (`apply`, "Before filling").
- An applier returns `applied before: <number>`: close the tab; `track.py end <id> repost <the job in brackets after
  the number in the brief>`; with only the site's words, ask the person which job it was.
- Every answer comes from the master record, and the person's own facts from their profile (`profilelib.py get
  <key>`): a health, family or identity answer only from `private.<key>`, read by the session that fills the form,
  never handed to a screen-and-prepare agent; to its own applier only in the message for the field that asks.
  Anything they do not answer goes to the Questions page
  with the job that needs it (`questions.py add`, RULES.md "Questions for the person").
- Years of experience, in total or of a skill: only the master record's `form_answers.years_of_experience` line
  (at schema 2 `answers.years_of_experience`; example: "Java 9, Spring 7, total 12") and its `years_<skill>`
  answers; a skill neither names is a question for the person under its own key `years_<skill>`, never a count.
- A written answer (essay, motivation) is built only from the records; only a missing fact is asked. A number the
  person recalled with no record behind it never goes into one. An employer's AI rule (its posting, its form, its
  page on AI in hiring) is followed: Claude does only what it allows, and the job waits for the person, also when
  essays are "auto".
- A contractor pay field, from the person's rates and day counts in their records, by the contract's length: one
  year or longer, the day rate x the working days of a year / 12 for a month; about six months, the day rate x the
  working days of a month; no length, or only some hours a day, the hourly rate x the posting's hours. Always
  round up. Example: 500 a day, 220 working days, 12 months: 500 x 220 / 12 = 9,167 a month, typed 9,500.
- A current-salary field (present or last pay; 0.99.0): `profilelib.py get cenk-jobs current_salary`.
  `pay_rule` (default): the pay rule's figure. `last_salary`: the master record's `preferences.pay.last_salary`, in
  the field's period first (a year is 12 months, a month 21 working days, a day 8 hours), then `fx.py <amount>
  <from> <to> --per <period> --on <until> --step 100`: the rate of the month the role ended, rounded up to a
  multiple of 100 (Cenk, 15 Dec 2026). No `until`, or no rate for it: today's rate, said in the answer's note. No
  such figure: a question to the person. Never on a CV, letter or shared document.
- Every pay figure typed into a form, current pay included, is rounded up until its significant part ends in 0 or 5
  (the one exception: a `last_salary` figure, a multiple of 100 by `--step 100`, above. Example: 4321 EUR a month ->
  4400, not 4500):
  the figure counted in its currency's salary unit (thousands a year, hundreds a month, tens a day, ones an hour;
  others where that currency counts otherwise, `paylib.py`: TRY thousands a month too, JPY ten thousands), rounded up
  to a whole number, then up to the next one ending in 0 or 5.
  `fx.py <amount> <from> <to> --per year|month|day|hour` prints it after "typed:", the same currency twice too
  (no rate); its line is the answer's note, and the brief carries the typed figure. Examples: `fx.py 87920 USD USD
  --per year` -> 90000; 6667 EUR a month -> 7000; 14700 EUR a month -> 15000; 220000 TRY a month stays 220000. In
  another currency at the day's ECB rate: `60000 EUR a year = 64872 USD; typed: 65000 USD (ECB 1.0812, 2026-11-19)`.
  The amount goes in without a thousands mark: one mark followed by three digits is refused, exit 2 (`fx: 6,667 can
  be 6667 or 6.667: write it without a thousands mark`); run it again with the digits alone (`6667`).

## What an applier returns

- A guarded item (date of birth, street address, references, criminal record, relatives at the company, health) or
  a private answer (`OPTIONAL_FIELDS=fill`: gender, demographic and EEO fields from `private.<key>`): the session
  reads the value from the profile and types it into the applier's held tab, in the form's own field, or gives it
  to that applier in the message that resumes it, for that field only; never invented, never in a file (the
  brief's file too), a hand-off or a message to another session. Example: `profilelib.py get person.birth_date`.
- A letter field and no prepared letter: write one now, unless `LETTERS=never` (an application by email counts as a
  letter field), then resume the applier with its copy.
- A bot check: `logins.py set "<site>" blocked "<what it shows>"`, asked in the sign-in round; once the person
  passes it in the same Chrome profile, try again there.
- A pay band only the form shows, more than 10% under the pay rule's figure, is a hard pay gap: `track.py end <id>
  pay-band "<range>"`, so the same offer, posted again, is not screened again until it asks for
  something else.
- A pick above the evidence, or a hypothetical question: say so to the person in plain words before an option is
  proposed. Example: "How comfortable would you be doing that tomorrow?" asks how ready the person is, not for a
  meeting tomorrow.

## A form that waits on the person

- Stop on that page and put the field in Do now (RULES.md, "Honesty and what Claude never does"). If the step
  expires (an emailed or SMS code, a CAPTCHA, a Submit waiting for their yes, a sign-in page), send one
  notification in its round of the apply order (`RULES/urgent.md`), "At your PC:" or "From your phone:", and keep
  the tab open, its to-do's link the applier's `link:` (`chrome.md`, "Tabs": a held tab). A Submit answered by "The
  captcha is invalid." means an invisible CAPTCHA ran: a CAPTCHA stop.
- With `EMAILED_CODES=on`: the code or confirmation link an application's own site emails for the form just
  submitted, read in Gmail from that site's sender within 15 minutes, is typed in the held tab or opened by the
  session. A sign-in or sign-up code stays the person's.
- A site that sends a one-time code on Submit (example: Greenhouse's emailed security code): everything is filled
  and the form stops before Submit. Its Submit is in the last list of the apply order (RULES.md), pressed while the
  person is active (they wrote in any job-search session in the last 15 minutes) or has said they are at the PC;
  the code request is then passed on at once ("At your PC: type the code Acme just emailed"), or, with
  `EMAILED_CODES=on`, the session types it.
  Keep-alive while it waits: a second tab on the same site, reloaded every 10 minutes for at most 2 hours; never the
  form's own tab; closed when the form is sent, its wait ends or the 2 hours pass. A public form without a sign-in
  gets none (a reload clears it): say so and name the refill time.
  Example: "This form has no login: if the tab closes, I refill it in about 5 minutes."
- A held tab is found by its title, never by a link (a link opens a fresh, empty copy): tell the person to use
  Chrome's tab search (Ctrl+Shift+A) for `>>> <first name>: <company> <action> <<<`.
- Every held form is named the same way in the question and its to-do, as a `Held:` line: the tab title,
  the plain link as text marked "open in Chrome" (for when the tab is gone), and the site's draft fact (its site
  note's "Draft:" line). Example: `Held: ">>> Jane: Acme review, Submit sends it <<<", https://acme.example/apply/12
  (open in Chrome), the site keeps a draft: no`. The hand-off holds the same three as a `held` line (`handoff.md`).
  A session holding one (`sessions.py` `tab=yes`) is never stopped, ended or archived: its tab group would go with
  it.
- A Submit click the browser tool refuses is the person's step: name it with its plain link and the draft fact
  (`Held:` above). Never another way: no Enter key, no script click, no `submit()`, no copy of the form in another
  tab.
- A form held for the person's step (a code, a CAPTCHA, a sign-in) is also a task item with its link (`run.py held
  ... task=<kind> link=<the form>`; RULES/run.md, "Problems and what a run holds back"), saying "do it tonight, or it
  is filled again": held tabs do not survive the night (seen 2 Dec 2026: the tab group gone the next morning).
- A held form outside the group (`tabs_context_mcp` misses it, the tab list still has it): the person's task to put
  it back, and the anchor tab that keeps the group (`chrome.md`, "Tabs", 0.100.0); never filled again while that task
  is open.
- A held form whose tab is gone, before filling it again: search Gmail for the employer's or its hiring system's
  confirmation since the form was held. Found: `track.py set <id> submitted "<the confirmation>"`, no refill. Not
  found: the next run fills it again from the records, with no question (its answers are recorded already), and
  its task item stays with its link. Example: the person pressed Submit in the held tab before it closed.
- A tab in another session's tab group cannot be seen: a form another session filled is filled again by the session
  that takes it over; say so, do not look for the tab.
- Tabs: the opener closes a tab as soon as its own work ends (0.116.0): a confirmation tab right after its Submit;
  a held tab passes to the session when its applier returns, and the session closes it once its to-do is gone. The end
  step only checks (`run.py tabs`; `chrome.md`, "Tabs": held tabs named with their link, strays named); a tab group that
  holds filled forms is never closed.
