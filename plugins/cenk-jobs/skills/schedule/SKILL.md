---
name: schedule
description: "Schedule the job-search run: creates, moves or stops the scheduled task (weekdays at 19:00 by default), whose wake messages the coordinator. Use for 'schedule my job search', 'run it every day', 'change the run time to 8am', 'stop the daily run', 'her gün çalıştır'. Not the search itself."
---

# Schedule: the scheduled run

Read `../../RULES.md` first.

## Create, move or stop

- Create (on the person's OK): a scheduled task "Job search: weekday run", Monday to Friday at `SEARCH_TIME`
  (default 19:00 local time; cron `0 19 * * 1-5`; the scheduler may add a few minutes). Weekend runs only when the
  person asks: then "Job search: daily run", cron `0 19 * * *`. Its working folder is the main folder; its
  prompt is the text `run.py prompt` prints. The task's own session does no job-search work (Cenk, 15 Dec 2026): it
  messages the person's coordinator (recorded by id, any title: `sessions.py role coordinator`; none recorded: its
  title), which starts the run and wakes Mail, Search and Apply; then it ends
  (`../../references/standing-sessions.md`, "The daily run").
- The task's permission mode is the one the person's job-search sessions run in (0.99.0; seen 14 Dec 2026: a run
  in auto mode could not reach the coordinator, Mail or Search). A session in another mode holds a message for its
  person's approval, or refuses it: the same mode is the only route. The person sets it in the app's Scheduled
  tasks; the plugin never does. Said at create, and when `run.py wake` prints its `fix:` line.
- The prompt is that one line, nothing else: no rule of its own, no version, no one-off step; the skills hold the
  rules. It names each write action the run takes: the app lets a scheduled run take only those its task asks for.
  Example: with "Run /cenk-jobs:coordinate for today's run." alone, the coordinator gets no message. Seen 16-23
  Nov: a prompt's own "a coordinator is active: write nothing, stop" ended five runs.
- Move: change the task and `job-search.env` together: `SEARCH_TIME`, and `SEARCH_DAYS` (`weekdays`, `daily`, or the
  days as text, example `Mon, Wed`). Stop: disable or delete the task on the person's yes, and `SEARCH_DAYS=none`.
- The dashboard header reads the two keys ("Next: weekdays at 19:00."). Each run, the coordinator (never the task's
  session) compares them with the task's real schedule (the scheduled-tasks list) and corrects the keys. A task that
  runs every day stays so until the person changes it. Example: the task has cron `0 19 * * *` and the key says
  `weekdays`: write `SEARCH_DAYS=daily`.
- Each run also reads the task's prompt at its start, in the coordinator (never the task's session):
  `run.py prompt <the file at its path in that list> --session <own id>`. `prompt: another prompt` is one problem row
  naming the write actions its text holds back, and one question it puts on the Questions page itself
  (its `asked:` line: `questions.py add general "The scheduled run's
  prompt is not the plugin's line; replace it?" detail="It lacks: ..." options="yes:Yes, replace it|no:No, keep
  mine"`); on yes `update_scheduled_task` gets the text of `run.py prompt`. Example: the older one-line prompt holds
  back every write action. Each action such a run holds back goes through `run.py held` (/cenk-jobs:coordinate).
- Say the result in one line: "Scheduled run: weekdays at 19:00; it wakes your job-search coordinator."
- A trigger's turn may not start other sessions: the task's session starts none and takes no lock; the
  coordinator and its standing sessions do the work. A coordinator it cannot reach gets `handoffs/run-<date>.md` and the
  person a Questions page item (`run.py wake ... refused`), so no day is lost unseen.

- Two machines (0.129.0): the weekday runs in the cloud, a weekly round on this computer for what needs the person's
  Chrome: `../../references/pc-round.md`, "Setting it up on the computer, once".

## What each run does

The task's session: `../../references/standing-sessions.md`, "The daily run", steps 1 to 3, then it ends. The
coordinator, on its message: the "Each run" list (/cenk-jobs:coordinate), from `run.py start <own id> scheduled` to
`run.py finish <own id> ok|failed|stopped`. Example: `run started 19:02 (scheduled); apply: auto, high fits, sent
alone; variant default`.
