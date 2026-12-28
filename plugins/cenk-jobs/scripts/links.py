"""Links and sites: whether two links are one job, and where a job's application signs in."""

import re
import urllib.parse

import jsenv

TRACKING = re.compile(
    r"(?i)utm_\w+|trk\w*|tracking\w*|ref|refid|referrer|src|source|gh_src|mc_\w+|fbclid|gclid|lever-\w+"
)
JOB_BOARD = re.compile(
    r"(?i)^https?://([a-z0-9-]+\.)*(linkedin\.com|indeed\.com|glassdoor\.[a-z.]+|stepstone\.[a-z.]+|infojobs\.net"
    r"|monster\.[a-z.]+)(/|$)"
)
BOARD = re.compile(r"(?i)linkedin|indeed|glassdoor|stepstone|infojobs|monster")
ON_BOARD = re.compile(r"(?i)easy apply|indeed apply")  # the one case where a board's own sign-in is needed
PER_EMPLOYER = re.compile(  # each employer has its own account there
    r"(?i)workday|successfactors|cornerstone|taleo|icims|oracle|phenom|company site|careers site"
)
_PLATFORMS = (  # the first that matches names it
    ("linkedin-easy-apply", r"easy apply"),
    ("greenhouse", r"greenhouse"),
    ("ashby", r"\bashby"),
    ("lever", r"\blever\b"),
    ("workday", r"workday"),
    ("workable", r"\bworkable\b"),
    ("teamtailor", r"team ?tailor"),
    ("smartrecruiters", r"smart ?recruiters"),
    ("recruitee", r"recruitee"),
    ("personio", r"personio"),
    ("bamboohr", r"bamboo ?hr"),
    ("successfactors", r"success ?factors"),
    ("himalayas", r"himalayas"),
    ("indeed", r"\bindeed\b"),
    ("email", r"\be-?mail\b|@"),
    (
        "company-site",
        r"company'?s? (?:own )?(?:careers? )?(?:site|page|website)|careers? (?:site|page)|\bown site\b"
        r"|employer'?s? (?:own )?(?:site|website)",
    ),
    ("linkedin", r"linked ?in"),
)


def platform_key(text):
    """The platform a free text names, "other" when it names none. Example: "LinkedIn to company site" is
    company-site."""
    first = re.split(r"[(;,]", str(text or ""))[0].strip() or str(text or "")
    return next((key for key, words in _PLATFORMS if re.search("(?i)" + words, first)), "other")


def _parts(url):
    try:
        return urllib.parse.urlparse(str(url or "").strip())
    except ValueError:  # "https://[bad/x"
        return urllib.parse.urlparse("")


def site(url):
    """A link's host without www. Example: "boards.example.com"."""
    return _parts(url).netloc.lower().removeprefix("www.")


def _tracks(key, value):
    """A query pair that only tracks the click. Some career sites name the job in ref or src, by its number."""
    return bool(TRACKING.fullmatch(key)) and not (
        key.lower() in ("ref", "src", "source") and re.search(r"\d{3,}", value)
    )


def link_key(url):
    """One key for one job's link, however it was copied. LinkedIn and Indeed jobs go by their number; a route such as
    #/jobs/101 counts, any other fragment does not."""
    parts = _parts(url)
    if not parts.netloc:
        return str(url or "").strip().lower()
    host, query = site(url), urllib.parse.parse_qs(parts.query)
    if "linkedin." in host:
        view = parts.path.partition("/view/")[2].split("/")[0] if "/view/" in parts.path else parts.path
        found = re.findall(r"\d{6,}", view) or query.get("currentJobId")
        if found:
            return "linkedin:" + found[-1]
    if "indeed." in host and (query.get("jk") or query.get("vjk")):
        return "indeed:" + (query.get("jk") or query.get("vjk"))[0]
    kept = sorted((k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not _tracks(k, v))
    route = parts.fragment.split("?", 1)[0].rstrip("/")
    route = "#" + route if route.startswith(("/", "!/")) and route.removeprefix("!").strip("/") else ""
    return host + parts.path.rstrip("/").lower() + ("?" + urllib.parse.urlencode(kept) if kept else "") + route


def every_link(job):
    """Every address a job is known by."""
    return [u for u in (job.get("url"), job.get("apply_url"), *(job.get("other_urls") or [])) if u]


def job_links(job):
    links = (job.get("apply_url"), (job.get("prep") or {}).get("apply_url"), job.get("url"))
    return [link for link in links if link]


def workday_host(*texts):
    """The employer's own Workday host among links or names, "" when none. On the shared myworkdaysite.com the employer
    is part of the path. Example: "acme.wd5.myworkdayjobs.com", "wd5.myworkdaysite.com/acme"."""
    for text in (str(t or "") for t in texts):
        link = text if "://" in text else "https://" + (text.split() or [""])[-1]
        host = site(link)
        if re.search(r"\.myworkdayjobs\.com$|^[^.]+\.wd\d+\.myworkdaysite\.com$", host):
            return host
        if host.endswith(".myworkdaysite.com"):
            path = [p.lower() for p in _parts(link).path.split("/") if p]
            tenant = path[path.index("recruiting") + 1] if "recruiting" in path[:-1] else ""
            tenant = tenant or (path[0] if path and "://" not in text else "")
            if tenant:
                return f"{host}/{tenant}"
    return ""


def login_of(job):
    """The name of the sign-in a job's application needs. Example: "Workday · Acme"; "" for a job board that only sends
    on to the employer's site."""
    waits = job.get("waits_on") or {}
    if waits.get("login") or job.get("login"):
        return waits.get("login") or job["login"]
    platform = job.get("platform") or (job.get("prep") or {}).get("platform") or ""
    platform = re.split(r"[(;,]", platform)[0].strip()
    employer = str(job.get("employer") or "").split(" (")[0].strip()
    if platform and PER_EMPLOYER.search(platform):
        shared = re.search(r"(?i)company site|careers site", platform)
        return f"{'company site' if shared else platform} · {employer}"
    host = workday_host(*job_links(job), platform)
    if host:
        return f"Workday · {employer}" if employer else host
    name = platform or site((job_links(job) or [""])[0])
    return "" if BOARD.search(name) and not ON_BOARD.search(platform) else name


def site_key(login):
    """One key for one site, however its sign-in is named: a job board by the board's name, any other by its own.
    "Workday · Monster Energy" is that employer's site, not the board Monster."""
    name = str(login.get("name") or login.get("id") or "")
    head = name.split("·")[0]
    board = BOARD.search(head) if not ("·" in name and PER_EMPLOYER.search(head)) else None
    return board.group(0).lower() if board else jsenv.low(name.strip()) or site(login.get("link"))


def sign_in_link(job, login=""):
    """Where the person signs in for a job: the employer's own page, never a job board's, unless the board's own form is
    the way to apply. "" when the records hold no such link."""
    prep = job.get("prep") or {}
    links = (job.get("apply_url"), prep.get("apply_url"), *(job.get("other_urls") or []), job.get("url"))
    links = [link for link in links if link]
    if not BOARD.search(login or ""):
        own = [link for link in links if not JOB_BOARD.search(link)]
        links = own or ([] if PER_EMPLOYER.search(login or "") else links)
    return links[0] if links else ""
