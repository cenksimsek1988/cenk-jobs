"""How a fit check's gaps become a grade. The agent names each gap and its kind; the grade is worked out here alone.

    rules = grade.rules(env)                      # the person's settings, languages and places
    grade.graded(prep, "Backend Engineer", rules)   # the prep with its grade, or a skip with its reason

A gap of kind "hard" ends the job. Else the kinds of the other gaps count, however many gaps one kind has: 0 high,
1 normal, 2 long-shot, 3 or more weak; an industry with nothing near it in the record counts twice. A weak fit never
goes on; APPLY_FITS and LONG_SHOTS_PER_DAY say how far down the person goes. A programming language alone never ends a
job: it is one gap. A posting nobody could read is graded "unread": the person asked for it all the same."""

import re
import typing

import fx
import places
import settings

SOFT = ("missing_must_have", "pay_below", "seniority", "stack", "domain", "scope", "relocation")
KINDS = (*SOFT, "hard")
GRADES = ("high", "normal", "long-shot", "weak")  # by how many kinds of gaps: 0, 1, 2, 3 or more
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
    work: frozenset  # the languages and platforms the person has used at work
    wanted: list  # the places and remote regions they take
    banned: list  # the places they do not


def rules(env):
    scope = places.scope(env)
    fits, wanted = settings.value(env, "APPLY_FITS"), scope.office + scope.remote
    return Rules(fits, long_shots(env), work_languages(env), wanted, scope.never)


def long_shots(env):
    return int(settings.value(env, "LONG_SHOTS_PER_DAY"))


def stacks_in(text):
    return {name for name, words in STACKS.items() if re.search(words, text)}


def work_languages(env):
    return frozenset(stacks_in(settings.value(env, "WORK_LANGUAGES")))


# --- the gaps the code finds itself ---


def title_gap(title, gaps, work):
    """[a gap of kind stack] for a title that names only languages or platforms the person has not worked in, when the
    fit check gave none. Example: "Lead Golang Engineer" for Java; never "Java/Kotlin Engineer"."""
    named = stacks_in(title)
    if not work or not named or named & work or any(gap["kind"] == "stack" for gap in gaps):
        return []
    return [{"kind": "stack", "what": f"the title asks {', '.join(sorted(named))}", "closest": "none", "held": "no"}]


def hires_elsewhere(countries, rules):
    """Why a remote job hires only outside the person's places, "" when it does not say so. Example: ["Poland"] for
    someone in Italy; never ["Poland", "Italy"] nor ["Europe"]."""

    def fine(country):
        taken = places.in_place(country, rules.wanted) and not places.in_place(country, rules.banned)
        return taken or WIDE.search(country)

    if not countries or not rules.wanted or any(map(fine, countries)):
        return ""
    return f"hires only in {', '.join(countries)}, outside the person's places"


def outside(location, rules):
    """Whether a listing's place is none of the person's; one that names no place is not."""
    named = places.NO_PLACE.sub("", places.english(location))
    return bool(named) and bool(hires_elsewhere([location], rules))


A_YEAR = {"year": 1, "month": 14, "day": 230, "hour": 1880}  # generous: a wrong pass costs less than a wrong skip


# Units a euro, near enough to tell a pay far under the rule; a currency that moves fast (TRY) is not compared.
ROUGHLY = {"EUR": 1, "USD": 1.12, "GBP": 0.86, "CHF": 0.95, "PLN": 4.3, "SEK": 11, "NOK": 11.5, "DKK": 7.46, "CZK": 25}


def pay_share(stated, figure):
    """(an ad's highest pay as a share of the person's figure, the share under which it is far too low); None when the
    two cannot be compared."""
    own, currency = fx.figure(figure), stated["currency"].upper()
    if not own or currency != own[1] and not {currency, own[1]} <= ROUGHLY.keys():
        return None
    amount, wanted, per = own
    top = stated["top"]
    if stated["per"] != per:
        top *= A_YEAR[stated["per"]] / A_YEAR[per]
    if currency == wanted:
        return top / amount, 0.9
    return top / ROUGHLY[currency] * ROUGHLY[wanted] / amount, 0.75


def pay_gap(stated, figures):
    """The gap between an ad's highest pay ({"top": 50000, "currency": "EUR", "per": "year"}) and the lowest of the
    person's figures ("75000 EUR gross a year"): more than 10% under is hard, 25% when the currencies differ. None when
    there is no gap or no comparison; its words hold no figure."""
    shares = [pay_share(stated, figure) for figure in figures] if stated and stated["top"] > 0 else []
    share, far = max(filter(None, shares), default=(1, 0))
    if share >= 1:
        return None
    if share < far:
        return {"kind": "hard", "what": "pay far under the pay rule"}
    return {"kind": "pay_below", "what": "pay under the pay rule"}


# --- the grade ---


def kind_count(gaps):
    """How many kinds of soft gaps. Example: Go and Kubernetes missing are 1 (stack); a payments background with nothing
    near it is 2."""
    nothing_near = any(gap["kind"] == "domain" and (gap.get("closest") or "none").lower() == "none" for gap in gaps)
    return len({gap["kind"] for gap in gaps}) + nothing_near


def grade_of(prep, rules):
    """(grade, reason): a reason means the job does not go on. model.fit_reason reads the reason's first words."""
    gaps = prep.get("gaps") or []
    hard = [gap["what"] for gap in gaps if gap["kind"] not in SOFT]
    hard += filter(None, [hires_elsewhere(prep.get("hires_in"), rules)])
    if hard:
        return "", "a hard gap: " + "; ".join(hard)
    if prep.get("read", "full") != "full":
        return "unread", ""
    n, what = kind_count(gaps), "; ".join(gap["what"] for gap in gaps)
    if not n and not (prep.get("must_haves") or prep.get("requirements")):
        n, what = 1, "no must-haves read"  # nothing was checked: never high
    word = GRADES[min(n, 3)]
    if word == "weak":
        return word, f"weak: {n} soft gap kinds: {what}"
    if word == "long-shot" and not rules.long:
        return word, f"long-shot: {n} soft gap kinds (LONG_SHOTS_PER_DAY=0): {what}"
    if word == "normal" and rules.fits == "high":
        return word, f"not a high fit (APPLY_FITS=high): {what}"
    return word, ""


def graded(prep, title, rules, wanted=False):
    """The prep with its grade, a skip with its reason when the person does not go that far down. wanted: they asked for
    this very job, so only a hard gap ends it."""
    gaps = prep.get("gaps") or []
    prep = {**prep, "gaps": gaps + title_gap(title, gaps, rules.work)}
    word, why = grade_of(prep, rules)
    why = "" if wanted and word else why
    return {**prep, "grade": word, **({"action": "skip", "reason": why} if why else {})}


def lacks(prep):
    """What a fit misses of what the ad plainly asks, with nothing near it: such a job is listed, and prepared only when
    the person says so. A move and a lower pay are the person's to weigh, not something they lack."""
    weighed = ("relocation", "pay_below")
    return [gap["what"] for gap in prep["gaps"] if gap.get("held") == "no" and gap["kind"] not in weighed]
