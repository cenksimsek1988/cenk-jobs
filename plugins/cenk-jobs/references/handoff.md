# The hand-off: lines the coordinator applies

Read by a sub-session before it writes its hand-off, and by the coordinator that records one
(/cenk-jobs:coordinate, "The handoff every sub-session ends with"). The file is `handoffs/<short name>.md` in the
main folder (shared rules), named like the session. `RULES.md` wins over this file.

## What it holds

- Only what no script has recorded yet. What the session may write (/cenk-jobs:coordinate, "Keeps the shared
  records") it writes itself, before the hand-off, several writes in one file of lines: `records.py apply <file>`
  (`records.py --help apply` lists the lines). A sent job is the session's own write, never a hand-off line.
  Example: `sent J7 cv="Backend Lead" letter=none "sent with the backend CV"`.
- One line an item, quoted as in a shell, and nothing else: no heading, no list mark, no prose. An empty line is
  skipped. Example: `open J9 needs-person`.
- Never a profile, private, guarded or pay value (RULES.md, "Honesty and what Claude never does"). A fact about
  the person is its profile key alone. Example: `fact person.phone`.
- The last line is `done`.

## The lines

- `sent <id> cv=<variant> letter=<path|none> ["<what was sent>"]`: an application sent (`track.py sent`), the
  session's own write in its file of lines; applied whatever its text's length or keys: a long text is cut.
  Example: `sent J7 cv="Backend Lead" letter=none "sent on Greenhouse"`.
- `signed-in "<site>"`: the person signed in to a site (`track.py signed-in`), the session's own write; the jobs
  waiting on it go back. Example: `signed-in "Acme Careers"`.
- `held <job id> "<tab title>" <link> draft=yes|no`: a form left filled in a tab: the tab's title, the form's plain
  link, and whether the site keeps a draft (its site note's "Draft:" line).
  Example: `held J7 ">>> Jane: Acme review, Submit sends it <<<" https://acme.example/apply/12 draft=no`.
- `draft <job id> thread=<thread id> reply|withdrawal|application`: an email draft left for the person to send,
  with its Gmail thread. Example: `draft J7 thread=18c2f0a1b2c3 reply`.
- `ask <job id> decision|essay|answer|account|code|other "<text>"`: a question for the person that is not on the
  Questions page yet. Example: `ask J7 essay "Why do you want to work at Acme?"`.
- `fact <key>=<value>`: a new fact the person stated, by its master-record key; a fact about the person themselves
  is in the profile already (`profilelib.py set`) and is named with no value.
  Example: `fact form_answers.notice_period="2 months"`.
- `learn "<fact>" [source=<name>]`: a career fact with no key of its own, one line, at most 200 characters, no
  first person, no pay (0.95.0). Sent to the coordinator by message the moment it is learned, then kept in the
  hand-off too: the coordinator's second apply finds it unchanged. Example: `learn "Led the move to Kafka at Acme,
  2021" source=write-acme`.
- `weak technical|behavioural|roadmap "<line>"`: a weak answer for the study notes (`study.md`), a fact with its
  date and step.
  Example: `weak technical "2026-11-19 Acme technical: Kafka consumer groups, answered weakly -> study rebalancing"`.
- `open <job id> <status>`: a job the session leaves unfinished, with its status now.
  Example: `open J9 needs-person`.
- `note "<text>"`: a fact no other line holds, one a line.
  Example: `note "approved answer: J7, question job-j7-why-acme, handoffs/write-acme-why.answer.md"`.
- `done sent=<n> held=<n> asked=<n> open=<n>`: the last line: the jobs sent, and the `held`, `ask` and `open`
  lines above it. Example: `done sent=2 held=1 asked=1 open=0`.

## Before it is sent

- `records.py apply handoffs/<short name>.md --check`: every line's shape, nothing written; a bad line is named
  with its number, and the file is corrected until none is. Example: `checked 6, refused 0`.
- Then one line to the coordinator, and the session stops.
  Example: `apply-acme: sent 2, held 1, asked 1; handoffs/apply-acme.md`.
- A session that holds a form (a `held` line) is never stopped, ended or archived: `filling-session.md`.

## What apply does with each line

The coordinator runs `records.py apply <file> --session <its own id>`; a sub-session never passes `--session`,
and without it a `fact` that would be written, a `learn` and a `weak` line are refused: those records are the
coordinator's.

- `held`: a to-do on the job with the title, the draft fact and the link, unless one of its to-dos names the
  title already; the session's row gets `tab=yes`.
- `draft`: a to-do on the job. Example: `Send the draft: reply (thread 18c2f0a1b2c3)`.
- `fact`: written when the master record holds the key; else printed with the command that adds the key. A value
  it replaced is named. Example: `fact form_answers.notice_period: replaced a value (the old one:
  career-history.jsonl)`.
- `learn`: appended to the master record's `learnings` as `{date, source, fact}` (`career_view.py learn`); the
  same fact again is unchanged.
- `weak`: appended to `technical.md`, `screening.md` (behavioural) or `roadmap.md` in `INTERVIEW_LESSONS_DIR`.
- `ask`, `note`, `done`: printed for the coordinator; `ask` with the `questions.py add` line to run.
- `open`: compared with the tracker and printed only when they differ.
  Example: `open J9 needs-person: the tracker says submitted`.
- The same file applied again changes nothing. Example: `already applied 2026-11-29 21:05: nothing changed`.
  A file whose lines were only printed is applied again as often as asked.
