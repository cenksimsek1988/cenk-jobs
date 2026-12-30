# The run without the person's computer

For a session on another machine: no Chrome of theirs, perhaps no network in the shell and no Workflow tool. The steps are those of [SKILL.md](SKILL.md); this file says how the run opens and closes, and what is done differently. A step it does not name is done as written there, never left out.

## The shared folder

The records live in one folder that every run can reach. A run works on a copy and saves it back at the end.
- `records/`: the main folder. `cloud.env`, optional: settings that hold for these runs only, and `TZ=<the person's zone>`. `home/`: their profile. `python-libs.tgz`, optional: for the title gate; without it the gate is off.
- `scans/<day>/`: what each run leaves.
- Rules the person wrote for their own runs, in this folder or in the task's prompt, win over this file. They never win over `../../RULES.md`.

## Open

1. Get the plugin's main branch: `git clone -q --depth 1 <its repository> <a new folder>`.
2. `sh <plugin>/cloud/start.sh <shared folder>`. `STOP:` ends it: do what the line says, else report it and stop. `NOTE:` goes into the report.
3. It prints one line, `. <work folder>/run.env`. Every shell call begins with it: it moves into the copy of the records and sets `$S` (the scripts), `$C` (this plugin's `cloud/`), `$RUN` (this run's folder), `$CLOUD` (the shared folder) and the time zone. A script is then `python3 -I "$S/run.py" start scheduled`.

## Nobody is there

On top of what SKILL.md says: no sign-in, no draft in Gmail, no calendar event, nothing installed, nothing in Gmail moved or deleted. A reply that a mail needs is text in the report. When the person writes to the session later, that ends: their word counts as everywhere.

## What differs, by step

**Mail.** With the Gmail connector: read, record, label. LinkedIn messages and Spam are left to the computer.

**Checks.** No problems here: Chrome, pypdf, folders of CVs and applications that are not in the copy.

**Answers.** After `records: ... saved` at the very end, delete them from the page's store. Until then they are the only other copy.

**The computer's answer,** before the search: a new `from-pc.json` in the exchange folder ([weekend-pc.md](weekend-pc.md)). Save it into `$RUN`, then `python3 -I "$C/for_pc.py" take "$RUN/from-pc.json" "$RUN/pc"`. Exit 1: the lines it refused are in `$RUN/pc/refused.md`; correct them, then `track.py batch` that file. Read the file's `notes` too: nothing prints them.

**Search.** In place of LinkedIn and of the plain `collect.py`:
1. `python3 -I "$C/read_pages.py" "$RUN"` writes `plan.tsv`, a line a page, and `ask.md`, how to read one. It also writes `live.tsv`: boards of which the web reader has only an old or a cut copy.
2. About 25 lines to an agent, five agents side by side: "Work in $RUN. Read ask.md, then do what it says for lines a to b of plan.tsv. Write only under raw/."
3. The same command again: it now plans only what is missing or failed. Give those out once more, no third time.
4. With a browser of the session's own (`browser_navigate` among its tools): the lines of `live.tsv`, three to an agent, one agent after another, since they share one window: "Work in $RUN. Read ask-live.md, then do what it says for lines a to b of live.tsv. Write only under raw/." Without one: go on, these boards wait for the computer.
5. `collect.py --pages "$RUN/raw" --linkedin "$RUN/pc/linkedin" --out "$RUN/search.json"`. A search that was not read whole stays due by itself.

Over 400 pages: the first 400, and say how many are left. Never go round a page that refuses.

**Screen.** `screen.py start "$RUN/screen" --search "$RUN/search.json"`, then as in `../search/SKILL.md`, "Screen": each task file goes to an agent of the session with the model the file names, its texts to agents with a web reader. Go on until exit 0.

**Applications.** The list, and nothing is sent. CVs and letters are printed by LibreOffice, by themselves.

**Settings.** A setting the person changes in such a session is not saved with the records: write it where it stays, `settings.py --env "$CLOUD/records/job-search.env" set KEY=value`. The same for the links of new pages.

## Left for the computer

What this machine cannot do is one row each, at once: `python3 -I "$C/for_pc.py" add <kind> "<what>" link=<address>`:
- `apply` with `job=<id>`: a form at a site that refuses this browser. `go=<today>` only when the person said, in their own words, to send that application.
- `site`: a page or an account only their Chrome reads. The searches that `read_pages.py` names for the computer come by themselves.

Before the computer's day: `python3 -I "$C/for_pc.py" make "$RUN/pc"`, and its `for-pc.json` goes into the exchange folder in place of the old one, with the letter of each application it lists. No answer after that day: the computer was off, the rows stay. Say so once.

## Close

Also after a run that broke off:
1. A screening that did not reach exit 0: `rm -r "$RUN/screen"`. Its task files hold the person's facts, and this folder is kept. Its postings come again in the next run.
2. SKILL.md, steps 8 and 9: `run.py finish`, then the pages.
3. `sh "$C/finish.sh"`. Only `records: ... saved` means that the run's work is kept. `STOP:` or `NOT SAVED:` goes to the top of the report, with the folder it names.
4. Delete the recorded answers from the page's store. Then the report.
