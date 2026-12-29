---
name: search
description: "Find new job postings and screen them: reads the saved searches, drops what cannot fit, checks fit and employer, prepares CV, letter and answers. Also adds, changes or stops saved searches. Use for 'find me jobs', 'any new postings?', 'does this job fit me?', 'search also in Berlin', 'cerca lavoro', 'iş ara', 'Jobsuche'. Never applies."
---

# Search and screen

Read `../../RULES.md` first. `$RUN` is a new folder outside the main folder. Scripts decide who is in and who is out; you carry work to agents and answers back.

## Find

1. `searches.py due`: what is read today, and by whom. None saved, or the person wants other searches: [searches.md](searches.md). `held:` is a site that refused; tell the person.
2. **LinkedIn**, in the person's Chrome: [linkedin.md](linkedin.md). No Chrome here: its searches stay due.
3. **Sites an agent reads** (rows with no source, no alert): newest first, stop at the first posting older than the row's last read. Only postings whose title and place can fit. Then:
   - `searches.py seen <file of links>` says which are new.
   - Write the new ones as `{"companies": [{"name": "Acme", "jobs": [{"id": "Pacme12", "title": "...", "url": "...", "location": "...", "date": "2026-12-01", "found_by": "agent:acme", "search": "12"}]}]}`; the id is new, letters and digits. `track.py add --file <it>`.
   - `searches.py done 12 <how many new>`. A page that could not be read is not done.
4. **Alert mails** come in with the mail check (`../mail/SKILL.md`). Their postings go in the same way.
5. **All other searches**, last, since it also takes up what the steps before added: `collect.py --linkedin "$RUN/linkedin" --out "$RUN/search.json"`. It can take over ten minutes: run it in the background. On a machine whose shell has no network: `../daily-run/cloud.md`.

Its lines to act on: `HELD` (tell the person), `your link stays out` (say why), `no page for <title>` (a better word for that search: searches.md). A search that was not read whole stays due by itself. The `chrome |` lines need nothing here: the screening asks for the texts it still wants.

## Screen

1. `screen.py start "$RUN/screen" --search "$RUN/search.json"`. More in the same call: `--check "<employer>"` for the full check before a first hiring step, `--prepare <id>` for any job of the records the person asks for: a fit that lacks something, one only just added, one a check had left out.
2. Exit 3: something waits, and it says what.
   - **Tasks.** With the Workflow tool, run `$RUN/screen/run.js`, then `screen.py next "$RUN/screen" --journal <its journal>`. Without it, hand each file of `tasks/` to an agent, several side by side: "Do the task in <file>." The file names the model and where its answer goes; an agent that reads the web only for the tasks that say so. Then `screen.py next "$RUN/screen"`.
   - **Texts.** `texts/texts.tsv` lists postings nobody read, `texts/ask.md` says how to read one. About 25 lines to an agent. On the person's computer, what is still missing then goes to a `cenk-jobs:reader` in their Chrome. Then `next`. What nobody could read goes on as unread; after a second run the person is asked.
3. The same again until exit 0. Then everything is in the records and the queue is printed.

Never write an answer yourself so that it goes on: a task nobody can do gets the word `null`. An answer that was refused is asked again once by itself. Broken off: the same `next` later.

What it did not decide:
- "It lacks ...": the ad asks something the record does not show. Listed for the person, prepared only on their word.
- The same offer as an earlier one: `offers.py show <id>`; the person's word goes into `offers.py answer`.
- A question it put on the Questions page.

## One link

"Does this fit me?" First `track.py list --employer "<name>"`: the job may be there. Then write a file as in "Find", 3, with that one posting and `"found_by": "person"`, and screen it. Such a link skips the filters on title and place; only an excluded employer keeps it out. Answer with the grade, the reason and what it lacks: `track.py show <id>`, `track.py brief <id>`.

## End

In the daily run, go on there. Alone: refresh the pages (`../../references/pages.md`), then say how many postings were read and went on, the fits by employer and role with one reason each, and what was not read and why. `../apply/SKILL.md` sends them.

Once a week, or when the fits run dry: searches.md, "Look after them".
