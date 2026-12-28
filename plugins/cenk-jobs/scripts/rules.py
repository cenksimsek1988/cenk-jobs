"""The free rules: reasons to leave an ad out that its own words state plainly, so no model reads it.

    drop(env, title, text)      # -> ("language", "it asks a language the records do not list: german"), or None

    language   the ad requires a spoken language the person does not list. The one it is written in is no requirement
    pay        its highest stated pay is far under AD_PAY_MIN ("40000 EUR", the least yearly gross the person takes;
               private: no command prints it). A pay in another currency or with no period is not read
    trade      its title names another trade than software. An IT word in the title always keeps it

AD_STOPS=on switches on the first two, AD_TRADE_STOP=on the third (default off). A programming language is no reason:
an ad that asks only Go is one gap for the fit check to count. A wrong pass costs one fit check, a wrong drop loses the
job, so each rule needs an explicit sentence."""

import re
import sys

import careerlib
import choices
import jsenv
import profilelib

# --- the spoken languages ---

LANGUAGES = {  # an English name: how ads and records write it, accents off
    "english": "en inglese ingles anglais englisch ingilizce", "german": "de deutsch tedesco aleman allemand almanca",
    "turkish": "tr turkce", "spanish": "es espanol castellano", "french": "fr francais", "italian": "it italiano",
    "portuguese": "pt portugues", "dutch": "nl nederlands", "polish": "pl polski", "swedish": "sv svenska",
    "norwegian": "no nb norsk", "danish": "da dansk", "finnish": "fi suomi", "czech": "cs cestina",
    "hungarian": "hu magyar", "romanian": "ro romana",
}  # fmt: skip
NAMED = {word: name for name, words in LANGUAGES.items() for word in (name, *words.split()) if len(word) > 2}
NAME = re.compile(rf"\b({'|'.join(sorted(NAMED, key=len, reverse=True))})(?:kenntniss\w*)?\b")
ANY = "|".join(NAMED)
UNSURE = ("polish", "romana")  # a verb, and Italian for "Roman": they count only with a level beside them
LEVEL = re.compile(
    r"\b(?:[abc][12]|fluent\w*|fluency|mother tongue|madrelingua|proficien\w*|verhandlungssicher\w*|fliessend\w*|"
    r"muttersprach\w*|courant|fluente)\b|\bnative(?:[- ](?:speaker|level|language|proficiency)\b|\s*\)|"
    rf"\s+(?:{ANY})\b)|\b(?:{ANY}) (?:nativ[oa]|fluid[oa]|bilingue)\b"
)
NEEDED = re.compile(
    r"\b(?:business[- ]level|required|mandatory|must|essential|excellent|very good|sehr gut\w*|obligatoire|"
    r"indispensab\w*|imprescindib\w*|se requiere|requerid[oa]|erforderlich|voraussetzung|zwingend)\b"
)
PLUS = re.compile(
    r"\b(?:plus|nice[- ]to[- ]have|advantage\w*|bonus|preferred|desirable|ideally|beneficial|asset|optional|welcome|"
    r"von vorteil|wunschenswert|un atout|gradit\w*|valorable\w*|se valora\w*|deseable\w*)\b"
)
NOT = re.compile(  # "German is not required"; "not only" and "non-negotiable" say the opposite
    r"\b(?:not(?! only| optional)|no(?! less)|cannot|without|nicht(?! nur| verhandelbar)|keine?|ohne|senza|sin|pas|"
    r"non(?=[ -](?:e|richiest\w*|necessari\w*|required|mandatory|obbligatori\w*)\b))\b|n't\b"
)
ORIGIN = re.compile(  # "a German bank", "our German clients": where something is from
    r"\s+(?:(?!and\b|or\b|for\b|with\b|to\b|as\b|in\b|is\b|at\b|level\b|language\b|speak)[\w-]+\s+)?"
    r"(?:bank(?:s|ing)?|clients?|customers?|markets?|offices?|compan(?:y|ies)|subsidiar(?:y|ies)|entit(?:y|ies)|"
    r"start-?ups?|teams?|laws?|tax(?:es)?|regulat\w+|authorit(?:y|ies)|partners?|suppliers?|industry|sector|economy|"
    r"gmbh|holidays?|citizens?\w*|residen\w+|passport|payroll)\b"
)
# "Italian and/or Spanish": any of them will do.
ONE_OF = re.compile(rf"\b(?:{ANY})\b[\w\s,/()]{{0,30}}\b(?:or|oder|ou) (?:\w+ )?(?:{ANY})\b")
PLUS_LABEL = re.compile(rf"[^.;|\n,:]*:\s*(?:an?\s+)?(?:[\w-]+\s+){{0,2}}{PLUS.pattern}")  # "Spanish: a big plus"
NEAR = 40  # characters on each side of a language's name that can speak of it


def _around(text, found, ends):
    """The words around a match up to the nearest sign in ends. Example: with ends ",", "fluent german" in "rome;
    fluent german, english a plus"."""
    left = re.split(ends, text[max(0, found.start() - NEAR) : found.start()])[-1]
    return left + found[0] + re.split(ends, text[found.end() : found.end() + NEAR])[0]


def languages_asked(text):
    """The languages an ad requires, each as the set of those that would do.
    Example: "Fluent German required, English is a plus" -> [{"german"}]; "Italian or Spanish required" ->
    [{"italian", "spanish"}]; "German is not required" and "a German bank" -> []."""
    plain, out = jsenv.plain(text), []
    for found in NAME.finditer(plain):
        part, sentence = _around(plain, found, r"[.;:|\n,]"), _around(plain, found, r"[.;:|\n]")
        unsure = found[1] in UNSURE
        if PLUS.search(part) or NOT.search(part) or any(p.match(plain, found.end()) for p in (ORIGIN, PLUS_LABEL)):
            continue
        if LEVEL.search(part if unsure else sentence) or not unsure and NEEDED.search(part):
            any_of = NAME.findall(sentence) if ONE_OF.search(sentence) else [found[1]]
            out.append({NAMED[name] for name in any_of})
    return out


def languages_held(env):
    """The person's languages, of their profile and their career record; empty when neither lists one."""
    person = (profilelib.load(env).get("data") or {}).get("person") or {}
    rows = [*(person.get("languages") or []), *(careerlib.record(env).get("languages") or [])]
    names = {jsenv.plain(row.get("language") or row.get("name") if isinstance(row, dict) else row) for row in rows}
    codes = {word: name for name, words in LANGUAGES.items() for word in (name, *words.split())}
    return {codes[word] for name in names for word in re.findall(r"[a-z]+", name) if word in codes}


def language(env, title, text):
    asked = languages_asked(text)
    held = languages_held(env) if asked else set()
    missing = sorted({name for any_of in asked if held and not any_of & held for name in any_of})
    return f"it asks a language the records do not list: {', '.join(missing)}" if missing else ""


# --- the pay ---

SHARE = 0.75  # of AD_PAY_MIN: at 0.90 a good ad was lost
SIGNS = {"eur": r"€|\beuros?\b|\beur\b", "usd": r"us\$|(?<![\w$])\$|\busd\b", "gbp": r"£|\bgbp\b",
         "chf": r"\bchf\b", "pln": r"\bpln\b|\bzł", "try": r"₺|\btry\b|\btl\b"}  # fmt: skip
NUMBER = r"\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d{1,2})?"
PERIODS = (  # a period's words, and how many of it make a year
    (r"\b(?:per|an|a)\s?(?:hour|hr)\b|/\s?h(?:ou)?r?\b|\bhourly\b", 1880),
    (r"\b(?:per|a)\s?day\b|/\s?day\b|\bdaily rate\b", 230),
    (r"\b(?:per|a)\s?month\b|/\s?mo(?:nth)?\b|\bmonthly\b|/\s?mese\b|\bal mese\b", 14),
    (r"\b(?:per|a)\s?(?:year|annum)\b|/\s?y(?:ea)?r\b|\bannual\w*|\byearly\b|\bp\.?a\.|\bral\b|\bgross\b|"
     r"\bbase salary\b|\bsalary range\b|\bbrutto\b", 1),
)  # fmt: skip
NOT_PAY = re.compile(
    r"(?i)budget|bonus|stipend|allowance|equity|fund|raised|revenue|\barr\b|valuation|million|billion|"
    r"\d\s?(?:m|bn)\b|benefit|learning|voucher|referral|equipment|customers|savings"
)


def _amount(text, thousands):
    text = re.sub(r"[.,\s](?=\d{3}(?!\d))", "", text.strip()).replace(",", ".")
    value = float(text)
    return value * 1000 if thousands and value < 1000 else value


def pays(text, currency):
    """The yearly pays an ad states in a currency, of a range the higher end. Example: "€40k - €50k gross per year" ->
    [50000.0]; "a learning budget of €1,500 per year" -> []."""
    sign, one, to, out = SIGNS[currency], rf"({NUMBER})\s?(k)?(?!\w)", r"\s?(?:-|–|—|to|and)\s?", []
    before = rf"(?:{sign})\s?{one}(?:\s?(?:{sign}))?(?:{to}(?:{sign})?\s?{one})?"
    after = rf"(?<![\w.,]){one}(?:{to}{one})?\s?(?:{sign})"
    for shape in (before, after):
        for found in re.finditer(shape, text, re.I):
            near = text[max(0, found.start() - 70) : found.end() + 45]
            spans = (text[found.end() : found.end() + 30], near)  # the period right after it, else anywhere near
            times = next((n for span in spans for words, n in PERIODS if re.search(words, span, re.I)), 0)
            if not times or NOT_PAY.search(near):
                continue
            low, low_k, high, high_k = found.groups()
            top = max(_amount(n, low_k or high_k) for n in (low, high) if n)
            if times > 1 or top >= 12000:  # a smaller "year" figure is no salary
                out.append(top * times)
    return out


def least_pay(env):
    """(amount, currency) of AD_PAY_MIN, None when it is empty."""
    figure, _, currency = jsenv.low(" ".join(str(env.get("AD_PAY_MIN") or "").split())).partition(" ")
    if not figure:
        return None
    if not figure.isdecimal() or currency not in SIGNS:  # the value itself is never printed
        sys.exit(f"AD_PAY_MIN in {env.file} is a yearly gross and one of {', '.join(SIGNS)}: 40000 EUR, or empty")
    return int(figure), currency


def pay(env, title, text):
    least = least_pay(env)
    found = pays(text, least[1]) if least else []
    return "the pay it states is far under yours" if found and max(found) < SHARE * least[0] else ""


# --- another trade than software ---

IT_WORDS = re.compile(
    r"(?i)\b(software|develop(?:er|ers)|devops|devsecops|data(?:base)?|platforms?|back-?end|front-?end|full[- ]?stack|"
    r"sre|cloud|solutions?|firmware|embedded|web|machine learning|ml|ai|gen-?ai|llm|agentic|(?:cyber)?security|infosec|"
    r"qa|automation|network|systems?|infrastructure|technical|tech|technology|cto|cio|digital|digiti[sz]ation|api|"
    r"integrations?|applications?|analytics?|sap|erp|salesforce|scrum|agile|test(?:er|ing)?|reliability|linux|"
    r"kubernetes|java|python|golang|\.net|c\+\+|php|ruby|node|react|blockchain|robotics|observability|computer|"
    r"computing|games?|unreal|unity|microservices|sviluppat\w+|informatic\w+|yazılım|bilişim|"
    r"\w*entwickler\w*|\w*entwicklung|desarrollador\w*|logiciel)\b|\bIT\b"
)
GIG = re.compile(r"(?i)\bAI[- ](?:training|trainer|tutor|project|data annotation)s?\b")  # any trade, paid to label data
ENGINEER = re.compile(r"(?i)\b(engineer\w*|ingegner\w*|ingenieur\w*|mühendis\w*)\b")
# With "engineer" in the title only a discipline is another trade: any other word names the product's field.
DISCIPLINES = """civil structural mechanical electrical chemical hvac plumbing piping mining drilling petroleum
geotechnical blasting metallurg* satellite flight_dynamics aerospace cnc autocad solidworks revit gd&t sheet_metal
injection_mold* clinical"""
TRADES = """accountant bookkeep* auditor tax_payroll treasury underwrit* actuar* fundrais* donor* philanthrop*
recruiter recruiting recruitment talent_acquisition human_resources paralegal lawyer attorney solicitor nurse nursing
physician pharmacist dentist therapist veterinar* clinical* biolog* chemist* pharma* bioconjug* oncolog* antibod*
toxicolog* materials_scientist metallurg* geolog* geotechnical blasting explosives_expert mining drilling petroleum
hvac plumbing piping machinist cnc cam_programmer toolpath* welding carpent* electrician construction_manager revit
autocad solidworks bim gd&t sheet_metal injection_mold* affiliate media_buy* copywrit* seo ppc social_media
brand_manager influencer* marketing_manager performance_marketing facebook_ads google_ads sales_manager
sales_representative account_executive business_development partner*_development partner_manager m&a
corporate_development merger* valuation real_estate trader traders trading_strategies teacher teaching tutor translator
interpreter journalist photographer illustrator graphic_design* interior_design* ux_research* ui_design* ux_design*
product_design* chef waiter barista cashier driver warehouse logistics_manager customer_success call_center_agent
virtual_assistant executive_assistant receptionist flight_dynamics satellite_communications"""


def _one_of(words):
    """One pattern of a word list: * is any ending, _ a space, a dash or a slash. Example: "media_buy*" finds "media
    buying"."""
    words = "|".join(re.escape(w) for w in words.split())
    words = words.replace(r"\*", r"\w*").replace("_", r"[\s\-/]+").replace(r"\&", r"\s?&\s?")
    return re.compile(rf"(?i)(?<![\w&])(?:{words})(?![\w&])")


TRADE, DISCIPLINE = _one_of(TRADES), _one_of(DISCIPLINES)


def trade(env, title, text=""):
    """Example: "Senior Accountant" and "Civil Engineer" are out, "Accounting Platform Engineer" stays."""
    title = GIG.sub(" ", title)
    found = None if IT_WORDS.search(title) else (DISCIPLINE if ENGINEER.search(title) else TRADE).search(title)
    return f"another trade: its title names {found[0]}" if found else ""


# --- all of them ---

RULES = (("AD_STOPS", language), ("AD_STOPS", pay), ("AD_TRADE_STOP", trade))


def drop(env, title, text):
    """(the rule's name, why) of the first rule that leaves the ad out; None when it goes on."""
    for switch, rule in RULES:
        why = rule(env, title, text) if choices.value(env, switch)[0] == "on" else ""
        if why:
            return rule.__name__, why
    return None
