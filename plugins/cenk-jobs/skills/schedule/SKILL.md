---
name: schedule
description: "Schedule the job-search run: creates, moves or stops the scheduled task that starts it in the main session (weekdays at 19:00 by default). Use for 'schedule my job search', 'run it every day', 'change the run time to 8am', 'stop the daily run', 'her gün çalıştır'. Not the search itself."
---

# Schedule: the scheduled run

Read `../../RULES.md` first.

## Create, move or stop

- Create (on the person's OK): a scheduled task "Job search: weekday run", Monday to Friday at `SEARCH_TIME`
  (default 19:00 local time; cron `0 19 * * 1-5`; the scheduler may add a few minutes). Weekend runs only when the
  person asks: then "Job search: daily run", cron `0 19 * * *`. Its working folder is the main folder; its
  prompt is the text `run.py prompt` prints. With the person's coordinator open (recorded by id, any title:
  `sessions.py role coordinator`; none recorded: its title), the task's own session is a waker (0.94.0): it wakes
  the standing Mail and Search sessions and ends (`../../references/standing-sessions.md`, "The daily run"). With
  none open, it is that day's coordinator: it takes the title "Job search coordinator" and records its id only as
  that file says, then starts with the handoff check, so no run pays for an older session's context.
- The prompt is that one line, nothing else: no rule of its own, no version, no one-off step; the skills hold the
  rules. It names each write action the run takes: the app lets a scheduled run take only those its task asks for.
  Example: with "Run /cenk-jobs:coordinate for today's run." alone, no session gets its message and no calendar
  event is made. Seen 16-23 Nov: a prompt's own "a coordinator is active: write nothing, stop" ended five runs.
- Move: change the task and `job-search.env` together: `SEARCH_TIME`, and `SEARCH_DAYS` (`weekdays`, `daily`, or the
  days as text, example `Mon, Wed`). Stop: disable or delete the task on the person's yes, and `SEARCH_DAYS=none`.
- The dashboard header reads the two keys ("Next: weekdays at 19:00."). Each run, compare them with the task's real
  schedule (the scheduled-tasks list) and correct the keys. A task that runs every day stays so until the person
  changes it. Example: the task has cron `0 19 * * *` and the key says `weekdays`: write `SEARCH_DAYS=daily`.
- Each run also reads the task's prompt at its start: `run.py prompt <the file at its path in that list> --session
  <own id>`. `prompt: another prompt` is one problem row naming the write actions its text holds back, and one
  question it puts on the Questions page itself (its `asked:` line: `questions.py add general "The scheduled run's
  prompt is not the plugin's line; replace it?" detail="It lacks: ..." options="yes:Yes, replace it|no:No, keep
  mine"`); on yes `update_scheduled_task` gets the text of `run.py prompt`. Example: the older one-line prompt holds
  back every write action. Each action such a run holds back goes through `run.py held` (/cenk-jobs:coordinate).
- Say the result in one line: "Scheduled run: weekdays at 19:00, in a fresh main session."
- A trigger's turn may not start other sessions: the run, a fresh session, does its pieces itself and applies through
  `cenk-jobs:applier` subagents (the one exception, /cenk-jobs:coordinate "Pieces"), or proposes a piece as a card.
- A scheduled run that finds the person's coordinator open wakes the standing sessions and takes no lock (`run.py
  start <own id> scheduled --coordinator <its id>`). Only one that started without it and finds a coordinator's
  lock held (`run.py start` prints the holder's line and exits 1) takes over: it asks that coordinator for its handoff ("write your handoff, unlock,
  reply 'handoff written', then stop"), waits for the lock in the background
  (`sessions.py lock <id> --wait 45`), and runs as the day's coordinator once it holds the lock: on the reply, or
  when the wait takes the freed lock (/cenk-jobs:coordinate). Example: the coordinator was active 4 minutes before
  19:00; it hands off and the 19:00 session runs. Seen 16-18 Nov: the run stood aside and never ran.

## What each run does

A waker: `../../references/standing-sessions.md`, "The daily run": the standing sessions do the work and the
coordinator finishes the run. Otherwise the coordinator's "Each run" list (/cenk-jobs:coordinate), in its order,
from `run.py start <own id> scheduled` to `run.py finish <own id> ok|failed|stopped`. Example: `run started 19:02 (scheduled); apply: auto, high fits,
sent alone; variant default`. In a scheduled run the pieces run in the run's own session, applying through
`applier` subagents, or become cards, since a trigger's turn starts no session (above).
