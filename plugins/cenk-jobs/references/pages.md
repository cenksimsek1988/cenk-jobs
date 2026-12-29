# The person's two pages

The dashboard shows where every application stands. The Questions page holds what the person is asked and what only they can do. Both are private pages on claude.ai, made from the records; nobody edits them.

## Refresh

Once, after the last change of a turn or a run, not after each command (`the pages show the records as they were` is the reminder):

1. `dashboard.py render <folder>`. In a run, or when the person asks for a fresh dashboard, read the calendar first: Google Calendar's `list_events` from today to 60 days ahead, its answer saved as a file, then `--calendar <file>`. Without it the events of the last time stay.
2. For each `publish:` line, publish that `index.html` over the page's link with the artifact tools. `unchanged:` needs nothing.
3. `dashboard.py published <folder> <page> ...` with the pages that were really published. One that failed is left out and comes again next time.

`dashboard.py check` says whether a page is behind.

## A new page

When a line says `a new page`: publish it without a link, titled as its `<title>` says, icon `chart` or `question`. Write its link down: `settings.py set DASHBOARD_URL=<link>` or `QUESTIONS_PAGE=<link>`.

The Questions page needs three capabilities, declared once with the artifact tools: `{"db": {"rules": [{"path": "answers", "read": "owner", "write": "owner"}]}, "comments": {}, "user": {}}`. They stay when it is published again. The dashboard needs none.

Render, publish and note the pages once more, so that each shows the other's link. Then give the person both links.

## What to say about them

- Use the page's own words, in the language the page is in (`PAGE_LANGUAGE`). Its tabs: Overview, For you, Applications and More; in Turkish Özet, Senin için, Başvurular and Diğer. Every other word: `templates/texts/en.json`, `tr.json`.
- The person wants the pages in another of these languages: `settings.py set PAGE_LANGUAGE=tr`, then refresh. What the records hold (questions, to-dos, notes) stays in English on them.
- Neither page holds a pay figure.
- The dashboard lists the excluded employers and why, which shows the person's views. Say so before they share it.
