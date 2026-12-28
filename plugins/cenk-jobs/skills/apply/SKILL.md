---
name: apply
description: "Fill and send job applications in the person's own browser, from their records, with the right CV and letter. Use for 'apply to these jobs', 'send the applications', 'candidati per me', 'başvuru yap'. Stops where only the person can act: a signature, terms, a password, a code, a human check."
---

# Apply

Read `../../RULES.md` first. You run the batch; an agent, `cenk-jobs:applier`, fills each form by [form-filling.md](form-filling.md). It writes no record: you record what it returns.

## 1. The list

1. `track.py regrade --apply`: a fit that is none under today's settings leaves the queue.
2. `track.py queue`: `<group> | <id> | <grade> | <sign-in> | <CV> | <letter> | <waits> | <employer> | <title>`. Group 1 needs nothing from the person, 2 a sign-in, 3 something else of theirs. A `held:` line is not sent; it says why.
3. Show it as one numbered list in those three groups: employer, role, grade, CV, letter, and what each waits on. Under it, whole, each text that starts with `draft:` in `track.py brief <id>`: nobody approved it yet.
4. May it be sent?
   - `ASK_FIRST` holds `send` (`settings.py show`): the person answers once for the whole list. "All" means every number, "1, 3, 5" exactly those. Nothing is sent before the answer.
   - It does not: start with group 1 and report after. With `free_text` in it, a form with an unapproved draft still waits.
   - Nobody is there (a scheduled run): the list is the result. Send nothing.
5. An approved or changed draft: `questions.py add job "<the form's question, copied>" job=<id>`, then `questions.py answer <question id> --file <the text>`. It takes the draft's place in the brief.

An employer's rule on AI (in its ad, form or careers page) is followed. Where it allows no AI text, the person writes it themselves.

## 2. Before a form opens

- The posting must be open and lead to the employer's own form or the board's own apply form. Closed: `track.py end <id> posting-closed`.
- A letter prepared on an earlier day carries that day's date: print it again with `documents.py letter <id> --body apply/bodies/<id>.txt --variant "<CV version>"`.
- `track.py brief <id> ... --out <a temporary folder>` writes a file a job. It holds the person's contact and pay figure: never show or quote it, and delete the folder at the end.
- `no brief: ...` means the job is not sent. An excluded employer stays out. For the same offer as an earlier job: `offers.py show <id>`, ask the person, `offers.py answer`.
- Sign-ins: ask for all of group 2 in one message. The person signs in in their own Chrome; then `track.py signed-in "<site>"`.

## 3. The appliers

1. `tabs_context_mcp` with `createIfEmpty` once, and keep one blank tab: a tab group ends with its last tab, and an applier must not make a new one.
2. Start an applier a form, at most two at a time and never two on one site. Tell it: the brief's path, the full paths of the CV (`career.py cvs`) and the letter, the site's note in `../../references/sites/` if there is one, and, where the brief says `sending: ask first`, "the person said yes to <id>" only when they did.
3. Record each return before the next start:

| It returned | Do |
|---|---|
| sent | `track.py sent <id> cv="<version>" letter=<file or none> "sent on <site>"`, then `read_text.py get <id>`: the ad is needed for the interview |
| closed | `track.py end <id> posting-closed` |
| applied before | `track.py end <id> repost <the earlier job>`; ask when you cannot tell which |
| letter | write it from `career.py part letter`, by `../../prompts/letter-rules.md`, into `apply/bodies/<id>.txt`; print it; with `free_text` in `ASK_FIRST` the person reads it first |
| a birth date, an address or a referee | only when `profilelib.py get cenk-jobs form_facts` names it: type it yourself in the held tab, from `profilelib.py get <key>`; else it is the person's |
| pay band | more than 10% under the brief's figure: `track.py end <id> pay-band "<the band>"` |
| a question nobody answered | `questions.py add fact "<question>" key=<name> job=<id>`; one only this form asks: `add job` |
| the person's step | `track.py wait <id> needs-person "<the step>" link=<the form>`; `needs-captcha` for a human check; `account-needed` with `login="<site>"` for an account |

A Submit that was refused, or whose result is not clear, is never pressed again before you looked for the confirmation, on the page and in the mail.

## 4. The last group

Forms that are filled up to the person's step. Give them together, at the end, one line each: the employer, the step, the tab's title, what Submit will send. The person signs, agrees, declares or passes the check, and presses Submit; you record it. Example: "Acme, Backend Engineer: tick the declaration, then Submit. Tab `>>> Jane: Acme, declaration <<<`."

A tab that is gone is found by its record: look for the employer's confirmation in the mail first, then fill the form again.

## Other ways to apply

- By email: a draft to the address the ad names, the role and its reference in the subject, CV and letter attached. It goes out like any mail (`../mail/SKILL.md`).
- A board that asks for a paid plan: apply on the employer's own page, or `track.py end <id> paid-plan`. Never start a plan or a trial.
- An employer that limits applications: `employer.py limit "<employer>" 3 60`; the queue then holds the rest.
- No access to the person's Chrome: with a browser of your own, fill the forms yourself by form-filling.md. A site that refuses it goes on the computer's list: `../../cloud/for_pc.py add apply "<employer, role>" job=<id>`, with `go=<today>` only when the person said to send it.

## End

Close every tab but the held ones. `run.py log apply ok "<n> sent"`, render the pages (`../../references/pages.md`), and report by employer and role: sent, waiting and on what, failed and why.
