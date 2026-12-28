---
name: plan
description: "Decide with the person what to apply to next: the prepared fits in order, with grade, CV, letter and what each waits on. Use for 'what should I apply to today?', 'plan my applications', 'which CV for this job?', 'pianifica le candidature', 'başvurularımı planla'. Sends nothing."
---

# Plan the applications

Read `../../RULES.md` first. This skill puts the applications in order; `../apply/SKILL.md` sends them.

1. `track.py regrade --apply` grades the waiting fits under today's settings and ends those that are none any more. After a setting was made wider, `track.py reopen` lists the fits it had cut; `--apply` brings them back.
2. `track.py queue` prints the fits in the order to send them. The number in front is the group: 1 needs nothing from the person, 2 a sign-in first, 3 something else of theirs. In each, the best grade first.
3. Go through the `held:` lines. "It lacks ...": the ad asks something the record does not show. The person may want it all the same: `screen.py start <empty folder> --prepare <id>`, then what it prints. "Not prepared yet": the next run does it.
4. Put a deadline first, the person's own or the ad's.
5. Which CV: the queue names the version. To compare, `career.py cvs` lists them with what each is for.
6. All fitting roles at one employer go out together. A process that is running there is no reason to wait; say that it runs.
7. Show the list as `../apply/SKILL.md` does: numbered, in three groups, with one reason for each fit and what is missing. Then ask what to do with it.
8. Their choice is the batch: `track.py set <id> to-apply "chosen"` for each, or `track.py queue --plan` for all that are ready. One they do not want: `track.py end <id> person-declined`.

What only the person can do, and will take a while, is a task on their Questions page: `questions.py add task "<what>" link=<page> kind=sign-up job=<id>`.
