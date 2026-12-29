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
from places import terms
from posting import Posting, day, requisition

BOARDS = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable")  # one employer's, with every open posting
FEEDS = ("remoterocketship", "himalayas-search", "jobicy")  # many employers', remote jobs only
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
    source, board, address = search["source"], str(search.get("board") or ""), ADDRESS[search["source"]]
    if source in BOARDS:
        if search.get("region") == "eu" and source in EU:
            address = address.replace(*EU[source])
        return [Page(f"{source}-{board}".lower(), address.format(board=urllib.parse.quote(board)))]
    found = {}
    for url, term in feed_addresses(search, address, board, words):
        path = urllib.parse.unquote(url.split("/", 3)[3]).replace("+", " plus ").replace("#", " sharp ")
        page = Page(f"{source}-{slug(path)}", url, term)
        found.setdefault(page.key, page)
    return list(found.values())


def feed_addresses(search, address, board, words):
    """(address, its term) of each first page of a feed's search."""
    if search["source"] == "jobicy":  # asked by place and tag, never by title
        tags = [(f"&tag={urllib.parse.quote(tag)}", tag) for tag in terms(search.get("tag"))]
        for place in terms(search.get("place")) or JOBICY_PLACES:
            for more, tag in tags or [("&industry=dev", "")]:
                yield address.format(term=place) + more, tag
    elif search["source"] == "remoterocketship":
        tech = str(search.get("tech") or "")
        for word in words:  # the site heeds techStack only on the page of that very title
            stack = "?techStack=" + urllib.parse.quote(tech) if tech and slug(tech) == slug(word) else ""
            yield address.format(board=urllib.parse.quote(board.lower()), term=slug(word)) + stack, word
    else:
        for word in words:
            yield address.format(board=urllib.parse.quote(board), term=urllib.parse.quote(word)), word


def employer_of(search):
    """The employer of a board's postings: as the search names it, else its site without "jobs" or "(ashby)"."""
    site = re.sub(r"(?i)\s*\((?:" + "|".join(BOARDS) + r")\)\s*$", "", search.get("site") or "")
    return search.get("employer") or re.sub(r"(?i)[\s-]+(jobs|careers|career site|careers page)$", "", site).strip()


# --- what an answer says ---


class Generic(ValueError):
    """The source has no page for this title and answered with its general list."""


def joined(*parts):
    return ", ".join(str(p) for p in parts if p)


def each(*names):
    """The names that say something, each once, in order."""
    return [name for name in dict.fromkeys(names) if name]


def text_of(*markup):
    text = web.to_text("\n".join(str(m) for m in markup if m))
    return text if len(text) >= MIN_TEXT else ""


def greenhouse(j, employer):
    own = [f"greenhouse-job:{j['internal_job_id']}"] if j.get("internal_job_id") else []
    return Posting(
        title=j["title"],
        employer=employer,
        url=j["absolute_url"],
        places=each((j.get("location") or {}).get("name"), *(o.get("location") for o in j.get("offices") or [])),
        date=day(j.get("first_published") or j.get("updated_at")),
        text=text_of(html.unescape(j.get("content") or "")),
        numbers=own + requisition(j.get("requisition_id")),
    )


def lever(j, employer):
    kinds = j.get("categories") or {}
    lists = "".join(f"<h3>{x.get('text')}</h3><ul>{x.get('content') or ''}</ul>" for x in j.get("lists") or [])
    return Posting(
        title=j["text"],
        employer=employer,
        url=j["hostedUrl"],
        places=each(kinds.get("location"), *(kinds.get("allLocations") or [])),
        remote=str(j.get("workplaceType")).lower() == "remote" or None,
        date=day(j.get("createdAt")),
        text=text_of(j.get("description"), lists, j.get("additional")),
    )


def ashby(j, employer):
    return Posting(
        title=j["title"],
        employer=employer,
        url=j["jobUrl"],
        places=each(j.get("location"), *(x.get("location") for x in j.get("secondaryLocations") or [])),
        remote=bool(j.get("isRemote")) or str(j.get("workplaceType")).lower() == "remote" or None,
        date=day(j.get("publishedAt")),
        text=text_of(j.get("descriptionHtml") or j.get("descriptionPlain")),
    )


def smartrecruiters(j, employer, board=""):
    where, sections = j.get("location") or {}, ((j.get("jobAd") or {}).get("sections") or {}).values()
    return Posting(
        title=j["name"],
        employer=(j.get("company") or {}).get("name") or employer,
        url=f"https://jobs.smartrecruiters.com/{board}/{j['id']}",
        places=[joined(where.get("city"), where.get("country"))],
        remote=bool(where.get("remote")) or None,
        date=day(j.get("releasedDate")),
        text=text_of(*(f"<h3>{s.get('title')}</h3>{s['text']}" for s in sections if s.get("text"))),
        numbers=requisition(j.get("refNumber")),
    )


def workable(j, employer):
    return Posting(
        title=j["title"],
        employer=employer,
        url=j.get("url") or j["shortlink"],
        places=[joined(j.get("city"), j.get("country"))],
        remote=bool(j.get("telecommuting")) or None,
        date=day(j.get("published_on")),
    )


def remoterocketship(j):
    return Posting(
        title=j["roleTitle"],
        employer=(j.get("company") or {}).get("name", ""),
        url=j["url"],
        places=each(joined(*(j.get("locationCountries") or [])) or j.get("location")),
        remote=j.get("locationType", "remote") == "remote",
        date=day(j.get("created_at")),
    )


def himalayas(j):
    return Posting(
        title=j["title"],
        employer=j.get("companyName", ""),
        url=j.get("applicationLink") or j["guid"],
        places=[joined(*(j.get("locationRestrictions") or [])) or "Worldwide"],
        remote=True,
        date=day(j.get("pubDate")),
        text=text_of(j.get("description")),
        ends=day(j.get("expiryDate")),
    )


def jobicy(j):
    return Posting(
        title=j["jobTitle"],
        employer=j.get("companyName", ""),
        url=j["url"],
        places=each(j.get("jobGeo")),
        remote=True,
        date=day(j.get("pubDate")),
        text=text_of(j.get("jobDescription")),  # jobExcerpt is a summary
    )


def parse(search, text):
    """The postings of one answer in the source's own words. Another shape is a ValueError, KeyError or TypeError."""
    source, employer = search["source"], employer_of(search)
    if source == "remoterocketship":  # a web page: its data is in a script of it
        data = json.loads(re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>|$', text)[1] or "null")
        if "query" in data and not data["query"].get("jobsInput"):
            raise Generic("no page for this title")
        listed = data["props"]["pageProps"]["initialJobOpenings"]
        return [remoterocketship(j) for j in listed if not j.get("dateDeleted")]
    data = json.loads(text)
    if source == "lever":
        return [lever(j, employer) for j in data]
    if source == "smartrecruiters":
        return [smartrecruiters(j, employer, search["board"]) for j in data["content"]]
    if source == "ashby":
        return [ashby(j, employer) for j in data["jobs"] if j.get("isListed", True)]
    if source == "greenhouse":
        return [greenhouse(j, employer) for j in data["jobs"]]
    if source == "workable":
        return [workable(j, employer) for j in data["jobs"]]
    if source == "himalayas-search":
        return [himalayas(j) for j in data["jobs"]]
    return [jobicy(j) for j in data["jobs"]]


def of_lines(search, lines):
    """The postings an agent copied from a page, a line each, with tabs: title, employer, place, others (; between),
    remote (yes, no, or nothing), day, link, the employer's own page of it (or nothing)."""
    out, feed = [], search["source"] in FEEDS
    for cells in ([c.strip() for c in line.split("\t")] for line in lines):
        if len(cells) < 7 or not cells[0] or not web.web_link(cells[6]):
            continue
        title, employer, place, others, remote, posted, link, *more = cells
        own = more[0] if more else ""
        # A feed lists remote jobs. On a board only a "yes" says something: a "no" may be an empty field of its page.
        works = {"yes": True, "no": False if feed else None}.get(remote.lower(), feed or None)
        out.append(
            Posting(
                title=title,
                employer=employer or employer_of(search),
                url=link,
                places=each(place, *(other.strip() for other in others.split(";"))),
                remote=works,
                date=day(posted),
                apply_url=own if web.web_link(own) and own != link else "",
            )
        )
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
        key = (page.key, oldest)  # a search that looks further back reads more of a feed
        if key not in self.held:
            self.held[key] = self._read(page.url, search, oldest)
        return self.held[key]

    def _read(self, url, search, oldest):
        """The page and the ones after it. One that fails ends the reading, and what came before it is kept."""
        found = []
        for _ in range(MORE_PAGES.get(search["source"], 1)):
            try:
                text = web.get(url)[0]
                new = parse(search, text)
            except Generic as fault:
                return Answer([], str(fault), "gone")
            except OSError as fault:
                code = getattr(fault, "code", 0)
                kind = "refused" if code == 429 else "gone" if code == 404 and not found else "fail"
                return Answer(found, web.why(fault), kind)
            except (ValueError, KeyError, TypeError, AttributeError) as fault:
                return Answer(found, f"not the source's answer ({type(fault).__name__})", "fail")
            found += new
            url = further(search["source"], url, text, new, oldest)
            if not url:
                break
        return Answer(found)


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
                p.listed_in = str(search["board"]).replace("-", " ").title()
        out += answer.postings
        if answer.lack:
            lacks[answer.kind].append((page, answer.lack))
        if answer.kind == "refused":
            break
    return out, lacks
