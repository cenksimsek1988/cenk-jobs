"""Fetch the full text of job postings and save each as job-description.md in its application's folder.

Usage: python -I fetch_jd.py [--env <job-search.env>] <job id> [<job id> ...] [--force] [--posting] [--start "<text>"] [--end "<text>"]
       python -I fetch_jd.py [--env <job-search.env>] <job id> --text <file> [--force] [--posting]
       python -I fetch_jd.py [--env <job-search.env>] --missing <search file>
--missing <search file>: before the fit check (0.88.0), each posting of the run's search file with no full text
saved (no text_file, no <job id>.md in POSTINGS_DIR): one a script reads is fetched and saved at once, as --posting
saves it; one only Chrome reads (LinkedIn, the hosts below, a link that gave no text) is one line "chrome | <job id> |
<link> | <file>", <file> the text file the reader agent writes before --posting --text. A saved posting is never
fetched again, nor one unread in the tracker (collect_postings.py fetched it in this run): named for Chrome; and
workflow_args.py passes a saved one as the job's text_file. Last line: "missing: 5 postings without a full
text: 2 saved now, 3 for Chrome". A search file that cannot be read: one line, exit 1.
--text <file>: the posting's text as the session read it in the person's Chrome (`get_page_text`, written to a file):
saved in the same form, for a page no script can read. Such a page prints "<job id> chrome | <link> | ..." instead of
being read: BambooHR, Zoho Recruit and Dover (drawn by script), Himalayas (403), and any link that gave no text.
Example: `fetch_jd.py J7 --posting --text C:/t/j7.txt` after "J7 chrome | https://acme.bamboohr.com/careers/12 | ...".
--posting: a job not applied to yet (an unread posting): saved as <job id>.md in POSTINGS_DIR (default
apply/postings), where the next run's fit check reads it (collect_postings.py passes it as the job's text_file).
A Greenhouse posting's form is saved beside it as <job id>.questions.json, from the job's JSON with ?questions=true:
{"open": "yes", "letter_field": "yes|no", "questions": [{"question", "kind": "fact|select|free_text", "options"}]}
(collect_postings.py passes it as the job's questions_file). A text field is a fact, a textarea free_text, a select
a select with its labels; a cover letter field sets letter_field; another file field is a fact named "<label> (file
upload)". A form that cannot be read writes no file and stops nothing. Example: "G1 form saved: 6 questions ->
G1.questions.json"; "G1 form not read https://boards.greenhouse.io/acme/jobs/1 - HTTPError HTTP Error 404: x".
For each job: the posting link comes from the tracker (its "url", then its apply link); the text comes from the job
board's public API where there is one (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Workday's job JSON),
else from the page's JSON-LD JobPosting, else from the page's text. A LinkedIn link is never read here: its text is
read in the person's Chrome (references/sites/linkedin-search.md); the job's other link is tried instead. It is saved as
job-description.md in the job's folder: the one APPLICATIONS_DIR/index.json names, else (no index, or a job it does
not name) the folder whose overview.md names that job id (run build_app_folders.py first). An existing
job-description.md is kept unless --force is given. A text under 300 characters is not the posting (a page drawn by
script gives only its title): it is not saved, so the next run tries again; read it in the browser instead.
A page that is no longer the posting (a redirect on the same site to an address without the link's own id, or a text
such as "this job is no longer available") with no JobPosting JSON-LD of 300 characters or more is never saved, with
--force neither: "<job id> CLOSED: <link> (<why>): nothing saved (the existing job-description.md kept)". --missing
sends it to no reader: it counts it and names its id. Each file is written to a temp file and replaced.
A 429 (too many requests) waits 60 s once.
--start / --end cut a page's text to the posting itself (for pages that carry site menus or sign-in prompts); use
them with one job id at a time.
Postings change and close: save the text while it is live, best right after applying.
"""
import contextlib
import datetime
import html
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appview as av  # noqa: E402
import cascade  # noqa: E402
import jobstore  # noqa: E402
import recordlib  # noqa: E402
import trackerlib  # noqa: E402
import jsenv  # noqa: E402
import cli  # noqa: E402
import web  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

MIN_TEXT = 300  # characters: less is a page's title or menu, never the posting
# Hosts whose posting pages no script can read (0.52.0; seen 23 Nov): drawn by script, or behind a browser check.
CHROME_ONLY = ("bamboohr.com", "zohorecruit.com", "zohorecruit.eu", "zohorecruit.in", "dover.com", "himalayas.app")


def chrome_only(url):
    """True for a link on one of CHROME_ONLY's hosts. Example: "https://acme.bamboohr.com/careers/12"."""
    host = urllib.parse.urlparse(str(url or "")).netloc.lower()
    return any(host == h or host.endswith("." + h) for h in CHROME_ONLY)


def linkedin(url):
    """True for a LinkedIn link: read only in the person's Chrome (0.50.3), never by a script."""
    host = urllib.parse.urlparse(str(url or "")).netloc.lower()
    return host == "linkedin.com" or host.endswith(".linkedin.com")


def postings_dir(env):
    """POSTINGS_DIR, default apply/postings: the unread postings' texts, <job id>.md each (posting_file)."""
    return env.path("POSTINGS_DIR") if env.get("POSTINGS_DIR") else os.path.join(env.home, "apply", "postings")


def posting_file(env, job_id):
    """Where a posting's text waits for the fit check, as --posting saves it and workflow_args.py passes it."""
    return os.path.join(postings_dir(env), f"{job_id}.md")


# The lines a saved text starts with ("# Job description: ...", then "- **Source:** ..." and the like): no ad text.
HEADER = re.compile(r"\A# Job description:[^\n]*\n\s*(?:- \*\*[^\n]*\n)*")


def text_files(env, job_id, row=None, layout="new", scanned=None):
    """The files that may keep a job's ad text, in order: its postings file, then its application folder's
    job-description.md (folder_for: the fixed folder of its row, the index's, an overview.md's). scanned: one dict
    for many calls, so the folders are listed once."""
    out = [posting_file(env, job_id)]
    if env.get("APPLICATIONS_DIR"):
        root = env.path("APPLICATIONS_DIR")
        folder = folder_for(root, job_id, {} if scanned is None else scanned, av.fixed(root, row, layout) if row else "")
        out += [os.path.join(folder, "job-description.md")] if folder else []
    return out


def body(path):
    """A saved text without its header lines; "" for a file that cannot be read."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            return HEADER.sub("", fh.read())
    except OSError:
        return ""


def kept_text(env, job_id, row=None, layout="new", scanned=None):
    """The file that keeps the job's ad text, or "": the first of text_files whose text, its header left out, holds
    MIN_TEXT characters or more (0.106.0: every count and eval asks this; recover-ad-texts.py, offers.py and
    evaluate.py counted three ways: the bytes of either file, 40 words, a postings file of any size). Example: J7 with
    a saved ad of 2,000 characters -> ".../apply/postings/J7.md"; one with its header alone -> ""."""
    return next((f for f in text_files(env, job_id, row, layout, scanned) if len(body(f).strip()) >= MIN_TEXT), "")


def missing(env, path):
    """--missing: the run's search file's postings with no full text saved, each fetched once by script or named for
    Chrome (the docstring); a job id twice in the file is one posting. Prints ids, links and counts, never a text."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            found = json.load(fh)
    except (OSError, ValueError) as problem:
        sys.exit(f"--missing: {path} is not readable as JSON ({type(problem).__name__})")
    companies = found.get("companies") if isinstance(found, dict) else None
    if not isinstance(companies, list):
        sys.exit(f'--missing: {path} is no search file (a JSON object with a "companies" list)')
    lacking = {}  # job id -> its links, in the file's order
    for c in companies:
        for j in c.get("jobs") if isinstance(c, dict) and isinstance(c.get("jobs"), list) else []:
            job_id = str(j.get("id") or "").strip() if isinstance(j, dict) else ""
            given = str(j.get("text_file") or "") if job_id else ""
            if not job_id or (given and os.path.isfile(given)) or os.path.isfile(posting_file(env, job_id)):
                continue
            # Web links only (0.109.0): a chrome line never sends the reader to a file:/// link.
            lacking.setdefault(job_id, [str(u) for u in (j.get("url"), j.get("apply_url")) if u and web.web_link(u)])
    st = jobstore.open(env)
    live = [j for _, j in st.pairs("live")]
    tracked = {j.get("id") for j in live}
    # A job the last fit check could not read (unread): collect_postings.py fetched it in this run already.
    tried = {j.get("id") for j in live if j.get("unread")}
    untracked = [i for i in lacking if i not in tracked and st.job(i) is None]
    readable = [i for i in lacking if i not in untracked and i not in tried
                and any(not chrome_only(u) and not linkedin(u) for u in lacking[i])]
    said = io.StringIO()
    if readable:
        with contextlib.redirect_stdout(said):  # its lines name pages: the run gets ids and counts
            main(readable + ["--posting", "--env", env.file])
    saved = [i for i in readable if os.path.isfile(posting_file(env, i))]
    closed = [i for i in readable if any(ln.startswith(f"{i} CLOSED: ") for ln in said.getvalue().splitlines())]
    chrome = [i for i in lacking if i not in saved and i not in untracked and i not in closed]
    texts = os.path.join(os.path.dirname(os.path.abspath(path)), "texts")  # the reader writes each file there
    for job_id in chrome:
        links = lacking[job_id]
        link = next((u for u in links if linkedin(u) or chrome_only(u)), links[0] if links else "no link")
        print(f"chrome | {job_id} | {link} | {os.path.join(texts, job_id + '.txt').replace(os.sep, '/')}")
    print(f"missing: {len(lacking)} postings without a full text: {len(saved)} saved now, {len(chrome)} for Chrome"
          + (f", {len(closed)} closed ({', '.join(closed)})" if closed else "")
          + (f", {len(untracked)} not in the tracker ({', '.join(untracked)})" if untracked else ""))


class Text(HTMLParser):
    """Visible text with paragraph and list breaks; scripts and styles dropped."""
    BREAK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "section", "tr"}

    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.parts.append("\n\n### ")
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip = max(0, self.skip - 1)
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def to_text(markup):
    parser = Text()
    parser.feed(markup or "")
    text = "".join(parser.parts)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n[ ]+", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def get(url, final=None):
    """A page's text; a 429 waits 60 s and tries once more. final: a list that gets the address after redirects."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (job-search assistant)"})
    for attempt in (1, 2):
        try:
            with web.urlopen(req, 30) as r:  # http and https only (0.109.0)
                if final is not None:
                    final.append(r.geturl())
                return decoded(r)
        except urllib.error.HTTPError as problem:
            if problem.code != 429 or attempt == 2:
                raise
            time.sleep(60)


def decoded(answer):
    """An HTTP answer's text in the charset its Content-Type declares, else UTF-8 (a charset Python does not know:
    UTF-8). collect_postings.py's get reads through it too. Example: "text/html; charset=iso-8859-1" with the
    byte 0xFC -> the letter u with its umlaut, never U+FFFD."""
    raw = answer.read()
    headers = getattr(answer, "headers", None)
    charset = headers.get_content_charset() if headers is not None else None
    try:
        return raw.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


# A page that says its posting is gone (F1, 0.101.0): never saved as the posting, never over a kept copy.
CLOSED_WORDS = re.compile(r"(?i)\b(?:no longer (?:available|accepting|open|active|online)|"
                          r"(?:position|job|vacancy|role|posting) (?:has been|is|was) (?:filled|closed|removed)|"
                          r"(?:job|position|posting|page) (?:was )?not found|"
                          r"(?:this|the) (?:job|position|posting|vacancy|role) (?:is|has) (?:closed|expired)|"
                          r"(?:posting|job|vacancy) (?:has )?expired)\b")
# The same words in an open posting: "reviewed until the position is filled", "if the role has been filled we keep your
# CV", "no longer accepting applications from agencies".
CONDITION = re.compile(r"(?i)\b(?:until|once|if|when|whenever|after|unless|in case|as soon as)\b[^.!?\n]*$")
EXCEPT = re.compile(r"(?i)\s*(?:applications|candidates|cvs|resumes)?\s*(?:from|via|by|through)\b")
NOTICE_PAGE, NOTICE_HEAD = 3000, 1500  # characters: a closed notice fills a short page, or heads a long one


def closed_words(text):
    """The words by which a page says its posting is gone, or "": read on a short page, or in a long one's first lines,
    never in a condition of an open posting."""
    for said in CLOSED_WORDS.finditer(text if len(text) <= NOTICE_PAGE else text[:NOTICE_HEAD]):
        if not CONDITION.search(text[max(0, said.start() - 120):said.start()]) and not EXCEPT.match(text, said.end()):
            return said.group(0)
    return ""


class Closed(ValueError):
    """A posting link whose page is no longer the posting: a redirect to another page, or a page that says so."""


def moved_away(url, final):
    """True when the address after redirects, on the same site, no longer names the posting: none of the numbers (3
    digits or more) of the link's path and query is in it; a link with no number: its last path part is not. What only
    tracks the click (trackerlib.tracks) names nothing. Example: ".../careers/jobs/4567" -> ".../careers" is moved away;
    http -> https, a locale, ".../4567/apply" -> ".../4567", a new slug or a job board's link to the employer's own
    page is not."""
    if not final or final == url or trackerlib.site_of(url) != trackerlib.site_of(final):
        return False
    u = urllib.parse.urlparse(url)
    path = [urllib.parse.unquote(p).lower() for p in u.path.split("/") if p]
    query = [v.lower() for k, v in urllib.parse.parse_qsl(u.query) if not trackerlib.tracks(k, v)]
    names = re.findall(r"\d{3,}", " ".join(path + query)) or [n for n in path[-1:] + query if len(n) >= 2]
    landed = urllib.parse.unquote(final).lower()
    return bool(names) and not any(n in landed for n in names)


def job_posting_ld(markup):
    """(header, text) from a page's JSON-LD JobPosting, which many career sites carry for search engines (Workday's
    public pages among them), or None. The blocks as cascade.ld_data reads them (one reader of JSON-LD)."""
    for data in cascade.ld_data(markup):
        items = data if isinstance(data, list) else (data.get("@graph") or [data]) if isinstance(data, dict) else []
        for item in items:
            if isinstance(item, dict) and "JobPosting" in str(item.get("@type")):
                where = item.get("jobLocation")
                where = where[0] if isinstance(where, list) and where else where
                address = (where or {}).get("address") if isinstance(where, dict) else None
                address = address if isinstance(address, dict) else {}
                place = ", ".join(str(address.get(k)) for k in ("addressLocality", "addressCountry")
                                  if isinstance(address.get(k), str))
                return (f"{item.get('title')} | {place} | posted {item.get('datePosted')}",
                        to_text(html.unescape(str(item.get("description") or ""))))
    return None


def workday_api(url):
    """The public job JSON of a Workday posting link, or "": https://<tenant>.wd<n>.myworkdayjobs.com/[<locale>/]<site>/
    job/<...> -> https://<host>/wday/cxs/<tenant>/<site>/job/<...>."""
    u = urllib.parse.urlparse(url)
    parts = [p for p in u.path.split("/") if p]
    if not u.netloc.lower().endswith(".myworkdayjobs.com") or "job" not in parts or parts.index("job") < 1:
        return ""
    i = parts.index("job")
    return f"https://{u.netloc}/wday/cxs/{u.netloc.split('.')[0]}/{parts[i - 1]}/{'/'.join(parts[i:])}"


def fetch(url):
    """(header line, body text) for one posting link."""
    u = urllib.parse.urlparse(url)
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    query = urllib.parse.parse_qs(u.query)
    page = None  # a page already read on the way, so the last step does not read it again
    if host == "apply.workable.com" and parts[:1] == ["j"]:
        # A link with no account (apply.workable.com/j/<code>) redirects to the account's own address.
        final = []
        page = get(url, final)
        if final and final[0] != url and urllib.parse.urlparse(final[0]).path.strip("/").split("/")[:1] != ["j"]:
            return fetch(final[0])
    if workday_api(url):
        try:
            info = json.loads(get(workday_api(url))).get("jobPostingInfo") or {}
        except (urllib.error.HTTPError, ValueError):
            info = {}
        body = to_text(info.get("jobDescription") or "")
        if len(body.strip()) >= MIN_TEXT:  # else the page and its JSON-LD (a site path the API does not map)
            return (f"{info.get('title')} | {info.get('location')} | "
                    f"posted {info.get('postedOn') or info.get('startDate')}", body)
    if "greenhouse.io" in host and "jobs" in parts and parts.index("jobs") > 0:
        board, job = parts[parts.index("jobs") - 1], parts[parts.index("jobs") + 1]
        apis = ["boards-api.greenhouse.io"] + (["boards-api.eu.greenhouse.io"] if ".eu." in host else [])
        for i, api in enumerate(apis):
            try:
                data = json.loads(get(f"https://{api}/v1/boards/{board}/jobs/{job}"))
                break
            except Exception:  # noqa: BLE001 (an EU board may answer only on the EU API)
                if i == len(apis) - 1:
                    raise
        return (f"{data.get('title')} | {(data.get('location') or {}).get('name')} | updated {data.get('updated_at')}",
                to_text(html.unescape(data.get("content") or "")))
    if "smartrecruiters.com" in host and len(parts) >= 2:
        company, posting = parts[0], parts[1].split("-")[0]
        data = json.loads(get(f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{posting}"))
        sections = (data.get("jobAd") or {}).get("sections") or {}
        loc = data.get("location") or {}
        return (f"{data.get('name')} | {loc.get('city')}, {loc.get('country')} | released {data.get('releasedDate')}",
                "\n\n".join(f"### {s.get('title')}\n\n{to_text(s.get('text') or '')}" for s in sections.values()
                            if s.get("text")))
    if "lever.co" in host and len(parts) >= 2:
        api = "api.eu.lever.co" if ".eu." in host else "api.lever.co"
        data = json.loads(get(f"https://{api}/v0/postings/{parts[0]}/{parts[1]}"))
        lists = "\n\n".join(f"### {x.get('text')}\n\n{to_text('<ul>' + (x.get('content') or '') + '</ul>')}"
                            for x in data.get("lists") or [])
        cats = data.get("categories") or {}
        return (f"{data.get('text')} | {cats.get('location')} | {cats.get('commitment')}",
                "\n\n".join(x for x in (data.get("descriptionPlain"), lists, data.get("additionalPlain")) if x).strip())
    if "ashbyhq.com" in host and len(parts) >= 2:
        board = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{parts[0]}"))
        job = next((j for j in board.get("jobs", []) if j.get("id") == parts[1]), None)
        if not job:
            raise ValueError("not on the Ashby board any more (closed?)")
        return (f"{job.get('title')} | {job.get('location')} | published {job.get('publishedAt')}",
                to_text(job.get("descriptionHtml")) or job.get("descriptionPlain", ""))
    if host == "jobs.workable.com" and len(parts) >= 2 and parts[0] == "view":
        data = json.loads(get(f"https://jobs.workable.com/api/v1/jobs/{parts[1]}"))
        loc = data.get("location") or {}
        return (f"{data.get('title')} | {loc.get('city')}, {loc.get('countryName') or loc.get('country')} | "
                f"updated {data.get('updated')}",
                "\n\n".join(to_text(data.get(k)) for k in ("description", "requirementsSection", "benefitsSection")
                            if data.get(k)))
    if "workable.com" in host and "j" in parts and parts.index("j") > 0:
        account, code = parts[0], parts[parts.index("j") + 1]
        try:
            data = json.loads(get(f"https://apply.workable.com/api/v3/accounts/{account}/jobs/{code}"))
        except urllib.error.HTTPError as problem:
            if problem.code != 404:
                raise
            # Some accounts answer only on the older route (0.54.0; seen 26 Nov: a 404 on v3).
            data = json.loads(get(f"https://apply.workable.com/api/v2/accounts/{account}/jobs/{code}"))
        loc = data.get("location") or {}
        return (f"{data.get('title')} | {loc.get('city')}, {loc.get('country')} | published {data.get('published')}",
                "\n\n".join(to_text(data.get(k)) for k in ("description", "requirements", "benefits") if data.get(k)))
    if "linkedin.com" in host:
        # No logged-out read of LinkedIn (0.50.3; seen 27 Nov: its guest pages answered 429 after ~46 calls).
        raise ValueError("a LinkedIn job: read its text in Chrome (references/sites/linkedin-search.md)")
    final = []
    page = page if page is not None else get(url, final)
    found = job_posting_ld(page)
    if found and len(found[1].strip()) >= MIN_TEXT:
        return found
    if moved_away(url, final[0] if final else ""):
        raise Closed(f"the link now leads to {final[0][:80]}")
    text = to_text(page)
    said = closed_words(text)
    if said:
        raise Closed(f"the page says \"{said}\"")
    return url, text


# A Greenhouse form field's type -> the kind the fit check gives a question (0.62.0). A type not listed is a fact.
GREENHOUSE_KINDS = {"input_text": "fact", "textarea": "free_text", "multi_value_single_select": "select",
                    "multi_value_multi_select": "select"}
COVER_LETTER = re.compile(r"(?i)\bcover[ -]?letter\b")


def greenhouse_form(data):
    """A posting's form as the fit check returns it, from a Greenhouse job's JSON read with ?questions=true, or None
    when it holds no question: {"open": "yes", "letter_field": "yes"|"no", "questions": [{"question", "kind",
    "options"}]}. A text field is a fact, a textarea free_text, a select a select with its labels. A cover letter
    field (by its name; by its label only a file field or a textarea) sets letter_field and is no question; a select
    or a text field that mentions a cover letter stays a question. Another file field is a fact named
    "<label> (file upload)"; the CV's keeps its label. A hidden field is left out. The form's own words only: never
    an answer, never a value of the person's record.
    Example: {"label": "Visa needed?", "fields": [{"type": "multi_value_single_select", "values": [{"label": "Yes"},
    {"label": "No"}]}]} -> {"question": "Visa needed?", "kind": "select", "options": ["Yes", "No"]}."""
    asked = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(asked, list):
        return None
    letter, questions = "no", []
    for item in asked:
        if not isinstance(item, dict):
            continue
        fields = [f for f in item.get("fields") or [] if isinstance(f, dict)]
        names = [str(f.get("name") or "") for f in fields]
        label = " ".join(str(item.get("label") or "").split())
        shown = [f for f in fields if f.get("type") != "input_hidden"]
        # By its label, only a file field or a textarea is the letter field: a select or a text field that mentions
        # a cover letter ("Did you attach a cover letter?") is a question like any other.
        takes_letter = any(f.get("type") in ("input_file", "textarea") for f in shown)
        if any(n.startswith("cover_letter") for n in names) or (takes_letter and COVER_LETTER.search(label)):
            letter = "yes"
            continue
        if not shown or not label:
            continue
        if any(f.get("type") == "input_file" for f in shown):
            cv = any(n.startswith("resume") for n in names)
            questions.append({"question": label if cv else f"{label} (file upload)", "kind": "fact", "options": []})
            continue
        kind = GREENHOUSE_KINDS.get(str(shown[0].get("type")), "fact")
        options = [" ".join(str(v.get("label")).split()) for v in shown[0].get("values") or []
                   if isinstance(v, dict) and v.get("label") not in (None, "")] if kind == "select" else []
        questions.append({"question": label, "kind": kind, "options": options})
    return {"open": "yes", "letter_field": letter, "questions": questions} if questions else None


def form(url):
    """A posting's form from its board's public API, or None for a link no route here reads: Greenhouse, the job's
    JSON with ?questions=true (greenhouse_form). Raises when the board does not answer.
    Example: "https://boards.greenhouse.io/acme/jobs/123"."""
    u = urllib.parse.urlparse(str(url or ""))
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    if "greenhouse.io" in host and "jobs" in parts and 0 < parts.index("jobs") < len(parts) - 1:
        board, job = parts[parts.index("jobs") - 1], parts[parts.index("jobs") + 1]
        apis = ["boards-api.greenhouse.io"] + (["boards-api.eu.greenhouse.io"] if ".eu." in host else [])
        for i, api in enumerate(apis):
            try:
                return greenhouse_form(json.loads(get(f"https://{api}/v1/boards/{board}/jobs/{job}?questions=true")))
            except Exception:  # noqa: BLE001 (an EU board may answer only on the EU API)
                if i == len(apis) - 1:
                    raise
    return None


def save_form(folder, job_id, found):
    """Writes a posting's form beside its saved text, as <job id>.questions.json, one question a line (the fit check
    reads the file whole); returns the file's path. Valid JSON whatever the form holds: each key, each value and
    each question is dumped on its own and joined, "questions" last; a form with no other key, or with no question,
    is valid too. Example: a form of two questions and nothing else is four lines."""
    path = os.path.join(folder, f"{job_id}.questions.json")
    dump = lambda value: json.dumps(value, ensure_ascii=False)  # noqa: E731
    asked = found.get("questions")
    rows = ",\n".join(" " + dump(q) for q in (asked if isinstance(asked, list) else []))
    parts = [f"{dump(str(k))}: {dump(v)}" for k, v in found.items() if k != "questions"]
    parts.append('"questions": [\n' + rows + "\n]")
    recordlib.write_file(path, "{" + ", ".join(parts) + "}\n")
    return path


def folder_for(root, job_id, scanned, fixed=""):
    """The job's application folder: its fixed one (fixed: appview.fixed of its row, 0.87.0) first; else the one the
    build's index names (appview.py), else, with no index or one that does not name the job, the folder whose
    overview.md names it (folders(), read once into scanned)."""
    if fixed:
        return fixed
    if "index" not in scanned:
        scanned["index"], problem = av.load_index(root)
        if problem:
            print(av.broken_line(problem), file=sys.stderr)
    found = av.folder_of(root, scanned["index"], job_id)
    if not found and "folders" not in scanned:
        scanned["folders"] = folders(root)
    return found or scanned["folders"].get(job_id, "")


def folders(root):
    """job id -> application folder, from the "Job id" line of every overview.md."""
    out = {}
    for stage in ("approved", "pending", "no-answer", "rejected", "closed", "declined", "not-applied"):
        base = os.path.join(root, stage)
        for name in os.listdir(base) if os.path.isdir(base) else []:
            ov = os.path.join(base, name, "overview.md")
            if os.path.isfile(ov):
                with open(ov, encoding="utf-8-sig") as f:
                    m = re.search(r"^- \*\*Job id:\*\* (\S+)", f.read(), re.M)
                if m:
                    out.setdefault(m.group(1), os.path.join(base, name))
    return out


def main(argv):
    args, options = list(argv), {}
    for flag in ("--env", "--start", "--end", "--text", "--missing"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            options[flag] = args[i + 1]
            del args[i:i + 2]
    force, posting = "--force" in args, "--posting" in args
    ids = [a for a in args if a not in ("--force", "--posting")]
    if not ids and not options.get("--missing") or ids and options.get("--missing"):
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on any code page: a company's letter is never "?" or a fault
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if options.get("--missing"):
        return missing(jsenv.load(options.get("--env"), __file__), options["--missing"])
    read_text = None  # --text: the posting as the session read it in Chrome
    if options.get("--text"):
        if len(ids) != 1:
            sys.exit("--text takes one job id: the file holds one posting's text")
        try:
            with open(options["--text"], encoding="utf-8-sig") as fh:
                read_text = fh.read()
        except (OSError, ValueError) as problem:
            sys.exit(f"--text: {options['--text']} is not readable: {problem}")
        # A posting's text is never JSON (a search file, a tracker: the wrong file) and never shorter than a posting
        # (0.83.0: a search file was taken as the text and ended "only 159 characters found, not saved", exit 0).
        try:
            shape = json.loads(read_text)
        except ValueError:
            shape = None
        if isinstance(shape, (dict, list)):
            sys.exit(f"--text: {options['--text']} is JSON ({'an object' if isinstance(shape, dict) else 'a list'}),"
                     " not a posting's text: nothing saved")
        if len(read_text.strip()) < MIN_TEXT:
            sys.exit(f"--text: {options['--text']} holds {len(read_text.strip())} characters, under {MIN_TEXT}: "
                     "not a posting's text: nothing saved")
    env = jsenv.load(options.get("--env"), __file__)
    st = jobstore.open(env)  # a posting to prepare: the live jobs
    if not posting and st.layout == "new" and av.move_under_way(env, "fetch_jd"):  # 0.87.0: a folder move cut short
        sys.exit(av.move_under_way(env, "fetch_jd"))
    jobs = {j["id"]: (c.get("name", ""), j) for c, j in st.pairs("live") if j.get("id")}  # an id-less row: none
    scanned = {}  # the index, and the folders' overviews when the index does not name a job: each read once
    postings = postings_dir(env)
    d = datetime.date.today()
    fetched = f"{d.day} {d:%b %Y}"
    for job_id in ids:
        archived = st.job(job_id) if job_id not in jobs else None  # by the index (0.78.0); None on the old layout
        if archived is not None:
            jobs[job_id] = (archived.get("company", ""), archived)
        if job_id not in jobs:
            print(job_id, "NOT IN TRACKER")
            continue
        company, job = jobs[job_id]
        if not posting and av.keyed(job, st.layout) and not av.fixed(env.path("APPLICATIONS_DIR"), job, st.layout):
            # 0.87.0: its fixed folder is gone: never a stage folder in its place; the build makes it again
            print(job_id, f"NO FOLDER (its folder {job['folder']} is not there: run build_app_folders.py first)")
            continue
        folder = postings if posting else folder_for(env.path("APPLICATIONS_DIR"), job_id, scanned,
                                                     av.fixed(env.path("APPLICATIONS_DIR"), job, st.layout))
        if not folder:
            print(job_id, "NO FOLDER (run build_app_folders.py first)")
            continue
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, f"{job_id}.md" if posting else "job-description.md")
        if os.path.exists(target) and not force:
            print(job_id, f"kept the existing {os.path.basename(target)} (--force replaces it)")
            continue
        job = st.full(job)  # a split row: its prep is in the detail file
        prep = job.get("prep") or {}
        links = [u for u in (job.get("url"), job.get("apply_url"), prep.get("apply_url")) if u]
        # 0.109.0: a stored link of another scheme (file:///C:/...) is neither read nor handed to Chrome.
        for url in dict.fromkeys(u for u in links if not web.web_link(u)):
            print(job_id, f"left out: {str(url)[:80]} is no web link (http or https)")
        links = [u for u in links if web.web_link(u)]
        head = body = source = ""
        hint = (f"read the posting there in Chrome (get_page_text), write its text to a file, then: fetch_jd.py "
                f"{job_id}{' --posting' if posting else ''} --text <file>")
        if read_text is not None:
            head, body, source, links = "", read_text, (links or ["no link in the tracker"])[0], []
            fetched_how = "read in the person's Chrome"
        else:
            fetched_how = "the posting can change or close later"
        if links and all(chrome_only(u) for u in links):
            # No script reads these pages: no call is made, the session reads them in Chrome.
            print(job_id, f"chrome | {links[0]} | {hint}")
            continue
        closed = []  # the links whose page is no longer the posting (Closed)
        for url in dict.fromkeys(u for u in links if not chrome_only(u)):
            try:
                got_head, got_body = fetch(url)
            except Closed as exc:
                closed.append(f"{url[:80]} ({exc})")
                continue
            except Exception as exc:  # noqa: BLE001 (any network or format error: try the next link)
                print(job_id, "could not read", url[:80], "-", type(exc).__name__, str(exc)[:80])
                continue
            if len(got_body.strip()) > len(body.strip()):
                head, body, source = got_head, got_body, url
            if len(body.strip()) >= MIN_TEXT:  # a page built by scripts gives only its title: then the next link
                break
        if closed and len(body.strip()) < MIN_TEXT:
            # The posting is gone: no Chrome line (its page is no posting either), and a kept copy stays as it is.
            kept = " (the existing " + os.path.basename(target) + " kept)" if os.path.exists(target) else ""
            print(job_id, f"CLOSED: {'; '.join(closed)}: nothing saved{kept}")
            continue
        if not body.strip():
            print(job_id, "FAILED: no link gave the posting text")
        elif len(body.strip()) < MIN_TEXT:
            print(job_id, f"FAILED: only {len(body.strip())} characters found, not saved: read the posting in the "
                          "browser")
        if len(body.strip()) < MIN_TEXT:
            if links:  # a page drawn by script, a refusal, a sign-in: Chrome reads it
                print(job_id, f"chrome | {next((u for u in links if chrome_only(u)), links[0])} | {hint}")
            continue
        start, end = options.get("--start"), options.get("--end")
        body = body[body.find(start):] if start and start in body else body
        body = body[:body.find(end)] if end and end in body else body
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        text = (f"# Job description: {company} - {job.get('title') or prep.get('title') or ''}\n\n"
                f"- **Source:** {source}\n- **Fetched:** {fetched} ({fetched_how})\n"
                + (f"- **Posting data:** {head}\n" if head and not head.startswith("http") else "")
                + f"\n{body}\n")
        recordlib.write_file(target, text)  # a temp file and a replace: a kill leaves the old file whole
        print(job_id, "saved", len(body), "chars ->", os.path.basename(folder))
        if posting:
            # The posting's form beside its text (0.62.0): the fit check copies it in place of fetching the board's
            # API. A form that cannot be read writes no file and stops nothing: the fit check reads it as before.
            for url in dict.fromkeys(u for u in [source] + links if u):
                try:
                    found = form(url)
                except Exception as exc:  # noqa: BLE001 (any network or format error: try the next link)
                    print(job_id, "form not read", url[:80], "-", type(exc).__name__, str(exc)[:80])
                    continue
                if found:
                    save_form(folder, job_id, found)
                    print(job_id, "form saved:", len(found["questions"]), "questions ->", f"{job_id}.questions.json")
                    break


if __name__ == "__main__":
    main(sys.argv[1:])
