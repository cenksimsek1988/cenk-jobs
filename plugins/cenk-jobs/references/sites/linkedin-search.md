# LinkedIn search: read in the person's Chrome

Read by /cenk-jobs:search, step 2, and by its reader agent (`cenk-jobs:reader`, "The reader"). No script reads
LinkedIn (0.50.3; seen 27 Nov 2026: its logged-out pages answered 429 after about 46 calls, on every row).

- Draft: none: a search page, no form.
- `linkedin.py plan --dir <outDir>/linkedin`, its lines saved to a file: one per due LinkedIn row, `<row id> |
  <site> | <address> | <file> | <place>`, the file `<row id>.hand.json`; a row with no place id, `<row id> | needs
  geo | <lookup address> | <place>`. "LinkedIn is held": read nothing; the Questions page already asks the person.
- A row never read, or with a new term, is planned 14 days back by itself (0.103.0). A place or region added to the
  person's scope: once `linkedin.py plan ... --since <a day 14 days back>` and `collect_postings.py --since` the same.
- The run opens no LinkedIn page: it gives each line to a reader agent, one agent at a time, `linkedin.py wait`
  between two (the gaps are the point); `needs geo` lines first, then `linkedin.py plan --done <the pages read so
  far>`, so the run reads at most 10 search pages; at most 60 texts, counted from the hand-backs; then LinkedIn
  stops, said in one line. Example: "LinkedIn: 10 pages and 60 texts read; 3 searches stay due." The tab: before
  the first reader the session calls `tabs_context_mcp` with `createIfEmpty` once, and once more if that fails, so
  its group is there; every reader works in that tab (0.97.0; seen 13 Dec 2026: the group was lost overnight). The
  session closes that tab (`tabs_close_mcp`) right after the sweep's last reader returns, before its next step; with
  appliers still to start, a blank anchor tab keeps the group (`../chrome.md`, "Tabs"). Example: the 10th page's
  reader returns `wrote: ...`: the tab closed before `linkedin.py save`.
  Each `no place:`, `no geo:`, `no text:` or `blocked:` line is a problem of
  the run.
- The reader writes its hand-back to the file its line names and runs no script (0.99.0; seen 14 Dec 2026: each
  hand-back passed through the run's context, about 4k tokens a page). It returns one line: `wrote: <file> 25 cards
  9 texts`. The run then: a search line's file, `linkedin.py save <that file> --dir <outDir>/linkedin` (`saved: 12
  25 cards 9 texts -> ...`; another shape: one line, nothing saved). A `geo:` line: `searches.py set <row id>
  geo=<id>`. A `no place:` line: `searches.py set <row id> geo=` (cleared: looked up again at the next plan). A
  chrome line's file: `fetch_jd.py <job id> --posting --text <file>`. The run never opens the file.
- Then `collect_postings.py --linkedin <outDir>/linkedin --out ... --add`: it saves each text as the posting's text
  file, so the fit check never opens LinkedIn. A row with no file, or a file of another place, stays due.

## The reader

Its brief: the file of lines, which lines, how many texts it may read, and the person's roles (ROLE_TERMS and the
rows' terms); for the daily check, the account lines alone. Its reads as `RULES.md`,
"Claude in Chrome" says. Between two pages and two postings it waits 8 to 20 seconds with one page script:
`await new Promise(r => setTimeout(r, 8000 + Math.random() * 12000))`.
- A search line: open the address; read the place beside the result count ("99+ results · Italy"). Another place
  than the line's: `no place: <row id> <the place shown>`, nothing read, never typed (the reader has no keyboard
  tool). Then the address's `geoId=` and the cards, by this one `javascript_tool` script, each card's id and its
  lines from the same element (0.99.0; seen 14 Dec 2026: ids matched to titles by list order gave wrong pairs):
  `[...document.querySelectorAll('[componentkey^="job-card-component-ref-"]')].map(c => ({id:
  c.getAttribute('componentkey').split('-').pop(), lines: c.innerText.split('\n').map(s => s.trim()).filter(Boolean)
  .slice(0, 6)}))`. A card's first line is its title, then company, place and age. Then each posting at
  `https://www.linkedin.com/jobs/view/<id>/` by `get_page_text`, until the brief's texts are read. Write this alone
  to the line's file: `{"row": 12, "place": "Italy", "geo": "103350119", "postings": [{"id": "4123456789", "title":
  "Backend Engineer", "company": "Acme", "place": "Rome, Lazio, Italy (Remote)", "date": "2026-11-26", "text": "<the
  extract>", "fit": true}]}`: the date from "1 day ago" counted back from today, `"text": ""` past the cap. A card
  with no id or no title is left out, never paired with another's.
- The extract (0.97.0; seen 13 Dec 2026: a reader withheld the whole text, citing copyright): the posting's facts in
  these lines, in the reader's own words, every number, language, tool and degree kept:
  `Title:`, `Employer:`, `Location:` (the place, and remote, hybrid or office with its office days), `Pay:` (as
  stated, else `none stated`), `Requirements:` then one `- ` line per requirement, `Nice to have:` and its lines,
  `Duties:` and one line per main duty, `How to apply:` (LinkedIn's form or the employer's site, and the questions
  it names), `Deadline:` (a date, else `none stated`).
- `"fit": true` only when the text's duties are one of the brief's roles, whatever the title says; otherwise no
  `fit` key. Example: a "Solutions Architect" text whose duties are Java backend design, for the role "java".
- A `needs geo` line: open its lookup address (`/jobs/search/?location=<place>`); LinkedIn puts the place's id in
  the address it lands on. One script returns `location.href` and the place shown; the id from `geoId=`: `geo: <row
  id> <id>`. No `geoId=`, or a place shown of another city or country: `no geo: <row id>`, never a guess, never
  typed. Example: location=Italy lands on geoId=103350119.
- A `chrome` line of `fetch_jd.py --missing` (`chrome | <job id> | <link> | <file>`): open the link, write its
  extract (above) from `get_page_text` to the line's file, and return `wrote: <file>`; or `no text: <job id> <why>`.
- An `account` line of the daily sign-in check (`logins.py daily`: `<site id> | <link>`, 0.99.0): open the link
  once, `get_page_text`, nothing else: no click, no form, no second try. Return `<site id> in` (the person's account
  shows: their name, a profile or account menu), `<site id> out` (a sign-in form, or "Sign in" offered where the
  account would be) or `<site id> blocked` (a bot check or "too many requests"). Between two sites the wait above.

## Blocked

- Blocked: a sign-in page while the person was signed in, "too many requests", a security check, or an empty list on
  every page. The reader hands back `blocked: <cause>` and stops; LinkedIn stops at once; the other sources go on.
- `searches.py hold linkedin "<cause>"`, tell the person in the chat in one line, and ask on the Questions page:
  `questions.py add general "LinkedIn search is blocked: <cause>. Fixed, or skip it?" options="fixed:I fixed
  it|skip:Skip LinkedIn for now"`. Example cause: "a security check on every page, 2026-11-27".
- "fixed": `searches.py release linkedin`, then read the due LinkedIn rows in this run. "skip": `searches.py release
  linkedin` and `searches.py done <id> found=0` for each due LinkedIn row: they are due again at their next day.
- A `HELD <source>` line from `collect_postings.py` (2 refusals in a row from any source) is asked the same way, with
  that source's name.
