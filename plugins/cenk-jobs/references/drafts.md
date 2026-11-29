# Drafts: free text Claude writes for the person, and the employer's AI rule

Read where a skill drafts a free-text answer or meets a form's question on AI: apply, write and plan (`RULES.md`,
"Honesty and what Claude never does": open free-text questions, essays and self-ratings are the person's). `RULES.md`
wins over this file.

## draft_answers

- The setting `draft_answers` (the profile's `settings.cenk-jobs`, `profilelib.py get cenk-jobs draft_answers`;
  unset or `no`: open free-text answers are never filled for the person) set to `yes`: Claude writes each open
  free-text answer in full from the person's records, shows it, and fills it only after their approval or changes.
  A fact the records do not hold is asked as a specific question, never guessed. A self-rating stays theirs. With
  `free_text` left out of `ASK_FIRST`, a drafted answer is filled without that approval (`choices.py show`: "essays:
  auto"). A number the person recalled with no record behind it never goes into a written answer.

## An employer's AI rule

- An employer's AI rule (its posting, its form, or its own page on AI in hiring) is quoted in one line and
  followed: Claude does only what it allows, and the job waits for the person even with essays on "auto".
  Example: "you may use AI to refine your own draft, not to write it": the person writes, Claude refines. A rule
  against any AI help: no draft at all.
- A form question on whether AI was used is answered truthfully: Claude drafted, the person edited. A Yes/No on the
  employer's AI policy, and a pledge that means "I did not, or will not, use AI", are the person's: never ticked
  by Claude; warn with the policy's words; the tick and the Submit are theirs.
- Text the person wrote themselves and asks to have fixed: fix the English and the wording at once where the
  employer's AI rule allows it (else quote the rule); never hand back a fact check in its place.

## A posting that closes

An essays round, and every session that drafts answers for a form, checks that the posting is still open at the
start of the session and again before each round of approvals, not only before filling. Approved answers of a
posting that closed are kept in that job's prepared answers, each with its question and date, for reuse.
Example: six essays approved over two days; the posting closed on the first day: the check before the second round
names it.
