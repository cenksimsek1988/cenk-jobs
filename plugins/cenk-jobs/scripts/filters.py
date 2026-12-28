"""What leaves a posting out before any model reads it: one ordered list of named rules, each certain and free.

    out = leave_out(p, given)          # None: it goes on; else out.name, out.why
Every rule gets a posting and what this run knows (Given), and answers why the posting is out, "" when it is not.
What a rule cannot say for certain it leaves to the model stages: a doubtful posting goes on.
"""

import dataclasses
import re
import sys

import employers
import grade
import jsenv
import links
import model
import offers
import places
import settings
import store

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
    file = env.path("SEARCH_RULES")
    held = store.read_json(file) or {}
    try:
        return {key: [_pattern(rule) for rule in _listed(held.get(key))] for key in TITLE_KEYS}
    except (TypeError, AttributeError, re.error) as fault:
        keys = ", ".join(TITLE_KEYS)
        sys.exit(f"{file} holds no title rules (regular expressions under {keys}): {fault}")


def _listed(rules):
    """The rules of a key: a list of them, or one alone."""
    return [rules] if isinstance(rules, str) else rules or []


def _pattern(rule):
    """(the rule as written, the rule without accents). A rule is a text, or {"pattern": <text>, ...}."""
    text = rule["pattern"] if isinstance(rule, dict) else rule
    return re.compile(text, re.I), re.compile(jsenv.fold(text), re.I)


def holds(rules, title):
    """The word of a title one of the patterns names, "" for none."""
    for pattern, without_accents in rules:
        hit = pattern.search(title) or without_accents.search(jsenv.plain(title))
        if hit:
            return hit[0]
    return ""


def words_out(rules, title):
    """Why the person's words leave a title out, "" when they do not."""
    needed = holds(rules["need"], title)
    dropped = holds(rules["no"], title) or ("" if needed else holds(rules["soft_no"], title))
    if dropped:
        return f"a word you drop: {dropped}"
    return "no word you need" if rules["need"] and not needed else ""


class Given:
    """What the rules of one run know."""

    def __init__(self, rec, words, waiting=()):
        env = rec.env
        self.words = words  # a title must hold one of these terms; none: any title
        self.waiting = set(waiting)  # the found jobs of earlier runs that nobody judged yet
        self.gate = settings.value(env, "VECTOR_GATE") == "on"  # titles are judged by meaning after this
        self.scope = places.scope(env)
        self.titles = title_rules(env)
        self.work = grade.work_languages(env)
        self.employers = employers.of(rec)
        self.offers = offers.Offers(rec)
        self.seen = {links.link_key(u): i for i, job in rec.all.items() for u in all_links(job)}


def all_links(job):
    return [u for u in (job.get("url"), job.get("apply_url"), *(job.get("other_urls") or [])) if u]


# --- the rules ---


def seen(p, given):
    if p.job:
        return ""
    old = next((given.seen[k] for k in map(links.link_key, p.links) if k in given.seen), "")
    return f"the link of {old}" if old else ""


def terms(p, given):
    """No word of the person's searches in the title."""
    if p.job or p.fit or not given.words:
        return ""
    return "" if places.has_words(p.title, given.words) else "no word of your searches"


def title(p, given):
    """The person's words, and what no software search wants. With the title gate on, only the sure ones count."""
    if p.fit:  # a reader read the text itself
        return ""
    if holds(given.titles["forms_out"], p.title):
        return "a title in another language"
    if holds(given.titles["low"], p.title):
        return "a level too low"
    if given.work and DISCIPLINE.search(p.title) and not SOFTWARE.search(p.title):
        return "another engineering"
    return "" if given.gate else words_out(given.titles, p.title)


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


def employer(p, given):
    return given.employers.exclusion_note(p.employer) if given.employers.excluded(p.employer) else ""


def applied(p, given):
    """(why, the earlier job), as `recorded` too."""
    old, why = given.offers.repeat(p, offers.sent)
    return (f"{why} as {offers.named(old)}", old.id) if old else ""


def recorded(p, given):
    old, why = given.offers.repeat(p, lambda o: offers.blocks(o) and o.id not in given.waiting)
    return (f"{why} as {old.id}, {old.job['status']}", old.id) if old else ""


def limit(p, given):
    return given.employers.full(p.employer)


# (its name, the rule, the reason code of a job it ends)
FILTERS = (
    ("seen before", seen, "duplicate"),
    ("no term", terms, "fit-hard"),
    ("title rule", title, "fit-hard"),
    ("place", place, "location"),
    ("employer excluded", employer, "employer-excluded"),
    ("applied to before", applied, "repost"),
    ("in the records", recorded, "duplicate"),
    ("employer's limit", limit, "employer-limit"),
)
# Out for what it is, not for how it reads: these become jobs of the records, ended with their reason.
ENDED = ("employer excluded", "applied to before", "in the records", "employer's limit")


@dataclasses.dataclass
class Out:
    name: str
    code: str
    why: str
    repeats: str = ""  # the earlier job


def leave_out(p, given):
    """The first rule that leaves a posting out, None when it goes on. A link the person sent passes them all but an
    excluded employer."""
    for name, rule, code in FILTERS:
        if p.found_by == PERSON and rule is not employer:
            continue
        why = rule(p, given)
        if why:
            return Out(name, code, *([why] if isinstance(why, str) else why))
    given.waiting.discard(p.id)
    return None


def note(out):
    """The note of the job it ends."""
    return model.shorten(f"{out.name}: {out.why}" if out.name != "employer excluded" else out.why, model.CAPS["note"])
