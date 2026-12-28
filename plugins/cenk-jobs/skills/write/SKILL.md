---
name: write
description: "Write one free text of an application with the person: an essay, a motivation answer, a cover letter, revised together in their voice. Use for 'write this essay with me', 'help me answer this question', 'let's write my motivation text', 'birlikte yazalım', 'aiutami a scrivere'. Fills no form and sends nothing."
---

# Write one text with the person

Read `../../RULES.md` first. One text at a time.

## Before writing

1. **The question.** `track.py show <id>`; the question's exact words and its limit. Is the ad still open? `read_text.py get <id> --force` reads its page again; `CLOSED` ends the work here.
2. **May AI help?** Look in the ad, the form and the employer's careers page, and quote the rule in one line, or say "none found". Do only what it allows. "Use AI to refine, not to write": the person writes, you comment. No AI at all: no draft and no edits. A box that says how AI was used is the person's.
3. **The employer and the role**, six lines at most: product, size, way of working, the work of this role, each with its source. `employer.py check "<name>"` says what the records hold.
4. **The person's side.** `career.py find "<the question's and the ad's main words>"`, and `career.py stories --topic <topics>` for the story cards. From these: what matches, one line each, and what is missing, plainly: "Missing: Kubernetes in production. Closest: Docker Compose at Acme."
5. **Their reason.** Ask why they want this one, once they have seen points 3 and 4. It is the part of the text nobody else can supply.

A question for examples ("something you built"): rate each candidate strong, fair or weak against what the question looks for, and choose together.

## Writing

- One concrete experience beats three claims. Situation, what they did, what came of it.
- Their voice: calm, plain, first person. No praise of the product, no "passionate", nothing an ad would say.
- A gap is named in the middle; the end stands on a strength.
- Every fact is in the record or was said here by the person. A number they remember but nothing supports stays out. Nothing the record marks as pending or never to be claimed, no pay figure, no repository or internal name.
- The interview lessons are no source.
- Text they wrote: correct language and grammar, keep their wording.
- After the first draft show only what changed.

## At the end

- An approved answer to a form's question: `questions.py add job "<question>" job=<id>` unless it is on the page already (`questions.py list`), then `questions.py answer <question id> --file <text file>`. The form gets it from there.
- An approved letter: into `apply/bodies/<id>.txt`, paragraphs with an empty line between them, from the greeting to the closing, no name under it. `documents.py letter <id> --body apply/bodies/<id>.txt --variant "<CV version>"` prints the PDF and its path; note it with `track.py set <id> <its status> letter=<path>`.
- A new fact they told: `career.py learn "<fact>" --source write-<employer>`; a whole experience is worth a story card (`../../templates/story.example.md`), saved after their yes.

Say what is approved, what is still open, and where the text is.
