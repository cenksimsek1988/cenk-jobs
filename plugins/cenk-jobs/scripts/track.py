"""The applications tracker (TRACKER in job-search.env, e.g. apply/targets.json): add jobs, record outcomes.

python -I track.py add <id> "<company>" "<title>" <url> [key=value ...]   add a job (keys: location, work_mode, cv,
                                                                           letter, apply_url, salary_note, note); an id
                                                                           that is no file name for prep/<id>.json or
                                                                           another id ignoring case ends with one line.
                                                                           found_by=person (0.89.0): a link the person
                                                                           sent; the next run skips its place, title
                                                                           and requirements stages, the search's offer
                                                                           check and the
                                                                           employer's application limit; an employer
                                                                           the records exclude still keeps it out,
                                                                           with one line in the run's report
python -I track.py add --file <search file>                               every job of a search file ({companies:
                                                                           [{name, jobs: [{id, title, url, ...}]}]}) as
                                                                           found, in one write, with its found_by, date,
                                                                           location, apply_url, search, found_term and
                                                                           ends (0.89.0); a job whose
                                                                           id or link the tracker holds is named and
                                                                           left out, and one whose id is no file name
                                                                           or another id ignoring case, with its line
python -I track.py role <id> "<the real role>"                            the role the person is really in (a talent
                                                                           marketplace's vetting) as the job's title;
                                                                           the posting's title and stored fit move into
                                                                           its history row; the status stays
python -I track.py set --file <file>                                      many outcomes in one write: lines
                                                                           "<id><TAB><status><TAB><note>"; every line
                                                                           checked first (unknown ids named, the rest
                                                                           written); a line equal to the saved status
                                                                           and note (an empty note is the saved one)
                                                                           adds no history
python -I track.py set <id> <status> ["<note>"] [key=value ...]           record an outcome (and update fields, e.g.
                                                                           cv=<path> letter=<path>; letter=none:
                                                                           no letter was sent, the form had no field);
                                                                           it writes no reason code. platform_key=,
                                                                           mode_key= and cv_variant= take a key of their
                                                                           list, else are refused with it; cv= and
                                                                           platform= also write cv_variant and
                                                                           platform_key beside them (0.67.0). Keys
                                                                           (0.68.0): cv, letter, apply_url, url,
                                                                           title, location, work_mode, mode, setup,
                                                                           salary_note, note, platform, platform_key,
                                                                           mode_key, cv_variant, variant, repeat_of,
                                                                           found_by, date, search, applied,
                                                                           pay_posted, found_term, ends (0.89.0); add
                                                                           takes the same. The note is
                                                                           optional: none keeps the saved one; a
                                                                           key=value pair in its place is a pair,
                                                                           told as sent tells them. A sent job takes
                                                                           no ended status (closed, declined, ...):
                                                                           its outcome is track.py outcome's, exit
                                                                           1, nothing written; nor a waiting one (its
                                                                           wait is track.py wait's)
python -I track.py sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]
                                                                           an application sent (0.68.0): what set <id>
                                                                           submitted "<what>" cv= letter= writes, the
                                                                           same row; cv= writes cv_variant beside it.
                                                                           An argument is a key=value pair when its
                                                                           key is a key of set or it holds no space;
                                                                           else it is the text. Never refused for a
                                                                           text's length, a key or a key's value.
                                                                           Example: sent J7 cv="Backend Lead"
                                                                           letter=none "sent on Greenhouse". No
                                                                           letter= (0.88.0): recorded as sent, and one
                                                                           problem of the run (outside one, a stderr
                                                                           line) says the letter is not on record
python -I track.py signed-in "<site>"                                     the person signed in (0.68.0): the site's
                                                                           login row (a site's, never a connector's)
                                                                           signed-in, each job waiting on that
                                                                           sign-in (account-needed) back to the
                                                                           status it waited from, its to-dos naming
                                                                           the site removed (one naming no site
                                                                           stays, counted); each file's base checked,
                                                                           then both written; a sent job's wait on it
                                                                           ends too, the job still submitted
                                                                           (0.101.0). Example: "signed-in
                                                                           Acme Careers: 2 jobs back: J7 pending, J9
                                                                           found, 2 to-dos removed"; a site whose row
                                                                           is signed-in that no job waits on:
                                                                           unchanged; a site no row names: exit 1,
                                                                           nothing written
python -I track.py end <id> <reason> [<detail>] ["<note>"]                end a job with a reason code (0.67.0): the
                                                                           code's status, the code (reason) and its
                                                                           detail (reason_detail: a job id, a
                                                                           setting's key, a range; at most 60
                                                                           characters; "" for none) beside the note
                                                                           (none given: "<reason>: <detail>"). Codes:
                                                                           skipped: fit-hard, fit-cut-apply-fits,
                                                                           fit-cut-long-shots, fit-skip, pay-band,
                                                                           duplicate, repost, location, paid-plan,
                                                                           employer-limit, other; excluded:
                                                                           employer-excluded; closed: posting-closed;
                                                                           declined: person-declined; failed: failed.
                                                                           An unknown code is refused with the list,
                                                                           a sent job with track.py outcome's line.
                                                                           A detail over 60 characters is taken as
                                                                           the note, the detail left empty (0.68.0;
                                                                           before: refused). Example: end J8 repost J7
python -I track.py end --file <file>                                      many in one write: lines "<id><TAB><reason>
                                                                           <TAB><detail><TAB><note>", checked as set
                                                                           --file checks its lines
python -I track.py todo <id> add <kind> "<text>" [key=value ...]          add a to-do to a job (kinds: urgent, working,
                                                                           task, click, todo, waiting; keys: where=pc|phone,
                                                                           due=<date>, link, login, session=<session id>,
                                                                           since=<date>, today when left out;
                                                                           owner=person|claude, person when left out:
                                                                           0.96.0, Claude's own work is owner=claude,
                                                                           and a text that starts "Claude:" is
                                                                           refused; 0.97.0: working is always
                                                                           owner=claude; 0.115.0: closes=<on>
                                                                           [@employer], what takes it out: step,
                                                                           answer, status, login:<site>,
                                                                           question:<id>, check, event, hand; left
                                                                           out: its kind's default, stored)
python -I track.py todo <id> met step|answer|status                       0.115.0: a move written outside track.py
                                                                           (questions.py add task job=): the to-dos
                                                                           it meets are taken out, as after step add
python -I track.py todo <id> done <n>|all|kind=<kind>|session=<id>        remove to-dos: the one `list` numbers <n>, all,
                                                                           or every one of a kind or a session; when it
                                                                           removes nothing, it says where they are (the
                                                                           job's history, another row at the employer)
python -I track.py todo <id> list                                         the job's to-dos, numbered
python -I track.py wait <id> needs-person|needs-captcha|account-needed "<what>" [link=<url>] [login=<site>]
                     [question=<question id>]
                                                                           a wait on the person, recorded where the
                                                                           dashboard shows it: the status, its waits_on
                                                                           {kind, login, since} and one to-do with its
                                                                           link (the job's own form when no link is
                                                                           given); account-needed: a sign-in to-do with
                                                                           the site. login= names the site; it is
                                                                           required when the records name none (a job
                                                                           board that only forwards). Example:
                                                                           login="Workday · Acme". question= (0.88.0):
                                                                           the Questions page's question it waits on,
                                                                           on waits_on and the to-do: questions.py
                                                                           record takes both out with the answer. A
                                                                           sent job stays submitted, its note kept
                                                                           (0.101.0): waits_on and the to-do alone,
                                                                           never in the queue; the answer, signed-in
                                                                           or todo <id> done ends the wait
python -I track.py step <id> add name="<step>" date=<YYYY-MM-DD> [time=<HH:MM[-HH:MM]>] [due=<date>] [with=<who>]
                     [how=<how>] [link=<url>] [mail=<message id>] [proposed=yes] [event=<calendar event id>]
                     [kind=call|interview|task|test|ai-interview|offer|other]
                                                                           a hiring step into PIPELINE, numbered 1, 2,
                                                                           ... in the order added (date= or due= is
                                                                           needed; due alone: a task; proposed=yes
                                                                           alone: a date the employer has not set yet,
                                                                           "slots asked", never a made-up one). The
                                                                           first step of a process at an employer with
                                                                           no full check in 90 days (its company's
                                                                           "screened", which sync writes): one line
                                                                           naming workflow_args.py --screen, and the
                                                                           to-do "full employer check before
                                                                           the step" on the job, once; sync takes it
                                                                           out when the check completes. A first step
                                                                           at an employer the person's rules warn
                                                                           about (0.88.0): one Questions page item, the
                                                                           booking and each finding with its source,
                                                                           answered Seen or Exclude; never a to-do.
                                                                           A next step says the held ones before it
                                                                           were passed (0.104.0, their result)
python -I track.py step <id> done|cancel|not-held <n> [<date>]            step <n> done, cancelled, or not held (a past
                                                                           step that never took place: its date kept,
                                                                           the process open for a new date) on that
                                                                           day (today when left out); the newest of the
                                                                           three stands, the other two go. A done one's
                                                                           result is waiting (0.104.0) until a next
                                                                           step, an outcome or set says more
python -I track.py step <id> answered <n> mail|link|form|portal [<date>]  the person's answer to the step's message went
                                                                           out by that channel (a booking page: link),
                                                                           today when left out: {"answered": {"by",
                                                                           "date"}}; the message is done
python -I track.py step <id> set <n> key=value ...                        change step <n> (the keys of add;
                                                                           proposed=no once the person agreed; a key
                                                                           with an empty value is taken out, any key:
                                                                           feedback= too), and result=passed|failed|
                                                                           waiting of a held one (0.104.0), when a mail
                                                                           or the person says it and no next step came
python -I track.py outcome <id> rejected|closed|declined|withdrawn <date> [reason="<why>"] [mail=<message id>]
                     [why=ethics|relocation|pay|other] [category=<category>]
                                                                           a sent job's outcome into PIPELINE; withdrawn
                                                                           is stored as declined, with its why (other
                                                                           when left out). rejected: the last held
                                                                           step's result is failed (0.104.0)
python -I track.py received <id> <date> [mail=<message id>]               an automatic receipt mail of a sent job's
                                                                           application (0.86.0): its date (the mail's,
                                                                           not the day it is read) into PIPELINE
                                                                           (receipt); one no later than the receipt
                                                                           kept changes nothing. Example: received J7
                                                                           2026-11-10 mail=18c2a: "J7 receipt
                                                                           2026-11-10"
python -I track.py no-answer [--apply]                                    the sent jobs whose No answer stage changes
                                                                           today, both ways, by trackerlib.no_answer
                                                                           (never answered, the last word, its sent day
                                                                           or receipt, over 14 days ago): pending ->
                                                                           no-answer, and no-answer -> pending (a newer
                                                                           receipt, a corrected sent day); one line a
                                                                           job, then a count line; --apply writes them
                                                                           in one write of PIPELINE (run.py checks
                                                                           calls it first). Example: "J7: pending ->
                                                                           no-answer (last word 2026-11-01)", then
                                                                           "no-answer: 1 moved"
python -I track.py ends [--apply]                                         the jobs not sent whose posting's end (ends,
                                                                           0.89.0) passed with a sign-in ask open (an
                                                                           open sign-in or sign-up task item, a click
                                                                           to-do whose text names a sign-in,
                                                                           account-needed; trackerlib.ends_at):
                                                                           closed, reason posting-closed (its to-dos
                                                                           and wait gone); one line a job, then a
                                                                           count line; --apply writes them (run.py
                                                                           checks calls it after no-answer). Example:
                                                                           "J7: closed: the posting ended 2026-12-02
                                                                           20:00 with its sign-in open", then "ends: 1
                                                                           closed"
python -I track.py show <id> [--full]                                     print one job's summary row, without its
                                                                           prep, history and earlier, on every tracker
                                                                           shape; --full: the row with them
python -I track.py get <id> <field>[,<field>...]                          one line "field=value | field=value": a key
                                                                           of the row, or pipeline (stage and the next
                                                                           open step), todo (count and kinds), login
                                                                           (the site and its state), folder. Example:
                                                                           get J1 status,grade,pipeline
python -I track.py queue                                                  the fits not sent yet in the apply order's
                                                                           three rounds, one line a job: <round> | <id>
                                                                           | <grade> | <site>: signed-in|needs sign-in
                                                                           | cv <variant> | letter yes|no | waits <kind>
                                                                           | <employer> | <title>; then "held:" lines
                                                                           (a day's room, an employer's limit); then
                                                                           "all weak" when none is high or normal; a
                                                                           day's room goes to a to-apply job first
python -I track.py queue --plan                                           the same lines; each pending job of them
                                                                           (today's batch, never a held one) becomes
                                                                           to-apply, its note kept, a history row
                                                                           "planned: today's batch" (0.68.0); then
                                                                           "queue --plan: 2 set to-apply (J7, J9); the
                                                                           batch: 4". A to-apply job is listed, counted
                                                                           and sent as a pending one is
python -I track.py brief [<id> ...] [--out <dir>]                         the filling settings (LETTERS, EMAILED_CODES,
                                                                           OPTIONAL_FIELDS: the same for every job, and
                                                                           alone with no id) and the years lines
                                                                           (years: the record's line and years_<skill>
                                                                           answers; NEED: total years when the line
                                                                           has no total), then a compact view of
                                                                           prepared jobs: links, CV,
                                                                           letter, answers, open points; --out: an
                                                                           applier's brief as a file a job,
                                                                           <dir>/<id>.txt: nothing cut, the letter's
                                                                           text file, the name, email and phone a form
                                                                           asks for (never a guarded or private
                                                                           value); prints each file's path; an id
                                                                           no row holds: one line, exit 1. 0.102.0: no
                                                                           brief for a job applied to, for one that is
                                                                           the same offer as a job applied to or as one
                                                                           whose brief is out, or for one that may be
                                                                           (asked on the Questions page, unless the other
                                                                           one is not sent yet): offers.gate,
                                                                           "no brief: J9 is the same offer as R1
                                                                           (applied 2026-10-03): the same job number",
                                                                           exit 1 after the other briefs
python -I track.py reopen [--weak] [--apply [--per-day N]]               the fits skipped only by a setting's cut the
                                                                           person's settings no longer make (APPLY_FITS
                                                                           =high, LONG_SHOTS_PER_DAY or WEAK_PER_DAY
                                                                           =0), never sent;
                                                                           --weak: also the old score grade's "weak
                                                                           fit" skips, for a fresh fit check; --apply
                                                                           sets them back to found (old fit result in
                                                                           the history row) for the next run, inside
                                                                           the person's places only; --per-day N: the
                                                                           newest N join the next run, N more each day;
                                                                           a cut whose stored fit is a hard gap under
                                                                           today's fit rules stays skipped
python -I track.py regrade [--apply]                                      every fit waiting to be sent (pending,
                                                                           to-apply, account-needed, needs-*) graded
                                                                           again from its stored fit under today's
                                                                           rules: a skip now is skipped with its
                                                                           reason, a changed grade is written; a sent
                                                                           job never changes (its hard gaps today are
                                                                           counted); a row the person is working on (an
                                                                           open to-do other than a sign-in click, or a
                                                                           PIPELINE entry) is held, never skipped; a
                                                                           dry run without --apply; --apply names what
                                                                           it saved
python -I track.py list [<status>]                                        one line per job
python -I track.py list --open | --count | --employer "<name>"            --open: the jobs that are not ended, tab-
                                                                           separated: id, status, grade, employer,
                                                                           title; --count: rows per status;
                                                                           --employer: that employer's rows
python -I track.py summary                                                counts by status (and screening verdict)
python -I track.py replies                                                sent jobs per fit grade: invited (a hiring
                                                                           step), rejected, closed, no reply, declined
                                                                           (the person's own no, no employer's answer)
python -I track.py sync [<journal.jsonl> ...] [--result <file>]           merge screening and preparation results
                                                                           into the tracker, print the queue (no
                                                                           journal: the settings' overrides applied,
                                                                           the queue printed again), and one "ask:"
                                                                           line per listed job and "years: <skill>"
                                                                           need the record has no years_<skill> for
                                                                           (0.100.0), the questions.py add line the
                                                                           turn runs; a need that names no single
                                                                           skill is one "years not asked:" line
                                                                           (0.103.0); an optional consent in a job's
                                                                           needs is left off, and said; then
                                                                           a script check of the prepared answers,
                                                                           reported only: one count line, and a
                                                                           line a job that would not pass. Example:
                                                                           "J7: form_answers.notice_period differs
                                                                           from the record". From 0.64.0 it logs the
                                                                           run's funnel row (once a journal, all
                                                                           four counts, as the workflow counts),
                                                                           prints one count line per grade ("this
                                                                           run: 9 jobs fit-checked at 4 employers: 2
                                                                           high, 5 skip") and the queue's lines of
                                                                           these journals' jobs only, with one line
                                                                           counting the others; --all: every pending
                                                                           job's line; --no-funnel: no row (a tune
                                                                           run). Each job it records unread is a
                                                                           problem of the open run with its link
                                                                           (0.88.0: "not read in full: P1 <link> (no
                                                                           text, linkedin)"); one unread at its second
                                                                           read in a row (its unread mark an earlier
                                                                           run's id or day: whatever runs between
                                                                           read other rows) is asked once on the
                                                                           Questions page, "<employer> · <title>: the
                                                                           posting could not be read in two runs.
                                                                           Prepare it unread, or skip it?" ("asked: <id>
                                                                           -> <question>"), never a second time; one
                                                                           answered "Prepare it unread" is prepared,
                                                                           grade unread ("prepared unread (your
                                                                           answer): <id> <employer> · <title>").
                                                                           --result (0.89.0): the workflow's result
                                                                           (its list or its counts, a JSON file): each
                                                                           model-stage drop it names by id is skipped,
                                                                           fit-hard ("fit: a hard gap: domain: load
                                                                           calculations (requirements check)"), and
                                                                           each found job that waits keeps the stages'
                                                                           answers (stage_answers), reused by the next
                                                                           run; without it, a journal of the model
                                                                           stages records no drop, in one line.
                                                                           0.102.0: each job of this run's queue is
                                                                           compared with the jobs applied to and the
                                                                           others to send (offers.settle): "same offer,
                                                                           left out: J9 | ... | repost of R1: ..." is
                                                                           ended; "held: J9 | ..." waits on a question
python -I track.py split [--apply]                                       split the tracker: one summary row per job
                                                                           and company, the rest in details/jobs/<id>.json
                                                                           and details/companies/<name>.json beside it.
                                                                           A dry run prints the counts and bytes before
                                                                           and after; --apply backs the tracker up
                                                                           (<TRACKER>.before-split-<date>.json), writes the
                                                                           details, proves that every row merges back
                                                                           exactly and only then replaces the tracker
                                                                           (a mismatch changes nothing and exits 1)
A split tracker keeps working with every command: set and brief open only the details they need; sync opens them all.
Statuses: found, pending, to-apply, account-needed, needs-person, needs-captcha, submitted, skipped, excluded, failed,
closed (the posting closed before it was sent: 404, 410, "no longer available"), declined (the person chose not to
apply: ethics, relocation, pay, other), as listed in templates/schemas/tracker.schema.json; another status is refused
(records.py check names an older row's). skipped is Claude's screening verdict (the posting does not fit the rules).
An ended job's reason code (0.67.0) is written by end and by every script that ends a job (sync: a fit's skip, from
its reason; regrade); a row without one is read by its note's words, as before. A status or note set without a code
removes the row's code, so a job opened again (reopen, set back to found or pending) holds none. Example: sync's
"fit: a hard gap: on-site in Oslo" carries reason fit-hard. sync also writes platform_key, cv_variant and mode_key into
a prepared job beside platform, variant and setup; an agent's platform_key outside the list is mapped and counted.
Caps (0.68.0), in characters at the write: note 120, to-do 120, wait 80, step name 60, outcome reason 120. A plan or
a wish (add, set to a status that is no event, wait, todo add, step add|set) over its cap is refused in one line
("the note is 163 characters, the cap is 120: shorten it"), nothing written; an event (set to submitted or an ending
status, sent, end, outcome, signed-in) is cut at a word's end with "..." and written ("the note was cut to 120
characters (it had 163)"), never after a digit or inside a link: a sent application never goes unrecorded. On add
and set, a key the row does not take, or a platform_key=, mode_key= or cv_variant= outside its list, is refused on a
plan; on an event (set to submitted or an ending, sent) it is left out and named ("left out: bogus= is no key of
track.py sent (known: ...)"), and a stray word too. end takes a detail over 60 characters as its note. outcome
refuses a key it does not take, as before 0.68.0. A sentence a script writes itself (sync's skip, regrade's) is
shortened to the cap; a text already in a record stays.
A sent job's later outcome is its stage in PIPELINE (approved, rejected, closed, declined), not its status: PIPELINE
changes only by step and outcome. A step is known by its position and is never removed; a job whose entry has
same_as=<id> writes into that entry. step add makes a pending entry approved, and an ended one approved again with its
outcome kept in the entry's history; an outcome replaces an earlier one the same way.
A waiting status (account-needed, needs-person, needs-captcha) gets waits_on {kind, since}, with the site's login when
the records name it; a job no longer waiting (sent, ended, or set back to found, pending or to-apply) keeps it only
in that history row, like a sent job's to-dos. A sent job never takes a waiting status (0.101.0: set refuses it): a wait
after the sending is waits_on and its to-do beside submitted. Example: `wait J7 needs-person "add your top skills"`.
'submitted' also sets applied=<today> when the job was not submitted before. A note about to be replaced is saved in
the job's history first and every change is appended there with its date, so the tracker says what happened and
when. A change of status into submitted, excluded, closed, declined, skipped or failed drops the job's to-dos: they
were about getting it sent. They are printed and kept in that history row ("todo_dropped"). Example: `set J1
submitted "sent"` prints "dropped 2 to-dos: approve the letter; press Submit". A to-do closes by itself
(0.115.0): each names its condition (closes; trackerlib.closes_of gives an older row its kind's default), and the
write that meets it takes it out into a history row ("todo_dropped"): step add (step, answer), outcome and received
(answer), set, sent, end and ends (status: sent or ended); @employer: on any job joined to its employer too
(status there: sent; an end is no move of the employer's).
Example: `todo J1 add waiting "the AI-interview link" closes=step@employer`, then `step J4 add ...`, J4 at an
employer joined to J1's, takes it out. A to-do names its session by id
(session=<id>), never by a title in its text: titles change. Both tracker shapes work: {jobs: [...]} and the older {companies: [{name, jobs: [...]}]}, where a job's note
is its "outcome". Add --env <job-search.env> anywhere to pick the env file.
Every write goes through recordlib.py: a file changed since this command read it is not written ("STALE: ... run
the command again", exit 3), and a value the command writes wrong is refused ("REFUSED: ...", exit 1).

sync also applies the person's employer-rule categories (EMPLOYER_RULES, see employer.py) to each employer's category
checks: an "exclude" category excludes it, a "discuss" category sets its verdict to "discuss" (its jobs are
prepared and sent like any other; the person decides only if the employer answers with a hiring step), and the
checks are written to EMPLOYER_CHECKS. An employer the run did not screen keeps its verdict, and its prepared jobs
are attached: only an excluded employer stops. A
second check against the person's own rules (own: excl-own:) adds own_level beside its finding, and the verdict uses it.
sync reads workflow journals (rows {type: started, agentId, label} and {type: result, agentId, result}); an agent's
label is "<kind prefix><company name>" (cut at 20 characters before 0.44.0). By default the kinds are the ones workflows/
screen-and-prepare.js writes (exclusion: excl-judge:, excl-verify:, excl-screen:, then excl-quick:, the cheap check; own: excl-own:; prep: prep-jobs:,
whose result may be the path of the JSON file the agent wrote, then prep-fit:, the fit check alone, used when no
file was written because no job fitted). The two are merged by job id: the fit check's fields, with the file's
over them (from 0.44.1 the file holds only the jobs to apply to). A prepared job whose review is still "due" is
held like an unread posting: no prep, "found", marked unreviewed, so the next run prepares it again; so is an apply
job the form step left out of its file, or every one when it wrote no readable file (a file that is no JSON too).
From 0.63.0 a review that is anything but exactly "done" is held the same way ("Done", "" or null went on to a prep
before). An employer whose full check completed (a clean screen, or a second check after it) gets "screened":
<today>, which workflow_args.py --screen reads.
The script check (0.63.0), reported only. After the tracker is saved, sync says what a script finds in each apply
job of the prepared files: one count line, "script check (reported only; the review agent decides): 6 apply jobs, 4
would pass, 2 would not", then one line a job that would not pass, with the key or the reason and never a value:
"<id>: <why>". It changes no job's review, holds and releases nothing, writes no file and never changes the exit
code: the review agent reviews every prepared job, as before. The whys: it has a letter or a draft answer, which no
script reads; a pledge is answered (a question the fit check marked pledge, or a statement that starts "I certify"
and the like); a guarded item (<item>) is answered with a value (date of birth, street address, references,
criminal record, relatives at the company, health, by the key or by the question's words: age, arrest, a background
check, knowing anyone at the company, accommodations and the like); form_answers.<key> is not one of its select's
options; form_answers.<key> is not in the record (a pending answer counts as none), cannot be
compared (not a text) or differs from the record (blanks apart); the salary cannot be checked, does not end in 0
or 5 (paylib) or is not the job's pay figure as typed (pay_typed: pay in the run's jobs/<employer>.json beside the
prepared file); its answers or the master record cannot be read. "Would pass" is no review: a keyed answer that
equals the record is NOT proof that its key fits the question. Example: a visa question answered "Yes" with the key
willing_to_relocate equals the record and is wrong.
Older runs, search-result files to merge and per-company decisions
come from the "sync" part of the TRACKER_SETTINGS file (see templates/tracker-settings-example.json).
"""
import argparse
import collections
import copy
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cascade  # noqa: E402
import choices  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import loginlib  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import (DETAILS, ENDED_STAGE, ENDED_STATUS, ISO_DATE, STATUSES, TODO_KINDS, WAITING_STAGE,  # noqa: E402
                        applied_on, as_result, companies, employer_link, entries, expand, expand_company,
                        job_urls, last_word, login_of, no_answer, process_jobs,
                        workday_host, flat_jobs, is_company_shape, json_indent, load_settings, needs_of,
                        note_key, parse_value, pipeline_entry, result_file, split_tracker, link_key,
                        waits_on_account, waits_on_person, write_json)
from trackerlib import (DETAIL_MAX, MODES, PLATFORM_KEYS, REASON_STATUS, REASONS,  # noqa: E402
                        cv_variant, cv_variants, fit_reason, is_sent, is_to_send, is_waiting, mode_key,
                        no_pay, platform_key, reason_code, set_reason)
from trackerlib import PAGES_BEHIND, UNREAD_ASK, UNREAD_OPTIONS, graded_stamp, unread_answers  # noqa: E402
from trackerlib import EVENT_TODO, FULL_CHECK_TODO, STEP_STATES, screen_need, screened_on, todo_text, waited_from  # noqa: E402
from trackerlib import CAPS, capped, is_over, known_pairs, set_login, shorten, site_key  # noqa: E402
from trackerlib import ends_at, ends_kind, ends_text, sign_in_asks  # noqa: E402  (0.89.0: the posting's end)
from trackerlib import CLAUDE_PREFIX, TODO_OWNERS  # noqa: E402  (0.96.0: a to-do's owner is a field)
from trackerlib import STEP_KINDS, STEP_RESULTS, step_closed, step_kind_of  # noqa: E402  (0.96.0: a step's kind)
from trackerlib import open_needs, optional_consent  # noqa: E402  (0.103.0)
from trackerlib import CLOSED_WORDS, sent_day  # noqa: E402  (0.96.0: a closed role is never recorded rejected)
from trackerlib import CLOSES_ON, closes_fault, closes_of, process_owner  # noqa: E402  (0.115.0: what closes a to-do)
import cli  # noqa: E402
import vectors  # noqa: E402  (0.125.0)
import web  # noqa: E402  (0.109.0: a link is http or https)

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
    # Every command prints names, titles and notes: UTF-8 on both streams, so a letter outside the console's code page
    # (cp1252) is printed as itself, never "?", and a sent job is still recorded (before, set_one's line ended in a
    # traceback before the save).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

args = sys.argv[1:]
env_arg = None
if "--env" in args:
    i = args.index("--env")
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_arg = args[i + 1]
    del args[i:i + 2]
env = jsenv.load(env_arg, __file__)
PATH = env.path("TRACKER")
today = datetime.date.today().isoformat()


# A waiting status (is_waiting) and its waits_on kind: the keys are the schema's status_waiting group (the tests
# compare the two).
WAIT_KIND = {"account-needed": "account", "needs-person": "person", "needs-captcha": "captcha"}
# A prepared fit the sync's queue lines list: pending, and to-apply (queue --plan's batch, 0.68.0), alike.
PLANNED = ("pending", "to-apply")
# The employer verdicts whose prepared jobs sync attaches (a verdict_overrides entry of another holds them).
OPEN_VERDICTS = el.ATTACHED_WORDS  # ("clear", "allow", "discuss"): one place, employerlib (0.85.0)


def load():
    """The tracker as the store read it (its base kept there: recordlib refuses a moved base). The commands that read
    ended jobs' rows (summary, replies, reopen, regrade) read the archived ones too (0.78.0: scope all); list reads
    them from the index alone; a write to an archived job takes it back (st.find, st.put)."""
    try:
        data = st.tracker(scope="all" if args[:1] in (["summary"], ["replies"], ["reopen"], ["regrade"]) else "live")
    except ValueError as problem:  # an old tracker cut short or no JSON (the new layout ends in its own line)
        sys.exit(f"{PATH}: not readable JSON ({problem})")
    if not st.base():
        sys.exit(f"no tracker at {PATH}")
    return data


def title_of(job):
    return job.get("title") or (job.get("prep") or {}).get("title", "")


# The keys set, sent and add take (0.68.0): a job row's keys the scripts read. Another key is refused on a wish
# (add, set to a status that is no event) and left out, named, on an event (sent, set to submitted or an ending).
# Left out, as the commands own them: id and status (the arguments), history, prep, todo, waits_on (written by
# their commands), reason and reason_detail (end's), the note's older name outcome (note= writes it), details and
# prep_apply_url (the split layout's: a details= by hand made a row no command could open), unread, unreviewed and
# reopened (sync's and reopen's marks).
SET_KEYS = ("cv", "letter", "apply_url", "url", "title", "location", "work_mode", "mode", "setup", "salary_note",
            "note", "platform", "platform_key", "mode_key", "cv_variant", "variant", "repeat_of", "found_by", "date",
            "search", "applied", "pay_posted", "login", "posted", "country", "other_urls", "grade",
            "salary", "salary_target_eur", "company", "found_term", "ends")
# Keys whose value is a day (YYYY-MM-DD, a day of the calendar): another value is refused on a wish, left out on an
# event.
DATE_KEYS = ("applied",)
# Keys whose value is a link (other_urls: a list of them): http or https only, another scheme refused on a wish and
# left out on an event (0.109.0). Example: apply_url=file:///C:/x -> "apply_url= is no web link (file:): ...".
LINK_KEYS = ("url", "apply_url", "other_urls")


def is_pair(arg):
    """True when an argument is a key=value pair, not a note: its key is one of SET_KEYS, or it holds no space (set
    and sent alike). Example: "letter=none" -> True; "ref=AB12 confirmed" -> False."""
    key, eq, _ = arg.partition("=")
    return bool(eq) and bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)) and (key in SET_KEYS or " " not in arg)


def real_date(value):
    """True for YYYY-MM-DD that is a day of the calendar. Example: "2026-02-30" -> False."""
    if not ISO_DATE.fullmatch(str(value or "")):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def fields(pairs, event=False, command="track.py set"):
    """{key: value} of key=value pairs whose key is one of SET_KEYS (trackerlib.known_pairs: another is refused, or
    on an event left out and named). platform_key=, mode_key= and cv_variant= take a key of their list (other
    too), else are refused with it (0.67.0); on an event such a key is left out and named, the record written
    (0.68.0). cv= and platform= also write cv_variant and platform_key beside them, mapped. mode= stays the free
    text it always was. A note= over its cap: refused, or cut on an event. other_urls= is a list, comma-separated."""
    out = {}
    for key, value in known_pairs(pairs, SET_KEYS, event, command):
        if key == "note":
            value = capped("note", value, event)
        if key == "other_urls":
            value = [u.strip() for u in value.split(",") if u.strip()]
        bad = next((web.not_kept(key, u) for u in (value if key == "other_urls" else [value]) if web.not_kept(key, u)),
                   "") if key in LINK_KEYS else ""
        if bad:  # 0.109.0: a file:/// or data: link is never kept, so no script or Chrome opens it
            if not event:
                sys.exit(bad)
            print(f"left out: {bad}")
            continue
        if key in DATE_KEYS and value and not real_date(value):
            if not event:
                sys.exit(f"{key} is a date, YYYY-MM-DD: got {no_pay(value)[:30]!r}")
            print(f"left out: {key}= is no date, YYYY-MM-DD")
            continue
        if key == "ends" and value:
            # A posting's end date (0.89.0): a date, or a date-time with its offset; one without it is its date.
            if not cascade.ends_value(value):
                if not event:
                    sys.exit(f"ends is a date, YYYY-MM-DD, or a date-time with its offset: got {no_pay(value)[:30]!r}")
                print("left out: ends= is no date, YYYY-MM-DD, nor a date-time with its offset")
                continue
            value = cascade.ends_value(value)
        out[NOTE if key == "note" else key] = value
    lists = {"platform_key": PLATFORM_KEYS, "mode_key": MODES}
    if "cv_variant" in out or "cv" in out:
        variants = cv_variants(env)
        lists["cv_variant"] = variants + ("other",)  # other: what the mapper writes for a CV it cannot name
    for key, allowed in lists.items():
        if key in out and out[key] not in allowed:
            if not event:
                sys.exit(f"{key} must be one of {', '.join(allowed)}: got {out[key]!r}")
            print(f"left out: {key}= is not one of {', '.join(allowed)}")
            del out[key]
    if out.get("cv") and "cv_variant" not in out and out["cv"] != "none":
        out["cv_variant"] = cv_variant(out["cv"], variants)
    if out.get("platform") and "platform_key" not in out:
        out["platform_key"] = platform_key(out["platform"])
    return out


TODO_KEYS = ("where", "due", "link", "login", "session", "since", "owner", "closes")


def todo_line(n, item):
    extra = [f"{k} {item[k]}" for k in ("since", "due", "where", "session", "login", "owner", "closes") if item.get(k)]
    return f"{n:2} {item.get('kind', 'todo'):8} {item.get('text', '')}" + (f"  [{', '.join(extra)}]" if extra else "")


def todo_command(row, action, rest):
    """Add, remove or list the to-dos of one job. They live in the job's summary row, so a split tracker needs no
    detail file here. Returns True when the row changed."""
    todo = row.get("todo") or []
    if action == "list":
        print("\n".join(todo_line(n, t) for n, t in enumerate(todo, 1)) or "no to-dos")
        return False
    if action == "add":
        if len(rest) < 2:
            sys.exit('todo <id> add <kind> "<text>" [key=value ...]')
        kind, text = rest[0], rest[1].strip()
        if kind not in TODO_KINDS:
            sys.exit(f"kind must be one of {', '.join(TODO_KINDS)}")
        if not text:
            sys.exit("a to-do needs its text")
        if CLAUDE_PREFIX.match(text):  # 0.96.0: the owner is a field, never a word in the text
            sys.exit('a to-do of Claude\'s own is owner=claude, its text without "Claude:": nothing written')
        item = {"kind": kind, "text": capped("to-do", text, False), "since": today}  # a wish: 120 (0.68.0)
        closes = ""
        for pair in rest[2:]:
            key, eq, value = pair.partition("=")
            if not eq or key not in TODO_KEYS:
                sys.exit(f"expected one of {', '.join(k + '=' for k in TODO_KEYS)} got {pair!r}")
            if key in ("due", "since") and not real_date(value):
                sys.exit(f"{key} is a date, YYYY-MM-DD: got {value!r}")
            if key == "where" and value not in ("pc", "phone"):
                sys.exit("where is pc or phone")
            if key == "owner" and value not in TODO_OWNERS:
                sys.exit(f"owner is {' or '.join(TODO_OWNERS)}")
            if key == "closes":
                closes = value
                continue
            item[key] = value
        if kind == "working":  # 0.97.0: Claude is on it: always Claude's, never a to-do of the person's
            if item.get("owner", "claude") != "claude":
                sys.exit("a working to-do is Claude's: owner=claude or none: nothing written")
            item["owner"] = "claude"
        # 0.115.0: every new to-do names what takes it out, the one given (checked: its closer reads it) or its kind's
        # default (trackerlib.closes_of). closes=login:<site> and question:<id> name the site and the question too.
        fault = closes_fault(closes, item) if closes else ""
        if fault:
            sys.exit(f"{fault}: nothing written")
        if closes.startswith("login:"):
            item["login"] = closes[6:]
        if closes.startswith("question:"):
            item["question"] = closes[9:]
        item["closes"] = closes or closes_of(item, row)
        row["todo"] = todo + [item]
        print("added:", todo_line(len(todo) + 1, item))
        return True
    if action == "done":
        which = rest[0] if rest else ""
        key, eq, value = which.partition("=")
        if which == "all":
            gone = list(todo)
        elif which.isdigit() and 1 <= int(which) <= len(todo):
            gone = [todo[int(which) - 1]]
        elif which.isdigit() and not todo:  # the to-dos are gone: nothing removed, the caller says where they went
            gone = []
        elif eq and key in ("kind", "session"):
            # No kind counts as todo (RULES/run.md; 0.96.0: an older "info" is migrated to todo).
            gone = [t for t in todo if (t.get(key) or ("todo" if key == "kind" else "")) == value]
        else:
            sys.exit(f"todo <id> done <n>|all|kind=<kind>|session=<id>: this job has {len(todo)} to-do(s)")
        left = [t for t in todo if not any(t is g for g in gone)]
        if left:
            row["todo"] = left
        else:
            row.pop("todo", None)
        print(f"removed {len(gone)} to-do(s)" + (": " + "; ".join(t.get("text", "") for t in gone) if gone else ""))
        return bool(gone)
    sys.exit("todo <id> add|done|list")


# --- sync ---------------------------------------------------------------------------------------------------------
REPLIES = []  # each result of results() as the journal wrote it, at the same place: the script check reads a path there
STARTED = []  # every agent's label as the journals started it, a failed one too (the funnel row counts them)


# A journal's result, read as trackerlib.as_result reads it (JSON text, a dict's text, or the path of a JSON file).
def results(journals):
    done = []
    del REPLIES[:]
    del STARTED[:]
    for journal in journals:
        try:
            with open(journal, encoding="utf-8-sig") as f:
                lines = [(n, line) for n, line in enumerate(f, 1) if line.strip()]
        except (OSError, ValueError) as problem:
            sys.exit(f"sync: {journal}: not readable ({type(problem).__name__}): nothing was changed")
        rows = []
        for n, line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                row = None
            if isinstance(row, dict):
                rows.append(row)
            elif n == lines[-1][0]:  # a run stopped while writing its last line: the rest is read
                print(f"sync: {journal}: line {n} is no JSON object (cut when the run stopped?): left out")
            else:
                sys.exit(f"sync: {journal}: line {n} is no JSON object: nothing was changed")
        labels = {r["agentId"]: r.get("label", "") for r in rows if r.get("type") == "started" and "agentId" in r}
        STARTED.extend(labels.values())
        done += [(labels.get(r.get("agentId"), ""), as_result(r.get("result"))) for r in rows
                 if r.get("type") == "result"]
        REPLIES.extend(r.get("result") for r in rows if r.get("type") == "result")
    return done


def named(jobs):
    """The jobs of an agent's answer that say which job they are."""
    return [j for j in jobs if isinstance(j, dict) and isinstance(j.get("id"), str)]


def usable(done, verdict_kinds):
    """The journals' results the employer loop can read: a checks value that is no list is left out of its result, a
    check that is no object out of its checks, a job that is no object with an id out of its jobs, and a result of verdict_kinds (the screen and refute labels) with no
    verdict counts as none (None in its place: REPLIES keeps the same order), each with one line, before anything is
    written. Example: "sync: screen:Acme Corp: no verdict: the result left out"."""
    out = []
    for label, value in done:
        if isinstance(value, dict) and "checks" in value:
            checks = value["checks"]
            if not isinstance(checks, list):
                print(f"sync: {label}: its checks are no list: left out")
                value = {k: v for k, v in value.items() if k != "checks"}
            elif not all(isinstance(k, dict) for k in checks):
                print(f"sync: {label}: {sum(not isinstance(k, dict) for k in checks)} check(s) that are no object: "
                      "left out")
                value = dict(value, checks=[k for k in checks if isinstance(k, dict)])
        if isinstance(value, dict) and isinstance(value.get("jobs"), list) and len(named(value["jobs"])) < len(value["jobs"]):
            print(f"sync: {label}: {len(value['jobs']) - len(named(value['jobs']))} job(s) with no id: left out")
            value = dict(value, jobs=named(value["jobs"]))
        if isinstance(value, dict) and any(p and label.startswith(p) for p in verdict_kinds) \
                and not isinstance(value.get("verdict"), str):
            print(f"sync: {label}: no verdict: the result left out")
            value = None
        out.append((label, value))
    return out


# --- sync: the script check of a prepared job (0.63.0), reported only ---------------------------------------------
# What a script can compare in a prepared job: each keyed answer with the record, the guarded items, a pledge, a
# select's options, the salary. It decides nothing. sync prints what it found and changes no job, no record and no
# exit code: the review agent reviews every prepared job, as before 0.63.0. A keyed answer that equals the record is
# NOT proof that the key fits its question, which is why this check only reports. Example: a pledge and a visa
# question, both answered "Yes" with the key willing_to_relocate, equal the record and are both wrong.
FROM_PROFILE = "from the profile"  # a guarded item's answer with no value: the session types the person's own
# The guarded items of the workflow's own sentence (screen-and-prepare.js, NEVER_INVENT; the tests compare the two):
# each profile key (profilelib.FORM_FACTS) with the sentence's words for it and the words a form asks it in.
GUARDED = {
    "birth_date": ("date of birth", r"date of birth|birth ?date|birthday|year of birth|\bdob\b|\bborn\b|\bage\b|"
                                    r"how old"),
    "address": ("street address", r"\bstreet\b|\baddress\b|\bpostcode\b|\bpostal code\b|\bzip\b|home location"),
    "references": ("references", r"\breferences?\b|\breferees?\b"),
    "criminal_record": ("criminal record", r"criminal|convict|felony|misdemeanou?r|\boffen[cs]es?\b|\barrest|"
                                           r"background check"),
    # "work at" or "work for" counts only beside a person it could be about: "authorised to work for any employer"
    # asks no relative.
    "relatives": ("relatives at the company", r"\brelatives?\b|\brelated to\b|family members?|know anyone|"
                                              r"anyone you know|employees? of|\b(relative|family|friend|spouse|"
                                              r"partner|anyone|someone|somebody)s?\b[^.?!]*\bwork(s|ed|ing)? "
                                              r"(at|for)\b"),
    "health": ("health", r"\bhealth\b|disabilit|\bmedical\b|\billness|\baccommodations?\b"),
}
NOT_A_STREET = re.compile(r"(?i)\b(e-?mail|web|website|ip|url|linkedin)\s+address\b")
# A statement to tick, by its first words, for a form whose questions the fit check did not read.
PLEDGE = re.compile(r"(?i)^\W*i,? (hereby )?(certify|confirm|declare|acknowledge|agree|attest|consent|understand|"
                    r"authori[sz]e)\b")
CHECK_DATA = {}  # what the check reads once a sync: the record's answers, each run's pay figures
CHECKED, NOT_RUN = [], []  # (job id, "" when it would pass, else why not); the errors that stopped a check


def check_data():
    """The record's form answers ({key: answer}, None when the master record cannot be read) and the pay figures
    found so far, read once a sync."""
    if not CHECK_DATA:
        import careerlib
        try:
            CHECK_DATA["answers"] = careerlib.answers_given(careerlib.record(env))
        except (SystemExit, OSError, ValueError):
            CHECK_DATA["answers"] = None
        CHECK_DATA["pay"] = {}
    return CHECK_DATA


def prepared_path(done, name):
    """The path of an employer's newest readable prepared file, as its form step's reply names it, or ""."""
    at = max((i for i, (label, value) in enumerate(done) if label == "prep-jobs:" + name and isinstance(value, dict)),
             default=-1)
    return result_file(parse_value(REPLIES[at])) if 0 <= at < len(REPLIES) else ""


def pay_of(prepared, company, job_id):
    """The job's pay figure as (amount, currency, period), or None: read from the run's own jobs files beside the
    prepared file (<outDir>/jobs/*.json, which workflow_args.py writes), never printed."""
    import paylib
    if not prepared:
        return None
    folder = os.path.join(os.path.dirname(os.path.abspath(prepared)), "jobs")
    known = check_data()["pay"]
    if folder not in known:
        known[folder] = {}
        for file in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            try:
                with open(os.path.join(folder, file), encoding="utf-8-sig") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                continue
            jobs = data.get("jobs") if isinstance(data, dict) else None
            for j in jobs if isinstance(jobs, list) else []:
                if isinstance(j, dict) and j.get("id") is not None and j.get("pay"):
                    known[folder].setdefault((data.get("name"), str(j["id"])), j["pay"])
    return paylib.figure(known[folder].get((company, str(job_id))))


def guarded_item(key, question):
    """The guarded item an answer is about, by its key or its question's words, or "". Example: "Date of birth"."""
    if key in GUARDED:
        return GUARDED[key][0]
    asked = NOT_A_STREET.sub(" ", str(question or ""))
    return next((label for label, words in GUARDED.values() if re.search("(?i)" + words, asked)), "")


def asked_of(job, question):
    """What the fit check read of a question of the form, {question, kind, options}, found by its words (case, blanks
    and its last mark apart), or {} when it read none."""
    plain = lambda text: re.sub(r"[\s*:?.!]+$", "", " ".join(jsenv.plain(text or "").split()))  # noqa: E731
    want = plain(question)
    read = job.get("questions") if isinstance(job.get("questions"), list) else []
    return next((q for q in read if isinstance(q, dict) and want and plain(q.get("question")) == want), {})


def would_not_pass(job, answers, pay):
    """"" when the script finds nothing against the prepared job, else the first thing it finds, naming a key and
    never a value. It finds: a letter or a draft answer (it reads neither); an answer to a pledge (a question the fit
    check marked pledge, or a statement that starts "I certify", "I confirm" and the like); a guarded item answered
    with a value; a select's answer that is not one of its options; an answer with no key, with a key the record
    lacks or holds as no text, or that differs from the record's answer (blanks apart; an answer with no key is not
    compared); a salary that is neither 0
    nor the job's own pay figure rounded by paylib (pay: its amount, currency and period, or None).
    Finding nothing proves little: a keyed answer that equals the record may still answer another question than
    its key's. So this is a report for the reader and for later numbers, never a review."""
    import paylib
    if answers is None:
        return "the master record cannot be read"
    if str(job.get("letter_pdf") or "").strip() or str(job.get("letter_txt") or "").strip():
        return "it has a letter, which no script reads"
    given = job.get("answers")
    if not isinstance(given, list):
        return "its answers cannot be read"
    same = lambda text: " ".join(str(text).split())  # noqa: E731
    for a in given:
        if not isinstance(a, dict) or not isinstance(a.get("answer"), str):
            return "an answer cannot be read"
        if a["answer"].lstrip().lower().startswith("draft:"):
            return "it has a draft answer, which no script reads"
        key = a.get("key").strip() if isinstance(a.get("key"), str) else ""
        key = key[len("form_answers."):] if key.startswith("form_answers.") else key
        asked = asked_of(job, a.get("question"))
        if asked.get("kind") == "pledge" or PLEDGE.search(str(a.get("question") or "")):
            return "a pledge is answered"
        item = guarded_item(key, a.get("question"))
        if item and same(a["answer"]).lower() != FROM_PROFILE:
            return f"a guarded item ({item}) is answered with a value"
        options = asked.get("options") if asked.get("kind") == "select" else None
        if isinstance(options, list) and options and same(a["answer"]) not in [same(o) for o in options]:
            return (f"form_answers.{key}" if key else "an answer") + " is not one of its select's options"
        if not key:
            # 0.97.0: the workflow gives an answer from outside form_answers no key (a profile value, "from the
            # profile"): it is not compared, never a fault (seen 13 Dec 2026: two postings reported for it).
            continue
        if key not in answers:
            return f"form_answers.{key} is not in the record"
        if not isinstance(answers[key], str):
            return f"form_answers.{key} cannot be compared (not a text)"
        if same(a["answer"]) != same(answers[key]):
            return f"form_answers.{key} differs from the record"
    salary = job.get("salary")
    if isinstance(salary, bool) or not isinstance(salary, (int, float)):
        return "the salary cannot be checked (not a number)"
    if salary == 0:
        return ""
    if not pay:
        return "the salary cannot be checked (no pay figure of the job is read)"
    try:
        rounded, typed = paylib.typed(salary, pay[1], pay[2]), paylib.typed(*pay)
    except (ValueError, OverflowError):  # a number no figure can be (JSON's NaN or Infinity)
        return "the salary cannot be checked (not a number)"
    if rounded != salary:
        return "the salary does not end in 0 or 5 (paylib)"
    if typed != salary:
        return "the salary is not the job's pay figure as typed (pay_typed)"
    return ""


# 0.97.0: years of experience have one source, the record's years_of_experience line and its per-skill years_<skill>
# answers (skills/apply/SKILL.md); a line with no total gives the applier a NEED, never a number from prose (seen 13 Dec
# 2026: "11" typed from a reason line). Example: "Java 9, Spring 7" -> NEED: total years.
TOTAL_YEARS = re.compile(r"(?i)\btotal\b\D{0,12}\d")


def years_lines(env):
    """The brief's years lines: "years: <years_of_experience> | java 9 (years_java)", and a NEED line when the record
    holds no total; one line when the record cannot be read."""
    import careerlib
    try:
        given = careerlib.answers_given(careerlib.record(env))
    except (SystemExit, OSError, ValueError):
        return ["NEED: total years (the master record cannot be read)"]
    line = str(given.get("years_of_experience") or "").strip()
    skills = [f"{k[len('years_'):]} {str(v).strip()} ({k})" for k, v in sorted(given.items())
              if k.startswith("years_") and k != "years_of_experience" and str(v or "").strip()]
    out = ["years: " + " | ".join(x for x in [line] + skills if x)] if line or skills else []
    if not TOTAL_YEARS.search(line):
        out.append("NEED: total years (form_answers.years_of_experience has no total): a form's total waits for "
                   "the person")
    return out


YEARS_NEED = re.compile(r"(?i)^\s*years:\s*(.+?)\s*$")
# A "years:" need that is no single skill's name (0.103.0): a sentence, a list, or a word of either.
NO_SKILL = re.compile(r"(?i)[,;:()|&]|\s/\s|\b(any|not|no|all|each|every|other|others|and|or|the|is|are|in|of|with|for|"
                      r"named|missing|skills?|record|form_answers|etc|e\.g)\b|\ban?\s")


def years_asks(jobs):
    """0.100.0: one "ask:" line per job and skill whose prepared needs hold "years: <skill>" and the record has no
    years_<skill> answer, so the person is asked before the application (seen 15 Dec 2026: skills with no years figure
    waited for the apply step). Example: 'ask: questions.py add fact "Years of C++?" key=years_cpp job=J7 --new-key'.
    A need that names no single skill (NO_SKILL, or over 4 words or 40 characters) gets one line that names its job,
    no question and no key (0.103.0: a whole sentence was cut at 60 characters and asked as a skill)."""
    import careerlib
    out, unread, unclear = [], "", []
    try:
        given = careerlib.answers_given(careerlib.record(env))
    except (SystemExit, OSError, ValueError) as problem:  # every skill is asked: said, so nobody wonders why
        given, unread = {}, type(problem).__name__
    seen = set()
    for job in jobs:
        for need in needs_of(job.get("prep") or {}):
            m = YEARS_NEED.match(str(need))
            if not m:
                continue
            given_name = re.sub(r"\s*\([^)]*\)\s*$", "", m.group(1)).strip()  # "Go (production)": Go
            if NO_SKILL.search(given_name) or len(given_name.split()) > 4 or len(given_name) > 40:
                unclear += [job["id"]] if job["id"] not in unclear else []
                continue
            # The line is run as printed: only letters, digits, spaces and + # . - / reach it.
            skill = re.sub(r"[^\w +#./-]", "", given_name).strip()
            name = jsenv.plain(skill).replace("++", "pp").replace("#", "sharp")  # C++ -> cpp, C# -> csharp
            slug = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
            if not slug or (job["id"], slug) in seen:  # no name to key it by, or asked already for this job
                continue
            seen.add((job["id"], slug))
            if not str(given.get("years_" + slug) or "").strip():
                out.append(f'ask: questions.py add fact "Years of {skill}?" key=years_{slug} job={job["id"]} '
                           "--new-key")
    if unread and out:
        out.insert(0, f"years: the master record is not read ({unread}): every skill's years asked")
    return out + [f"years not asked: {i}: a need of its form names no single skill: read its form, then ask one skill a "
                  'question (questions.py add fact "Years of Kotlin?" key=years_kotlin job=<id> --new-key)'
                  for i in unclear]


def script_check(done, name, file_jobs, merged):
    """What the script finds in each apply job of an employer's prepared file, added to CHECKED for sync to print.
    It reads the jobs and changes nothing: no job's review, no record, no file. An error in it is one line of the
    report (NOT_RUN), never the sync's."""
    try:
        data, prepared = check_data(), prepared_path(done, name)
        for j in file_jobs if isinstance(file_jobs, list) else []:
            if isinstance(j, dict) and j.get("action") == "apply":
                job = merged.get(j.get("id"), j)
                CHECKED.append((j.get("id"), would_not_pass(job, data["answers"], pay_of(prepared, name, j.get("id")))))
    except Exception as problem:  # noqa: BLE001 - a report never stops the sync
        NOT_RUN.append(type(problem).__name__)


def report_check():
    """The script check's lines: the count, then one line a job that would not pass. Example: "script check (reported
    only; the review agent decides): 6 apply jobs, 4 would pass, 2 would not", then "J7: form_answers.notice_period
    differs from the record"."""
    try:
        if CHECKED:
            fails = [(job_id, why) for job_id, why in CHECKED if why]
            print(f"script check (reported only; the review agent decides): {len(CHECKED)} apply "
                  f"job{'s' if len(CHECKED) != 1 else ''}, {len(CHECKED) - len(fails)} would pass, {len(fails)} would "
                  "not")
            for job_id, why in fails:
                print(f"{job_id}: {why}")
        for name in NOT_RUN:
            print(f"script check: not run ({name})")
    except Exception:  # noqa: BLE001 - a report never stops the sync
        pass


def prep_of(done, names, name, preps):
    """The prepared jobs of one employer: the fit check's result (every job, a skip too) with the prepared-jobs file's
    fields over it, by job id. From 0.44.1 the file holds only the jobs to apply to, each with review; an older file
    holds every job, with the fit check's fields, and the same merge gives the same result.
    An apply job with no review is due when the same run had a form step (one after the fit check in the journal):
    the step left it out, wrote no readable file, or wrote no review. Sync holds it for the next run. A run with no
    form step (APPLY=list, or no job fitted) keeps the fit check's result, and an older file never holds a job.
    The file's apply jobs also go to script_check (0.63.0), which reads them for its report and changes nothing."""
    file_prep = newest(done, names, name, ["prep-jobs:"])
    fit_kinds = [p for p in preps if p != "prep-jobs:"]
    fit_prep = newest(done, names, name, fit_kinds)
    if not fit_prep:
        script_check(done, name, (file_prep or {}).get("jobs", []), {})
        return file_prep
    file_jobs = named((file_prep or {}).get("jobs") or [])
    jobs = {j.get("id"): j for j in fit_prep.get("jobs", [])}
    for j in file_jobs:
        jobs[j.get("id")] = {**jobs.get(j.get("id"), {}), **j}
    script_check(done, name, file_jobs, jobs)
    fit_at = last_at(done, name, fit_kinds)
    form_ran = fit_at >= 0 and any(label == "prep-jobs:" + name for label, _ in done[fit_at + 1:])
    older_file = any("requirements" in j or "score" in j or j.get("action") == "skip" for j in file_jobs)
    if form_ran and not older_file:
        jobs = {i: {**j, "review": "due"} if j.get("action") == "apply" and "review" not in j else j
                for i, j in jobs.items()}
    return {**fit_prep, **{k: v for k, v in (file_prep or {}).items() if k != "jobs"}, "jobs": list(jobs.values())}


def last_at(done, name, prefixes):
    """Where the newest result of these kinds for this whole name is in done (journals in the order given, then their
    own order), or -1. Example: a second check after the screen of the same run has the higher index."""
    return max((i for i, (label, value) in enumerate(done) if isinstance(value, dict)
                and any(label == p + name for p in prefixes)), default=-1)


def screen_clean(result, categories):
    """A screen that needs no second check: no exclusion, and every category of the person's rules checked clear."""
    checks = {k.get("category"): k.get("status") for k in result.get("checks", []) if isinstance(k, dict)}
    return result.get("verdict") != "exclude" and all(checks.get(c) == "clear" for c in categories)


def newest(done, names, name, prefixes):
    # A label carries the whole company name: an exact match first, the first prefix (newest run) first. A run before
    # 0.44.0 cut the name at 20 characters, so a 20-character label is then matched by prefix, unless it is another
    # employer's whole name (names: every employer in the tracker). Seen: "Acme" took the result of "Acme Defence".
    for exact in (True, False):
        for prefix in prefixes:
            found = [v for label, v in done if label.startswith(prefix) and isinstance(v, dict)
                     and (label[len(prefix):] == name if exact else
                          len(label) - len(prefix) == 20 and label[len(prefix):] not in names
                          and name.startswith(label[len(prefix):]))]
            if found:
                return found[-1]
    return None


def merge_found(data, files, archived=(), fault=None):
    # New jobs from search-result files ({companies: [{name, jobs}]}) join the tracker; a known company gets the new
    # jobs appended to its own list. archived (the new layout, 0.79.0): the archived jobs' index rows: a found job of
    # one is known, as the old tracker's ended row is. On both layouts (0.80.1) a found job is not added, with one
    # line, when it has no id (or one that is no text), its id is another employer's job (live or archived), comes a
    # second time in this run, or fault (the store's found_fault) refuses it; so no found job can stop the write, and
    # sync goes on. A new company whose found jobs were all refused is not added either.
    known = {c["name"]: c for c in data["companies"]}
    gone, owners, added = {}, {}, []
    for k in archived:
        gone.setdefault(k.get("employer", ""), set()).add(k.get("id"))
    # Every employer of an id, in the tracker's order: an old tracker may already hold one id on two rows. A row with
    # no id of its own (records.py check names it) owns none.
    for c in data["companies"]:
        for j in c.get("jobs") or []:
            if isinstance(j.get("id"), str):
                owners.setdefault(j["id"], []).append(c["name"])
    for k in archived:
        owners.setdefault(k.get("id"), [k.get("employer", "")])
    no_id = "is no job id the records take (a file name, no other id ignoring case): not added"
    for path, origin in files:
        shown = path
        path = path if os.path.isabs(path) else os.path.join(env.home, path)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8-sig") as f:
                found = json.load(f)
        except (OSError, ValueError) as problem:
            sys.exit(f"sync: the merge file {shown} is not readable JSON ({problem}): nothing was changed")
        found = found.get("companies", []) if isinstance(found, dict) else None
        if not isinstance(found, list) or not all(isinstance(c, dict) and c.get("name") for c in found):
            sys.exit(f"sync: the merge file {shown} is no {{companies: [{{name, jobs}}]}}: nothing was changed")
        for c in found:
            jobs = []
            for j in c.get("jobs") or []:
                if not isinstance(j, dict) or not isinstance(j.get("id"), str):  # no id, or one that is no text: its
                    # first 40 characters shown
                    print(f"sync: {repr(j.get('id') if isinstance(j, dict) else j)[:40]} in {shown} {no_id}")
                    continue
                held = owners.get(j["id"])
                if held is not None and c["name"] not in held:
                    print(f"sync: {j['id']} in {shown} is already {held[0]}'s job: not added")
                    continue
                if j["id"] in added:
                    print(f"sync: {j['id']} in {shown} comes twice in this run: not added")
                    continue
                if held is None and fault and fault(j["id"], added):
                    print(f"sync: {j['id']!r} in {shown} {no_id}")
                    continue
                if held is None and not j.get("status") and not (str(title_of(j)).strip()
                                                                 and str(j.get("url") or "").strip()):
                    print(f"sync: {j['id']} in {shown} has no title or link: not added")  # as add --file leaves it out
                    continue
                if held is None:
                    added.append(j["id"])
                    owners[j["id"]] = [c["name"]]
                    if not j.get("status"):
                        # A search file's row ({id, title, url}, as add --file takes it) joins as add --file writes
                        # it: found, never sent, its finder and a history row; an earlier tracker's row keeps its own.
                        j.update(status="found", applied=j.get("applied") or "")
                        j.setdefault("found_by", "file:" + os.path.basename(path))
                        j.setdefault("history", []).append(
                            {"date": today, "status": "found", NOTE: f"added from {os.path.basename(path)}"})
                jobs.append(j)
            if c["name"] not in known:
                if c.get("jobs") and not jobs:  # every found job of a new company refused: no company with no job of it
                    continue
                jobs = [j for j in jobs if j["id"] not in gone.get(c["name"], set())]
                known[c["name"]] = {"name": c["name"], "origin": origin, "jobs": jobs}
                data["companies"].append(known[c["name"]])
            else:
                ids = {j.get("id") for j in known[c["name"]]["jobs"] if isinstance(j.get("id"), str)} \
                    | gone.get(c["name"], set())
                known[c["name"]]["jobs"] += [j for j in jobs if j["id"] not in ids]


def ties_key(result):
    return next((k for k in result if k.startswith("ties")), "ties")


def raw_grade(job, level, settings, long_shots, weak):
    """The grade before the person's cut, as the workflow counts it (screen-and-prepare.js rawGrade): high, normal,
    long-shot, weak, unread, hard, or skip for a job not to apply to."""
    gaps = job.get("gaps") if isinstance(job.get("gaps"), list) else []
    soft = (settings or choices.FIT_DEFAULTS).get("soft") or choices.SOFT
    if any(isinstance(g, dict) and g.get("kind") not in soft for g in gaps):
        return "hard"
    if job.get("action") != "apply":
        return "skip"
    g, why = choices.grade(job, level, settings, long_shots, weak)
    return "hard" if why.startswith("a hard gap") else (g or "skip")


def quick_excluded(result, rule_set):
    """True when a cheap check's result stops its employer as the workflow decides it (screen-and-prepare.js,
    decide(), route quick-excluded): the agent's verdict exclude, or a flagged check with its source whose level
    ("direct" takes the category's action, "indirect" its indirect setting) acts exclude. An undecided level or
    own_level "none" counts nothing; a setting the rules do not know is discuss. The person's decisions do not
    count, as in the workflow: an employer with one gets no cheap check."""
    if not isinstance(result, dict):
        return False
    if (result.get("agentVerdict") or result.get("verdict")) == "exclude":
        return True
    for k in result.get("checks") or []:
        if not isinstance(k, dict) or k.get("status") != "flagged" or not k.get("source_url"):
            continue
        s = (rule_set.get("categories") or {}).get(k.get("category")) or {}
        level = k.get("own_level") if k.get("own_level") in el.OWN_LEVELS else k.get("level")
        # A direct tie takes the category's action, an indirect one its indirect setting, which may be exclude too
        # (RULES/employers.md: "the person sets indirect defence ties to exclude").
        act = s.get("action") if level == "direct" else s.get("indirect") if level == "indirect" else None
        if act == "exclude":
            return True
    return False


def run_counts(done):
    """What this sync's journals tell of the run (0.64.0), counted as the workflow counts them: the jobs their
    results name; the fit checks by employer (fit_runs) and fit_stops, those whose fit result holds no job to
    apply to once graded (the workflow's r.fits: its jobs graded by gradeOf, the person's cut included, which
    choices.graded does the same way); the cheap checks started (quick_runs, a failed one too) and quick_stops,
    those whose result stops the employer (quick_excluded); a count per raw grade."""
    level, settings = choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env)
    long_shots, weak = choices.per_day(env)
    ids, fits = set(), {}
    for label, value in done:
        if isinstance(value, dict) and isinstance(value.get("jobs"), list):
            ids |= {str(j.get("id")) for j in value["jobs"] if isinstance(j, dict) and j.get("id") is not None}
            if label.startswith("prep-fit:"):
                fits[label[len("prep-fit:"):]] = [j for j in value["jobs"] if isinstance(j, dict)]
    grades = {}
    stops = 0
    for jobs in fits.values():
        if not any(choices.graded(j, level, settings, long_shots, weak).get("action") == "apply" for j in jobs):
            stops += 1
        for j in jobs:
            g = raw_grade(j, level, settings, long_shots, weak)
            grades[g] = grades.get(g, 0) + 1
    quick = {x[len("excl-quick:"):] for x in STARTED if x.startswith("excl-quick:")}
    rule_set = el.rules(env)
    quick_results = {label[len("excl-quick:"):]: value for label, value in done if label.startswith("excl-quick:")}
    quick_stops = sum(1 for value in quick_results.values() if quick_excluded(value, rule_set))
    return {"ids": ids, "fit_runs": len(fits), "fit_stops": stops, "quick_runs": len(quick),
            "quick_stops": quick_stops, "grades": grades}


GRADE_ORDER = ("high", "normal", "long-shot", "weak", "unread", "hard", "skip")


def log_funnel(journals, counts):
    """The run's funnel row in the usage log, once per journal (0.64.0), as variants.py funnel writes it, with the
    journal's path: the whole row, so variants.py funnel <result> of the same run adds nothing. The log is only
    appended to. A journal with no fit or cheap check (an employer check alone, a tune run's) logs none."""
    import variants
    if not (counts["fit_runs"] or counts["quick_runs"]):
        return
    journal = " ".join(os.path.abspath(j).replace(os.sep, "/") for j in journals)
    log_path, rows = variants.usage_rows(env)
    if any(r.get("step") == "funnel" and r.get("journal") == journal for r in rows):
        print(f"funnel row: logged for {os.path.basename(journals[0])} already: no second row")
        return
    row = {"time": datetime.datetime.now().replace(microsecond=0).isoformat(), "step": "funnel", "result": "ok",
           "fit_runs": counts["fit_runs"], "fit_stops": counts["fit_stops"], "quick_runs": counts["quick_runs"],
           "quick_stops": counts["quick_stops"], "journal": journal, "by": "track.py sync"}
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row) + "\n")
    print(f"funnel row logged: fit {row['fit_stops']} of {row['fit_runs']} stopped, employer check "
          f"{row['quick_stops']} of {row['quick_runs']}")


def overridden(data, overrides, exclude_overrides):
    """On a merged folder (0.85.0): {name: (the override's word, the records' word)} of each company that
    holds no "verdict" and that an override in TRACKER_SETTINGS names unlike the person's whole decision in force
    (exclude_overrides: exclude; verdict_overrides allow or clear: allow; any other word, or no decision: unlike). Such
    a company takes the override as before the merge (its tracker word again), with one line; one equal to the
    decision needs nothing."""
    out = {}
    for company in data["companies"]:
        name = company.get("name", "")
        if "verdict" in company or (name not in overrides and name not in exclude_overrides):
            continue
        want = el.override_word(overrides, exclude_overrides, name)
        whole = el.decisions_in_force(env, name)[0]
        if not whole or whole["verdict"] != {"exclude": "exclude", "allow": "allow", "clear": "allow"}.get(want):
            out[name] = (want, st.verdict(company))
    return out


def sync(journals):
    every = "--all" in journals  # every pending job's line, as before 0.64.0
    no_funnel = "--no-funnel" in journals  # tune.py winner: its fit results are no run of the funnel
    part = None  # --result (0.89.0): the workflow's result, whose cascade part names its drops and waiting answers
    if "--result" in journals:
        i = journals.index("--result")
        if i + 1 >= len(journals):
            sys.exit("--result takes the workflow's result, a JSON file")
        try:
            with open(journals[i + 1], encoding="utf-8-sig") as fh:
                part = cascade.result_part(json.load(fh))
        except (OSError, ValueError):
            sys.exit(f"--result: {journals[i + 1][:80]} is not a readable JSON file")
        journals = journals[:i] + journals[i + 2:]
    journals = [j for j in journals if j not in ("--all", "--no-funnel")]
    if env.get("EMPLOYER_CHECKS"):  # read before any write: a broken file ends here (0.83.0: after the tracker's)
        recordlib.load_or_exit(env, "employer-checks")
    rules = load_settings(env).get("sync", {})
    labels = rules.get("labels", {})
    # The plugin's labels (the ones workflows/screen-and-prepare.js gives its agents) always count, first: the judge's
    # verdict when the two checks disagreed, else the second check's, else the first's. A person's own lists only add
    # older labels after them. Seen: a settings file listing older prep labels hid every prep-fit: result.
    both = lambda kind, plugin: plugin + [x for x in labels.get(kind, []) if x not in plugin]  # noqa: E731
    screens = both("screen", [])
    refuters = both("refute", [])
    preps = both("prep", ["prep-jobs:", "prep-fit:"])
    exclusions = both("exclusion", ["excl-judge:", "excl-verify:", "excl-screen:", "excl-quick:"])
    owns = both("own", ["excl-own:"])  # the second check against the person's own rules (their notes)
    refute_also = set(rules.get("refute_incomplete", []))
    overrides = rules.get("verdict_overrides", {})
    exclude_overrides = rules.get("exclude_overrides", {})
    # Checked once, before any employer is judged: a value that is no [verdict, why] pair ended the run in a traceback
    # after every employer, nothing saved (employer.py one-verdict checks them by the same rule).
    fault = el.override_fault(overrides)
    if fault:
        sys.exit(fault)
    load()
    data = st.tracker(expanded=True)  # every detail merged: sync reads hits and ties and writes prep
    global NOTE
    NOTE = note_key(data)  # the dispatch below sets it only for the other commands
    if not st.company_shape:  # the tracker's shape; the new layout: jobs.json has an employers part (0.79.0)
        sys.exit("sync works on the {companies: [...]} tracker, where screening verdicts belong to companies")
    one = st.one_verdict()  # 0.85.0: a folder employer.py one-verdict merged
    # The new layout's archived jobs (0.79.0), from the index alone: they count as the old tracker's ended rows do (a
    # found one is known; a sent one counts against an employer's limit). None on the old layout.
    archived = st.archived()
    merge_found(data, [tuple(x) for x in rules.get("merge", [])], archived, st.found_fault)
    # A merged company an override names unlike the person's decision (one this run added too) takes it as before the
    # merge: its tracker word again, one line.
    forced = overridden(data, overrides, exclude_overrides) if one else {}
    done = usable(results(journals), screens + refuters)
    names = {c["name"] for c in data["companies"]}
    categories = list(el.rules(env).get("categories") or {}) or list(el.CATEGORIES)
    attached = set()  # the employers whose prepared jobs this run attached
    # 0.85.0: merged companies this run gave a tracker word again: (name, the run's word, the records')
    kept = [(name, want, records) for name, (want, records) in forced.items()]

    def merged(company):
        """A company whose verdict is the records' alone: the folder is merged, the company holds no "verdict" and no
        override unlike the person's decision names it."""
        return one and "verdict" not in company and company.get("name") not in forced

    def state(company):
        """The company's verdict as the loop reads it: its tracker word (unmerged), else the records' (st.verdict)."""
        return st.verdict(company) if merged(company) else company.get("verdict")

    def word(company, default):
        """The verdict a line or the queue names: the tracker's (default when it holds none), else the records'."""
        return (state(company) or default) if merged(company) else company.get("verdict", default)

    def stopped(company):
        """Whether the run attaches nothing to the company: its verdict is exclude; on a merged folder (0.85.0)
        also a kept older label's word (verifying, incomplete, uncertain) whose records say exclude (example: the
        person's category exclude holds it until their whole allow)."""
        now = state(company)
        return now == "exclude" or (one and "verdict" in company and now not in OPEN_VERDICTS + (None, "")
                                    and st.verdict({"name": company["name"]}) == "exclude")

    def put_verdict(company, verdict, older=False, **keys):
        """The run's verdict for a company, with its keys (None: taken out). Unmerged: into the company, as before.
        Merged: the records hold it (the el.record calls above), unless the run's is stricter (an exclude the records
        do not give) or comes from an older screen label (older): then the company keeps that word again, unmerged,
        and one line says so. A merged write is never dropped in silence. A merged company's exclude goes through the
        one rule (el.may_take_out): stays merged only onto the person's whole exclude, a held that stands (its own
        cause, rule_reasons or none for an agent's on the master record, written as one first) or the open case; the
        guard (el.keys_stay) asks again; else the company keeps its word, one line."""
        if merged(company) and not older and verdict == "exclude" and env.get("EMPLOYER_CHECKS"):
            out, found, why = el.may_take_out(env, el.rules(env), company["name"],
                                              {"rule_reasons": keys.get("rule_reasons")}, "screen")
            if found:
                # 0.85.0: an exclusion no check carries is held in the records (case 1); also beside
                # the records' own, so a later allow of their category does not lift the screen's (it stands).
                el.record(env, company["name"], verdict="exclude", held=found)
            guard = el.keys_stay(env, company["name"], why, {"rule_reasons": keys.get("rule_reasons")}) if out else ""
            if guard:
                print(guard)  # the guard; it never fires unless may_take_out said out wrongly
            if out and not guard:
                return
        elif merged(company) and not older and verdict != "exclude":
            return
        if merged(company):
            kept.append((company["name"], verdict, state(company)))
        company["verdict"] = verdict
        for k, v in keys.items():
            if v is None:
                company.pop(k, None)
            else:
                company[k] = v

    def attach(company):
        """The run's prepared jobs into the employer's, unless the person's verdict_overrides holds its jobs."""
        if company["name"] in overrides and overrides[company["name"]][0] not in OPEN_VERDICTS:
            return
        attached.add(company["name"])
        attach_prep(company, prep_of(done, names, company["name"], preps))
    # The tracker's base before the first employer record is written (el.record, el.set_own): a tracker another
    # session wrote since this sync read it ends STALE here with nothing written, never after the employer records.
    st.ready()
    for company in data["companies"]:
        name = company["name"]
        if "override" in company:
            # An earlier sync's override: the verdict it replaced comes back first (verdict_found), so an entry the
            # person removed leaves no stale verdict; one still in the settings is applied again below.
            found_before = company.pop("verdict_found", None)
            if found_before:
                company["verdict"] = found_before
            elif found_before == "":
                company.pop("verdict", None)
            if company.get("hits") == [{"criterion": "override", "finding": company["override"]}]:
                company.pop("hits")
            company.pop("override")
        if name in exclude_overrides:
            if merged(company):
                continue  # the person's decision excludes it in the records (one unlike it is in forced: unmerged)
            company["verdict_found"] = company.get("verdict", "")
            company["verdict"] = "exclude"
            company["override"] = exclude_overrides[name]
            company["hits"] = [{"criterion": "override", "finding": exclude_overrides[name]}]
            continue
        if state(company) == "exclude" and not newest(done, names, name, screens[:1]):
            continue
        x = newest(done, names, name, exclusions)
        screen_at = last_at(done, name, ["excl-screen:"])
        second_at = last_at(done, name, ["excl-verify:", "excl-judge:"])
        if screen_at >= 0 and (second_at > screen_at or screen_clean(done[screen_at][1], categories)):
            # The full check is complete: a clean screen, or a second check after it (an older run's does not
            # count). A screen whose second check failed leaves no date, so the next --screen runs the check again.
            company["screened"] = today
            for job in company.get("jobs") or []:  # 0.88.0: a first step's check to-do is done now
                left = [t for t in job.get("todo") or [] if todo_text(t) != FULL_CHECK_TODO]
                if len(left) < len(job.get("todo") or []):
                    print(f"{job.get('id')}: the full employer check of {name} is done: its to-do taken out")
                    if left:
                        job["todo"] = left
                    else:
                        job.pop("todo", None)
        # {category: {own_level, why}}: the level under the person's own rules, beside the finding as found.
        own = {k["category"]: k for k in (newest(done, names, name, owns) or {}).get("checks", [])
               if k.get("category") and k.get("own_level") in el.OWN_LEVELS}
        if own and not x and env.get("EMPLOYER_CHECKS"):
            # A known employer whose second check alone ran: its findings are recorded already. Only a category whose
            # second check was due takes the result: an agent never sets a level where the person has no own rules.
            rule_set, recorded = el.rules(env), el.lookup(env, name)
            for cat, k in own.items():
                if not el.second_check_due(rule_set, cat, recorded.get(cat) or {}):
                    print(f"{name}: the second check of {cat} was not due: not recorded")
                    continue
                try:
                    el.set_own(env, name, cat, k["own_level"], k.get("why", ""))
                except SystemExit as problem:
                    print(f"{name}: the second check of {cat} is not recorded: {problem}")
            # A second check that did not land leaves the category due: never an allow.
            found = el.lookup(env, name)
            by_rules, reasons, _ = el.decide_due(env, name, found)
            # The records keep the verdict from the findings alone; the "discuss" of a due check only holds the jobs.
            el.record(env, name, verdict=el.decide(env, name, found)[0])
            # an earlier run's reasons would hide this verdict's (summary): taken out with an allow
            put_verdict(company, by_rules, rule_reasons=reasons if by_rules != "allow" else None)
            if by_rules != "exclude":
                attach(company)
            continue
        if x and x.get("checks"):
            # One result per category: the deciding check's, and for a category it left out the second check's, then
            # the first's (a judge returns only the categories in dispute).
            found = {}
            for kind in ("excl-screen:", "excl-verify:"):
                earlier = newest(done, names, name, [kind]) or {}
                found.update({k["category"]: k for k in earlier.get("checks", []) if k.get("category")})
            found.update({k["category"]: k for k in x["checks"] if k.get("category")})
            # Only the cheap check ran (no screen, second check or judge): each check is marked quick, so the shared
            # list and the person see it came from at most 2 searches. A later full screen replaces it.
            quick = not newest(done, names, name, ["excl-judge:", "excl-verify:", "excl-screen:"])
            # Every category of the person's rules: the shared ones and their own filters (custom), which the workflow
            # checks too (before, a custom category's flagged check was dropped here).
            rule_set = el.rules(env)
            checks = {c: {f: k.get(f, "") for f in ("status", "level", "fact", "source_url")}
                      | ({"quick": True} if quick else {})
                      for c, k in found.items() if c in (rule_set.get("categories") or el.CATEGORIES)}
            for cat, k in own.items():
                # Only a due category (flagged, with the person's notes) takes the second check's level.
                if cat in checks and el.second_check_due(rule_set, cat, checks[cat]):
                    checks[cat].update(el.own_fields(rule_set, cat, k["own_level"], k.get("why", "")))
            if env.get("EMPLOYER_CHECKS"):
                # 0.121.0: the records are the checks' one home (dated, with history); jobs.json keeps none
                company.pop("checks", None)
            else:
                company["checks"] = checks
            by_rules, reasons, _ = el.decide_due(env, name, checks)
            saved = el.decide(env, name, checks)[0]  # never the "discuss" of a due second check (recheck_running)
            if env.get("EMPLOYER_CHECKS"):
                el.record(env, name, checks, verdict="exclude" if x.get("verdict") == "exclude" else saved)
            if x.get("verdict") != "exclude" and by_rules in ("exclude", "discuss"):
                # The person's category settings: "exclude" excludes; "discuss" goes on like a warning, and the
                # person decides only if the employer answers with a hiring step.
                put_verdict(company, by_rules, rule_reasons=reasons)
                company[ties_key(x)] = x.get(ties_key(x), [])
                if by_rules == "discuss":
                    attach(company)
                continue
        if x and x.get("verdict") == "exclude":
            # the hits are this verdict's reason, not an earlier run's rules; on a merged company put_verdict holds
            # the screen's exclusion in the records (el.may_take_out)
            put_verdict(company, "exclude", rule_reasons=None)
            company["hits"] = x.get("hits", [])
            continue
        s = newest(done, names, name, screens)
        if not s and not x:
            # Not screened in this run (the funnel screens only where it is needed): the verdict stays as recorded.
            if not stopped(company):
                attach(company)
            continue
        older = bool(s)  # an older screen label's result: a merged company keeps its word (unmerged again)
        if not s:
            s = {"verdict": "allow", "hits": []}
        r = newest(done, names, name, refuters)
        verdict = s["verdict"]
        if verdict == "clear" or (verdict == "incomplete" and name in refute_also):
            verdict = r["verdict"] if r else "verifying"
        company["hits"] = s.get("hits", []) + (r.get("hits", []) if r else [])
        company["not_counted"] = s.get("not_counted", [])
        if x:
            # Every company without clear exclusion evidence is allowed; its weaker ties stay noted.
            company[ties_key(x)] = x.get(ties_key(x), [])
            verdict = "clear" if verdict == "clear" else "allow"
        put_verdict(company, verdict, older, rule_reasons=None)
        if verdict in ("clear", "allow") and not stopped(company):
            attach(company)
    # The person's verdict_overrides is the verdict, read last: whatever the run found, and for an employer the run did
    # not check (before, a checked employer's override became "allow", and an unchecked one's was never read). The
    # verdict it replaces is kept as verdict_found, and comes back when the entry is removed.
    # The employer records (el.record above) keep the findings' verdict; only the tracker takes the override (meant).
    for company in data["companies"]:
        name = company["name"]
        if name in overrides and name not in exclude_overrides:
            if merged(company):  # the person's decision in the records is the override's (else it is in forced)
                if overrides[name][0] in OPEN_VERDICTS and name not in attached:
                    attach(company)
                continue
            company["verdict_found"] = company.get("verdict", "")
            company["verdict"], company["override"] = overrides[name]
            if company["verdict"] in OPEN_VERDICTS and name not in attached:
                attach(company)
    cascade_skips(data, done, part)
    st.ready()
    st.save_tracker(data)  # rows with a detail file go back to summary rows and their files
    for name, verdict, records in kept:
        print(f"one verdict: {name}: kept in jobs.json as {verdict} (the records say {records or 'none'}): "
              "employer.py one-verdict lists it")
    if MAPPED:
        print(f"platform_key: {MAPPED['platform_key']} outside the list in the prepared files, mapped from platform")
    report_check()  # printed only: the tracker is saved, and nothing of the check is in it
    counts = run_counts(done)
    if not no_funnel:
        log_funnel(journals, counts)
    if counts["grades"]:
        g = counts["grades"]
        print(f"this run: {sum(g.values())} jobs fit-checked at {counts['fit_runs']} employers: "
              + ", ".join(f"{g[k]} {k}" for k in GRADE_ORDER if g.get(k)))
    if UNREAD:
        unread_problem(UNREAD, journals, unread_asked(UNREAD))
    for line in PREPARED_UNREAD:  # for the run's report: the person asked for these, their postings unread
        print(f"prepared unread (your answer): {line}")
    # This sync's journals' jobs only; no journal: the whole queue again (the settings' overrides applied).
    mine = lambda j: every or not journals or str(j.get("id")) in counts["ids"]  # noqa: E731
    queue = [(c["name"], j) for c in data["companies"] if word(c, "") in OPEN_VERDICTS + ("",)
             for j in c["jobs"] if "prep" in j and j.get("status") in PLANNED]  # to-apply: queue --plan's (0.68.0)
    # An employer whose stated application limit its sent jobs reach (employer.py limit): its roles wait, never sent.
    reached = el.at_limit(env, flat_jobs(data) + archived) if env.get("EMPLOYER_CHECKS") else {}
    over = [q for q in queue if el.limit_hit(q[0], reached)]
    for name, j in over:
        if mine(j):
            print(f"held: {j['id']} | {name} | {el.limit_hit(name, reached)}")
    queue = [q for q in queue if q not in over]
    # The best grades first; inside a grade a job without a scope gap before one with it (a staff, head or director
    # role after a lead or EM role: no positive reply from those in the 19 Nov analysis), then the newest.
    queue.sort(key=lambda q: str(q[1].get("date") or next((h.get("date") for h in q[1].get("history") or []
                                                            if h.get("date")), "")), reverse=True)
    queue.sort(key=lambda q: any(g.get("kind") == "scope" for g in q[1]["prep"].get("gaps") or []
                                 if isinstance(g, dict)))
    queue.sort(key=lambda q: {"high": 0, "normal": 1, "long-shot": 2, "weak": 3}.get(q[1]["prep"].get("grade"), 4))
    # 0.102.0: each job of this run against the jobs applied to, and the others to send (offers.py): now its own form
    # link and whole text are known. A proven repeat ends; one that may be a repeat waits on one question.
    checked = [str(j["id"]) for _, j in queue if mine(j)]
    if checked:
        import offers
        ends, waits = offers.settle(env, checked, [str(j["id"]) for _, j in entries(data)
                                                   if j.get("id") and is_to_send(j.get("status"))])
        here = os.path.abspath(__file__)
        for job_id, (code, old_id, why) in ends.items():
            res = subprocess.run(cli.child(here, "end", job_id, code, old_id, shorten(f"{code} of {old_id}: {why}",
                                                                                     CAPS["note"]), "--env", env.file),
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode:  # brief refuses it all the same
                print(f"not ended: {job_id}: {((res.stderr or '').strip().splitlines() or ['no output'])[-1]}")
        for name, j in queue:
            if str(j["id"]) in ends:
                code, old_id, why = ends[str(j["id"])]
                print(f"same offer, left out: {j['id']} | {name} | {title_of(j)[:55]} | {code} of {old_id}: {why}")
            elif str(j["id"]) in waits:
                print(f"held: {j['id']} | {name} | {waits[str(j['id'])]}")
        queue = [q for q in queue if str(q[1]["id"]) not in ends and str(q[1]["id"]) not in waits]
    # Long-shots at most LONG_SHOTS_PER_DAY a day, weak fits at most WEAK_PER_DAY (0.51.0), each counting today's
    # submitted ones; the rest wait for a later day.
    for g, key in (("long-shot", "LONG_SHOTS_PER_DAY"), ("weak", "WEAK_PER_DAY")):
        held = [q for q in queue if q[1]["prep"].get("grade") == g][grade_room(data, g):]
        queue = [q for q in queue if q not in held]
        if held:
            print(f"{g} fits waiting for a later day ({key}): {len(held)}")
    for name, j in queue:
        if not mine(j):
            continue
        p = j["prep"]
        print(j["id"], "|", name, "|", title_of(j)[:55], "|", p.get("action"), "|", p.get("grade") or "-", "|", p.get("open"), "|",
              p.get("platform"), "|", "needs:" + str(len(open_needs(p))), "|", (p.get("apply_url") or "")[:100])
    for line in years_asks([j for _, j in queue if mine(j)]):
        print(line)
    others = sum(1 for _, j in queue + over if not mine(j))
    if others:
        print(f"{others} pending job{'s' if others != 1 else ''} of earlier runs not listed: track.py sync <journal> "
              "--all, or track.py queue")
    verdicts = {}
    for c in data["companies"]:
        verdicts[word(c, "pending")] = verdicts.get(word(c, "pending"), 0) + 1
    print("verdicts:", verdicts, "| queue:", len(queue))


def grade_room(data, g):
    """How many more fits of grade g (long-shot or weak) may go today: LONG_SHOTS_PER_DAY or WEAK_PER_DAY minus
    those of that grade submitted today."""
    cap = choices.per_day(env)[0 if g == "long-shot" else 1]
    sent = sum(1 for _, j in entries(data) if j.get("status") == "submitted" and j.get("applied") == today
               and (j.get("grade") or (j.get("prep") or {}).get("grade")) == g)
    return max(cap - sent, 0)


MAPPED = collections.Counter()  # platform_key values of a prepared file outside the list, mapped (0.67.0)
VARIANTS = []  # the CV variants, read once a sync
# The jobs this sync records "unread" (0.82.0): (id, cause, source, link, second run in a row, "<employer> · <title>"),
# one problem row each at its end (0.88.0). The cause from the fit result's read: none, summary; read in full and still
# unread: no requirements returned.
UNREAD = []
PREPARED_UNREAD = []  # "<id> <employer> · <title>" of each job prepared unread by the person's answer (0.88.0)
RUNS = {}


def run_ids():
    """(this run's id, the run before's id): the start times of the open run in the usage log (variants.open_run) and
    of the last run started before it; ("", "") outside a run, so a sync by hand counts no second run. Read once."""
    if "ids" not in RUNS:
        import variants
        rows = variants.usage_rows(env)[1]
        now = variants.open_run(rows)
        starts = [r for r in rows if r.get("step") == "run" and r.get("result") == "started"
                  and isinstance(r.get("time"), str)]
        at = next((n for n, r in enumerate(starts) if r is now), None)
        RUNS["ids"] = ("", "") if at is None else (now["time"], starts[at - 1]["time"] if at else "")
    return RUNS["ids"]


def unread_cause(result):
    read = result.get("read", "full")
    return ("no requirements returned" if read == "full" else "no text" if read == "none"
            else "a summary only" if read == "summary" else "not read")


def source_of(found_by):
    """The source a job came from: "script:himalayas-search:Italy" -> "himalayas-search", "agent:acme" -> "acme"."""
    parts = str(found_by or "").split(":")
    return (parts[1] if parts[0] in ("script", "agent") and len(parts) > 1 else parts[0]) or "other"


def unread_problem(found, journals, asked=()):
    """One problem row of the open run for each job a sync recorded unread, with its link (0.88.0; before, one row of
    counts and ids): "not read in full: P1 https://www.linkedin.com/jobs/view/4012345678/ (no text, linkedin)", its
    fix the Chrome read, or for a job asked (asked: its id) the question. Keyed by the journals and the id: the same
    journal synced twice in a run gives no second row (0.82.0). A row that cannot be logged: one stderr line
    (variants.note), and the sync goes on."""
    import variants
    # The journals as the messages name them (a journal outside the main folder: the home folder as "~").
    journal = " ".join(recordlib.hide(env, recordlib.shown(env, os.path.abspath(j))) for j in journals)
    for job_id, cause, source, link, _, _ in found:
        do = ("asked on the Questions page: prepare it unread, or skip it" if job_id in asked else
              f"read it in Chrome and save its text (fetch_jd.py {job_id} --posting --text <file>), or it waits for "
              "the next run")
        variants.note(env, "screen", f"not read in full: {job_id} {link or 'no link'} ({cause}, {source})", do,
                      key=f"unread {job_id}: {journal}")


def unread_asked(found):
    """The ids of the unread jobs whose question is on the Questions page (0.88.0): a job unread in a second run in a
    row (its own reads: its unread mark an earlier run's id or day, whatever runs between read other rows; two
    syncs of one run count once, run_ids) gets questions.py add job "<employer> · <title>:
    <UNREAD_ASK>" with UNREAD_OPTIONS, written once; a question of that text for the job that is there already, open
    or answered (trackerlib.unread_answers), is asked nothing again. A QUESTIONS that cannot be read, or an add that
    fails: one line, nothing asked, and the sync goes on (the job's problem row stays the Chrome read). Example:
    "asked: P1 -> job-p1-acme-engineer-...". The tracker is saved before: the add reads the job's employer and
    title from it."""
    twice = [(job_id, label) for job_id, _, _, _, second, label in found if second]
    if not twice:
        return set()
    held = unread_answers(env)
    if held["broken"]:
        print(f"not asked: {', '.join(i for i, _ in twice)}: {held['broken']}")
        return set()
    asked = set()
    for job_id, label in twice:
        if job_id in held["asked"]:
            asked.add(job_id)  # asked in an earlier run: nothing asked again
            continue
        text = f"{shorten(label, CAPS['question'] - len(UNREAD_ASK) - 2)}: {UNREAD_ASK}"
        res = subprocess.run(cli.child(os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.py"), "add",
                                       "job", text, f"job={job_id}", f"options={UNREAD_OPTIONS}", "--env", env.file),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        said = (res.stdout or "").strip().splitlines()
        if res.returncode or not said:
            print(f"not asked: {job_id}: {((res.stderr or '').strip().splitlines() or ['no output'])[-1]}")
            continue
        asked.add(job_id)
        print(f"asked: {said[0]}")
    return asked


def with_keys(prep):
    """The prepared job with its three keys beside their free fields (0.67.0): platform_key beside platform (an
    agent's own key when it is one of the list, else mapped and counted), cv_variant beside variant (else cv_pdf),
    mode_key beside setup. A job without the free field gets no key, but an agent's platform_key outside the list
    is mapped (other without a platform) and counted."""
    out = dict(prep)
    own = out.get("platform_key")
    if "platform" in out or (own is not None and own not in PLATFORM_KEYS):
        if own not in PLATFORM_KEYS:
            if own is not None:
                MAPPED["platform_key"] += 1
            out["platform_key"] = platform_key(out.get("platform"))
    if "variant" in out or out.get("cv_pdf"):
        if not VARIANTS:
            VARIANTS.append(cv_variants(env))
        out["cv_variant"] = cv_variant(out.get("variant") or out.get("cv_pdf"), VARIANTS[0])
    if "setup" in out:
        out["mode_key"] = mode_key(out.get("setup"))
    return out


def cascade_skips(data, done, part):
    """The model stages' drops and answers (0.89.0), from the workflow's result (--result, its cascade part), exactly
    as it returns them (cascade.dropped_of): each dropped job still found and not prepared is skipped as a fit skip is,
    its note "fit: a hard gap: ..." and its reason code fit-hard, so the offer check (reposts.fit_skip) and the term results
    read it; each job that waits keeps its answers (stage_answers: {date, gaps?, must_haves?}, cascade.answers_of),
    which the next run reuses. Prints one line of the count. Example: "cheap fit stages: 3 jobs skipped (a place, a
    title, a requirement or a gate)", the fitscore gate's since 0.119.2, the vector gate's since
    0.125.0, the ad stops' since 0.126.0. Without --result, a journal of the model stages records none: one line says so."""
    if part is None:
        if any(label.startswith(("fit-cheap:", "fit-req:")) for label, _ in done):
            print("the model stages' drops are not recorded: run track.py sync <journal> --result <the workflow's "
                  "result>")
        return
    drops, answers = cascade.dropped_of(part), cascade.answers_of(part, today)
    by_title = {str(i) for i, d in (part.get("drops") or {}).items() if isinstance(d, dict)
                and d.get("stage") == "c-model"} if isinstance(part.get("drops"), dict) else set()
    n, titles = 0, []
    for company in data["companies"] if drops or answers else []:
        for job in company.get("jobs", []):
            if job.get("status") != "found" or "prep" in job:
                continue
            if str(job.get("id")) in answers:
                job["stage_answers"] = answers[str(job.get("id"))]
            why = drops.get(str(job.get("id")))
            if not why:
                continue
            job.pop("stage_answers", None)
            note = shorten("fit: " + why, CAPS["note"])
            code, detail = fit_reason(why)
            change = {"date": today, "status": "skipped", NOTE: note}
            set_reason(change, code, detail)
            job.setdefault("history", []).append(change)
            job["status"], job[NOTE] = "skipped", note
            set_reason(job, code, detail)
            job.pop("unread", None)
            n += 1
            if str(job.get("id")) in by_title:
                titles.append(title_of(job))
    if vectors.gate_on(env):  # 0.125.0: the sift's word on each title is an example for the vector gate
        went = {str(a.get("id")) for label, got in done if label.startswith("fit-cheap:") and isinstance(got, dict)
                for a in got.get("jobs") or [] if isinstance(a, dict) and a.get("title") == "go"} - by_title
        vectors.learn_titles(env, titles, "drop", "sift")
        vectors.learn_titles(env, [title_of(j) for c in data["companies"] for j in c.get("jobs", [])
                                   if str(j.get("id")) in went], "open", "sift")
    if n:
        print(f"cheap fit stages: {n} job{'s' if n != 1 else ''} skipped (a place, a title, a requirement "
              "or a gate)")


def attach_prep(company, prep):
    """A prepared-jobs result's jobs into the company's jobs, by id, each graded from its score (choices.grade): a fit
    below the person's APPLY_FITS is a skip with the reason, as in the workflow. An unread posting gets no prep: it
    stays "found", marked "unread", so the next run's fit check reads it again with its saved text."""
    level, settings = choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env)
    long_shots, weak = choices.per_day(env)
    for pj in (prep or {}).get("jobs", []):
        for job in company["jobs"]:
            if job.get("id") == pj.get("id") and "id" in job:  # a row with no id (records.py check names it) is none
                prep_job = choices.graded(pj, level, settings, long_shots, weak)
                if prep_job.get("grade") == "unread" and job.get("status") == "found":
                    label = f"{company.get('name', '')} · {title_of(job)}"
                    if job["id"] in unread_answers(env).get("apply", ()):
                        # The person answered "Prepare it unread" (0.88.0): prepared past the fit check, its grade
                        # unread, as the fit check returned it otherwise (a closed posting or a hard gap stays a skip).
                        prep_job = dict(prep_job, action=pj.get("action", "apply"), reason=pj.get("reason", ""),
                                        grade="unread")
                        PREPARED_UNREAD.append(f"{job['id']} {label}")
                    else:
                        # unread holds the open run's id (its start in the usage log; outside a run, the day), and a
                        # full grade takes it away: a mark of an earlier run or day is this job's read before, so this
                        # is its second read in a row (0.88.0, unread_asked), whatever runs between read other rows;
                        # the same run's (two syncs of one run) is not.
                        now = run_ids()[0] or today
                        before = str(job.get("unread") or "")
                        job["unread"] = now
                        UNREAD.append((job["id"], unread_cause(pj), source_of(job.get("found_by")),
                                       str(job.get("url") or job.get("apply_url") or ""),
                                       bool(before) and before != now, label))
                        continue
                if "review" in prep_job and prep_job["review"] != "done" and prep_job.get("action") == "apply":
                    # The review step failed or was cut short: an unchecked letter or answer is never sent. A job not
                    # moved on yet stays "found" with no prep, so the next run prepares it again. Only a review that
                    # is exactly "done" goes on (0.63.0): before, only "due" was held, and "Done", "" or null went
                    # on to a prep. A job with no review at all is prep_of's to decide, as before.
                    print(f"{job['id']}: not reviewed: held for the next run")
                    if job.get("status") == "found":
                        job["unreviewed"] = today
                    continue
                job.pop("unread", None)
                job.pop("unreviewed", None)
                offered = [n for n in prep_job.get("needs") or [] if optional_consent(n)]
                if offered:  # left off on the form: the job never waits for it
                    prep_job = dict(prep_job, needs=[n for n in prep_job["needs"] if n not in offered])
                    print(f"{job['id']}: {len(offered)} optional consent{'s' if len(offered) > 1 else ''} left off, no "
                          "open point of the person's")
                if web.not_kept("apply_url", prep_job.get("apply_url")):
                    # 0.109.0: an apply link an agent read off a page, of another scheme (file:///C:/...): not kept,
                    # so no script or applier opens it; the job's own link stays its way in.
                    print(f"{job['id']}: {web.not_kept('apply_url', prep_job.get('apply_url'))}: the prep keeps none")
                    prep_job = dict(prep_job, apply_url="")
                old = job.get("prep") if isinstance(job.get("prep"), dict) else {}
                job["prep"] = with_keys(prep_job)
                if prep_job.get("grade"):
                    job["grade"] = prep_job["grade"]  # on the row, so a split tracker still counts long-shots
                    # 0.106.0: when and how it was graded; the same prep synced again keeps its stamp.
                    same = {k: v for k, v in old.items() if k not in ("graded", "regraded")} == job["prep"] \
                        and old.get("graded")
                    job["prep"]["graded"] = old["graded"] if same else graded_stamp("fit check", today)
                last = (job.get("history") or [{}])[-1]
                if job.get("status") == "to-apply" and isinstance(last, dict) and last.get("planned") \
                        and job["prep"].get("action") != "apply":
                    # Planned by queue --plan, a skip now (0.68.0): out of the batch, pending again; the queue
                    # leaves a prepared job that is no apply out.
                    why = "plan undone: the fit is a skip now"
                    job.setdefault("history", []).append({"date": today, "status": "pending", NOTE: why})
                    job["status"] = "pending"
                    print(f"{job['id']}: planned, a skip now: pending again, out of the batch")
                # Only a job no one has moved on yet ("found") takes the fit's decision as its status.
                if job.get("status") == "found":
                    skip = job["prep"].get("action") == "skip"
                    status = "skipped" if skip else "pending"
                    if job["status"] != status:
                        # The sync's own sentence, shortened to the note's cap (0.68.0); the prep keeps the reason.
                        why = shorten("fit: " + (job["prep"].get("reason") or "skip"), CAPS["note"]) if skip \
                            else "fit: apply"
                        change = {"date": today, "status": status, NOTE: why}
                        # The code of the sentence (0.67.0): a skip's from its reason, an apply none.
                        code, detail = fit_reason(job["prep"].get("reason")) if skip else ("", "")
                        set_reason(change, code, detail)
                        job.setdefault("history", []).append(change)
                        job["status"], job[NOTE] = status, why
                        set_reason(job, code, detail)


# --- split ---------------------------------------------------------------------------------------------------------
def rows_of(tracker):
    """[(label, row without jobs and without "details")]: a company by its position, a job by its id."""
    out = []
    for n, c in enumerate(tracker.get("companies", []), 1):
        out.append((f"company #{n}", {k: v for k, v in c.items() if k not in ("jobs", DETAILS)}))
        out += [(f"job {j.get('id')}", {k: v for k, v in j.items() if k != DETAILS}) for j in c.get("jobs", [])]
    out += [(f"job {j.get('id')}", {k: v for k, v in j.items() if k != DETAILS}) for j in tracker.get("jobs", [])]
    return out


def split_tracker_files(data, apply):
    base = os.path.dirname(PATH) if st.layout == "old" else sys.exit(
        "nothing to split: the records are in the new layout")
    taken = [os.path.relpath(os.path.join(root, name), base).replace(os.sep, "/")
             for root, _, names in os.walk(os.path.join(base, DETAILS)) for name in names]
    summary, files = split_tracker(data, taken)
    indent = json_indent(PATH)
    size_before = os.path.getsize(PATH)
    with open(PATH, "rb") as fh:
        crlf = b"\r\n" in fh.read(4096)  # recordlib keeps the file's own line endings: CR LF when it has them

    def size_of(value, indent):
        text = json.dumps(value, ensure_ascii=False, indent=indent)
        return len(text.encode("utf-8")) + (text.count("\n") if crlf else 0)
    size_summary = size_of(summary, indent)
    size_details = sum(size_of(d, 1) for d in files.values())
    jobs_n = sum(1 for rel in files if rel.startswith(f"{DETAILS}/jobs/"))
    print(f"to split: {jobs_n} jobs and {len(files) - jobs_n} companies -> {len(files)} detail files")
    print(f"bytes: tracker {size_before} now; after: tracker {size_summary} + details {size_details}")
    if not files:
        print("nothing to split: every row with a detail is split already")
        return
    if not apply:
        print("dry run: nothing was changed; split --apply does it")
        return
    backup, n = f"{PATH}.before-split-{today}.json", 1
    while os.path.exists(backup):
        n += 1
        backup = f"{PATH}.before-split-{today}-{n}.json"
    st.ready()
    shutil.copy2(PATH, backup)
    for rel, detail in files.items():
        write_json(os.path.join(base, rel), detail, 1)
    # The proof: read every row back through the detail files just written and compare it with the original.
    was, now = rows_of(expand(copy.deepcopy(data), PATH)), rows_of(expand(copy.deepcopy(summary), PATH))
    bad = next((a[0] for a, b in zip(was, now) if a != b), None) if len(was) == len(now) else "the number of rows"
    if bad is None:
        keep = ("prep", "history", "earlier", DETAILS, "prep_apply_url")
        strip = lambda rows: [{k: v for k, v in r.items() if k not in keep} for r in rows]  # noqa: E731
        if strip(flat_jobs(summary)) != strip(flat_jobs(data)):
            bad = "flat_jobs"
    if bad is not None:
        sys.exit(f"the round trip differs at {bad}: the tracker was not changed (backup {backup}; "
                 f"the detail files written are unused)")
    st.save(data=summary)
    print(f"split: {len(files)} detail files written, round trip exact for {len(now)} rows; tracker is now "
          f"{os.path.getsize(PATH)} bytes (backup {backup})")


def site_of_job(company, job):
    """login_of with the employer's name, which a job row of the older {companies} shape does not hold. Seen: a
    Workday wait named "Workday · " with no employer."""
    return login_of(dict(job, company=job.get("company") or company.get("name", "")))


def waits_on(job, status, site=""):
    """A waiting job's waits_on: its kind, since today, and the site: the one given, else the one its earlier wait
    named (an older row's own "login" too)."""
    earlier = (job.get("waits_on") if isinstance(job.get("waits_on"), dict) else {}).get("login") or job.get("login")
    site = site or earlier or ""
    return dict({"kind": WAIT_KIND[status], "since": today}, **({"login": site} if site else {}))


# --- PIPELINE: a sent job's hiring steps and outcome ----------------------------------------------------------------
STEP_KEYS = ("name", "kind", "date", "time", "due", "with", "how", "link", "mail", "proposed", "event", "result")
# How the person's answer to a step's message went out (0.88.0, step <id> answered): a mail reply, a booking link, a
# form or an employer's portal.
CHANNELS = ("mail", "link", "form", "portal")
OUTCOME_KINDS = ("rejected", "closed", "declined", "withdrawn")
OUTCOME_KEYS = ("stage", "date", "reason", "why", "category", "mail", "rejected")
PIPELINE_ABOUT = ("A sent job's hiring steps and outcome, by job id: written by track.py step, outcome, received and "
                  "no-answer only. A missing entry is pending.")


# The one store of this command (0.71.0): the tracker and PIPELINE are read through it, once each, and written
# through it. step and outcome start a missing PIPELINE with its _about line; the other commands read one as {}.
NEW_PIPELINE = {"_about": PIPELINE_ABOUT} if args[:1] in (["step"], ["outcome"], ["received"], ["no-answer"]) else {}
st = jobstore.open(env, write="track.py", missing={"pipeline": NEW_PIPELINE})


def pipeline_load():
    if st.layout == "old" and not env.get("PIPELINE"):  # the new layout keeps the process in jobs.json
        sys.exit("PIPELINE is not set in job-search.env")
    return st.pipeline()


def entry_of(pipeline, job_id):
    """(id, entry) where a job's steps and outcome live: its own entry, or the one its same_as names (a same_as that
    is no text names none, 0.81.1: a list was a TypeError). An entry that is no object is one line, exit 1, nothing
    written (0.86.0: step, outcome and received ended in a traceback)."""
    own = pipeline.get(job_id)
    if isinstance(own, dict) and isinstance(own.get("same_as"), str) and own["same_as"]:
        print(f"{job_id} shares the process of {own['same_as']} (same_as): written there")
        job_id = own["same_as"]
    entry = pipeline.setdefault(job_id, {})
    if not isinstance(entry, dict):
        sys.exit(f"{job_id}: its PIPELINE entry is {type(entry).__name__}, not an object: put it right from its last "
                 "good copy (records.py check); nothing written")
    return job_id, entry


def keep_outcome(entry):
    """An ended entry's outcome into its history, with until, before a step or a new outcome replaces it."""
    if entry.get("stage") not in ENDED_STAGE:
        return False
    entry.setdefault("history", []).append(dict({k: entry[k] for k in OUTCOME_KEYS if entry.get(k)}, until=today))
    for key in OUTCOME_KEYS:
        entry.pop(key, None)
    return True


def a_date(value, what):
    if not real_date(value):  # a day of the calendar: 2026-11-31 is refused
        sys.exit(f"{what} is a date, YYYY-MM-DD: got {value!r}")
    return value


def step_fields(pairs, emptied=False):
    """{key: value} of a step's key=value pairs, checked; proposed=yes gives True, proposed=no None (drop the mark).
    emptied (step set, 0.88.0): a key with an empty value gives None too, whatever the key: the one rule that takes a
    key out of a step, also one no command writes (a hand edit's feedback=, which records.py check's shape line
    names). Example: set 2 feedback= takes "feedback" out."""
    out = {}
    for pair in pairs:
        key, eq, value = pair.partition("=")
        value = value.strip()
        if emptied and eq and not value and re.fullmatch(r"[a-z][a-z_]*", key):
            out[key] = None
            continue
        if not eq or key not in STEP_KEYS or not value:
            sys.exit(f"a step takes {', '.join(k + '=' for k in STEP_KEYS)} got {pair!r}"
                     + ("; an empty value takes a key out (feedback=)" if emptied else ""))
        if key in ("date", "due"):
            a_date(value, key)
        if key == "time" and not re.fullmatch(r"\d{1,2}:\d{2}(-\d{1,2}:\d{2})?", value):
            sys.exit(f"time is HH:MM or HH:MM-HH:MM: got {value!r}")
        if key == "proposed" and value not in ("yes", "no"):
            sys.exit("proposed is yes (a time the employer offered, not agreed yet) or no (agreed)")
        if key == "name":
            value = capped("step name", value, False)  # add and set plan a step: over 60 refused (0.68.0)
        if key == "kind" and value not in STEP_KINDS:
            sys.exit(f"kind is one of {', '.join(STEP_KINDS)}: got {value!r}")
        if key == "result" and value not in STEP_RESULTS:
            sys.exit(f"result is one of {', '.join(STEP_RESULTS)}: got {value!r}")
        out[key] = (True if value == "yes" else None) if key == "proposed" else value
    return out


def step_results(pid, steps, event, reopened=False):
    """What an event of the process says about its held steps' results (0.104.0), one line for each one written. A
    next step came (event "next"): every held one still waiting, and the last held one, passed; a failed one too when
    the process had ended and goes on (reopened). A rejection (event "rejected"): the last held one failed. Any
    outcome ends the waiting: a result never learned goes out (absent: not known). One the person or a mail gave
    (passed, failed) stands. Example: interview held, then a second one added: "J7 step 1 Interview: passed"."""
    held = [(n, s) for n, s in enumerate(steps, 1) if step_closed(s) == "done"]
    for n, step in held:
        was, last = step.get("result") or "", n == held[-1][0]
        if event == "next":
            new = "passed" if was == "waiting" or last and (not was or reopened) else was
        elif event == "rejected" and last:
            new = "failed" if was in ("", "waiting") else was
        else:
            new = "" if was == "waiting" else was
        if new == was:
            continue
        step.pop("result", None)
        if new:
            step["result"] = new
        print(f"{pid} step {n} {step.get('name', '')}: {new or 'its result was never learned'}")


def step_number(pid, steps, n, action):
    if not n.isdigit() or not 1 <= int(n) <= len(steps):
        sys.exit(f"step {action} <n>: {pid} has {len(steps)} step(s)"
                 + "".join(f"; {i} {s.get('name', '')}" for i, s in enumerate(steps, 1)))
    return int(n)


FIRST_STEP = []  # (job id, employer, last full check) of a first step added with no full employer check (0.88.0)
EVENT_SET = []  # (job id, step n) of a step whose calendar event is recorded now (0.88.0)
WARNED = []  # (job id, employer, step) of a first step booked: a warned employer's gets its Questions page item
STEP_USAGE = ('step <id> add name="<step>" date=<date> [key=value ...] | step <id> done|cancel|not-held <n> [<date>] '
              f'| step <id> answered <n> {"|".join(CHANNELS)} [<date>] | step <id> set <n> key=value ...')


def step_command(pipeline, job, rest):
    pid, entry = entry_of(pipeline, job["id"])
    steps = entry.setdefault("steps", [])
    action = rest[0] if rest else ""
    if action == "add":
        step = {k: v for k, v in step_fields(rest[1:]).items() if v is not None}
        # A step whose date the employer has not set yet (0.88.0: "slots asked") is proposed with no date: never a
        # made-up one. Its date comes with step set <n> date= proposed=no once the employer confirms it.
        if not step.get("name") or not (step.get("date") or step.get("due") or step.get("proposed")):
            sys.exit('step add needs name="<step>" and date=<YYYY-MM-DD> (or due=<date> for a task, or proposed=yes '
                     'for a date the employer has not set yet)')
        if step.get("result"):  # 0.104.0
            sys.exit("a result is for a held step: step <id> done <n>, then step <id> set <n> result=")
        step.setdefault("kind", step_kind_of(step["name"]))  # 0.96.0: a field; no reader looks at the name
        step["added"] = today  # 0.115.0: when the employer moved, for the dashboard's to-do checks
        MOVED.extend([(job["id"], "step"), (job["id"], "answer")])
        first, reopened = not steps, keep_outcome(entry)
        if reopened:
            print(f"{pid}: its process had ended; this step makes it approved again (the outcome is in its history)")
        step_results(pid, steps, "next", reopened)
        if entry.get("stage", "pending") in ("",) + WAITING_STAGE:  # 0.86.0: a no-answer job moves on as a pending one
            entry["stage"] = "approved"
        steps.append(step)
        print(f"{pid} step {len(steps)}: {step['name']} ({step['kind']}), "
              + (step.get("date") or (f"due {step['due']}" if step.get("due") else "proposed, no date yet")))
        if step["kind"] == "other":  # 0.97.0: the default made visible (seen: "Detailed CV requested" had none)
            print(f"kind other: no word of its name matched: give kind= if wrong (track.py step {job['id']} set "
                  f"{len(steps)} kind=<{'|'.join(STEP_KINDS)}>)")
        employer = str(job.get("company") or "")
        last = screened_on(st.tracker(), employer)
        need = screen_need(last, today, second_due(employer)) if first and employer else ""
        if need == "full":
            FIRST_STEP.append((job["id"], employer, last))
        elif need == "own":  # 0.95.0: one rule with workflow_args.py --screen and employer.py recheck-running
            print(f'{job["id"]}: {employer} was screened {last}; its second check is due: run it before the step: '
                  f'workflow_args.py --screen "{employer}" --out <dir>, the workflow, then track.py sync <journal>')
        if first and employer:
            WARNED.append((job["id"], employer, step))
        return pid
    if action in ("done", "cancel", "not-held") and len(rest) >= 2:
        # Three closed states, one at a time (0.88.0): the newest written stands, the other two go. A step that never
        # took place (not-held) keeps its date; its process stays open and waits for a new date.
        n = step_number(pid, steps, rest[1], action)
        when = a_date(rest[2], "the day") if len(rest) > 2 else today
        key, word = STEP_STATES[("done", "cancel", "not-held").index(action)]
        for other, _ in STEP_STATES:
            steps[n - 1].pop(other, None)
        steps[n - 1][key] = when
        if key == "done":
            steps[n - 1].setdefault("result", "waiting")  # 0.104.0: until a next step, an outcome or set says more
            if entry.get("stage") in ENDED_STAGE:  # recorded after the outcome
                last = max(i for i, s in enumerate(steps, 1) if step_closed(s) == "done")
                step_results(pid, steps[:last - 1], "next", reopened=True)  # one held after it: it passed
                step_results(pid, steps, entry["stage"])
        else:
            steps[n - 1].pop("result", None)
        EVENT_SET.append((pid, n))  # a closed step needs no calendar event: run.py checks' to-do for it goes
        print(f"{pid} step {n} {steps[n - 1].get('name', '')}: {word} {when}")
        return pid
    if action == "answered" and len(rest) in (3, 4):
        # The person's answer to the step's message went out (0.88.0): by a mail reply, a booking link, a form or a
        # portal; the message is done, by any channel. Example: slots sent on the booking page: answered 1 link.
        n = step_number(pid, steps, rest[1], action)
        if rest[2] not in CHANNELS:
            sys.exit(f"step answered <n> {'|'.join(CHANNELS)} [<date>]: got {rest[2]!r}")
        when = a_date(rest[3], "the day") if len(rest) > 3 else today
        if when > today:
            sys.exit(f"the answer's day {when} is after today: give the day it went out")
        steps[n - 1]["answered"] = {"by": rest[2], "date": when}
        print(f"{pid} step {n} {steps[n - 1].get('name', '')}: answered by {rest[2]} {when}")
        return pid
    if action == "set" and len(rest) >= 3:
        # A changed time or due date, a link, or proposed=no once the person agreed: the step keeps its number. An
        # empty value takes the key out (0.88.0).
        n = step_number(pid, steps, rest[1], action)
        step = dict(steps[n - 1])
        for key, value in step_fields(rest[2:], emptied=True).items():
            if value is None:
                step.pop(key, None)
            else:
                step[key] = value
        # What step add refuses, set refuses too (0.88.0), nothing written: a set that leaves a step with no name, or
        # with none of a date, a due date and proposed=yes (a confirmed step needs its date). An older step that
        # lacked one already (a hand edit) can still be set.
        def lacks(s):
            return not s.get("name") or not (s.get("date") or s.get("due") or s.get("proposed"))
        if lacks(step) and not lacks(steps[n - 1]):
            sys.exit(f"{pid} step {n}: a step keeps its name, and a date (or a due date, or proposed=yes while the "
                     "employer has set none): nothing written")
        if step.get("result") and step_closed(step) != "done":  # 0.104.0
            sys.exit(f"{pid} step {n}: a result is for a held step: step {job['id']} done {n} first: nothing written")
        steps[n - 1] = step
        if steps[n - 1].get("event"):
            EVENT_SET.append((pid, n))  # its event is recorded: run.py checks' to-do for it is done
        print(f"{pid} step {n} {steps[n - 1].get('name', '')}: " + ", ".join(rest[2:]))
        return pid
    sys.exit(STEP_USAGE)


def second_due(employer):
    """The categories of an employer whose second check is due (employerlib.recheck_of), as recheck-running and
    workflow_args.py --screen read them; [] when its checks cannot be read (the step is written all the same)."""
    try:
        return el.recheck_of(env, employer, el.lookup(env, employer), el.rules(env))
    except (OSError, ValueError, KeyError, SystemExit) as fault:
        print(f"second check of {employer} not read: {type(fault).__name__}: step written")
        return []


def first_step_check(job_id, employer, last):
    """A first hiring step at an employer with no full check (0.88.0): one line naming the check, and a Claude to-do
    on the job (FULL_CHECK_TODO, once), written after the step; track.py sync takes it out when the check is done,
    and run.py finish logs one problem a to-do left open. Example: "J7: Acme has no full employer check (last: never):
    run it before the step: workflow_args.py --screen "Acme" --out <dir>, the workflow, then track.py sync"."""
    print(f"{job_id}: {employer} has no full employer check (last: {last or 'never'}): run it before the step: "
          f'workflow_args.py --screen "{employer}" --out <dir>, the workflow, then track.py sync <journal>')
    _, row = st.find(job_id)
    if any(todo_text(t) == FULL_CHECK_TODO for t in row.get("todo") or []):
        return
    st.ready()
    if todo_command(row, "add", ["todo", FULL_CHECK_TODO, "owner=claude", "closes=check"]):
        st.save([job_id])


def warned_booking(job_id, employer, step):
    """A first hiring step booked at an employer the person's rules warn about (0.88.0, their answer of 2 Dec: "Book,
    then tell me"): one item on the Questions page, never a to-do: the booking, each finding in words and its source,
    answered Seen (closed, the jobs go on) or Exclude (employer.py decide, as an "Allow, or exclude?" answer). Written
    by questions.py add decision, after the step. Example: 'Acme Corp: Interview booked (2026-12-05); warned for
    Defence industry (indirect). Seen, or exclude?'."""
    try:
        _, _, warns = el.findings(env, employer)
    except (OSError, ValueError, SystemExit) as fault:
        print(f"{job_id}: {employer}'s findings not read ({fault}): no warning asked", file=sys.stderr)
        return
    if not warns:
        return
    when = step.get("date") or step.get("due") or "no date yet"
    cats = list(dict.fromkeys(w["cat"] for w in warns))
    text = shorten(f"{employer}: {step.get('name', 'a step')} booked ({when}); warned for "
                   + ", ".join(f"{w['label']} ({w['level']})" for w in warns) + ". Seen, or exclude?", CAPS["question"])
    detail = "; ".join(f"{w['label']} ({w['level']}): {w['fact']}" + (f" ({w['src']})" if w.get("src") else "")
                       for w in warns)
    here = os.path.dirname(os.path.abspath(__file__))
    res = subprocess.run(cli.child(os.path.join(here, "questions.py"), "add", "decision", text,
                                   f"employer={employer}", f"category={','.join(cats)}", f"job={job_id}",
                                   f"detail={detail}", *([f"source={warns[0]['src']}"] if warns[0].get("src") else []),
                                   "options=seen:Seen|exclude:Exclude", "--one-job", "--env", env.file),
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode:
        print(f"{job_id}: the warning of {employer} not put on the Questions page: "
              f"{(res.stderr or res.stdout).strip()[-200:]} -> questions.py add decision ... "
              'options="seen:Seen|exclude:Exclude"', file=sys.stderr)
        return
    print(f"{job_id}: {employer} is warned about: asked on the Questions page ({res.stdout.split(' ')[0]}): seen, "
          "or exclude")


def event_recorded(job_id, n):
    """A step's calendar event recorded (step set <n> event=, 0.88.0): the Claude to-do run.py checks put for it
    (EVENT_TODO) taken out of the job, when it is there."""
    _, row = st.find(job_id)
    todo = EVENT_TODO.format(n=n)
    if not any(todo_text(t) == todo for t in row.get("todo") or []):
        return
    st.ready()
    left = [t for t in row.get("todo") or [] if todo_text(t) != todo]
    if left:
        row["todo"] = left
    else:
        row.pop("todo", None)
    st.save([job_id])
    print(f'{job_id}: the to-do "{todo}" is done: taken out')


MOVED = []  # (job id, move) this command wrote: step, answer or status (0.115.0); close_met reads them after the save
MOVE_WORDS = {"step": "a step added to {}", "answer": "an answer recorded for {}", "status": "{} sent"}


def close_met(pipeline=None):
    """The to-dos this command's moves met, taken out (0.115.0). A to-do is met when its condition
    (trackerlib.closes_of) is a move of its own job, or for a step or an answer of a job of its process (PIPELINE
    same_as), or, ending in @employer, of a live job joined to its employer (the same name, one process,
    employerlib.joined: an alias, a group). Each job keeps them in a history row (todo_dropped, its note naming the
    move); a sent job's wait ends with its to-do, as under todo done. One save, after the command's own; PIPELINE and
    EMPLOYER_CHECKS are read only for a to-do that may need them. Example: step J4 add -> J1's to-do "the AI-interview
    link comes by mail" (closes=step@employer; J1 at Acme, J4 at Globex, employer.py alias "Acme" "Globex") goes."""
    moved = list(dict.fromkeys(MOVED))
    del MOVED[:]
    if not moved:
        return 0
    pairs = [(c, r) for c, r in st.pairs() if r.get("id")]
    name_of = {r["id"]: c.get("name") or r.get("company") or "" for c, r in pairs}
    held = {}

    def process(job_id):
        if "pipeline" not in held:
            try:
                held["pipeline"] = pipeline if pipeline is not None else st.pipeline()
            except (OSError, ValueError, SystemExit) as fault:
                print(f"PIPELINE not read ({fault}): a to-do of another job of a process stays")
                held["pipeline"] = {}
        return process_owner(held["pipeline"] if isinstance(held["pipeline"], dict) else {}, job_id)

    def employers():
        if "employers" not in held:
            try:
                held["employers"] = el.checks_file(env).get("employers", {})
            except (OSError, ValueError, SystemExit) as fault:
                print(f"EMPLOYER_CHECKS not read ({fault}): a to-do at a joined employer stays")
                held["employers"] = {}
        return held["employers"]

    def meets(job_id, scope, on, mid):
        if job_id == mid:
            return True
        if on != "status" and process(job_id) == process(mid):
            return True
        if scope != "employer" or mid not in name_of:
            return False
        one, two = name_of[job_id], name_of[mid]
        if jobstore.same_name(one, two) or process(job_id) == process(mid):
            return True
        try:
            return el.joined(env, one, two, employers())
        except (OSError, ValueError) as fault:  # names.json (employer.py alias) broken: the alias's jobs stay
            if "names" not in held:
                held["names"] = print(f"names.json not read ({fault}): a to-do at an alias's job stays")
            return False

    gone = {}
    for _, row in pairs:
        for t in row.get("todo") or []:
            if not isinstance(t, dict) or str(t.get("since") or "") > today:
                continue
            condition = closes_of(t, row)
            on, _, scope = condition.partition("@")
            if on not in CLOSES_ON:
                continue
            hit = next((mid for mid, what in moved if what == on and meets(row["id"], scope, on, mid)), None)
            if hit is not None:
                gone.setdefault(row["id"], []).append((t, condition, MOVE_WORDS[on].format(hit)))
    if not gone:
        return 0
    st.ready()
    for job_id, items in gone.items():
        _, row = st.find(job_id)
        before = list(row.get("todo") or [])
        left = [t for t in before if not any(t is g for g, _, _ in items)]
        if left:
            row["todo"] = left
        else:
            row.pop("todo", None)
        job = st.full(row)
        job.setdefault("history", []).append({
            "date": today, "status": job.get("status", ""),
            NOTE: "to-do met: " + "; ".join(dict.fromkeys(words for _, _, words in items)),
            "todo_dropped": [t for t, _, _ in items]})
        st.put(row, job)
        end_sent_wait(row, before)
        for t, condition, words in items:
            print(f'{job_id}: the to-do "{t.get("text", "")}" is met ({condition}: {words}): taken out')
    st.save(list(gone))
    return sum(len(items) for items in gone.values())


def outcome_command(pipeline, job, rest):
    if len(rest) < 2 or rest[0] not in OUTCOME_KINDS:
        sys.exit(f"outcome <id> {'|'.join(OUTCOME_KINDS)} <date> [reason=...] [mail=...] [why=...] [category=...]")
    kind, when = rest[0], a_date(rest[1], "the outcome's date")
    allowed = ("reason", "mail") + (("why", "category") if kind in ("declined", "withdrawn") else ())
    # A key it does not take is refused, as before 0.68.0 (a typo reson= would record an outcome with no reason),
    # its pay figure masked in the line (0.68.0); a reason over 120 characters is cut at a word's end (0.68.0): the
    # outcome already happened.
    extra = {}
    for pair in rest[2:]:
        key, eq, value = pair.partition("=")
        if not eq or key not in allowed or not value.strip():
            sys.exit(f"outcome {kind} takes {', '.join(k + '=' for k in allowed)} got {no_pay(pair)!r}")
        extra[key] = capped("outcome reason", value.strip(), True) if key == "reason" else value.strip()
    if job.get("status") != "submitted" and job["id"] not in pipeline:
        sys.exit(f"{job['id']} is {job.get('status') or 'not sent'}: an outcome is for a sent job; before sending: "
                 f'track.py set {job["id"]} closed|declined "<why>"')
    if kind in ("declined", "withdrawn"):
        extra["why"] = extra.get("why") or "other"
    if kind == "rejected" and CLOSED_WORDS.search(extra.get("reason", "")):  # 0.96.0: the stage says it, not words
        sys.exit(f"{job['id']}: the reason says the role closed or was filled: that is closed, not rejected: track.py "
                 f"outcome {job['id']} closed {when} reason=...: nothing written")
    pid, entry = entry_of(pipeline, job["id"])
    keep_outcome(entry)
    # PIPELINE has no withdrawn stage: its readers show a declined entry with its why (ethics: "Withdrawn").
    entry.update(stage="declined" if kind == "withdrawn" else kind, date=when, **extra)
    step_results(pid, entry["steps"] if isinstance(entry.get("steps"), list) else [], kind)
    print(f"{pid} -> {kind} {when}" + (f" ({extra['reason']})" if extra.get("reason") else ""))
    MOVED.append((job["id"], "answer"))  # 0.115.0: the employer moved
    return pid


RECEIVED_USAGE = "received <id> <date> [mail=<message id>]"


def received_command(pipeline, job, rest):
    """An automatic receipt mail of a sent job (0.86.0) on its PIPELINE entry: {"date", "mail"}, the mail's own date.
    One no later than the receipt kept changes nothing (None: nothing to save); a newer one replaces it."""
    if not rest or len(rest) > 2 or any(not p.startswith("mail=") or not p[5:].strip() for p in rest[1:]):
        sys.exit(RECEIVED_USAGE)
    when = a_date(rest[0], "the receipt's date")
    if when > today:
        sys.exit(f"the receipt's date {when} is after today: give the mail's own date")
    if job.get("status") != "submitted" and job["id"] not in pipeline:
        sys.exit(f"{job['id']} is {job.get('status') or 'not sent'}: a receipt is for a sent job: track.py sent "
                 f"{job['id']} first")
    pid, entry = entry_of(pipeline, job["id"])
    kept = entry.get("receipt") if isinstance(entry.get("receipt"), dict) else {}
    if kept.get("date") and not real_date(str(kept["date"])):  # a hand edit's day counts as none
        print(f"{pid}: the receipt kept, {kept['date']!r}, is no date: replaced")
    elif str(kept.get("date") or "") >= when:
        print(f"{pid}: the receipt of {kept['date']} is kept ({when} is not later): nothing written")
        return None
    entry["receipt"] = dict({"date": when}, **({"mail": rest[1][5:].strip()} if len(rest) > 1 else {}))
    print(f"{pid} receipt {when}")
    MOVED.append((job["id"], "answer"))  # 0.115.0: the employer moved
    return pid


def no_answer_moves(data, pipeline):
    """[(process owner's id, from, to, last word)] of the processes whose No answer stage changes today
    (trackerlib.no_answer, the one rule), one a process (trackerlib.process_jobs: a job and the jobs that name it by
    same_as): judged when any of its jobs is sent, its wait counted from the latest last word across its sent jobs,
    the move written on the owner's entry. A pending one the rule says is No answer, and a no-answer one it no longer
    says is and that has no step (a newer receipt, a corrected sent day). An entry that is no object is left out with
    one line (records.py check names it). Example: J1 closed, J2 (same_as J1) sent 30 days ago: J1's entry moves."""
    moves = []
    for owner, jobs in process_jobs([job for _, job in entries(data)], pipeline).items():
        sent = [job for job in jobs if job.get("status") == "submitted"]
        if not sent:
            continue
        own = pipeline.get(owner)
        if own is not None and not isinstance(own, dict):
            print(f"{owner}: its PIPELINE entry is {type(own).__name__}, not an object: left out (records.py check)")
            continue
        entry = pipeline_entry(pipeline, owner)
        stage = entry.get("stage") or "pending"
        late = no_answer(sent[0], entry, today, sent[1:])
        word = last_word(sent[0], entry, sent[1:])
        if stage == "pending" and late:
            moves.append((owner, "pending", "no-answer", word))
        elif stage == "no-answer" and not late and not entry.get("steps"):
            moves.append((owner, "no-answer", "pending", word))
    return moves


# --- the commands -------------------------------------------------------------------------------------------------
if not args or args[0] not in ("add", "set", "end", "todo", "wait", "step", "outcome", "show", "brief", "list",
                               "summary",
                               "replies", "sync", "split", "reopen", "regrade", "role", "get", "queue", "sent",
                               "signed-in", "received", "no-answer", "ends"):
    sys.exit(cli.usage(__doc__, __file__))
cmd = args[0]
SENT_USAGE = 'sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]'
PLAN_NOTE = "planned: today's batch"  # the history row of queue --plan (0.68.0)


END_USAGE = ('end <id> <reason> [<detail>] ["<note>"]: reason is one of ' + ", ".join(REASONS)
             + '; detail at most 60 characters ("" for none)')
DETAIL_MOVED = "the detail is {n} characters, at most {cap}: taken as the note, the detail left empty"


def end_note(code, detail):
    """The note of an ended job given no note: its code and detail. Example: "repost: J7"."""
    return code + (f": {detail}" if detail else "")


def sent_end(job_id, status):
    """The line refusing an ended status on a sent job: its outcome is its PIPELINE stage, never its status.
    Example: "J7 was sent: its outcome is its PIPELINE stage: track.py outcome J7 closed <date>: nothing written"."""
    kind = status if status in ("closed", "declined") else "rejected|closed|declined"
    return f"{job_id} was sent: its outcome is its PIPELINE stage: track.py outcome {job_id} {kind} <date>: nothing written"


def sent_wait(job_id, status):
    """The line refusing a waiting status on a sent job: it stays submitted, its wait is track.py wait's. Example:
    "J7 was sent: it stays submitted: track.py wait J7 needs-person <what>: nothing written"."""
    return f"{job_id} was sent: it stays submitted: track.py wait {job_id} {status} <what>: nothing written"


def end_sent_wait(row, before):
    """A sent job's wait ends with its to-do (todo done): its status never said it waits, so the to-do alone does.
    before: the to-dos before the command. The wait's to-do is the one naming its question, else a sign-in's click
    on its site, else the person's plain to-do; while one is left the wait stays. waits_on goes into a history row."""
    held = row.get("waits_on")
    if row.get("status") != "submitted" or not isinstance(held, dict):
        return

    def its(item):
        if not isinstance(item, dict):
            return False
        if held.get("question"):
            return item.get("question") == held["question"]
        kind = item.get("kind") or "todo"
        if held.get("kind") == "account":
            return kind == "click" and item.get("login") in (None, "", held.get("login"))
        return kind == "todo" and item.get("owner") != "claude"
    left = row.get("todo") or []
    if any(its(t) for t in left) or not any(its(t) for t in before):
        return
    job = st.full(row)
    job.setdefault("history", []).append({"date": today, "status": "submitted", NOTE: "the wait is over",
                                          "waits_on": job.pop("waits_on")})
    st.put(row, job)


def set_one(data, job_id, status, note, more, reason="", detail="", mark=None, command="track.py set", say=True,
            unwait=False):
    """One job's new status and note, kept in its history; the caller saves. reason (0.67.0): the ended job's code
    and its detail, on the row and its history row; without one, a new status or note removes the row's code (it
    told of the note it replaces), so an opened job never keeps one. mark: more keys of the history row (0.68.0:
    queue --plan's planned). more: key=value pairs, by fields() (an event: submitted or an ending). say: the line
    naming the change. unwait: the wait is over (signed-in), so waits_on goes into the history row, as for a sent
    job."""
    if status not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)} (templates/schemas/tracker.schema.json)")
    company, row = st.find(job_id)
    if row.get("status") == "submitted" and status in ENDED_STATUS:
        sys.exit(sent_end(job_id, status))
    if row.get("status") == "submitted" and is_waiting(status):
        sys.exit(sent_wait(job_id, status))
    job = st.full(row)  # a split row: its detail merged in; written back below
    history = job.setdefault("history", [])
    old, old_status = job.get(NOTE, ""), job.get("status", "")
    if old and not any(h.get(NOTE) == old for h in history):
        # A note written before history was kept (or by another tool) is saved before it is replaced.
        history.append({"until": today, "status": old_status, NOTE: old})
    if old_status == "submitted" and not job.get("applied") and applied_on(job, NOTE):
        # An older job's sent date is only in its note: keep it, so its folder name stays when the note changes. A day
        # before the row was found is no sent date ("interview 12 Dec" read in November is last year's).
        job["applied"] = applied_on(job, NOTE)
    given = fields(more, is_over(status), command)
    job.update(given)
    named = str(given.get("cv") or "")  # the cv= of this call, not an earlier one
    if named == "none" and "cv_variant" not in given:  # no CV was sent (0.80.0): no variant either (an earlier one
        job.pop("cv_variant", None)  # made the cv the prepared PDF)
    if status == "submitted" and named and named != "none" and job.get("cv_variant") not in (None, "", "other") \
            and "/" not in named.replace(chr(92), "/") and not named.lower().endswith(".pdf"):
        # cv=<variant> (sent's form, 0.68.0): the prepared PDF of that variant, so the folder copies the file sent.
        pdf = str((job.get("prep") or {}).get("cv_pdf") or "")
        if pdf and cv_variant(pdf, cv_variants(env)) == job["cv_variant"]:
            job["cv"] = pdf
    job["status"] = status
    if status == "submitted" and old_status != "submitted" and not job.get("applied"):
        job["applied"] = today
    if status == "submitted" and old_status != "submitted" and not job.get("repeat_of"):
        import offers
        again = offers.again_of(env, job_id)  # 0.102.0: the person's yes to a second application, on the record
        if again:
            job["repeat_of"] = again
    note = note or given.get(NOTE, "")  # note= given with no text: the note and its history row's (before: lost)
    job[NOTE] = note or old
    change = dict({"date": today, "status": status, NOTE: note}, **(mark or {}))
    if reason:
        set_reason(job, reason, detail)
        set_reason(change, reason, detail)
    elif status != old_status or note:
        set_reason(job, "")
    if is_waiting(status) and status != old_status:
        # The wait the records and the dashboard read (track.py wait also names its site and its to-do).
        job["waits_on"] = waits_on(job, status, site_of_job(company, job) if status == "account-needed" else "")
    # A job that is sent or over needs none of the to-dos it had, nor its wait: they were about getting it sent.
    over = status != old_status and status in ("submitted",) + ENDED_STATUS
    dropped = job.pop("todo", None) if over else None
    if dropped:
        change["todo_dropped"] = dropped
    if over and status == "submitted":  # 0.115.0: closes=status@employer on a job joined to this one (close_met,
        # after the caller's save): its sending; an end is no move of the employer's, and its own to-dos went above
        MOVED.append((job_id, "status"))
    # A job no longer waiting (sent, ended, signed in, or set back to found, pending or to-apply) keeps its wait only
    # in this history row: queue and the logins read waits_on whatever the status. A sent job set submitted again (its
    # letter corrected) keeps the wait it has since it was sent, as it keeps its to-dos.
    if (over or unwait or not is_waiting(status) and not old_status == status == "submitted") and job.get("waits_on"):
        change["waits_on"] = job.pop("waits_on")
    history.append(change)
    st.put(row, job)
    if say:
        print(job_id, company.get("name", ""), title_of(job)[:60], "->", status)
    if dropped:
        print(f"dropped {len(dropped)} to-do(s): " + "; ".join(t.get("text", "") for t in dropped))


if cmd == "sync":
    sync(args[1:])
    print(PAGES_BEHIND)
    sys.exit(0)
if cmd == "get" or (cmd == "queue" and "--plan" not in args) \
        or (cmd == "list" and {"--open", "--count", "--employer"} & set(args)):
    # Narrow reads (0.55.0): one question, a few lines; nothing is written and no detail file is opened unasked.
    import views
    rec = views.Records(env)
    if cmd == "get":
        if len(args) != 3:
            sys.exit(cli.usage(__doc__, __file__))
        print(views.get(rec, rec.job(args[1]), [f for f in args[2].split(",") if f]))
    elif cmd == "queue":
        lines, held, all_weak = views.queue(rec)
        print("\n".join(lines + held + (["all weak"] if all_weak else []) or ["nothing waits to be sent"]))
    elif "--count" in args:
        counted = views.counts(rec)
        for status in list(STATUSES) + sorted(set(counted) - set(STATUSES)):
            if counted[status]:
                print(f"{status}\t{counted[status]}")
        print(f"total\t{sum(counted.values())}")
    else:
        name = args[args.index("--employer") + 1] if "--employer" in args and args.index("--employer") + 1 < len(args) \
            else None
        if "--employer" in args and not name:
            sys.exit(cli.usage(__doc__, __file__))
        for row in views.open_rows(rec, name):
            print("\t".join(row))
    sys.exit(0)
data = load()
if not is_company_shape(data):
    data.setdefault("jobs", [])
NOTE = note_key(data)
if cmd == "add" and args[1:2] == ["--file"]:
    # A search file's jobs as found, in one tracker write (0.47.0; seen 23 Nov: a tune run's 27 new high fits needed a
    # one-off script). A job whose id or link the tracker holds is named and left out, never added twice. The next
    # run's funnel takes them (collect_postings.py: found and never prepared, from any finder).
    if len(args) < 3:
        sys.exit("add --file <search file: {companies: [{name, jobs: [{id, title, url, ...}]}]}>")
    try:
        with open(args[2], encoding="utf-8-sig") as fh:
            source = json.load(fh)
    except (OSError, ValueError) as problem:
        sys.exit(f"add --file: {args[2]} is not readable JSON: {problem}")
    name_of_file = os.path.basename(args[2])
    ids = {j.get("id") for _, j in companies(data)} | {j["id"] for j in st.archived()}  # 0.78.0: the index's too
    by_link, owners = {}, collections.defaultdict(set)
    for j in [j for _, j in companies(data)] + st.archived():
        jid = j.get("id") or "(a row with no id)"  # its link is known all the same
        if link_key(j.get("url")):
            by_link.setdefault(link_key(j.get("url")), jid)  # a job's own link always names it
        for u in j["urls"] if j.get("archived") is True else job_urls(j):
            owners[link_key(u)].add(jid)
    # An apply link names a job only when no other tracked job has it: a careers page may be many jobs' apply link.
    by_link.update({k: next(iter(v)) for k, v in owners.items() if k and len(v) == 1 and k not in by_link})
    added = []
    for c in (source.get("companies") or []) if isinstance(source, dict) else []:
        if not isinstance(c, dict):  # left out with its line, as a refused id is
            print(f"add --file: left out, a company that is no object: {no_pay(str(c))[:40]!r}")
            continue
        employer = str(c.get("name") or "").strip()
        for pj in c.get("jobs") or []:
            if not isinstance(pj, dict):
                print(f"add --file: left out, a job that is no object: {no_pay(str(pj))[:40]!r}")
                continue
            url, title = str(pj.get("url") or "").strip(), str(pj.get("title") or "").strip()
            if not (employer and url and title):
                print(f"add --file: left out, no employer, title or link: {pj.get('id') or url or title or '?'}")
                continue
            if web.not_kept("url", url):
                print(f"add --file: left out, {web.not_kept('url', url)}: {pj.get('id') or title}")
                continue
            job_id = str(pj.get("id") or "").strip() or "P" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
            # The job's own link only: its apply link may be a careers page many jobs share.
            twin = job_id if job_id in ids else by_link.get(link_key(url), "")
            if twin:
                print(f"already tracked: {job_id} | {employer} | {title[:60]}" + (f" (as {twin})" if twin != job_id else ""))
                continue
            # An id no record can take (no file name, another id ignoring case) is left out with its one line, on both
            # layouts (0.80.1): before, st.add ended the whole file on the new layout and took it on today's.
            fault = st.found_fault(job_id, added)
            if fault:
                print(f"add --file: left out: {fault}")
                continue
            job = {"id": job_id, "title": title, "url": url, "status": "found", "applied": ""}
            for key in ("found_by", "date", "location", "apply_url", "search", "found_term", "ends"):
                value = str(pj.get(key) or "").strip()
                if key == "ends" and value and not cascade.ends_value(value):
                    # An end date it cannot read is none, with its line, as add and set say it (0.89.0).
                    print(f"left out: ends= of {job_id} is no date, YYYY-MM-DD, nor a date-time with its offset")
                if key == "ends":
                    value = cascade.ends_value(value) or ""
                if key == "apply_url" and web.not_kept(key, value):
                    print(f"left out: {web.not_kept(key, value)} ({job_id})")
                    continue
                if value and not (key == "apply_url" and value == url):
                    job[key] = value
            job.setdefault("found_by", "file:" + name_of_file)
            job["history"] = [{"date": today, "status": "found", NOTE: f"added from {name_of_file}"}]
            st.add(employer, job)
            ids.add(job_id)
            by_link[link_key(url)] = job_id
            added.append(job_id)
    if added:
        st.save(added)
        print(f"added {len(added)} found job(s) from {name_of_file}")
        print(PAGES_BEHIND)
    else:
        print(f"add --file: nothing new in {name_of_file}")
elif cmd == "add":
    if len(args) < 5:
        sys.exit(cli.usage(__doc__, __file__))
    job_id, company, title, url = args[1:5]
    if web.not_kept("url", url):
        sys.exit(f"{web.not_kept('url', url)}: {job_id} not added")
    if any(j.get("id") == job_id for _, j in entries(data)):  # an archived job's id: st.add refuses it (0.78.0)
        sys.exit(f"{job_id} already exists")
    job = {"id": job_id, "title": title, "url": url, "status": "found", "applied": ""}
    job.update(fields(args[5:], False, "track.py add"))  # a found job is no event: another key is refused (0.68.0)
    job["history"] = [{"date": today, "status": "found", NOTE: job.get(NOTE) or "added"}]
    st.add(company, job)
    st.save([job_id])
    print("added", job_id, company, title)
    print(PAGES_BEHIND)
elif cmd in ("set", "end") and args[1:2] == ["--file"]:
    # Lines "<id><TAB><status><TAB><note>": every change in one tracker write (a Drive-synced file is slow).
    # end --file (0.67.0): lines "<id><TAB><reason><TAB><detail><TAB><note>", each ended as track.py end ends it.
    what = f"{cmd} --file"
    coded = cmd == "end"
    if len(args) < 3:
        sys.exit("set --file <file of id, status and note, tab-separated>" if not coded else
                 "end --file <file of id, reason, detail and note, tab-separated>")
    try:  # utf-8-sig: a file PowerShell wrote starts with a BOM, which is no part of the first id
        with open(args[2], encoding="utf-8-sig") as fh:
            lines = [ln.rstrip("\r\n").split("\t", 3 if coded else 2) for ln in fh if ln.strip()]
    except (OSError, ValueError) as problem:
        sys.exit(f"{what}: {args[2]} is not readable ({type(problem).__name__}): nothing was changed")
    bad = [n for n, ln in enumerate(lines, 1) if len(ln) < 2]
    if bad:
        sys.exit(f"set --file: line {bad[0]} needs id, status and note, tab-separated" if not coded else
                 f"end --file: line {bad[0]} needs id and reason, tab-separated")
    if coded:  # as set --file's lines: [id, status, note, reason, detail]; an unknown code has no status
        lines = [[ln[0], REASON_STATUS.get(ln[1], ""), ln[3] if len(ln) > 3 else "", ln[1],
                  ln[2] if len(ln) > 2 else ""] for ln in lines]
        for ln in lines:
            if len(ln[4]) > DETAIL_MAX:  # an ending is a fact: a long detail is its note (0.68.0), never refused
                print(f"end --file: {ln[0]}: {DETAIL_MOVED.format(n=len(ln[4]), cap=DETAIL_MAX)}")
                ln[2], ln[4] = (f"{ln[4]}; {ln[2]}" if ln[2] else ln[4]), ""
    # A line whose id is unknown (or on two rows) or whose status is not one is named and left out; the others are
    # written (0.46.7; seen 21 Nov: one unknown id stopped every line of a catch-up's file).
    # An archived job's id too (0.78.0: the index, asked only for a line whose id is not live): set takes it back.
    rows_of = collections.Counter(job.get("id") for _, job in companies(data))
    status_of = {job.get("id"): job.get("status") for _, job in companies(data)}
    if any(ln[0] not in rows_of for ln in lines):
        archived = st.archived()
        rows_of.update(j["id"] for j in archived)
        status_of.update((j["id"], j.get("status")) for j in archived if j["id"] not in status_of)

    def line_fault(ln):
        if coded and ln[3] not in REASONS:
            return f"no reason code {no_pay(ln[3])[:40]!r}"  # a note typed in its place may hold pay
        if ln[1] not in STATUSES:
            return f"no status {ln[1]!r}"
        if ln[1] in ENDED_STATUS and status_of.get(ln[0]) == "submitted":  # a sent job's outcome is its stage
            return f"it was sent: track.py outcome {ln[0]} closed|declined|rejected <date>"
        if is_waiting(ln[1]) and status_of.get(ln[0]) == "submitted":
            return f"it was sent, it stays submitted: track.py wait {ln[0]} {ln[1]} <what>"
        # A plan's note over its cap refuses its line alone; an event's is cut when it is written (0.68.0).
        note = ln[2] if len(ln) > 2 else ""
        if not is_over(ln[1]) and len(note) > CAPS["note"]:
            return f"the note is {len(note)} characters, the cap is {CAPS['note']}: shorten it"
        return ""
    for n, ln in enumerate(lines, 1):
        why = ("no such job" if not rows_of.get(ln[0]) else f"the id is on {rows_of[ln[0]]} rows"
               if rows_of[ln[0]] > 1 else line_fault(ln))
        if why:
            print(f"{what}: line {n}, {ln[0]}, not changed: {why}")
    skipped = len(lines)
    lines = [ln for ln in lines if rows_of.get(ln[0]) == 1 and not line_fault(ln)]
    skipped -= len(lines)
    if not lines:
        sys.exit(f"{what}: no line could be written; nothing was changed")
    if skipped:
        print(f"{what}: {len(lines)} lines written, {skipped} not changed (named above)")
    st.ready()
    # A line equal to what the job holds (status and note) adds no history row (0.51.0; seen: a catch-up file
    # repeated every job's saved state, one history row each).
    # Checked line by line as they are applied, so an id named twice is judged against its state at that line.
    same, written = [], []
    for ln in lines:
        _, row = st.find(ln[0])
        # An event's note over the cap (line_fault refused the others) is cut before it is compared, so a file
        # applied twice writes once (0.68.0).
        had = len(ln[2]) if len(ln) > 2 else 0
        if had > CAPS["note"]:
            ln[2] = shorten(ln[2], CAPS["note"])
        if row.get("status") == ln[1] and (len(ln) < 3 or not ln[2] or row.get(NOTE, "") == ln[2]) \
                and (not coded or (reason_code(row), str(row.get("reason_detail") or "")) == (ln[3], ln[4])):
            same.append(ln[0])
            continue
        if had > CAPS["note"]:
            print(f"{what}: {ln[0]}: the note was cut to {CAPS['note']} characters (it had {had})")
        if coded:
            set_one(data, ln[0], ln[1], ln[2] or end_note(ln[3], ln[4]), [], ln[3], ln[4])
        else:
            set_one(data, ln[0], ln[1], ln[2] if len(ln) > 2 else "", [])
        written.append(ln[0])
    if same:
        print(f"{what}: {len(same)} line(s) equal to the saved status and note, no change: {', '.join(same[:10])}")
    if written:
        st.save(written)
        close_met()
    print(PAGES_BEHIND)
elif cmd == "set":
    if len(args) < 3:
        sys.exit('set <id> <status> ["<note>"] [key=value ...]')
    if args[2] not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)} (templates/schemas/tracker.schema.json)")
    # An event (submitted or an ending) is never refused for its note's length: it is cut; a plan is (0.68.0).
    # The note is optional: a key=value pair in its place is a pair (is_pair, as sent tells them), never the note.
    has_note = len(args) > 3 and not is_pair(args[3])
    note = capped("note", args[3] if has_note else "", is_over(args[2]))
    st.ready()
    set_one(data, args[1], args[2], note, args[4 if has_note else 3:])
    st.save([args[1]])
    close_met()
    if not is_over(args[2]) and any(a.startswith(("apply_url=", "url=")) for a in args[3:]):
        import offers  # 0.102.0: an open job's new link can show a number sent before
        said = offers.linked(env, args[1])
        if said:
            print(said)
    print(PAGES_BEHIND)
elif cmd == "sent":
    # An application sent (0.68.0): what set <id> submitted does, under a shorter name; cv= writes cv_variant
    # beside it. An event: never refused for a long text, an unknown key or a key's value outside its list. An
    # argument is a key=value pair when its key is one of SET_KEYS or it holds no space; else it is the text.
    # Example: sent J7 cv=Backend "ref=AB12 confirmed" keeps the note "ref=AB12 confirmed".
    if len(args) < 2:
        sys.exit(SENT_USAGE)
    pairs = [a for a in args[2:] if is_pair(a)]
    words = [a for a in args[2:] if not is_pair(a)]
    if not any(p.startswith("cv=") for p in pairs):
        print(f"{args[1]}: no cv= named (records.py check names a sent job without its CV)")
    st.ready()
    set_one(data, args[1], "submitted", capped("note", " ".join(words), True), pairs, command="track.py sent")
    st.save([args[1]])
    close_met()
    if not any(p.startswith("letter=") for p in pairs):
        # Never a refusal (0.88.0): the application is out. The letter is a fact the records lack: one problem of the
        # open run, or one stderr line outside a run.
        import variants
        what = f"{args[1]}: sent with no letter= named: the letter is not on record"
        fix = f'track.py set {args[1]} submitted "" letter=<the letter file>, or letter=none when none went out'
        if variants.note(env, "apply", what, fix, key=f"letter: {args[1]}") is None:
            print(f"{what} -> {fix}", file=sys.stderr)
    print(PAGES_BEHIND)
elif cmd == "queue":
    # queue --plan (0.68.0): the queue's own batch (its rounds' lines, never a held one) gets an owner: each pending
    # job of it becomes to-apply, its note kept, a history row "planned: today's batch" (planned=<date>). A job
    # waiting on the person keeps its wait; a to-apply job stays so until it is sent, ended or waits. The lines
    # printed are queue's own.
    import views
    lines, held, all_weak = views.queue(views.Records(env))
    status_of = {j.get("id"): j.get("status") for _, j in companies(data)}
    batch = [ln.split(" | ")[1] for ln in lines]
    planned = [i for i in batch if status_of.get(i) == "pending"]
    if planned:
        st.ready()
        for job_id in planned:
            set_one(data, job_id, "to-apply", "", [], mark={NOTE: PLAN_NOTE, "planned": today}, say=False)
        st.save(planned)
    print("\n".join(lines + held + (["all weak"] if all_weak else []) or ["nothing waits to be sent"]))
    named = ", ".join(planned[:10]) + (f" and {len(planned) - 10} more" if len(planned) > 10 else "")
    print(f"queue --plan: {len(planned)} set to-apply" + (f" ({named})" if planned else "")
          + f"; the batch: {len(batch)}")
    if planned:
        print(PAGES_BEHIND)
elif cmd == "signed-in":
    # The person signed in to a site (0.68.0): its login row becomes signed-in (trackerlib.set_login, as logins.py
    # set writes it), each job waiting on that sign-in (account-needed, its site this row's) goes back to the status
    # it waited from, as set <id> <that status> writes it, with its waits_on into that history row, and its sign-in
    # to-dos (click, naming this site) are removed into the same row; a click to-do naming no site stays and is
    # counted. Another wait stays as it is. A sent job's sign-in wait ends the same way, its status and note kept.
    # Each file's base is checked, then both are written.
    if len(args) != 2 or not args[1].strip():
        sys.exit('signed-in "<site>"')
    site = args[1].strip()
    listed, logins_base = loginlib.load(env, jobs=lambda: st.jobs("live"))  # either version
    rows = {r["id"]: r for r in listed or [] if isinstance(r, dict) and r.get("id")}
    sites = [r for r in rows.values() if r.get("kind", "site") == "site"]  # never a connector's row
    v2 = loginlib.version_of(listed) == 2
    # A version 2 row is found by its name, an earlier id, an alias or its site id too (loginlib.find).
    login = next((r for r in sites if r["id"] == site), None) or (loginlib.find(sites, site) if v2 else None) \
        or next((r for r in sites if site_key(r) == site_key({"id": site})), None)
    if login is None:
        sys.exit(f"signed-in: no login row names {no_pay(site)[:60]!r} (logins.py show lists them): nothing written")
    key, host = site_key(login), workday_host(login["id"], login.get("link") or "")

    def waits_here(company, job):
        """True when the job waits on this row's sign-in: account-needed, or sent with a wait of kind account, and
        its site is the row's (by name, the site key or the Workday host); a job naming no site, when the row lists
        it."""
        if not waits_on_account(job) or not job.get("id"):  # a row with no id cannot be written
            return False
        named = site_of_job(company, job)
        if not named:
            return job["id"] in (login.get("jobs") or [])
        return named == login["id"] or site_key({"id": named}) == key \
            or bool(host) and workday_host(*job_urls(job)) == host or v2 and loginlib.find([login], named) is not None

    def sign_in_todo(item):
        named = str(item.get("login") or "")
        return (item.get("kind") or "todo") == "click" and bool(named) and (named == login["id"]
                                                                          or site_key({"id": named}) == key
                                                                          or v2 and loginlib.find([login], named)
                                                                          is not None)
    freed, removed, unnamed = [], 0, 0
    for company, row in companies(data):
        if not waits_here(company, row):
            continue
        back = "submitted" if row.get("status") == "submitted" else waited_from(st.full(row))
        unnamed += sum(1 for t in row.get("todo") or [] if isinstance(t, dict)
                       and (t.get("kind") or "todo") == "click" and not t.get("login"))
        gone = [t for t in row.get("todo") or [] if isinstance(t, dict) and sign_in_todo(t)]
        left = [t for t in row.get("todo") or [] if not any(t is g for g in gone)]
        if gone:
            if left:
                row["todo"] = left
            else:
                row.pop("todo", None)
        freed.append((row["id"], back, gone))
        removed += len(gone)
    signed = login.get("status") == "signed-in"
    if not freed and signed:
        print(f"signed-in {no_pay(login['id'])}: unchanged")
        sys.exit(0)
    ids = [job_id for job_id, _, _ in freed]
    if freed:
        st.ready()
        recordlib.check_base(env, "logins", logins_base)  # a stale logins file: STALE before any detail file
        for job_id, back, gone in freed:
            over = shorten(f"signed in to {login['id']}", CAPS["note"])
            if back == "submitted":  # sent: the wait changed neither status nor note, and neither does its end
                row = st.find(job_id)[1]
                job = st.full(row)
                job["status"] = back  # one left account-needed after its sending, before 0.101.0, too
                if not job.get("applied") and sent_day(job, NOTE):
                    job["applied"] = sent_day(job, NOTE)  # a sent job needs its day (recordlib.rules)
                job.setdefault("history", []).append(dict(
                    {"date": today, "status": back, NOTE: over, **{k: job.pop(k) for k in ("waits_on",) if k in job}},
                    **({"todo_dropped": gone} if gone else {})))
                st.put(row, job)
                continue
            set_one(data, job_id, back, over, [],
                    mark={"todo_dropped": gone} if gone else None, say=False, unwait=True)
    if not signed:
        now = datetime.datetime.now().replace(microsecond=0).isoformat()
        set_login(rows, login["id"], "signed-in", "signed in (track.py signed-in)", [("origin", "person")], now)
    if login.get("jobs"):
        login["jobs"] = [j for j in login["jobs"] if j not in ids]
    # One write (0.84.0): every base and check first, then the files (the store's save_with; LOGINS alone: save_many).
    others = [loginlib.plan(env, listed, logins_base)]
    if freed:
        st.save_with(others, ids)
    else:
        recordlib.save_many(env, others, "track.py")
    n = len(freed)
    print(f"signed-in {no_pay(login['id'])}: {n} job{'' if n == 1 else 's'} back"
          + (": " + ", ".join(f"{job_id} {back}" for job_id, back, _ in freed) if freed else "")
          + f", {removed} to-do{'' if removed == 1 else 's'} removed"
          + (f", {unnamed} to-do{'' if unnamed == 1 else 's'} with no site left" if unnamed else ""))
    print(PAGES_BEHIND)
elif cmd == "end":
    # An ended job with its reason code (0.67.0): the code's status, the code and its detail beside the note.
    if not 3 <= len(args) <= 5:
        sys.exit(END_USAGE)
    job_id, code = args[1], args[2]
    detail, note = (args[3] if len(args) > 3 else "").strip(), (args[4] if len(args) > 4 else "").strip()
    if code not in REASONS:
        sys.exit(f"reason must be one of {', '.join(REASONS)}: got {no_pay(code)[:40]!r}")
    if len(detail) > DETAIL_MAX:
        # An ending is a fact (0.68.0): a long detail is taken as the note, the detail stays empty; before, refused.
        print(DETAIL_MOVED.format(n=len(detail), cap=DETAIL_MAX))
        detail, note = "", (f"{detail}; {note}" if note else detail)
    st.ready()
    note = capped("note", note, True)  # an ending is a fact: a long note is cut, never refused (0.68.0)
    set_one(data, job_id, REASON_STATUS[code], note or end_note(code, detail), [], code, detail)
    st.save([job_id])
    close_met()
    print(PAGES_BEHIND)
elif cmd == "wait":
    # A wait known only in a chat or a hand-off note is invisible on the dashboard: the status and the to-do go
    # together. Seen: 16 jobs waiting on sign-ins and answers stayed "found" with no to-do for two days. A sent job
    # stays submitted, its note and history as they are (a waiting status means to send): waits_on and the to-do alone.
    if len(args) < 4 or args[2] not in WAIT_KIND or not args[3].strip():
        sys.exit('wait <id> needs-person|needs-captcha|account-needed "<what it waits on>" [link=<url>] [login=<site>] '
                 '[question=<question id>]')
    job_id, status, what = args[1], args[2], capped("wait", args[3].strip(), False)  # a wish: 80 (0.68.0)
    extra = {}
    for pair in args[4:]:
        key, eq, value = pair.partition("=")
        if key not in ("link", "login", "question") or not eq or not value.strip():
            sys.exit(f"wait takes only link=<url>, login=<site> and question=<question id>: got {pair!r}")
        extra[key] = value.strip()
    company, row = st.find(job_id)
    job = st.full(row)
    sent = job.get("status") == "submitted"
    named = extra.get("login", "")
    if status == "account-needed" and not (named or site_of_job(company, job)):
        # A job board that only forwards to the employer's site is never the login (trackerlib.login_of).
        sys.exit(f'account-needed needs login=<site>: which site wants the account? Example: login="Workday · '
                 f'{company.get("name", "") or "Acme"}" or login="company site · {company.get("name", "") or "Acme"}"')
    if not sent:
        history = job.setdefault("history", [])
        old = job.get(NOTE, "")
        if old and not any(h.get(NOTE) == old for h in history):
            history.append({"until": today, "status": job.get("status", ""), NOTE: old})
        history.append({"date": today, "status": status, NOTE: what})
        job.update(status=status, **{NOTE: what})
        set_reason(job, "")  # a waiting job is open: no reason code (0.67.0)
    login, host = named or site_of_job(company, job), workday_host(*job_urls(job))
    if host and env.get("LOGINS") and os.path.isfile(env.path("LOGINS")):
        # A Workday site's row is found by its tenant host, as logins.py sync does: one name per site.
        # Either version of the file (loginlib): a version 2 row by its name; its jobs are not needed here. Read as
        # signed-in reads it (a BOM, a row with no id or no object); a file that cannot be read keeps the records' login.
        try:
            listed = loginlib.load(env, jobs=())[0]
        except (OSError, ValueError, TypeError) as problem:
            print(f"LOGINS is not readable ({type(problem).__name__}): the login the records name is kept")
            listed = []
        listed = listed if isinstance(listed, list) else []
        login = next((r["id"] for r in listed
                      if isinstance(r, dict) and isinstance(r.get("id"), str) and r.get("kind", "site") == "site"
                      and r["id"].lower() != host and workday_host(r["id"], r.get("link") or "") == host), login)
    link = extra.get("link") or employer_link(job, login) or job.get("apply_url", "")
    # waits_on holds the site from now on (logins.py sync files the job under it); an older row's own login goes.
    job["waits_on"] = waits_on(job, status, login if status == "account-needed" else named)
    asked = {"question": extra["question"]} if extra.get("question") else {}
    job["waits_on"].update(asked)  # 0.88.0: the question's answer ends this wait (questions.py record)
    job.pop("login", None)
    st.ready()
    st.put(row, job)
    kind = "click" if status == "account-needed" else "todo"
    signs = {"login": login} if status == "account-needed" and login else {}
    # 0.115.0: the wait's to-do names what ends it: its question's answer, else its site's sign-in, else its default
    closes = closes_of(dict({"kind": kind, "text": what}, **signs, **asked), row)
    same = next((t for t in row.get("todo") or [] if t.get("text") == what), None)
    if same:  # the same wait again, maybe now a sign-in: one to-do, with the new kind and site
        same["kind"] = kind
        same["owner"] = "person"  # 0.97.0: a wait is the person's, also on a to-do written before owners
        same.pop("login", None)
        same.update(signs)
        same.update({"link": link} if link else {})
        same.update(asked)
        same["closes"] = closes
    else:
        todo_command(row, "add", [kind, what, "owner=person", *([f"link={link}"] if link else []),
                                  *([f"login={login}"] if signs else []), f"closes={closes}"])
        row["todo"][-1].update(asked)
    st.save([job_id])
    print(job_id, company.get("name", ""), title_of(job)[:60], "->",
          f"submitted, waits on the person ({status})" if sent else status)
    print(PAGES_BEHIND)
elif cmd == "todo" and args[2:3] == ["met"]:
    # 0.115.0: a move another script wrote (questions.py add task job=: a step): the to-dos it meets go, as after
    # step add. Example: todo J4 met step.
    if len(args) != 4 or args[3] not in CLOSES_ON:
        sys.exit(f"todo <id> met {'|'.join(CLOSES_ON)}")
    st.find(args[1])  # an unknown id ends here
    MOVED.append((args[1], args[3]))
    if close_met():
        print(PAGES_BEHIND)
    else:
        print(f"{args[1]}: no to-do met by its {args[3]}")
elif cmd == "todo":
    if len(args) < 3:
        sys.exit("todo <id> add|done|list|met")
    company, row = st.find(args[1])
    before = list(row.get("todo") or [])
    if todo_command(row, args[2], args[3:]):
        if args[2] == "done":
            end_sent_wait(row, before)
        st.save([args[1]])
        print(PAGES_BEHIND)
    elif args[2] == "done":
        # Nothing removed: say where the to-dos went, so nobody looks for them in the wrong place (lesson 21 Nov).
        drops = [h for h in st.full(row).get("history") or [] if h.get("todo_dropped")]
        if drops and not row.get("todo"):
            print(f"{len(drops[-1]['todo_dropped'])} to-do(s) of {args[1]} were dropped into its history on "
                  f"{drops[-1].get('date', '')}, when it became {drops[-1].get('status', '')}")
        name = company.get("name", "") or row.get("company", "")
        others = [r["id"] for c, r in companies(data) if name and r is not row and r.get("todo") and r.get("id")
                  and (c.get("name", "") or r.get("company", "")) == name]
        if others:
            print(f"to-dos at {name} are on: {', '.join(others)} (track.py todo <id> list)")
elif cmd in ("step", "outcome", "received"):
    # PIPELINE changes only here and in no-answer: the tracker is read for the job; written only after the step, for
    # the to-dos a step brings or takes (0.88.0: a first step's full check, a calendar event recorded or closed).
    if len(args) < 3:
        sys.exit(cli.usage(__doc__, __file__))
    company, job = st.find(args[1])
    pipeline = pipeline_load()
    named = dict(job, company=job.get("company") or company.get("name") or "")  # the older shape's row has none
    pid = {"step": step_command, "outcome": outcome_command, "received": received_command}[cmd](
        pipeline, named, args[2:])
    if pid:  # a receipt no later than the one kept writes nothing
        st.save_pipeline(pipeline, [pid])
        close_met(pipeline)  # 0.115.0: the to-dos the step, the outcome or the receipt met; before the step's own
        for first in FIRST_STEP:  # after the step: the step is the fact, the check's to-do follows it
            first_step_check(*first)
        for booked in WARNED:  # a warned employer's booking: its item on the Questions page (0.88.0)
            warned_booking(*booked)
        for job_id, n in EVENT_SET:
            event_recorded(job_id, n)
        print(PAGES_BEHIND)
elif cmd == "no-answer":
    # The No answer stage for today, both ways (0.86.0); --apply: one write of PIPELINE (jobs.json on the new layout).
    if [a for a in args[1:] if a != "--apply"]:
        sys.exit("no-answer [--apply]")
    pipeline = pipeline_load()
    moves = no_answer_moves(data, pipeline)
    for job_id, was, now, word in moves:
        print(f"{job_id}: {was} -> {now} (last word {word or 'none'})")
    if not moves:
        print("no-answer: none to move")
    elif "--apply" not in args:
        print(f"no-answer: {len(moves)} would move -> track.py no-answer --apply")
    else:
        for job_id, _, now, _ in moves:
            entry_of(pipeline, job_id)[1]["stage"] = now
        st.save_pipeline(pipeline, [m[0] for m in moves])
        print(f"no-answer: {len(moves)} moved")
        print(PAGES_BEHIND)
elif cmd == "ends":
    # A posting that ended with its sign-in ask still open (0.89.0, lesson 276): the ask leaves the open asks and the
    # job ends closed, posting closed before sending. A QUESTIONS that cannot be read: one line, its task items not
    # read, the other asks still are.
    class Usage(argparse.ArgumentParser):
        def error(self, message):  # a wrong call: the command's usage lines, exit 2
            print(cli.usage(__doc__, __file__), file=sys.stderr)
            sys.exit(2)

    parser = Usage(prog="track.py ends", add_help=False, allow_abbrev=False)
    parser.add_argument("--apply", action="store_true")
    apply = parser.parse_args(args[1:]).apply
    try:
        held = recordlib.load(env, "questions", {"questions": {}})[0]
    except ValueError as problem:
        held = {}
        print(f"ends: {recordlib.broken(env, recordlib.path(env, 'questions'), problem)}: its task items not read")
    tasks = held.get("questions") if isinstance(held, dict) and isinstance(held.get("questions"), dict) else {}
    now = datetime.datetime.now().astimezone()
    closing = []
    for _, job in companies(data):
        end = ends_at(job)
        if end is None or is_over(job.get("status")) or ends_kind(end, now) != "past":
            continue
        asks = sign_in_asks(job, tasks)
        if asks:
            closing.append((job.get("id", ""), f"the posting ended {ends_text(end, now)} with its sign-in open"))
    for job_id, why in closing:
        print(f"{job_id}: closed: {why}")
    if not closing:
        print("ends: none to close")
    elif not apply:
        print(f"ends: {len(closing)} would close -> track.py ends --apply")
    else:
        st.ready()
        for job_id, why in closing:
            set_one(data, job_id, "closed", why, [], "posting-closed", "", say=False)
        st.save([job_id for job_id, _ in closing])
        close_met()
        print(f"ends: {len(closing)} closed")
        print(PAGES_BEHIND)
elif cmd == "show":
    # Read only: an id on two rows shows both, so the person can see which one to give a new id (find refuses it).
    wanted = next((a for a in args[1:] if a != "--full"), None)
    if wanted is None:
        sys.exit(cli.usage(__doc__, __file__))
    hits = [(c, j) for c, j in companies(data) if j.get("id") == wanted] or [st.find(wanted)]
    for company, job in hits:
        row = {"company": company.get("name", "")}
        if is_company_shape(data):
            # the company's screening verdict, which a job's own row lacks; on a merged folder the records' (0.85.0)
            row["verdict"] = st.verdict(company)
            if company.get(DETAILS):
                row["company_details"] = company[DETAILS]
        # Without --full the row is the summary on every shape: an unsplit row holds its prep and history too. What
        # was left out is named on stderr, for a caller that read them from this output before 0.55.0.
        left = [k for k in ("prep", "history", "earlier") if k in job]
        row.update(st.full(job) if "--full" in args
                   else {k: v for k, v in job.items() if k not in left})
        print(json.dumps(row, ensure_ascii=False, indent=1))
        if left and "--full" not in args:
            print(f"left out: {', '.join(left)} (track.py show {wanted} --full; a job's context: records.py show "
                  f"{wanted})", file=sys.stderr)
elif cmd == "split":
    split_tracker_files(data, "--apply" in args)
elif cmd == "brief":
    import profilelib
    out_dir = None
    if "--out" in args:
        i = args.index("--out")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        out_dir = args[i + 1]
        del args[i:i + 2]
        os.makedirs(out_dir, exist_ok=True)
    wanted = args[1:]
    # 0.102.0: no brief for a job applied to, one whose offer was, or one that may be (offers.gate): the last check
    # before sending. Every earlier brief goes first, so no applier reads one of a refused job.
    refused, sent_numbers = {}, {}
    if wanted:
        import offers
        known = {j.get("id") for j in st.jobs("live")}
        stuck = [i for i in wanted if out_dir and i in known
                 and not recordlib.retried_remove(os.path.join(out_dir, i + ".txt"))]
        if stuck:
            sys.exit(f"brief: an earlier brief is held open: {', '.join(stuck)} in {out_dir}: no brief written; close it "
                     "and run the same command again")
        # A job already ended, or one at an employer the person's rules exclude, gets none either.
        rows = [r for r in st.jobs("live") if r.get("id") in wanted]
        if st.layout == "new":
            rows += [r for r in (st.job(i) for i in set(wanted) - known) if r]
        for row in rows:
            if row.get("status") in ENDED_STATUS:
                refused[row["id"]] = f"{row['id']} is {row['status']}: {no_pay(str(row.get(NOTE) or ''))[:120]}"
            elif el.excluding(env, row.get("company") or ""):
                refused[row["id"]] = f"{row['id']}: the person's rules exclude {row.get('company')}"
        ended, (refused, sent_numbers) = refused, offers.gate(env, [i for i in wanted if i not in refused], bool(out_dir))
        refused.update(ended)
    # The settings that change how a form is filled, once, so every applier's brief carries them.
    # The first name titles a tab that waits on the person: ">>> Jane: Acme type the code <<<".
    filling = ("filling: " + " ".join(f"{k}={choices.value(env, k)[0]}" for k in ("LETTERS", "EMAILED_CODES",
                                                                                   "OPTIONAL_FIELDS"))
               + f" first_name={profilelib.person(env)['first']}")
    # A file holds every answer whole; a value that is no text (an answer 8, a need that is an object) as it is.
    cut = (lambda text, n: str(text)) if out_dir else (lambda text, n: str(text)[:n])
    head = [filling, f"sending: {'ask first' if 'send' in choices.ask_first(env) else 'alone'}"] + years_lines(env)
    if out_dir:
        # The contact values a form asks for go into the file, for the applier, never onto the session's screen;
        # the address, the birth date and every private value stay in the profile (the session types those).
        # 0.88.0: only the channels the person allows (contact.allowed_channels), each its address (the job-search
        # folder's setting, else the profile's), and the preferred one; the consent a form requires, by its setting.
        prof = profilelib.load(env)
        try:
            reach = profilelib.contact(prof)
        except profilelib.ProfileError as fault:
            reach = {"preferred": "", "values": {}}
            print(f"contact settings not read ({str(fault).splitlines()[0]}): the brief names no channel",
                  file=sys.stderr)
        contact = {"name": profilelib.person(env)["name"], **reach["values"], "preferred": reach["preferred"]}
        if any(contact.values()):
            head.append("contact: " + " | ".join(f"{k}={v}" for k, v in contact.items() if v))
        try:
            required = profilelib.setting(prof, "consent", "required_to_apply") is True
        except profilelib.ProfileError as fault:
            required = False
            print(f"consent.required_to_apply not read ({str(fault).splitlines()[0]}): a consent a form requires "
                  "waits for the person", file=sys.stderr)
        head.append(f"consent: required={'yes' if required else 'no'} optional=no")
    else:
        print("\n".join(head))
    # An archived job asked for: its row by the index, its month file alone (0.78.0); none on the old layout.
    live_ids = {j.get("id") for _, j in companies(data)}
    archived_rows = [st.job(i) for i in wanted if i not in live_ids] if st.layout == "new" else []
    briefed = set()
    for company, job in companies(data) + [({"name": r.get("company", "")}, r) for r in archived_rows if r]:
        if job.get("id") not in wanted:
            continue
        briefed.add(job["id"])
        if job["id"] in refused:
            continue
        job = st.full(job)
        p = job.get("prep") or job
        cv = job.get("cv") or p.get("cv_pdf") or ""
        letter = job.get("letter") or p.get("letter_pdf") or ""
        salary = next((p[k] for k in ("salary_eur", "salary") if p.get(k) is not None), job.get("salary_note"))
        lines = [f"== {job['id']} {company.get('name', '')} | {job.get('title')} | {p.get('action')} | "
                 f"{p.get('platform')}",
                 # flat_jobs's precedence: the job's own apply_url (a route set after the prep), then the prepared one
                 f"   url: {job.get('apply_url') or p.get('apply_url') or job.get('url')}",
                 f"   cv: {os.path.basename(cv.replace(chr(92), '/'))} | letter: {letter.replace(chr(92), '/')}"]
        if out_dir:
            lines.append(f"   letter_txt: {str(p.get('letter_txt') or '').replace(chr(92), '/') or 'none'}")
        lines.append(f"   salary (private): {salary} | setup: {cut(p.get('setup') or job.get('setup') or '', 160)}")
        lines += [f"   Q: {cut(a.get('question', ''), 95)} => {cut(a.get('answer', ''), 150)}"
                  for a in p.get("answers") or [] if isinstance(a, dict)]
        lines += [f"   NEED: {cut(n, 230)}" for n in open_needs(p)]
        if sent_numbers.get(job["id"]):
            lines.append(f"   applied before, job numbers: {', '.join(sent_numbers[job['id']])} (the form's page or "
                         "link shows one: stop)")
        lines.append(f"   reason: {cut(p.get('reason') or job.get(NOTE) or '', 260)}")
        if out_dir:
            target = os.path.join(out_dir, job["id"] + ".txt")
            recordlib.write_file(target, "\n".join(head + lines) + "\n")  # a tmp and a replace: never half a brief
            print(job["id"], "->", target.replace(chr(92), "/"))
        else:
            print("\n".join(lines))
    missing = [i for i in dict.fromkeys(wanted) if i not in briefed]
    said = [f"no brief: {line}" for line in refused.values()]
    if missing:  # a typo in an id wrote no file: the applier would look for <dir>/<id>.txt
        said.append(f"brief: no job {', '.join(missing)} in the records: no brief for it")
    if said:
        sys.exit("\n".join(said))
elif cmd == "reopen":
    # A fit skipped only by a setting's cut the person's settings no longer make (APPLY_FITS=high on a normal fit,
    # LONG_SHOTS_PER_DAY=0 on a long-shot, WEAK_PER_DAY=0 on a weak one), never sent: back to found with the old fit
    # result in its history row, so the next run's funnel checks and prepares it (collect_postings.py takes
    # "reopened" rows).
    # A cut job posted again under a new link is already back in the tracker (collect_postings.py lets it in): the
    # newer row wins and the old one stays skipped, so one job never gets two fit checks; of two cut rows of one job,
    # only the newest comes back.
    # --weak: also a fit the score graded weak before 0.46.0 ("weak fit: ..."): the kinds of gaps may grade it a fit
    # now, so it gets a fresh fit check (seen 21 Nov: 55 such skips inside the places).
    import reposts  # noqa: E402
    old_weak = "--weak" in args

    def cut_of(row):
        note = str(row.get(NOTE, "") or "").strip()
        cut = choices.setting_cut(note, env, row)  # the row's reason code first, else the note's words (0.67.0)
        if not cut and old_weak and not reason_code(row) and re.match(r"(?i)(fit:\s*)?weak fit\b", note):
            cut = "the score grade (before 0.46.0)"
        return cut
    cuts = [(c, row, cut_of(row)) for c, row in companies(data)
            if row.get("status") == "skipped" and not row.get("applied") and row.get("id")]  # a row with no id: none
    cuts = sorted([t for t in cuts if t[2]], key=lambda t: str(t[1].get("date") or ""), reverse=True)
    # The person's places now (env, then the search scope): a cut fit outside them stays skipped, as the funnel would
    # leave it out (seen 21 Nov: 60 of 64 outside a scope narrowed to remote and one city).
    import collect_postings as cp  # noqa: E402
    regions = cp.load_places(env)
    outside = [t for t in cuts if t[1].get("location") and not cp.place_ok(t[1]["location"], cp.PLACES, regions)]
    cuts = [t for t in cuts if t not in outside]
    # A cut whose stored fit is a hard gap under today's fit rules stays skipped: a fresh fit check would skip it
    # again (0.46.8: an other-language role).
    rules = (choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env),
             *choices.per_day(env))
    hard = [t for t in cuts if str(choices.regraded(st.full(t[1]).get("prep"), *rules,
                                                    code=reason_code(t[1])).get("reason")
                                   or "").startswith("a hard gap")]
    cuts = [t for t in cuts if t not in hard]

    def job_keys(c, row, side):  # side: "stored" for a job held, "lookup" for a cut looked up (employerlib.same)
        return {(k, reposts.title_key(title_of(row))) for k in reposts.employer_keys(env, c.get("name", "")
                                                                                     or row.get("company", ""), {}, side)}
    cut_ids = {row["id"] for _, row, _ in cuts}
    taken = {k: row.get("id") for c, row in companies(data) if row.get("id") not in cut_ids and row.get("status") != "closed"
             for k in job_keys(c, row, "stored")}
    kept, twins = [], 0
    for c, row, cut in cuts:
        if any(k in taken for k in job_keys(c, row, "lookup")):
            twins += 1
            continue
        taken.update({k: row["id"] for k in job_keys(c, row, "stored")})
        kept.append((c, row, cut))
    cuts = kept
    for c, row, cut in cuts:
        print(f"{row['id']} | {c.get('name', '') or row.get('company', '')} | {title_of(row)[:60]} | {cut} no longer "
              "cuts it")
    if outside:
        print(f"{len(outside)} left skipped: outside the person's places now")
    if hard:
        print(f"{len(hard)} left skipped: a hard gap under today's fit rules")
    if twins:
        print(f"{twins} left skipped: the same job is in the tracker under a newer row")
    if not cuts:
        print("nothing to reopen: no fit skip by a setting the person's settings no longer make"
              + (", and no old weak skip inside the places" if old_weak else ""))
    elif "--apply" not in args[1:]:
        print(f"{len(cuts)} to reopen; dry run: nothing was changed (reopen" + (" --weak" if old_weak else "")
              + " --apply" + (" --per-day " + args[args.index("--per-day") + 1] if "--per-day" in args[:-1] else "")
              + " does it)")
    else:
        # --per-day N: the newest N join the next run, the next N a day later, and so on (the "reopened" date is the
        # day a job joins the funnel). Example: 64 at 15 a day take 5 days.
        at = args.index("--per-day") if "--per-day" in args else -1
        raw = args[at + 1] if 0 <= at < len(args) - 1 else ("?" if at >= 0 else "")
        if raw and not (raw.isdigit() and int(raw) > 0):
            sys.exit(f"--per-day is a whole number above 0: got {raw!r}")
        per_day = int(raw) if raw else len(cuts)
        st.ready()
        start = datetime.date.today()
        for i, (c, row, cut) in enumerate(cuts):
            job = st.full(row)
            change = {"date": today, "status": "found", NOTE: f"reopened: {cut} no longer cuts it"}
            if job.get("prep"):
                change["prep"] = job.pop("prep")
            job.pop("grade", None)
            job.setdefault("history", []).append(change)
            day = (start + datetime.timedelta(days=i // per_day)).isoformat()
            job.update({"status": "found", NOTE: change[NOTE], "reopened": day})
            set_reason(job, "")  # opened again: its reason code goes (0.67.0)
            st.put(row, job)
        st.save([row["id"] for _, row, _ in cuts])
        last = (start + datetime.timedelta(days=(len(cuts) - 1) // per_day)).isoformat()
        print(f"reopened {len(cuts)}: the next run takes {min(per_day, len(cuts))}"
              + (f", then {per_day} a day until {last}" if last != today else "")
              + "; each gets a fit check and, if it passes, a preparation")
        print(PAGES_BEHIND)
elif cmd == "regrade":
    # A fit waiting to be sent, graded again from its stored fit under today's fit rules (0.46.8; seen 21-22 Nov: four
    # Go roles graded on 0.46.4, before the rules that skip them, then sent): a skip now is skipped with its reason, a
    # changed grade is written to the row and its prep. A sent job never changes: its hard gaps today are counted, as
    # information. Found and ended rows stay (a found one gets a fresh fit check; reopen grades its cuts again). A fit
    # the person chose to send over a cut stays, unless it is a hard gap now; an "unread" result changes nothing.
    rules = (choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env),
             *choices.per_day(env))
    # A row the person is working on is held, never skipped (0.47.0; seen 23 Nov: a marketplace row in vetting was
    # skipped by the must-haves of the posting that found it): an open to-do other than a sign-in click, or a PIPELINE
    # entry. The plan skill asks the person about each one: its real role (track.py role) or a skip by hand.
    # Its own read of PIPELINE, as before: a plain JSON read (a BOM is no JSON), unset or missing: {}.
    piped = jobstore.open(env)
    try:
        pipeline = piped.pipeline()
    except ValueError as problem:
        sys.exit(f"{piped.files(('pipeline',))[0]}: not readable JSON ({problem}): regrade needs it to hold rows in a "
                 "hiring process")

    def working_on(row):
        """What shows the person is working on the row, "" when nothing does."""
        todo = next((t for t in row.get("todo") or [] if (t.get("kind") or "todo") != "click"), None)
        if todo:
            return "to-do: " + str(todo.get("text") or "")[:60]
        return "a hiring step in PIPELINE" if pipeline_entry(pipeline, row["id"]) else ""
    skips, held, changes, same, sent_hard = [], [], [], 0, 0
    for c, row in companies(data):
        status = row.get("status") or ""
        if not (is_to_send(status) or is_sent(status) or waits_on_person(status)) or not row.get("id"):
            continue  # a row with no id cannot be written (records.py check names it)
        prep = st.full(row).get("prep") or {}
        if not (prep.get("requirements") or prep.get("gaps")):
            continue
        new = choices.regraded(prep, *rules)
        hard = new.get("action") == "skip" and str(new.get("reason") or "").startswith("a hard gap")
        if status == "submitted":
            sent_hard += hard
        elif new.get("grade") == "unread":
            same += 1
        elif new.get("action") == "skip" and (hard or prep.get("action") != "skip"):
            why = working_on(row)
            if why:
                held.append((c, row, new, why))
            else:
                skips.append((c, row, prep, new))
        elif prep.get("action") == "skip":  # a cut the person chose to send over: only a hard gap changes it
            same += 1
        elif (new.get("grade") or "") != (prep.get("grade") or ""):
            changes.append((c, row, prep, new))
        else:
            same += 1
    for c, row, prep, new in skips:
        print(f"{row['id']} | {c.get('name', '') or row.get('company', '')} | {title_of(row)[:60]} | "
              f"{row.get('status')} -> skipped | {str(new.get('reason') or '')[:160]}")
    for c, row, new, why in held:
        print(f"held: {row['id']} | {c.get('name', '') or row.get('company', '')} | {title_of(row)[:60]} | "
              f"{row.get('status')} | {str(new.get('reason') or '')[:120]}: the person is working on it ({why}): "
              f"record its real role (track.py role {row['id']} \"<the role>\") or skip it by hand")
    for c, row, prep, new in changes:
        print(f"{row['id']} | {c.get('name', '') or row.get('company', '')} | {title_of(row)[:60]} | "
              f"grade {prep.get('grade') or '-'} -> {new.get('grade') or '-'}")
    print(f"regrade: {len(skips) + len(held) + len(changes) + same} waiting to be sent with a stored fit: "
          f"{len(skips)} a skip now" + (f", {len(held)} held (the person is working on them)" if held else "")
          + f", {len(changes)} grade(s) changed, {same} unchanged; {sent_hard} sent are a hard gap under today's rules "
          "(sent: never changed)")
    if (skips or changes) and "--apply" not in args[1:]:
        print("dry run: nothing was changed (regrade --apply does it)")
    elif skips or changes:
        st.ready()
        for c, row, prep, new in changes + skips:
            job = st.full(row)
            job["prep"] = dict(new, regraded=today, **({"graded": graded_stamp("regrade", today)} if new.get("grade")
                                                       else {}))
            if new.get("grade"):
                job["grade"] = new["grade"]
            else:
                job.pop("grade", None)
            st.put(row, job)
        for c, row, prep, new in skips:
            set_one(data, row["id"], "skipped", shorten(f"fit: {new.get('reason', '')} (graded again {today})",
                                                        CAPS["note"]), [], *fit_reason(new.get("reason")))
        st.save([row["id"] for _, row, _, _ in changes + skips])
        close_met()
        # What was written, named after the save as set names its rows (0.49.1; seen 23 Nov: a grade raised alone
        # printed only the pages line, so the write could not be told from a dry run).
        print(f"regrade --apply: saved {len(changes) + len(skips)} row(s): {len(changes)} grade(s) changed, "
              f"{len(skips)} set to skipped" + (f"; {len(held)} held, not changed" if held else ""))
        print(PAGES_BEHIND)
elif cmd == "role":
    # The role the person is really in, when it differs from the posting that found the row (0.47.0; a talent
    # marketplace's posting advertises its pool, the role comes from its vetting; seen 23 Nov: regrade skipped such a
    # row by the posting's must-haves). The posting's title and stored fit move into the history row, so no regrade,
    # reopen or sync grades the row by the posting again. The status stays; no fit check runs: the person is in it.
    if len(args) < 3 or not args[2].strip():
        sys.exit('role <id> "<the real role>"')
    real = " ".join(args[2].split())
    company, row = st.find(args[1])
    job = st.full(row)
    shown = (job.get("prep") or {}).get("title") or job.get("title") or ""  # the title flat_jobs shows
    if shown == real and not job.get("prep") and not job.get("grade"):
        print(f"{args[1]}: its title is already {real!r} and it holds no posting's fit: nothing changed")
        sys.exit(0)
    change = {"date": today, "status": job.get("status", ""), NOTE: f"real role: {real} (the posting's title and fit "
              "are in this row)", "posting_title": shown}
    if job.get("title") and job["title"] != shown:
        change["title_before"] = job["title"]  # the job's own title, which its applications folder is named by
    for key in ("prep", "grade"):
        value = job.pop(key, None)
        if value:
            change[key] = value
    job["title"] = real
    job.setdefault("history", []).append(change)
    st.ready()
    st.put(row, job)
    st.save([args[1]])
    print(f"{args[1]} {company.get('name', '')}: {shown[:60]} -> {real} ({job.get('status', '')}; the posting's fit "
          "is in its history)")
    print(PAGES_BEHIND)
elif cmd == "replies":
    # What sent applications brought, per fit grade (0.51.0): invited (a hiring step), rejected or closed without a
    # step, no reply yet, and declined: the person's own no (withdrawn) without a step, which is no employer's answer
    # (before 0.101.0 counted closed). Counts only: which grades earn answers. 0.110.0: hiring.py's labels, the
    # steps of PIPELINE and of the step folders.
    import hiring  # here: it reads fetch_jd, which no other command needs
    pipeline, scanned = st.pipeline("all"), {}  # unset or missing: {}; the archived jobs' too (0.78.0)
    table = collections.defaultdict(collections.Counter)
    # a stage the records do not know (hiring.py "other") is an answer of no known kind: closed, as before 0.110.0
    words = {"accepted": "invited", "rejected": "rejected", "withdrawn": "declined", "closed": "closed",
             "other": "closed"}
    for _, row in companies(data):
        came = hiring.of(env, st.layout, row, pipeline, today, scanned)
        if came is None:
            continue
        g = row.get("grade") or ((row.get("prep") or {}).get("grade") if not row.get(DETAILS)
                                 else (st.full(row).get("prep") or {}).get("grade")) or "-"
        kind = words.get(came.label, "no reply")
        table[g]["sent"] += 1
        table[g][kind] += 1
    cols = ("sent", "invited", "rejected", "closed", "no reply", "declined")
    print(f"{'grade':10} " + " ".join(f"{c:>8}" for c in cols))
    order = {"high": 0, "normal": 1, "long-shot": 2, "weak": 3}
    for g in sorted(table, key=lambda k: (order.get(k, 4), k)):
        print(f"{g:10} " + " ".join(f"{table[g][c]:>8}" for c in cols))
    total = sum(table.values(), collections.Counter())
    print(f"{'total':10} " + " ".join(f"{total[c]:>8}" for c in cols))
    if scanned.get("unreadable"):
        print(f"step folders not readable: {scanned['unreadable']} (their steps not counted)")
elif cmd == "list":
    # The archived jobs after the live ones, from the index alone (0.78.0); none on the old layout.
    for company, job in companies(data) + [({"name": k["employer"]}, k) for k in st.archived()]:
        if len(args) < 2 or job.get("status") == args[1]:
            # A row with no id shows "-" (records.py check names it); the other rows as before.
            print(f"{job.get('id') or '-':8} {job.get('status', ''):15} {company.get('name', '')[:28]:28} "
                  f"{title_of(job)[:50]}")
elif any(st.verdict(c) for c, _ in companies(data)):
    # A tracker with screening verdicts: counts by verdict and status, then each company left out and why. On a merged
    # folder (0.85.0) a company that holds no verdict counts by the records' (st.verdict; none: pending).
    def verdict_of(company):
        return (st.verdict(company) or "pending") if "verdict" not in company and st.one_verdict() \
            else company.get("verdict", "pending")
    counts = collections.Counter((verdict_of(c), j.get("status", "")) for c, j in companies(data))
    for (verdict, status), n in sorted(counts.items()):
        print(verdict, status, n)
    for company in data.get("companies", []):
        if verdict_of(company) in ("exclude", "uncertain", "incomplete"):
            merged = "verdict" not in company
            company = expand_company(PATH, company)  # a split row keeps its hits in the detail file
            # The verdict's own reason: the person's override, the rules' reasons (sync writes rule_reasons for a
            # category setting), else the screen's hits. A merged company: the records' reasons that exclude (a
            # finding's category and fact, or the person's decision), else the screen's hits.
            rules_why = [r for r in (st.records_view(company["name"]) or {}).get("reasons", [])
                         if r.startswith(("exclude: ", "the person decided exclude", "held: "))] if merged else []
            why = company.get("override") or "; ".join(str(r) for r in company.get("rule_reasons") or rules_why) \
                or "; ".join(f"{h.get('criterion', '')}: {str(h.get('finding', ''))[:110]}"
                             for h in (company.get("hits") or [])[:2] if isinstance(h, dict))
            print("  ", verdict_of(company).upper() if merged else company["verdict"].upper(), company["name"], "-",
                  why)
else:
    counts = collections.Counter(j.get("status", "") for _, j in entries(data))
    for status in list(STATUSES) + sorted(set(counts) - set(STATUSES)):
        if counts[status]:
            print(f"{status:15} {counts[status]}")
    print(f"{'total':15} {sum(counts.values())}")
