"""What the offer check (offers.py) and the saved searches compare jobs by: a vacancy's number in its link, the
title's words, the employer's keys; whether a skip was the fit check's; and the pairs of sent jobs that are one offer.

A module, no command of its own (0.102.0: its list of postings whose employer and title match a job applied to is
gone; offers.py decides, by the job number, the place, the team and the text too).
vacancy_id: the hiring system's own id in a link (Greenhouse, Lever, Workable, Ashby). Example:
"boards.greenhouse.io/acme/jobs/4567" and "acme.example/careers?gh_jid=4567" name one vacancy.
title_key: the title as a set of words: case, word order, punctuation and gender tags such as "(m/f/d)" do not count;
seniority words do. Example: "Senior Software Engineer (m/f/d)" is "Software Engineer - Senior", not "Staff Software
Engineer".
employer_keys: the lookup keys (employerlib.keys: legal forms and brackets dropped, each bracket part a key of its
own) with the person's saved names (names.json aliases).
fit_skip: read from the row's own reason code, else its own note (trackerlib.is_fit_note), and dated by its last
history row (the row's own "date" is the posting's); a split tracker's summary row, which holds no history, reads it
through the store's full.
"""
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
from trackerlib import DETAILS, FIT_CODES, is_fit_note, reason_code  # noqa: E402

FIT_CACHE_DAYS = 30  # a waiting job's stage_answers this recent are not asked again (collect_postings.py)
# The reason codes of a fit skip (0.67.0): a row with one counts as one, a row with another code does not; a row
# with no code, or one this plugin does not know, counts when its note starts "fit:", as before.
FIT_SKIP_CODES = FIT_CODES + ("pay-band",)
# A hiring system's own id of a vacancy, wherever its link is shown: (system, pattern with the id as group 1).
VACANCY = (
    ("greenhouse", re.compile(r"(?i)greenhouse\.io/(?:embed/job_app\?(?:[^#]*&)?token=|[^/?#]+/jobs/)(\d{4,})")),
    ("greenhouse", re.compile(r"(?i)[?&]gh_jid=(\d{4,})")),
    ("lever", re.compile(r"(?i)\blever\.co/[^/?#]+/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")),
    ("workable", re.compile(r"(?i)apply\.workable\.com/(?:[^/?#]+/)?j/([0-9a-z]{8,12})(?![0-9a-z])")),
    ("ashby", re.compile(r"(?i)ashbyhq\.com/[^/?#]+/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")),
)
# Two to four parts, each a letter or "div"/"divers"/"diverse": "(m/f/d)", "(m/w/div)", "(f/m/x/d)" (0.101.0).
_TAG_PART = r"(?:divers[e]?|div|[mfwdx])"
TAGS = re.compile(rf"(?i)\(?\b{_TAG_PART}(?:\s*/\s*{_TAG_PART}){{1,3}}\b\)?|\ball genders\b")
# "stack" names nothing of the role: "Engineering Manager (Java/Kotlin Stack)" and "Engineering Manager (Java/Kotlin)"
# are the same job under two links (0.46.7; seen 21 Nov).
FILLER = {"and", "the", "of", "for", "in", "at", "a", "an", "to", "with", "stack"}


def vacancy_id(url):
    """The vacancy a link names, as "<system>:<id>", or "". Example: "https://jobs.lever.co/acme/<uuid>/apply" ->
    "lever:<uuid>"; "https://acme.example/careers?gh_jid=4567" -> "greenhouse:4567"."""
    for system, pattern in VACANCY:
        m = pattern.search(str(url or ""))
        if m:
            return f"{system}:{m.group(1).lower()}"
    return ""


def title_key(title):
    """The title's words as a set, without gender tags, punctuation or filler words."""
    # Letters of any script with their marks, and digits (0.81.0: ASCII alone, so a Greek or CJK title gave an empty
    # key, which matched every such title of the employer); accents folded (jsenv.plain, 0.103.0: one title in Turkish
    # capitals and in small letters were two); a vowel sign (a mark) stays in its word.
    text = jsenv.plain(TAGS.sub(" ", str(title or "")))
    words, word = [], []
    for c in text + " ":
        if c in "+#" or unicodedata.category(c)[0] in "LMN":
            word.append(c)
        elif word:
            words.append("".join(word))
            word = []
    return frozenset(w for w in words if w not in FILLER)


def repeat_pairs(jobs, pipeline, held=None):
    """[(first id, later job)]: a sent job (submitted, or in PIPELINE) that is the same offer as an earlier sent one,
    in applied order; the later job pairs with the first such job, a job already paired among them (0.81.1). One
    offer (0.102.0): the same offer id in held (OFFERS' rows) when both jobs have one, else the same employer
    (employerlib.same) with the same title words; never two the person called different. jobs: trackerlib.flat_jobs
    rows. The dashboard flags the later job ("re-application of"); records.py check (dupes) names a pair whose later
    job has no repeat_of=<first id>.
    Example: "Acme" (R1), "Acme (Globex)" (R2), "Globex" (R3), one title, no offers: (R1, R2) and (R2, R3)."""
    held = held if isinstance(held, dict) else {}

    def row(job_id):
        return held[job_id] if isinstance(held.get(job_id), dict) else {}

    def one_offer(a, b):
        (i, company, tk), (j, other, tk2) = a, b
        if i in (row(j).get("another") or ()) or j in (row(i).get("another") or ()):
            return False
        if row(i).get("offer") and row(j).get("offer"):
            return row(i)["offer"] == row(j)["offer"]
        return bool(company and tk and tk == tk2 and el.same(company, other))
    seen, out = [], []  # (id, employer, title key) of the sent jobs, in applied order
    sent = [j for j in jobs if j.get("id") and (j.get("status") == "submitted" or j["id"] in (pipeline or {}))]
    for j in sorted(sent, key=lambda j: (str(j.get("applied") or "")[:10], j["id"])):
        this = (j["id"], j.get("company") or "", title_key(j.get("title", "")))
        first = next((old[0] for old in seen if one_offer(old, this)), None)
        if first:
            out.append((first, j))
        seen.append(this)
    return out


def employer_keys(env, name, employers, side):
    """The keys of an employer for an index that decides "the same employer" (employerlib.same, as key sets): side
    "stored" (employerlib.stored_keys) for a job the index holds, "lookup" (employerlib.lookup_keys) for a posting
    looked up in it; with the keys of the saved entry the name matches (names.json). A job applied at "Acme (Globex)"
    is found by "Globex" and by "Acme", not by "Initech (Globex)"; "Acme Recruiting (agency)" is not found by
    "Beta Staffing (agency)" (0.81.1)."""
    keys = {"stored": el.stored_keys, "lookup": el.lookup_keys}[side]
    out = keys(name or "")
    entry, _, how, _ = el.own_match(env, name or "", employers)
    if entry and how in ("exact", "group"):
        out |= keys(entry)
    return out


def fit_skip(job, own_note, full=None):
    """(note, day) of a job the fit check skipped: its note and its last history row's date ("" when undated); None
    for any other job. own_note: note_key(tracker). full: the store's full, for a split tracker's summary row."""
    if job.get("status") != "skipped":
        return None
    history = job.get("history")
    code = reason_code(job)
    own = job.get(own_note) or ""
    # A split tracker's summary row holds no history: its detail file is read only for a skip that can be a
    # fit skip (by its code, else its own note; with no note of its own, the history's), not for every skip.
    maybe = code in FIT_SKIP_CODES if code else (not own or is_fit_note(own))
    if not history and job.get(DETAILS) and full is not None and maybe:
        try:
            history = full(job).get("history")
        except jobstore.UNREADABLE:  # a detail file that cannot be read: no history
            history = None
    last = (history or [{}])[-1] if isinstance(history, list) else {}
    last = last if isinstance(last, dict) else {}
    # The row's own note (0.80.0), else the last history row's (the older tracker shape keeps it in outcome).
    note = own or last.get("note") or last.get("outcome") or ""
    if not (code in FIT_SKIP_CODES if code else is_fit_note(note)):
        return None
    return note, str(last.get("date") or "")[:10]


def title_keys(job, full, title):
    """The job's title keys: the row's, its prep's and its own title's (the row's is the own one on an unsplit
    tracker, the prepared one on a split tracker and the new layout); no empty key. full: the store's full. title:
    the new layout's st.title (the job's own title, no file read), else None."""
    prep = job.get("prep") if isinstance(job.get("prep"), dict) else {}
    return {title_key(job.get("title")), title_key(prep.get("title")),
            title_key(own_title(job, full, title))} - {frozenset()}


def own_title(job, full, title):
    """The job's own title (as found): the store's title, else a summary row's through full, else the row's."""
    if title is not None:
        return title(job)
    if job.get(DETAILS) and full is not None:
        try:
            return full(job).get("title") or ""
        except jobstore.UNREADABLE:  # a detail file that cannot be read: the row's title
            pass
    return job.get("title") or ""
