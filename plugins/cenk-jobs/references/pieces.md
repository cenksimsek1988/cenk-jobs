# Pieces: the coordinator's sub-sessions

Read by the coordinator (/cenk-jobs:coordinate, "Pieces") before it starts a sub-session. `RULES.md` wins over this
file. Moved from the coordinate skill in 0.97.0.

One sub-session per piece (`start_session`): fresh context, the same main folder, a short name. Its brief (shared
rules) names the jobs by company, role and id, the CV and letter files, the answers from `MASTER_RECORD` it needs,
`${CLAUDE_PLUGIN_ROOT}/RULES.md` and the skill it runs, the script path (`${CLAUDE_PLUGIN_ROOT}/scripts`), and
the handoff (/cenk-jobs:coordinate, "The handoff every sub-session ends with"). It ends with:
"Close each Chrome tab as soon as its own work ends; keep only held `>>>` tabs, each with its to-do's link. Before
your final report, `run.py tabs`: close each tab it names, and name each held tab in the report."

Every long piece goes to a fresh session: searches, workflows, analyses, page-check rounds, publish-and-verify
rounds, and requests from other sessions. The coordinator records results and answers messages. A piece the app
will not start (a turn a message started) is a card or a question to the person (shared rules), never run in the
coordinator's own context, a form whose sign-in may expire included. Example: a search, a workflow of many agents
or an analysis is a sub-session's, never the coordinator's. One exception: a scheduled run starts no session (a
trigger's turn may not; `/cenk-jobs:schedule`): it runs the scripts, the workflow, plan and the Gmail step in its
own fresh context, applies through `cenk-jobs:applier` subagents, which share its tab group, and proposes any
other piece as a card. A coordinator by hand fills no form and runs no browser sweep: an apply sub-session's
appliers share that sub-session's tab group.

| Piece | What the sub-session does | Example name |
|---|---|---|
| Apply | Every form is filled by a `cenk-jobs:applier`, a single one too, one tab each: it fills the form and submits by `ASK_FIRST` (with `send`: after the forwarded go-ahead), and returns a block the session records. The session opens no form itself. At most `APPLY_PARALLEL` at once, never two on the same site. A step only the person can do live (a code, a sign-in, a CAPTCHA) is done in the applier's held tab, in a sub-session with `/cenk-jobs:apply`. | `apply-acme` |
| Prepare one step | `/cenk-jobs:prepare` prep notes for one hiring step, in its own folder. | `prep-acme-18nov` |
| Study for one step | `/cenk-jobs:prepare` studying: brief, weak points, likely questions, with the person. | `study-acme-6nov` |
| Practice for one step | `/cenk-jobs:practice`, on prepare's request with its question list: coding tasks and a theory quiz in the person's practice project, one topic a session. | `practice-acme-18nov` |
| Plan | `/cenk-jobs:plan`: the cleared jobs in the apply order, each CV and letter, the batch. | `plan-2026-11-29` |
| Search sweep | `/cenk-jobs:search`; one row per posting. | `search-2026-11-06` |
| Tune the search | `/cenk-jobs:tune-search`, on the person's word: candidate searches over one week, the winner applied, its report. | `tune-2026-11-23` |
| Employer check | Before an employer's first hiring step: `workflow_args.py --screen "<name>" --out <dir>` (it prints "screened on <date>" when the check ran in the last 90 days), the workflow on that `args.json`, and the journal's path in the handoff; the coordinator runs `track.py sync <journal>`. | `check-acme` |
| Essays round | `/cenk-jobs:write` with the person, one question or letter at a time: the company and role, their background and gaps, a draft in their voice, revised together. | `write-acme-why` |

An essays round, and every session that drafts answers for a form: `drafts.md`, "A posting that
closes".

In progress (`../RULES/run.md`, "Dashboard": `working` to-dos, the sessions record): work in a scheduled run's subagent
gets a `working` to-do on each job, removed when its report is recorded (its closes: `hand`). Example: `track.py
todo J1 add working "filling the Workday form; wait" owner=claude`.

Limits: at most `APPLY_PARALLEL` (default 2) sessions or subagents use the browser at once, each only in tabs it
opened, each tab closed as its own work ends (an applier's as its form is sent or fails). A piece that needs a file
outside its own step folder or `apply/bodies` / `apply/letters` asks the coordinator first.
