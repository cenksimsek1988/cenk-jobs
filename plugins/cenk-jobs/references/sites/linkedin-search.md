# LinkedIn search: read in the person's Chrome

Read by /cenk-jobs:search, step 2, before `collect_postings.py`. No script reads LinkedIn (0.50.3; seen 27 Nov 2026:
its logged-out pages answered 429 after about 46 calls, on every row).

- Draft: none: a search page, no form.
- `linkedin.py plan --dir <outDir>/linkedin`: one line per due LinkedIn row, `<row id> | <site> | <address> | <file>`.
  "LinkedIn is held": read nothing; the Questions page already asks the person.
- One tab in Claude in Chrome, the person signed in. Per line: open the address, read the list with `get_page_text`
  or `find` (`RULES.md`, "Claude in Chrome"), click each posting in the list and read its text in the detail view.
- `linkedin.py wait` between two pages and between two postings' texts (8 to 20 s, random).
- At most 10 search pages and 60 posting texts a run; then stop LinkedIn and say so in one line. Example: "LinkedIn:
  10 pages and 60 texts read; 3 searches stay due."
- Save each row's page as its line's file, written with the Write tool:
  `{"postings": [{"title": "Backend Engineer", "company": "Acme", "place": "Rome, Lazio, Italy (Remote)", "date":
  "2026-11-26", "url": "https://www.linkedin.com/jobs/view/4123456789/", "text": "<the posting's whole text>"}]}`.
  The date from "1 day ago" counted back from today; the link as `/jobs/view/<number>/`; a posting past the text cap
  goes in with `"text": ""`.
- Then `collect_postings.py --linkedin <outDir>/linkedin --out ... --add`: it saves each text as the posting's text
  file, so the fit check never opens LinkedIn. A row with no file stays due.
- A posting named "no text saved" later: open `https://www.linkedin.com/jobs/view/<number>/` in Chrome, save its text
  as the file the line names (`# Job description: <company> - <title>`, then the text).

## Blocked

- Blocked: a sign-in page while the person was signed in, "too many requests", a security check, or an empty list on
  every page. Stop LinkedIn at once; the other sources go on.
- `searches.py hold linkedin "<cause>"`, tell the person in the chat in one line, and ask on the Questions page:
  `questions.py add general "LinkedIn search is blocked: <cause>. Fixed, or skip it?" options="fixed:I fixed
  it|skip:Skip LinkedIn for now"`. Example cause: "a security check on every page, 2026-11-27".
- "fixed": `searches.py release linkedin`, then read the due LinkedIn rows in this run. "skip": `searches.py release
  linkedin` and `searches.py done <id> found=0` for each due LinkedIn row: they are due again at their next day.
- A `HELD <source>` line from `collect_postings.py` (2 refusals in a row from any source) is asked the same way, with
  that source's name.
