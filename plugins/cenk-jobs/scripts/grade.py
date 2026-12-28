"""How a fit check's gaps become a grade. The agent names each gap and its kind; the grade is worked out here alone.

    rules = grade.rules(env)               # the person's settings, languages and places
    grade.graded(prep, rules)              # the prep with its grade; a skip with its reason when it does not go on

A gap of kind "hard" ends the job. Else the kinds of the other gaps count, however many gaps one kind has: 0 high,
1 normal, 2 long-shot, 3 or more weak; an industry with nothing near it in the record counts twice. APPLY_FITS,
LONG_SHOTS_PER_DAY and WEAK_PER_DAY say how far down the person goes. A programming language alone never ends a job: it
is one gap."""

import json
import os
import re
import typing

import choices
import model
import paylib
import places
import store

SOFT = ("missing_must_have", "pay_below", "seniority", "stack", "domain", "scope", "relocation")
KINDS = (*SOFT, "hard")
GRADES = ("high", "normal", "long-shot", "weak")  # by how many kinds of gaps: 0, 1, 2, 3 or more
CUTS = {"long-shot": "LONG_SHOTS_PER_DAY", "weak": "WEAK_PER_DAY"}
WIDE = re.compile(  # a region, not one country: a posting that hires there always passes
    r"(?i)\b(worldwide|anywhere|global(ly)?|international(ly)?|europe(an union)?|eu|eea|emea|latam|apac|americas|"
    r"north america|asia|africa|middle east)\b"
)
# The programming languages and platforms a title can name: "Go-to-market" names no Go, "JavaScript" no Java.
STACKS = {
    "Go": r"\bGo\b(?!-| +(?:to|live|above|beyond|the)\b)|(?i:\bgolang\b)", "C#/.NET": r"\bC#|\.NET\b|(?i:\bdotnet\b)",
    "Python": r"(?i)\bpython\b", "Rust": r"\bRust\b", "Java": r"(?i)\bjava\b(?!\s*script)|\bj2ee\b|\bspring boot\b",
    "Kotlin": r"(?i)\bkotlin\b", "Scala": r"(?i)\bscala\b", "Groovy": r"(?i)\bgroovy\b", "Clojure": r"(?i)\bclojure\b",
    "C++": r"C\+\+", "Ruby": r"(?i)\bruby\b", "PHP": r"(?i)\bphp\b", "JavaScript": r"(?i)\bjavascript\b|\bnode\.?js\b",
    "TypeScript": r"(?i)\btypescript\b", "Swift": r"\bSwift\b", "Objective-C": r"(?i)\bobjective-c\b",
    "Dart": r"\bDart\b", "Elixir": r"(?i)\belixir\b", "Erlang": r"(?i)\berlang\b", "Haskell": r"(?i)\bhaskell\b",
    "Perl": r"(?i)\bperl\b", "Android": r"(?i)\bandroid\b", "iOS": r"\biOS\b", "Flutter": r"(?i)\bflutter\b",
    "SAP": r"\bSAP\b|\bABAP\b", "Salesforce": r"(?i)\bsalesforce\b", "ServiceNow": r"(?i)\bservice[ -]?now\b",
    "Frontend": r"(?i)^(?!.*\b(?:back[ -]?end|full[ -]?stack)\b).*\bfront[ -]?end\b",
}  # fmt: skip


class Rules(typing.NamedTuple):
    fits: str  # APPLY_FITS: normal, or high (only fits with no gap)
    long: int  # LONG_SHOTS_PER_DAY
    weak: int  # WEAK_PER_DAY
    work: frozenset  # the languages and platforms the person has used at work
    wanted: list  # the places and remote regions they take
    banned: list  # the places they do not


def rules(env):
    return Rules(choices.value(env, "APPLY_FITS")[0], *choices.per_day(env), work_languages(env), *scope(env))


def stacks_in(text):
    return {name for name, words in STACKS.items() if re.search(words, str(text or ""))}


def work_languages(env):
    """The person's own list: {"work_languages": ["Java"]} in the fit settings file."""
    file = env.path("FIT_SETTINGS") if env.get("FIT_SETTINGS") else os.path.join(store.folder(env), "fit-settings.json")
    if not os.path.isfile(file):
        return frozenset()
    with open(file, encoding="utf-8-sig") as f:
        return frozenset(stacks_in(", ".join(json.load(f).get("work_languages") or [])))


def scope(env):
    """(the places and remote regions the person takes, those they do not)."""
    held = places.scope_in(places.search_scope(env))

    def of(key, setting):
        return held[key] if held[key] is not None else places.terms(env.get(setting))

    return of("any_mode_places", "PLACES") + of("remote_regions", "REMOTE_REGIONS"), of("not_places", "NOT_PLACES")


# --- the gaps the code finds itself ---


def with_title(gaps, title, work):
    """The gaps, with one of kind stack for a title that names only languages or platforms the person has not worked in,
    when the fit check gave none. Example: "Lead Golang Engineer" for Java; never "Java/Kotlin Engineer"."""
    gaps = [g if isinstance(g, dict) else {"kind": "hard", "what": str(g)} for g in gaps or []]
    named = stacks_in(title)
    if not work or not named or named & work or any(g.get("kind") == "stack" for g in gaps):
        return gaps
    what = f"the title asks {', '.join(sorted(named))}"
    return [*gaps, {"kind": "stack", "what": what, "closest": "none", "held": "no"}]


def hires_elsewhere(countries, rules):
    """Why a remote job hires only outside the person's places, "" when it does not say so. Example: ["Poland"] for
    someone in Italy; never ["Poland", "Italy"] nor ["Europe"]."""
    named = [str(c).strip() for c in countries or [] if str(c).strip()]
    fits = (WIDE.search(c) or places.in_place(c, rules.wanted) and not places.in_place(c, rules.banned) for c in named)
    if not named or not rules.wanted or any(fits):
        return ""
    return f"hires only in {', '.join(named)}, outside the person's places"


def outside(location, rules):
    """Whether a listing's place is none of the person's; one that names no place is not."""
    named = places.NO_PLACE.sub("", places.english(location))
    return bool(named) and bool(hires_elsewhere([location], rules))


A_YEAR = {"year": 1, "month": 14, "day": 230, "hour": 1880}  # generous: a wrong pass costs less than a wrong skip


def pay_gap(stated, figure):
    """The gap between an ad's highest pay ({"top": 50000, "currency": "EUR", "per": "year"}) and the person's figure
    for its place ("75000 EUR gross a year"): more than 10% under is hard. None when there is no gap or no comparison;
    its words hold no figure."""
    own = paylib.figure(figure)
    if not own or not stated or not stated.get("top") or stated.get("currency", "").upper() != own[1]:
        return None
    share = stated["top"] * A_YEAR.get(stated.get("per"), 1) / (own[0] * A_YEAR[own[2]])
    if stated.get("per") == own[2]:
        share = stated["top"] / own[0]
    if share >= 1:
        return None
    under = share < 0.9
    return {"kind": "hard" if under else "pay_below", "what": "pay " + ("far " if under else "") + "under the pay rule"}


# --- the grade ---


def kinds(gaps):
    """How many kinds of soft gaps. Example: Go and Kubernetes missing are 1 (stack); a payments background with nothing
    near it is 2."""
    alone = any(g.get("kind") == "domain" and str(g.get("closest") or "none").strip().lower() == "none" for g in gaps)
    return len({g.get("kind") for g in gaps}) + alone


def grade(prep, rules):
    """(grade, reason): a reason means the job does not go on. "unread" waits: its text was not read in full."""
    gaps = prep.get("gaps") or []
    hard = [str(g.get("what", "")) for g in gaps if g.get("kind") not in SOFT]
    hard += [why for why in [hires_elsewhere(prep.get("hires_in"), rules)] if why]
    if hard:
        return "", "a hard gap: " + "; ".join(hard)
    if prep.get("read", "full") != "full":
        return "unread", "unread: the posting was not read in full"
    what, n = "; ".join(str(g.get("what", "")) for g in gaps), kinds(gaps)
    if not n and prep.get("must_haves") == [] and not prep.get("requirements"):
        n, what = 1, "no must-haves read"  # nothing was checked: never high
    word = GRADES[min(n, 3)]
    if word in CUTS and not {"long-shot": rules.long, "weak": rules.weak}[word]:
        return word, f"{word}: {n} soft gap kinds ({CUTS[word]}=0): {what}"
    if word == "normal" and rules.fits == "high":
        return word, f"not a high fit (APPLY_FITS=high): {what}"
    return word, ""


def graded(prep, rules):
    """The prep with its grade, a skip with its reason when the person does not go that far down."""
    if prep.get("action") != "apply" or "gaps" not in prep and "requirements" not in prep:
        return prep
    prep = {**prep, "gaps": with_title(prep.get("gaps"), prep.get("title"), rules.work)}
    word, why = grade(prep, rules)
    return {**prep, "grade": word, **({"action": "skip", "reason": why} if why else {})}


def lacks(prep):
    """What a fit misses of what the ad plainly asks, with nothing near it: such a job is listed, and prepared only when
    the person says so. A move and a lower pay are the person's to weigh, not something they lack."""
    gaps = [g for g in prep.get("gaps") or [] if g.get("held") == "no" and g["kind"] not in ("relocation", "pay_below")]
    return [g["what"] for g in gaps]


# --- a stored fit, graded again ---

OWN_CODES = ("fit-hard", "fit-cut-apply-fits", "fit-cut-long-shots")  # a skip that grade() made itself
OWN_WORDS = re.compile(r"(fit:\s*)?(a hard gap: |unread: |(long-shot|weak): \d+ soft gap|not a high fit \()")


def regraded(prep, rules, code=""):
    """A stored fit under today's rules: the grade's own cut undone, then graded. A skip the fit check made itself (a
    closed posting) stays. code: the job's reason."""
    own = code in OWN_CODES if code in model.REASONS else OWN_WORDS.match(str(prep.get("reason") or ""))
    if prep.get("action") == "skip" and own:
        prep = {**prep, "action": "apply", "reason": ""}
    return graded(prep, rules)


def setting_cut(job, env):
    """The setting that cut a skipped fit and no longer would, "" when none. Example: "APPLY_FITS" for a job cut as "not
    a high fit" once APPLY_FITS is normal."""
    code, detail = model.reason(job), job.get("reason_detail") or ""
    if not code:  # an older job has only its note
        code, detail = model.fit_reason(job.get("note"))
    if code == "fit-cut-apply-fits":
        return "APPLY_FITS" if choices.value(env, "APPLY_FITS")[0] != "high" else ""
    if code != "fit-cut-long-shots":
        return ""
    if detail not in CUTS.values():
        detail = CUTS["weak" if re.match(r"(fit:\s*)?weak", str(job.get("note") or "")) else "long-shot"]
    return detail if int(choices.value(env, detail)[0]) > 0 else ""
