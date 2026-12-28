"""The ad stops (0.126.0): plain rules on a kept ad's text that only leave out, before the vector gate and the model
stages. A library: workflow_args.py calls it with one of SWITCHES on (choices.py, each default off).
Each rule needs an explicit sentence; one that names nothing, or names it as a plus, never stops an ad:

  language  a spoken language the ad asks and the records do not list (collect_postings.language_asked_out)
  pay       AD_STOPS=on with AD_PAY_MIN in job-search.env (the least yearly gross the person takes, "40000 EUR";
            private: no line prints it, so it is no key of choices.py): the highest pay the ad states, a year, is
            under three quarters of it. A pay in another currency, or with no period named, is not read
  code      AD_CODE_STOP=on: a must line asks a programming language, and neither the title nor the text names one the
            person has used at work (the fit settings' work_languages; off without them). JavaScript and TypeScript
            alone never stop an ad (WEB, 0.126.1): the web part beside a backend names them. It is its own switch
            because it is a choice: such an ad can be a wanted change of language
  trade     AD_TRADE_STOP=on (0.127.0): the title, or two or more must and duty lines, name another trade than
            software (TRADES). For a person who looks for software work only

Example: "Expert-level Go required" in an ad that names no Java, for work_languages ["Java"] -> "asks Go, no work
language of yours named"."""
import re
import sys

import cascade
import choices
import collect_postings as cp
import jsenv

SWITCHES = ("AD_STOPS", "AD_CODE_STOP", "AD_TRADE_STOP")
PAY_SHARE = 0.75  # 25 to 28 Dec 2026: at 0.90 one of 44 good ads was lost, at 0.75 none
# Names that say a work language without its own name.
KIN = {"Java": re.compile(r"(?i)(?<!\w)(jvm|kotlin|spring(?: ?boot)?|jakarta|j2ee|quarkus|micronaut)(?!\w)")}
WEB = choices.WEB_LANGUAGES
ASKS = re.compile(r"(?i)\b(experience|proficien\w*|expert\w*|strong|fluent|knowledge|years?|skills?|hands-on|mastery|"
                  r"command|solid|deep|background|commercial|production|required|must)\b")
PLUS = re.compile(r"(?i)\b(advantage\w*|plus|bonus|nice[- ]to[- ]have|prefer\w*|ideal\w*|desir\w*|optional|welcome|"
                  r"beneficial|familiar\w*|exposure|(?:is|are) valued)\b")
# An ad open to another language: such a line anywhere among the must lines that name one keeps the ad.
OPEN = re.compile(
    r"(?i)\b(willing\w*|open to|able to|ability to|eager\w*|happy|ready|comfortable) (?:to )?(?:work|learn|learning|"
    r"pick\w*|switch\w*|ramp\w*|adopt\w*)|\b(another|other|similar|equivalent|comparable|any|either|different)\b"
    r"[^.]{0,40}\b(languages?|stack)|languages?(?: and \w+)? (?:such as|like)|\bor others?\b|"
    r"or (?:a )?(?:similar|comparable|equivalent)|or another|\be\.g\.|polyglot|language[- ]agnostic|"
    r"(?:at least )?one (?:or more )?(?:\w+ )*languages?|"
    r"(?:\bnot|n['\u2019]t)(?: \w+)? (?:required|needed|necessary)\b|\b(?:help|teach) you\b")
SIGNS = {"eur": r"€|\beuros?\b|\beur\b", "usd": r"us\$|(?<![\w$])\$|\busd\b", "gbp": r"£|\bgbp\b",
         "chf": r"\bchf\b", "pln": r"\bpln\b|\bzł", "try": r"₺|\btry\b|\btl\b"}
NUMBER = r"\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d{1,2})?"
PERIODS = [(re.compile(p, re.I), times) for p, times in (
    (r"\b(?:per|an|a)\s?(?:hour|hr)\b|/\s?h(?:ou)?r?\b|\bhourly\b", 1880),
    (r"\b(?:per|a)\s?day\b|/\s?day\b|\bdaily rate\b", 230),
    (r"\b(?:per|a)\s?month\b|/\s?mo(?:nth)?\b|\bmonthly\b|/\s?mese\b|\bal mese\b", 14),
    (r"\b(?:per|a)\s?(?:year|annum)\b|/\s?y(?:ea)?r\b|\bannual\w*|\byearly\b|\bp\.?a\.|\bral\b|\bgross\b|"
     r"\bbase salary\b|\bsalary range\b|\bbrutto\b", 1))]
# A figure of something else: a budget, a fund raised, an allowance.
NOT_PAY = re.compile(r"(?i)budget|bonus|stipend|allowance|equity|fund|raised|revenue|\barr\b|valuation|million|"
                     r"billion|\d\s?(?:m|bn)\b|benefit|learning|voucher|referral|equipment|customers|savings")

# Another trade (0.127.0). A title with one of these words is a software or IT job, whatever else it says: kept.
IT_WORDS = re.compile(
    r"(?i)\b(software|develop(?:er|ers)|devops|devsecops|data(?:base)?|platforms?|back-?end|front-?end|full[- ]?stack|"
    r"sre|cloud|solutions?|firmware|embedded|web|machine learning|ml|ai|gen-?ai|llm|agentic|(?:cyber)?security|infosec|qa|"
    r"automation|network|systems?|infrastructure|technical|tech|technology|cto|cio|digital|digiti[sz]ation|api|"
    r"integrations?|applications?|analytics?|sap|erp|salesforce|scrum|agile|test(?:er|ing)?|reliability|linux|"
    r"kubernetes|java|python|golang|\.net|c\+\+|php|ruby|node|react|blockchain|robotics|observability|computer|"
    r"computing|games?|unreal|unity|microservices|sviluppat\w+|informatic\w+|yaz\u0131l\u0131m|bili\u015fim|"
    r"\w*entwickler\w*|\w*entwicklung|desarrollador\w*|logiciel)\b|\bIT\b")
# "AI Training" and the like in a title name a gig that pays any trade to label data, not an IT job.
GIG = re.compile(r"(?i)\bAI[- ](?:training|trainer|tutor|project|data annotation)s?\b|\bplanning AI\b")
ENGINEER = re.compile(r"(?i)\b(engineer\w*|ingegner\w*|ingenieur\w*|m\u00fchendis\w*)\b")
# With "engineer" in the title only an engineering discipline is another trade: another word names the product's field.
DISCIPLINES = """civil structural mechanical electrical chemical hvac plumbing piping mining drilling petroleum
geotechnical blasting metallurg* satellite flight_dynamics aerospace cnc autocad solidworks revit gd&t sheet_metal
injection_mold* clinical"""
TRADES = """accountant bookkeep* auditor tax_payroll treasury underwrit* actuar* fundrais* donor*
philanthrop* recruiter recruiting recruitment talent_acquisition human_resources paralegal lawyer attorney solicitor
nurse nursing physician pharmacist dentist therapist veterinar* clinical* biolog* chemist* pharma* bioconjug* oncolog*
antibod* toxicolog* materials_scientist metallurg* geolog* geotechnical blasting explosives_expert mining drilling
petroleum civil_engineer* structural_engineer* mechanical_engineer* electrical_engineer* chemical_engineer* hvac
plumbing piping machinist cnc cam_programmer toolpath* welding carpent* electrician construction_manager revit autocad
solidworks bim gd&t sheet_metal injection_mold* affiliate media_buy* copywrit* seo ppc social_media brand_manager
influencer* marketing_manager performance_marketing facebook_ads google_ads sales_manager sales_representative
account_executive business_development partner*_development partner_manager partner_development m&a
corporate_development merger* valuation real_estate trader traders trading_strategies teacher teaching tutor translator
interpreter journalist photographer illustrator graphic_design* interior_design* ux_research* ui_design* ux_design*
product_design* chef waiter barista cashier driver warehouse logistics_manager customer_success call_center_agent
virtual_assistant executive_assistant receptionist flight_dynamics satellite_communications"""


def words_of(text):
    """One pattern of a word list: * is any ending, _ a space, a dash or a slash. Example: "media_buy*" finds "media
    buying"."""
    each = [re.escape(w).replace(r"\*", r"\w*").replace("_", r"[\s\-/]+").replace(r"\&", "&").replace("&", r"\s?&\s?")
            for w in text.split()]
    return re.compile(r"(?i)(?<![\w&])(?:" + "|".join(each) + r")(?![\w&])")


TRADE, DISCIPLINE = words_of(TRADES), words_of(DISCIPLINES)
DUTIES = re.compile(
    r"(?i)^\W*(?:#+\s*)?(?:key |your |main |the )?(?:responsibilit|what you.?ll (?:do|be doing)|what you will do|"
    r"duties|your role|tasks|the role|about the role|scope|day[- ]to[- ]day|a few examples of your)")
HEADING = re.compile(r"^\s*(?:#+ .{2,80}|\*\*.{2,80}\*\*:?|[A-Z][^.!?]{2,60}:)\s*$")


def amount(text, thousands):
    text = re.sub(r"[.,\s](?=\d{3}(?!\d))", "", text.strip()).replace(",", ".")
    return float(text) * (1000 if thousands else 1)


def pays(text, currency):
    """The yearly pays an ad states in a currency, the higher end of a range. Example: "€40k - €50k gross per year"
    -> [50000.0]; "a learning budget of €1,500 per year" -> []."""
    sign, out = SIGNS.get(currency), []
    if not sign:
        return out
    one = rf"({NUMBER})\s?(k)?(?!\w)"
    joined = r"\s?(?:-|\u2013|\u2014|to|and)\s?"
    for shape in (rf"(?:{sign})\s?{one}(?:\s?(?:{sign}))?(?:{joined}(?:{sign})?\s?{one})?",
                  rf"(?<![\w.,]){one}(?:{joined}{one})?\s?(?:{sign})"):
        for m in re.finditer(shape, text, re.I):
            near, after = text[max(0, m.start() - 70):m.end() + 45], text[m.end():m.end() + 30]
            times = next((n for p, n in PERIODS if p.search(after)), None) or \
                next((n for p, n in PERIODS if p.search(near)), None)
            if NOT_PAY.search(near) or not times:
                continue
            thousands = bool(m.group(2) or m.group(4))
            top = max(amount(n, thousands and (k or amount(n, False) < 1000))
                      for n, k in ((m.group(1), m.group(2)), (m.group(3), m.group(4))) if n)
            if times > 1 or top >= 12000:  # a smaller "year" figure is no salary
                out.append(top * times)
    return out


def least_pay(env):
    """(amount, currency) of AD_PAY_MIN, None when it is empty; a value not of the form ends the script in one line
    that never repeats it. Example: "40000 EUR" -> (40000, "eur")."""
    value = jsenv.low(" ".join(str(env.get("AD_PAY_MIN") or "").split()))
    if not value:
        return None
    figure, _, currency = value.partition(" ")
    if not figure.isdecimal() or currency not in SIGNS:
        sys.exit(f"AD_PAY_MIN in {env.file}: a yearly gross in digits and one of {', '.join(SIGNS)}, "
                 "as 40000 EUR, or empty")
    return int(figure), currency


def pay_out(env, text):
    least = least_pay(env)
    found = pays(text, least[1]) if least else []
    return "the pay it states is far under yours" if found and max(found) < PAY_SHARE * least[0] else ""


def code_asked(line, langs):
    """The programming languages a line asks for itself: WEB left out, and none when one of them is an alternative.
    Example: "C# and TypeScript" -> ["C#"]; "Python or TypeScript", "one of TypeScript, Go" -> []."""
    names = choices.languages_in(line, langs)
    others = [n for n in names if n not in WEB]
    return [] if len(others) < len(names) and re.search(r"(?i)\bor\b|\b(?:one|any) of\b", line) else others


def must_lines(text):
    return [line.strip(" -*\u2022\t") for line in cascade.requirement_lines(text, 6000).splitlines() if line.strip()]


def code_out(fit, text, title=""):
    langs = fit.get("languages") or {}
    work = choices.languages_in(", ".join(str(x) for x in fit.get("work_languages") or []), langs)
    whole = f"{title}\n{text}"
    if not work or set(work) & set(choices.languages_in(whole, langs)) or \
            any(KIN[w].search(whole) for w in work if w in KIN):
        return ""
    lines = must_lines(text)
    naming = [t for t in lines if choices.languages_in(t, langs)]
    asked = [t for t in naming if ASKS.search(t) and not PLUS.search(t) and code_asked(t, langs)]
    if not asked or any(OPEN.search(t) for t in naming):
        return ""
    return f"asks {', '.join(code_asked(asked[0], langs))}, no work language of yours named"


def duties(text):
    """The bullet lines under a heading of duties. Example: "## Your role", "- Run paid ads" -> ["Run paid ads"]."""
    out, inside = [], False
    for line in text.splitlines():
        row = line.strip()
        if DUTIES.match(row) and len(row) < 70:
            inside = True
        elif HEADING.match(line):
            inside = False
        elif inside and re.match(r"[-*\u2022]\s", row):
            out.append(row.lstrip("-*\u2022 "))
    return out


def trade_out(text, title=""):
    """An ad of another trade than software, on a positive sign only: the title names one, or two or more of the must
    and duty lines do, each another one. An IT word in the title keeps the ad; an ad that names no technology is no
    sign. Example: "Senior Accountant" -> out; "Accounting Platform Engineer" -> kept."""
    name = GIG.sub(" ", title or "")
    if IT_WORDS.search(name):
        return ""
    trades = DISCIPLINE if ENGINEER.search(name) else TRADE
    found = trades.search(name)
    if found:
        return f"another trade: its title names {found.group(0)}"
    named, lines = {}, set()
    for row in must_lines(text) + duties(text):
        for word in trades.findall(row):
            named.setdefault(re.sub(r"\W+", " ", jsenv.low(word))[:7], word)  # one trade, however it ends
            lines.add(row)
    return f"another trade: it asks for {', '.join(list(named.values())[:3])}" if len(named) > 1 < len(lines) else ""


def stop(env, fit, text, title=""):
    """(rule, why) of the first rule that leaves the ad out, else None. fit: choices.fit_settings; the caller has set
    collect_postings.ENV."""
    if on(env, "AD_STOPS"):
        for rule, why in (("language", cp.language_asked_out(text)), ("pay", pay_out(env, text))):
            if why:
                return rule, why
    for key, rule, out in (("AD_CODE_STOP", "code", lambda: code_out(fit, text, title)),
                           ("AD_TRADE_STOP", "trade", lambda: trade_out(text, title))):
        why = out() if on(env, key) else ""
        if why:
            return rule, why
    return None


def on(env, key):
    return choices.value(env, key)[0] == "on"
