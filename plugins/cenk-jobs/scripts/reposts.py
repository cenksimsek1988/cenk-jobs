"""Reposts: a posting whose employer and title match a role the person already applied to, or declined.

    reposts.py <search file>     one line per repost: <posting id> | <company> | <title> | repost of <job id>
                                 (the search file: {companies: [{name, jobs: [{id, title}]}]})

The employer matches by its lookup keys (employerlib.keys: legal forms and brackets dropped, each bracket part a key
of its own) and by the person's saved names (names.json aliases). The title matches as a set of words: case, word
order, punctuation and gender tags such as "(m/f/d)" do not count; seniority words do.
Example: "Senior Software Engineer (m/f/d)" sent at "Acme (Parent)" makes "Software Engineer - Senior" at "Acme" a
repost; "Staff Software Engineer" there is not one.
The same vacancy id of a hiring system in both links (Greenhouse, Lever, Workable, Ashby: vacancy_id) is a repost
whatever the employer's spelling or the title (0.52.0; seen 24 Nov: a repost on another board under a shorter
employer name). Example: "boards.greenhouse.io/acme/jobs/4567" and "acme.example/careers?gh_jid=4567".
A job counts as applied to when its tracker status is submitted or declined, or it has an applied date.
collect_postings.py --out leaves reposts out of the funnel, and a posting whose employer and title match a job the
funnel skipped for fit in the last 30 days (the fit cache); a skip by a setting's cut the person's settings no longer
make (choices.setting_cut, example: APPLY_FITS=high, now normal) does not count. A fit skip is read from the row's
own reason code, else its own note (trackerlib.is_fit_note: "fit: ...", the fit check's words without it, the older
"weak fit"; 0.80.0: before, only the last history row's note starting "fit:"), and dated by its last history row (the
row's own "date" is the posting's); a split tracker's summary row, which holds no history, reads it through the
store's full (0.80.0: before, a split tracker had no fit cache). Add --env <job-search.env> anywhere to pick the env
file.
"""
import datetime
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choices  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
from trackerlib import DETAILS, FIT_CODES, companies, is_fit_note, job_urls, note_key, reason_code  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

FIT_CACHE_DAYS = 30  # a fit skip this recent stands for the same employer and title found again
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
    # key, which matched every such title of the employer); NFC first, so "cafe" with its accent in one character or
    # two is one word; a vowel sign (a mark) stays in its word.
    text = unicodedata.normalize("NFC", TAGS.sub(" ", str(title or ""))).lower()
    words, word = [], []
    for c in text + " ":
        if c in "+#" or unicodedata.category(c)[0] in "LMN":
            word.append(c)
        elif word:
            words.append("".join(word))
            word = []
    return frozenset(w for w in words if w not in FILLER)


def repeat_pairs(jobs, pipeline):
    """[(first id, later job)]: a sent job (submitted, or in PIPELINE) of the same employer (employerlib.same) with the
    same title words as an earlier sent one, in applied order; the later job pairs with the first such job, a job
    already paired among them (0.81.1). jobs: trackerlib.flat_jobs rows. The dashboard flags the later job
    ("re-application of"); records.py check (dupes) names a pair whose later job has no repeat_of=<first id>.
    Example: "Acme" (R1), "Acme (Globex)" (R2), "Globex" (R3), one title: (R1, R2) and (R2, R3)."""
    seen, out = {}, []  # title key -> [(id, employer)] of the sent jobs, in applied order
    sent = [j for j in jobs if j.get("id") and (j.get("status") == "submitted" or j["id"] in (pipeline or {}))]
    for j in sorted(sent, key=lambda j: (str(j.get("applied") or "")[:10], j["id"])):
        company, tk = j.get("company") or "", title_key(j.get("title", ""))
        first = next((i for i, c in seen.get(tk, []) if el.same(c, company)), None) if company and tk else None
        if first:
            out.append((first, j))
        seen.setdefault(tk, []).append((j["id"], company))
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
    for any other job. own_note: note_key(tracker). full: the store's full, for a split tracker's summary row. The
    one reading of a fit skip's age: the fit cache (Index) and collect_postings.tracked_keys."""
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


def fit_cache_start():
    """The first day of the fit cache, YYYY-MM-DD: FIT_CACHE_DAYS days back."""
    return (datetime.date.today() - datetime.timedelta(days=FIT_CACHE_DAYS)).isoformat()


class Index:
    """The roles applied to, by employer key and title key."""

    def __init__(self, env, tracker, full=None, title=None):
        """full: the store's full (st.full), for a split tracker's summary row, which holds no history, nor the job's
        own title. title: the new layout's st.title (the job's own title, no file read); without it a sent row that
        names a detail or prep file is read through full for its own title. An applied job is keyed by its own title
        and by its prepared one (0.81.0: one of them, which one by the tracker's shape)."""
        self.env = env
        self.employers = el.checks_file(env).get("employers", {}) if env.get("EMPLOYER_CHECKS") else {}
        self.applied, self.fit_skipped = {}, {}
        self.applied_vacancy, self.fit_skipped_vacancy = {}, {}  # vacancy_id -> job id
        since = fit_cache_start()
        own_note = note_key(tracker)  # outcome on the {companies} shape (and the new layout's form), note on {jobs}
        for company, job in companies(tracker):
            if not job.get("id"):
                continue  # a row with no id indexes nothing (0.81.1: a KeyError; records.py check names it)
            vacancies = {v for v in map(vacancy_id, job_urls(job)) if v}
            # A cut by a setting the person no longer has (choices.setting_cut) is no fit skip any more (0.46.0).
            cut = fit_skip(job, own_note, full)
            if cut and cut[1] >= since and not choices.setting_cut(cut[0], env, job):
                name = job.get("company") or company.get("name", "")
                for k in employer_keys(env, name, self.employers, "stored"):
                    for tk in self.title_keys(job, full, title):  # an empty key matches nothing
                        self.fit_skipped.setdefault((k, tk), job["id"])
                for v in vacancies:
                    self.fit_skipped_vacancy.setdefault(v, job["id"])
            if job.get("status") in ("submitted", "declined") or job.get("applied"):
                name = job.get("company") or company.get("name", "")
                for k in employer_keys(env, name, self.employers, "stored"):
                    for tk in self.title_keys(job, full, title):
                        self.applied.setdefault((k, tk), job["id"])
                for v in vacancies:
                    self.applied_vacancy.setdefault(v, job["id"])

    @classmethod
    def title_keys(cls, job, full, title):
        """The job's title keys: the row's, its prep's and its own title's (the row's is the own one on an unsplit
        tracker, the prepared one on a split tracker and the new layout); no empty key."""
        prep = job.get("prep") if isinstance(job.get("prep"), dict) else {}
        return {title_key(job.get("title")), title_key(prep.get("title")),
                title_key(cls.own_title(job, full, title))} - {frozenset()}

    @staticmethod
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

    def fit_skip_of(self, company, title, *links):
        """The id of a job with this employer and title, or with the vacancy id of one of links, that the funnel
        skipped for fit in the last FIT_CACHE_DAYS days, or "": the same posting on another board or a new link is
        not screened again."""
        for v in map(vacancy_id, links):
            if v in self.fit_skipped_vacancy:
                return self.fit_skipped_vacancy[v]
        tk = title_key(title)
        for k in employer_keys(self.env, company, self.employers, "lookup") if tk else ():
            if (k, tk) in self.fit_skipped:
                return self.fit_skipped[(k, tk)]
        return ""

    def repost_of(self, company, title, *links):
        """The id of the job this posting repeats, or "": the same vacancy id in one of links, else the same employer
        and title."""
        for v in map(vacancy_id, links):
            if v in self.applied_vacancy:
                return self.applied_vacancy[v]
        tk = title_key(title)
        for k in employer_keys(self.env, company, self.employers, "lookup") if tk else ():
            if (k, tk) in self.applied:
                return self.applied[(k, tk)]
        return ""


def main():
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))  # --env with no path: the usage, exit 1 (0.81.0)
        explicit = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(explicit, __file__)
    # The search file first (0.81.0): missing, no JSON or another shape is one line, exit 1, never a traceback; a BOM
    # is read away.
    try:
        with open(args[0], encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as problem:
        sys.exit(f"{args[0]} is not readable JSON ({type(problem).__name__}): pass a search file")
    if not isinstance(data, dict) or not isinstance(data.get("companies") or [], list):
        sys.exit(f"{args[0]} is no search file: {{companies: [{{name, jobs: [{{id, title}}]}}]}}")
    st = jobstore.open(env)
    title = st.title if st.layout == "new" else None  # the job's own title with no prep file read
    index = Index(env, st.tracker(scope="all"), st.full, title)  # the archived jobs too (0.78.0)
    for c in data.get("companies") or []:
        if not isinstance(c, dict):
            continue
        for j in c.get("jobs") or []:
            if not isinstance(j, dict):
                continue
            of = index.repost_of(c.get("name") or "", j.get("title") or "", j.get("url"), j.get("apply_url"))
            if of:
                print(" | ".join((str(j.get("id") or ""), str(c.get("name") or ""), str(j.get("title") or ""),
                                  "repost of " + of)))


if __name__ == "__main__":
    main()
