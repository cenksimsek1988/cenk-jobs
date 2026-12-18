"""The fit check with no token (0.113.0): an ad's requirement rows (fitparse.py) judged against the person's master
record, in the shape the model's fit check stores, then graded by the same rules (choices.regraded). It reads the
record and the ad's text, writes nothing and calls no model; fitbench.py run --scorer fitscore measures it.

A row's level: hands_on when the record holds each of its terms (one of them, for a row that offers a choice: "Go or
Rust") as a skill (searchterms.skills_of: the low levels left out) or a bullet's skill or text; adjacent when one
of them is held or of a held term's lexicon family (data/skills.json); else absent. A row naming only
domains: hands_on when a bullet's domain is one of them, else absent with closest the record's first domain, or
"none". A row naming no term and no domain is left out: neither a match nor a gap. Years held: the person's own
years_<skill> form answer (the one source of years, 0.97.0), else the distinct years of the bullets naming the term
(a row with no term: of every bullet); a held term with neither has its years unknown: no years_held, no seniority
gap. Gaps, one per must or must_years row that misses (a nice row never): stack (not hands_on; a cloud term's with
"warning"), domain, seniority (fewer years held than asked), hard (a spoken language asked the record lacks).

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
import fitparse  # noqa: E402
import jsenv  # noqa: E402
import searchterms as stt  # noqa: E402

CHOICE = re.compile(r"\b(?:or|oder|o|ou|lub|veya|ya da)\b|/")  # a row that offers a choice of terms
MUST = ("must_years", "must")


class Held:
    """What the record holds: terms (each with the years of the bullets naming it), the years the person states per
    skill (form_answers years_<skill>), the lexicon families of the terms, the bullets' domains in order, every
    bullet year, and the spoken languages known."""

    def __init__(self, env, record):
        self.years, self.domains, self.all_years = {}, [], set()
        for name in stt.skills_of(record):
            for term in fitparse.terms(name):
                self.years.setdefault(term, set())
        for _, items in careerlib.bullets(record):
            for bullet in items:
                when = {int(y) for y in bullet.get("years") or [] if str(y).isdigit()}
                self.all_years |= when
                names = [str(s) for s in bullet.get("skills") or [] if isinstance(s, str)]
                for term in fitparse.terms(" | ".join(names + [str(bullet.get("text") or "")])):
                    self.years.setdefault(term, set()).update(when)
                for word in bullet.get("domain") or []:
                    for name in fitparse.domains(str(word)) or [jsenv.low(str(word).strip())]:
                        if name and name not in self.domains:
                            self.domains.append(name)
        self.stated = {}
        for key, value in careerlib.answers_given(record).items():
            got = re.search(r"\d+", str(value or ""))
            if key.startswith("years_") and key != "years_of_experience" and got:
                for term in fitparse.terms(key[len("years_"):].replace("_", " ")):
                    self.years.setdefault(term, set())
                    self.stated[term] = max(self.stated.get(term, 0), int(got.group()))
        terms = fitparse.lexicon()[6]
        self.families = {terms[t].get("family") for t in self.years if t in terms}
        cp.ENV = env
        self.languages = set(cp.known_languages())

    def level(self, row):
        """(level, years held or None when unknown, closest) of a row; None for a row naming no term, domain or
        language."""
        terms = fitparse.lexicon()[6]
        names = row["terms"]
        if names:
            held = [t in self.years for t in names]
            near = [h or terms.get(t, {}).get("family") in self.families for t, h in zip(names, held)]
            choice = CHOICE.search(jsenv.plain(row["text"])) is not None
            level = "hands_on" if (any(held) if choice else all(held)) else "adjacent" if any(near) else "absent"
            known = [self.stated.get(t) or len(self.years[t]) for t in names if t in self.years]
            return level, (max(known) or None if known else 0), ""
        if row["domains"]:
            if any(d in self.domains for d in row["domains"]):
                return "hands_on", len(self.all_years), ""
            return "absent", 0, self.domains[0] if self.domains else "none"
        if row["languages"] or row["years_asked"]:
            return ("hands_on" if set(row["languages"]) <= self.languages else "absent"), len(self.all_years), ""
        return None


def fit(rows, held):
    """The stored fit's shape for parsed rows: {action, read, must_haves, hires_in, requirements, gaps}, for
    choices.regraded. Example: a must row "Kafka" the record lacks -> requirement level absent, gap stack."""
    terms = fitparse.lexicon()[6]
    reqs, gaps = [], []
    for row in rows:
        got = held.level(row)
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
        if row["languages"] and not set(row["languages"]) <= held.languages:
            gaps.append({"kind": "hard", "what": "a spoken language asked: " + ", ".join(row["languages"])})
        elif row["terms"] and level != "hands_on":
            cloud = any(terms.get(t, {}).get("kind") == "cloud" for t in row["terms"])
            gaps.append({"kind": "stack", "what": ", ".join(row["terms"]) + (" (warning)" if cloud else "")})
        elif not row["terms"] and row["domains"] and level != "hands_on":
            gaps.append({"kind": "domain", "what": ", ".join(row["domains"]), "closest": closest})
        if row["years_asked"] and years is not None and years < row["years_asked"] and level == "hands_on":
            gaps.append({"kind": "seniority", "what": f"{row['years_asked']} years asked, {years} held"})
    return {"action": "apply", "read": "full", "must_haves": [r["text"] for r in reqs if r["place"] in MUST],
            "hires_in": [], "requirements": reqs, "gaps": gaps}


def grade(prep, settings):
    """A fit's grade under the fit settings, every grade kept (tune.py's way): high, normal, long-shot, weak or skip;
    None for a fit that is unread (no posting text was read). fitbench.py replay and show grade through it."""
    out = choices.regraded(prep, "normal", settings, 999, 999)
    if out.get("grade") == "unread":
        return None
    return (out.get("grade") or "skip") if out.get("action") == "apply" else "skip"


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
    kinds = ", ".join(sorted({g["kind"] for g in prep["gaps"]})) or "none"
    print(f"grade: {grade(prep, settings) or 'unread'} (gaps: {kinds})")


if __name__ == "__main__":
    main()
