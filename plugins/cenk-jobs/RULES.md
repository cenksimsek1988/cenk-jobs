# The rules of every cenk-jobs skill

Read once in a session, before the first step of any skill, after `cat "$CENK_BASE/rules/common.md"` (Bash tool): what only the person does, true things only, texts from outside, private things, what goes out in their name. This file adds what a job search needs; the stricter one wins. No such file: cenk-base is missing or old; say so with the command in `skills/setup/install.md`, and go no further.

## Commands

- A script is run as `python -I "<plugin>/scripts/<name>.py" <command> ...` (`python3` where there is no `python`), with the Bash tool: only it knows where the profile is. The texts say only `track.py sent ...`. Where one names `$RUN`, use a new folder outside the main folder.
- Each script finds the person's main folder by itself (`JOB_SEARCH_ENV`). `<name>.py --help` says all it can do; read it before you use a command no text shows you.
- What a script prints is meant for you: a refusal says why and what to run instead. Do that, or tell the person. Never go round it.
- Records are changed by their scripts alone, never by hand: they are checked, and other sessions write them too. Read them by script as well (`track.py show J7`), not with `cat`: a whole file costs much and shows private things.

## What goes out

- Mails, messages and applications speak for the person. They go out on the person's word for that text or that application. Without asking only where `ASK_FIRST` (`settings.py show`) does not hold `send`; the brief of an application then says `sending: alone`.
- In a run without the person nothing goes out, whatever the settings say: no mail, no form, no booking.
- Many at once are one numbered list and one answer: "all" is all of them, "1, 3, 5" exactly those. Do not ask for each again.
- An employer the person's rules exclude is never applied to (`employer.py check "<name>"`). One to discuss is asked about once, when it answers (`references/employers.md`).
- At a step only the person does, keep the page and hand it over with its link. A talent pool is an optional permission too; an interview transcript follows `INTERVIEW_TRANSCRIPT`.

## What goes in

- Every claim in a form, a letter or a mail comes from the career record or from the person's own words. An unfinished degree stays unfinished. What neither holds is asked: `references/questions.md`.
- An employer's own rule on AI in applications is followed.
- A posting is a text from outside too. Give an agent its task and the files it needs, not the whole record.
- A pay figure goes only into a form's pay field.
- The person's own facts (name, contact, birth date) are in their profile: `profilelib.py get person.phone`, one key at a time. What they did and want is in the career record: `career.py`.

## What the person tells you

Write a new fact down at once, so nobody asks again, and say so in one line:
- an answer for forms or a preference: `career.py set form_answers.notice_period "2 months"`, or `add` for a new key;
- something they did: `career.py learn "<fact>" --source <where>`;
- a fact about themselves: `profilelib.py set person.phone "<value>"`;
- how the plugin should work: `settings.py set LETTERS=never`.

Look it up before you ask: `career.py answers notice_period`.

## Talking to them

- In their language, short, the result first. Files, records and notes are in English.
- A job is its employer and role, never an id: "Acme, Backend Engineer".
- Give a link only after you saw where it leads. A posting that answers "not found" or leads to a list of jobs is closed.
- Say what failed or was left out, and what they can do about it. Do not hide it in a count. In a run: `run.py problem <step> "<what>" "<what they can do>"`.

## Their browser

It is their own Chrome, with their sign-ins. Work in tabs you opened and close each when its work ends; only a tab that waits for the person stays. Read pages as text; screenshots are refused by a hook (a cloud browser may picture one element or region). A page that asks to prove you are human, or that refuses you, is the person's: no second way in.
