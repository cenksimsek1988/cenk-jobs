"""Tune the saved searches (the tune-search skill): candidate searches compared over one fixed window. A candidate is a
set of saved-search rows with title rules, run as a filter over one pool of postings per round; the person's fit model
decides which candidate finds the most high fits. No model reads a search; the fit check runs once per job.

python -I tune.py start [--days <n>]
    the run's folder, apply/tune/<YYYY-MM-DD>/ with run.json: the window (now minus n days, default 7, fixed for every
    round), the counted fit model (FIT_MODEL), the token budget (TUNE_TOKENS, default 35000000) and the cache of raw
    answers (<TUNE_CACHE>/cenk-tune/<date>, default in the system's temp folder). A second start on the same day keeps
    that run.
python -I tune.py round <n> [--offline]
    reads round-<n>.json in the run's folder ({"candidates": [{"name", "rows": [saved-search rows], "rules": title
    rules, or null for the person's own, "row_terms": "filter" or "search", optional}]}), reads every row once (a
    cached answer costs no call, so rounds share them) and runs each candidate over the window's postings as
    collect_postings.py reads its rows: terms, every place, title rules, the other-language title rule, the LinkedIn
    remote text rule. Past records grade what they know: the tracker's stored fit (graded again under today's rules),
    its skipped and closed jobs, this run's fit results, an excluded employer. Prints one line per candidate; writes
    pool-<n>.jsonl and cands-<n>.json. --offline: cached answers only.
python -I tune.py fit <n> [--recheck]
    the jobs of round n that no record grades, and earlier ones whose fit check failed, as a search file in fit/<n>/,
    with the run script that holds its args (workflow_args.py --script, an APPLY=list run on Sonnet): run it with the
    Workflow tool's scriptPath. --recheck: the jobs the screen graded high that the counted model has not checked, on
    that model (fit/<n>r/). Refused when its estimate passes the budget left.
python -I tune.py score <n> <journal> [<journal> ...] [--recheck]
    each fit result of the journals kept whole by posting (fit-results.json; the screen's and the counted model's
    apart, --recheck for the latter), then round n's table again, its best candidate (the table's first line) and the
    stop rule: 3 rounds in a row without a new best on the counted model. While a screen high of the round waits for
    the counted model, "re-check due: tune.py fit <n> --recheck" in place of the stop rule, which leaves the round out
    until then.
python -I tune.py winner <n> <candidate> [--apply]
    what the candidate changes: its rows as the saved searches (a saved script row with the same search keeps its id
    and history; one the candidate lacks is turned off; 0.101.0: a saved LinkedIn row stays as it is, since no round
    reads LinkedIn, and a row the person turned off stays off, named in one line; 0.89.0: a new row's terms are on by auto, and a term the
    person removed from a row of its source is left out, named in one line), its title rules as SEARCH_RULES (the old
    file kept beside it as .before-tune-<date>.json, once a day; its learned rules carried over, searches.py refine),
    the high fits no tracker job holds, added (track.py add --file) with
    their own fit results attached, the counted model's first (track.py sync of new-high-fits.jsonl, a company-shape
    tracker): each then stands as a pending high fit. A dry run without --apply; --apply writes it and deletes the
    cache.
python -I tune.py clean
    deletes the cache of raw answers, the run's own cenk-tune/<date>; one an earlier version kept in TUNE_CACHE
    itself is left as it is, named in one line.
Calls: a network call waits 3 s after the last one to its host; a run makes at most 650 Himalayas calls (seen 23 Nov
2026: refused after about 700), and a refusal stops that source for the round. LinkedIn is never read by a script
(0.50.3): a candidate's LinkedIn rows are named "not read", and a LinkedIn remote posting counts as unread. Tokens: a fit run's
estimate is its employers times the model's cost of one fit check (Sonnet about 60k, choices.py FIT_TOKENS; Opus
100k; Opus at max effort 225k). The counted model is FIT_MODEL: the screen (Sonnet) checks every job, the
counted model re-checks the screen's highs (seen 23 Nov: Sonnet graded 44 high, Opus kept 10). A job is one
employer and title, however many links it has; a posting found by several rows counts for each candidate that holds
one of them. Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choices  # noqa: E402
import collect_postings as cp  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
import reposts  # noqa: E402
import searchterms as stt  # noqa: E402
from trackerlib import as_result, job_urls, link_key, pay_for, pay_table, terms  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

FIT_COST = {"sonnet": choices.FIT_TOKENS, "opus": 100000, "opus-max": 225000}
LIMITS = {"himalayas": 650}  # network calls a run, by source
PACE = {}  # seconds between two calls to one host; others GAP
GAP = 3.0
SCREEN = "sonnet"
KEY_FIELDS = ("source", "board", "query", "place", "mode", "tech", "tag", "region")
GRADES = ("high", "normal", "long-shot", "weak")
WEEKLY = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable", "workable-search")  # as searches.py add
TABLE = ("candidate", "postings", "jobs", "excluded", "other-language title", "known", "checked", "to check",
         "LinkedIn unread", "high (screen)", "high (counted)", "normal", "long-shot", "weak", "skip")


def row_key(row):
    """One search, however it was saved: its source and what it asks, case and spacing aside, its terms in any order.
    Example: a LinkedIn row's source, query, place and mode; "Rust Engineer,go developer" is "go developer, rust
    engineer"."""
    def norm(k):
        if k == "query":
            return ", ".join(sorted({stt.key(t) for t in terms(row.get(k))}))
        return " ".join(str(row.get(k) or "").split()).casefold()
    return json.dumps({k: norm(k) for k in KEY_FIELDS}, sort_keys=True)


def family(url):
    """The source a link's calls count for: linkedin, himalayas, else its host."""
    host = urllib.parse.urlparse(url).netloc.lower()
    return "linkedin" if "linkedin.com" in host else "himalayas" if "himalayas.app" in host else host


def cache_key(url):
    """A raw answer's file name: the link without LinkedIn's moving time window (f_TPR), so every round reads the
    window the first call read."""
    key = re.sub(r"([?&])f_TPR=[^&]*(&|$)", r"\1", url).rstrip("?&")
    return hashlib.sha1(key.encode("utf-8")).hexdigest() + ".txt"


def pid_of(url):
    """A posting's id, as collect_postings.py gives it."""
    return "P" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]


def write_json(path, data, indent=1):
    recordlib.write_file(path, json.dumps(data, ensure_ascii=False, indent=indent))


def read_json(path, default=None):
    """A file of the run (run.json, round-<n>.json, cands-<n>.json, fit-results.json): its JSON object; default when it
    is not there. No JSON, or JSON of another shape, is one line, exit 1 (0.83.0: a traceback)."""
    if not os.path.isfile(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except ValueError as problem:  # 0.83.0: a run file cut or edited by hand was a traceback
        sys.exit(f"{path}: no valid JSON ({type(problem).__name__}): put it right, or start the run again")
    except OSError as problem:  # held by another program: as json_lines
        sys.exit(f"{path}: not readable ({type(problem).__name__})")
    if not isinstance(data, dict):
        sys.exit(f"{path}: no JSON object: put it right, or start the run again")
    return data


def shaped(path, items, keys):
    """The run's own files one level down: each item an object holding keys, else one line naming the file, exit 1.
    Example: cands-1.json's values with found, other, unread; a pool line with id, title, company."""
    for item in items:
        if not isinstance(item, dict) or any(k not in item for k in keys):
            sys.exit(f"{path}: an entry lacks {', '.join(keys)}: put it right, or make it again")


def json_lines(path):
    """The rows of a JSON lines file of the run (a pool, a journal): each a JSON object; one that is no JSON object,
    or a file not there, is one line, exit 1."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            rows = [json.loads(line) for line in fh if line.strip()]
    except ValueError as problem:
        sys.exit(f"{path}: a line is no JSON ({type(problem).__name__}): put it right, or make it again")
    except OSError as problem:  # 0.83.0: a journal that is not there was a traceback
        sys.exit(f"{path}: not readable ({type(problem).__name__})")
    if not all(isinstance(r, dict) for r in rows):
        sys.exit(f"{path}: a line is no JSON object: put it right, or make it again")
    return rows


def child(env, script, *more):
    """One of the plugin's scripts on this env file: it prints UTF-8 (-X utf8) whatever the code page, read with
    errors="replace"; a STALE answer (exit 3: another session wrote the records meanwhile) is run once more, as
    records.run_script does; no output read is a failed call."""
    cmd = cli.child(os.path.join(HERE, script), *more, "--env", env.file)
    how = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")
    res = subprocess.run(cmd, **how)
    if res.returncode == recordlib.STALE_EXIT:
        res = subprocess.run(cmd, **how)
    if res.stdout is None:
        return subprocess.CompletedProcess(cmd, res.returncode or 1, "", (res.stderr or "") + "no output read")
    return res


class Run:
    """The run's folder and its run.json."""

    def __init__(self, env, folder):
        self.env, self.folder = env, folder
        self.path = os.path.join(folder, "run.json")
        self.data = read_json(self.path)
        if self.data is None:
            sys.exit(f"no tune run in {folder}: tune.py start")
        shaped(self.path, [self.data], ("cache",))

    @staticmethod
    def latest(env):
        base = os.path.join(env.home, "apply", "tune")
        days = sorted(d for d in (os.listdir(base) if os.path.isdir(base) else [])
                      if os.path.isfile(os.path.join(base, d, "run.json")))
        if not days:
            sys.exit(f"no tune run under {base}: tune.py start")
        return Run(env, os.path.join(base, days[-1]))

    def save(self):
        write_json(self.path, self.data)

    def file(self, name):
        return os.path.join(self.folder, name)

    @property
    def start(self):
        return datetime.datetime.fromisoformat(self.data["window_start"])

    @property
    def model(self):
        return self.data["model"]


def start(env, days):
    today = datetime.date.today().isoformat()
    folder = os.path.join(env.home, "apply", "tune", today)
    if os.path.isfile(os.path.join(folder, "run.json")):
        print(f"{folder.replace(os.sep, '/')}: the run of {today} goes on")
        return
    raw = (env.get("TUNE_TOKENS") or "35000000").strip()
    if not raw.isdigit():
        sys.exit(f"TUNE_TOKENS is a number of tokens: got {raw!r}")
    model = choices.value(env, "FIT_MODEL")[0]
    begin = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec="minutes")
    # The run's own folder, inside TUNE_CACHE as in the system's temp folder: clean removes that folder alone.
    cache = os.path.join(env.path("TUNE_CACHE") if env.get("TUNE_CACHE") else tempfile.gettempdir(), "cenk-tune", today)
    os.makedirs(folder, exist_ok=True)
    write_json(os.path.join(folder, "run.json"), {
        "window_start": begin, "model": model, "budget": int(raw), "spent": 0, "cache": cache.replace(os.sep, "/"),
        "calls": {}, "fit_runs": [], "journals": [], "rounds": {}})
    print(f"{folder.replace(os.sep, '/')}: window from {begin}, counted model {model}, budget {int(raw)} tokens; "
          "write round-1.json there (tune-search skill, step 2)")


# --- reading: raw answers cached by link, paced and counted by source --------------------------------------------
READ_NOW = []  # the cache files the row being read has read or saved (read_round)


def install_cache(run, offline):
    """collect_postings reads through a cache: a cached answer is read from disk with no wait; a new one waits its
    host's gap, counts against the run's limit and is saved. offline: a missing answer is an error."""
    raw_dir = os.path.join(run.data["cache"], "raw")
    os.makedirs(raw_dir, exist_ok=True)
    real_get, last = cp.get, {}

    def get(url):
        path = os.path.join(raw_dir, cache_key(url))
        READ_NOW.append(path)
        if os.path.isfile(path):
            with open(path, encoding="utf-8-sig") as fh:
                return fh.read()
        if offline:
            raise OSError(f"not cached: {url}")
        fam = family(url)
        calls = run.data["calls"]
        if calls.get(fam, 0) >= LIMITS.get(fam, 10 ** 9):
            raise OSError(f"{fam}: the run's {LIMITS[fam]} calls are used")
        wait = PACE.get(fam, GAP) - (time.monotonic() - last.get(fam, -1e9))
        if wait > 0:
            time.sleep(wait)
        try:
            text = real_get(url)
        finally:
            last[fam] = time.monotonic()
            calls[fam] = calls.get(fam, 0) + 1
            run.save()  # the count survives a stop mid-round, so the next round keeps to the limit
        # An empty answer is read again next time, never kept as the answer.
        if text.strip():
            recordlib.write_file(path, text)
        return text
    cp.get = get
    cp.paced_fetch = lambda source, url: cp.fetch(url)  # the pacing is the cache's, per host


class Context:
    """What a round reads once: the person's places, terms, rules and fit settings; the tracker's jobs by link and by
    employer and title; this run's fit results; the employer checks."""

    def __init__(self, env, run):
        self.env, self.run = env, run
        self.groups = {}  # group: a title key -> the employer names grouped
        self.job_keys = {}  # group: (title key, employer name) -> the job's key
        cp.ENV = env
        self.regions = cp.load_places(env)
        self.role_terms = terms(env.get("ROLE_TERMS"))
        self.rules = cp.title_rules(env)
        self.row_terms = (env.get("ROW_TERMS") or "").strip().lower()
        self.fit = choices.fit_settings(env)
        self.software = cp.cascade.software_profile(env, self.fit)  # stage c's discipline rule (0.89.0)
        self.results = read_json(run.file("fit-results.json"), {})
        self.texts_dir = os.path.join(run.data["cache"], "texts")
        os.makedirs(self.texts_dir, exist_ok=True)
        self.remote, self.keys, self.excluded, self.known_of = {}, {}, {}, {}
        self.checks_problem = ""  # the first employer check that could not be read, named once
        self.st = jobstore.open(env)
        self.by_link, self.by_job = {}, {}
        for company, job in self.st.pairs("all"):  # an archived job too (0.78.0): a posting it matches is known
            name = job.get("company") or company.get("name", "")
            for u in job_urls(job):
                self.by_link.setdefault(link_key(u), job)
            # The job's own title and its prepared one, as reposts and collect_postings key it (0.81.1: the own one
            # alone, a third rule).
            for tk in reposts.Index.title_keys(job, self.st.full, self.st.title if self.st.layout == "new" else None):
                for k in self.employer_keys(name, "stored"):
                    self.by_job.setdefault((k, tk), job)
        self.rule_set = el.rules(env)
        self.employers = el.checks_file(env).get("employers", {}) if env.get("EMPLOYER_CHECKS") else {}

    def employer_keys(self, name, side):
        """reposts.employer_keys of a side ("stored" for a tracked job, "lookup" for a posting), read once. A job
        with no employer name has no key: two such jobs are not one employer, as employerlib.same("", "") says
        (0.81.1: both had the key "")."""
        if (name, side) not in self.keys:
            self.keys[(name, side)] = sorted(reposts.employer_keys(self.env, name, {}, side))
        return self.keys[(name, side)]

    @staticmethod
    def _title_name(post):
        return " ".join(sorted(reposts.title_key(post["title"]))), str(post["company"] or "")

    def group(self, posts):
        """The jobs of a pool, grouped once: within a title key, the employer names joined by employerlib.same, and
        each name's whole group (a chain "Acme" - "Acme (Globex)" - "Globex" is one job), whatever the pool's order;
        each group's key is its first name in sorted order. Names grouped before are grouped again with the new; a
        title whose names are all grouped already is passed over."""
        titled = collections.defaultdict(set)
        for post in posts:
            title, name = self._title_name(post)
            if any(el.name_keys(name)):
                titled[title].add(name)
        for title, new in titled.items():
            if new <= self.groups.get(title, set()):
                continue  # grouped already (score after table): no name to compare again
            names = sorted(new | self.groups.get(title, set()))
            root = {n: n for n in names}

            def find(n):
                while root[n] != n:
                    root[n] = root[root[n]]
                    n = root[n]
                return n
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    if find(a) != find(b) and el.same(a, b):
                        root[max(find(a), find(b))] = min(find(a), find(b))
            self.groups[title] = set(names)
            for n in names:
                self.job_keys[(title, n)] = f"{find(n).lower()}|{title}"

    def job_of(self, post):
        """One job's key, however many links it has: postings of one title key whose employers are one employer by
        employerlib.same, joined in chains over the pool (group, which each command runs on its pool first) (0.83.0:
        by the employer's first whole key, so "Globex" and "Acme (Globex)" were two jobs and two postings with no
        employer name one). A posting whose employer name has no key is its own job. Example: "Acme", "Globex" and
        "Acme (Globex)", all "Java Engineer": one key in any order."""
        title, name = self._title_name(post)
        if not any(el.name_keys(name)):
            return f"#{post.get('id') or id(post)}|{title}"
        if (title, name) not in self.job_keys:
            self.group([post])
        return self.job_keys[(title, name)]

    def text_path(self, post):
        return os.path.join(self.texts_dir, post["id"] + ".md")

    def remote_text(self, post):
        """yes, no or unread: whether a LinkedIn posting's own text speaks of remote work, from a text saved in the
        run's cache; none saved: unread (no script reads LinkedIn, 0.50.3)."""
        if post["id"] not in self.remote:
            if not os.path.isfile(self.text_path(post)):
                return "unread"
            with open(self.text_path(post), encoding="utf-8-sig") as fh:
                plain = html.unescape(re.sub(r"<[^>]+>", " ", fh.read()))
            self.remote[post["id"]] = "yes" if cp.REMOTE_WORDS.search(plain) else "no"
        return self.remote[post["id"]]

    def employer_out(self, name):
        if name not in self.excluded:
            try:
                view = el.check_view(self.env, name, self.rule_set, employers=self.employers)
                self.excluded[name] = view["verdict"] == "exclude"
            except SystemExit as problem:
                if not self.checks_problem:
                    self.checks_problem = str(problem)
                    print(f"an employer check cannot be read ({problem}): an employer whose check cannot be read "
                          "counts as not excluded")
                self.excluded[name] = False
        return self.excluded[name]

    def graded(self, fit):
        """A stored fit graded again under today's rules, every grade kept (no setting cuts it): high, normal,
        long-shot, weak, unread or skip."""
        out = choices.regraded(fit, "normal", self.fit, 999, 999)
        if out.get("grade") == "unread":
            return "unread"
        return (out.get("grade") or "skip") if out.get("action") == "apply" else "skip"

    def known(self, post):
        """The tracker's grade of the posting's job, or "": its stored fit graded again, its skip or close. Read once
        per posting (a split tracker's detail file costs a read)."""
        if post["id"] not in self.known_of:
            self.known_of[post["id"]] = self._known(post)
        return self.known_of[post["id"]]

    def _known(self, post):
        job = self.by_link.get(link_key(post["url"]))
        if job is None:
            for k in self.employer_keys(post["company"], "lookup"):
                job = self.by_job.get((k, reposts.title_key(post["title"])))
                if job is not None:
                    break
        if job is None:
            return ""
        if job.get("status") == "excluded":
            return "excluded"
        prep = self.st.full(job).get("prep") or {}
        if prep.get("requirements") is not None or prep.get("gaps") is not None:
            return self.graded(prep)
        # Its own list, no group: excluded is answered above, and a failed job is no verdict on the posting.
        if job.get("status") in ("skipped", "closed", "declined"):
            return "skip"
        return job.get("grade") if job.get("grade") in GRADES else ""


def read_round(run, ctx, cands, offline):
    """The pool: every row of the round's candidates read once; the window's postings, each with every row that
    returned it. Prints one line per row read."""
    install_cache(run, offline)
    begin, rows = run.start, {}
    since = begin.date().isoformat()
    for c in cands:
        for r in c.get("rows") or []:
            if not isinstance(r, dict):  # 0.83.0: a row that is a number was an AttributeError
                sys.exit(f"candidate {c.get('name')}: a row is no saved-search row (an object): {str(r)[:40]}")
            if r.get("source") not in cp.BOARDS + cp.FEEDS + ("linkedin",):
                sys.exit(f"candidate {c.get('name')}: a row's source is no source collect_postings.py reads: "
                         f"{r.get('source')!r}")
            rows.setdefault(row_key(r), r)
    pool, stopped = {}, {}
    for key, row in sorted(rows.items(), key=lambda kv: cp.rank(kv[1])):
        source, site = row["source"], row.get("site") or row["source"]
        fam = "linkedin" if source == "linkedin" else "himalayas" if source.startswith("himalayas") else source
        words = terms(row.get("query")) or ctx.role_terms
        if fam in stopped or not words:
            print(f"not read: {site} | {row.get('query', '')} ({stopped.get(fam) or 'no terms and no ROLE_TERMS'})")
            continue
        READ_NOW.clear()
        try:
            texts = cp.answers(row, None, begin, words)
        except (cp.Refused, OSError, ValueError) as problem:
            if fam == "himalayas" and ("429" in str(problem) or "calls are used" in str(problem)):
                stopped[fam] = str(problem)  # refused or out of calls: the source rests for this round
            print(f"not read: {site} | {row.get('query', '')} ({problem})")
            continue
        try:  # an answer that is not the source's JSON (a maintenance page): this row is not read, the round goes on
            parsed = [x for text in texts for x in cp.parse(source, row.get("board", ""), text)]
        except (ValueError, AttributeError, TypeError, KeyError, IndexError) as problem:
            # Not kept: every later round, --offline too, would read the same page again.
            for path in READ_NOW:
                if os.path.isfile(path):
                    os.remove(path)
            print(f"not read: {site} | {row.get('query', '')} (not the source's JSON: {type(problem).__name__})")
            continue
        n = 0
        for t, c, p, d, u in parsed:
            # A null title or place ("name": null) is "", as collect_postings reads it (0.81.1: a traceback in wanted).
            t, c, p, u = (str(x or "") for x in (t, c, p, u))
            if not u or not t or (d and d < since):
                continue
            post = pool.setdefault(pid_of(u), {"id": pid_of(u), "url": u, "title": t,
                                               "company": cp.employer_of(row, c), "place": p,
                                               "places": [str(x) for x in cp.PLACES_OF.get(u, []) if x], "date": d,
                                               "rows": [],
                                               "found_by": cp.found_by(row)})
            if key not in post["rows"]:
                post["rows"].append(key)
                n += 1
            if u in cp.TEXTS and not os.path.isfile(ctx.text_path(post)):
                cp.save_text(ctx.text_path(post), post, cp.TEXTS[u])
        print(f"read: {site} | {row.get('query', '')}: {n} postings in the window")
    return pool


def compile_rules(raw):
    """A candidate's title rules as collect_postings.py reads a SEARCH_RULES file."""
    try:
        return {k: re.compile(stt.rule_text(raw[k]), re.I) for k in cp.RULE_KEYS
                if raw.get(k) and stt.rule_text(raw[k])}
    except (TypeError, AttributeError, re.error) as problem:
        sys.exit(f"a candidate's rules: not readable as title rules: {problem}")


def run_candidate(cand, pool, ctx):
    """(found, other-language, LinkedIn unread): the candidate's postings, as collect_postings.py would read them."""
    rules = ctx.rules if cand.get("rules") is None else compile_rules(cand["rules"])
    term_rules = {} if str(cand.get("row_terms") or ctx.row_terms).lower() == "filter" else rules
    by_key = {row_key(r): r for r in cand.get("rows") or []}
    found, other, unread = [], [], []
    for post in pool.values():
        result = ""
        for row in [by_key[k] for k in post["rows"] if k in by_key]:
            place = next((x for x in [post["place"]] + post["places"]
                          if cp.wanted(row, post["title"], x, ctx.role_terms, ctx.regions, term_rules)), None)
            if place is None or cp.title_out(post["title"], rules, ctx.software):
                continue
            if choices.other_language({"title": post["title"]}, ctx.fit):
                result = result or "other"
                continue
            if cp.remote_gate(row, place):
                state = ctx.remote_text(post)
                if state != "yes":
                    result = result or ("unread" if state == "unread" else "")
                    continue
            result = "found"
            break
        {"found": found, "other": other, "unread": unread}.get(result, []).append(post["id"])
    return found, other, unread


def job_grades(ctx, posts):
    """(screen grade, counted grade, how) of one job's postings: excluded, a record's grade, this run's results, or
    "to check". A record counts for both; this run's screen result for the screen; the counted model's re-check for
    the counted grade (the screen's, when the screen is the counted model)."""
    if any(ctx.employer_out(p["company"]) for p in posts):
        return "excluded", "excluded", "excluded"
    known = [g for g in (ctx.known(p) for p in posts) if g]
    if "excluded" in known:
        return "excluded", "excluded", "excluded"
    order = {g: i for i, g in enumerate(GRADES + ("skip", "unread"))}
    if known:
        g = sorted(known, key=lambda x: order.get(x, 9))[0]
        return g, g, "known"
    screen = [ctx.graded(ctx.results[p["id"]][SCREEN]) for p in posts if SCREEN in ctx.results.get(p["id"], {})]
    if not screen:
        return "to check", "", "none"
    s = sorted(screen, key=lambda x: order.get(x, 9))[0]
    model = ctx.run.model
    if model == SCREEN:
        return s, s, "checked"
    counted = [ctx.graded(ctx.results[p["id"]][model]) for p in posts if model in ctx.results.get(p["id"], {})]
    return s, (sorted(counted, key=lambda x: order.get(x, 9))[0] if counted else ""), "checked"


def table(run, ctx, n, pool, found_sets):
    """One line per candidate, the best first; returns the rows in that order (score names the first) and writes
    cands-<n>.json."""
    ctx.group(pool.values())  # the jobs grouped once, over the whole pool (job_of)
    out = {}
    for name, (found, other, unread) in found_sets.items():
        jobs = collections.OrderedDict()
        for i in found:
            jobs.setdefault(ctx.job_of(pool[i]), []).append(pool[i])
        n_ = collections.Counter()
        for posts in jobs.values():
            screen, counted, how = job_grades(ctx, posts)
            n_[how] += 1
            n_["g:" + screen] += 1
            if counted == "high":
                n_["counted"] += 1
        other_jobs = {ctx.job_of(pool[i]) for i in other}
        out[name] = {"candidate": name, "postings": len(found), "jobs": len(jobs), "excluded": n_["excluded"],
                     "other-language title": len(other_jobs), "known": n_["known"], "checked": n_["checked"],
                     "to check": n_["none"], "LinkedIn unread": len(unread), "high (screen)": n_["g:high"],
                     "high (counted)": n_["counted"], "normal": n_["g:normal"], "long-shot": n_["g:long-shot"],
                     "weak": n_["g:weak"], "skip": n_["g:skip"] + n_["g:unread"],
                     "found": found, "other": other, "unread": unread}
    write_json(run.file(f"cands-{n}.json"), out)
    rows = sorted(out.values(), key=lambda r: (-r["high (counted)"], -r["high (screen)"], r["jobs"]))
    print("| " + " | ".join(TABLE) + " |")
    print("|" + "---|" * len(TABLE))
    for r in rows:
        print("| " + " | ".join(str(r[k]) for k in TABLE) + " |")
    return rows


def load_pool(run, n):
    path = run.file(f"pool-{n}.jsonl")
    if not os.path.isfile(path):
        sys.exit(f"no pool for round {n}: tune.py round {n}")
    rows = json_lines(path)
    shaped(path, rows, ("id", "title", "company"))
    return {p["id"]: p for p in rows}


def round_cmd(env, n, offline):
    run = Run.latest(env)
    spec = read_json(run.file(f"round-{n}.json"))
    if not spec or not isinstance(spec.get("candidates"), list) or not spec["candidates"] \
            or not all(isinstance(c, dict) for c in spec["candidates"]):
        sys.exit(f"{run.file(f'round-{n}.json')}: no candidates ({{\"candidates\": [{{\"name\", \"rows\"}}]}})")
    names = [c.get("name") for c in spec["candidates"]]
    if not all(names) or len(set(names)) != len(names):
        sys.exit("every candidate needs its own name")
    ctx = Context(env, run)
    pool = read_round(run, ctx, spec["candidates"], offline)
    recordlib.write_file(run.file(f"pool-{n}.jsonl"), "".join(json.dumps(p, ensure_ascii=False) + "\n"
                                                              for p in pool.values()))
    found = {c["name"]: run_candidate(c, pool, ctx) for c in spec["candidates"]}
    print(f"round {n}: {len(pool)} postings in the window from {run.data['window_start']}; calls so far "
          + (", ".join(f"{k} {v}" for k, v in sorted(run.data["calls"].items())) or "none"))
    run.save()
    table(run, ctx, n, pool, found)


def found_sets(run, n):
    cands = read_json(run.file(f"cands-{n}.json"))
    if cands is None:
        sys.exit(f"no candidates' results for round {n}: tune.py round {n}")
    shaped(run.file(f"cands-{n}.json"), cands.values(), ("found", "other", "unread"))
    return {k: (v["found"], v["other"], v["unread"]) for k, v in cands.items()}


def fit_cmd(env, n, recheck):
    run = Run.latest(env)
    ctx, pool = Context(env, run), load_pool(run, n)
    ctx.group(pool.values())  # the jobs grouped once, over the whole pool (job_of)
    sets = found_sets(run, n)
    model = run.model if recheck else SCREEN
    if recheck and model == SCREEN:
        sys.exit(f"the counted model is {SCREEN}, the screen's own: no re-check")
    jobs = collections.OrderedDict()
    for found, _, _ in sets.values():
        for i in found:
            jobs.setdefault(ctx.job_of(pool[i]), {})[i] = pool[i]
    todo = []
    for posts in jobs.values():
        screen, counted, how = job_grades(ctx, list(posts.values()))
        want = (screen == "high" and how == "checked" and counted == "") if recheck else screen == "to check"
        if want:
            # The posting with the longest saved text speaks for the job; a LinkedIn one last.
            size = lambda p: os.path.getsize(ctx.text_path(p)) if os.path.isfile(ctx.text_path(p)) else 0  # noqa: E731
            todo.append(max(posts.values(), key=lambda p: (size(p), "linkedin" not in p["url"])))
    if not todo:
        print(f"round {n}: nothing to {'re-check' if recheck else 'check'}")
        return
    pays = pay_table(env)[1]
    by_employer = collections.OrderedDict()
    for p in todo:
        job = {"id": p["id"], "title": p["title"], "url": p["url"], "location": p["place"], "date": p["date"],
               "found_by": p["found_by"]}
        if (p["found_by"].split(":") + [""])[1] in cp.DISCOVERY_ONLY:
            job.update(apply_url="", apply_note="apply on the employer's own careers page (this site's posting pages "
                                                "are blocked)")
        else:
            job["apply_url"] = p["url"]
        if os.path.isfile(ctx.text_path(p)):
            job["text_file"] = ctx.text_path(p).replace(os.sep, "/")
        pay = pay_for(pays, p["place"])
        if pay:
            job["pay"] = pay
        by_employer.setdefault(p["company"] or "(no employer named)", []).append(job)
    estimate = len(by_employer) * FIT_COST.get(model, FIT_COST["opus"])
    folder = run.file(os.path.join("fit", f"{n}{'r' if recheck else ''}"))
    script = os.path.join(folder, "run.js")
    # The same fit run written again before any of its results came back (its script not run yet, or its run lost)
    # replaces its own estimate; a run with results stays spent, so the next run for its failed checks adds to it.
    again = [r for r in run.data["fit_runs"] if r.get("script") == script.replace(os.sep, "/")
             and not any(r.get("model") in ctx.results.get(p, {}) for p in r.get("postings", []))]
    run.data["spent"] -= sum(r.get("estimate", 0) for r in again)
    run.data["fit_runs"] = [r for r in run.data["fit_runs"] if r not in again]
    left = run.data["budget"] - run.data["spent"]
    if estimate > left:
        if recheck and str(n) in run.data["rounds"]:
            run.data["rounds"][str(n)]["recheck"] = "refused"  # score counts the round by its screen highs then
            run.save()
        sys.exit(f"round {n}: {len(by_employer)} employers on {model} are about {estimate} tokens, {left} left of "
                 f"TUNE_TOKENS={run.data['budget']}: the run stops here with its best so far")
    os.makedirs(folder, exist_ok=True)
    search = os.path.join(folder, "search.json")
    write_json(search, {"companies": [{"name": k, "jobs": v} for k, v in by_employer.items()]})
    res = child(env, "workflow_args.py", "--search", search, "--list", "--fit-model", model, "--script", script,
                "--tag", f"tune{n}{'r' if recheck else ''}")
    if res.returncode:
        sys.exit(f"workflow_args.py failed: {res.stderr.strip()[-300:]}")
    run.data["spent"] += estimate
    run.data["fit_runs"].append({"round": n, "model": model, "employers": len(by_employer), "estimate": estimate,
                                 "postings": [p["id"] for p in todo], "script": script.replace(os.sep, "/")})
    run.save()
    print(res.stdout.strip())
    if res.stderr.strip():
        print(res.stderr.strip(), file=sys.stderr)  # workflow_args.py's lines (example: a CV version with no PDF)
    print(f"round {n}: {len(todo)} jobs at {len(by_employer)} employers on {model}, about {estimate} tokens "
          f"({run.data['spent']} of {run.data['budget']} spent); run the Workflow tool with scriptPath "
          f"{script.replace(os.sep, '/')}, then tune.py score {n} <its journal>{' --recheck' if recheck else ''}")


def journal_results(path):
    """{job id: the fit check's job object} from a run's journal: every prep-fit: result, read as track.py sync
    reads it (trackerlib.as_result). A result that holds no jobs is counted and named in one line."""
    rows = json_lines(path)  # each a JSON object, or json_lines ended
    labels = {r.get("agentId"): r.get("label", "") for r in rows if r.get("type") == "started"}
    out, unreadable = {}, 0
    for r in rows:
        if r.get("type") != "result" or not str(labels.get(r.get("agentId"), "")).startswith("prep-fit:"):
            continue
        value = as_result(r.get("result"))
        if not isinstance(value, dict):
            unreadable += 1
            continue
        for job in value.get("jobs", []):
            if isinstance(job, dict) and job.get("id"):
                out[job["id"]] = job
    if unreadable:
        print(f"{path}: {unreadable} fit result(s) not readable as a job list: their jobs stay to check")
    return out


def best_line(run):
    """The best round so far and the rounds since, on the counted model; 3 without a new best end the run. A round
    whose re-check is due (its screen highs not yet checked by the counted model) is left out until it is done."""
    best, since, which, notes = -1, 0, "", ""
    for k in sorted(run.data["rounds"], key=int):
        r = run.data["rounds"][k]
        if r.get("due"):
            continue
        if r.get("not_rechecked"):
            notes += f" (round {k} not re-checked)"
        if r["count"] > best:
            best, since, which = r["count"], 0, f"round {k}, {r['name']}"
        else:
            since += 1
    stop = "; stop: 3 rounds in a row without a new best" if since >= 3 else ""
    return (f"best so far: {best} high on {run.model} ({which}); rounds since without a new best: {since}{stop}"
            f"{notes}")


def score_cmd(env, n, journals, recheck):
    run = Run.latest(env)
    model = run.model if recheck else SCREEN
    results = read_json(run.file("fit-results.json"), {})
    # The round's pool and results first: one that cannot be read ends here, before fit-results.json is written.
    ctx, pool = Context(env, run), load_pool(run, n)
    ctx.group(pool.values())  # the jobs grouped once, over the whole pool (job_of)
    sets = found_sets(run, n)
    got = 0
    for path in journals:
        for job_id, job in journal_results(path).items():
            results.setdefault(job_id, {})[model] = job
            got += 1
        entry = {"path": os.path.abspath(path).replace(os.sep, "/"), "model": model}
        if entry not in run.data["journals"]:
            run.data["journals"].append(entry)
    write_json(run.file("fit-results.json"), results)
    ctx.results = results  # the context was read before the new results: the table grades with them
    print(f"round {n}: {got} fit results on {model} kept")
    top = table(run, ctx, n, pool, sets)[0]  # the table's first line: one order for both
    # A screen high the counted model has not checked yet: the round's count is not final, so the stop rule waits.
    jobs = collections.OrderedDict()
    for found, _, _ in sets.values():
        for i in found:
            jobs.setdefault(ctx.job_of(pool[i]), {})[i] = pool[i]
    due = run.model != SCREEN and any(screen == "high" and counted == "" and how == "checked" for screen, counted, how
                                      in (job_grades(ctx, list(posts.values())) for posts in jobs.values()))
    # A re-check that cannot run (refused by the budget) or that ran and left the highs unchecked (its fit failed):
    # the round is counted by its screen highs, and the line says so.
    refused = run.data["rounds"].get(str(n), {}).get("recheck") == "refused"
    stuck = due and (recheck or refused)
    row = {"name": top["candidate"], "count": top["high (screen)"] if stuck else top["high (counted)"],
           "screen": top["high (screen)"]}
    if stuck:
        row.update({"not_rechecked": True, **({"recheck": "refused"} if refused else {})})
    elif due:
        row["due"] = True
    run.data["rounds"][str(n)] = row
    run.save()
    print(f"round {n} best: {top['candidate']}, {top['high (counted)']} high on {run.model}")
    print(f"re-check due: tune.py fit {n} --recheck" if due and not stuck else best_line(run))


def tuned_off(row):
    """True when winner turned the row off, by the note it writes then (its day the row's "off" day); any other "off"
    is the person's (searches.py every <id> off)."""
    return f"off: tune-search {row.get('off')}" in str(row.get("note") or "")


def winner_cmd(env, n, name, apply):
    run = Run.latest(env)
    spec = read_json(run.file(f"round-{n}.json")) or {}
    cand = next((c for c in spec.get("candidates") or [] if c.get("name") == name), None)
    if cand is None:
        sys.exit(f"round {n} has no candidate {name!r}")
    today = datetime.date.today().isoformat()
    data, base = recordlib.load_or_exit(env, "searches", {
        "_about": "Saved searches: read from alert emails, or checked on a schedule (searches.py).", "searches": []})
    if not isinstance(data.get("searches"), list) or not all(isinstance(r, dict) for r in data["searches"]):
        sys.exit(f'{recordlib.shown(env, recordlib.path(env, "searches"))}: not saved searches (a JSON object with a '
                 '"searches" list of rows)')
    rows = data["searches"]
    saved = collections.defaultdict(list)  # a search saved twice: every copy follows the winner
    for r in rows:
        if r.get("method") == "script":
            saved[row_key(r)].append(r)
    want = {}
    kept, said = stt.winner_rows(cand.get("rows") or [], rows)  # 0.89.0: no term the person removed
    for line in said:
        print(line)
    for r in kept:
        want[row_key(r)] = r
    add = [k for k in want if k not in saved]
    # No round reads LinkedIn, so a candidate without a LinkedIn row says nothing against it: left as it is.
    off = [r for k, rs in saved.items() if k not in want for r in rs
           if not r.get("off") and r.get("source") != "linkedin"]
    rest = [r for k in want for r in saved.get(k, []) if r.get("off")]
    back = [r for r in rest if tuned_off(r) and r.get("source") != "linkedin"]
    for r in rest:
        if not tuned_off(r):
            print(f"stays off: search {r.get('id')} {r.get('site') or r['source']}: turned off by the person "
                  f"{r['off']} (searches.py every {r.get('id')} <days> turns it on)")
    for r in rows:  # before 0.101.0 a winner turned LinkedIn rows off; no round can say whether they are worth reading
        if r.get("source") == "linkedin" and r.get("off") and tuned_off(r):
            print(f"stays off: search {r.get('id')} {r.get('site') or 'linkedin'}: turned off by a tune run "
                  f"{r['off']}, and no round reads LinkedIn (searches.py every {r.get('id')} <days> turns it on)")
    ctx, pool = Context(env, run), load_pool(run, n)
    ctx.group(pool.values())  # the jobs grouped once, over the whole pool (job_of)
    found = found_sets(run, n)[name][0]
    jobs = collections.OrderedDict()
    for i in found:
        jobs.setdefault(ctx.job_of(pool[i]), []).append(pool[i])
    new_highs = []
    for posts in jobs.values():
        screen, counted, how = job_grades(ctx, posts)
        if counted == "high" and how == "checked" and not any(ctx.known(p) or link_key(p["url"]) in ctx.by_link
                                                                for p in posts):
            # The posting the fit check read holds the result: it goes in, so the result attaches by its id.
            new_highs.append(next((p for p in posts if run.model in ctx.results.get(p["id"], {})),
                                  next((p for p in posts if SCREEN in ctx.results.get(p["id"], {})), posts[0])))
    rules_path = stt.rules_path(env)
    print(f"winner {name} (round {n}): {len(want)} rows: {len(want) - len(add)} saved already ({len(back)} turned on "
          f"again), {len(add)} new; {len(off)} saved script rows turned off; title rules "
          + ("kept" if cand.get("rules") is None else f"replaced ({rules_path.replace(os.sep, '/')})")
          + f"; {len(new_highs)} high fits no tracker job holds, added with their fit results")
    if not apply:
        print(f"dry run: nothing was changed (tune.py winner {n} \"{name}\" --apply does it)")
        return
    next_id = max([r.get("id", 0) for r in rows], default=0)
    for k in add:
        r = want[k]
        next_id += 1
        rows.append({"id": next_id, "site": r.get("site") or r["source"], "query": "", "alert": False,
                     "gmail": "", "every_days": int(r.get("every_days") or (7 if r["source"] in WEEKLY else 1)),
                     "added": today, "last_checked": "", "last_found": None, "method": "script",
                     **{f: r[f] for f in KEY_FIELDS + ("employer",) if f != "query" and r.get(f)}})
        # 0.89.0: its terms the plugin's, each on by auto (the person's removed ones left out above).
        stt.replace(rows[-1], [t for t in str(r.get("query") or "").split(",") if stt.key(t)], "auto",
                    f"tune.py winner {n} {name}", today)
    for r in off:
        r["off"] = today  # the date, as searches.py every <id> off writes it
        r["note"] = "; ".join(x for x in (r.get("note"), f"off: tune-search {today}") if x)
    for r in back:
        r.pop("off", None)
    rules, backup = None, f"{os.path.splitext(rules_path)[0]}.before-tune-{today}.json"
    if cand.get("rules") is not None:
        compile_rules(cand["rules"])
        try:  # 0.89.0: the learned title rules carried over (searchterms.carried); an unreadable file has none
            old, _, rules_base = stt.read_rules(env)
        except stt.Fault:
            old, rules_base = None, recordlib.fingerprint(rules_path)
        rules = stt.carried(old, cand["rules"])
        compile_rules(rules)  # the merged file too, before anything is written
    # One write: the searches file's check and the title rules' under both locks; a refused one (STALE, exit 3)
    # leaves neither written.
    with recordlib.locked(env, recordlib.path(env, "searches"), *([rules_path] if rules is not None else [])):
        if rules is not None:
            stt.rules_unmoved(env, rules_path, rules_base)
        recordlib.save(env, "searches", data, base, "tune.py", indent=1)
        if rules is not None:
            before = recordlib.read_raw(rules_path)
            if before is not None and not os.path.isfile(backup):  # a second --apply keeps the person's own
                try:  # byte for byte: "utf-8" keeps a BOM as its character
                    recordlib.write_file(backup, before.decode("utf-8"))
                except UnicodeDecodeError:  # not UTF-8 (unreadable as rules): its bytes as they are
                    shutil.copyfile(rules_path, backup)
            write_json(rules_path, rules)
    print(f"saved searches: {len(add)} added, {len(off)} turned off, {len(back)} turned on again")
    if rules is not None:
        print(f"title rules: {rules_path.replace(os.sep, '/')} (the old file beside it, .before-tune-{today}.json)")
    if new_highs:
        path = run.file("new-high-fits.json")
        by_employer = collections.OrderedDict()
        for p in new_highs:
            by_employer.setdefault(p["company"] or "(no employer named)", []).append(
                {"id": p["id"], "title": p["title"], "url": p["url"], "location": p["place"], "date": p["date"],
                 "found_by": p["found_by"]})
        write_json(path, {"companies": [{"name": k, "jobs": v} for k, v in by_employer.items()]})
        # Their own results alone, the counted model's first, as one journal: sync attaches them by job id and
        # touches no other employer (a whole run's journals would re-apply other results and checks).
        journal = run.file("new-high-fits.jsonl")
        lines = []
        for i, (employer, posts) in enumerate(by_employer.items()):
            fits = [ctx.results[p["id"]].get(run.model) or ctx.results[p["id"]][SCREEN] for p in posts]
            lines.append(json.dumps({"type": "started", "agentId": f"tune{i}", "label": "prep-fit:" + employer}))
            lines.append(json.dumps({"type": "result", "agentId": f"tune{i}", "result": {"company": employer,
                                                                                     "jobs": fits}},
                                    ensure_ascii=False))
        recordlib.write_file(journal, "".join(line + "\n" for line in lines))
        company_shape = jobstore.open(env).company_shape  # a second read of the tracker, as before
        steps = [["add", "--file", path]]
        if company_shape:
            steps.append(["sync", journal, "--no-funnel"])  # no run of the funnel: no funnel row
        else:
            print(f"their fit results stay in {journal.replace(os.sep, '/')}: a flat tracker takes no sync")
        for cmd in steps:
            res = child(env, "track.py", *cmd)
            said = res.stdout.strip()
            tail = said[-1500:]
            # A job that was left out or not added (0.80.1) is named whole, also when the tail cuts its line off.
            cut = [ln for ln in said.splitlines() if ("left out:" in ln or ": not added" in ln) and ln not in tail]
            print("\n".join(cut + [tail]))
            if res.returncode:
                # After add, a second --apply finds these jobs in the tracker and syncs nothing: the sync is named.
                # A failed add wrote nothing: the winner is applied again.
                then = (f"; then: track.py sync {journal.replace(os.sep, '/')} --no-funnel" if cmd[0] == "sync"
                        else f'; then: tune.py winner {n} "{name}" --apply')
                sys.exit(f"track.py {cmd[0]} failed: {res.stderr.strip()[-300:]}{then}")
            if res.stderr.strip():
                print(res.stderr.strip(), file=sys.stderr)
    clean_cmd(env)


def clean_cmd(env):
    """Deletes the run's own cache folder, cenk-tune/<date> (in TUNE_CACHE or the system's temp folder), then
    cenk-tune when that leaves it empty. A cache an earlier version kept in TUNE_CACHE itself is left as it is, named
    in one line: that folder may hold the person's own files."""
    run = Run.latest(env)
    cache = run.data["cache"]
    if not os.path.isdir(cache):
        print(f"no cache at {cache}")
        return
    parts = cache.replace(os.sep, "/").rstrip("/").split("/")
    if len(parts) < 2 or parts[-2] != "cenk-tune":
        print(f"{cache}: the cache of an earlier version, in TUNE_CACHE itself: left as it is (its raw/ and texts/ "
              "are the run's)")
        return
    shutil.rmtree(cache)
    try:
        os.rmdir(os.path.dirname(cache))  # cenk-tune, when no other run's cache is in it
    except OSError:
        pass
    print(f"deleted the cache of raw answers: {cache}")


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("start", "round", "fit", "score", "winner", "clean"):
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):  # a posting's title or employer in any letter, on any code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(env_arg, __file__)
    cmd, rest = args[0], args[1:]
    flags = [a for a in rest if a.startswith("--")]
    plain = [a for a in rest if not a.startswith("--")]
    takes = {"start": ("--days",), "round": ("--offline",), "fit": ("--recheck",), "score": ("--recheck",),
             "winner": ("--apply",), "clean": ()}[cmd]
    unknown = [a for a in flags if a not in takes]
    if unknown:  # a typo never runs another command (--rechek was a screen fit run, its estimate spent)
        sys.exit(f"unknown option {unknown[0]} for {cmd}: tune.py --help lists them")
    if cmd == "start":
        days = 7
        if "--days" in rest:
            i = rest.index("--days")
            days = int(rest[i + 1]) if i + 1 < len(rest) and rest[i + 1].isdigit() else sys.exit("--days takes a number")
        start(env, days)
        return
    if cmd == "clean":
        clean_cmd(env)
        return
    if not plain or not plain[0].isdigit():
        sys.exit(f"{cmd} takes the round's number first")
    n = int(plain[0])
    if len(plain) > {"round": 1, "fit": 1, "winner": 2}.get(cmd, len(plain)):
        sys.exit(f"unknown argument {plain[{'winner': 2}.get(cmd, 1)]!r} for {cmd}: tune.py --help lists them")
    if cmd == "round":
        round_cmd(env, n, "--offline" in flags)
    elif cmd == "fit":
        fit_cmd(env, n, "--recheck" in flags)
    elif cmd == "score":
        if len(plain) < 2:
            sys.exit("score <n> <journal> [...]: the fit run's journal")
        score_cmd(env, n, plain[1:], "--recheck" in flags)
    elif cmd == "winner":
        if len(plain) < 2:
            sys.exit("winner <n> <candidate> [--apply]")
        winner_cmd(env, n, plain[1], "--apply" in flags)


if __name__ == "__main__":
    main()
