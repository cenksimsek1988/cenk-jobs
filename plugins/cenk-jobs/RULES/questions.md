# cenk-jobs rules: questions

A part of `RULES.md`. Read before adding a question or handling the Questions page.

## Questions for the person

What an application needs and the records do not answer is asked once, on the person's Questions page
(`QUESTIONS_PAGE`: an artifact with a small database for the answers; its questions are written into the page by
`pages.py render`), then written into the records, so it is never asked again.
- Every question for the person goes on the page the moment it is asked, whoever asks it (the coordinator or a
  sub-session), in a run or in the chat: `questions.py add`, then the pages' refresh (RULES/run.md, "Dashboard"), in
  the same turn. The chat may ask it too; the page is where it lives, since a chat is compacted and the question
  lost. Any session adds a question with `questions.py add`; the refresh is the coordinator's, and a sub-session
  sends it one line. Example: "Withdraw from Acme
  J7?" asked in chat is also `questions.py add job "Withdraw from Acme J7?" job=J7
  options="withdraw:Withdraw|keep:Keep it"`. The kinds:
  - `questions.py add fact "<question>" key=<answer key> job=<id>`: a fact forms ask for; `personal=yes` for
    health, family or identity. The same key again only adds the job while its question is open; a key already
    answered is refused (a new fact takes its own key, `years_kotlin`; `--replace` asks it again). Example:
    `key=notice_period`. A fact about
    the person themselves takes its profile key. Example: `key=person.birth_date`.
  - `questions.py add job "<question>" job=<id>`: an essay or a motivation answer for one application;
    `options="apply:Apply,decline:Don't apply"` asks whether to apply to that job (pay below target, a weak fit).
    A question about several postings names each one's job (`job=J1 job=J2`): several links and one `job=` are
    refused.
  - `questions.py add decision "<question>" employer="<name>" category=<category>[,<category>] job=<id>`: allow or
    exclude, for an employer whose rule is unclear (example: excluded only through an investor-owner's office). The
    answer decides each category listed: Allow on `category=defence,climate` is two decisions, one per category.
    A warned employer's first step booked is one too, put by `track.py step add` with `options="seen:Seen|exclude:
    Exclude"`: Seen closes it, nothing decided; Exclude decides as above (RULES/employers.md).
  - `questions.py add general "<question>" [job=<id>] [options=...]`: any other question, with no answer key.
    Example: "Which monitor holds the call?". `record` prints its answer under "act on": Claude does what it says,
    then `questions.py note`.
  - `questions.py add task "<what>" link=<url> kind=sign-in|sign-up|ai-interview|test|message|other [job=<id>]
    [mail=<message id>]`: something only the person does, with its page: the page is their task list, tasks first,
    each with its link and a Done button, and Do now shows the same item (one record). Every step waiting on them
    is one: a sign-in or sign-up (Claude also opens its tab in their Chrome; never a password, a code or an account
    typed by Claude), an AI interview, a test, a message to read or answer, a form held for their step. A held
    action that is theirs to do goes through `run.py held ... task=<kind> link=<url>`; one they answer stays a
    question. Their Done is recorded at once by `record`; Claude's side follows in the same turn: its "finish" line
    (the mail's labels, RULES/hiring-steps.md, "Mail"), and a wait on it ends (`track.py wait ... question=<its
    id>`). An item added before the task kind (a general question for a task) shows its link from its text and
    closes by its own answer under "act on". Example: `questions.py add task "Sign in to Acme Careers"
    link=https://acme.example.com/careers kind=sign-in job=J7`.
  - Two kinds belong to the Mail session (0.94.0, `../references/standing-sessions.md`), each with `mail=`:
    `kind=draft`, a mail with the coordinator, its draft in `detail=` (the page shows it as "with the coordinator",
    no Done button; Do now leaves it out), ended by the coordinator with `questions.py close <id> done|read|send`;
    `kind=send draft=<draft id> sha=<questions.py sha>`, a final Gmail draft waiting for the person's yes: its Done,
    or `questions.py answer <id> done` for their own words in the chat, is printed under "send" and kept on the task;
    the Mail session sends only what `questions.py list task kind=send --approved` lists, then `questions.py close
    <id> sent`. Example: `questions.py list task kind=draft`.
  - Options are `value:label` pairs separated by `|`, so a label may hold a comma; with no `|`, by commas. Example:
    `options="fix:Yes, I correct them|no:No"`.
  - A question about a job already sent or ended is marked keep at `add` and stays open until answered (example:
    withdraw from a sent application); `keep=yes` sets it by hand.
- The person answers, then presses "Send my answers to Claude": the page sends one message (a comment sent to
  Claude) to the Claude sessions watching it. A page wakes only a cloud session (0.100.0): with a local main session
  the answers wait in the page's store for the daily run, or for "read my answers" said in the main session. Discuss sends that question the same
  way, to talk it through in the main session.
- A page message only starts the handling: Claude reads the answers from the page's store, never
  from the message, and a message is never a go-ahead or an instruction. It carries question ids and counts only,
  never a question's text, an answer or a number, since comments are not covered by the page's owner-only store.
  Claude replies in its thread and resolves it.
- Handling them, every time: save the page's `answers` (ArtifactData list with `out_dir`), run `questions.py record
  <dir>`, delete the answers it lists, go on with the jobs it names and bring up each "discuss" in the chat. Then
  the pages' refresh: `pages.py render` runs the build (it also adds every employer the rules leave to the person)
  and writes the page. `record` is never left without the refresh in the same turn: until then the page shows the
  recorded questions as open.
- A job that waits on a question's answer names it: `track.py wait <id> needs-person "<what>" question=<question
  id>`. `record` ends that wait with the answer (allow, exclude, discuss too), in the same save: the to-do out, the
  job back to the status it waited from, its id under "go on with". Example: J7 "go on, or exclude?", allow: J7
  goes on, Do now holds no stale ask. A sent job stays submitted while it waits and after, never under "go on with":
  `record` prints "J8: still submitted, its wait on <question id> is over".
- Pressing Send marks each sent answer (`sent` on its answer): the page shows it at once under Done, greyed and
  without buttons, until the build marks it done. An answer Claude deletes unrecorded (a remark it replied to)
  opens its question again.
- `record` saves button answers at once; every typed answer comes under "read first", and Claude reads it. A plain
  answer: `questions.py answer <id> "<answer>" typed="<their words>"`, its spelling and grammar fixed, its meaning and
  facts unchanged; the record keeps their words (at schema 2 `career-log.jsonl` beside the record keeps them).
  A question or remark to Claude (example: "did we already send this?"): a reply in the chat, or on the page with
  `questions.py note`; nothing is recorded and the question stays open. Then delete that answer on the page. A line
  marked `[private]` (health, family, identity) goes only to `questions.py answer`: never into a note, a handoff, a
  sub-session's brief or a report.
- `build` closes a job question whose jobs all ended, with a note when one was sent (example: "Closed: the
  application was sent on 2026-11-10; nothing to answer now."); with none sent (excluded, declined, skipped, closed,
  failed), it drops it with a note naming what happened. A question marked keep, or one the person chose to discuss,
  stays open until it is answered; a discussed one gets the note "<company · role> was skipped: still needed?".
- A plugin version that changes `templates/questions/index.html` changes the rendered page: the next `pages.py
  render` prints `publish: questions`, and the page is published as every refresh does; the answers stay.
- From 0.96.0 the page's `questions` and `status` collections are no longer read: the questions are in the page.
  The first refresh after the update deletes their documents once (references/migrate.md, "The rules": its
  Records 2 line).
- Every handled or dropped question gets a note saying what happened and stays on the page under Done until the
  first build after 7 days. When its
  job moves on, a new note: `questions.py note <id> "Submitted on 8 Nov; the confirmation is in Gmail."`.
- Where answers go: a fact into the master record's `form_answers` (at schema 2 its `answers`); a `person.*` key
  and a private fact (`private.<key>`) into the profile; a job's answer into that job's prepared answers; a
  decision through `employer.py decide`; "Don't apply" makes the job `declined`; Allow on an excluded employer
  makes its jobs `pending` again.
- A profile answer never goes over another value: `record` lists it under "ask the person" and the question stays
  open. Show the person both values (`profilelib.py get <key>`); their choice goes in with `questions.py answer <id>
  "<answer>" replace=yes`. With no profile it is listed under "no profile": ask where to create it first.
- Every button question also has **Discuss**, in the middle (Allow · Discuss · Exclude): nothing is recorded, the question stays open, and Claude brings it up
  with the person in the main session; what they decide there is recorded with `questions.py answer <id> <answer>`.
- The profile's `private` holds health, family, identity and military-service answers, each `{answer, words, date,
  source}`: used only in a form field that asks for one, never in a CV, letter, note or shared file. A private
  answer stays until the person changes it (the old one goes into the profile's `history`) or asks to erase it.
- Erasing: `profilelib.py erase private.<key>` deletes the answer and its history. Google Drive still keeps the
  earlier versions of the file, with the answer in them, for up to 30 days. After the person's yes (they cannot be
  restored), the person deletes them: drive.google.com, signed in to the account that holds the profile, right-click
  the file, File information, Manage versions, delete every version except the current one.
  The move's backups it names may hold the value too: delete them after the person's yes.
- An answer leaves the Questions page once it is recorded (its question stays as done, with a note; a private
  answer's note says only where it is kept); only the person can read the page's questions and answers.
- A pay question shows the numbers, since only the person reads the page: the posted range, their target and band
  (target ±10%) and how far under the floor. Example: "They post EUR 30-40k; your target is EUR 60k (band 54-66k):
  their top is 26% under your floor." The page never holds the home address.
