"""A saved search's terms, each with its state (0.89.0); the terms the master record gives; what each term found; the
title rules learned from the skips. One implementation for searches.py (terms, add --generated, rates --terms,
refine, rules, suggest) and tune.py (winner --apply).

A row's "terms": {"<term>": {"state": "on"|"retired"|"removed", "by": "auto"|"person", "since": "<date>", "reason":
"<why>"}}, beside its "query", which stays its live terms (the "on" ones, in order): every reader of query reads as
before. A row with no "terms" reads as before: its query's terms on, by the person. A term on in "terms" that query
lacks (query edited by hand, or by an older version's query command) reads as removed by the person; a query term
"terms" lacks or holds off reads as on, by the person. Example: {"go developer": {"state": "retired", "by": "auto",
"since": "2026-12-03", "reason": "11 graded in 30 days, none high or normal; skips: fit-hard 7; gaps: seniority 6"}}.
removed: the person's only (terms remove, or query leaving it out): never generated or added by the plugin again,
only his own add brings it back. retired: the plugin's (refine, suggest, tune), never his: not generated again for
RETIRED_DAYS.

The generator: role terms from the master record (the CV versions' titles split at " <middle dot> ": the first part
a role, the rest areas; the profile's past roles, the current first; skills by level, then recency, each with the
roles' engineer or developer noun), each with its word forms (FORMS: engineer/developer, lead/team lead), shaped for
the row's source (shape_of: a page a term, at most PAGES[source] terms; LinkedIn's OR query within LINKEDIN_MAX
characters; a board's title words, at most WORDS_MAX; an agent's role terms, at most AGENT_MAX), never a term on,
removed (on any saved row of the source: removed_terms), or retired within RETIRED_DAYS.

Per term (stats): the jobs found in the last WINDOW days by each row (the job's search) and term (its found.term; a
job without one counts for its row, "(no term)"): found, graded high, normal, long-shot, weak, and skips by reason
code and gap kind.

The title rules proposed (propose, 0.105.0): a title word clearly worse than the rest (judge: one-sided Fisher exact
on the judged jobs, Benjamini-Hochberg at BH_Q over the words that could pass) with no good fit, no word of a row's
live terms (nor of ROLE_TERMS, the record's roles or skills), no place, no stop word, no word the person's need or no
rule matches. Only the person's yes (searches.py rules learn) appends it to the title rules file's "no" (so every
reader of the rules reads it as before), kept in its "learned" list with its reason, date, judged jobs, good fits and
p. A learned rule no longer clearly worse is proposed for removal once ("asked"). A rule the person removes or
declines (rules remove, or its pattern taken out of "no" by hand) stays removed and is never proposed again.
"""
import collections
import datetime
import glob
import hashlib
import json
import os
import re
import sys
import unicodedata
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cascade  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import CITIES, COUNTRY_NAMES, FIT_CODES, fit_reason, reason_code, terms as split_terms  # noqa: E402

STATES = ("on", "retired", "removed")
BYS = ("auto", "person")
RETIRED_DAYS = 90  # a term the plugin retired is not generated again for this long
WINDOW = 30  # days of found postings a term's results count
GRADED_MIN = 10  # graded postings in WINDOW days with no high or normal fit: the term is retired
RULE_KINDS = ("domain", "scope", "stack", "seniority")
TITLE_GAPS = RULE_KINDS + ("missing_must_have",)  # a fit skip for one of these (or none named): the title's poor fit
RULES_A_RUN = 3  # at most this many title rules proposed a run, the lowest p first
BH_Q = 0.05  # the false discovery rate of the title words refine proposes (Benjamini-Hochberg)
GRADES = ("high", "normal", "long-shot", "weak")
GOOD = ("high", "normal")
# The page budget a row of a source searched by its terms (a page a term): Remote Rocketship a title page a term,
# Remotive 8 terms (the budget; collect searches every term), Himalayas search up to 3 pages a term, Workable search a page a term.
PAGES = {"remoterocketship": 8, "remotive": 8, "himalayas-search": 4, "workable-search": 8}
LINKEDIN_MAX = 200  # LinkedIn's OR query: its keywords, at most this many characters
WORDS_MAX = 8  # a board or feed read whole: its terms filter titles
AGENT_MAX = 5  # an agent row's role terms (Mercor)
# The generic word forms: a role's last word (or two) and another form of it.
FORMS = (("team lead", "tech lead"), ("tech lead", "team lead"), ("engineer", "developer"), ("developer", "engineer"),
         ("programmer", "developer"), ("lead", "team lead"))
# A role whose other form is no title: no word form. Example: "site reliability engineer", never "... developer".
NO_FORM = ("reliability engineer", "devops engineer", "solutions engineer", "support engineer", "sales engineer",
           "test engineer", "qa engineer")
COMBO_NOUNS = ("engineer", "developer", "programmer")  # a skill becomes a role with one of these: "rust engineer"
NOUNS = ("engineer", "developer", "programmer", "architect", "lead", "team lead", "tech lead")  # a role's last words
LEVELS = {"expert": 5, "advanced": 4, "strong": 4, "proficient": 4, "fluent": 4, "intermediate": 3, "good": 3,
          "working": 3, "basic": 2, "beginner": 1, "familiar": 1, "learning": 1}
LEVEL_MIN = 3  # a skill with a lower level (basic, beginner) gives no term; one with no level does
SENIORITY = re.compile(r"(?i)(?<!\w)(senior|sr|junior|jr|mid-level|mid|i{1,3}|iv)(?!\w)\.?")
WORK_MODE = re.compile(r"(?i)(?<!\w)(remote|hybrid)(?!\w)")  # no role: "Remote Backend Engineer" -> the role alone
ROLE_CUT = re.compile(r"\s[-|/" + chr(0x2013) + r"]\s|,|\(|\[|\s@\s|\sat\s")
LOOK_BACK = 14  # days a search looks back for what a new row, term, place or title rule lets through (0.103.0)
WORD = re.compile(r"[^\W\d_][^\W_]*[+#]*")
STOP = frozenset((
    "a an and or of the for to in on at by with from as is are be we our your you us eu uk usa emea apac latam "
    "remote hybrid onsite on-site office full time part contract contractor freelance permanent temporary temp "
    "fixed term job role position opening vacancy team new hiring urgent immediate start based anywhere worldwide "
    "global europe european international senior sr junior jr mid level ii iii iv i m f d w x h all").split())


class Fault(Exception):
    """A fault the person can cause: its one line."""


def key(term):
    """A term as rows and jobs compare it: one space between words, lower case (trackerlib.terms' form)."""
    return jsenv.low(" ".join(str(term or "").split()))


def checked(term):
    """A term as given, checked: a word or a phrase on one line, no comma (commas part a row's terms). Example:
    " Go  Developer " -> "go developer"."""
    k = key(term)
    if not k:
        raise Fault("a term is a word or a phrase: got none")
    if "," in k:
        raise Fault(f"a term holds no comma (commas part a row's terms): got {k[:40]!r}")
    if any(ord(c) < 32 for c in str(term)):
        raise Fault(f"a term is one line: got {k[:40]!r}")
    return k


def live(row):
    """The row's live terms, in order: its query's (the readers' list)."""
    return [key(t) for t in split_terms(row.get("query"))]


def states(row):
    """{term: entry} of a row, in order (the module doc: query wins over "terms")."""
    on = live(row)
    held = row.get("terms") if isinstance(row.get("terms"), dict) else {}
    out = {}
    for term, entry in held.items():
        if not isinstance(entry, dict) or entry.get("state") not in STATES or not key(term):
            continue  # an entry nobody can read says nothing: the query decides
        k = key(term)
        entry = {f: str(entry.get(f) or "") for f in ("state", "by", "since", "reason")}
        if entry["by"] not in BYS:
            entry["by"] = "person"
        if entry["state"] == "on" and k not in on:
            entry.update(state="removed", by="person", reason="left out of the row's query")
        out[k] = entry
    added = str(row.get("added") or "")
    for k in on:
        if out.get(k, {}).get("state") != "on":
            out[k] = {"state": "on", "by": "person", "since": added if re.fullmatch(r"\d{4}-\d\d-\d\d", added) else "",
                      "reason": ""}
    return out


def put(row, entries):
    """entries as the row's "terms", and its query their on terms, in order, each as the query spelled it before; a
    held title (no_page) of a term no longer on is dropped, as query did (0.88.0)."""
    spelled = {key(t): t.strip() for t in str(row.get("query") or "").split(",") if t.strip()}
    row["terms"] = entries
    row["query"] = ", ".join(spelled.get(k, k) for k, e in entries.items() if e["state"] == "on")
    kept = row.get("no_page") if isinstance(row.get("no_page"), dict) else {}
    if kept:
        left = {t: v for t, v in kept.items() if t in split_terms(row["query"])}
        if left:
            row["no_page"] = left
        else:
            row.pop("no_page", None)


def refused(entry, k, today):
    """The plugin's (by auto) refusal of a term (Fault): one the person removed, or one it retired less than
    RETIRED_DAYS ago. today: an ISO date."""
    if not entry:
        return
    if entry["state"] == "removed":
        raise Fault(f'"{k}" was removed by the person: only his own add brings it back')
    if entry["state"] == "retired" and blocked(entry, datetime.date.fromisoformat(str(today)[:10])):
        raise Fault(f'"{k}" was retired by the plugin on {entry.get("since") or "an unknown day"}: not added again by '
                    f"it for {RETIRED_DAYS} days")


def last(row, k=None):
    """A change that leaves the row no term (Fault): a row with none searches ROLE_TERMS, which may hold a term
    removed. k: the one term it takes off; None: a query of none."""
    what = f'"{k}" is the last term of search {row.get("id")}' if k else f"search {row.get('id')} keeps one term"
    raise Fault(f"{what}: a row with none searches ROLE_TERMS; searches.py every {row.get('id')} off turns the row "
                "off")


def change(row, term, state, by, reason, today):
    """One term's new state on the row (put); False when it holds that state already. Refusals (Fault): the plugin
    adding or retiring a term the person removed, or adding one it retired within RETIRED_DAYS; a term the row does
    not hold, retired or removed; the row's last term taken off (last)."""
    entries = states(row)
    k = checked(term)
    held = entries.get(k)
    if by == "auto" and state == "on" or by == "auto" and held and held["state"] == "removed":
        refused(held, k, today)
    if state != "on" and not held:
        raise Fault(f'search {row.get("id")} holds no term "{k}" (searches.py terms {row.get("id")} lists them)')
    if state != "on" and live(row) == [k]:
        last(row, k)
    if held and held["state"] == state and (state != "on" or held["by"] == by or by == "auto"):
        return False
    entries[k] = {"state": state, "by": by, "since": today, "reason": reason}
    put(row, entries)
    return True


def replace(row, new, by, reason, today):
    """The row's terms replaced by new (a list, in order; searches.py query, suggest's commands, tune.py winner): each
    new term on (one on already keeps its entry), each on term left out removed (by the person) or retired (by auto,
    with reason). The plugin's (by auto) refuses a term the person removed or one it retired within RETIRED_DAYS
    (refused); a query of none on a row with terms is refused (last); Fault, nothing changed. Example: query
    3 "rust engineer" on a row of "rust engineer, go developer" -> "go developer" removed by the person."""
    entries = states(row)
    keys = list(dict.fromkeys(key(t) for t in new if key(t)))
    if by == "auto":
        for k in keys:
            if entries.get(k, {}).get("state") != "on":
                refused(entries.get(k), k, today)
    if not keys and live(row):
        last(row)
    out = {}
    for k in keys:
        held = entries.get(k)
        out[k] = held if held and held["state"] == "on" else {"state": "on", "by": by, "since": today,
                                                                "reason": reason if by == "auto" else ""}
    for k, held in entries.items():
        if k in out:
            continue
        if held["state"] == "on":
            out[k] = {"state": "removed", "by": "person", "since": today, "reason": "left out of the row's query"} \
                if by == "person" else {"state": "retired", "by": "auto", "since": today, "reason": reason}
        else:
            out[k] = held
    row["query"] = ", ".join(str(t).strip() for t in new if key(t))
    put(row, out)


def seeded(row, role_terms, today, removed=()):
    """A row that never had a term of its own (it searches ROLE_TERMS: no query and no "terms" entry) before terms
    are added to it: ROLE_TERMS as its own, each on by the person, so the added terms join today's; never a term the
    person removed (removed: removed_terms of the row's source). Example: "" and ROLE_TERMS "data engineer" -> query
    "data engineer"."""
    kept = [t for t in role_terms if key(t) and key(t) not in removed]
    if not live(row) and not states(row) and kept:
        replace(row, kept, "person", "", today)


def removed_terms(rows, source):
    """The terms the person removed in any saved row of a source (tune.py winner adds none of them)."""
    return {k for r in rows if r.get("source") == source for k, e in states(r).items() if e["state"] == "removed"}


def winner_rows(candidates, rows):
    """tune.py winner's candidate rows with no term the person removed in a saved row of their source (rows), and a
    line for each term or row left out: a row whose every term he removed is dropped (with none it would search
    ROLE_TERMS). Example: 'a remotive row (Remotive) left out: the person removed each of its terms'."""
    kept, said = [], []
    for r in candidates:
        removed = removed_terms(rows, r.get("source"))
        given = [t.strip() for t in str(r.get("query") or "").split(",") if key(t)]
        out = [t for t in given if key(t) in removed]
        said += [f'"{key(t)}" left out of a {r.get("source")} row: the person removed it' for t in out]
        if out and len(out) == len(given):
            said.append(f"a {r.get('source')} row ({r.get('site') or r.get('board') or r.get('place') or 'no name'}) "
                        "left out: the person removed each of its terms")
            continue
        kept.append(dict(r, query=", ".join(t for t in given if key(t) not in removed)) if out else r)
    return kept, said


def blocked(entry, today):
    """A term the generator never adds now: on already, removed by the person, or retired within RETIRED_DAYS."""
    if not entry:
        return False
    if entry["state"] in ("on", "removed"):
        return True
    try:
        since = datetime.date.fromisoformat(entry.get("since", "")[:10])
    except ValueError:
        return True  # a retirement with no day: read as recent
    return (today - since).days < RETIRED_DAYS


# --- the generator --------------------------------------------------------------------------------------------------
def role_of(text):
    """A title or role as a search term (also searches.py suggest's): the part before a dash, bar, comma, bracket,
    " @ " or " at ", without seniority and work-mode words. Example: "Senior Backend Engineer (Remote)" -> "backend
    engineer"; "Mid-Level Go Developer at Acme" -> "go developer"; "Team Lead, Payments" -> "team lead"."""
    core = ROLE_CUT.split(str(text or ""))[0]
    core = WORK_MODE.sub(" ", SENIORITY.sub(" ", core))
    return " ".join(w for w in jsenv.low(core).replace("_", " ").split() if re.search(r"\w", w)).strip(" .-")


def forms(role):
    """The role and its other forms (FORMS: the last word or two replaced). Example: "platform engineer" ->
    ["platform engineer", "platform developer"]."""
    out = [role]
    if role.endswith(NO_FORM):
        return out
    for head, other in FORMS:
        if role == head or role.endswith(" " + head):
            out.append((role[:-len(head)] + other).strip())
            break
    return out


def skill_name(name):
    text = jsenv.low(" ".join(str(name or "").replace("_", " ").split()))
    return text if text and len(text) <= 30 and len(text.split()) <= 3 and re.fullmatch(r"[\w+#. -]+", text) else ""


def rank(level):
    if isinstance(level, (int, float)) and not isinstance(level, bool):
        return float(level)
    return float(LEVELS.get(str(level or "").strip().lower(), 0))


def year(value):
    found = re.search(r"\d{4}", str(value or ""))
    return int(found.group(0)) if found else 0


def skills_of(record):
    """The record's skill names by level (best first), then recency (last used), then their order; a pending one
    left out. Schema 2: [{key, level, last_used}]; schema 1: a list of names, or {group: [names]} or {name: level}."""
    raw = record.get("skills") if isinstance(record, dict) else None
    items = []

    def one(name, level=None, used=None, pending=False):
        name = skill_name(name)
        if name and not pending and not 0 < rank(level) < LEVEL_MIN:
            items.append((name, rank(level), year(used), len(items)))
    if isinstance(raw, list):
        for s in raw:
            if isinstance(s, str):
                one(s)
            elif isinstance(s, dict):
                one(s.get("key") or s.get("name") or s.get("skill"), s.get("level"), s.get("last_used"),
                    s.get("status") == "pending")
    elif isinstance(raw, dict):
        for k, v in raw.items():
            if str(k).startswith("_"):
                continue
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, str):
                        one(x)
                    elif isinstance(x, dict):
                        one(x.get("key") or x.get("name"), x.get("level"), x.get("last_used"),
                            x.get("status") == "pending")
            elif isinstance(v, dict):
                one(k, v.get("level"), v.get("last_used"), v.get("status") == "pending")
            elif isinstance(v, (str, int, float)) and not isinstance(v, bool):
                one(k, v)
    items.sort(key=lambda s: (-s[1], -s[2], s[3]))
    return list(dict.fromkeys(s[0] for s in items))


def cv_titles(env):
    """[(role, [areas])] of the CV versions (CV_VERSIONS_DIR/<n> <Variant>.json), by their number: each title split
    at the middle dot. A version that cannot be read gives none."""
    folder = env.path("CV_VERSIONS_DIR") if env.get("CV_VERSIONS_DIR") else ""
    out = []

    def number(path):
        found = re.match(r"\d+", os.path.basename(path))
        return (int(found.group(0)) if found else 10 ** 6, os.path.basename(path))
    names = sorted(glob.glob(os.path.join(folder, "*.json")) if folder and os.path.isdir(folder) else [], key=number)
    for path in names:
        try:
            with open(path, encoding="utf-8-sig") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        title = data.get("title") if isinstance(data, dict) else None
        if not isinstance(title, str) or not title.strip():
            continue
        parts = [p.strip() for p in title.split(chr(0xB7)) if p.strip()]
        role = role_of(parts[0]) if parts else ""
        if role:
            out.append((role, [skill_name(p) for p in parts[1:] if skill_name(p)]))
    return out


def past_roles(env):
    """The profile's past roles (employment.<employer>-<year>.role), the current one first, then the latest start."""
    import profilelib as pl
    try:
        data = pl.load(env).get("data") or {}
    except Exception:  # noqa: BLE001 - a profile that cannot be read gives no role; profilelib.py names its fault
        return []
    held = data.get("employment") if isinstance(data, dict) else None
    rows = held.values() if isinstance(held, dict) else held if isinstance(held, list) else []
    found = [(not e.get("end"), year(e.get("start")), role_of(e.get("role"))) for e in rows
             if isinstance(e, dict) and e.get("status") != "pending" and e.get("role")]
    found.sort(key=lambda r: (-int(r[0]), -r[1]))
    return [r[2] for r in found if r[2]]


def record_terms(env):
    """{"roles": [(term, why)], "skills": [names], "counts": {...}} from the master record, the CV versions and the
    profile. A master record that is there and cannot be read: Fault (its path); none: skills from nothing."""
    path = env.path("MASTER_RECORD") if env.get("MASTER_RECORD") else ""
    record = {}
    if path and os.path.exists(path):
        try:
            with open(path, encoding="utf-8-sig") as fh:
                record = json.load(fh)
        except (OSError, ValueError) as problem:
            raise Fault(f"{recordlib.shown(env, path)}: no readable master record ({type(problem).__name__})")
        if not isinstance(record, dict):
            raise Fault(f"{recordlib.shown(env, path)}: no readable master record (not a JSON object)")
    cvs = cv_titles(env)
    past = past_roles(env)
    skills = skills_of(record)
    roles, why = [], {}

    def add(term, reason):
        if term and term not in why:
            why[term] = reason
            roles.append(term)
    for role, _ in cvs:
        for n, form in enumerate(forms(role)):
            add(form, "a CV version's title" if n == 0 else f'a form of "{role}"')
    for role in past:
        for n, form in enumerate(forms(role)):
            add(form, "a past role" if n == 0 else f'a form of "{role}"')
    nouns = list(dict.fromkeys(f for r in roles for f in forms(r.split()[-1]) if r.split()[-1] in COMBO_NOUNS
                               and f in COMBO_NOUNS))
    areas = list(dict.fromkeys(a for _, parts in cvs for a in parts))
    for skill in areas + [s for s in skills if s not in areas]:
        for noun in nouns:
            add(f"{skill} {noun}", f'skill "{skill}"' if skill in skills else f'"{skill}" in a CV title')
    return {"roles": [(t, why[t]) for t in roles], "skills": list(dict.fromkeys(areas + skills)),
            "counts": {"CV titles": len(cvs), "past roles": len(past), "skills": len(skills)}}


def shape_of(row):
    """(kind, budget, words) of a row's source: "pages", "linkedin", "words" or "agent"."""
    source = str(row.get("source") or "")
    if row.get("method") != "script" or not source:
        return "agent", AGENT_MAX, f"an agent's role terms, at most {AGENT_MAX}"
    if source == "linkedin":
        return "linkedin", LINKEDIN_MAX, f"one OR query, at most {LINKEDIN_MAX} characters"
    if source in PAGES:
        per = " (up to 3 pages a term)" if source == "himalayas-search" else ""
        return "pages", PAGES[source], f"a page a term{per}, at most {PAGES[source]} terms"
    return "words", WORDS_MAX, f"title words that filter what it reads, at most {WORDS_MAX}"


def qualifier(role):
    """A role without its last words (NOUNS), as a board's title word: "platform engineer" -> "platform"; "" for a
    bare noun ("engineer")."""
    for noun in sorted(NOUNS, key=len, reverse=True):
        if role == noun:
            return ""
        if role.endswith(" " + noun):
            return role[:-len(noun)].strip()
    return role


def pool(row, made):
    """[(term, why)] the row's shape takes from record_terms' answer, in order: the role terms; a board's or feed's
    title words, the roles' qualifiers then the one-word skills of 3 letters or more (a bare "engineer" would pass
    every engineering title)."""
    kind = shape_of(row)[0]
    roles = made["roles"]
    if kind != "words":
        return roles
    out, seen = [], set()
    words = [(qualifier(t), w) for t, w in roles]
    for term, why in words + [(s, f'skill "{s}"') for s in made["skills"] if " " not in s and len(s) >= 3]:
        if term and term not in seen:
            seen.add(term)
            out.append((term, why))
    return out


def keywords(words):
    import collect_postings as cp
    return cp.linkedin_keywords(list(words))


def generated(row, made, today, budget=True, removed=()):
    """[(term, why)] the generator adds to the row: its pool's terms in order, none blocked and none the person
    removed in a saved row of its source (removed: removed_terms, as seeded and winner_rows take it), within the
    shape's budget counted with the row's live terms (budget False: the next one, whatever the count: a retired
    term's place)."""
    entries = states(row)
    on = [k for k, e in entries.items() if e["state"] == "on"]
    kind, most, _ = shape_of(row)
    out = []
    for term, why in pool(row, made):
        if blocked(entries.get(term), today) or term in removed or term in [t for t, _ in out]:
            continue
        if kind == "linkedin":
            if len(keywords(on + [t for t, _ in out] + [term])) > most:
                continue
        elif budget and len(on) + len(out) >= most:
            break
        out.append((term, why))
        if not budget:
            break
    return out


# --- what each term found -------------------------------------------------------------------------------------------
def found_day(job):
    """The day a job was found: its first history row's, else its date."""
    days = [str(h.get("date", ""))[:10] for h in job.get("history") or [] if isinstance(h, dict) and h.get("date")]
    return min(days, default=str(job.get("found_date") or job.get("date") or "")[:10])


def term_of(job):
    """The term that found a job (found.term; found_term in a flat row), "" for an older job."""
    found = job.get("found") if isinstance(job.get("found"), dict) else {}
    return key(job.get("found_term") or found.get("term") or "")


def outcome(job, prep):
    """A job's fit result: a grade of GRADES, "skip" (a skip by the fit check), or None (not graded)."""
    grade = prep.get("grade") or job.get("grade")
    if grade in GRADES:
        return grade
    if skip_code(job, prep):
        return "skip"
    return None


def skip_code(job, prep):
    """The reason code of a fit skip ("" for no fit skip): the row's, else its note's."""
    if job.get("status") != "skipped":
        return ""
    code = reason_code(job)
    said = str(job.get("note") or job.get("outcome") or "")
    if not code and (said.startswith("fit:") or prep.get("action") == "skip"):
        code = fit_reason(job.get("note") or job.get("outcome") or prep.get("reason"))[0]
    return code if code in FIT_CODES else ""


def gap_kinds(prep, job=None):
    """The gap kinds of a skip: its fit record's gaps; a job with no fit record dropped by the requirements stage
    (cascade.drop_kind of its note): that stage's kind. Example: "fit: a hard gap: domain: load calculations
    (requirements check)" -> ["domain"]."""
    kinds = [str(g.get("kind")) for g in prep.get("gaps") or [] if isinstance(g, dict) and g.get("kind")]
    if not kinds and not prep and job is not None:
        kinds = [cascade.drop_kind(job.get("note") or job.get("outcome"))]
    return list(dict.fromkeys(k for k in kinds if k))


def skip_day(job):
    days = [str(h.get("date", ""))[:10] for h in job.get("history") or []
            if isinstance(h, dict) and h.get("status") == "skipped" and h.get("date")]
    return max(days, default=found_day(job))


def counter():
    return {"found": 0, **{g: 0 for g in GRADES}, "skip": 0, "codes": collections.Counter(),
            "gaps": collections.Counter()}


def stats(jobs, prep_of, today):
    """{(row id as text, term or ""): counter} of the jobs found in the last WINDOW days."""
    since = (today - datetime.timedelta(days=WINDOW)).isoformat()
    out = collections.defaultdict(counter)
    for job in jobs:
        sid = str(job.get("search") or "")
        if not sid or found_day(job) < since:
            continue
        prep = prep_of(job)
        c = out[(sid, term_of(job))]
        c["found"] += 1
        result = outcome(job, prep)
        if result:
            c[result] += 1
        code = skip_code(job, prep)
        if code:  # a fit skip, a cut weak or long-shot fit too: its code and its gaps' kinds
            c["codes"][code] += 1
            c["gaps"].update(gap_kinds(prep, job))
    return out


def graded(c):
    return sum(c[g] for g in GRADES) + c["skip"]


def mostly(c):
    """The commonest gap kind, else skip code, else grade, of a term's results."""
    for counts in (c["gaps"], c["codes"], collections.Counter({g: c[g] for g in GRADES if c[g]})):
        if counts:
            return counts.most_common(1)[0][0]
    return "no result"


def why_retired(c):
    """A retired term's reason: its counts, the commonest skip codes and gap kinds."""
    parts = [f"{graded(c)} graded in {WINDOW} days, none high or normal"]
    if c["codes"]:
        parts.append("skips: " + ", ".join(f"{k} {n}" for k, n in c["codes"].most_common(2)))
    if c["gaps"]:
        parts.append("gaps: " + ", ".join(f"{k} {n}" for k, n in c["gaps"].most_common(2)))
    return "; ".join(parts)


def line(c):
    """A term's results in one line's tail."""
    out = f"found {c['found']} | " + " | ".join(f"{g} {c[g]}" for g in GRADES)
    if c["codes"]:
        out += f" | skipped {sum(c['codes'].values())}: " + ", ".join(f"{k} {n}" for k, n in c["codes"].most_common())
        if c["gaps"]:
            out += "; gaps " + ", ".join(f"{k} {n}" for k, n in c["gaps"].most_common())
    return out


# --- the title rules learned ----------------------------------------------------------------------------------------
def rules_path(env):
    """The person's title rules (SEARCH_RULES, default apply/search-rules.json)."""
    return env.path("SEARCH_RULES") if env.get("SEARCH_RULES") else os.path.join(env.home, "apply", "search-rules.json")


def rule_text(value):
    """A title rule's regular expression: the value itself, or a list's members joined by "|", each a regular
    expression or an entry {"pattern": <regex>, "reason": <why>} (a learned rule; 0.89.0). Example: ["sales",
    {"pattern": "surveyor", "reason": "skipped 6 times"}] -> "(?:sales)|(?:surveyor)"."""
    if isinstance(value, list):
        parts = [x.get("pattern") if isinstance(x, dict) else x for x in value]
        return "|".join(f"(?:{x})" for x in parts if isinstance(x, str) and x)
    return value


def plain_rule(text):
    """A title rule's expression for a title in plain letters (jsenv.plain): each word of three letters or more with
    an accent as its plain one. What stays as written: a shorter word (a Turkish two-letter "is" with its cedilla is
    no English "is"), a character class, an escape and a group's name. Example: "développeur|[äöü]" ->
    "developpeur|[äöü]"."""
    out, i = [], 0
    while i < len(text):
        c, start = text[i], i
        if c == "\\":
            i += 2
        elif c == "[":
            i += 2 if text[i + 1:i + 2] == "^" else 1
            i += 2 if text[i:i + 1] == "\\" else 1  # the first member: a "]" there is one, an escape two letters
            while i < len(text) and text[i] != "]":
                i += 2 if text[i] == "\\" else 1
            i += 1
        elif text.startswith(("(?P<", "(?P="), i):
            i = text.find(">" if text[i + 3] == "<" else ")", i) + 1 or len(text)
        elif c.isalpha():
            while i < len(text) and (text[i].isalpha() or unicodedata.combining(text[i])):
                i += 1
            word = text[start:i]
            if len(word) > 2 and not word.isascii():
                # a letter that becomes two (the sharp s) stays one for a "?" or "*" after it
                word = "".join(p if len(p) < 2 else f"(?:{p})" for p in map(jsenv.plain, word))
            out.append(word)
            continue
        else:
            i += 1
        out.append(text[start:i])
    return "".join(out)


def plain_title(title):
    """A title in plain letters for plain_rule's expression, by the same limit: a word of one or two letters with an
    accent stays as written. Example: "KIDEMLİ Geliştirici" -> "kidemli gelistirici"."""
    title = unicodedata.normalize("NFC", title).replace("i" + chr(0x307), "i")  # a lower i with a dot of its own
    return re.sub(r"[^\W\d_]+", lambda m: jsenv.plain(m[0]) if len(m[0]) > 2 or m[0].isascii() else m[0], title)


class TitleRule:
    """A title rule as every script asks it (0.104.0): the person's regular expression, matched whatever the case and
    the accents, on the title as written and then in plain letters. Example: the rule "geliştirici" matches
    "GELİŞTİRİCİ" and "Gelistirici". The rule and the title stay as they are."""

    def __init__(self, value):
        text = rule_text(value)
        self.written = re.compile(text, re.I)
        plain = plain_rule(text)
        try:
            self.plain = self.written if plain == text else re.compile(plain, re.I)
        except re.error:  # a rule its plain form breaks: the rule as written alone
            self.plain = self.written

    def search(self, title):
        hit = self.written.search(title)
        if hit or (title.isascii() and self.plain is self.written):
            return hit
        return self.plain.search(plain_title(title))


def rule_ok(value):
    """True for a title rule's value as rule_text reads it: none, a text, or a list of texts and {"pattern"} entries."""
    if isinstance(value, list):
        return all(isinstance(x, str) or isinstance(x, dict) and isinstance(x.get("pattern", ""), str) for x in value)
    return value is None or isinstance(value, str)


def with_pattern(value, pat):
    """A rule's value with a learned pattern added, in the value's own shape: a list gets it as a member, a text
    "|<pattern>". Example: ["junior"] -> ["junior", "(?<!\\w)sales(?!\\w)"]."""
    if isinstance(value, list):
        return value + [pat]
    return f"{value}|{pat}" if value else pat


def read_rules(env):
    """(the rules file as an object, or None when there is none, its path, its fingerprint: "" for none; save_rules
    takes it). One that cannot be read: Fault. "no" and "need" are a text or a list (rule_text)."""
    path = rules_path(env)
    try:
        bytes_read = recordlib.read_raw(path) if os.path.exists(path) else None
        if bytes_read is None:
            return None, path, ""
        raw = json.loads(bytes_read.decode("utf-8-sig"))
    except (OSError, ValueError) as problem:
        raise Fault(f"{recordlib.shown(env, path)}: not readable as title rules ({type(problem).__name__})")
    if not isinstance(raw, dict) or not rule_ok(raw.get("no")) or not rule_ok(raw.get("need")) \
            or not isinstance(raw.get("learned", []), list):
        raise Fault(f"{recordlib.shown(env, path)}: not readable as title rules (a JSON object of regular expressions)")
    return raw, path, hashlib.sha256(bytes_read).hexdigest()


def rules_unmoved(env, path, base):
    """STALE, exit 3, when the rules file changed since read_rules gave base: to call under recordlib.locked."""
    if recordlib.fingerprint(path) != base:
        recordlib.stale(env, path)


def save_rules(env, path, raw, base):
    """The rules file written whole, when unchanged since it was read (base): the check and the replace one step under
    its lock; another session's change in between ends STALE, exit 3, nothing written."""
    with recordlib.locked(env, path):
        rules_unmoved(env, path, base)
        recordlib.write_file(path, rules_text(raw))


def pattern(word):
    """A learned word as a part of "no": the word whole, case aside. Example: "sales" -> (?<!\\w)sales(?!\\w)."""
    return r"(?<!\w)" + re.escape(word) + r"(?!\w)"


def learned(raw):
    """The rules file's learned entries: [{key, word, pattern, reason, count, date[, removed]}]."""
    return [e for e in (raw or {}).get("learned") or [] if isinstance(e, dict) and isinstance(e.get("word"), str)]


def has_pattern(raw, entry):
    """True while the learned word's pattern is in "no" (an entry with no pattern: its word's)."""
    pat = entry.get("pattern") if isinstance(entry.get("pattern"), str) and entry.get("pattern") else \
        pattern(entry["word"])
    return pat in (rule_text(raw.get("no")) or "")


def unlearn(raw, word, today, how):
    """Take a learned word's pattern out of "no" and mark it removed (never learned again); False when no such word
    is learned and kept. The word is the learned one whatever its case and accents (jsenv.plain)."""
    entry = next((e for e in learned(raw)
                  if jsenv.plain(e["word"]) == jsenv.plain(word) and not e.get("removed")), None)
    if entry is None:
        return False
    pat = entry.get("pattern") or pattern(entry["word"])

    def without(text):
        for part in ("|" + pat, pat + "|", pat):
            if part in text:
                return text.replace(part, "", 1)
        return text
    if isinstance(raw.get("no"), list):  # each member, a text or an entry {"pattern"}; one that held it alone goes
        members = []
        for x in raw["no"]:
            old = x.get("pattern") if isinstance(x, dict) else x
            new = without(old) if isinstance(old, str) else old
            if new != old and not new:
                continue
            members.append(x if new == old else dict(x, pattern=new) if isinstance(x, dict) else new)
        raw["no"] = members
    else:
        raw["no"] = without(str(raw.get("no") or ""))
    entry.update(removed=today, by=how)
    return True


# Regions and large cities a title names while no saved job's place does (0.103.0). A name that is also a role's or a
# tool's word is left out: Nice, Reading, Bath, Mobile, Split, Phoenix.
PLACE_NAMES = """europe european eu eea emea dach benelux nordics nordic scandinavia baltics balkans iberia mena apac
latam asia africa america americas oceania scotland wales england london manchester birmingham leeds bristol edinburgh
glasgow belfast dublin paris lyon marseille toulouse bordeaux lille nantes strasbourg berlin hamburg munich frankfurt
stuttgart dusseldorf leipzig dresden hannover bremen dortmund cologne nuremberg amsterdam rotterdam utrecht eindhoven
hague brussels antwerp ghent luxembourg zurich geneva basel bern lausanne vienna graz linz salzburg rome milan turin
naples bologna florence venice verona genoa palermo bari catania padua madrid barcelona valencia seville malaga bilbao
zaragoza lisbon porto braga athens thessaloniki istanbul ankara izmir bursa antalya warsaw cracow wroclaw gdansk poznan
lodz katowice prague brno ostrava bratislava budapest bucharest cluj iasi timisoara sofia plovdiv varna zagreb ljubljana
belgrade skopje sarajevo tirana kyiv kiev lviv odesa vilnius kaunas riga tallinn helsinki tampere espoo stockholm
gothenburg malmo oslo bergen copenhagen aarhus reykjavik nicosia limassol valletta york boston chicago seattle austin
denver atlanta dallas houston miami toronto montreal vancouver dubai riyadh doha cairo singapore bangalore bengaluru
hyderabad mumbai delhi pune chennai tokyo osaka seoul shanghai beijing sydney melbourne brisbane auckland""".split()


def place_words(*lists):
    """The words of places, as titles are compared with them (jsenv.plain): each list's texts, PLACE_NAMES, every
    country's names (trackerlib.COUNTRY_NAMES) and the cities' other names (trackerlib.CITIES). Example: ["Gotham City"]
    -> {"gotham", "city", and the names every call gives: "italya", "italien", "milano", "germany", ...}."""
    texts = [t for part in lists for t in part if t]
    texts += [n for k, names in COUNTRY_NAMES.items() for n in (k, *names)] + [*CITIES, *CITIES.values(), *PLACE_NAMES]
    return {w for t in texts for w in WORD.findall(jsenv.plain(t))}


def worse(a, n, b, m):
    """One-sided Fisher exact: the chance of a or fewer good fits among n jobs when the a + b good fits of n + m jobs
    fall at random (1.0 when either side is empty). Example: worse(0, 20, 40, 180) -> 0.0089."""
    total, good = n + m, a + b
    if not n or not m:
        return 1.0
    return sum(comb(good, k) * comb(total - good, n - k) for k in range(a + 1)
               if k <= good and n - k <= total - good) / comb(total, n)


def bh(ps, q=BH_Q):
    """The keys Benjamini-Hochberg passes at false discovery rate q: the largest i with the i-th lowest p <= i*q/m,
    and every key up to it. Example: {"a": 0.001, "b": 0.04, "c": 0.5} -> ["a"]."""
    order = sorted(ps, key=lambda k: (ps[k], str(k)))
    last = 0
    for i, k in enumerate(order, 1):
        if ps[k] <= i * q / len(order):
            last = i
    return order[:last]


def judged(job, prep):
    """A job's fit as the title rules are judged on it: True for a high or normal grade, False for a long-shot or weak
    grade and for a fit skip whose gaps name a title kind (TITLE_GAPS) or none, None otherwise (a skip for the place,
    pay or another kind; no result). Example: skipped fit-hard with a domain gap -> False."""
    result = outcome(job, prep)
    if result in GRADES:
        return result in GOOD
    if result == "skip":
        kinds = gap_kinds(prep, job)
        return False if not kinds or set(kinds) & set(TITLE_GAPS) else None
    return None


def judged_jobs(jobs, prep_of, today):
    """(job, prep, fit) of each judged job (judged), any date; a job found and skipped before WINDOW days with no prep
    in its row is judged on its row alone (no prep file opened). Example: a weak "Sales Engineer" -> (job, {},
    False)."""
    since = (today - datetime.timedelta(days=WINDOW)).isoformat()
    for job in jobs:
        prep = (prep_of(job) or {}) if "prep" in job or found_day(job) >= since or skip_day(job) >= since else {}
        fit = judged(job, prep)
        if fit is not None:
            yield job, prep, fit


def fit_words(jobs, prep_of, today):
    """The words of the judged jobs' titles (judged_jobs), one count a job: {plain word: [judged, good]}, the totals
    [judged, good], {plain word: Counter of its spellings} and {plain word: Counter of the title gap kinds of its jobs
    not good}. Two spellings count as one (jsenv.plain: "Geliştirici", "gelistirici"). Example: 3 judged "Sales
    Engineer" jobs, 1 good -> seen["sales"] == [3, 1]."""
    seen, total = collections.defaultdict(lambda: [0, 0]), [0, 0]
    written, kinds = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for job, prep, fit in judged_jobs(jobs, prep_of, today):
        words = {jsenv.plain(w): w for w in WORD.findall(jsenv.low(job.get("title") or prep.get("title") or ""))}
        total[0] += 1
        total[1] += fit
        found = set(gap_kinds(prep, job)) & set(TITLE_GAPS) if not fit else set()
        for w, spelled in words.items():
            seen[w][0] += 1
            seen[w][1] += fit
            written[w][spelled] += 1
            for kind in found:
                kinds[w][kind] += 1
    return seen, total, written, kinds


def learned_numbers(entry):
    """(judged, good) a learned rule was learned on: its count (before 0.105.0 its skips) and its good fits (none
    before 0.105.0). Example: {"count": 6} -> (6, 0)."""
    n, g = entry.get("count"), entry.get("good")
    n = n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else 0
    return n, g if isinstance(g, int) and not isinstance(g, bool) and 0 <= g <= n else 0


def judge(raw, seen, total, q=BH_Q):
    """The tests of the title words and learned rules ({key: p}) and the keys Benjamini-Hochberg passes at q (clearly
    worse). A word's key is its plain form: tested when it could pass (Tarone: no good fit among its jobs gives p <= q;
    a rarer word cannot and does not widen the correction), is no stop word, has 2 or more letters, was never learned
    nor declined, and is in fewer than every judged title; its p is worse() of its jobs against the rest. A learned
    rule in "no" has the key ("learned", plain word), tested the same way on the numbers it was learned on against
    today's rest: the titles it matches now are dropped before any fit check and have no grade. Example: 80 good of
    400 judged; a word in 40 titles with no good fit -> p 7.8e-05, clearly worse."""
    n_all, g_all = total
    ps = {}
    known = {jsenv.plain(e["word"]) for e in learned(raw)}
    for w, (n, g) in seen.items():
        if w not in STOP and len(w) >= 2 and w not in known and n < n_all and worse(0, n, g_all, n_all - n) <= q:
            ps[w] = worse(g, n, g_all - g, n_all - n)
    for e in learned(raw):
        n, g = learned_numbers(e)
        rest_n, rest_g = max(n_all - n, 0), max(g_all - g, 0)
        if not e.get("removed") and has_pattern(raw, e) and worse(0, n, rest_g + g, rest_n) <= q:
            ps[("learned", jsenv.plain(e["word"]))] = worse(g, n, rest_g, rest_n)
    return ps, set(bh(ps, q))


def propose(raw, rows, jobs, prep_of, today, also=(), places=(), most=RULES_A_RUN):
    """What refine proposes (0.105.0: no rule is written without the person's yes, searches.py rules learn):
    [(word, kind, judged, p)], the clearly worse title words (judge) with no good fit, lowest p first, at most `most`
    (None: all); [(entry, p)], each learned rule in "no" not clearly worse on its numbers and never asked before (p
    None: too few jobs to test); [words] whose learned pattern the person took out of "no" by hand (to mark removed).
    raw: the rules file (None: none); also: more terms whose words are never proposed (ROLE_TERMS, the record's roles
    and skills, the rows' terms before the run); places: the words of places (place_words), never proposed either
    (0.103.0). A word the person's need or no matches is never proposed. kind: the title gap kind most of its skips
    name, else "fit". A word is named as most titles write it (0.104.0). Example: 80 good of 400 judged, 40 judged
    "Sales Engineer" jobs, none good, 30 skipped for domain -> [("sales", "domain", 40, 7.8e-05)]."""
    try:
        need, no = (TitleRule(raw[k]) if raw and raw.get(k) and rule_text(raw[k]) else None
                    for k in ("need", "no"))
    except (re.error, TypeError) as problem:
        raise Fault(f"the title rules: need or no is no regular expression ({problem}): searches.py rules names it")
    gone = [e["word"] for e in learned(raw) if not e.get("removed") and not has_pattern(raw, e)]
    own = {w for t in [*(t for r in rows for t in live(r)), *also] for w in jsenv.plain(t).split()}
    seen, total, written, kinds = fit_words(jobs, prep_of, today)
    ps, ok = judge(raw, seen, total)
    out = []
    for w in ok:
        if isinstance(w, tuple) or seen[w][1] or w in own or w in places:
            continue
        word = written[w].most_common(1)[0][0]
        if (need and need.search(word)) or (no and no.search(word)):
            continue
        out.append((word, kinds[w].most_common(1)[0][0] if kinds[w] else "fit", seen[w][0], ps[w]))
    out.sort(key=lambda x: (x[3], x[0]))
    stale = []
    for e in learned(raw):
        key = ("learned", jsenv.plain(e["word"]))
        if not e.get("removed") and not e.get("asked") and has_pattern(raw, e) and key not in ok:
            stale.append((e, ps.get(key)))
    return out if most is None else out[:most], stale, gone


def carried(old, new):
    """The title rules tune.py winner writes (new) with the old file's learned rules: each kept one appended to "no"
    when new lacks it, in "no"'s own shape (with_pattern: a list gets a member), each one the person removed kept
    removed (never learned again)."""
    entries = learned(old)
    out = dict(new)
    if entries:
        out["learned"] = entries
        for e in entries:
            pat = e.get("pattern")
            if not e.get("removed") and isinstance(pat, str) and pat and pat not in (rule_text(out.get("no")) or ""):
                out["no"] = with_pattern(out.get("no"), pat)
    return out


def add_rule(raw, word, kind, n, today, good=None, p=None):
    """Append a learned word to "no" and to "learned": its reason (gap kind), count (judged jobs; before 0.105.0 its
    skips), date, and from 0.105.0 its good fits and p. Example: ("sales", "domain", 40, "2026-12-17", 0, 0.0002)."""
    pat = pattern(word)
    raw["no"] = with_pattern(raw.get("no"), pat)
    entry = {"key": "no", "word": word, "pattern": pat, "reason": kind, "count": n, "date": today}
    if good is not None:
        entry.update(good=good, p=float(f"{p:.2g}"))
    raw.setdefault("learned", []).append(entry)


def decline(raw, word, today):
    """Keep a word the person declined as a removed learned entry (no date, reason or count): never proposed. Example:
    {"key": "no", "word": "sales", "pattern": "(?<!\\w)sales(?!\\w)", "removed": "2026-12-17", "by": "person"}."""
    raw.setdefault("learned", []).append({"key": "no", "word": word, "pattern": pattern(word), "removed": today,
                                          "by": "person"})


def rules_text(raw):
    """The rules file as written: one-space indent, as the template."""
    return json.dumps(raw, ensure_ascii=False, indent=1) + "\n"
