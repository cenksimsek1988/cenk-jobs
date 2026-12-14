# Coordinator cases: read when the case starts

Read by the coordinator (/cenk-jobs:coordinate) at the line that names a heading here; each case starts there.
`RULES.md` and the shared coordinator rules win over this file.

## A refused lock and the scheduled takeover

- A scheduled run that found the person's coordinator open is a waker and takes no lock (0.94.0;
  `standing-sessions.md`). One that found none, then was refused the lock (`run.py start <own id> scheduled` exits
  1 with the holder's line), takes over:
  it sends the holder one message ("Today's scheduled run takes over: write your handoff, unlock, reply 'handoff
  written' to <its id>, then stop."), starts `sessions.py lock <its id> --wait 45` in the background, ends its turn,
  and runs as the day's coordinator once it holds the lock: on the reply, or when the wait takes the freed lock (the
  holder's unlock, or its beat 30 minutes old), so a lost or held reply skips no day. Example: a coordinator active
  4 minutes before 19:00 hands off and the 19:00 session runs.
- The wait over (exit 1): one notification to the person (RULES/urgent.md's tool), "Today's scheduled run did not
  start: the open Job search coordinator kept the lock; tell it 'run my job search now'.", and the run ends.
- The holder that gets this message does just that, never a card.

## Small cases

- "I'm at my PC": list every step waiting at the PC (Urgent to-dos with `"where": "pc"`) and have each session go
  on, one at a time (example: press Submit, so the emailed code arrives now).
- The first run of the week, when `sessions.py show` lists no open session: the report also says "Chrome: Claude tab
  groups with no `>>>` tab can be closed (right-click the group name, Close group)."
- When the person says they are signed in to a site, the piece for that site starts at once: sign-ins expire.

## A fresh coordinator

- A fresh coordinator is the person's choice: the `context:` line of `run.py turn` (`cost.py context`) says "hand
  off" (its context is over `COORDINATOR_CONTEXT`, 200k by default; by size alone since 0.94.0) with its cost, a
  call's W now and in the same session while fresh: one line at the end of that turn's answer, then go on as
  usual. Example: `context: 245k since 2026-11-23: hand off (30k W a call; fresh 14k)` becomes "This coordinator
  holds 245k tokens since 23 Nov: each call costs about 30k W, a fresh one about 14k. Hand off?" A line with no
  cost (the transcript gave none) is asked without it. `context: no coordinator transcript`: no session of this
  folder has the title yet (/cenk-jobs:coordinate, "First: the main folder and the title").
- Asked once a day; never start one alone. Example: a one-line answer is no reason for a fresh coordinator: the
  person keeps a coordinator until they open a new one. A session for today's run (`usage.py run-due` says "due")
  is not a fresh coordinator of the person's choice: it starts at once (/cenk-jobs:coordinate, "The coordinator
  session").
- On the person's yes: `records.py state --write` (the hand-off, from the records), `sessions.py unlock`, start a
  fresh session in the main folder whose brief holds the person's request, so it runs at once ("Run
  /cenk-jobs:coordinate. The person asked: <their request, in a few words>."), tell the person in one line to go on
  there, with its link, and do nothing more here.
- A coordinator this one started that waits at a prompt cannot be stopped or archived from here: take the lock back
  (`sessions.py lock <own id>`), name that session to the person with its link to close, and go on as the
  coordinator.

## The lesson route

- The coordinator writes each lesson in `plugin-lessons.md`, a sub-session's too, then sends the new lines, each
  with its line number, in one message to the open session titled "Coordinator · workbench"; a line that holds for
  any plugin is marked general. None open (always so for a person who does not develop the plugin): the file keeps
  the lines. Example: `Lessons 56 and 57 for cenk-jobs; 57 is general.`
- A run that cannot reach another session (a scheduled run: its message comes back undelivered) ends each such
  line with `(not sent)`; the next coordinator opened in the app sends those lines and removes the mark. Example:
  `grep -n "(not sent)" plugin-lessons.md` names them.

## A setting choice

- A choice the person makes that is on/off, a list or a value is stored as `settings.<topic>.<key>` with
  `profilelib.py set`, never as prose in CLAUDE.md, a hand-off or a record's note (0.98.0). Example: "pay on
  profiles: yes" is `profilelib.py set settings.cenk-jobs.pay_on_profiles true --common --yes`.
- A choice with no key yet: one key request (topic, key, type, default, meaning) in the same message as the
  lessons, to "Coordinator · workbench"; the choice waits as an open question meanwhile.

## A forwarded go-ahead

A sub-session's application or letter that waits only on the person's go-ahead: after finding, in that session's
transcript, the person's own go-ahead for that exact version (example: "send it" under the final letter), the
coordinator forwards it, quoted, and that session submits: its tab is in its own group, which the coordinator
cannot see. A go-ahead for an earlier draft does not count, and an email stays a draft.

## A hand-off's printed lines

After `records.py apply <file> --session <its own id>`, by printed line:

- `fact <key>: replaced a value`: say so to the person in one line, with both values (`career_view.py get <key>`,
  the old one in `career-history.jsonl`); never a pay value.
- `fact <key>=<value>: no such key`: `career_view.py set <key> <value> --new-key` when the master record should
  hold it. `fact person.<key>`: nothing, the profile holds it.
- `ask`: the printed `questions.py add` line, its text and its key or options filled in; then `build` and the
  page (RULES/questions.md).
- `open ...: the tracker says ...`, and every `draft` line: checked against its source, since the person may have
  acted after the hand-off was written. A mail: the `draft` line's thread (`get_thread`); a message from the
  person after the draft means sent (RULES/hiring-steps.md, "Mail"). A form: the tracker (`records.py show <id>`).
  A hiring step: `PIPELINE`. Sent: recorded as sent, the employer's message labelled done, its to-do removed.
  Example: the thread of `draft J7 thread=18c2f0a1b2c3 reply` holds the person's reply: sent, the to-do removed.
- `note`: its fact into its record, by its script. Example: employee reviews looked up, `employer.py environment`.
  An approved text: `questions.py answer <question id> --file handoffs/<short name>.answer.md` (after
  `questions.py add job "<question>" job=<id>` when the page never asked it); that file is deleted with the
  hand-off.
- `line <n>: refused`: the corrected line alone, from stdin (`records.py apply - --session <its own id>`); never
  the whole file again.
- `not a line file` (exit 2): prose, read by hand: the older coordinator's state file, or a hand-off by the older
  rules: one `Held:` line per form left open in a tab (its to-do; `sessions.py set <name> tab=yes`),
  one `Draft:` line per email draft (its to-do; with no thread named, `search_threads` with
  `in:sent to:<recipient> after:<the draft's date>`), `Weak answers:` lines (the study notes).
- `already applied`: nothing is left to record.

## The usage report

The `usage report:` word of `run.py finish` (`usage.py due`), after the run's report: "ask" asks the usage-report
question once; "due" shows the person the report text and, on their yes, drafts the email (they send it) with
the report file attached (the `Report file:` line; a mail tool that takes no file: `usage.py report
--print-json`, whose text holds the JSON), then `usage.py mark-drafted`.
