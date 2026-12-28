"""What leaves a posting out before any model reads it: one ordered list of named rules, each certain and free.

    out = leave_out(p, given)          # None: it goes on; else out.name, out.why
Every rule gets a posting and what this run knows (Given), and answers why the posting is out, "" when it is not.
What a rule cannot say for certain it leaves to the model stages: a doubtful posting goes on.
"""

import dataclasses
import json
import os
import re

import choices
import employers
import jsenv
import links
import model
import offers
import places
from sources import SEARCHING

PERSON = offers.PERSON
TITLE_KEYS = ("forms_out", "low", "no", "soft_no", "need")  # of apply/search-rules.json
# Engineering that builds no software, unless the title says so too: "Civil Engineer", never "Civil 3D Developer".
DISCIPLINE = re.compile(r"(?i)\b(civil|mechanical|electrical|structural|chemical|hvac|geotechnical|piping|plumbing|"
                        r"petroleum|mining)\b")  # fmt: skip
SOFTWARE = re.compile(
    r"(?i)\b(software|developer|programmer|devops|data|platform|backend|back-end|frontend|front-end|full[- ]?stack|sre|"
    r"cloud|firmware|web|machine learning|ml|ai|security|qa|automation|it)\b"
)
CUT_LIST = re.compile(r"\+\s?\d+ more")  # "Poland, Serbia, +2 more countries"


def title_rules(env):
    """The person's title rules, {key: [patterns]}: each a regular expression, matched whatever the case and accents.
    forms_out: another language's title form; low: a level too low; no: a word they drop; soft_no: one they drop unless
    the title holds a need word; need: a word every title holds. A file that is none ends the command."""
    file = env.path("SEARCH_RULES") if env.get("SEARCH_RULES") else os.path.join(env.home, "apply", "search-rules.json")
    try:
        with open(file, encoding="utf-8-sig") as f:
            held = json.load(f)
        out = {}
        for key in TITLE_KEYS:
            given = held.get(key) or []
            given = [
                g.get("pattern") if isinstance(g, dict) else g for g in ([given] if isinstance(given, str) else given)
            ]
            out[key] = [(re.compile(g, re.I), re.compile(jsenv.fold(g), re.I)) for g in given]
        return out
    except FileNotFoundError:
        return dict.fromkeys(TITLE_KEYS, ())
    except (ValueError, TypeError, AttributeError, re.error) as fault:
        raise SystemExit(
            f"{file} holds no title rules (regular expressions under {', '.join(TITLE_KEYS)}): {fault}"
        ) from fault


def holds(rules, title):
    """The word of a title one of the patterns names, "" for none."""
    hits = (w.search(title) or plain.search(jsenv.plain(title)) for w, plain in rules)
    return next((hit[0] for hit in hits if hit), "")


def words_out(rules, title):
    """Why the person's words leave a title out, "" when they do not."""
    need = holds(rules["need"], title)
    word = holds(rules["no"], title) or ("" if need else holds(rules["soft_no"], title))
    return f"a word you drop: {word}" if word else "no word you need" if rules["need"] and not need else ""


class Given:
    """What the rules of one run know: the terms a title must hold one of (words; none: any), the found jobs of
    earlier runs that are not judged yet (waiting), and the title gate by meaning (judge: vectors.py, None: off)."""

    def __init__(self, rec, words, waiting=(), judge=None):
        env = rec.env
        self.words, self.waiting, self.judge = words, set(waiting), judge
        self.scope, self.titles, self.fit = places.scope(env), title_rules(env), choices.fit_settings(env)
        self.employers, self.offers = employers.of(rec), offers.Offers(rec)
        self.seen = {links.link_key(u): i for i, job in rec.all.items() for u in all_links(job)}
        self.asked = env.get("ROW_TERMS") != "filter" and bool(self.titles["need"])


def all_links(job):
    return [u for u in (job.get("url"), job.get("apply_url"), *(job.get("other_urls") or [])) if u]


# --- the rules ---


def seen(p, given):
    old = next((given.seen[k] for k in map(links.link_key, p.links) if k in given.seen), "")
    return "" if p.job else old and f"the link of {old}"


def terms(p, given):
    """No word of the person's searches in the title. A source that was asked for the words finds them anywhere in the
    posting: there the "need" words judge instead, unless ROW_TERMS=filter."""
    source = p.found_by.split(":")[1] if p.found_by.startswith("script:") else ""
    if p.job or p.fit or not given.words or given.asked and source in SEARCHING:
        return ""
    return "" if places.has_words(p.title, given.words) else "no word of your searches"


def title(p, given):
    """The person's words, and what no software search wants. With the gate by meaning on, only the sure ones count."""
    if p.fit:  # a reader read the text itself
        return ""
    if holds(given.titles["forms_out"], p.title):
        return "a title in another language"
    if holds(given.titles["low"], p.title):
        return "a level too low"
    if given.fit.get("work_languages") and DISCIPLINE.search(p.title) and not SOFTWARE.search(p.title):
        return "another engineering"
    return choices.other_language({"title": p.title}, given.fit) or (
        "" if given.judge else words_out(given.titles, p.title)
    )


def place(p, given):
    """Every place it names is outside the person's. The one that is not becomes its place."""
    taken = next((label for label in p.labels if given.scope.takes(label)), "")
    if taken:
        p.places, p.remote = [taken, *(x for x in p.labels if x != taken)], None
    elif p.unclear or not p.places or any(CUT_LIST.search(label) for label in p.labels):
        p.unclear = True
    else:
        return "outside your places: " + "; ".join(p.labels[:3])
    return ""


def meaning(p, given):
    """The titles nearest to it are ones the person's readers left out (VECTOR_GATE=on)."""
    near = {} if not given.judge or p.fit else given.judge.titles_out([p.title])
    return "near the titles you left out" if near and given.judge.note(p.id, "title", p.title, *near[p.title]) else ""


def employer(p, given):
    return given.employers.exclusion_note(p.employer) if given.employers.excluded(p.employer) else ""


def applied(p, given):
    old, why = given.offers.repeat(p, offers.sent)
    return (f"{why} as {offers.named(old)}", old.id) if old else ""


def recorded(p, given):
    old, why = given.offers.repeat(p, lambda o: offers.blocks(o) and o.id not in given.waiting)
    return (f"{why} as {old.id}, {old.job['status']}", old.id) if old else ""


def limit(p, given):
    return given.employers.full(p.employer)


# (its name, the stage of the funnel it counts for, the rule, the reason code of a job it ends)
FILTERS = (
    ("seen before", "a", seen, "duplicate"),
    ("no term", "c", terms, "fit-hard"),
    ("title rule", "c", title, "fit-hard"),
    ("place", "b", place, "location"),
    ("title by meaning", "c", meaning, "fit-hard"),
    ("employer excluded", "a", employer, "employer-excluded"),
    ("applied to before", "a", applied, "repost"),
    ("in the records", "a", recorded, "duplicate"),
    ("employer's limit", "a", limit, "employer-limit"),
)
# Out for what it is, not for how it reads: these become jobs of the records, ended with their reason.
ENDED = ("employer excluded", "applied to before", "in the records", "employer's limit")


@dataclasses.dataclass
class Out:
    name: str
    stage: str
    code: str
    why: str
    detail: str = ""  # the earlier job it repeats


def leave_out(p, given):
    """The first rule that leaves a posting out, None when it goes on. A link the person sent passes them all but an
    excluded employer."""
    for name, stage, rule, code in FILTERS:
        why = rule(p, given) if p.found_by != PERSON or rule is employer else ""
        if why:
            return Out(name, stage, code, *([why] if isinstance(why, str) else why))
    given.waiting.discard(p.id)
    return None


def note(out):
    return model.shorten(f"{out.name}: {out.why}" if out.name != "employer excluded" else out.why, model.CAPS["note"])
