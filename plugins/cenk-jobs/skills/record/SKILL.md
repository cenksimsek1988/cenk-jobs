---
name: record
description: "Record what happened to a job application, or say where one stands: a new link, sent, a receipt, an interview or test date, a rejection, a closed post, a withdrawal, a fact about the person. Use for 'add this job', 'they rejected me', 'I got an interview at Acme', 'where do I stand with Acme?', 'ret geldi', 'bu ilanı ekle', 'mi hanno rifiutato'. Sends nothing."
---

# Record

Read `../../RULES.md` first.

## Which job

`track.py list --employer "<name>"` gives the ids, the ended jobs among them; `track.py show <id>` says where one stands. Two that fit: ask which, by role. None, and it is no new link: say so.

## What happened

| Happened | Command |
|---|---|
| They sent an application themselves | `track.py sent J7 cv="Backend" letter=none "sent on their site"`; ask which CV if they did not say |
| A receipt ("we received your application") | `track.py received J7 <day> mail=<message id>` |
| A call, interview, test or task with a day | `track.py step J7 add name="Technical interview" date=2026-12-04 time=15:00 link=<link> mail=<message id>`; a deadline is `due=<day>` |
| They ask for times, or propose one nobody confirmed | the same with `proposed=yes`, and no date when there is none |
| The day is fixed or moved | `track.py step J7 set 2 date=<day> time=<hour> proposed=no` |
| The person answered on a booking page, a form or a portal | `track.py step J7 answered 2 link` |
| A step was held, or fell through | `track.py step J7 done 2 <day>`, `cancel 2`, `not-held 2` |
| "You passed", with no next step named | `track.py step J7 set 2 result=passed` |
| The employer said no | `track.py outcome J7 rejected <day> reason="<theirs, short>" mail=<message id>` |
| The post was filled, closed or put on hold | `track.py outcome J7 closed <day>` |
| The person withdrew | `track.py outcome J7 declined <day> why=pay` (or `ethics`, `relocation`, `other`) |
| Over before it was sent | `track.py end J7 posting-closed`, `person-declined`, or another reason of `end --help` |
| They signed in to a site | `track.py signed-in "<site>"` |
| It is another role than the ad's | `track.py role J7 "<the real title>"` |

- The day is the mail's or the event's, not today. "Next Tuesday" is worked out and said back.
- "The position has been filled" is closed, not rejected: nobody judged the person. The script refuses the mix-up.
- Never make up a date, a reason or a result.
- Several at once: a file with one command a line, without `track.py`, then `track.py batch <file>`. Each line is read like a shell line; one that cannot be is named and left out.

## A new link

1. `track.py list --employer "<name>"`: the same role may be there already. The command below does not notice it.
2. `employer.py check "<name>"`. Excluded: say so with the finding, and add nothing.
3. `track.py add <new id> "<employer>" "<title>" <link> found_by=person`. The id is yours to make: letters and digits, new, like `Lacme1`.

"Does it fit me?" is `../search/SKILL.md`, "One link".

## After it

- A first step: the script asks for the employer's full check (`../../references/employers.md`). Offer to prepare: `../prepare/SKILL.md`.
- A step with a day belongs in the calendar: `../mail/SKILL.md`, "Calendar".
- What the person says about themselves on the way is kept too (`RULES.md`, "What the person tells you").
- Refresh the pages once: `../../references/pages.md`.
- Then one sentence: "Acme, Backend Engineer: rejected on 12 December, after the technical interview. Nothing else is open there."

"Where do I stand?": `track.py list steps` (steps to come), `waiting` (on the person), `stale` (long silent), `--count` (all of it in numbers).
