"""Where postings come from: each source's list pages, what an answer of it says, and one posting's own page.

    for page in pages(search, words):                  # a search is a row of apply/searches.json
        answer = reader.read(page, search, oldest)     # reader: Web(), or Folder(<dir>) where the shell has no network
Both readers answer the same: postings (posting.Posting), and what was not read of the page. LinkedIn is no source here:
no script opens it (linkedin.py).
"""

import collections
import dataclasses
import datetime
import html
import json
import os
import re
import urllib.parse

import jsenv
import web
from posting import Posting, day, requisition

BOARDS = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable")  # one employer's, with every open posting
FEEDS = ("remoterocketship", "himalayas-search", "jobicy")  # many employers', remote jobs only
SEARCHING = (
    "linkedin",
    "remoterocketship",
    "himalayas-search",
)  # asked for the search's words; the others are filtered
SOURCES = (*BOARDS, *FEEDS, "linkedin")
ADDRESS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{board}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{board}",
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{board}/postings?limit=100&offset=0",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{board}",
    # The 20 newest of a title in a country. An unknown title gives the country's list of every job (Generic).
    "remoterocketship": "https://www.remoterocketship.com/country/{board}/jobs/{term}",
    "himalayas-search": "https://himalayas.app/jobs/api/search?q={term}&country={board}&sort=recent",
    "jobicy": "https://jobicy.com/api/v2/remote-jobs?count=100&geo={term}",
}
EU = {"greenhouse": ("boards-api.", "boards-api.eu."), "lever": ("api.", "api.eu.")}  # region=eu: another host
JOBICY_PLACES = ("europe", "emea", "anywhere")
BOARD_LINK = (
    ("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?:embed/job_app\?for=)?([\w-]+)"),
    ("lever", r"jobs(?:\.eu)?\.lever\.co/([\w-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/((?:[\w.-]|%[0-9A-Fa-f]{2})+)"),
    ("smartrecruiters", r"jobs\.smartrecruiters\.com/([\w-]+)"),
    ("workable", r"apply\.workable\.com/([\w-]+)"),
)
MIN_TEXT = 300  # characters: less is a page's title or menu, never a posting
STALE_DAYS = 14  # a web reader's stored copy older than this is no reading
MORE_PAGES = {"himalayas-search": 3, "smartrecruiters": 20}


def words_of(text):
    """The terms of a comma-separated setting. Example: "Tech Lead, java" is ["tech lead", "java"]."""
    return [jsenv.low(t.strip()) for t in str(text or "").split(",") if t.strip()]


def board_of(url):
    """(source, board, region) of a job's link on a board read here, None for another. Example:
    "https://jobs.ashbyhq.com/Acme%20Labs/<id>" is ("ashby", "Acme Labs", "")."""
    for source, pattern in BOARD_LINK:
        found = re.search(pattern, url or "", re.I)
        if found and found[1].lower() not in ("api", "embed", "j", "jobs"):
            return source, urllib.parse.unquote(found[1]), "eu" if ".eu." in found[0].lower() else ""
    return None


# --- the pages of a search ---


@dataclasses.dataclass(frozen=True)
class Page:
    key: str  # one address, one key: two searches that share a page share its answer
    url: str
    term: str = ""  # the search term it is the page of


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", jsenv.plain(text)).strip("-")


def pages(search, words):
    """The first pages of a search, one a term where the source is asked for terms. A board is one page, whatever the
    case its name is written in."""
    source, board = search["source"], str(search.get("board") or "")
    address = ADDRESS[source]
    if source in BOARDS:
        if search.get("region") == "eu" and source in EU:
            address = address.replace(*EU[source])
        return [Page(f"{source}-{board}".lower(), address.format(board=urllib.parse.quote(board)))]
    if source == "jobicy":
        urls = [(address.format(term=place), "") for place in words_of(search.get("place")) or JOBICY_PLACES]
        tags = [(f"&tag={urllib.parse.quote(tag)}", tag) for tag in words_of(search.get("tag"))] or [
            ("&industry=dev", "")
        ]
        urls = [(url + more, tag) for url, _ in urls for more, tag in tags]
    elif source == "remoterocketship":
        stack = "?techStack=" + urllib.parse.quote(search["tech"]) if search.get("tech") else ""
        urls = [(address.format(board=urllib.parse.quote(board.lower()), term=slug(w)) + stack, w) for w in words]
    else:
        urls = [(address.format(board=urllib.parse.quote(board), term=urllib.parse.quote(w)), w) for w in words]
    path = (urllib.parse.unquote(re.sub(r"^https?://[^/]+/", "", url)) for url, _ in urls)
    found = [Page(f"{source}-{slug(p)}", url, term) for p, (url, term) in zip(path, urls, strict=True)]
    return list({page.key: page for page in reversed(found)}.values())[::-1]


def employer_of(search):
    """The employer of a board's postings: as the search names it, else its site without "jobs" or "(ashby)"."""
    site = re.sub(r"(?i)\s*\((?:" + "|".join(BOARDS) + r")\)\s*$", "", search.get("site") or "")
    return search.get("employer") or re.sub(r"(?i)[\s-]+(jobs|careers|career site|careers page)$", "", site).strip()


# --- what an answer says ---


class Generic(ValueError):
    """The source has no page for this title and answered with its general list."""


def joined(*parts):
    return ", ".join(str(p) for p in parts if p)


def text_of(*markup):
    text = web.to_text("\n".join(str(m) for m in markup if m))
    return text if len(text) >= MIN_TEXT else ""


def greenhouse(j, employer):
    place = (j.get("location") or {}).get("name", "")
    offices = [o.get("location") for o in j.get("offices") or []]
    return Posting(
        *(j["title"], employer, j["absolute_url"], [p for p in dict.fromkeys([place, *offices]) if p]),
        date=day(j.get("first_published") or j.get("updated_at")),
        text=text_of(html.unescape(j.get("content") or "")),
        numbers=[f"greenhouse-job:{j.get('internal_job_id')}"] * bool(j.get("internal_job_id"))
        + requisition(j.get("requisition_id")),
    )


def lever(j, employer):
    kinds = j.get("categories") or {}
    lists = "".join(f"<h3>{x.get('text')}</h3><ul>{x.get('content') or ''}</ul>" for x in j.get("lists") or [])
    return Posting(
        *(j["text"], employer, j["hostedUrl"]),
        [p for p in dict.fromkeys([kinds.get("location"), *(kinds.get("allLocations") or [])]) if p],
        remote=str(j.get("workplaceType")).lower() == "remote" or None,
        date=day(j.get("createdAt")),
        text=text_of(j.get("description"), lists, j.get("additional")),
    )


def ashby(j, employer):
    more = [x.get("location") for x in j.get("secondaryLocations") or []]
    return Posting(
        *(j["title"], employer, j["jobUrl"], [p for p in dict.fromkeys([j.get("location"), *more]) if p]),
        remote=bool(j.get("isRemote")) or str(j.get("workplaceType")).lower() == "remote" or None,
        date=day(j.get("publishedAt")),
        text=text_of(j.get("descriptionHtml") or j.get("descriptionPlain")),
    )


def smartrecruiters(j, employer, board=""):
    where, sections = j.get("location") or {}, ((j.get("jobAd") or {}).get("sections") or {}).values()
    return Posting(
        *(j["name"], (j.get("company") or {}).get("name") or employer),
        *(f"https://jobs.smartrecruiters.com/{board}/{j['id']}", [joined(where.get("city"), where.get("country"))]),
        remote=bool(where.get("remote")) or None,
        date=day(j.get("releasedDate")),
        text=text_of(*(f"<h3>{s.get('title')}</h3>{s['text']}" for s in sections if s.get("text"))),
        numbers=requisition(j.get("refNumber")),
    )


def workable(j, employer):
    return Posting(
        *(j["title"], employer, j.get("url") or j["shortlink"], [joined(j.get("city"), j.get("country"))]),
        remote=bool(j.get("telecommuting")) or None,
        date=day(j.get("published_on")),
    )


def remoterocketship(j):
    where = joined(*(j.get("locationCountries") or [])) or j.get("location") or ""
    return Posting(
        *(j["roleTitle"], (j.get("company") or {}).get("name", ""), j["url"], [where] if where else []),
        remote=j.get("locationType", "remote") == "remote",
        date=day(j.get("created_at")),
    )


def himalayas(j):
    link, ends = j.get("applicationLink") or j["guid"], j.get("expiryDate")
    return Posting(
        *(j["title"], j.get("companyName", ""), link, [joined(*(j.get("locationRestrictions") or [])) or "Worldwide"]),
        remote=True,
        date=day(j.get("pubDate")),
        text=text_of(j.get("description")),
        ends=day(ends),
    )


def jobicy(j):
    return Posting(
        *(j["jobTitle"], j.get("companyName", ""), j["url"], [j["jobGeo"]] if j.get("jobGeo") else []),
        remote=True,
        date=day(j.get("pubDate")),
        text=text_of(j.get("jobDescription")),  # jobExcerpt is a summary
    )


def parse(search, text):
    """The postings of one answer in the source's own words. Another shape is a ValueError, KeyError or TypeError."""
    source, employer = search["source"], employer_of(search)
    if source == "remoterocketship":
        data = json.loads(re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>|$', text)[1] or "null")
        if "query" in data and not data["query"].get("jobsInput"):
            raise Generic("no page for this title")
        return [
            remoterocketship(j) for j in data["props"]["pageProps"]["initialJobOpenings"] if not j.get("dateDeleted")
        ]
    data = json.loads(text)
    if source == "smartrecruiters":
        return [smartrecruiters(j, employer, search["board"]) for j in data["content"]]
    if source == "ashby":
        return [ashby(j, employer) for j in data["jobs"] if j.get("isListed", True)]
    if source == "workable":
        return [workable(j, employer) for j in data["jobs"]]
    if source == "greenhouse":
        return [greenhouse(j, employer) for j in data["jobs"]]
    if source == "lever":
        return [lever(j, employer) for j in data]
    return [{"himalayas-search": himalayas, "jobicy": jobicy}[source](j) for j in data["jobs"]]


def of_lines(search, lines):
    """The postings an agent copied from a page, a line each, with tabs: title, employer, place, others (; between),
    remote (yes, no, or nothing), day, link, the employer's own page of it (or nothing)."""
    out = []
    for cells in ([c.strip() for c in line.split("\t")] for line in lines):
        if len(cells) < 7 or not cells[0] or not web.web_link(cells[6]):
            continue
        name, employer, place, others, remote, posted, link, *own = cells
        feed = search["source"] in FEEDS
        says = {"yes": True, "no": False if feed else None}.get(remote.lower(), feed or None)
        named = [p for p in dict.fromkeys([place, *(o.strip() for o in others.split(";"))]) if p]
        apply_url = own[0] if own and web.web_link(own[0]) and own[0] != link else ""
        out.append(Posting(name, employer or employer_of(search), link, named, says, day(posted), apply_url=apply_url))
    return out


# --- the two readers ---


@dataclasses.dataclass
class Answer:
    postings: list
    lack: str = ""  # what of the page was not read, in words; "" when it was read whole
    kind: str = ""  # gone: no such page; refused: too many requests; copy: only an old or a cut copy; fail; chrome


class Web:
    """Reads the pages from the web, each once a run."""

    def __init__(self):
        self.held = {}

    def read(self, page, search, oldest):
        if page.key not in self.held:
            self.held[page.key] = self._read(page.url, search, oldest)
        return self.held[page.key]

    def _read(self, url, search, oldest):
        out, n = Answer([]), 1
        while url:
            try:
                text = web.get(url)[0]
                new = parse(search, text)
            except Generic as fault:
                return Answer([], str(fault), "gone")
            except OSError as fault:
                kind = {404: "gone", 429: "refused"}.get(getattr(fault, "code", 0), "fail")
                out.lack, out.kind = (
                    web.why(fault),
                    kind if not out.postings else "refused" if kind == "refused" else "fail",
                )
                break
            except (ValueError, KeyError, TypeError, AttributeError) as fault:
                out.lack, out.kind = f"not the source's answer ({type(fault).__name__})", "fail"
                break
            out.postings += new
            url, n = further(search["source"], url, text, new, oldest), n + 1
            if url and n > MORE_PAGES[search["source"]]:
                break
        return out


def further(source, url, text, postings, oldest):
    """The next page of an answer, "" for none: SmartRecruiters' until its total, a Himalayas search's while they
    are new enough."""
    if source == "smartrecruiters":
        at = int(re.search(r"offset=(\d+)", url)[1]) + 100
        return re.sub(r"offset=\d+", f"offset={at}", url) if at < int(json.loads(text).get("totalFound") or 0) else ""
    if source == "himalayas-search" and postings and min(p.date for p in postings) >= oldest:
        first, _, n = url.partition("&page=")
        return f"{first}&page={int(n or 1) + 1}"
    return ""


class Folder:
    """Reads the pages others read, <dir>/<page key>: .json, a source's own answer; .tsv, an agent's lines (of_lines)
    under a first line "#ok <day>", "#cut <day>" (its end is missing) or "#fail <why>", the day the copy was made."""

    def __init__(self, folder):
        self.folder = folder

    def read(self, page, search, oldest):
        try:
            return self._read(page, search)
        except FileNotFoundError:
            return Answer([], "no file", "fail")
        except Generic as fault:
            return Answer([], str(fault), "gone")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as fault:
            return Answer([], f"not the source's answer ({type(fault).__name__})", "fail")

    def _read(self, page, search):
        file = os.path.join(self.folder, page.key)
        if os.path.isfile(file + ".json"):
            with open(file + ".json", encoding="utf-8-sig") as f:
                return Answer(parse(search, f.read()))
        with open(file + ".tsv", encoding="utf-8-sig") as f:
            head, *lines = f.read().splitlines() or [""]
        mark, _, note = head.partition(" ")
        note = note.strip()
        if mark not in ("#ok", "#cut"):
            return Answer([], note[:80] or "no #ok line", "gone" if re.search(r"\b404\b", note) else "fail")
        if day(note) and day(note) < (datetime.date.today() - datetime.timedelta(days=STALE_DAYS)).isoformat():
            return Answer([], "too old a stored copy", "copy")
        cut = mark == "#cut"
        return Answer(of_lines(search, lines), "its end was cut" if cut else "", "copy" if cut else "")


def read(search, words, reader, oldest):
    """(postings, {kind: [what was not read of each page]}) of one search. Each posting knows the term it came by."""
    out, lacks = [], collections.defaultdict(list)
    for page in pages(search, words):
        answer = reader.read(page, search, oldest)
        for p in answer.postings:
            p.term = p.term or page.term
            if search["source"] == "remoterocketship":
                p.listed_in = p.listed_in or str(search["board"]).replace("-", " ").title()
        out += answer.postings
        if answer.lack:
            lacks[answer.kind].append((page, answer.lack))
        if answer.kind == "refused":
            break
    return out, lacks
