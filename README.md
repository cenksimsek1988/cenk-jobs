# cenk-jobs

A [Claude Code](https://code.claude.com/docs) plugin that runs one person's job search. It finds postings, leaves out what does not fit, prepares applications, fills forms in the person's own Chrome, keeps the records, and helps to prepare interviews. The person decides.

I built it for my own job search. It serves one person and has no server: the records are plain files in their folder.

## How it works

```mermaid
flowchart LR
    S[Saved searches<br>boards, feeds, LinkedIn, mail] --> F{Free filters<br>place, title, seen before}
    F -->|clear no| X[Left out, with the reason]
    F --> C{Cheap check}
    C -->|clear no| X
    C --> T{Fit check<br>the ad against the record}
    T -->|a hard gap| X
    T --> E{Employer check<br>your rules}
    E -->|excluded| X
    E --> P[Prepared<br>form answers, letter, review]
    P --> Q[["The list: the person says yes"]]
    Q --> A[Form filled in their Chrome]
    A --> R[(Records)]
    M[Mail and calendar] --> R
    R --> D[Dashboard and Questions page]
    R --> I[Interview preparation]
```

Three ideas carry it:

- **Models read, scripts decide.** A model names the gaps between an ad and the career record, in the ad's own words. Python turns the gaps into a grade, by a rule that can be read and tested.
- **The cheapest filter first.** Plain rules drop most postings before a model reads any.
- **Facts or nothing.** Letters and answers come from one career record. What it does not say is asked, once.

## Skills

| Skill | Say, for example |
|---|---|
| `setup` | `/cenk-jobs:setup`, once |
| `daily-run` | "run my job search" |
| `search` | "find me jobs" |
| `plan` | "what should I apply to today?" |
| `apply` | "send 1, 3 and 5" |
| `mail` | "any news from employers?" |
| `record` | "Acme rejected me", "where do I stand with Acme?" |
| `prepare` | "prepare my interview", "quiz me", "open my cheat sheet" |
| `write` | "help me answer this question" |

It answers in your language.

## What you need

- Claude Code on a paid Claude plan.
- Python 3.11 or newer.
- Google Chrome with the Claude in Chrome extension.
- Gmail and Google Calendar, connected in Claude's settings.
- The plugin [cenk-base](https://github.com/cenksimsek1988/cenk-base), which keeps your profile and is installed along with this one.

The scripts need Python's standard library only. Optional: `pypdf` to read old CVs, and a small local model that compares titles by meaning.

## Install

In Claude Code:

```
/plugin marketplace add https://github.com/cenksimsek1988/claude-plugins.git
/plugin install cenk-jobs@cenk
```

To work on a clone instead, add the same marketplace (it holds cenk-base), then the clone's folder:

```
/plugin marketplace add <folder of the clone>
/plugin install cenk-jobs@cenk-jobs
```

Updates: `/plugin marketplace update cenk`, then a new session.

## A first day

1. Start a new session and type `/cenk-jobs:setup`. Claude checks the programs, makes your folder, and asks which roles, which places, which employers you do not want, and what waits for your yes.
2. Give it your CVs and certificates, or say where they are. It writes one career record and shows it to you. Correct it: the rest is built on it.
3. It prints your CVs and makes two private pages: a dashboard, and one with its questions.
4. Say "run my job search". You get a numbered list: why each job fits, what is missing.
5. Answer "all", or "1, 3, 5", and watch the first form.
6. When the lists look right, let it run on a schedule. A run without you sends nothing.

## What it never does

- It does not sign, agree to terms, tick a declaration, or state your right to work, age or health for you. It hands the form over at that step.
- It does not create accounts, type passwords or codes, or solve human checks.
- It does not send an application, a mail or a message without your word, unless you switched that question off for applications you start at your computer.
- It does not invent experience.
- It does not apply to an employer your rules exclude.
- It does not put pay expectations, health, family or identity data on the dashboard, into a letter or into a log.

It can still be wrong. Read what goes out in your name.

## Your data

Settings, records, CVs and letters are plain files in your own folder; whoever can open it can read them. Claude reads what a task needs, under the terms of your Claude plan. The two pages are private artifacts of your Claude account. This repository holds nothing about you.

One file here names real companies: `plugins/cenk-jobs/data/employer-research.json`, published facts with their sources. The verdict comes from your rules.

## Limits

- Job sites change: a source or a form that worked last month may need a fix.
- LinkedIn is read only in your own Chrome, a few pages a run.
- The filters were tuned on software roles in Europe; another field needs its own title rules.
- The tests cover the scripts, on a made-up person's records. They do not show how well a model judges an ad.

## For developers

- [docs/architecture.md](docs/architecture.md): the modules, the files, where to extend it
- [docs/decisions.md](docs/decisions.md): what looks odd and why it is so
- [CONTRIBUTING.md](CONTRIBUTING.md): how a change is made
- [CHANGELOG.md](CHANGELOG.md)

MIT licence, Cenk Simsek, 2026.
