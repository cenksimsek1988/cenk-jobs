# The cost choices

Read by /cenk-jobs:setup, step 4, and by the session where the person changes a choice.

Ask each on its own, with its cost line, after the defaults. W is a cost-weighted Opus token, measured on real runs.
Write the answers with `choices.py set KEY=value ...`; `choices.py show` lists them. Free in every case: the search
by script, the list lookup, the public-data lookup, employers the person adds by hand.
First ask the plan (Pro, Max 5x, Max 20x or other): `choices.py suggest pro|max5|max20|other` gives the starting
answers, never the final ones. Example: Pro suggests `APPLY=list`, `LETTERS=never` and one run a week.
Then show the cost before anything starts, as `cost.py table <plan>` prints it: the setup week apart and a steady
week against the target share of a Pro week, each figure measured or an estimate as the table says. While it prints
"unknown" for a share, give the W figures and say the shares come after a calibration week. Example: "Setup: <the
table's figure> (estimate). A steady week: 5 searches, 10 applications, 1 interview prep. Its share of your Pro
week: not known yet."

1. Letters and free text: Opus, which writes better (about 68k W a letter), or the cheaper model with its review
   (about 40k W). `WRITER_MODEL=opus|sonnet`, default opus.
2. Employer check: the list and the public-data lookup always run, free, and their warnings always show. The cheap
   model check where the lookup cannot decide: about 18k W per new employer, once. `EMPLOYER_CHECK=cheap|free`,
   default cheap.
3. Applying: fill and send where the records answer everything (about 210k to 280k W an application), or only a
   list of fitting jobs with links, sent by the person (the fit check alone, about 60k W an employer).
   `APPLY=auto|list`, default auto.
4. Which fits: the fit check names each gap between the posting and the record. A hard gap (place, work mode,
   eligibility, a required language, a clearance, an other-language role, a posting that hires only in countries
   outside the person's places, a listing that is no job) skips the job; the kinds of soft gaps
   count: none high, one normal, two long-shot, three or more weak (a domain gap with no adjacent fact counts two,
   and so does a framework or tool the job title names beside one the record holds: "Java Engineer (Kafka)" for a
   record without Kafka is a long-shot). A title whose technologies are all absent from the record is a hard gap
   (since 0.52.0; a requirement about the role or its level is no technology): "Senior Kafka Engineer" for that
   record is a skip. Send high and normal, or only high. Each application less
   saves about 280k W. `APPLY_FITS=normal|high`, default normal.
   An other-language role, at every level: the job title names only main programming languages (Go, C#, Python, Rust,
   ...) or platforms (Android, iOS, Flutter, SAP, Salesforce, ServiceNow, Frontend) outside the person's work
   languages, whatever the must-haves; or the must-haves name only such languages, while neither the title nor another
   must-have names a work language (a platform counts in the title only; a web framework such as React, and React
   Native, is no platform). Example: "Lead Golang Engineer" and "Senior Android Engineer" for a Java record are skips;
   "Senior React Developer" goes to the fit check; a Java role that also asks Python stays a fit, with a stack gap;
   JavaScript and TypeScript alone never make such a role. Ask the person which languages they used at work:
   `choices.py fit --set work_languages=Java`. Without them,
   only the fit check's own reading skips such a role.
   A posting that hires only in countries outside the person's places: the fit check lists where a remote worker
   must live (`hires_in`), and the code skips it when none is a place or remote region of the person's (the search's
   place rule), on every fit model. Example: "remote, Poland only" for a person in Italy. A region (Europe, EMEA,
   Worldwide) always passes; the person's own country counts only when their places or remote regions name it, as
   the search needs too.
   With them, a title alone suffices: the search leaves such a posting out with no fit check (`collect_postings.py`).
   `track.py regrade` grades every fit waiting to be sent again from its stored fit under today's rules (a dry run;
   `--apply` skips what is a skip now): the plan and apply skills run it first. Example: four Go roles graded on
   21 Nov, before the rule.
   Long-shots a day on top: `LONG_SHOTS_PER_DAY`; weak fits a day: `WEAK_PER_DAY` (since 0.51.0); each default 0
   (none, listed for the person; about 180k-1.1M W each). The weighted score stays as information; the soft kinds and channel notes: `FIT_SETTINGS`
   (`templates/fit-settings-example.json`).
   After `APPLY_FITS` goes from high to normal, or `LONG_SHOTS_PER_DAY` or `WEAK_PER_DAY` up from 0: `track.py reopen` lists the fits
   the old setting skipped, never sent; on the person's yes, `track.py reopen --apply --per-day 15` sets them back to
   found, 15 a day newest first (one fit check and one preparation each); a fit outside the places now stays skipped.
   `--weak` adds the skips the old score graded weak before 0.46.0, for a fresh fit check. Example: "48 to reopen".
   The fit check's model: Sonnet (about 60k W an employer), Opus at medium effort (about 100k W, estimated), which
   reads the requirements against the record closer, or Opus at max effort (about 150-300k W, estimated; up to 30M W
   on a day of 100 employers). `FIT_MODEL=sonnet|opus|opus-max`, default sonnet.
5. Cover letters: where the form shows a cover-letter field, also where a file field takes one, or never; about 68k W
   a letter with its review. A form not read (Easy Apply) gets one only when it is open and shows a field; with
   `always` the funnel prepares one for another unread form, when its posting is open and has an apply link (never
   for Easy Apply). `LETTERS=asked|always|never`, default asked.
6. What waits for the person (only with `APPLY=auto`), one answer per step: sending an application (`send`); a
   free-text answer Claude drafted under `draft_answers` (`free_text`); booking an interview slot (`interview`).
   `ASK_FIRST=send,free_text` by default; empty: all alone. Asking costs the person's time, not tokens. Essays
   "auto" is `free_text` left out; `choices.py show` names it.
   Form filling: an emailed application code read in Gmail by Claude (`EMAILED_CODES=off|on`, default off; one or
   two Gmail reads a form, about 5-10k W), and optional demographic fields filled from the profile
   (`OPTIONAL_FIELDS=off|fill`, default off).
   The fitscore gate (0.119.0): `evaluate.py ungraded` saves the fit check (about 60k W an employer) of a job
   `fitscore.py` puts in skip with every must row named, never of an unknown one; so does the search's fit step
   (0.119.2: no model stage, the job recorded skipped). `FITSCORE_GATE=off|on`, default
   off; the coordinator sets on only after `fitbench.py run --scorer fitscore` on the person's records prints
   `gate: accepted in skip 0 of N`.
   Example: `gate: accepted in skip 0 of 27, jobs skipped 140 of 900` -> on; `accepted in skip 1 of 27` -> stays off.
   The vector gate (0.125.0): titles and ads like ones already left out go to no model stage, compared by meaning on
   this computer, no tokens; a topic word alone no longer drops a title. `VECTOR_GATE=off|on`, default off; on only
   after `vectors.py bench` on the person's records keeps more titles than the title rules. `VECTOR_PROBE`, 0 to 50,
   default 5: the percent of its drops the model stages read all the same; `vectors.py probe` says what they found.
   Example: `titles: ... keeps 226 of 230 ...; the title rules keep 123 of 230` -> on.
   The ad stops (0.126.0): plain rules on the ad's own text, no tokens. `AD_STOPS=off|on`, default off: a spoken
   language the person does not have, or a stated pay under three quarters of `AD_PAY_MIN` (the person writes that
   line in job-search.env; it is private and never asked for again or shown). `AD_CODE_STOP=off|on`, default off, a
   choice of its own: ads that ask programming languages, none of them used at work, so a wanted change of language
   is lost too. JavaScript and TypeScript alone stop none (0.126.1). Example: a Java
   developer open to a first Go role -> `AD_STOPS=on`, `AD_CODE_STOP=off`. `AD_TRADE_STOP=off|on` (0.127.0), default
   off, only for a person who looks for software work alone: ads whose title, or two must and duty lines, name another
   trade; an IT word in the title keeps one. Example: `Regional Sales Manager` out, `Accounting Platform Engineer` kept.
7. Interview slots: Claude books them and keeps the calendar (about 50k to 80k W an invitation, estimated), or the
   person does and Claude records the date. `CALENDAR=auto|self`, default auto.
8. Runs: weekdays, some days, weekly or by hand (`SEARCH_DAYS`, `SEARCH_TIME`, through `/cenk-jobs:schedule`).
   Each run has a start cost (1.7M to 4.7M W measured in long sessions; a fresh run less); fewer runs take more
   postings each, and some close in between. Default weekdays at 19:00.
9. Postings per run: a number or `unlimited` (`MAX_NEW_PER_RUN`, default 30). Applications go high fits first, then
   the newest. The week's reserve: from `PREP_ONLY_FROM` percent of the plan's weekly limit on (default 90; `off`:
   never) search, screening, applying and tuning stop, so the rest of the week stays for interview preparation; free
   (one read of the app's usage a step). Example: `choices.py set PREP_ONLY_FROM=85`.
10. The plan's share in the run report, opt-in: Claude Code gives it only to a status line script. On a yes,
    `statusline.py install` copies the script into the main folder and prints the `statusLine` setting; add it to
    the person's Claude Code settings after their yes to that change. An existing status line stays, with `--then`.
    It also logs each change of the 7-day share (`PLAN_USAGE_LOG`); after a week, `cost.py calibrate <plan>` gives
    W per 1% of the week. It changes no share here: the shares come from the plugin's own `data/plan-costs.json`;
    the figure goes to the developer, when the person wants to send it. Example: `cost.py table pro` says "share
    unknown" before and after.
11. Sub-sessions: Sonnet (0.6 of the Opus cost per turn; measured: apply, search and prep sessions cost about 130M
    W in 12 days on Opus) or Opus. An essays round always takes the main session's model.
    `SESSION_MODEL=sonnet|opus|haiku`, default sonnet (empty counts as sonnet).
    Study and practice: on the main model, about 26k W a turn in a long session, or on Sonnet, about 40% less
    (measured 24-27 Nov: study and prepare sessions were a quarter of the main sessions' W).
    `STUDY_MODEL=main|sonnet`, default main.
