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
- A page that loads in waves (a booking page's slots; example: GoodTime): `find` for the slots, then `wait` 3 s and
  `find` again, at most 3 waits, before reading them. Never a page-wide script (`querySelectorAll('*')`,
  `getComputedStyle` on every node): it froze Chrome's page (0.97.0, seen 13 Dec 2026). A script queries one
  container by its selector.
- `javascript_tool` cuts its result at about 1,000 characters: a script returns ids or counts, never a page's text.

## Uploads

- A file field: `file_upload` with the copy the brief names. A field that opens the browser's own picker
  (`window.showOpenFilePicker`, which the tools cannot drive): one page script puts a hidden `<input type=file>` in
  its place for that upload, and `file_upload` fills it; it sends nothing and accepts nothing. Then reload and check
  the file is there. The one page script that stands in for a page's own function (0.98.0). Example: Indeed's
  profile photo.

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
  link, and every sub-session brief and hand-off carries it (a hand-off's lines: `handoff.md`). A held form's
  to-do closes with the job's sending: `closes=status` (`records.py` writes it so).

## Tabs

- Tabs: each session has its own tab group, shared with its subagents; no other session sees or closes its tabs, and
  the group goes with its last tab. Example: a session that ends with its tabs open leaves its group behind.
- Each tab is closed by whoever opened it as soon as its own work ends (0.116.0; Cenk, 18 Dec 2026): a page read,
  its lines recorded, a Submit confirmed, a link handed over, a step failed for good; never kept for the end step,
  the batch, the run or the session. Example: Acme's confirmation page read and J7 recorded as sent: its tab closed
  (`tabs_close_mcp`) before the next job starts.
- A held tab an applier opened passes to the session when the applier returns (its `tab:` line): the session closes it
  once its to-do is gone. Example: J7's held form, applier gone, to-do closed by J7's sending: the session closes it.
- One working tab per piece, or per applier when appliers run side by side: opened once (`tabs_create_mcp`),
  navigated for each page of that piece (a sweep's pages, postings read one after another), never one per posting,
  and closed when the piece's last page is read. `tabs_context_mcp` with `createIfEmpty` opens a window with an
  empty tab: close it when unused.
- A held tab is the one exception: a tab where the person must still act (a CAPTCHA, a sign-in, an account code, a
  form waiting on them) stays open, titled `>>> <first name>: <company> <action> <<<`, with a to-do or task item
  whose link is the page the tab was navigated to, or a page under it, and that closes by data (0.115.0): `run.py
  held <own id> "held form" "<action>" why=<cause> task=<kind> link=<page>` (a task item: the person's Done ends
  it), `run.py held ... job=<id> link=<page>` (a click to-do, `closes=status`: met when the job is sent), `track.py
  wait <id> needs-person|needs-captcha|account-needed "<what>" link=<page> [login=<site>]`, or `track.py todo <id>
  add click "<what>" link=<page> closes=<value>`: `login:<site>` for a sign-in or an account code, `status` for a
  form waiting on the person, `step` for an AI-interview or test link. Once the record shows the person's part done
  (the to-do or task item gone), the session closes the tab. Example: `track.py wait J7 account-needed "an account
  on Acme's careers site" link=https://acme.example/apply/7 login="Acme Careers"`.
- The anchor tab (0.100.0): the group goes with its last tab, and an applier or a reader cannot make one. So while an
  applier or reader is still to start, or a held `>>>` tab is open, the session keeps one blank tab of its own in its
  group (`tabs_create_mcp`, never navigated, line `<id> | anchor | blank` in the tab list): the one tab kept past its
  work, never a job's page. Right before each applier or reader starts: `tabs_context_mcp` with `createIfEmpty`
  (once more if that fails), so the group is there. The anchor closes when no applier or reader is left to start
  and no held tab is open. Example: a run that read LinkedIn closes that tab when its last reader returns and keeps
  its blank anchor until its last applier has started; seen 15 Dec 2026: an Apply that opened its own tabs took the
  group, and a held form with a typed CAPTCHA with it.
- The tab list: the session keeps, in its own context, one line per tab it or its appliers opened, `<tab id> |
  <site> | <title>` (the page title last read, or the `>>>` title); a closed tab's line ends `| closed`. The ledger
  beside it (0.116.0): `hooks/tab_ledger.py` writes each `navigate` and `tabs_close_mcp` of a job-search session, its
  subagents' too, to `tabs.jsonl` beside the tracker; a tab opened with no tab id in the call (`navigate` with
  `newTab`, `tabs_create_mcp`) gets its row after the call, its id read from the result ("Opened in tab 41"; 0.119.1);
  `run.py tabs` names each tab of this session left open
  (`check: tab left open: <tab> <url> -> close it (tabs_close_mcp), or hold it (run.py held ... link=)`), a tab on an
  open to-do's or task item's page counted as held. An applier's returned block carries its tab as a `tab:` line; a
  reader works in the session's own tab. Example: `tab: 812 | acme.example | Senior Engineer - Acme | closed`.
- A tab that left the group (the group broke, Chrome restarted, a `createIfEmpty` made a new group) cannot be seen
  or closed by any tool: `tabs_context_mcp` returns, and `tabs_close_mcp` closes, only the group's tabs. The tab list
  is the only trace of it. A `tabs_context_mcp` that names no group before an applier starts: every listed open tab
  is a stray from then on, and only then the `createIfEmpty` for that applier.
- Before the final report or handoff, the end step: `tabs_context_mcp` (never with `createIfEmpty`) and `run.py
  tabs`; it only checks. A tab still open there, but a held `>>> ... <<<` tab and the anchor while one is held, was
  missed: closed now and named in Problems. Example: "tabs: 812 acme.example left open, closed at the end step". A
  group that holds filled forms is never closed, and its session is never archived (`held` lines, `handoff.md`;
  `filling.md`).
- The final report names each held tab with its link (the `Held:` line, `filling-session.md`; the link from the
  applier's return), and each listed tab not closed and not in the group as a stray, for the person to close:
  `Stray tab: "<title>", <site>`, found by Chrome's tab search (Ctrl+Shift+A); a held tab outside the group is both.
  Example: `Stray tab: "Senior Engineer - Acme", acme.example`. Strays go in the report only, never on the dashboard.
- A broken group (`tabs_context_mcp` names no group, or none of the listed tabs still open): close nothing,
  never repair it with `createIfEmpty` (a new window and group strand more tabs), and name every listed tab not
  closed as a stray.
- No tool moves a tab into a group: `tabs_context_mcp`, `tabs_create_mcp` and `tabs_close_mcp` see or make only the
  group's own tabs. A held tab outside the group is recovered by the person: one task item (`run.py held ...
  task=other link=<the form>`), "Find the tab `>>> <first name>: <company> <action> <<<` with Chrome's tab search
  (Ctrl+Shift+A), then right-click it, Add tab to group, Claude's group; or do its step there." While such a tab is
  held, the session makes no new group. After the person's Done, `tabs_context_mcp` lists the tab again.
- A site whose Apply opened its own tab or window (the applier's `opens own tabs` line): the session fills it last,
  after every held form is settled, and a site seen doing so twice gets the line `Opens own tabs: yes` in its site
  note (`references/sites/`).
