"""One posting, the same whatever source it came from, and what identifies it: its id, its number, its title's words.

Posting("Backend Engineer", "Acme", "https://jobs.lever.co/acme/<uuid>", ["Rome, Italy"], remote=True)
"""

import dataclasses
import datetime
import hashlib
import re
import unicodedata

import jsenv
import links
import places


@dataclasses.dataclass
class Posting:
    title: str
    employer: str
    url: str  # its page at the source
    places: list = dataclasses.field(default_factory=list)  # as the source names them, its main one first
    remote: bool | None = None  # True and False: the source says so; None: it does not say
    date: str = ""
    text: str = ""
    apply_url: str = ""  # the employer's own page of it, when the source names another one
    ends: str = ""
    numbers: list = dataclasses.field(default_factory=list)  # the employer's own: "greenhouse-job:12", "req:r-7"
    fit: bool = False  # a LinkedIn reader read the whole text and called it one of the person's roles
    # what the search adds
    listed_in: str = ""  # the country whose list named it: its place when it names none itself
    id: str = ""
    found_by: str = ""  # "script:<source>:<board>", "agent:<source>", "person"
    search: str = ""
    term: str = ""
    unclear: bool = False  # nothing says where it hires: the model stage reads it
    job: dict | None = None  # its record, for a job found in an earlier run

    @property
    def links(self):
        return [u for u in (self.url, self.apply_url) if u]

    @property
    def labels(self):
        """Its places as they are judged and shown, a remote one saying so. An office job keeps no bare region beside
        its city: "Rome" with a second place "Europe" is a job in Rome."""
        if self.remote:
            named = self.places or [self.listed_in] * bool(self.listed_in)
            return [p if "remote" in places.english(p) else f"Remote - {p}" for p in named] or ["Remote"]
        if self.remote is False:
            return [p if places.mode_key(p) != "unknown" else f"{p} (Hybrid)" for p in self.places]
        first = self.places[:1]
        return first + [p for p in self.places[1:] if places.is_remote(first[0]) or not places.is_remote(p)]


def one_each(found):
    """The postings, each link once: the first one found, with what the others say that it does not."""
    out = {}
    for p in found:
        held = out.setdefault(links.link_key(p.url), p)
        for key in ("places", "date", "text", "apply_url", "ends"):
            setattr(held, key, getattr(held, key) or getattr(p, key))
    return list(out.values())


def of_job(job_id, job):
    """A found job of an earlier run, as the posting it was."""
    found = job.get("found") or {}
    return Posting(
        title=job["title"],
        employer=job["employer"],
        url=job.get("url", ""),
        places=[job["location"]] if job.get("location") else [],
        date=job.get("posted", ""),
        apply_url=job.get("apply_url", ""),
        ends=job.get("ends", ""),
        fit=bool((job.get("stage_answers") or {}).get("reader_fit")),
        id=job_id,
        found_by=found.get("by", ""),
        search=found.get("search", ""),
        term=found.get("term", ""),
        job=job,
    )


def new_id(url, taken):
    """A posting's job id: "P" and the first hex digits of its link's sha1, 8 or more, none of the taken ones."""
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return next(i for i in (f"P{digest[:n]}" for n in range(8, 41, 2)) if i not in taken)


def day(value):
    """A day as YYYY-MM-DD from an ISO text, seconds or milliseconds; "" for anything else."""
    if isinstance(value, (int, float)):
        seconds = value if value < 1e11 else value / 1000
        try:
            return datetime.datetime.fromtimestamp(seconds, datetime.UTC).date().isoformat()
        except (OverflowError, OSError, ValueError):
            return ""
    return (re.match(r"\d{4}-\d{2}-\d{2}|", str(value or "")))[0]


# --- its number ---

_UUID = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
VACANCY = (  # a hiring system's own number of a job, wherever its link is shown
    ("greenhouse", re.compile(r"(?i)greenhouse\.io/(?:embed/job_app\?(?:[^#]*&)?token=|[^/?#]+/jobs/)(\d{4,})")),
    ("greenhouse", re.compile(r"(?i)[?&]gh_jid=(\d{4,})")),
    ("lever", re.compile(rf"(?i)\blever\.co/[^/?#]+/({_UUID})")),
    ("workable", re.compile(r"(?i)apply\.workable\.com/(?:[^/?#]+/)?j/([0-9a-z]{8,12})(?![0-9a-z])")),
    ("ashby", re.compile(rf"(?i)ashbyhq\.com/[^/?#]+/({_UUID})")),
)
JOB_KEY = re.compile(  # a query key that names a posting; a department's number is no job's
    r"(?i)(?:^|&)(?:(?:career_)?(?:job|offer|vacancy|posting|position|req|requisition|opening)[a-z_-]*"
    r"|[a-z]*jobid|id|jid|pid|jk|ref)=[^&]*\d{5,}"
)


def number(url):
    """The job number a link names, "" for none. A hiring system's own: "greenhouse:4567890"; else the page's address
    when it holds a number: "page:acme.example/careers/job/1234567"."""
    for system, pattern in VACANCY:
        found = pattern.search(str(url or ""))
        if found:
            return f"{system}:{found[1].lower()}"
    key = links.link_key(url)
    path, _, query = key.partition("?")
    folder, _, last = path.rpartition("/")
    of_employer = re.search(r"/(company|companies|employers?)$", folder)
    numbered = key.startswith(("linkedin:", "indeed:")) or folder and re.search(r"\d{5,}", last) and not of_employer
    return "page:" + key if numbered or JOB_KEY.search(query) else ""


def requisition(value):
    """The employer's own number of a role, which counts only within that employer. Example: "R-7" is "req:r-7"."""
    text = " ".join(jsenv.low(value or "").split())[:60]
    return [f"req:{text}"] if any(c.isdigit() for c in text) else []


# --- its title ---

_TAG = r"(?:divers[e]?|div|[mfwdxh])"
GENDER = re.compile(rf"(?i)\(?\b{_TAG}(?:\s*/\s*{_TAG}){{1,3}}\b\)?|\ball genders\b")
FILLER = frozenset("and the of for in at a an to with stack remote hybrid onsite on site".split())


def title_key(title, *labels):
    """A title as a set of words: no case, order, gender tag, work mode or place of its labels; its level counts.
    Example: "Senior Software Engineer (m/f/d)" is "Software Engineer - Senior, Rome" at "Rome, Italy"."""
    text = "".join(  # letters of any script with their marks, digits, and the signs of C++ and C#
        c if c in "+#" or unicodedata.category(c)[0] in "LMN" else " "
        for c in places.english(GENDER.sub(" ", str(title or "")))
    )
    here = {w for label in labels for w in re.findall(r"\w+", places.english(label))}
    whole = frozenset(text.split()) - FILLER
    return whole - here or whole
