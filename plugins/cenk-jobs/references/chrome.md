# Claude in Chrome: the person's browser

Read before the first Chrome call of a session, and before a page or a link is handed to the person (`RULES.md`,
"Claude in Chrome", which keeps what Claude never reads, the bot check and the ban on the desktop app's own browser
pane). `RULES.md` wins over this file.

## The extension

Applying happens in the person's own Chrome, with their sign-ins, through the Claude in Chrome extension ("Claude" in
the Chrome Web Store: pin it, sign in with the same Claude account, turn it on for Claude Code). Each job site asks
for permission the first time. If its tools do not answer, say so and ask the person to open Chrome and reconnect.

## Reading a page

- Read a page with the smallest read that answers, capped: `find`, `read_page` (`filter: interactive`,
  `max_chars` 5000), `javascript_tool` returning JSON, or `fetch_jd.py`; `get_page_text` has no cap, so only on a
  short page. A booking page: `find` or `read_page`. Example: `find` "Submit" to click it.
- `javascript_tool` cuts its result at about 1,000 characters: a script returns ids or counts, never a page's text.

## One browser

One browser, the person's Chrome, for everything: applying, reading a posting, making a job alert, mail when its
connector is down. Their sign-ins are there, and a second browser loses them.
- Chrome has profiles, each with its own sign-ins. `CHROME_PROFILE` in `job-search.env` names the one the job search
  uses; the extension acts in the profile it is connected in. A page that lives in another profile is named with
  its profile. Example: "Open the folder in Chrome, profile Work: your Google Drive is signed in there."

## Pages for the person

- A page the person only has to look at or act on (a sign-in, a posting, a booking or confirmation page): its address
  as text marked "open in Chrome" (with the profile when it is another one), then close Claude's own tab. A tab in
  Claude's tab group is hard to find: never the way in. A link clicked in the Claude desktop app opens in the app's
  own pane, without their sign-ins. Example: "Open in Chrome: https://acme.example/careers/123".
- A tab that holds a filled form waiting on the person (a code, a CAPTCHA, a Submit, their picks): a link would open
  an empty copy. Keep the tab, title it `>>> <first name>: <company> <action> <<<`, and name it in the question with
  how to find it (Chrome's tab search, Ctrl+Shift+A).
- The same address goes into the job's to-do (`track.py todo ... link=<address>`); the dashboard shows it as a
  link, and every sub-session brief and hand-off carries it (a hand-off's lines: `handoff.md`).

## Tabs

- Tabs: each session has its own tab group, shared with its subagents; no other session sees or closes its tabs, and
  the group goes with its last tab. Example: a session that ends with its tabs open leaves its group behind.
- One working tab per session, or per applier when appliers run side by side: opened once (`tabs_create_mcp`),
  navigated for each page, never one per posting, and closed as soon as its piece is done (a posting read, a Submit
  confirmed, a link handed over). `tabs_context_mcp` with `createIfEmpty` opens a window with an empty tab: close
  it when unused.
- A session that starts appliers keeps one own tab open while an applier is still to start, and right before each
  one calls `tabs_context_mcp` with `createIfEmpty`, so its group is there (an applier may not make it). Example:
  a run that read LinkedIn keeps that tab until its last applier has started.
- Before the final report or handoff: `tabs_context_mcp`, then close every own tab except a held `>>> ... <<<` tab;
  a group that holds filled forms is never closed, and its session is never archived (`held` lines,
  `handoff.md`; `filling.md`).
