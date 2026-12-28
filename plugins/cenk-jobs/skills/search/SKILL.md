---
name: search
description: "Find and screen job postings: searches job boards and company sites under the person's locations, pay and employer rules, checks each employer and records each posting. Use for 'find me jobs', 'any new postings?', 'cerca lavoro', 'iş ara', 'Jobsuche'. Never applies."
---

# Search: find and screen postings

Read `../../RULES.md` first, and `../../RULES/employers.md` before step 3; a level to judge by hand:
`../../RULES/employers-judging.md`. This skill only searches: it writes postings and their screening results into
the tracker, and nothing is prepared or sent. The standing Search session runs it on the daily run's message and
reports to the coordinator by message (`../../references/standing-sessions.md`).

## Steps

0. `run.py limit <own id> <percent>|none` (RULES/run.md, "The week's plan limit"), before step 2 and before the
   workflow: on `interview preparation only` stop here and say so.
1. The person's rules (places, pay, roles, languages, employers) are read by the scripts of the next steps: this
   session opens no record for them.
2. First LinkedIn in Chrome, by reader agents (`cenk-jobs:reader`), one at a time: `linkedin.py plan --dir
   <outDir>/linkedin` into a file, each line handed to one as `../../references/sites/linkedin-search.md` says (at
   most 10 pages and 60 texts, counted from their hand-backs; this session opens no LinkedIn page, and runs
   `linkedin.py save` on each file a reader wrote, never reading it). Before them, once a day, the sign-in check:
   `logins.py daily`, its lines to one reader as account lines, its `<id> in|out|blocked` lines recorded with one
   `logins.py daily-done <id>=in ...` (0.99.0). Then
   `collect_postings.py --linkedin <outDir>/linkedin --out <outDir>/search.json --add` (each search's window starts at
   its last read; an older posting that today's scope lets through is found too; the search file holds every posting
   that passes the stages a, b and c, RULES.md "The fit check", and the full check takes at most `MAX_NEW_PER_RUN` of
   them, the rest wait for the next run; a proven repeat of an offer applied to, declined or skipped for fit is left
   out and recorded `skipped`, `offers.py`; it prints counts by source and by reason left out, and every line to act
   on; `--list` adds a line per posting): every due search a script can read (method `script`: a job board's public
   API, a remote job feed, the LinkedIn pages saved from Chrome) without a model, in the order and with the filters
   its docstring gives; it adds the new postings to the tracker with `found_by` and the row's `search` id. It is
   started in the background (with over a hundred searches it takes over the shell tool's 10 minutes), its end is the
   notice, and it is never piped into `tail`, which hides its progress lines. It saves a posting text a source's
   answer holds (Himalayas' description included).
   - Remote Rocketship, one row per country: `searches.py add "Remote Rocketship Italy" "<titles>"
     source=remoterocketship board=italy` (a title becomes its page, `tech=Java` adds a stack filter), read daily.
     Himalayas (`himalayas-search board=Italy`, up to 3 pages a term) finds postings only: the funnel applies on the
     employer's own careers page (`../../references/sites/himalayas.md`). Boards and
     `workable-search` are read weekly (`every=7`, their default; older rows: `searches.py every greenhouse 7`). We
     Work Remotely: `source=weworkremotely board=<category>` (none: the whole feed); Jobicy by tag: `tag=java,backend`.
   - With title rules that set `need` (`searches.py rules`), a row's terms at LinkedIn, Himalayas, Remotive, Workable,
     Remote Rocketship and Jobicy tags only search, and the rules filter titles; a board row's terms still filter.
     A `title rule "<key>" ... leaves out <n> titles your searches ask for` line goes into the run report as printed:
     the person changes the rule or the term, never the run. `ROW_TERMS=filter` in job-search.env keeps every row's
     terms as its title filter (rows tuned that way); a title any due row's terms (or ROLE_TERMS) hold still passes.
   - Title rules only find and filter (Cenk, 13 Dec 2026): a posting a LinkedIn reader hands back with `"fit": true`
     passes them and the sift's title question; the place, the requirements and the fit check still apply. A fit
     found by any other route: `track.py add ... found_by=person`.
   - RemoteOK's Apply needs a paid plan: the fit check takes the employer's own posting, else skips the job
     (`../../references/sites/remoteok.md`).
   - The scope: `preferences.locations.search_scope` in the master record; its `remote_regions` stands for
     `REMOTE_REGIONS` and its `any_mode_places` for `PLACES`, each when present. A scope the person states is written
     in the same turn, after their yes: `career_view.py scope --set remote_regions=Germany,EU,Worldwide
     any_mode_places=Springfield`. A scope the person had before is an earlier period, its last day given (0.118.0):
     `career_view.py scope --until 2026-11-16 --set any_mode_places=Rome,Milan`; a recorded job is judged by the
     scope of its found date, a new posting by today's.
   - A blocked source stops only itself: a `HELD <source>` line, or LinkedIn blocked in Chrome, is told to the
     person at once in the chat and asked on the Questions page (`../../references/sites/linkedin-search.md`,
     "Blocked"); the other sources go on. `searches.py due` names a held source until `release`.
   - A source found signed out (LinkedIn, Himalayas, Mercor, another board) is asked as an apply sign-in: one tab per
     site in the person's Chrome, left open on its sign-in page, and a sign-in task item with its link (`run.py held
     <own id> search "Sign in to <site> in Chrome" why="signed out" task=sign-in link=<its sign-in page>`), in the
     run's first list to the person, not only in Problems; they sign in themselves (never a password, a code or a
     new account typed by Claude), then that source is read.
   - Mercor is a source of its own (`../../references/sites/mercor.md`): its explore list in Chrome, an agent row
     made with its terms from the master record, none asked: `searches.py add "Mercor" --generated alert=no`.
   - Its lines for the session: "outside the scope" (from `searches.py due`): one question each on the Questions
     page, `questions.py add general "Turn off the saved search <site> (<place>)? It is outside your search scope."
     options="off:Turn it off|keep:Keep it"`; the answer runs `searches.py every <id> off` or `searches.py scope-ok
     <id>`. A later `due` of the same day counts the lines it printed whole before (`searches.py due --all`
     prints them). "no Remote Rocketship page": `searches.py query <id> "<the other titles>"`. "no text saved":
     read that posting in Chrome and save its text as the file the line names (`../../references/sites/dover.md`).

   Then `searches.py due` for the rest (method `agent`): a run reads only these, never every
   site again. With none saved it says so: create them first ("Saved searches"). For each, the cheapest source that
   covers it, in this order.
   Keep only postings that match the roles and the location rule; drop what the tracker has (`searches.py seen --file
   <links file>`, one link per line, never typed into a command).
   - Alert emails: Gmail `search_threads` with the row's `gmail` query and `-label:"<GMAIL_READ_LABEL>"` added (the
     saved row unchanged), `pageSize` 10; open only messages newer than the row's last check. An alert from a
     sender no row names (Mail's message, or the mail query's subjects): its row first (`searches.py add <site>
     "<query>" alert=yes gmail="from:<sender>"`), then its leads in this run (0.98.0). Each alert gets
     `GMAIL_READ_LABEL` once its postings are in the tracker, never before (RULES/hiring-steps.md, "Mail").
   - Connectors: Indeed `search_jobs` and `get_job_details`; Develop21 `develop21_execute_job_search` (`list` with
     `brief`, `check` to drop rows already seen). Indeed mostly returns older listings: a supplement, not the source
     of new ones.
   - A job board's public JSON (the addresses in `workflows/screen-and-prepare.js`), or `fetch_jd.py`.
   - A site without an alert: newest first, and stop at the first posting older than the row's last check or already
     in the tracker. Example: last check 6 Nov; the list reaches a posting of 5 Nov: stop there.
   - A browser last, only for a search nothing else covers: one tab for the whole sweep, navigated per page, closed
     as soon as its last page is read, never kept for the end step (`../../references/chrome.md`, "Tabs": a tab
     that left the group named as a stray).
     Read each page with `find` or `read_page` (`max_chars` 5000; RULES.md, "Claude in Chrome").
   After each: `searches.py done <id> found=<n>`; each posting an agent finds is added with `found_by=agent:<source>`
   and the term it searched, `found_term=<term>`; a link the person sends with `found_by=person`. Its text is kept
   at once, whatever comes of the job (0.104.0): `fetch_jd.py <id> --posting`, or with `--text <file>` for a page the
   agent read in Chrome.
   A source an agent found that has no alert: check whether a script can read it (a public board API, a plain page);
   if so, add it as a script row (`searches.py add ... source=<kind> board=<name>`), so the script's share grows. A posting's date comes from the employer's board, since a job
   board's card dated this week is often a repost: `first_published` (Greenhouse), `publishedAt` (Ashby),
   `createdAt` (Lever).
3. Look up the search file's employers without a model: `employer.py check --file <outDir>/search.json --brief
   --record`: one line for each employer that is exclude, a possible match or due a recheck, then the counts
   (`checked 25: 1 exclude, 1 possible, 2 recheck, 9 never checked`); `employer.py check "<name>" ...` for one
   employer. "exclude": the job is recorded `excluded` with its category (`--record` does it: "recorded excluded:
   <n> jobs"); nothing else stops. An employer it calls "unknown, never checked" goes on, and the run report
   counts such employers. A `recheck` list (a second check against the person's own rules is due)
   sends it to step 4 with `screen: true`, `known` and `own` (those categories); so does a recorded finding still to
   judge. Unknown, warn and "discuss" go to step 4 without a screen: the funnel checks fit first, and the person is
   asked about a "discuss" employer only once it answers (RULES/employers.md). Then, for every employer never
   checked: `employer_lookup.py --file <outDir>/search.json --record --out <outDir>/lookup.json` (free public data,
   about 6 seconds an employer, no model): "exclude" stops its jobs at once; "undecided" (also when nothing but the
   name says the item is this employer) is passed with `quick:
   true` and `lookup` (its line, so the cheap check starts from what was found). Not excluded and
   `has_environment` is false: look up its employee reviews once, after a posting fits (RULES/employers.md,
   "Employee reviews").
   `match` "possible" is "discuss" until Claude settles it: after the company register or the site's legal notice,
   `employer.py alias "<saved name>" "<name>"` (same employer) or `alias --not "<saved name>" "<name>"` (different);
   unsure: the job waits (`track.py set <id> needs-person`) and the page asks: `questions.py add general "Is <name>
   the same employer as <saved name>?" job=<id> options="same:Same|other:Different"`; its answer is `alias` or
   `alias --not`. Example: "Examplia" against the saved "Examplia Internet GmbH".
4. First the postings with no full text: `fetch_jd.py --missing <outDir>/search.json` into a file (a script reads
   some at once); each `chrome` line to a reader agent, its text saved by `fetch_jd.py <id> --posting --text`. One
   still without its text is graded unread, a problem with its link; one unread in two runs in a row is asked once
   on the Questions page (`track.py sync`); one the person answered "Prepare it unread" is prepared so.
   The funnel, `workflows/screen-and-prepare.js`, by its run script: `workflow_args.py --search
   <outDir>/search.json --lookup <outDir>/lookup.json --script <outDir>/run.js`, then the Workflow tool with
   `scriptPath` `<outDir>/run.js` (the args written in; it leaves out each excluded employer and names it; one jobs
   file per employer; the record parts, deleted after `track.py sync`; it returns the run's counts). With
   `FITSCORE_GATE=on` (0.119.2), a posting `fitscore.py` puts in skip, every must row named, goes to no model stage
   and the sync records it skipped, `(fitscore gate)` in its note; the line goes into the run report as printed:
   `left out by the fitscore gate (FITSCORE_GATE=on): 3 of 40 new postings`. With `VECTOR_GATE=on` (0.125.0) the
   same for an ad `vectors.py` finds like the ones the person lacked, `(vector gate)`: `left out by the vector gate
   (VECTOR_GATE=on): 5 of 40 new postings`; a line that it is off this run goes into the report too. With
   `AD_STOPS`, `AD_CODE_STOP` or `AD_TRADE_STOP=on` (0.126.0) the same for an ad that meets a rule of `adstops.py`, `(ad stop)`:
   `left out by the ad stops: 4 of 40 new postings (3 language, 1 pay)`. The funnel: the
   model stages b-model, c-model and d (RULES.md, "The fit check"), then the fit check and the cheap employer check
   (for a company with `quick: true`, from its lookup line) in the order `variants.py order` gives; the full
   employer check only for one with `screen: true`; then the form answers, the letter and the review. Then
   `track.py sync <journal>` with `--result <the workflow's result>` (saved as a JSON file; a fit's skip becomes
   `skipped` with its reason, each model-stage drop the result names too, a waiting job keeps its answers, an apply
   `pending`; its `script check` lines are reported only and change no job: the review agent reviewed each one;
   many single changes by hand go in one `track.py set --file`; it logs the run's funnel row and prints the counts
   per grade and this run's jobs only, `--all` every pending job; each `ask:` line it prints, a skill's years the
   record lacks, is run as printed, so the person answers before the application, 0.100.0; a `years not asked:` line:
   read that job's form, then one such question per skill),
   `variants.py funnel <the workflow's result> --session "$CLAUDE_CODE_SESSION_ID"` (in Bash, in the session that
   ran the workflow: only its agents' tokens count; after
   that row it writes nothing: never a second row; it logs the model stages' rows, `cascade rows logged: b-model,
   c-model, d, e`; a `cascade` problem names a stage a to d that dropped over 80% for one reason: check that stage's
   rule on its examples), and `employer.py recheck-running` (RULES/employers.md, "Running applications").
   Then `searches.py refine --apply`: each line it prints goes into the run report as printed, and nothing is
   asked; a proposed title rule waits for the person's yes. Example: `title rule proposed: "sales" (20 judged, none
   good, p 0.0089, domain): yes: searches.py rules learn "sales"; no: searches.py rules remove "sales"`.
5. Record every finding as found (`../../RULES/employers-judging.md`, "Recording a finding"). Postings that
   closed: `track.py set <id> closed`.
   Never skip a found posting as a weak fit by its title alone when the title is ambiguous (a contract or a
   remote-EU role under an off-target title): read the posting first (its `text_file`, else `fetch_jd.py <id>
   --posting`), or leave it to the fit check. Seen 23 Nov: 5 of 45 title-only skips were wrong.
   A run that widens in rounds (new search rows each round): a round reads only its new rows (`collect_postings.py
   --rows <ids> --out ... --add`), and the widening stops after 3 rounds in a row below the best round's real fits
   (high and normal). Example: real fits 12, 5, 3, 2: stop after the fourth round.
6. `build_app_folders.py` and the dashboard refresh.
7. The first run of the week: `../../references/weekly.md` (reply clues, board discovery).

## Saved searches

None saved, a site with no alert decision yet, or the rows to tune: `../../references/saved-searches.md`.

## Report

The counts and the exceptions, never a row per posting: the collector's counts, the employer check's counts and
the sync's counts per grade; each exception on its own line: an excluded employer, a possible match, a held
source; then each job to apply to, by company and role, with its fit and the account it needs (a job sync names
"prepared unread (your answer)": that its posting was not read). Example: "found 14:
5 to apply, 7 skipped, 2 excluded; excluded: Acme Defence (defence)". A posting at an employer where the person has
applications running is shown with them, as information. Every fitting role at one employer is proposed at the
same time: a running application there never holds another back. Example: "Acme, Staff Engineer · running there:
Engineer (interview 18 Nov), Analyst (sent 10 Nov)". Then: "/cenk-jobs:plan puts the cleared ones in order."
`run.py tabs` first (`../../references/chrome.md`, "Tabs"): each tab it names is closed then and is a problem.
Then its Problems (RULES.md). Example: "collect: search 12 Acme Board not read (HTTP 503); it stays due." Log it:
`usage.py log search ok "<n found, n cleared>"`.

The session's writes, where it has several, go in one file of lines: `records.py apply <file>`. Example: `set J9
closed "the posting closed"`, then the log line. A sub-session then writes its hand-off by
`../../references/handoff.md`, checks it (`records.py apply <file> --check`) and sends the coordinator one line.
Example: `search-2026-11-29: found 14, cleared 5, asked 1; handoffs/search-2026-11-29.md`.
