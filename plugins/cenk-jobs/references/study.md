# Study and after a step

Read by a study session and an after-a-step session (/cenk-jobs:prepare), and by a practice session
(/cenk-jobs:practice) for the study notes.

One topic a session: at each pause the hand-off, and the next topic starts in a fresh session. Example: "Kafka
consumer groups" ends with its hand-off; "heaps" opens a new session.

## Study notes

`INTERVIEW_LESSONS_DIR` (default `career-records/interview-lessons`) holds `technical.md` (technical questions and
concepts), `screening.md` (recruiter and HR questions: motivation, pay, notice, gaps) and `roadmap.md` (what to
study next, in order). Lines are facts with date and step. Example: `- 2026-11-19 Acme technical: Kafka consumer
groups, answered weakly -> study rebalancing`.
- A study session and an after-a-step session read the three files first; a weak point seen before is taught
  first. A missing file is empty.
- Their hand-off holds one `weak` line per weak answer (`handoff.md`), with its file's word: technical,
  behavioural (`screening.md`) or roadmap.
  Example: `weak technical "2026-11-19 Acme technical: Kafka consumer groups, answered weakly -> study rebalancing"`.
- The coordinator's `records.py apply` writes the lines in. The notes are for study only (RULES.md, "Honesty and
  what Claude never does").

## Studying with the person

0. **The time first**: check the step's date and time against now, and name the next step and when, so two steps
   on one day are never mixed up. Example: "Now 09:40. Next: Acme technical interview, today 14:00; then Beta
   screening call, today 16:30."
1. **Brief first**, in short sections for a phone: the company (what it sells, size, owners, recent news, with
   sources), the role, the tech stack (one plain line per term), and their strong and weak points for the role, each
   with its evidence. If the research finds something the employer rules exclude, say so.
2. **Offer to teach the weak points**, one at a time: what it is, what this employer means by it, the closest thing
   the person really did, an honest way to talk about it, one check question.
3. **Then practise**: one likely question at a time; the person answers in their own words; short, honest
   feedback. Sharpen their answers, never script them. Offer the mock interview the day before the step.

## After a step

Read the study notes first ("Study notes"). The person's account of it goes into the step's `feedback.md`, as fact
lines; each question they answered weakly is a `weak` line of the hand-off.
