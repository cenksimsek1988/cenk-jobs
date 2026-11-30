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
TAGS = re.compile(r"(?i)\(?\b[mfwdx]\s*/\s*[mfwdx](\s*/\s*[mfwdx])?\b\)?|\ball genders\b")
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
    words = re.findall(r"[a-z0-9+#]+", TAGS.sub(" ", str(title or "")).lower())
    return frozenset(w for w in words if w not in FILLER)


def repeat_pairs(jobs, pipeline):
    """[(first id, later job)]: a sent job (submitted, or in PIPELINE) whose employer key and title words match an
    earlier sent one, in applied order. jobs: trackerlib.flat_jobs rows. The dashboard flags the later job
    ("re-application of"); records.py check (dupes) names a pair whose later job has no repeat_of=<first id>."""
    seen, out = {}, []
    sent = [j for j in jobs if j.get("status") == "submitted" or j["id"] in (pipeline or {})]
    for j in sorted(sent, key=lambda j: (str(j.get("applied") or "")[:10], j["id"])):
        keys = sorted(el.keys(j.get("company") or ""))
        k = (keys[0] if keys else "", title_key(j.get("title", "")))
        if k[0] and k[1] and k in seen:
            out.append((seen[k], j))
        else:
            seen.setdefault(k, j["id"])
    return out


def employer_keys(env, name, employers):
    """Every key the employer is known by: its own keys and those of the saved entry it matches (names.json)."""
    out = set(el.keys(name or ""))
    entry, _, how, _ = el.own_match(env, name or "", employers)
    if entry and how in ("exact", "group"):
        out |= el.keys(entry)
    return out


class Index:
    """The roles applied to, by employer key and title key."""

    def __init__(self, env, tracker, full=None):
        """full: the store's full (st.full), for a split tracker's summary row, which holds no history."""
        self.env = env
        self.employers = el.checks_file(env).get("employers", {}) if env.get("EMPLOYER_CHECKS") else {}
        self.applied, self.fit_skipped = {}, {}
        self.applied_vacancy, self.fit_skipped_vacancy = {}, {}  # vacancy_id -> job id
        since = (datetime.date.today() - datetime.timedelta(days=FIT_CACHE_DAYS)).isoformat()
        own_note = note_key(tracker)  # outcome on the {companies} shape (and the new layout's form), note on {jobs}
        for company, job in companies(tracker):
            history = job.get("history")
            code = reason_code(job)
            own = job.get(own_note) or ""
            # A split tracker's summary row holds no history: its detail file is read only for a skip that can be a
            # fit skip (by its code, else its own note; with no note of its own, the history's), not for every skip.
            maybe = code in FIT_SKIP_CODES if code else (not own or is_fit_note(own))
            if not history and job.get(DETAILS) and full is not None and job.get("status") == "skipped" and maybe:
                try:
                    history = full(job).get("history")
                except jobstore.UNREADABLE:  # a detail file that cannot be read: no history
                    history = None
            last = (history or [{}])[-1] if isinstance(history, list) else {}
            last = last if isinstance(last, dict) else {}
            # The row's own note (0.80.0), else the last history row's (the older tracker shape keeps it in outcome).
            note = own or last.get("note") or last.get("outcome") or ""
            vacancies = {v for v in map(vacancy_id, job_urls(job)) if v}
            # A cut by a setting the person no longer has (choices.setting_cut) is no fit skip any more (0.46.0).
            fit_skip = code in FIT_SKIP_CODES if code else is_fit_note(note)
            if job.get("status") == "skipped" and fit_skip \
                    and str(last.get("date", ""))[:10] >= since and not choices.setting_cut(note, env, job):
                name = job.get("company") or company.get("name", "")
                for k in employer_keys(env, name, self.employers):
                    self.fit_skipped.setdefault((k, title_key(job.get("title", ""))), job["id"])
                for v in vacancies:
                    self.fit_skipped_vacancy.setdefault(v, job["id"])
            if job.get("status") in ("submitted", "declined") or job.get("applied"):
                name = job.get("company") or company.get("name", "")
                tk = title_key(job.get("title") or (job.get("prep") or {}).get("title", ""))
                for k in employer_keys(env, name, self.employers):
                    self.applied.setdefault((k, tk), job["id"])
                for v in vacancies:
                    self.applied_vacancy.setdefault(v, job["id"])

    def fit_skip_of(self, company, title, *links):
        """The id of a job with this employer and title, or with the vacancy id of one of links, that the funnel
        skipped for fit in the last FIT_CACHE_DAYS days, or "": the same posting on another board or a new link is
        not screened again."""
        for v in map(vacancy_id, links):
            if v in self.fit_skipped_vacancy:
                return self.fit_skipped_vacancy[v]
        tk = title_key(title)
        for k in employer_keys(self.env, company, self.employers):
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
        for k in employer_keys(self.env, company, self.employers):
            if (k, tk) in self.applied:
                return self.applied[(k, tk)]
        return ""


def main():
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        explicit = args[i + 1] if i + 1 < len(args) else sys.exit("--env takes the path of a job-search.env")
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(cli.usage(__doc__, __file__))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    env = jsenv.load(explicit, __file__)
    st = jobstore.open(env)
    index = Index(env, st.tracker(scope="all"), st.full)  # the archived jobs too (0.78.0)
    with open(args[0], encoding="utf-8") as fh:
        found = json.load(fh).get("companies", [])
    for c in found:
        for j in c.get("jobs", []):
            of = index.repost_of(c.get("name", ""), j.get("title", ""), j.get("url"), j.get("apply_url"))
            if of:
                print(" | ".join((j.get("id", ""), c.get("name", ""), j.get("title", ""), "repost of " + of)))


if __name__ == "__main__":
    main()
