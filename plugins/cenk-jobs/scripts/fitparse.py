"""Parse and normalize a job ad, token-free (0.112.0): a candidate ad's requirement lines as rows in the fit check's
shape (text, place, years_asked), each with the technologies, domains and spoken languages it names (the lexicon
data/skills.json; collect_postings.asked_languages). It reads the posting's text only, writes nothing and calls no
model; fitbench.py parse measures it against the model's stored rows.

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
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u00c0-\u00de\u0130\u0141\u015a\u017b])")

# A section's heading, on a line of its own (or before a colon on the line it opens), accents dropped (jsenv.plain):
# what the posting asks (MUST), what it would like (NICE), and what ends both (OTHER: tasks, offer, company).
_MUST = (r"requirements?|minimum qualifications|basic qualifications|required qualifications|qualifications|"
         r"required skills|skills (?:and|&) experience|must[- ]haves?|what you(?:.ll| will)? bring|"
         r"what we(?:.re| are) looking for|who you are|about you|your profile|you have|your skills|profile|"
         r"requisiti(?: richiesti)?|competenze(?: richieste)?|cosa cerchiamo|chi cerchiamo|il tuo profilo|"
         r"profilo(?: ricercato)?|anforderungen|(?:dein|ihr) profil|was (?:du|sie) mitbring(?:st|en)|qualifikationen|"
         r"requisitos|que buscamos|tu perfil|perfil(?: buscado)?|profil recherche|votre profil|competences requises|"
         r"(?:nasze )?wymagania|(?:czego )?oczekujemy|aranan nitelikler|gereksinimler|nitelikler|beklentilerimiz")
_NICE = (r"nice[- ]to[- ]haves?|good to have|bonus(?: points)?|preferred(?: qualifications| skills)?|"
         r"(?:it.s )?a plus|pluses|desirable|wunschenswert|von vorteil|titoli preferenziali|graditi|gradito|"
         r"valorable|se valorara|deseable|un plus|atouts|mile widziane|tercih sebebi")
_OTHER = (r"benefits|perks|what we offer|we offer|our offer|compensation|salary|about us|"
          r"about the (?:company|team|job)|how to apply|why join(?: us)?|the process|interview process|"
          r"equal opportunity|responsibilities|"
          r"your responsibilities|what you.ll do|what you will do|your role|the role|your tasks|tasks|"
          r"wir bieten|(?:deine|ihre) aufgaben|aufgaben|offriamo|cosa offriamo|responsabilita|mansioni|ofrecemos|"
          r"que ofrecemos|funciones|responsabilidades|nous offrons|(?:vos )?missions|oferujemy|"
          r"zakres obowiazkow|obowiazki|sunduklarimiz|is tanimi|sorumluluklar")
HEAD = re.compile(rf"^[\s#*>_|-]*(?:(?P<must>{_MUST})|(?P<nice>{_NICE})|(?P<other>{_OTHER}))\b[\s*_]*(?::|$)"
                  r"(?P<rest>.*)$")
BULLET = re.compile(r"^[\s>|]*(?:[-*•·▪◦●○■□‣⁃–—→"
                    r"✓✔➤]+|\(?\d{1,2}[.)]|\(?[a-z][.)])\s+")
# A word that makes a line a plus, not a must; a word of need or experience, which makes a line outside any section
# a requirement.
PLUS = re.compile(r"\b(?:plus|nice[- ]to[- ]have|bonus|preferred|preferably|desirable|ideally|beneficial|"
                  r"advantage\w*|welcome|an asset|would be great|von vorteil|wunschenswert|idealerweise|un atout|"
                  r"souhaite\w*|apprecie\w*|gradit\w*|preferenzial\w*|valorable|valoramos|se valorara|deseable|"
                  r"mile widzian\w*|tercih sebebi|tercihen)\b")
NEED = re.compile(r"\b(?:experience|knowledge|proficien\w*|familiar\w*|expertise|understanding|skills? in|"
                  r"degree|esperienza|conoscenza|erfahrung\w*|kenntniss\w*|experiencia|conocimientos?|"
                  r"connaissances?|doswiadczeni\w*|znajomosc\w*|deneyim\w*|bilgi\w*)\b")
NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8,
          "nove": 9, "dieci": 10, "ein": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6,
          "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
          "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "sept": 7,
          "huit": 8, "neuf": 9, "dix": 10, "dwa": 2, "trzy": 3, "cztery": 4, "piec": 5, "szesc": 6, "iki": 2,
          "uc": 3, "dort": 4, "bes": 5, "alti": 6}
_NUM = r"\d{1,2}|" + "|".join(sorted(NUMBER, key=len, reverse=True))
YEARS = re.compile(rf"\b({_NUM})\s*(?:\+|plus)?\s*(?:(?:-|to|bis|a|al|do)\s*\d{{1,2}}\s*)?\+?\s*"
                   r"(?:years?|yrs?|anni|anno|jahren?|jahre|jahr|anos|ano|ans|annees?|lat|lata|rok|yil)\b")
LEX = None  # the lexicon, compiled once: (lower-case pattern, {alias: term}, cased pattern, {form: term}, domains)


def lexicon():
    """The lexicon compiled: every alias of a term on the text in lower case with hyphens as spaces, a term's cased
    forms (Go, Spring: also common words) on the text as written, a domain's words like an alias."""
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
        for name, words in data["domains"].items():
            for word in [name] + words:
                domains[spaced(word)] = name

        def alternation(names):
            return "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
        LEX = (re.compile(rf"(?<![\w.+#])(?:{alternation(lower)})(?![\w+#])"), lower,
               re.compile(rf"(?<![\w.+#/-])(?:{alternation(cased)})(?![\w+#&-])"), cased,
               re.compile(rf"(?<![\w])(?:{alternation(domains)})(?![\w])"), domains, data["terms"])
    return LEX


def spaced(text):
    """A text as the lower-case patterns read it: jsenv.plain, a hyphen or underscore between word characters a
    space. Example: "Spring-Boot" -> "spring boot"."""
    return re.sub(r"(?<=\w)[-_](?=\w)", " ", jsenv.plain(text))


def terms(text):
    """The lexicon's terms a text names, in order, each once. Example: "Go, Spring-Boot and k8s; go-live" ->
    ["go", "spring boot", "kubernetes"]."""
    lower, by_lower, cased, by_cased, _, _, _ = lexicon()
    found = [(m.start(), m.end(), by_lower[m.group(0)]) for m in lower.finditer(spaced(text))]
    # A cased form inside a longer name is that name's ("Spring" in "Spring Boot"); the two texts align letter by
    # letter but for a letter whose plain form is longer (the German sharp s), which no name holds.
    found += [(m.start(), m.end(), by_cased[m.group(0)]) for m in cased.finditer(jsenv.fold(str(text)))
              if not any(a <= m.start() and m.end() <= b and (a, b) != m.span() for a, b, _ in found)]
    return list(dict.fromkeys(name for _, _, name in sorted(found)))


def domains(text):
    """The domains a text names. Example: "experience in banking or insurance" -> ["banking", "insurance"]."""
    _, _, _, _, pattern, by_word, _ = lexicon()
    return list(dict.fromkeys(by_word[m.group(0)] for m in pattern.finditer(spaced(text))))


def years(text):
    """The years a line asks, the lowest of a range, or 0. Example: "3-5 years of Java" -> 3; "almeno cinque anni"
    -> 5."""
    m = YEARS.search(jsenv.plain(text))
    if not m:
        return 0
    word = m.group(1)
    return int(word) if word.isdigit() else NUMBER[word]


def items(text):
    """(section, line) of a posting's text: each line with its bullet dropped, under the last heading read (must,
    nice, other; "" before any); a heading's own text after its colon is a line of its section."""
    section, out = "", []
    for raw in cascade.plain(text).splitlines():
        line = BULLET.sub("", raw).strip(" \t*_#>|")
        if not line:
            continue
        parts = SENTENCE.split(line) if len(line) > LONG else [line]
        if len(parts) > 1:  # a paragraph: a line a sentence, each read alone
            for part in parts:
                section = item(part, section, out)
            continue
        section = item(line, section, out)
    return out


def item(line, section, out):
    """One line read: a heading sets the section (its text after a colon is a line of it); else the line, cut at
    each semicolon, goes to out under the section. Returns the section."""
    flat = jsenv.plain(line)
    head = HEAD.match(flat) if len(flat) <= 80 or ":" in flat[:60] else None
    if head and (len(flat) <= 60 or head.group("rest").strip()):
        section = next(k for k in ("must", "nice", "other") if head.group(k))
        # the heading's colon is the line's first (a heading word holds none): the text after it is the rest, cut
        # on the line as written, since a letter's plain form may be longer (the German sharp s)
        line = line.split(":", 1)[1].strip(" \t*_:") if head.group("rest").strip() else ""
    out.extend((section, part.strip()) for part in line.split(";") if part.strip())
    return section


def clauses(line):
    """A line cut before its last clause when that clause alone is a plus: (text, a plus) each. Example: "Fluent
    English, German is a plus" -> [("Fluent English", False), ("German is a plus", True)]; "Go or Rust is a plus" ->
    [("Go or Rust is a plus", True)]."""
    head, comma, last = line.rpartition(",")
    if comma and head.strip() and PLUS.search(jsenv.plain(last)) and not PLUS.search(jsenv.plain(head)):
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
    or nice heading; a posting with no such heading gives its lines that ask years, a word of need or a plus word
    with a known term. Example: "Requirements:\\n- 5+ years of Java\\n- Kafka is a plus" ->
    must_years 5 java; nice kafka."""
    rows = [{"text": title[:TEXT_CHARS], "place": "title", "years_asked": 0, "terms": terms(title),
             "domains": domains(title), "languages": []}] if str(title).strip() else []
    found = items(text)
    headed = any(section in ("must", "nice") for section, _ in found)
    for section, line in found:
        if headed and section not in ("must", "nice"):
            continue
        if not headed:
            flat = jsenv.plain(line)
            if not (years(line) or (NEED.search(flat) or PLUS.search(flat)) and terms(line)):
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
