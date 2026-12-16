---
name: write
description: "Write one free text for an application with the person: the company and role, their matching background and gaps, then a draft in their voice, revised together. Use for 'write this essay with me', 'help me answer this question', 'let's write my motivation text', 'birlikte yazalım'. Fills no form."
---

# Write: one free text, with the person

Read `../../RULES.md` first, then `../../references/drafts.md`: the rules on drafts and AI that this skill
follows. One text per run: an essay or a motivation answer on a form, or a letter the person writes themselves. It
runs in its own session, on the main session's model (/cenk-jobs:coordinate, "Essays round"). It fills no form and
sends nothing: the apply session fills the approved text, by `ASK_FIRST`.
The person asked for this draft, so it is written whatever `draft_answers` says; that setting decides only drafts
nobody asked for.

## Steps

1. The job and the question: `track.py show <id> --full`, the question's exact words and its limit. Example: "Acme,
   Backend Engineer: 'Why Acme?' (at most 1,000 characters)". The posting still open (`fetch_jd.py <id> --force`:
   the job's id, never a link; `--force` reads the live page where its folder keeps a copy); closed (`<id> CLOSED:
   ...`, the kept copy untouched): say so and stop.
2. The employer's AI rule, in one line, before anything else: read the posting, the form and the employer's own page
   on AI in hiring (its careers site), and quote what they allow, or "none found". Claude does only that
   (`../../references/drafts.md`, "An employer's AI rule").
   Example: "Acme's AI page says 'you may use AI to refine your own draft, not to write it': you write the first
   draft, I refine it." The form's Yes/No on the AI policy stays the person's.
3. The company and the role in at most 6 lines: what it makes, its size, remote work and culture, the role's work,
   the hiring steps. Sources: the posting, the employer's records (`employer.py check "<name>"`) and at most 3 web
   pages, each line with its source. Employee reviews only after the person's yes, looked up once
   (`../../RULES/employers.md`, "Employee reviews").
4. The person's related background: `career_view.py letter --out <file>` (a file in the session's scratchpad),
   read once. From it: matching skills, experience, education and side activities, one line each in the posting's
   words; then the gaps against its must-haves, plainly. Example: "Gap: no Kubernetes in production (a must-have);
   Docker Compose at Acme".
5. "Why this role for you?", asked after steps 3 and 4: the person's own reasons are the strongest part of the text,
   and at first they may not know the company.
6. A question that asks for examples (example: "something digital you made"): what it looks for, in the posting's
   words; a fit rating for each item the person names (strong, fair, weak); leave out political, illegal and
   childhood items, and ones they only took part in.
7. A starting draft in their voice: calm and experienced, no essay words, no praise of the employer's product,
   within the limit. A gap goes mid-paragraph, never last; the text ends on a strength. Example: "I led two
   migrations like yours", not "I am passionate about your innovative platform". A person who writes it themselves,
   or whose employer's AI rule allows only refining (step 2), gets this feedback on their text instead of a draft.
8. Revise with them: after the first full draft, only the changed sentences. Their wording wins; in text they wrote,
   fix only English and grammar. Before each round of approvals, check again that the posting is open.

## Facts

- Every fact comes from that file (the letter part: what a letter may use, no claim marked pending) or from what
  the person says in this session. A claim no source supports stays out. Example: "they don't track online hours"
  becomes "fully remote since the start" when only that is sourced.
- A number the person recalls with no record behind it never goes into the text (`../../references/drafts.md`,
  "draft_answers").
- Never read the interview study notes here (RULES.md).
- A new fact about the person goes into the profile at once (`profilelib.py set`, RULES.md "Keep learning about the
  person"); any other new fact is a `fact` line in the hand-off, for the master record.

## End

- An approved answer: its text alone in `handoffs/<short name>.answer.md` (UTF-8); a `note` line of the hand-off
  names the job, the question and that file. The coordinator records it with `questions.py answer <question id>
  --file <that file>` (after `questions.py add job "<question>" job=<id>` when the Questions page never asked it).
- An approved letter: its body in `LETTER_BODIES_DIR` as `<job id>.txt` (paragraphs split by a blank line, from the
  greeting to the sign-off line); its PDF is built on the day it is sent (`make_letter_pdf.py`).
- Then the hand-off, by `../../references/handoff.md` (checked: `records.py apply <file> --check`), and say what
  was done: the text approved or still open, and where it is. Then its Problems (RULES.md). Example: "posting: Acme's
  page did not load; the draft uses its saved text; check the question's words on the form."
