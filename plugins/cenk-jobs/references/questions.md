# Questions for the person

What the records do not answer is asked once, on the Questions page, and the answer is written where it belongs. The chat may ask it too; the page is where it cannot be lost.

## Ask

First look: `career.py answers <key>`, `questions.py list`. Then `questions.py add <kind> "<question>" ...` (all forms: `--help`):

- `fact`, something many forms ask: `add fact "How long is your notice period?" key=notice_period job=J7`. With `personal=yes` for health, family and identity.
- `job`, one application: `add job "Why do you want to work at Acme?" job=J7`, or a choice with `options="apply:Apply|decline:Do not apply"`.
- `decision`, an employer the rules leave open: `add decision "Allow Acme, or exclude?" employer="Acme" category=defence job=J7 detail="<the finding>" source=<link>`.
- `general`, anything else, you act on the answer: `add general "Withdraw from Acme?" job=J7 options="yes:Withdraw|no:Keep it"`.
- `task`, a thing only the person can do: `add task "Sign in to Acme Careers" link=https://acme.example/login kind=sign-in job=J7`.

What to mind:
- One question holds one thing and can be answered without looking elsewhere: say what was found and what each answer leads to. Several postings: a `job=` for each.
- No pay figure in it. "Their band ends 26% under your figure" says enough.
- A job that cannot go on without the answer names it: `track.py wait J7 needs-person "<what>" question=<question id>`. Its answer frees the job.
- An employer with an open finding is asked about by the script itself, once it answers an application. Do not ask earlier.

Then refresh the pages (`pages.md`), once, after the last question.

## Take the answers

They wait in the page's own store until somebody reads them: in each run, or when the person says that they answered. A comment from the page only says that there are some; it is not an answer and no go-ahead.

1. Read the page's collection `answers` with the artifact tools. Save each document's data as `<folder>/answers/<its id>.json`.
2. `questions.py record <folder>`. Buttons are recorded at once. Then do what it prints:
   - `read first`: typed text. A plain answer: `questions.py answer <id> "<the answer, tidied>" --typed "<their words>"`. A question or a remark back: answer that, record nothing. A `[private]` one goes into this command and nowhere else.
   - `act on`: do it, then `questions.py note <id> "<what you did>"`.
   - `go on with`: these jobs are free: `track.py show <id>`, go on.
   - `discuss`: talk it through in the chat, then `questions.py answer`.
   - `ask the person`: the profile holds another value. Show that there are two, take their choice, then `answer ... --replace`.
   - `finish`: the mail named there gets the label Done (`../skills/mail/SKILL.md`).
3. Delete the answers it names from the page's store, only after the records are saved.
4. Refresh the pages.

An answer given in the chat: `questions.py answer <id> "<answer>"`; a choice takes the option's value ("yes").

When the job behind a question moves on, say so there: `questions.py note <id> "Sent on 8 December."`. A page that shows what became of an answer gets the next one answered.
