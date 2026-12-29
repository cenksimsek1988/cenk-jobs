"""What the records say of an employer, and what the person's rules make of it.

    book = employers.of(rec)               # rec: store.read(env), or the records inside store.edit(env)
    book.judge("Acme")["verdict"]          # exclude | discuss | allow
    book.record("Acme", {"defence": {"status": "flagged", "level": "direct", "fact": ..., "source_url": ...}})

apply/employer-checks.json holds one entry an employer:
    checks     {category: {status, level, fact, source_url, checked}}, with the second check's own_level beside it
    decisions  [{date, verdict, category, by}]: the person's word, or a screen's that named no finding (by: "screen")
    group      true: the entry covers its units too ("Acme" covers "Acme Cloud")
    aliases, not_same, limit, screened (the day of the last full check), environment (what employee reviews say; it
    changes no verdict)
A finding counts with a source link and a level; without them it is a lead. The verdict is worked out at each read and
never stored. Only "exclude" stops an application; "discuss" is asked once the employer answers.
"""

import datetime
import difflib
import hashlib
import json
import pathlib
import re
import typing

import links
import model
import names
import store

PLUGIN = pathlib.Path(__file__).resolve().parent.parent
STATUSES = ("flagged", "clear", "unknown")
LEVELS = ("direct", "indirect", "undecided")  # undecided: nobody could settle it; the person is asked
OWN_LEVELS = ("direct", "indirect", "none")  # none: no tie by the person's own rules
ACTS = {"direct": ("exclude", "discuss", "allow"), "indirect": ("exclude", "discuss", "warn", "allow")}
DECISIONS = ("exclude", "allow")
FOUND = ("status", "level", "fact", "source_url")  # what makes a finding another one
OWN = ("own_level", "own_excluded", "own_why", "own_checked", "own_rules")
ALIKE = 0.85  # two names this alike may be one employer: asked, never assumed


def read_plugin(*parts):
    return json.loads(PLUGIN.joinpath(*parts).read_text(encoding="utf-8"))


def rules(env):
    """The person's rules, each category the plugin knows and they do not name added. A word the rules do not know
    counts as "discuss": the person decides."""
    out = read_plugin("templates", "employer-rules.json")
    file = env.path("EMPLOYER_RULES") if env.get("EMPLOYER_RULES") else ""
    own = store.read_json(file) or {}
    if not isinstance(own, dict):
        raise SystemExit(f"{file} is no JSON object")
    out.update({k: v for k, v in own.items() if k != "categories"})
    for category, given in (own.get("categories") or {}).items():
        out["categories"][category] = {**out["categories"].get(category, {}), **given}
    for category in out["categories"].values():
        for key, level in (("action", "direct"), ("indirect", "indirect")):
            if category.get(key) not in ACTS[level]:
                category[key] = "discuss"
    return out


def link_in(source):
    found = re.search(r"https?://\S{1,500}", str(source or ""))
    return found[0].rstrip(",;") if found else ""


def counts(check):
    return check.get("status") == "flagged" and check.get("level") in LEVELS and bool(link_in(check.get("source_url")))


def level_of(check):
    """The level that counts for the person: their own rules' when a second check gave one."""
    return check["own_level"] if check.get("own_level") in OWN_LEVELS else check.get("level", "")


def in_force(decisions):
    """(the decision on the whole employer or None, {category: decision}). One on the whole employer replaces every
    earlier one."""
    whole, per = None, {}
    for decision in decisions:
        if decision.get("category"):
            per[decision["category"]] = decision
        else:
            whole, per = decision, {}
    return whole, per


def of(rec):
    """The records' one Book, made at its first use."""
    if not hasattr(rec, "employer_book"):
        rec.employer_book = Book(rec)
    return rec.employer_book


class Exclusion(typing.NamedTuple):
    """Why an employer is excluded."""

    by_person: list  # the person's own decisions
    by_rule: bool  # a finding their rules exclude
    when_screened: list  # the decisions of a screen, which named no finding
    labels: list  # {label, level} of the categories. level: "" for a direct tie, or one that no finding shows
    findings: list  # {fact, source, checked} of those categories


class Book:
    def __init__(self, rec):
        self.rec = rec
        self.entries = rec["employer-checks"].setdefault("employers", {})
        self.rules = rules(rec.env)
        self._index()

    # --- which employer a name is ---

    def _index(self):
        """What the entries' names lead to; worked out again after each change."""
        self._found, self._judged = {}, {}  # {name: what match and judge gave}
        self.filed = {}  # {a key of a name: the first entry that has it}
        self.known = {}  # {entry: the keys of its name and its aliases}
        self.groups = {}  # the same of the entries that cover their units
        for name, entry in self.entries.items():
            called = [name, *entry.get("aliases", [])]
            self.known[name] = [names.keys(n) for n in called]
            for key in (key for n in called for key in names.filed(n)):
                self.filed.setdefault(key, name)
            if entry.get("group"):
                self.groups[name] = self.known[name]

    def match(self, name):
        """(the entry's name, how, [the entries it may be]); how: exact, group, possible or none."""
        if name not in self._found:
            hits = {self.filed[k] for k in names.sought(name) if k in self.filed}
            group = self.group_of(name)
            if hits:
                out = (min(hits, key=list(self.entries).index), "exact", [])
            elif group:
                out = (group, "group", [])
            else:
                possible = self._possible(name)
                out = ("", "possible" if possible else "none", possible)
            self._found[name] = out
        return self._found[name]

    def group_of(self, name, but=""):
        """The group entry that covers a name, "" when none does."""
        mine = names.keys(name)
        covers = (g for g, keys in self.groups.items() if g != but and any(names.covers(k, mine) for k in keys))
        return next(covers, "")

    def _possible(self, name):
        """The entries whose name is only alike: the person is asked."""
        mine, out = frozenset.union(*names.keys(name)), []
        for entry, known in self.known.items():
            if any(names.same(name, other) for other in self.entries[entry].get("not_same") or []):
                continue
            theirs = {key for whole, bracket in known for key in whole | bracket}
            if any(_alike(a, b) for a in mine for b in theirs):
                out.append(entry)
        return sorted(out)[:5]

    def entry(self, name):
        """The employer's own entry, or its group's; {} when nobody checked it."""
        return self.entries.get(self.match(name)[0], {})

    # --- what is known ---

    def checks(self, name):
        """{category: check}: its own, and its group's where it has none."""
        found, how, _ = self.match(name)
        out = {}
        group = self.group_of(name, but=found) if how == "exact" and not self.entries[found].get("group") else ""
        for held in (self.entries.get(group, {}), self.entries.get(found, {})):
            for category, check in (held.get("checks") or {}).items():
                if check.get("status") != "unknown" or category not in out:
                    out[category] = {k: v for k, v in check.items() if k != "history"}
        return out

    def decisions(self, name):
        """in_force of an employer: its own whole decision wins; else its group's, and its own on a category, which
        never allows what the group excludes."""
        found, how, _ = self.match(name)
        own = in_force(self.entries[found].get("decisions") or []) if how == "exact" else (None, {})
        if own[0]:
            return own
        group = self.group_of(name, but=found if how == "exact" else "")
        whole, per = in_force((self.entries.get(group) or {}).get("decisions") or [])
        for category, decision in own[1].items():
            said = [d["verdict"] for d in (whole, per.get(category)) if d]
            if decision["verdict"] == "exclude" or "exclude" not in said:
                per[category] = decision
        return whole, per

    # --- the verdict ---

    def judge(self, name):
        """Everything one name comes to: its verdict, the findings with what each does, the second checks due."""
        if name not in self._judged:
            self._judged[name] = self._judge(name)
        return self._judged[name]

    def _judge(self, name):
        found, how, possible = self.match(name)
        checks, (whole, per) = self.checks(name), self.decisions(name)
        decided = [d for d in (whole, *per.values()) if d]
        settled = whole and whole.get("by") != "screen"  # a screen's word leaves its findings to be read
        findings, due = [], []
        for category, check in checks.items():
            setting = self.rules["categories"].get(category)
            if settled or category in per or not setting or not counts(check):
                continue
            level = level_of(check)
            findings.append({"category": category, "label": setting.get("label", category), "level": level,
                             "act": _act(setting, level, check.get("own_excluded")), "fact": check.get("fact", ""),
                             "source": link_in(check["source_url"])})  # fmt: skip
            if not whole and self.second_check_due(category, check):
                due.append(category)
        acts = {f["act"] for f in findings} | {d["verdict"] for d in decided}
        if "exclude" in acts:
            verdict = "exclude"
        else:
            verdict = "discuss" if "discuss" in acts or due or possible else "allow"
        known = decided or any(check["status"] in ("flagged", "clear") for check in checks.values())
        return {"name": name, "match": how, "matched": found, "possible": possible, "verdict": verdict,
                "decided": decided, "findings": findings, "due": due, "checks": checks,
                "never_checked": how != "possible" and not known}  # fmt: skip

    def excluded(self, name):
        return self.judge(name)["verdict"] == "exclude"

    def asks(self, name, act="discuss"):
        """The findings the person decides on (act="warn": the ones they only want to hear of); none once they decided
        on the whole employer."""
        seen = self.judge(name)
        if any(not d.get("category") for d in seen["decided"]):
            return []
        return [f for f in seen["findings"] if f["act"] == act]

    def why(self, name):
        """The verdict's reasons, a line each."""
        seen = self.judge(name)
        out = []
        for d in seen["decided"]:
            who = "excluded when screened" if d.get("by") == "screen" else f"the person decided {d['verdict']}"
            out.append(f"{who} on {d.get('date', '?')}" + (f" ({d['category']})" if d.get("category") else ""))
        out += [f"{f['act']}: {f['label']} ({f['level']}): {f['fact'][:160]}" for f in seen["findings"]]
        out += [f"second check due: {', '.join(seen['due'])}"] if seen["due"] else []
        out += [f"may be {', '.join(seen['possible'])}: employer.py alias, or alias --not"] if seen["possible"] else []
        return out + (["never checked"] if seen["never_checked"] else [])

    def exclusion_note(self, name):
        """The note of a job whose employer is excluded. Example: "employer excluded: Defence industry"."""
        seen = self.judge(name)
        no = [d for d in seen["decided"] if d["verdict"] == "exclude"]
        reasons = [f["label"] for f in seen["findings"] if f["act"] == "exclude"]
        reasons += [self.label(d["category"]) for d in no if d.get("category")]
        other = "when screened" if any(d.get("by") == "screen" for d in no) else "your decision"
        return "employer excluded: " + (", ".join(dict.fromkeys(reasons)) or other)

    def label(self, category):
        """A category in the words of the rules. Example: "Defence industry"."""
        return self.rules["categories"].get(category, {}).get("label", category)

    def exclusion(self, name):
        """Why an employer is excluded, as the dashboard tells it: by the categories the person named, else those their
        rules exclude, else every one with a finding."""
        seen = self.judge(name)
        no = [d for d in seen["decided"] if d["verdict"] == "exclude"]
        by_person = [d for d in no if d.get("by") != "screen"]
        ruled = [f["category"] for f in seen["findings"] if f["act"] == "exclude"]
        flagged = [category for category, check in seen["checks"].items() if counts(check)]
        named = [d["category"] for d in by_person if d.get("category")] or ruled or flagged
        labels, findings = [], []
        for category in dict.fromkeys(named):
            check = seen["checks"].get(category, {})
            level = level_of(check)
            level = level if level in ("indirect", "undecided", "none") else ""
            labels.append({"label": self.label(category), "level": level})
            if check:
                source = link_in(check.get("source_url"))
                findings.append({"fact": check.get("fact", ""), "source": source, "checked": check["checked"]})
        return Exclusion(by_person, bool(ruled), [d for d in no if d not in by_person], labels, findings)

    # --- the second check: a finding held against the person's own notes ---

    def notes_key(self, category):
        notes = " ".join(str((self.rules["categories"].get(category) or {}).get("notes") or "").split())
        return hashlib.sha256(notes.encode()).hexdigest()[:12] if notes else ""

    def second_check_due(self, category, check):
        """A finding in a category with notes waits for their word: never yet given, or given under other notes."""
        key = self.notes_key(category)
        if not key or check["status"] != "flagged":
            return False
        if check.get("own_level") not in OWN_LEVELS:
            return check.get("level") != "undecided"
        return check.get("own_rules") != key

    def second_check(self, name, category, level, why="", excluded=False):
        """The person's own notes held against a finding. excluded: their words exclude it, whatever its level does."""
        check = self.checks(name).get(category) or {}
        if check.get("status") != "flagged" or level not in OWN_LEVELS:
            raise SystemExit(f"{name} has no finding in {category}, or {level!r} is none of {', '.join(OWN_LEVELS)}")
        own = {"own_level": level, "own_excluded": excluded and level != "none", "own_why": why,
               "own_checked": model.today(), "own_rules": self.notes_key(category)}  # fmt: skip
        self.record(name, {category: {**check, **own}})

    # --- writing ---

    def _own(self, name):
        """The employer's own entry to change; a unit of a group gets one of its own."""
        found, how, _ = self.match(name)
        return self.entries[found] if how == "exact" else self.entries.setdefault(name, {"checks": {}})

    def record(self, name, checks):
        """Results of a check. "unknown" never replaces one; another finding keeps the one before in its history."""
        held = self._own(name).setdefault("checks", {})
        for category, check in checks.items():
            if category not in self.rules["categories"]:
                raise SystemExit(f"unknown category {category!r}: one of {', '.join(self.rules['categories'])}")
            check, old = _as_kept(check), held.get(category)
            if old and check["status"] == "unknown":
                continue
            if old and any(old.get(k) != check.get(k) for k in FOUND):
                before = {k: v for k, v in old.items() if k != "history"}
                check["history"] = [*old.get("history", []), {**before, "until": model.today()}]
            elif old:
                check = {**{k: old[k] for k in (*OWN, "history") if k in old}, **check}
            held[category] = check
        self._index()

    def decide(self, name, verdict, category="", by="", group=False):
        entry = self._own(name)
        more = {k: v for k, v in (("category", category), ("by", by)) if v}
        entry.setdefault("decisions", []).append({"date": model.today(), "verdict": verdict, **more})
        if group:
            entry["group"] = True
        self._index()

    def limit(self, name, most, days=0):
        """The employer's own limit on applications; 0 takes it away."""
        entry = self._own(name)
        entry.pop("limit", None)
        if most:
            entry["limit"] = {"max": most, "date": model.today(), **({"days": days} if days else {})}

    def reviews(self, name, finding):
        """What employee reviews say; "no reviews found" never replaces a rating."""
        entry = self._own(name)
        if finding.get("reviews") or not (entry.get("environment") or {}).get("reviews"):
            entry["environment"] = {**finding, "checked": model.today()}
        return entry["environment"]

    def alias(self, saved, other):
        found, how, _ = self.match(saved)
        owner, whose, _ = self.match(other)
        if how != "exact":
            raise SystemExit(f"{saved!r} is no saved employer")
        if whose == "exact" and owner != found:
            raise SystemExit(f"{other!r} is {owner!r} already")
        self.entries[found].setdefault("aliases", []).append(other)
        self._index()

    def apart(self, one, other):
        for name, not_this in ((one, other), (other, one)):
            found, how, _ = self.match(name)
            if how == "exact":
                self.entries[found].setdefault("not_same", []).append(not_this)
        self._index()

    def screened(self, name):
        """Whether a full check was done lately enough to count."""
        return model.screen_fresh(self.entry(name).get("screened", ""))

    def full_check_done(self, name):
        self._own(name)["screened"] = model.today()

    # --- lists over the jobs ---

    def full(self, name):
        """Why no more applications go to an employer: its own stated limit is reached; "" when it is not."""
        for entry_name, entry in self.entries.items():
            limit = entry.get("limit") or {}
            if not limit or not names.same(entry_name, name):
                continue
            since = ""
            if limit.get("days"):
                since = (datetime.date.today() - datetime.timedelta(limit["days"])).isoformat()
            sent = 0
            for job in self.rec.all.values():
                if model.is_sent(job) and job["applied"] >= since and names.same(job["employer"], entry_name):
                    sent += 1
            if sent >= limit["max"]:
                return f"{entry_name}: {sent} of {limit['max']} applications sent (its limit)"
        return ""

    def running(self):
        """{employer: [job id]} of the applications sent and not over."""
        out = {}
        for job_id, job in self.rec.all.items():
            if model.is_sent(job) and not model.over(self.rec.all, job_id)[0]:
                out.setdefault(job["employer"], []).append(job_id)
        return out

    def owns_site(self, site):
        """Whether a sign-in belongs to one excluded employer alone: "Workday · Acme" does, "Greenhouse" is
        everybody's."""
        if "·" in site:
            return self.excluded(site.split("·")[-1].strip())
        shared = links.BOARD.search(site) or links.PER_EMPLOYER.fullmatch(site) or links.platform_key(site) != "other"
        return not shared and self.excluded(site)


def _as_kept(check):
    """A check's result as the entry keeps it: a finding with no level or no source is a lead, its status unknown."""
    check = {k: v for k, v in check.items() if v not in (None, "")}
    if check["status"] == "flagged" and not counts(check):
        check = {**{k: v for k, v in check.items() if k in ("fact", "source_url", "quick")}, "status": "unknown"}
    elif check["status"] != "flagged":
        check.pop("level", None)
    return {"checked": model.today(), **check}


def _act(setting, level, excluded=False):
    """What a finding of this level does by the person's rules. excluded: their own notes exclude it."""
    if excluded:
        return "exclude"
    if level == "undecided":
        return "ask"
    if level == "none":
        return "not counted"
    return setting["action" if level == "direct" else "indirect"]


def _alike(one, two):
    """Whether two names may be one employer's: the words of one are in the other, or they are nearly the same."""
    mine, theirs = set(one.split()), set(two.split())
    if mine <= theirs or theirs <= mine:
        return True
    ratio = difflib.SequenceMatcher(None, one, two, autojunk=False)
    return ratio.real_quick_ratio() >= ALIKE and ratio.quick_ratio() >= ALIKE and ratio.ratio() >= ALIKE


def research(name):
    """Published facts the plugin holds about an employer: leads to read again at their source, never a finding."""
    rows = read_plugin("data", "employer-research.json")["employers"]
    return next((row["facts"] for row in rows if names.same(row["name"], name)), [])


def review_finding(reviews, rating="", scale="5", complaints="", source=""):
    """What employee reviews say, checked: topics only, never a review's own text."""
    topics = [t.strip() for t in complaints.split(";") if t.strip()]
    if not str(reviews).isdigit():
        raise SystemExit("reviews=<how many> is a whole number; 0 when none were found")
    if not int(reviews):
        return {"reviews": 0}
    try:
        rating, scale = float(rating), float(scale)
    except ValueError:
        raise SystemExit("rating= and scale= are numbers") from None
    if not 0 < rating <= scale <= 100 or not link_in(source):
        raise SystemExit("a rating is between 0 and its scale, and needs source=<link>")
    if len(topics) > 6 or any(len(t) > 60 for t in topics):
        raise SystemExit("complaints= takes at most 6 topics of a few words, split by ;")
    out = {"rating": rating, "scale": scale, "reviews": int(reviews), "source_url": source}
    return {**out, "complaints": topics} if topics else out
