"""What the screening scripts still ask of the search's old script. It goes when they are moved: the spoken languages an
ad asks for belong to adstops.py; workflow_args.py and vectors.py find the rest in places, filters and searches."""

import json
import re

import filters
import jsenv
import places
import profilelib
import searches
import store

ENV = None  # set by the caller
PLACES = []


def load_places(env):
    """Fills PLACES and returns the regions a remote job may hire from."""
    scope = places.scope(env)
    PLACES[:] = scope.office
    return scope.remote


def saved_rows(env):
    return searches.rows(store.read(env))


title_rules = filters.title_rules


def title_out(title, rules, software=False):
    sure = filters.holds(rules["forms_out"], title) or filters.holds(rules["low"], title)
    other = software and filters.DISCIPLINE.search(title) and not filters.SOFTWARE.search(title)
    return sure or ("another engineering" if other else filters.words_out(rules, title))


# --- the spoken languages an ad asks for, and the records do not list ---

NATIVE_NAMES = {
    "deutsch": "german",
    "turkce": "turkish",
    "espanol": "spanish",
    "castellano": "spanish",
    "francais": "french",
    "italiano": "italian",
    "portugues": "portuguese",
    "nederlands": "dutch",
    "polski": "polish",
    "svenska": "swedish",
    "norsk": "norwegian",
    "dansk": "danish",
    "suomi": "finnish",
    "cestina": "czech",
    "magyar": "hungarian",
    "romana": "romanian",
}
CODES = {
    "en": "english",
    "de": "german",
    "tr": "turkish",
    "es": "spanish",
    "fr": "french",
    "it": "italian",
    "pt": "portuguese",
    "nl": "dutch",
    "pl": "polish",
    "sv": "swedish",
    "no": "norwegian",
    "nb": "norwegian",
    "da": "danish",
    "fi": "finnish",
    "cs": "czech",
    "hu": "hungarian",
    "ro": "romanian",
}


def language_words(text):
    """A language entry's words, a native name or a lone code as its English name: "Deutsch (C1)" holds "german"."""
    plain = jsenv.plain(text)
    code = re.fullmatch(r"\s*([a-z]{2})(?:[-_][a-z]{2})?\s*", plain)
    if code and code[1] in CODES:
        return {CODES[code[1]]}
    return {NATIVE_NAMES.get(w, w) for w in re.findall(r"[a-z]+", plain)}


def known_languages():
    """The languages of the person's profile and career record; empty when neither names one."""
    try:
        with open(ENV.path("MASTER_RECORD"), encoding="utf-8-sig") as f:
            record = json.load(f)
    except (OSError, ValueError, SystemExit):
        record = {}
    try:
        person = (profilelib.load(ENV).get("data") or {}).get("person") or {}
    except (Exception, SystemExit):  # noqa: BLE001 - a profile nobody can read leaves the record's
        person = {}
    named = (
        x.get("language") if isinstance(x, dict) else x
        for held in (person, record)
        for x in held.get("languages") or []
    )
    return {w for name in named if name for w in language_words(name)}


ASK_NEAR = 40
ASK_NAMES = "|".join(sorted(set(CODES.values()) | set(NATIVE_NAMES), key=len, reverse=True))
LANGUAGE_NAME = re.compile(rf"\b({ASK_NAMES})(?:kenntniss\w*)?\b")
AMBIGUOUS = ("polish", "romana")
ASK_SENTENCE, ASK_PART = re.compile(r"[.;:|\n]"), re.compile(r"[.;:|\n,]")
ASK_STRONG = re.compile(
    r"\b(?:[abc][12]|fluent\w*|fluency|mother tongue|madrelingua|proficien\w*|"
    r"verhandlungssicher\w*|fliessend\w*|muttersprach\w*|courant|fluente)\b"
    rf"|\bnative(?:[- ](?:speaker|level|language|proficiency)\b|\s*\)|\s+(?:{ASK_NAMES})\b)"
    rf"|\b(?:{ASK_NAMES}) (?:nativ[oa]|fluid[oa]|bilingue)\b"
)
ASK_NEED = re.compile(
    r"\b(?:business[- ]level|required|mandatory|must|essential|excellent|very good|sehr gut\w*|"
    r"obligatoire|indispensab\w*|imprescindib\w*|se requiere|requerid[oa]|erforderlich|"
    r"voraussetzung|zwingend)\b"
)
ASK_PLUS = re.compile(
    r"\b(?:plus|nice[- ]to[- ]have|advantage\w*|bonus|preferred|desirable|ideally|beneficial|asset|"
    r"welcome|von vorteil|wunschenswert|un atout|gradit\w*|valorable\w*|se valora\w*|"
    r"deseable\w*)\b"
)
ASK_NOT = re.compile(
    r"\b(?:not(?! only| optional)|no(?! less)|cannot|without|nicht(?! nur| verhandelbar)|keine?|ohne|senza|sin|pas|"
    r"non(?=[ -](?:e|richiest\w*|necessari\w*|required|mandatory|obbligatori\w*)\b))\b|n't\b"
)
ASK_ORIGIN = re.compile(
    r"\s+(?:(?!and\b|or\b|for\b|with\b|to\b|as\b|in\b|is\b|at\b|level\b|language\b|speak)[\w-]+\s+)?"
    r"(?:banks?|banking|clients?|customers?|markets?|offices?|compan(?:y|ies)|subsidiar(?:y|ies)|"
    r"entit(?:y|ies)|startups?|start-ups?|teams?|laws?|tax(?:es)?|regulations?|regulators?|"
    r"authorit(?:y|ies)|partners?|suppliers?|industry|sector|economy|gmbh|holidays?|citizens?\w*|"
    r"residents?|residency|passport|payroll)\b"
)
ASK_LABEL = re.compile(rf"[^.;|\n,:]*:\s*(?:an?\s+)?(?:[\w-]+\s+){{0,2}}{ASK_PLUS.pattern}")


def _around(flat, m, cut):
    """The text around a match, ASK_NEAR characters a side at most, ended each side at the first cut."""
    lo, hi = max(0, m.start() - ASK_NEAR), m.end() + ASK_NEAR
    cuts = [c.end() for c in cut.finditer(flat, lo, m.start())]
    stop = cut.search(flat, m.end(), hi)
    return flat[cuts[-1] if cuts else lo : stop.start() if stop else hi]


def asked_languages(text):
    """Example: "Sehr gute Deutschkenntnisse" asks {"german"}; "Spanish is a plus", "a German bank" ask nothing."""
    flat, out = jsenv.plain(text or ""), set()
    for m in LANGUAGE_NAME.finditer(flat):
        name, part = m[1], _around(flat, m, ASK_PART)
        if (
            ASK_PLUS.search(part)
            or ASK_NOT.search(part)
            or ASK_LABEL.match(flat, m.end())
            or ASK_ORIGIN.match(flat, m.end())
        ):
            continue
        near = part if name in AMBIGUOUS else _around(flat, m, ASK_SENTENCE)
        if ASK_STRONG.search(near) or name not in AMBIGUOUS and ASK_NEED.search(part):
            out |= language_words(name)
    return out


def language_asked_out(text):
    asked = asked_languages(text)
    known = known_languages() if asked else set()
    missing = sorted(asked - known) if known else []
    return "a required language the records do not list: " + ", ".join(missing) if missing else ""
