# Talent marketplaces: site notes

Read by the search session for a posting from a talent marketplace (Toptal, Lemon.io, Arc, Turing, Andela and the
like), by the plan session for its row, and by a session that applies to one.

- Draft: no draft known; each marketplace has its own sign-up and vetting.
- A marketplace's posting on a job board advertises its talent pool, not one role: its title and must-haves are the
  pool's (example: "Senior Golang Engineer"), and the role the person gets comes from the vetting.
- When the vetting names the role, record it on the row: `track.py role <id> "<the role>"` (the title becomes the
  role; the posting's title and stored fit move into the row's history; the status stays). Example: `track.py role
  P1a2b3c4d "Backend developer, Java + Kafka"`.
- Until then `track.py regrade` holds the row when the person is working on it (an open to-do, a hiring step): it is
  never skipped by the pool's must-haves; the plan skill asks the person about it.
- Two postings of one marketplace are often one process: the vetting runs through the row sent first. Record its
  steps on that row (`track.py step`); a second row needs no second sign-up.
- A sign-up's top-skills field: its "Add" button stays disabled when the browser tool types the skill. The skills
  are the person's step: `track.py wait <id> needs-person "add your top skills on <site>"`. Example: "Java" typed,
  "Add" stays grey. A row already sent stays submitted; the wait ends with its last plain to-do (`track.py
  todo <id> done <n>`).
- micro1: an application has a "Your details" step (resume, profile rate) before the screening questions. Its
  hourly-rate field comes prefilled, so typing appends: select all, type the rate, read the value back. Example: a
  prefilled `40` and a typed `55` read back as `4055`.
- Askable: the role form is public and needs no account: read the form before recording `account-needed`. Its
  public role page shows "Log in" even when signed in: `my.askable.com/login` tells, by redirecting to
  `/opportunities` when signed in.
- Askable's form: name, email, phone and one required consent; then one question a screen; then country, GitHub,
  profile URL, CV and an AI-training box, an optional consent that stays off (`../filling.md`). No letter field;
  the confirmation comes by email.
