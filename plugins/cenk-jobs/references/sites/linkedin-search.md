# LinkedIn search: read in the person's Chrome

Read by /cenk-jobs:search, step 2, and by its reader agent (`cenk-jobs:reader`, "The reader"). No script reads
LinkedIn (0.50.3; seen 27 Nov 2026: its logged-out pages answered 429 after about 46 calls, on every row).

- Draft: none: a search page, no form.
- `linkedin.py plan --dir <outDir>/linkedin`, its lines saved to a file: one per due LinkedIn row, `<row id> |
  <site> | <address> | <file> | <place>`; a row with no place id, `<row id> | needs geo | <place>`. "LinkedIn is
  held": read nothing; the Questions page already asks the person.
- The run opens no LinkedIn page: it gives each line to a reader agent, one agent at a time, `linkedin.py wait`
  between two (the gaps are the point); `needs geo` lines first, then `linkedin.py plan --done <the pages read so
  far>`, so the run reads at most 10 search pages; at most 60 texts, counted from the hand-backs; then LinkedIn
  stops, said in one line. Example: "LinkedIn: 10 pages and 60 texts read; 3 searches stay due." The tab group: as
  for appliers (`../chrome.md`, "Tabs"). Each `no place:`, `no geo:`, `no text:` or `blocked:` line is a problem of
  the run.
- The reader writes no file and runs no script: the run saves each hand-back. A search line's: written as it came to
  `<outDir>/linkedin/<row id>.hand.json` (the Write tool), then `linkedin.py save <that file> --dir
  <outDir>/linkedin` (`saved: 12 25 cards 9 texts -> ...`; another shape: one line, nothing saved). A `geo:` line:
  `searches.py set <row id> geo=<id>`. A chrome line's text: written as it came to the line's `<file>`, then
  `fetch_jd.py <job id> --posting --text <file>`.
- Then `collect_postings.py --linkedin <outDir>/linkedin --out ... --add`: it saves each text as the posting's text
  file, so the fit check never opens LinkedIn. A row with no file, or a file of another place, stays due.

## The reader

Its brief: the file of lines, which lines, and how many texts it may read. Its reads as `RULES.md`,
"Claude in Chrome" says. Between two pages and two postings it waits 8 to 20 seconds with one page script:
`await new Promise(r => setTimeout(r, 8000 + Math.random() * 12000))`.
- A search line: open the address; read the place beside the result count ("99+ results · Rome, Lazio, Italy").
  Another place than the line's: type the line's place into that dropdown, take the first suggestion that names the
  same city or country, read the place again; still another: `no place: <row id> <the place shown>`, nothing read.
  Then the address's `geoId=`, and the cards' ids, by one `javascript_tool` script that returns them only, from each
  card's `componentkey="job-card-component-ref-<id>"`; the cards by `get_page_text` (a card's first line is its
  title); then each posting at `https://www.linkedin.com/jobs/view/<id>/` by `get_page_text`, until the brief's
  texts are read. Hand back this alone: `{"row": 12, "place": "Rome, Lazio, Italy", "geo": "103350119", "postings":
  [{"id": "4123456789", "title": "Backend Engineer", "company": "Acme", "place": "Rome, Lazio, Italy (Remote)",
  "date": "2026-11-26", "text": "<the posting's whole text>"}]}`: the date from "1 day ago" counted back from today,
  `"text": ""` past the cap.
- A `needs geo` line: LinkedIn's job search, the line's place typed into its location box, the first suggestion
  that names it; the id from the address's `geoId=`: `geo: <row id> <id>`. A place it cannot settle: `no geo: <row
  id>`, never a guess.
- A `chrome` line of `fetch_jd.py --missing` (`chrome | <job id> | <link> | <file>`): open the link and hand back its
  text by `get_page_text` alone, or `no text: <job id> <why>`.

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
