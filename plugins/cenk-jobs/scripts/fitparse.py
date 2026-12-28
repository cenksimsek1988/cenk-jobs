"""Parse and normalize a job ad, token-free (0.112.0): a candidate ad's requirement lines as rows in the fit check's
shape (text, place, years_asked), each with the technologies, domains and spoken languages it names (the lexicon
data/skills.json; collect_postings.asked_languages). It reads the posting's text only, writes nothing and calls no
model; fitbench.py parse measures it against the model's stored rows.
0.119.0: headings in English, Italian, German and Turkish ("Aranan Nitelikler", "Das bringst du mit", "Costituisce
titolo preferenziale"), one that goes on for a few words ("Requirements and skills:"); a line asking years of work
is a row under any heading with a need word or a term ("Acme has been developing software for over 20 years", the
company's age, never one); years as words ("triennale", "5 yillik", "5-jahrige", "three (3)"); a term with a plural
s or a version ("Java 17", "Microservices"); ambiguous domain words (data/skills.json "ambiguous": travel,
education) never a domain alone. An ad with no heading: a line with a word of need is a row when short or naming a
term.
0.127.1: a line set as a heading (#, bold, a closing colon) that the table lacks ends the requirements when it opens
the offer or the company ("Life at Acme"), and opens them when it asks ("What we are looking for in you").
loose(): a line's technical-looking words no term covers, for fitscore's gate; the lexicon's "common" words never.

python -I fitparse.py show <text file> [--title <job title>]
    The rows of one saved posting text, one a line: place | years asked | terms, domains, spoken languages | text;
    the title's row first. Example: must_years | 5 | java, spring boot | 5+ years of Java and Spring Boot
--env <job-search.env> is taken anywhere, as by every script; show reads no record.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade  # noqa: E402
import cli  # noqa: E402
import jsenv  # noqa: E402

LEXICON = os.path.join(HERE, "..", "data", "skills.json")
TEXT_CHARS = 300  # a row's text, at most
LONG = 200  # a line longer than this is a paragraph, read a sentence at a time
NEED_CHARS = 160  # an ad with no heading: a line with a word of need and no term is a row up to this long
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u00c0-\u00de\u0130\u0141\u015a\u017b])")

# A section's heading, on a line of its own (or before a colon on the line it opens), accents dropped (jsenv.plain):
# what the posting asks (MUST), what it would like (NICE), and what ends both (OTHER: tasks, offer, company). One
# table a kind, a phrase a row (0.119.0: English, Italian, German and Turkish widened; Spanish, French, Polish kept).
# A heading may go on for a few words: "Requirements & Qualifications", "Requirements for this role:" (TAIL).
_MUST = (
    r"requirements?", r"(?:job|key|minimum|technical|basic|core) requirements", r"minimum qualifications",
    r"basic qualifications", r"required qualifications", r"(?:key )?qualifications?", r"required skills",
    r"(?:key|technical|core) skills", r"skills", r"skills (?:and|&) experience",
    r"(?:required|your|relevant) experience",
    r"experience", r"must[- ]haves?", r"essentials?", r"essential (?:skills|criteria|requirements)",
    r"what you(?:.ll| will)? bring", r"you bring", r"what you(?:.ll| will)? need", r"you(?:.ll| will) need",
    r"what we need", r"we need", r"what we expect", r"we expect", r"you should have", r"you have",
    r"what we(?:.re| are) looking for", r"who we(?:.re| are) looking for", r"who you are", r"about you",
    r"your profile", r"your skills", r"your background", r"profile", r"(?:the |our )?ideal candidate",
    r"candidate profile", r"(?:the|this) (?:role|position|job) requires",
    r"requisiti(?: richiesti| minimi| obbligatori| fondamentali| indispensabili| essenziali| tecnici)?",
    r"requisiti e competenze", r"competenze(?: richieste| tecniche| e esperienze| ed esperienze)?",
    r"esperienz[ae] richiest[ae]", r"conoscenze(?: richieste| tecniche)?", r"skills? richiest[ae]",
    r"cosa cerchiamo", r"chi cerchiamo", r"chi stiamo cercando", r"cosa ti chiediamo", r"cosa chiediamo",
    r"ti chiediamo", r"cosa ci aspettiamo(?: da te)?", r"il candidato ideale", r"la persona ideale",
    r"il profilo ideale", r"il tuo profilo", r"profilo(?: ricercato| richiesto| del candidato)?",
    r"anforderungen", r"anforderungsprofil", r"fachliche anforderungen", r"(?:dein|ihr) profil",
    r"(?:deine|ihre) qualifikation(?:en)?", r"qualifikationen", r"voraussetzungen",
    r"was (?:du|sie) mitbring(?:st|en)", r"das bringst du mit", r"das bringen sie mit",
    r"was wir (?:von (?:dir|ihnen) )?erwarten", r"was wir uns wunschen", r"(?:dein|deine|ihr) (?:skillset|skills)",
    r"(?:deine|ihre) kenntnisse", r"uber dich", r"das zeichnet dich aus", r"damit uberzeugst du(?: uns)?",
    r"aranan nitelikler", r"aranan ozellikler", r"aranan yetkinlikler", r"aranan kriterler", r"genel nitelikler",
    r"teknik nitelikler", r"teknik yetkinlikler", r"is gereksinimleri", r"gereksinimler", r"nitelikler",
    r"yetkinlikler", r"beklentilerimiz", r"(?:senden|sizden) beklediklerimiz", r"aradigimiz (?:nitelikler|ozellikler)",
    r"neler ariyoruz", r"kimi ariyoruz", r"aday profili",
    r"requisitos", r"que buscamos", r"tu perfil", r"perfil(?: buscado)?", r"profil recherche", r"votre profil",
    r"competences requises", r"(?:nasze )?wymagania", r"(?:czego )?oczekujemy")
_NICE = (
    r"nice[- ]to[- ]haves?", r"good to have", r"great to have", r"bonus(?: points?)?", r"extra points?",
    r"preferred(?: qualifications| skills| experience)?", r"(?:it.s )?a plus", r"pluses", r"plus", r"desirable",
    r"desired(?: skills| qualifications)?", r"additional (?:skills|qualifications)", r"even better", r"ideally",
    r"(?:it )?would be (?:great|nice|a plus)", r"what would make you stand out", r"optional",
    r"wunschenswert(?:e (?:qualifikationen|kenntnisse))?", r"von vorteil", r"idealerweise", r"pluspunkte",
    r"kein muss", r"das ware super", r"requisiti (?:preferenziali|graditi|opzionali)", r"titol[io] preferenzial[ei]",
    r"costituisce (?:un )?(?:titolo preferenziale|plus)", r"costituira titolo preferenziale",
    r"(?:sara )?considerato (?:un )?plus", r"competenze preferenziali", r"graditi", r"gradit[oa]", r"e gradita",
    r"rappresenta(?:no)? un plus", r"(?:e|sara) un plus",
    r"tercih sebebi(?:dir)?", r"tercih nedeni", r"tercih edilir", r"arti puan", r"artilar", r"olsa iyi olur",
    r"valorable", r"se valorara", r"deseable", r"un plus", r"atouts", r"mile widziane")
_OTHER = (
    r"benefits", r"perks", r"what we offer", r"we offer", r"our offer", r"compensation", r"salary", r"about us",
    r"who we are", r"about the (?:company|team|job|role|position)", r"the team", r"our team", r"how to apply",
    r"why join(?: us)?", r"why us", r"the process", r"(?:interview|hiring|recruitment) process",
    r"equal opportunit(?:y|ies)", r"(?:key |main |your )?responsibilities", r"what you.ll do", r"what you will do",
    r"what you.ll be doing", r"your role", r"the role", r"role description", r"job description", r"the position",
    r"your tasks", r"tasks", r"your mission", r"day to day", r"location",
    r"wir bieten", r"was wir bieten", r"unser angebot", r"(?:deine|ihre) aufgaben", r"aufgaben", r"aufgabenbereich",
    r"das erwartet dich", r"was dich erwartet", r"was sie erwartet", r"uber uns", r"wer wir sind",
    r"(?:deine|ihre) vorteile",
    r"offriamo", r"cosa offriamo", r"cosa ti offriamo", r"responsabilita", r"mansioni", r"attivita",
    r"cosa farai", r"di cosa ti occuperai", r"il ruolo", r"chi siamo", r"sede di lavoro", r"luogo di lavoro",
    r"is tanimi", r"gorev tanimi", r"gorevler", r"sorumluluklar", r"neler yapacaksin", r"sunduklarimiz",
    r"yan haklar", r"hakkimizda", r"biz kimiz", r"olanaklar",
    r"ofrecemos", r"que ofrecemos", r"funciones", r"responsabilidades", r"nous offrons", r"(?:vos )?missions",
    r"oferujemy", r"zakres obowiazkow", r"obowiazki")
_HEAD = (r"^[\s#*>_|-]*(?:(?P<must>{})|(?P<nice>{})|(?P<other>{}))\b(?P<tail>{})[\s*_]*(?::|$)(?P<rest>.*)$")
# A heading with nothing after its words first ("Requisiti preferenziali" a nice one, not "Requisiti" and a tail)
HEADS = [re.compile(_HEAD.format(*("|".join(kind) for kind in (_MUST, _NICE, _OTHER)), tail))
         for tail in ("", "[^:]*?")]
# A heading's tail with no colon after it: a joining word and a few words more ("& Qualifications", "- what you
# bring"); with a colon, a short tail naming no term ("for this role:", but never "with Java:").
TAIL = re.compile(r"^\s*(?:(?:and|&|und|e|ed|ve|/)\s*\S+(?:\s+\S+){0,2}"
                  r"|[-\u2013\u2014(]\s*\S+(?:\s+\S+){0,4}\s*\)?)\s*$")
# A line set as a heading that the table lacks (0.127.1): "### ...", a line all in bold, a short one closed by a colon.
MARKED = re.compile(r"^\s*(#{1,6})\s+\S|^\s*(?:\*\*|__)[^*_]{2,80}(?:\*\*|__)\s*:?\s*$|"
                    r"^\s*[^\W\d_][^.!?]{1,60}:\s*$")
# Its words, accents dropped: the offer, the company or the process (ends the section, whatever its rank); a plus; what
# is asked (the section goes on). Any other ends a section opened by a heading of its rank or a lower one.
ENDS = re.compile(
    r"^\W*(?:why(?! is this role a good fit)|warum|perche|neden|our|unser\w*|how (?:we|you.ll work|to)|about|uber|"
    r"life at|culture|process|apply|"
    r"next steps?|what(?:.s| is| are)? (?:in it|on offer|in for you|awaits)|what success|what we offer|what you won.t|"
    r"what (?:you.ll|you will|do you) (?:get|receive|enjoy|work)|what this role is not|you.ll (?:get|enjoy|receive)|"
    r"we (?:guarantee|offer)|(?:additional|further|other|more|altre|weitere) inform\w*|in this role|"
    r"in (?:your|the) first|dut(?:y|ies)|das bieten|learn more|(?:important )?notice|cookie|explore|find similar|"
    r"start date)\b|\b(?:benefits?|perks|compensation|salary|process|privacy|disclaimer|sorumluluklar|"
    r"not (?:be )?(?:ideal|for you)|skip this)\b")
GOES_ON = re.compile(
    r"\b(?:education|certificat\w*|competenc\w*|qualit(?:y|ies)|abilities|acumen|technical|toolkit|"
    r"(?:tech|your) ?stack|(?:great|good|perfect) (?:fit|match)|thrive in|looking for|persona ideale|kompetenz\w*|"
    r"mitbring\w*|bringst|languages?|ideal candidate|qualifications)\b|^\W*you\W*$")
OPENS_MUST = re.compile(  # a heading that opens a must section
    r"\b(?:looking for|be bringing|you(?:.ll)? bring|(?:great|good|perfect) (?:fit|match)|ideal candidate|"
    r"persona ideale|qualifications|mitbring\w*|bringst)\b")
HELPS = re.compile(
    r"\b(?:nice[- ]to[- ]haves|added bonus|even better|additional skills|helpful|not (?:essential|required)|"
    r"none of these are required|strong plus|(?:it.d|would) be (?:fantastic|a bonus)|we.d love it)\b|^advantageous")
# A line that asks by its first words: read under a heading that ended a section too (0.127.1).
OPENS = re.compile(r"^(?:(?:at least|minimum|over) )?\d+\s?\+? years|^(?:(?:strong|solid|proven|deep|good|excellent|"
                   r"hands-on|practical) )*(?:experience|knowledge|understanding|proficien\w+|familiarity|expertise) "
                   r"(?:with|in|of|building|using|leading|working)\b")
BULLET = re.compile(r"^[\s>|]*(?:[^\w\s(\"'\[]{1,2}|\(?\d{1,2}[.)]|\(?[a-z][.)])\s+")
# A word that makes a line a plus, not a must; a word of need or experience, which makes a line outside any section
# a requirement.
PLUS = re.compile(r"\b(?:plus|nice[- ]to[- ]have|bonus|preferred|preferably|desirable|ideally|beneficial|"
                  r"advantage\w*|welcome|an asset|would be great|von vorteil|wunschenswert|idealerweise|un atout|"
                  r"souhaite\w*|apprecie\w*|gradit\w*|preferenzial\w*|valorable|valoramos|se valorara|deseable|"
                  r"mile widzian\w*|tercih sebebi|tercih edilir|tercihen|pluspunkt\w*|optional)\b")
NEED = re.compile(r"\b(?:experience\w*|knowledge|proficien\w*|familiar\w*|expertise|understanding|skills?|"
                  r"degree|background|ability|able to|hands[- ]on|track record|fluent\w*|required|must|"
                  r"bachelor\w*|master\w*|certifi\w*|you (?:have|know|are)|you.(?:ve|re)|comfortable|"
                  r"worked with|esperienz\w*|conoscenz\w*|competenz\w*|laurea|diploma|"
                  r"padronanza|capacita|erfahrung\w*|kenntniss\w*|berufserfahrung|studium|abschluss|ausbildung|"
                  r"experiencia|conocimientos?|connaissances?|doswiadczeni\w*|znajomosc\w*|deneyim\w*|"
                  r"tecrube\w*|bilgi\w*|hakim|yetkin\w*|mezun\w*|lisans)\b")
# A token that looks technical (loose, 0.119.0): a letter with a digit, a plus or a hash; an inner dot or hyphen.
TOKEN = re.compile(r"[^\s,;:()\[\]{}\"'/|!?*]+")
TECHY = re.compile(r"(?=.*[^\W\d_])(?=.*[\d+#])|\w\.\w|\w-\w")
NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8,
          "nove": 9, "dieci": 10, "ein": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6,
          "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
          "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "sept": 7,
          "huit": 8, "neuf": 9, "dix": 10, "dwa": 2, "trzy": 3, "cztery": 4, "piec": 5, "szesc": 6, "iki": 2,
          "uc": 3, "dort": 4, "bes": 5, "alti": 6}
_NUM = r"\d{1,2}|" + "|".join(sorted(NUMBER, key=len, reverse=True))
# The years a line asks: "5+ years", "3-5 yrs", "three (3) years", "almeno 3 anni", "5-jahrige", "en az 3 yillik";
# an Italian "triennale" (ITALIAN_YEARS) too (0.119.0).
YEARS = re.compile(rf"\b({_NUM})\s*(?:\(\d{{1,2}}\+?\)\s*)?(?:\+|plus)?\s*(?:(?:-|to|bis|a|al|do)\s*\d{{1,2}}\s*)?"
                   r"\+?\s*-?\s*(?:years?|yrs?|anni|anno|jahren?|jahre|jahr|jahrig\w*|anos|ano|ans|annees?|lat|lata|"
                   r"rok|yil|yillik)\b")
ITALIAN_YEARS = {"biennale": 2, "triennale": 3, "quadriennale": 4, "quinquennale": 5, "decennale": 10}
ITALIAN = re.compile(r"\b(" + "|".join(ITALIAN_YEARS) + r")\b")
# A term's alias as the text may write it: a plural s, a version ("Java 17", "Java8", "Spring Boot 3.x", "C++17").
PLURAL, VERSION = r"s?", r"(?:\s?v?\d{1,2}(?:\.[\dx]+)*\+?)?"
LEX = None  # the lexicon, compiled once: (lower-case pattern, {alias: term}, cased pattern, {form: term}, domains)


def lexicon():
    """The lexicon compiled: every alias of a term on the text in lower case with hyphens as spaces, a plural s or a
    version after it (0.119.0), a term's cased forms (Go, Spring: also common words) on the text as written, with a
    version after it, a domain's words like an alias but for the lexicon's ambiguous ones ("data warehouse" names no
    logistics, "willingness to travel" no travel domain); the common words, never technical (loose): the lexicon's
    "common" list and the heading tables' words."""
    global LEX
    if LEX is None:
        try:
            with open(LEXICON, encoding="utf-8-sig") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as problem:  # the plugin's own file: one line, never a traceback
            sys.exit(f"data/skills.json: not readable ({problem}): reinstall the plugin")
        lower, cased, domains = {}, {}, {}
        for name, entry in data["terms"].items():
            forms = entry.get("cased") or []
            if jsenv.plain(name) not in {jsenv.plain(f) for f in forms}:
                lower[spaced(name)] = name
            for alias in entry.get("aliases") or []:
                lower[spaced(alias)] = name
            for form in forms:
                cased[form] = name
        ambiguous = {spaced(word) for word in data.get("ambiguous") or []}
        for name, words in data["domains"].items():
            for word in [name] + words:
                if spaced(word) not in ambiguous:
                    domains[spaced(word)] = name

        def alternation(names):
            return "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
        LEX = (re.compile(rf"(?<![\w.+#])(?P<n>{alternation(lower)}){PLURAL}{VERSION}(?![\w+#])"), lower,
               re.compile(rf"(?<![\w.+#/-])(?P<n>{alternation(cased)}){VERSION}(?![\w+#&-])"), cased,
               re.compile(rf"(?<![\w])(?:{alternation(domains)})(?![\w])"), domains, data["terms"],
               {jsenv.plain(w) for w in data.get("common") or []}
               | set(re.findall(r"[a-z]+", " ".join(_MUST + _NICE + _OTHER))))
    return LEX


def spaced(text):
    """A text as the lower-case patterns read it: jsenv.plain, a hyphen or underscore between word characters a
    space. Example: "Spring-Boot" -> "spring boot"."""
    return re.sub(r"(?<=\w)[-_](?=\w)", " ", jsenv.plain(text))


def terms(text):
    """The lexicon's terms a text names, in order, each once. Example: "Go, Spring-Boot and k8s; go-live" ->
    ["go", "spring boot", "kubernetes"]."""
    lower, by_lower, cased, by_cased = lexicon()[:4]
    found = [(m.start("n"), m.end("n"), by_lower[m.group("n")]) for m in lower.finditer(spaced(text))]
    # A cased form inside a longer name is that name's ("Spring" in "Spring Boot"); the two texts align letter by
    # letter but for a letter whose plain form is longer (the German sharp s), which no name holds.
    found += [(m.start("n"), m.end("n"), by_cased[m.group("n")]) for m in cased.finditer(jsenv.fold(str(text)))
              if not any(a <= m.start("n") and m.end("n") <= b and (a, b) != m.span("n") for a, b, _ in found)]
    return list(dict.fromkeys(name for _, _, name in sorted(found)))


def domains(text):
    """The domains a text names. Example: "experience in banking or insurance" -> ["banking", "insurance"]."""
    pattern, by_word = lexicon()[4:6]
    return list(dict.fromkeys(by_word[m.group(0)] for m in pattern.finditer(spaced(text))))


def loose(text):
    """The tokens of a line that look technical and that no term, domain, spoken language or years phrase covers
    (0.119.0, for fitscore's gate): a capitalised word not among the common, heading, need or plus words, or a token
    with a letter and a digit, plus or hash, an inner dot or an inner hyphen. Example: "Experience with Snowflake and
    Acme-ETL" -> ["Acme-ETL"]; "Fluent English" -> []."""
    import collect_postings as cp
    lower, _, cased, _, pattern, _, _, common = lexicon()
    text = str(text).replace(chr(0xDF), "ss").replace(chr(0x1E9E), "SS")
    shown, flat = jsenv.fold(text), spaced(text)
    if len(shown) != len(flat):  # a letter whose plain form is longer: read on the plain text, its capitals lost
        shown = flat
    gone = [m.span() for rx in (lower, pattern) for m in rx.finditer(flat)]
    gone += [m.span() for m in cased.finditer(shown)]
    gone += [m.span() for rx in (YEARS, ITALIAN) for m in rx.finditer(jsenv.plain(text))]
    chars = list(shown)
    for a, b in gone:
        chars[a:b] = " " * (b - a)
    out = []
    for token in TOKEN.findall("".join(chars)):
        word = token.strip(".-")
        flat_word = jsenv.plain(word)
        if not word or flat_word in common or NEED.fullmatch(flat_word) or PLUS.fullmatch(flat_word) \
                or cp.LANGUAGE_NAME.search(flat_word):
            continue
        if word[0].isupper() or TECHY.search(word):
            out.append(word)
    return out


def years(text):
    """The years a line asks, the lowest of a range, or 0. Example: "3-5 years of Java" -> 3; "almeno cinque anni"
    -> 5; "esperienza almeno triennale" -> 3; "en az 5 yillik deneyim" -> 5."""
    flat = jsenv.plain(text)
    m = YEARS.search(flat)
    if not m:
        m = ITALIAN.search(flat)
        return ITALIAN_YEARS[m.group(1)] if m else 0
    word = m.group(1)
    return int(word) if word.isdigit() else NUMBER[word]


def rank(raw):
    """How high a line set as a heading stands: 1 to 6 for its # signs, 7 in bold, 8 any other, 0 for no heading (one
    that ends a sentence is none). Example: "## Perks" -> 2; "**Perks**" -> 7; "Perks:" -> 8; "- Java" -> 0."""
    m = MARKED.match(raw)
    if not m or raw.rstrip(" \t*_").endswith((".", ";", ",")):
        return 0
    return len(m.group(1)) if m.group(1) else 7 if raw.lstrip()[:2] in ("**", "__") else 8


def after(flat, section, higher):
    """The section after a line set as a heading that the table lacks (0.127.1); higher: it stands as high as the
    heading that opened the section. Example, under a must one: "why you'll love it here" -> "off" (only a line that
    opens by asking is read under it: OPENS); "soft skills" -> "must"; "an added bonus if you have" -> "nice".
    Outside: "what we are looking for in you" -> "must"."""
    if PLUS.search(flat) or HELPS.search(flat):
        return "nice"
    if ENDS.search(flat):
        return "off" if section in ("must", "nice") else section
    if section not in ("must", "nice"):
        return "must" if OPENS_MUST.search(flat) else section
    return section if not higher or GOES_ON.search(flat) or NEED.search(flat) or terms(flat) else "off"


def items(text):
    """(section, line) of a posting's text: each line with its bullet dropped, under the last heading read (must,
    nice, other; "" before any, off after one that ended it); a heading's own text after its colon is a line of its
    section. A line set as a heading that the table lacks can end, open or turn a section (after(), 0.127.1): before,
    "Life at Acme" left its lunch and its insurance among the requirements. One the section goes on under is a line of
    it only when it names a term or years ("Strong knowledge of core Java:"), never "Soft skills"."""
    section, opened, out = "", 8, []
    for raw in cascade.plain(text).splitlines():
        line = BULLET.sub("", raw).strip(" \t*_#>|")
        if not line:
            continue
        flat = jsenv.plain(line)
        if heading(flat):
            opened = rank(raw) or 8
        elif rank(raw):
            now = after(flat, section, rank(raw) <= opened)
            if now != section:
                section, opened = now, rank(raw)
                continue
            if section and not (terms(line) or years(line)):
                continue
        parts = SENTENCE.split(line) if len(line) > LONG else [line]
        if len(parts) > 1:  # a paragraph: a line a sentence, each read alone
            for part in parts:
                section = item(part, section, out)
            continue
        section = item(line, section, out)
    return out


def heading(flat):
    """The kind a heading line opens (must, nice, other) and whether text follows its colon, or None for a line that
    is none. A heading's tail (0.119.0): a joining word and a few words ("Skills & Experience"), or a short tail
    before a closing colon naming no term or domain ("Requirements for this role:", never "Experience with Java:");
    a tail with a plus word makes it nice ("Requirements (nice to have)")."""
    head = (HEADS[0].match(flat) or HEADS[1].match(flat)) if len(flat) <= 80 or ":" in flat[:60] else None
    if not head:
        return None
    tail, rest = head.group("tail"), head.group("rest").strip()
    kind = next(k for k in ("must", "nice", "other") if head.group(k))
    if not tail.strip():
        return (kind, bool(rest)) if len(flat) <= 60 or rest else None
    closed = ":" in flat[head.end("tail"):]
    if len(flat) > 60 or rest or not (TAIL.match(tail) or closed and len(tail) <= 40 and not terms(tail)
                                      and not domains(tail)):
        return None
    return ("nice" if kind == "must" and PLUS.search(tail) else kind), False


def item(line, section, out):
    """One line read: a heading sets the section (its text after a colon is a line of it); else the line, cut at
    each semicolon, goes to out under the section. Returns the section."""
    head = heading(jsenv.plain(line))
    if head:
        section, rest = head
        # the heading's colon is the line's first (a heading word holds none): the text after it is the rest, cut
        # on the line as written, since a letter's plain form may be longer (the German sharp s)
        line = line.split(":", 1)[1].strip(" \t*_:") if rest else ""
    out.extend((section, part.strip()) for part in line.split(";") if part.strip())
    return section


# A last clause with no subject: "or is a significant advantage", "would be a plus", "a big plus".
BARE = re.compile(r"\s*(?:(?:and|or)\s+)?(?:(?:is|are|will be|would be|being|as)\s|an?\s+(?:[\w-]+\s+){0,2}"
                  r"(?:plus|bonus|advantage|asset|nice[- ]to[- ]have)\W*$)")


def clauses(line):
    """A line cut before its last clause when that clause alone is a plus: (text, a plus) each. Example: "Fluent
    English, German is a plus" -> [("Fluent English", False), ("German is a plus", True)]; "Go or Rust is a plus" ->
    [("Go or Rust is a plus", True)]. A last clause that names nothing of its own says it of the whole line (0.126.1):
    "Experience with Go, Rust, or is an advantage" and "Kafka, a big plus" are one plus each."""
    head, comma, last = line.rpartition(",")
    if comma and head.strip() and PLUS.search(jsenv.plain(last)) and not PLUS.search(jsenv.plain(head)) \
            and not BARE.match(jsenv.plain(last)):
        return [(head.strip(), False), (last.strip(), True)]
    return [(line, bool(PLUS.search(jsenv.plain(line))))]


def requirement(line, section, plus=None):
    """A row of the fit check's shape for one line: place nice (a plus word, or the nice section), must_years (years
    asked), else must; with its terms, domains and spoken languages. plus: clauses' answer, None to look."""
    import collect_postings as cp
    asked = years(line)
    plus = PLUS.search(jsenv.plain(line)) if plus is None else plus
    place = "nice" if section == "nice" or plus else "must_years" if asked else "must"
    return {"text": line[:TEXT_CHARS], "place": place, "years_asked": asked if place != "nice" else 0,
            "terms": terms(line), "domains": domains(line), "languages": sorted(cp.asked_languages(line))}


def parse(text, title=""):
    """The requirement rows of a posting: the title's (place title, its terms) first, then every line under a must
    or nice heading, and a line outside them that asks years of work (0.119.0: under a heading the table lacks); a
    posting with no such heading gives its lines that ask years of work, a short line with a word of need (0.119.0:
    "Strong communication skills", named or not) and a line with a plus word and a known term. Example:
    "Requirements:\\n- 5+ years of Java\\n- Kafka is a plus" -> must_years 5 java; nice kafka."""
    rows = [{"text": title[:TEXT_CHARS], "place": "title", "years_asked": 0, "terms": terms(title),
             "domains": domains(title), "languages": []}] if str(title).strip() else []
    found = items(text)
    headed = any(section in ("must", "nice") for section, _ in found)
    for section, line in found:
        flat = jsenv.plain(line)
        # A line asking years outside a must or nice section: a row with a need word or a term only; "Acme has been
        # developing software for over 20 years" is the company's age, never a row (0.119.0).
        work = bool(years(line)) and bool(NEED.search(flat) or terms(line))
        if section == "off":
            work = bool(OPENS.match(flat))
        if headed and section not in ("must", "nice") and not work:
            continue
        if not headed and not (work or NEED.search(flat) and (len(flat) <= NEED_CHARS or terms(line))
                               or PLUS.search(flat) and terms(line)):
            continue
        rows.extend(requirement(part, section, plus) for part, plus in clauses(line))
    return rows


def main():
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args, title = sys.argv[1:], ""
    while "--env" in args:  # every script takes it; show reads no record
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the job-search.env file: " + cli.usage(__doc__, __file__))
        del args[i:i + 2]
    if "--title" in args:
        i = args.index("--title")
        if i + 1 >= len(args):
            sys.exit("--title takes the job's title: fitparse.py show ad.md --title \"Java Developer\"")
        title = args[i + 1]
        del args[i:i + 2]
    if len(args) != 2 or args[0] != "show":
        sys.exit(cli.usage(__doc__, __file__))
    try:
        with open(args[1], encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
    except OSError as problem:
        sys.exit(f"{args[1]}: not readable ({problem.strerror or problem})")
    for row in parse(text, title):
        named = row["terms"] + [f"domain {d}" for d in row["domains"]] + [f"language {x}" for x in row["languages"]]
        print(f"{row['place']} | {row['years_asked']} | {', '.join(named)} | {' '.join(row['text'].split())}")


if __name__ == "__main__":
    main()
