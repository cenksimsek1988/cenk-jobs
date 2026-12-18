"""The fit check with no token (0.113.0): an ad's requirement rows (fitparse.py) judged against the person's master
record, in the shape the model's fit check stores, then graded by the same rules (choices.regraded). It reads the
record and the ad's text, writes nothing and calls no model; fitbench.py run --scorer fitscore measures it.

A row's level: hands_on when the record holds each of its terms (one of them, for a row that offers a choice: "Go or
Rust") as a skill (searchterms.skills_of: the low levels left out) or a bullet's skill or text; adjacent when one
of them is held or of a held term's lexicon family (data/skills.json); else absent. A row naming only
domains: hands_on when a bullet's domain is one of them, else absent with closest the record's first domain, or
"none". A row naming no term and no domain is left out: neither a match nor a gap. Years held: the person's own
years_<skill> form answer (the one source of years, 0.97.0), else the years of the bullets naming the term (a row
with no term: the years_of_experience answer, else every bullet's); a held term with neither has its years unknown:
no years_held, no seniority gap. Gaps, one per must or must_years row that misses (a nice row never): stack (not
hands_on; a cloud term's with "warning"), domain, seniority (fewer years held than asked), hard (a spoken language
asked the record lacks).
0.119.0: a bullet's years [2017, 2021] are the span 2017 to 2021, five years (before: the two listed, two); a broad
term of the lexicon (its covers: backend, cloud, databases) is held when a term it covers is, with their years; a
row of a specific and a broad term is held by the specific one's years; the records with no spoken language listed
ask none (no hard gap; the search's language stop does the same). The prep counts its must rows named (a term,
domain or spoken language) and unnamed (the others, one asking only years among them); one with no level is shown
"must | 0 | unknown | <text>". An ad with must rows and none of them named is graded "unknown" (verdict), never
skip: its rows judge nothing. score(): choices.score with a row whose years are asked and whose held years are
unknown matched by its level, not as 0 years (before: an unknown read as absent).
The gate (FITSCORE_GATE=on, choices.py): gated() names the jobs whose grade is skip with every must row fully
named: none unnamed, none loose (a technical-looking word the lexicon lacks, fitparse.loose: "Acme-ETL"; or only
terms the lexicon marks ambiguous: "Go beyond your role", "Dein Chef"); evaluate.py ungraded leaves them out of
its plain sample, and so does the search's fit step (workflow_args.py, 0.119.2); off by default. Grading is the
same for a loose row.

python -I fitscore.py show <text file> [--title <job title>]
    Each row with its level and years, then the gaps and the grade. Example: must_years | 5 | hands_on, 8 years
    held | 5+ years of experience with Java; grade: normal (gaps: seniority)
Add --env <job-search.env> anywhere to pick the env file.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import careerlib  # noqa: E402
import choices  # noqa: E402
import cli  # noqa: E402
import collect_postings as cp  # noqa: E402
import fetch_jd  # noqa: E402
import fitparse  # noqa: E402
import jsenv  # noqa: E402
import searchterms as stt  # noqa: E402

# A row that offers a choice of terms: "Go or Rust", "Java/Kotlin", a list of examples ("a database such as
# PostgreSQL", "Kafka, RabbitMQ gibi", "Datenbanken wie PostgreSQL"; 0.119.0).
CHOICE = re.compile(r"\b(?:or|oder|o|oppure|ou|lub|veya|ya da|such as|e\.g|like|for example|similar|equivalent|"
                    r"ad es\w*|come|tipo|wie|z\.\s?b|beispielsweise|vergleichbar\w*|gibi|ornegin|benzeri)\b|/")
MUST = ("must_years", "must")


class Held:
    """What the record holds: terms (each with the years of the bullets naming it, a bullet's years read as the span
    from its first to its last: [2019, 2023] is five years, 0.119.0), the broad terms a held one covers (backend for
    Java, 0.119.0), the years the person states per skill (form_answers years_<skill>) and in all
    (years_of_experience, 0.119.0), the lexicon families of the terms, the bullets' domains in order, every bullet
    year, and the spoken languages known."""

    def __init__(self, env, record):
        self.years, self.domains, self.all_years = {}, [], set()
        for name in stt.skills_of(record):
            for term in fitparse.terms(name):
                self.years.setdefault(term, set())
        for _, items in careerlib.bullets(record):
            for bullet in items:
                given = [int(y) for y in bullet.get("years") or [] if str(y).isdigit()]
                when = set(range(min(given), max(given) + 1)) if given else set()
                self.all_years |= when
                names = [str(s) for s in bullet.get("skills") or [] if isinstance(s, str)]
                for term in fitparse.terms(" | ".join(names + [str(bullet.get("text") or "")])):
                    self.years.setdefault(term, set()).update(when)
                for word in bullet.get("domain") or []:
                    for name in fitparse.domains(str(word)) or [jsenv.low(str(word).strip())]:
                        if name and name not in self.domains:
                            self.domains.append(name)
        self.stated, self.total = {}, None
        for key, value in careerlib.answers_given(record).items():
            got = re.search(r"\d+", str(value or ""))
            if key == "years_of_experience" and got:
                self.total = int(got.group())
            elif key.startswith("years_") and got:
                for term in fitparse.terms(key[len("years_"):].replace("_", " ")):
                    self.years.setdefault(term, set())
                    self.stated[term] = max(self.stated.get(term, 0), int(got.group()))
        terms = fitparse.lexicon()[6]
        self.broad = {name for name, entry in terms.items() if entry.get("covers")}
        for name in self.broad - set(self.years):  # a broad term is held when a term it covers is
            covered = [t for t in terms[name]["covers"] if t in self.years]
            if covered:
                self.years[name] = set().union(*(self.years[t] for t in covered))
        self.families = {terms[t].get("family") for t in self.years if t in terms}
        cp.ENV = env
        self.languages = set(cp.known_languages())

    def worked(self):
        """The years of work in all: the person's years_of_experience answer, else the bullets' years, else None
        (unknown: no seniority gap)."""
        return self.total if self.total is not None else len(self.all_years) or None

    def spoken(self, asked):
        """True when the record lists each spoken language asked, or lists none (the search's rule: with no
        languages recorded, every posting passes; 0.119.0)."""
        return not self.languages or set(asked) <= self.languages

    def level(self, row):
        """(level, years held or None when unknown, closest) of a row; None for a row naming no term, domain or
        language. A held specific term's years go before a broad one's ("Java backend": Java's)."""
        terms = fitparse.lexicon()[6]
        names = row["terms"]
        if names:
            held = [t in self.years for t in names]
            near = [h or terms.get(t, {}).get("family") in self.families for t, h in zip(names, held)]
            choice = CHOICE.search(jsenv.plain(row["text"])) is not None
            level = "hands_on" if (any(held) if choice else all(held)) else "adjacent" if any(near) else "absent"
            mine = [t for t in names if t in self.years]
            mine = [t for t in mine if t not in self.broad] or mine
            known = [self.stated.get(t) or len(self.years[t]) for t in mine]
            return level, (max(known) or None if known else 0), ""
        if row["domains"]:
            if any(d in self.domains for d in row["domains"]):
                return "hands_on", self.worked(), ""
            return "absent", 0, self.domains[0] if self.domains else "none"
        if row["languages"] or row["years_asked"]:
            return ("hands_on" if self.spoken(row["languages"]) else "absent"), self.worked(), ""
        return None


def fit(rows, held):
    """The stored fit's shape for parsed rows: {action, read, must_haves, hires_in, requirements, gaps}, for
    choices.regraded, with named (the must rows naming a term, domain or spoken language), unnamed (the texts of the
    other must rows, a row asking only years among them) and loose (0.119.0: the texts of the named must rows the
    gate takes as not fully named: a technical-looking word the lexicon lacks, or only ambiguous terms). Example: a
    must row "Kafka" the record lacks -> requirement level absent, gap stack; "Experience with Snowflake and
    Acme-ETL" -> loose."""
    terms = fitparse.lexicon()[6]
    reqs, gaps, named, unnamed, loose = [], [], 0, [], []
    for row in rows:
        got = held.level(row)
        if row["place"] in MUST:
            if row["terms"] or row["domains"] or row["languages"]:
                named += 1
                vague = row["terms"] and not row["domains"] and not row["languages"] and all(
                    terms.get(t, {}).get("ambiguous") for t in row["terms"])
                if vague or fitparse.loose(row["text"]):
                    loose.append(row["text"])
            else:
                unnamed.append(row["text"])
        if got is None:
            continue
        level, years, closest = got
        req = {"text": row["text"], "place": row["place"], "level": level, "years_asked": row["years_asked"]}
        if years is not None:
            req["years_held"] = years
        if closest:
            req["closest"] = closest
        reqs.append(req)
        if row["place"] not in MUST:
            continue
        if row["languages"] and not held.spoken(row["languages"]):
            gaps.append({"kind": "hard", "what": "a spoken language asked: " + ", ".join(row["languages"])})
        elif row["terms"] and level != "hands_on":
            cloud = any(terms.get(t, {}).get("kind") == "cloud" for t in row["terms"])
            gaps.append({"kind": "stack", "what": ", ".join(row["terms"]) + (" (warning)" if cloud else "")})
        elif not row["terms"] and row["domains"] and level != "hands_on":
            gaps.append({"kind": "domain", "what": ", ".join(row["domains"]), "closest": closest})
        if row["years_asked"] and years is not None and years < row["years_asked"] and level == "hands_on":
            gaps.append({"kind": "seniority", "what": f"{row['years_asked']} years asked, {years} held"})
    return {"action": "apply", "read": "full", "must_haves": [r["text"] for r in reqs if r["place"] in MUST],
            "hires_in": [], "requirements": reqs, "gaps": gaps, "named": named, "unnamed": unnamed, "loose": loose}


def unknown(prep):
    """True for a fit of this script whose must rows the lexicon names none of (none parsed, or each naming no
    term, domain, spoken language or years): its grade is "unknown", never a skip (0.119.0). A stored fit of the
    fit check (no "named") is never one."""
    return "named" in prep and not prep["named"]


def verdict(prep, settings):
    """(grade, reason): high, normal, long-shot, weak or skip with choices.regraded's reason; unknown for an unknown
    fit; (None, "") for an unread one."""
    if unknown(prep):
        return "unknown", "the lexicon names none of its must rows"
    out = choices.regraded(prep, "normal", settings, 999, 999)
    if out.get("grade") == "unread":
        return None, ""
    return ((out.get("grade") or "skip") if out.get("action") == "apply" else "skip"), str(out.get("reason") or "")


def grade(prep, settings):
    """A fit's grade under the fit settings, every grade kept (tune.py's way): high, normal, long-shot, weak or skip;
    unknown for an unknown fit (0.119.0); None for a fit that is unread (no posting text was read). fitbench.py
    replay and show grade through it."""
    return verdict(prep, settings)[0]


def score(prep, settings):
    """choices.score of this script's fit, with a held row whose years are unknown matched by its level (0.119.0:
    choices.match_of reads a missing years_held as 0, so a held skill with no dated bullet scored as absent); None
    for an unknown fit. Example: "2 years of PostgreSQL", held, years unknown -> match 1, not 0."""
    if unknown(prep):
        return None
    reqs = [dict(r, years_asked=0) if r.get("years_asked") and "years_held" not in r else r
            for r in prep.get("requirements") or []]
    return choices.score(dict(prep, requirements=reqs), settings)


def gate_skips(prep, settings):
    """The gate's skip reason for a fit, "" for none: a skip with every must row fully named (no unnamed row, a
    years-only one included, and no loose one); never an unknown fit."""
    got, why = verdict(prep, settings)
    fully = not prep.get("unnamed") and not prep.get("loose") and not unknown(prep)
    return why or "a skip" if got == "skip" and fully else ""


def gate_on(env):
    """FITSCORE_GATE in job-search.env (choices.py, default off; 0.119.0): on lets a daily fit step skip the fit
    check for a job fitscore puts in skip with every must row named. A value not off or on ends the script with
    one line."""
    return choices.value(env, "FITSCORE_GATE")[0] == "on"


def gated(env, rows, texts, preps=None):
    """{job id: why} of the jobs the gate skips (FITSCORE_GATE=on; {} when off): each job's kept ad text (texts:
    {id: file}) parsed with its title and judged against the master record. rows: {id: job}. Example: a must row
    "Fluent German" with no German in the records -> {"J3": "fitscore gate: a hard gap: a spoken language asked:
    german"}.
    preps: a dict that takes each skipped job's fit, its gaps for the record (workflow_args.py, 0.119.2)."""
    if not gate_on(env) or not rows:
        return {}
    settings, held, out = choices.fit_settings(env), Held(env, careerlib.record(env)), {}
    for job_id, job in rows.items():
        path = texts.get(job_id)
        if not path:
            continue
        prep = fit(fitparse.parse(fetch_jd.body(path), str(job.get("title") or "")), held)
        why = gate_skips(prep, settings)
        if why:
            out[job_id] = "fitscore gate: " + why
            if preps is not None:
                preps[job_id] = prep
    return out


def main():
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args, title, explicit = sys.argv[1:], "", None
    for key in ("--env", "--title"):
        while key in args:
            i = args.index(key)
            if i + 1 >= len(args):
                sys.exit(f"{key} takes a value: " + cli.usage(__doc__, __file__))
            if key == "--env":
                explicit = args[i + 1]
            else:
                title = args[i + 1]
            del args[i:i + 2]
    if len(args) != 2 or args[0] != "show":
        sys.exit(cli.usage(__doc__, __file__))
    try:
        with open(args[1], encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
    except OSError as problem:
        sys.exit(f"{args[1]}: not readable ({problem.strerror or problem})")
    env = jsenv.load(explicit, __file__)
    settings = choices.fit_settings(env)
    held = Held(env, careerlib.record(env))
    prep = fit(fitparse.parse(text, title), held)
    for req in prep["requirements"]:
        held_years = f"{req['years_held']} years held" if "years_held" in req else "years held unknown"
        print(f"{req['place']} | {req['years_asked']} | {req['level']}, {held_years}"
              + (f", closest {req['closest']}" if req.get("closest") else "") + f" | {' '.join(req['text'].split())}")
    shown = {req["text"] for req in prep["requirements"]}
    for text in prep["unnamed"]:
        if text not in shown:  # a row asking only years is shown above, with its level
            print(f"must | 0 | unknown | {' '.join(text.split())}")
    kinds = ", ".join(sorted({g["kind"] for g in prep["gaps"]})) or "none"
    print(f"grade: {grade(prep, settings) or 'unread'} (gaps: {kinds})")


if __name__ == "__main__":
    main()
