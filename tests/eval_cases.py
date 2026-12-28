"""The title rules judged on the fit results (0.105.0): refine proposes, the person's yes learns, a no declines,
evaluate.py shows the numbers; the fit check against what came of the applications, the repeat test's sample and
its agreement, the jobs no fit check judged; a case each, on made-up homes; run by tests/run.sh.

    python -I tests/eval_cases.py <scripts folder> <empty work folder> <case> [old|new]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fault_cases import DAY, home_of, job, load, oc, ok, script, write  # noqa: E402  (its homes and script runner)
import searchterms  # noqa: E402  (the scripts folder is on the path: offer_cases)

PROPOSED = ('title rule proposed: "sales" (20 judged, none good, p 0.0089, domain): yes: searches.py rules learn '
            '"sales"; no: searches.py rules remove "sales"')
# A kept ad text holds 300 characters or more (fetch_jd.kept_text, 0.106.0): shorter is no text.
AD = ("Acme builds planning software for hospitals. The backend team writes Java and Kotlin services on PostgreSQL "
      "and Kafka, runs them on Kubernetes and owns them in production. You design APIs, review code, mentor two "
      "engineers and work with product on the roadmap. Five years of Java and one of Spring Boot are needed.")
OLD = {"word": "cobol", "reason": "domain", "count": 6, "date": DAY(40), "by": "auto"}  # learned before 0.105.0
LEFT = "left out, as a fit check stops on them before the ad: "  # evaluate.py ungraded <n>'s line (0.107.0)


def fitted(n, title, grade=None, kind="domain"):
    """A made-up judged job: a grade, or a fit skip for a gap kind (None: none named)."""
    if grade:
        return job(f"J{n}", title, "pending", prep={"grade": grade})
    return job(f"J{n}", title, "skipped", reason="fit-hard", date=DAY(3),
               history=[{"date": DAY(3), "status": "skipped", "note": "fit: a hard gap"}],
               prep={"action": "skip", "read": "full", "grade": "skip",
                     "gaps": [{"kind": kind, "text": "x", "hard": True}] if kind else []})


def made(rules):
    """200 judged jobs, 40 good: 180 "Backend Developer" (40 high, 140 weak), 20 "Sales Engineer" skipped for their
    title (17 domain, 3 naming no kind); 5 more "Sales Engineer" skipped for the place, which no test counts. The
    search's term "rust engineer" makes "engineer" the person's own word: never proposed."""
    jobs = [fitted(n, "Backend Developer", "high" if n < 40 else "weak") for n in range(180)]
    jobs += [fitted(200 + n, "Sales Engineer", kind="domain" if n < 17 else None) for n in range(20)]
    jobs += [fitted(300 + n, "Sales Engineer", kind="relocation") for n in range(5)]
    home = home_of([(f"Acme {n % 7}", dict(row, found_by="script:greenhouse:acme")) for n, row in enumerate(jobs)],
                   extra="ROLE_TERMS=rust engineer\n", rules=rules)
    ok(home, "searches.py", "add", "Acme jobs", "rust engineer", "source=greenhouse", "board=acme")
    return home


def refused(home, *args):
    code, out, err = script(home, *args)
    assert code == 1 and "Traceback" not in err, (args, code, out, err)
    return err


# --- refine proposes, the person's yes learns --------
def propose():
    """refine proposes the title word clearly worse than the rest and writes nothing, --apply neither; the person's
    yes (rules learn) writes it with its numbers; a word not proposed, the row's own words and a learned one are not
    learned."""
    home = made({"no": "intern"})
    before = oc.read(home, "apply", "search-rules.json")
    for apply in ((), ("--apply",)):
        out = ok(home, "searches.py", "refine", *apply)
        assert [ln for ln in out.splitlines() if ln.startswith("title rule")] == [PROPOSED], out
        assert "dry run" not in out and oc.read(home, "apply", "search-rules.json") == before, out
    assert 'not proposed now: "backend"' in refused(home, "searches.py", "rules", "learn", "backend")
    assert 'not proposed now: "engineer"' in refused(home, "searches.py", "rules", "learn", "engineer")
    out = ok(home, "searches.py", "rules", "learn", "Sales")
    assert out.strip() == 'learned: the title rule "sales" (domain, 20 judged, none good, p 0.0089): in "no"', out
    raw = load(home, "apply/search-rules.json")
    assert raw["no"] == "intern|" + searchterms.pattern("sales"), raw
    assert raw["learned"] == [{"key": "no", "word": "sales", "pattern": searchterms.pattern("sales"),
                               "reason": "domain", "count": 20, "date": DAY(0), "good": 0, "p": 0.0089}], raw
    assert "not proposed now" in refused(home, "searches.py", "rules", "learn", "sales")
    out = ok(home, "searches.py", "refine", "--apply")
    assert out.strip() == "refine: no change", out
    out = ok(home, "searches.py", "rules")
    assert f'learned: "sales" (domain, 20 judged, 0 good, p 0.0089, {DAY(0)})' in out, out


# --- a no declines --------
def decline():
    """The person's no to a proposal (rules remove of a word never learned) declines it: listed, never proposed or
    learned again; a word removed twice is refused."""
    home = made({"no": "intern"})
    out = ok(home, "searches.py", "rules", "remove", "sales")
    assert out.strip() == 'declined: the title word "sales": never proposed', out
    raw = load(home, "apply/search-rules.json")
    assert raw["no"] == "intern" and [e["word"] for e in raw["learned"]] == ["sales"], raw
    assert raw["learned"][0]["removed"] == DAY(0) and raw["learned"][0]["by"] == "person", raw
    out = ok(home, "searches.py", "refine")
    assert "title rule" not in out, out
    refused(home, "searches.py", "rules", "learn", "sales")
    out = ok(home, "searches.py", "rules")
    assert 'declined: "sales"' in out and "never proposed" in out, out
    refused(home, "searches.py", "rules", "remove", "sales")
    assert load(home, "apply/search-rules.json") == raw, "a refused remove wrote"


# --- a rule learned before 0.105.0 --------
def stale():
    """A rule learned before 0.105.0 on 6 skips cannot be tested: refine asks once whether to take it out (--apply
    marks it asked), the listing keeps its old numbers, and it stays in "no" until the person removes it. A rule
    still clearly worse on its numbers is not asked."""
    sales = {"key": "no", "word": "sales", "pattern": searchterms.pattern("sales"), "reason": "domain", "count": 20,
             "date": DAY(1), "good": 0, "p": 0.0089}
    no = "intern|" + searchterms.pattern("cobol") + "|" + searchterms.pattern("sales")
    home = made({"no": no, "learned": [dict(OLD), sales]})
    before = oc.read(home, "apply", "search-rules.json")
    asked = ('title rule no longer clearly worse: "cobol" (6 judged when learned, too few to test): yes takes it '
             'out: searches.py rules remove "cobol"')
    out = ok(home, "searches.py", "refine")
    assert out.splitlines() == [asked, "dry run: nothing written (searches.py refine --apply)"], out
    assert oc.read(home, "apply", "search-rules.json") == before, "a dry run wrote"
    out = ok(home, "searches.py", "refine", "--apply")
    assert out.splitlines() == [asked], out
    raw = load(home, "apply/search-rules.json")
    assert raw["no"] == no and raw["learned"] == [dict(OLD, asked=DAY(0)), sales], raw
    out = ok(home, "searches.py", "refine", "--apply")
    assert out.strip() == "refine: no change", out
    out = ok(home, "searches.py", "rules")
    assert f'learned: "cobol" (domain, 6 skips in 30 days, {DAY(40)})' in out, out
    ok(home, "searches.py", "rules", "remove", "cobol")
    raw = load(home, "apply/search-rules.json")
    assert raw["no"] == "intern|" + searchterms.pattern("sales"), raw


# --- evaluate.py --------
def words():
    """evaluate.py words: the totals, the number of tests, each tested word with its numbers, the clearly worse one
    marked, a learned rule too small to test named; rules <file>: the judged jobs a changed file would drop or keep.
    Neither writes."""
    home = made({"no": "intern|" + searchterms.pattern("cobol"), "learned": [dict(OLD)]})
    before = oc.read(home, "apply", "search-rules.json")
    out = ok(home, "evaluate.py", "words").splitlines()
    assert out[0] == "judged 200, good 40 (20.0%); tests 4 (Benjamini-Hochberg at 5%)", out
    assert "sales: 20 judged, 0 good, p 0.0089, clearly worse" in out, out
    assert out[-1] == 'learned "cobol": 6 judged, 0 good, untested (too few to be clearly worse)', out
    assert any(ln.startswith("backend: 180 judged, 40 good, p ") and not ln.endswith("worse") for ln in out), out
    path = write(home, "other-rules.json", {"no": "intern|backend"})
    out = ok(home, "evaluate.py", "rules", path).splitlines()
    assert out[0].startswith("dropped by the file 180 (good 40): Backend Developer; "), out
    assert out[1].startswith("kept by the file 0 (good 0)"), out
    write(home, "other-rules.json", "{cut")
    assert "not readable as title rules" in refused(home, "evaluate.py", "rules", path)
    assert oc.read(home, "apply", "search-rules.json") == before, "evaluate.py wrote"


# --- the fit check against what came of the applications (0.105.0) --------
def sent(job_id, grade, date, stamp=True, **more):
    """A made-up job sent 60 days ago (no answer by now, unless a step or a rejection is added) with its grade, graded
    on its date by 0.106.0 (stamp; False: a grade from before 0.106.0)."""
    graded = {"graded": {"date": date, "version": "0.106.0", "by": "fit check"}} if stamp else {}
    return job(job_id, "Backend Developer", "submitted", prep=dict({"grade": grade}, **graded), date=date, **more)


def tree(home):
    """Every file of a home with its text: what a read-only command must leave as it was."""
    found = {}
    for folder, _, names in os.walk(home):
        for name in names:
            with open(os.path.join(folder, name), "rb") as fh:
                found[os.path.join(folder, name)] = fh.read()
    return found


def grades():
    """evaluate.py grades: per fit result its jobs, kept texts, sent, accepted (a step), by a person (a call, an
    interview), rejected, no answer, waiting and the rate accepted of answered; then the trend over the grades on the
    answered jobs; --month a row per month and plugin version graded (prep "graded"; none: before 0.106.0) before
    each total, never by the posting's date. A long-shot with no job has no row. It writes nothing."""
    october, november = "2026-10-05", "2026-11-05"
    rows = [sent("H0", "high", october, _text=AD), *[sent(f"H{n}", "high", november) for n in range(1, 5)],
            sent("H5", "high", november, applied=DAY(2)), job("H6", "Backend Developer", text=AD, date=november),
            sent("N0", "normal", november, _text=AD), sent("N1", "normal", november),
            *[sent(f"W{n}", "weak", november) for n in range(5)],
            dict(fitted(0, "Sales Engineer"), date=november),
            job("G0", "Backend Developer", prep={"grade": None}, date=november)]
    home = home_of([("Acme", row) for row in rows])
    for pid, name in (("H0", "Screening call"), ("H1", "Online test"), ("W4", "Interview")):
        ok(home, "track.py", "step", pid, "add", f"name={name}", f"date={DAY(9)}")
    for pid in ("H2", "N0", "W0", "W1", "W2"):
        ok(home, "track.py", "outcome", pid, "rejected", DAY(1))
    before = tree(home)
    head = ("grade | jobs | with text | sent | accepted | by a person | rejected | withdrawn | closed | no answer | "
            "waiting | rate")  # withdrawn and closed: 0.110.0
    totals = ["high | 7 | 2 | 6 | 2 | 1 | 1 | 0 | 0 | 2 | 1 | 67%", "normal | 2 | 1 | 2 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0%",
              "weak | 5 | 0 | 5 | 1 | 1 | 3 | 0 | 0 | 1 | 0 | 25%", "skip | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -",
              "no grade | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -",
              "hiring steps: accepted 3: archived 0, steps only in step folders 0 (0 folders), withdrawn after a step 0",
              "no grade with a hiring step: 0"]
    trend = "trend over the grades: z 0.97, p 0.17 (answered 8)"
    out = ok(home, "evaluate.py", "grades").splitlines()
    assert out == [head, *totals, trend], out
    out = ok(home, "evaluate.py", "grades", "--month").splitlines()
    assert out[:5] == [head, "high 2026-10 0.106.0 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 100%",
                       "high 2026-11 0.106.0 | 5 | 0 | 5 | 1 | 0 | 1 | 0 | 0 | 2 | 1 | 50%",
                       "high before 0.106.0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -", totals[0]], out
    assert [ln for ln in out if not ln.split(" |")[0].endswith("0.106.0")] == [head, *totals, trend], out
    assert tree(home) == before, "evaluate.py grades wrote"


def sample():
    """evaluate.py sample: the jobs a grade (10 by default) with a kept text, at random, ids only, shuffled; a grade
    with fewer gives all; --seed the same again; a skip or a job with no text is never picked. A home with no answered
    job has an untested trend; a wrong number or option is refused."""
    rows = [job(f"H{n}", "Backend Developer", text=AD if n < 3 else "") for n in range(4)]
    rows += [job("N0", "Backend Developer", text=AD, prep={"grade": "normal"})]
    rows += [job(f"W{n}", "Backend Developer", text=AD, prep={"grade": "weak"}) for n in range(2)]
    rows += [dict(fitted(0, "Sales Engineer"), _text=AD)]
    home = home_of([("Acme", row) for row in rows])
    out = ok(home, "evaluate.py", "sample", "2", "--seed", "7").splitlines()
    assert out[0] == "sample 5: high 2 of 3, normal 1 of 1, long-shot 0 of 0, weak 2 of 2", out
    assert len(out) == 6 and {"N0", "W0", "W1"} < set(out[1:]) and set(out[1:]) < {"H0", "H1", "H2", "N0", "W0",
                                                                                    "W1"}, out
    assert ok(home, "evaluate.py", "sample", "--seed", "7", "2").splitlines() == out, "a seed picked otherwise"
    out = ok(home, "evaluate.py", "sample").splitlines()
    assert out[0] == "sample 6: high 3 of 3, normal 1 of 1, long-shot 0 of 0, weak 2 of 2", out
    assert sorted(out[1:]) == ["H0", "H1", "H2", "N0", "W0", "W1"], out
    out = ok(home, "evaluate.py", "grades").splitlines()
    assert out[-1] == "trend over the grades: untested (answered 0: none, or all alike)", out
    for bad in (("sample", "0"), ("sample", "two"), ("sample", "--seed"), ("sample", "--seed", "x"),
                ("words", "--month"), ("grades", "--seed", "3"), ("alpha", "a", "b"), ("sample", "--month")):
        refused(home, "evaluate.py", *bad)


def ungraded():
    """evaluate.py ungraded: the jobs no fit check judged, those with a kept text, those today's title rules drop by
    rule; <n> of those with a text at random, ids only, --seed the same again; then regrades.jsonl's grades for them,
    a job's last line, and good among those dropped; a judged job's line is never counted, an unreadable one is; a
    regrades.jsonl it cannot open has its own line; nothing written; a wrong number is refused."""
    rows = [fitted(0, "Backend Developer", "high")]
    rows += [job(f"U{n}", "Backend Developer", status="skipped", text=AD if n < 3 else "") for n in range(4)]
    rows += [job(f"S{n}", "Sales Manager", status="skipped", text=AD) for n in range(2)]
    # TITLE_STOP=off (0.118.0): the sample's own case keeps the titles the rules drop (the stop: scope_cases.py title)
    home = home_of([("Acme", row) for row in rows], extra="TITLE_STOP=off\n",
                   rules={"no": searchterms.pattern("sales")})
    before = tree(home)
    head = "ungraded 6, with a kept text 5, dropped by today's title rules 2 (no 2)"
    assert ok(home, "evaluate.py", "ungraded").splitlines() == [head]
    out = ok(home, "evaluate.py", "ungraded", "3", "--seed", "7").splitlines()
    assert out[:3] == [head, LEFT + "0", "sample 3 of 5"] and len(out) == 6, out
    assert len(set(out[3:])) == 3 and set(out[3:]) < {"U0", "U1", "U2", "S0", "S1"}, out
    assert ok(home, "evaluate.py", "ungraded", "--seed", "7", "3").splitlines() == out, "a seed picked otherwise"
    assert ok(home, "evaluate.py", "ungraded", "9").splitlines()[2] == "sample 5 of 5"
    assert tree(home) == before, "evaluate.py ungraded wrote"
    lines = [json.dumps({"id": i, "grade": g, "method": "fit check", "model": "sonnet", "date": DAY(0), "run": 1})
             for i, g in (("U0", "high"), ("U0", "weak"), ("U1", "normal"), ("S0", "high"), ("S1", "weak"),
                          ("J0", "high"), ("U2", "great"))]
    path = write(home, "apply/regrades.jsonl", "\n".join(lines + ["{cut"]) + "\n")
    before = tree(home)
    out = ok(home, "evaluate.py", "ungraded").splitlines()
    assert out == [head, "graded since 4, good 2 (50%); dropped by today's title rules 2, good 1",
                   "regrades.jsonl: 2 unreadable lines left out"], out
    assert tree(home) == before, "evaluate.py ungraded wrote"
    os.remove(path)
    os.mkdir(path)  # a file it cannot open: its own line, the counts still shown
    out = ok(home, "evaluate.py", "ungraded").splitlines()
    assert out[0] == head and len(out) == 2 and out[1].startswith("regrades.jsonl: not readable ("), out
    for bad in (("ungraded", "0"), ("ungraded", "x"), ("ungraded", "--month"), ("ungraded", "1", "2")):
        refused(home, "evaluate.py", *bad)


def early():
    """evaluate.py ungraded <n> (0.107.0): never a job a fit check stops on before it reads the ad, each counted by
    its stop: an excluded employer, a place outside the person's (a city, a hybrid office) or unclear (no place), a
    title naming only another language, a language the text asks that the records lack, and (0.118.0, TITLE_STOP on
    by default) a title the title rules drop; a language that is a plus and one the records list stay in. Without
    <n> the lines are as before; nothing written."""
    rows = [job("P1", "Backend Developer", "skipped", text=AD, location="Toronto, Canada"),
            job("P2", "Backend Developer", "skipped", text=AD, location="Dublin, Ireland (Hybrid)"),
            job("P3", "Backend Developer", "skipped", text=AD + " Fluent German (C1) is a must."),
            job("P4", "Senior Golang Engineer", "skipped", text=AD),
            job("P5", "Backend Developer", "skipped", text=AD, location=""),
            job("K1", "Backend Developer", "skipped", text=AD + " German is a plus; fluent English is required."),
            job("K2", "Backend Developer", "skipped", text=AD + " Ottima conoscenza dell'italiano, madrelingua."),
            job("K3", "Sales Manager", "skipped", text=AD)]
    home = home_of([("Acme", row) for row in rows] + [("Beta Ltd", job("P6", "Backend Developer", "skipped", text=AD))],
                   extra="PLACES=Rome, Italy\n", rules={"no": searchterms.pattern("sales")})
    write(home, "apply/fit-settings.json", {"work_languages": ["Java"]})
    write(home, "career-records/career.json", {"meta": {"name": "Jane Doe"}, "facts": [], "form_answers": {},
                                                "languages": ["English", "Italiano"]})
    ok(home, "employer.py", "decide", "Beta Ltd", "exclude")
    before = tree(home)
    head = "ungraded 9, with a kept text 9, dropped by today's title rules 1 (no 1)"
    assert ok(home, "evaluate.py", "ungraded").splitlines() == [head]
    out = ok(home, "evaluate.py", "ungraded", "9").splitlines()
    assert out[:3] == [head, LEFT + "7 (employer 1, place 2, place unclear 1, other language 1, language 1, title 1)",
                       "sample 2 of 2"], out
    assert sorted(out[3:]) == ["K1", "K2"], out
    assert tree(home) == before, "evaluate.py ungraded wrote"
    import collect_postings as cp
    asked = {"Sehr gute Deutschkenntnisse und Englisch": {"german"},
             "We build cloud native apps with React Native for Polish banks.": set(),
             "Spanish is a plus": set(), "Spanish Fluency: A significant advantage for our projects.": set(),
             "Fluent English: must, German: a plus": {"english"}, "Fluent German; English: a plus": {"german"},
             "French (B2) required": {"french"}, "Español nativo": {"spanish"},
             "Se requiere español fluido": {"spanish"}, "Se valorará español nativo": set(),
             "Deutsch auf muttersprachlichem Niveau": {"german"},
             "Fluent German required, English is a plus": {"german"},
             "Fluent English; Spanish is a plus": {"english"},
             "Fluent in English, German and French": {"english", "german", "french"},
             "Spanish team; fluent English": {"english"},
             "Native German speaker": {"german"}, "React Native or Flutter; English": set(),
             "Sede romana, inglese indispensabile": set(), "Polish the UI; strong Java is required": set(),
             "Fluent Polish": {"polish"}}
    got = {text: cp.asked_languages(text) for text in asked}
    assert got == asked, {t: g for t, g in got.items() if g != asked[t]}


# Made-up ads with no place in them (0.108.0), so that only the language stop can leave them out.
ADS = {"spanish": "Acme busca un desarrollador backend para su equipo. Trabajarás con Java y Spring Boot en un entorno "
                  "remoto desde cualquier lugar. Buscamos una persona con experiencia en el diseño de APIs y en la "
                  "gestión de bases de datos. Ofrecemos un salario competitivo, horario flexible y formación continua. "
                  "Los candidatos deben tener al menos cinco años de experiencia y conocimientos de Kubernetes. Si te "
                  "interesa este puesto, envía tu currículum y nos pondremos en contacto contigo lo antes posible. "
                  "También valoramos la experiencia con Kafka y las metodologías ágiles.",
       "german": "Acme sucht einen Backend-Entwickler für unser Team. Du arbeitest mit Java und Spring Boot und bist "
                 "für die Entwicklung unserer Dienste verantwortlich. Wir bieten dir ein flexibles Arbeitsumfeld, ein "
                 "attraktives Gehalt und die Möglichkeit, im Homeoffice zu arbeiten. Du hast mindestens fünf Jahre "
                 "Erfahrung in der Softwareentwicklung und bringst Kenntnisse in Kubernetes mit. Außerdem arbeitest du "
                 "eng mit dem Produktteam zusammen und unterstützt die Kollegen bei der Planung. Wenn du Interesse "
                 "hast, freuen wir uns auf deine Bewerbung über unser Portal.",
       "turkish": "Acme, ofisimizde çalışacak bir backend geliştirici arıyor. Java ve Spring Boot ile servisler "
                  "geliştirecek ve bu servisleri Kubernetes üzerinde yöneteceksiniz. Adayların en az beş yıl yazılım "
                  "geliştirme deneyimine sahip olması ve takım çalışmasına yatkın olması beklenmektedir. Ekibimiz için "
                  "PostgreSQL ve Kafka bilgisi olan, yeni teknolojileri öğrenmeye istekli bir çalışma arkadaşı "
                  "arıyoruz. Esnek çalışma saatleri, özel sağlık sigortası ve eğitim desteği sunuyoruz. Bu pozisyon "
                  "için başvurularınızı web sitemiz üzerinden yapabilirsiniz.",
       "italian": "Acme cerca uno sviluppatore backend per il proprio team. Il candidato si occuperà dello sviluppo di "
                  "servizi in Java e Spring Boot e della gestione delle basi di dati. Offriamo un contratto a tempo "
                  "indeterminato, la possibilità di lavorare da remoto e un ambiente giovane e dinamico. Sono richiesti "
                  "almeno cinque anni di esperienza nello sviluppo software e la conoscenza di Kubernetes. Il lavoro si "
                  "svolge in collaborazione con il team di prodotto e con gli altri sviluppatori dell'azienda. Inviare "
                  "il proprio curriculum tramite il nostro sito.",
       "polish": "Acme poszukuje programisty backend do naszego zespołu. Będziesz odpowiedzialny za rozwój usług w "
                 "Javie i Spring Boot oraz za utrzymanie systemów na Kubernetes. Oferujemy umowę o pracę, elastyczne "
                 "godziny pracy oraz możliwość pracy zdalnej. Wymagania: co najmniej pięć lat doświadczenia w "
                 "programowaniu, znajomość baz danych oraz umiejętność pracy w zespole. Mile widziana jest znajomość "
                 "Kafka i metodyk zwinnych. Jeśli jesteś zainteresowany, prześlij nam swoje CV przez nasz formularz, a "
                 "skontaktujemy się z wybranymi kandydatami.",
       "portuguese": "A Acme procura um desenvolvedor backend para a sua equipa. Você vai trabalhar com Java e Spring "
                     "Boot num ambiente remoto e será responsável pelos serviços da empresa. Oferecemos um salário "
                     "competitivo, horário flexível e formação contínua. Os candidatos devem ter pelo menos cinco anos "
                     "de experiência e conhecimentos de Kubernetes. Não é necessário saber Kafka, mas é uma vantagem."}
LINES = {"german": "Gute Deutschkenntnisse sind von Vorteil und wir freuen uns auf dich.",
         "spanish": "Ubicación: remoto. ¡Te esperamos!",
         "italian": "Sede di lavoro: con la possibilità di lavorare da remoto per il team.",
         "turkish": "Bu pozisyon için ofisimizde çalışacak bir arkadaş arıyoruz."}


def written():
    """evaluate.py ungraded <n> (0.126.1; 0.108.0 left these out): an ad written in a language the records lack stays
    in when no line asks for that language; the same ad with a line that asks for it is left out as "language", and
    so is an English ad that asks for one."""
    rows = [job("K1", "Backend Developer", "skipped", text=ADS["spanish"]),
            job("K2", "Backend Developer", "skipped", text=ADS["turkish"]),
            job("K3", "Backend Developer", "skipped", text=AD + " " + LINES["german"]),
            job("K4", "Backend Developer", "skipped", text=ADS["italian"]),
            job("P1", "Backend Developer", "skipped", text=ADS["german"] + " Sehr gute Deutschkenntnisse."),
            job("P2", "Backend Developer", "skipped", text=AD + " Fluent German is required.")]
    home = home_of([("Acme", row) for row in rows], extra="PLACES=Rome, Italy\n")
    write(home, "apply/fit-settings.json", {"work_languages": ["Java"]})
    write(home, "career-records/career.json", {"meta": {"name": "Jane Doe"}, "facts": [], "form_answers": {},
                                                "languages": ["English", "Italiano"]})
    before = tree(home)
    out = ok(home, "evaluate.py", "ungraded", "9").splitlines()
    assert out[1:3] == [LEFT + "2 (language 2)", "sample 4 of 4"] and sorted(out[3:]) == ["K1", "K2", "K3", "K4"], out
    assert tree(home) == before, "evaluate.py ungraded wrote"
    import collect_postings as cp
    asked = {name: cp.asked_languages(text) for name, text in dict(ADS, **LINES).items()}
    assert not any(asked.values()), asked


DATA = [[1, 2, 3, 3, 2, 1, 4, 1, 2, 0, 0, 0],  # Krippendorff's example (2011): 4 coders, 12 units, 0 for none
        [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, 0, 3],
        [0, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, 0],
        [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, 0]]


def alpha():
    """evaluate.py alpha: per method and model, the jobs graded twice or more and Krippendorff's ordinal alpha (the
    published example's 0.815, a coder a run, its values 1-5 the ranks skip to high); a run graded again counts its
    last line; all one grade is untested; unreadable lines are counted; no file is refused."""
    home = home_of([("Acme", job("H0", "Backend Developer"))])
    assert "not readable" in refused(home, "evaluate.py", "alpha")
    names = ("skip", "weak", "long-shot", "normal", "high")

    def line(job_id, grade, run, model="sonnet"):
        return json.dumps({"id": job_id, "grade": grade, "method": "fit check", "model": model, "date": DAY(0),
                           "run": run})
    lines = [line("J1", "high", 1)]  # graded again below: the last line counts
    lines += [line(f"J{unit + 1}", names[value - 1], run) for run, row in enumerate(DATA, 1)
              for unit, value in enumerate(row) if value]
    lines += [line(f"K{n}", grade, run, "haiku") for n, grade in enumerate(("high", "weak")) for run in (1, 2)]
    lines += [line(f"L{n}", "normal", run, "opus") for n in range(2) for run in (1, 2)]
    lines += ["{cut", json.dumps({"id": "J1", "grade": "great", "run": 9}), ""]
    write(home, "apply/regrades.jsonl", "\n".join(lines) + "\n")
    other = write(home, "other.jsonl", "\n".join(line(f"M{n}", names[(n + run) % 5], run)
                                                  for n in range(4) for run in (1, 2)) + "\n")
    before = tree(home)
    out = ok(home, "evaluate.py", "alpha").splitlines()
    assert out == ["fit check, haiku: 2 jobs, 4 gradings, alpha 1.000, reliable",
                   "fit check, opus: 2 jobs graded twice or more, untested (none, or all one grade)",
                   "fit check, sonnet: 11 jobs, 40 gradings, alpha 0.815, reliable",
                   "regrades.jsonl: 2 unreadable lines left out"], out
    out = ok(home, "evaluate.py", "alpha", other).splitlines()
    assert len(out) == 1 and out[0].startswith("fit check, sonnet: 4 jobs, 8 gradings, alpha "), out
    assert out[0].endswith("below 0.667: the fit check is fixed first"), out
    assert tree(home) == before, "evaluate.py alpha wrote"


def stamp():
    """track.py sync (0.106.0): a new grade is stored with the day, the plugin version and "fit check"; the same prep
    synced again keeps its first stamp; a job the fit check skipped by its grade is stamped too."""
    import jobstore
    import trackerlib
    home = home_of([("Acme", job("J1", "Backend Developer", "found", text=AD)),
                    ("Acme", job("J2", "Backend Developer", "found", text=AD))])
    journal = os.path.join(home, "journal.jsonl")

    def fit(i):
        return {"id": i, "title": "Backend Developer", "action": "apply", "open": "yes", "read": "full", "gaps": [],
                "must_haves": ["Java"], "requirements": [{"text": "Java", "place": "must", "level": "held"}],
                "platform": "Greenhouse", "apply_url": f"https://example.com/{i}", "answers": [], "needs": []}
    with open(journal, "w", encoding="utf-8") as fh:
        for line in ({"type": "started", "agentId": "f1", "label": "prep-fit:Acme"},
                     {"type": "result", "agentId": "f1", "result": {"jobs": [fit("J1"), fit("J2")]}}):
            fh.write(json.dumps(line) + "\n")
    ok(home, "track.py", "sync", journal)
    st = jobstore.open(oc.env_of(home))
    preps = {j["id"]: st.held_prep(j, True) or {} for j in st.jobs("all")}
    want = {"date": DAY(0), "version": trackerlib.plugin_version(), "by": "fit check"}
    assert want["version"] and all(p.get("grade") and p.get("graded") == want for p in preps.values()), preps

    st = jobstore.open(oc.env_of(home), write="eval_cases.py")  # J1 as if graded 5 days ago: synced again, kept
    st.ready()
    row = next(j for _, j in st.pairs("all") if j["id"] == "J1")
    full = st.full(row)
    full["prep"] = dict(full["prep"], graded=dict(want, date=DAY(5)))
    st.put(row, full)
    st.save(["J1"])
    ok(home, "track.py", "sync", journal)
    st = jobstore.open(oc.env_of(home))
    preps = {j["id"]: st.held_prep(j, True) or {} for j in st.jobs("all")}
    assert preps["J1"]["graded"] == dict(want, date=DAY(5)) and preps["J2"]["graded"] == want, preps


def kept():
    """fetch_jd.kept_text (0.106.0), the one rule every count asks: a postings file or an application folder's
    job-description.md whose text, its header left out, holds 300 characters or more; on the old layout the folder an
    overview.md names. offers.py build and evaluate.py count by it alike."""
    import fetch_jd
    import jsenv
    rows = [job(i, "Backend Developer", "found", text=t) for i, t in (("K1", AD), ("K2", "Java"), ("K3", ""), ("K4", ""))]
    home = home_of([("Acme", row) for row in rows])
    folder = os.path.join(home, "job-applications", "pending", "K3 Acme - Backend Developer")
    os.makedirs(folder)
    write(home, "job-applications/pending/K3 Acme - Backend Developer/overview.md", "# K3\n\n- **Job id:** K3\n")
    write(home, "job-applications/pending/K3 Acme - Backend Developer/job-description.md",
          "# Job description: Acme - Backend Developer\n\n- **Source:** https://example.com/k3\n\n" + AD + "\n")
    write(home, "apply/postings/K4.md", "# Job description: Acme - Backend Developer\n\n- **Source:** x\n" + " " * 400)
    env = jsenv.load(os.path.join(home, "job-search.env"))
    got = {i: os.path.basename(fetch_jd.kept_text(env, i)) for i in ("K1", "K2", "K3", "K4", "K5")}
    assert got == {"K1": "K1.md", "K2": "", "K3": "job-description.md", "K4": "", "K5": ""}, got
    assert "with a saved text: 2;" in ok(home, "offers.py", "build"), "offers.py build counted otherwise"
    out = ok(home, "evaluate.py", "ungraded").splitlines()
    assert out[0] == "ungraded 4, with a kept text 2, dropped by today's title rules 0", out


def stores():
    """hiring.py (0.110.0), the one reader of outcomes: a job archived with its step (records.py archive, the new
    layout), steps only in step folders, a withdrawal after a step (accepted) and before any (withdrawn: neither
    accepted, rejected nor no answer), a closed role; evaluate.py grades, track.py replies and feedback.py silent count
    them alike; ungraded <n> --steps-first takes the ungraded job with a step first."""
    rows = [sent("A1", "high", "2026-11-05"), sent("F1", "high", "2026-11-05"), sent("N1", "high", "2026-11-05"),
            sent("W1", "normal", "2026-11-05"), sent("W2", "normal", "2026-11-05"),
            sent("C1", "weak", "2026-11-05"), sent("R1", "weak", "2026-11-05"),
            job("U1", "Backend Developer", "submitted", text=AD), job("G1", "Backend Developer", "found", text=AD)]
    home = home_of([("Acme", row) for row in rows])
    for pid, name in (("A1", "Screening call"), ("W1", "Interview"), ("U1", "Online test")):
        ok(home, "track.py", "step", pid, "add", f"name={name}", f"date={DAY(50)}")
    for pid, kind, more in (("A1", "rejected", ()), ("W1", "withdrawn", ("why=ethics",)), ("W2", "withdrawn", ()),
                            ("C1", "closed", ()), ("R1", "rejected", ())):
        ok(home, "track.py", "outcome", pid, kind, DAY(40), *more)
    folder = "job-applications/approved/F1 Acme - Backend Developer"
    write(home, f"{folder}/overview.md", "# F1\n\n- **Job id:** F1\n")
    for step in ("01 2026-11-20 Technical interview", "02 Final interview", "notes"):
        os.makedirs(os.path.join(home, *folder.split("/"), step))
    archived = 0
    if oc.LAYOUT == "new":
        for pid in ("A1", "W1"):
            ok(home, "track.py", "todo", pid, "done", "all")
        out = ok(home, "records.py", "archive")
        archived = sum(f"apply/archive/{pid}" in out or pid in out for pid in ("A1", "W1"))
        assert archived == 2, out
    before = tree(home)
    out = ok(home, "evaluate.py", "grades").splitlines()
    assert out[:5] == [
        "grade | jobs | with text | sent | accepted | by a person | rejected | withdrawn | closed | no answer | waiting"
        " | rate", "high | 3 | 0 | 3 | 2 | 2 | 0 | 0 | 0 | 1 | 0 | 100%",
        "normal | 2 | 0 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 100%", "weak | 2 | 0 | 2 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0%",
        "no grade | 2 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 100%"], out
    assert out[5:7] == [f"hiring steps: accepted 4: archived {archived}, steps only in step folders 1 (2 folders), "
                        "withdrawn after a step 1",
                        "no grade with a hiring step: 1 (evaluate.py ungraded <n> --steps-first picks them first)"], out
    replies = [ln.split() for ln in ok(home, "track.py", "replies").splitlines()]
    assert replies[0] == ["grade", "sent", "invited", "rejected", "closed", "no", "reply", "declined"], replies
    assert replies[1:] == [["high", "3", "2", "0", "0", "1", "0"], ["normal", "2", "1", "0", "0", "0", "1"],
                           ["weak", "2", "0", "1", "1", "0", "0"], ["-", "1", "1", "0", "0", "0", "0"],
                           ["total", "8", "4", "1", "1", "1", "1"]], replies
    out = ok(home, "feedback.py", "silent").splitlines()
    assert len(out) == 2 and out[0].startswith("N1 | Acme | ") and out[1] == "silent past 14 days: 1", out
    for seed in ("1", "2", "3"):
        out = ok(home, "evaluate.py", "ungraded", "1", "--steps-first", "--seed", seed).splitlines()
        assert out[1:] == [LEFT + "0", "with a hiring step 1: in the sample 1, left out by a stop 0, with no kept text "
                           "0", "sample 1 of 2", "U1"], out
    assert tree(home) == before, "a read-only count wrote"
    for bad in (("ungraded", "--steps-first"), ("grades", "--steps-first"), ("sample", "2", "--steps-first")):
        refused(home, "evaluate.py", *bad)
    import hiring  # a stage no command writes (a hand edit): an answer of no known kind, never no answer
    assert [hiring.came({"status": "submitted"}, {"stage": stage}, DAY(0)).label
            for stage in ("interviewing", "approved", "pending")] == ["other", "accepted", "waiting"]


def stored(job_id, grade, gaps, reqs, title="Backend Developer", **more):
    """A made-up job sent 60 days ago (no answer by now, unless a step or an outcome is added) with a stored fit that
    names its gaps and requirements. A gap is (kind, closest): closest "none" makes a domain gap two kinds."""
    return job(job_id, title, "submitted", prep={
        "grade": grade, "requirements": [{"text": t, "place": p, "level": lv} for t, p, lv in reqs],
        "gaps": [{"kind": k, "what": k, "closest": c} for k, c in gaps]}, **more)


def bench():
    """fitbench.py run (0.111.0): the fits graded by replay or the stored grades, against what came of them
    (hiring.py: an archived job, a step only as a step folder, a withdrawal before any step); the outlier rules O1 to
    O5, each taking its job out of every outcome measure; the targets with their intervals; a fit from before the gap
    kinds left out of replay, in the stored scorer; regrades.jsonl's grade for a job no fit check graded; a fit
    settings copy changes the grades; the folds split the jobs by id; nothing written; a wrong call refused. Folds of
    the ids: A2 C1 Q1 0, A3 F1 E1 P1 1, A1 W1 S1 U1 2, R1 D1 G1 3, R2 H1 V1 4."""
    java, go = ("Java", "title", "hands_on"), ("Go", "must", "absent")
    stack, two = [("stack", "")], [java, go]
    old = stored("P1", "high", [], [java])
    del old["prep"]["gaps"]  # a fit from before 0.46.0: never replayed; the stored scorer reads its grade
    rows = [stored("A1", "high", [], [java, ("Kafka", "must", "hands_on")]),  # a call, then rejected; archived
            stored("A2", "normal", stack, two),  # a call
            stored("A3", "long-shot", [("stack", ""), ("domain", "logistics")], two + [("Rust", "must", "absent")]),
            stored("F1", "high", [], [java]),  # an interview only as a step folder
            stored("R1", "high", [], [java]),  # rejected 50 days after it was sent; archived
            stored("R2", "weak", [("stack", ""), ("domain", "none")], [("Java", "title", "adjacent"), go]),
            stored("H1", "high", stack, [java]),  # graded before a rule changed: normal today; no answer
            stored("D1", "normal", stack, two),  # no answer
            stored("C1", "normal", stack, two),  # closed: O1
            stored("Q1", "high", [], [java]),  # rejected the day after it was sent: O2
            stored("V1", "normal", stack, two),  # rejected for a visa: O3
            stored("E1", "high", [], [java], history=[{"date": DAY(50), "status": "submitted",
                                                       "posting_title": "Data Engineer"}]),  # another role: O4
            stored("W1", "normal", stack, two),  # withdrawn before any step
            stored("G1", "normal", stack, [("Go", "title", "absent"), java], title="Golang Engineer"),  # O5
            job("S1", "Backend Developer", "skipped", reason="fit-hard", date=DAY(3),
                history=[{"date": DAY(3), "status": "skipped", "note": "fit: a hard gap"}],
                prep={"action": "skip", "read": "full", "grade": "skip", "gaps": [{"kind": "domain", "hard": True}]}),
            old, job("U1", "Backend Developer", "submitted")]  # U1: no fit check; regrades.jsonl's normal
    home = home_of([("Acme", row) for row in rows])
    for pid, name in (("A1", "Screening call"), ("A2", "Screening call"), ("A3", "Screening call"),
                      ("G1", "Screening call"), ("U1", "Online test")):
        ok(home, "track.py", "step", pid, "add", f"name={name}", f"date={DAY(50)}")
    for pid, kind, when, more in (("A1", "rejected", 40, ()), ("R1", "rejected", 10, ()), ("R2", "rejected", 10, ()),
                                  ("C1", "closed", 30, ()), ("Q1", "rejected", 59, ()),
                                  ("V1", "rejected", 20, ("reason=We cannot sponsor a visa",)),
                                  ("W1", "withdrawn", 30, ())):
        ok(home, "track.py", "outcome", pid, kind, DAY(when), *more)
    folder = "job-applications/approved/F1 Acme - Backend Developer"
    write(home, f"{folder}/overview.md", "# F1\n\n- **Job id:** F1\n")
    os.makedirs(os.path.join(home, *folder.split("/"), "01 2026-11-20 Technical interview"))
    write(home, "apply/regrades.jsonl", json.dumps({"id": "U1", "grade": "normal", "run": 1}) + "\n{cut\n")
    if oc.LAYOUT == "new":
        for pid in ("A1", "R1"):
            ok(home, "track.py", "todo", pid, "done", "all")
        out = ok(home, "records.py", "archive")
        assert out.startswith("archive: 8 job(s) moved (A1, C1, Q1, R1, R2, S1, V1, W1)"), out
    before = tree(home)
    out = ok(home, "fitbench.py", "run", "--folds", "all").splitlines()
    rules = "outliers (rules fixed 18 Dec 2026): O1 closed {}, O2 auto-reject {}, O3 rejected not for fit {}, O4 " \
            "another role {}, O5 accepted though a clear mismatch {}"
    head = "grade | jobs | answered | accepted | no answer | rate (outliers out)"
    high = "target high: 2 accepted of 3 answered, 67% (95% 21-94%), 20% wanted: met beyond chance"
    assert out == [
        "fitbench replay, folds all: 14 jobs with a stored fit; answered 9 (accepted 5), withdrawn 1, closed 1, no "
        "answer 2, waiting 0", rules.format(1, 1, 1, 1, 0),
        "the stored grade again 12 of 14, alpha 0.901", "stored high: high 4, normal 1",
        "stored normal: normal 5, long-shot 1", "stored long-shot: long-shot 1", "stored weak: weak 1",
        "stored skip: skip 1", head,
        # C1, Q1, V1 out (O1-O3), E1 no row (O4): high A1 F1 (accepted) R1; normal A2 (accepted) H1 D1 (no answer)
        # W1 (withdrawn); long-shot A3 G1 (accepted); weak R2
        "high | 3 | 3 | 2 | 0 | 67%", "normal | 4 | 1 | 1 | 2 | 100%", "long-shot | 2 | 2 | 2 | 0 | 100%",
        "weak | 1 | 1 | 0 | 0 | 0%", "skip | 1 | 0 | 0 | 0 | -",
        "trend over the grades: z 0.53, p 0.3 (7); no answer as rejected: z 0.37, p 0.35 (9)",
        "guard: accepted below normal 2 of 5 (stored grades 1)",
        "AUC of the score, accepted against rejected: 0.60 (95% 0.12-1.00); no answer as rejected: 0.47 (95% "
        "0.07-0.88)",
        high, "target normal: 1 accepted of 1 answered, 100% (95% 21-100%), 10% wanted: met beyond chance",
        "target high/normal: 0.67 (95% 0.30-1.48), 1.5 wanted: missed",  # Katz: 0.67 times e to the -0.80, 0.80
        "target guard: accepted below normal 2 of 5, none wanted: missed",
        # (grade, depth): (4,2) (4,3) (4,0) (3,2) (2,2) (2,2) (1,0): 8 concordant, 3 discordant, ties 3 and 6
        "depth against the grade: tau-b 0.32, p 0.26 (7 answered)"], out
    out = ok(home, "fitbench.py", "run").splitlines()
    assert out[:2] == ["fitbench replay, folds 1-4: 11 jobs with a stored fit; answered 7 (accepted 4), withdrawn 1, "
                       "closed 0, no answer 2, waiting 0", rules.format(0, 0, 1, 1, 0)], out
    out = ok(home, "fitbench.py", "run", "--folds", "0").splitlines()
    assert out[:2] == ["fitbench replay, folds 0: 3 jobs with a stored fit; answered 2 (accepted 1), withdrawn 0, "
                       "closed 1, no answer 0, waiting 0", rules.format(1, 1, 0, 0, 0)] and \
        out[5:7] == [head, "normal | 1 | 1 | 1 | 0 | 100%"], out
    out = ok(home, "fitbench.py", "run", "--scorer", "stored", "--folds", "all").splitlines()
    assert out[:8] == [  # P1 (no gap kinds) and U1 (regrades.jsonl) too; no line of the stored grade again
        "fitbench stored, folds all: 16 jobs with a fit check's grade; answered 10 (accepted 6), withdrawn 1, closed "
        "1, no answer 3, waiting 0", rules.format(1, 1, 1, 1, 0), head,
        "high | 5 | 3 | 2 | 2 | 67%", "normal | 5 | 3 | 3 | 1 | 100%", "long-shot | 1 | 1 | 1 | 0 | 100%",
        "weak | 1 | 1 | 0 | 0 | 0%", "skip | 1 | 0 | 0 | 0 | -"], out
    assert "guard: accepted below normal 1 of 6 (stored grades 1)" in out and \
        "target normal: 3 accepted of 3 answered, 100% (95% 44-100%), 10% wanted: met beyond chance" in out and \
        out[-1] == "regrades.jsonl: 1 unreadable lines left out", out
    copy = write(home, "fit-copy.json", {"work_languages": ["Java"]})  # G1, a Go role though accepted: O5
    out = ok(home, "fitbench.py", "run", "--folds", "all", "--settings", copy).splitlines()
    assert out[1] == rules.format(1, 1, 1, 1, 1) and "guard: accepted below normal 1 of 4 (stored grades 1)" in out \
        and out[-4:] == [high.replace("high:", "high (O5 off):"),
                         "target normal (O5 off): 1 accepted of 1 answered, 100% (95% 21-100%), 10% wanted: met "
                         "beyond chance", "target high/normal (O5 off): 0.67 (95% 0.30-1.48), 1.5 wanted: missed",
                         "target guard (O5 off): accepted below normal 2 of 5, none wanted: missed"], out
    write(home, "fit-copy.json", {"soft": ["missing_must_have", "pay_below", "seniority", "domain", "scope",
                                           "relocation"]})  # a stack gap made hard: a skip
    out = ok(home, "fitbench.py", "run", "--folds", "all", "--settings", copy).splitlines()
    assert out[2:4] == ["the stored grade again 5 of 14, alpha 0.370", "stored high: high 4, skip 1"] and \
        "guard: accepted below normal 3 of 5 (stored grades 1)" in out, out
    os.remove(copy)
    assert tree(home) == before, "fitbench.py wrote"
    for bad in (("run", "--folds", "5"), ("run", "--folds", "3-1"), ("run", "--scorer", "model"),
                ("run", "--settings", os.path.join(home, "none.json")), ("walk",), ("run", "x"), ("run", "--folds")):
        refused(home, "fitbench.py", *bad)
    import collections
    import contextlib
    import io
    import fitbench  # a row the bench cannot read is counted by its kind (a stage, an error's type), never shown
    with contextlib.redirect_stdout(io.StringIO()) as got:
        fitbench.report("replay", "all", [], collections.Counter({"unknown stage": 1, "TypeError": 2}), 0)
    assert got.getvalue().splitlines()[-1] == "rows of another shape: 3 (TypeError 2, unknown stage 1)", got.getvalue()
    real = fitbench.replay  # a fault on every row: each counted, the run ends 0 with its lines
    fitbench.replay = lambda prep, settings: (_ for _ in ()).throw(TypeError("made-up"))
    try:
        with contextlib.redirect_stdout(io.StringIO()) as got:
            fitbench.run(oc.env_of(home), "replay", None, "all", DAY(0))
    finally:
        fitbench.replay = real
    assert got.getvalue().splitlines()[1:] == [rules.format(0, 0, 0, 1, 0),
                                               "rows of another shape: 14 (TypeError 14)"], got.getvalue()


PARSE_AD = ("Acme builds planning software for hospitals in nine countries and employs four hundred people across "
            "Europe.\n\nRequirements:\n- 5+ years of experience with Java and Spring Boot\n- Solid knowledge of "
            "PostgreSQL and Kafka\n- Fluent English, German is a plus\n\nNice to have:\n- Experience with Kubernetes"
            "\n\nWhat we offer:\n- Thirty days of holiday and a yearly learning budget for every engineer on the "
            "team, and team spirit.\n")


def parsing():
    """fitparse.py show (0.112.0): an ad's requirement rows, the title's first, each with its place, years asked and
    the lexicon's terms; a trailing plus clause its own nice row; the offer left out. fitbench.py parse: the stored
    rows found in the parsed ones (a row holding 60% of a stored row's words), the place and years the same, the
    stored rows naming no known term; a job with no kept text counted apart; nothing written; a wrong call refused.
    Folds: P1 1, P2 0, P3 3, P4 4."""
    def rows_of(*rows):
        return [{"text": t, "place": place, "level": "hands_on", **({"years_asked": y} if y else {})}
                for t, place, y in rows]
    p1 = rows_of(("5+ years of Java and Spring Boot", "must_years", 5), ("PostgreSQL", "must", 0),
                 ("Kubernetes", "must", 0), ("German", "nice", 0), ("Three years of Rust", "must_years", 3),
                 ("Team spirit", "nice", 0))  # found 4: Kubernetes a plus in the ad; Rust and team spirit not asked
    p4 = rows_of(("3 years of Python", "must_years", 2))  # found, its years not the ad's
    ad4 = ("Initech makes the invoicing suite that accountants open first thing every morning, and it is hiring "
           "for its platform team in Rome, where the whole team sits together three days a week.\n\nRequirements:"
           "\n- 3 years of Python\n- Docker\n\nWhat we offer:\n- A transport pass, flexible hours and two "
           "volunteering days a year.\n")
    rows = [job("P1", "Senior Backend Engineer (Java)", "submitted", text=PARSE_AD, prep={"requirements": p1}),
            job("P2", "Backend Developer", "submitted", prep={"requirements": p4}),  # no kept text
            job("P3", "Backend Developer", "submitted", text=PARSE_AD, prep={"requirements": []}),  # no stored rows
            job("P4", "Python Developer", "submitted", text=ad4, prep={"requirements": p4})]
    home = home_of([("Acme", row) for row in rows])
    out = ok(home, "fitparse.py", "show", os.path.join(home, "apply", "postings", "P1.md"), "--title",
             "Senior Backend Engineer (Java)").splitlines()
    assert out == ["title | 0 | backend, java | Senior Backend Engineer (Java)",  # 0.119.0: backend a broad term
                   "must_years | 5 | java, spring boot | 5+ years of experience with Java and Spring Boot",
                   "must | 0 | postgresql, kafka | Solid knowledge of PostgreSQL and Kafka",
                   "must | 0 | language english | Fluent English", "nice | 0 |  | German is a plus",
                   "nice | 0 | kubernetes | Experience with Kubernetes"], out
    before = tree(home)
    out = ok(home, "fitbench.py", "parse", "--folds", "all").splitlines()
    assert out == ["fitparse against the stored rows, folds all: 2 jobs with stored rows and a kept text (no text 1); "
                   "rows stored 7, parsed 7",
                   "found 5 of 7 (71%) stored rows; parsed rows that find one 5 of 7 (71%); jobs with every row found "
                   "1 of 2 (50%)",
                   "place the same, of the rows found: must_years 2 of 2 (100%); must 1 of 2 (50%); nice 1 of 1 (100%)",
                   "years the same, of the must_years rows found: 1 of 2 (50%)",
                   "stored rows naming no term or domain of the lexicon: 2 of 7 (29%)"], out  # German, team spirit
    assert ok(home, "fitbench.py", "parse").splitlines()[0].startswith(
        "fitparse against the stored rows, folds 1-4: 2 jobs with stored rows and a kept text (no text 0)"), \
        "fold 0 (P2) was not left out"
    assert ok(home, "fitbench.py", "parse", "--folds", "0").splitlines() == [
        "fitparse against the stored rows, folds 0: 0 jobs with stored rows and a kept text (no text 1); rows stored "
        "0, parsed 0"]
    assert tree(home) == before, "a read-only command wrote"
    for bad in (("parse", "--scorer", "stored"), ("parse", "--settings", os.path.join(home, "apply", "targets.json")),
                ("parse", "x"), ("parse", "--folds", "7")):
        refused(home, "fitbench.py", *bad)
    for bad in (("show",), ("show", os.path.join(home, "none.md")), ("show", "--title"), ("read", "x")):
        refused(home, "fitparse.py", *bad)
    import fitparse  # a heading's text after its colon, cut as written: three sharp s read as six letters
    line = "Anforderungen: Gro\u00dfes Interesse, Spa\u00df und Flei\u00df"
    assert fitparse.items(line + "\n") == [("must", line.split(": ", 1)[1])], fitparse.items(line)


JANE = {"schema": 2, "meta": {"name": "Jane Doe"}, "facts": [], "form_answers": {"years_kafka": "4 years"},
        "languages": ["English"],
        "skills": [{"key": "Java", "level": "expert", "last_used": 2026},
                   {"key": "PostgreSQL", "level": "advanced", "last_used": 2026}],
        "experience": [{"employer": "Acme", "role": "Backend Developer", "bullets": [
            {"id": "b1", "text": "Built payment services in Java and Spring Boot", "skills": ["Java", "Spring Boot"],
             "domain": ["payments"], "years": [2019, 2020, 2021]},
            {"id": "b2", "text": "Ran Kafka streams for card settlement", "skills": ["Kafka"], "domain": ["banking"],
             "years": [2022, 2023]}]}]}


def scoring():
    """fitscore.py show (0.113.0): the parsed rows judged against a made-up record (Java 3 years, Spring Boot,
    PostgreSQL with no dated bullet, Kafka 4 years by its years_kafka answer, payments): each row's level and years
    (unknown for PostgreSQL: no seniority gap), the gaps, the grade. fitbench.py run --scorer
    fitscore: every job with a kept text, graded or not, through prefilter.py first (a place and a title stop, an
    accepted job among them), then parsed and judged; the filter's line. fitbench.py filter (0.114.0): every
    recorded job, sent or not, with or without a kept text, per outcome group, stopped without and with the title
    stop; nothing written."""
    about = ("Initech makes the invoicing suite that accountants open first thing every morning, and it is hiring "
             "for its platform team in Rome, where the whole team sits together three days a week. The team ships "
             "small changes every day, reviews each other's code and owns what it runs.\n\nRequirements:")
    ad2 = about + "\n- 2 years of PostgreSQL\n- Java\n\nWhat we offer:\n- A transport pass and flexible hours.\n"
    ad3 = about + "\n- 4 years of Go\n- Rust\n- Experience with Terraform\n"
    gaps = {"action": "apply", "read": "full", "requirements": [], "gaps": [], "grade": "normal"}
    rows = [job("P1", "Senior Backend Engineer (Java)", "submitted", text=PARSE_AD, prep=dict(gaps), date=DAY(80)),
            job("P2", "Backend Developer", "submitted", text=ad2, prep=dict(gaps, grade="high")),
            job("P3", "Backend Developer", "submitted", text=ad3),
            job("P4", "Backend Developer", "submitted", text=ad2, location="Toronto, Canada"),
            job("P5", "Sales Engineer", "submitted", text=ad2, date=DAY(20)),
            job("P6", "Backend Developer", "submitted"),  # no kept text
            job("P7", "Backend Developer", "pending")]  # never sent, no kept text
    home = home_of([("Acme", row) for row in rows], extra="PLACES=Rome, Italy\n",
                   rules={"no": searchterms.pattern("sales")})
    write(home, "career-records/career.json", JANE)
    for pid in ("P1", "P5"):
        ok(home, "track.py", "step", pid, "add", "name=Screening call", f"date={DAY(50)}")
    ok(home, "track.py", "outcome", "P2", "rejected", DAY(10))
    before = tree(home)
    out = ok(home, "fitscore.py", "show", os.path.join(home, "apply", "postings", "P1.md"), "--title",
             "Senior Backend Engineer (Java)").splitlines()
    assert out == ["title | 0 | hands_on, 3 years held | Senior Backend Engineer (Java)",
                   "must_years | 5 | hands_on, 3 years held | 5+ years of experience with Java and Spring Boot",
                   "must | 0 | hands_on, 4 years held | Solid knowledge of PostgreSQL and Kafka",
                   "must | 0 | hands_on, 5 years held | Fluent English",
                   "nice | 0 | absent, 0 years held | Experience with Kubernetes",
                   "grade: normal (gaps: seniority)"], out
    out = ok(home, "fitscore.py", "show", os.path.join(home, "apply", "postings", "P2.md")).splitlines()
    assert out == ["must_years | 2 | hands_on, years held unknown | 2 years of PostgreSQL",
                   "must | 0 | hands_on, 3 years held | Java", "grade: high (gaps: none)"], out
    out = ok(home, "fitbench.py", "run", "--scorer", "fitscore", "--folds", "all").splitlines()
    assert out[0] == ("fitbench fitscore, folds all: 5 jobs with a kept ad text; answered 3 (accepted 2), withdrawn "
                      "0, closed 0, no answer 2, waiting 0"), out
    assert out[2:9] == ["the stored grade again 2 of 2, alpha 1.000", "stored high: high 1", "stored normal: normal 1",
                        "grade | jobs | answered | accepted | no answer | rate (outliers out)",
                        "high | 1 | 1 | 0 | 0 | 0%", "normal | 2 | 1 | 1 | 1 | 100%",
                        "skip | 2 | 1 | 1 | 1 | 100%"], out
    assert out[10] == "guard: accepted below normal 1 of 2 (stored grades 0, ungraded 1)", out
    at = out.index(next(x for x in out if x.startswith("AUC of the score")))  # 0.119.0: the filter's share apart
    assert out[at + 1:at + 4] == ["fitscore alone (jobs the filter passed): AUC 0.00 (95% 0.00-0.00), accepted 1, "
                                  "rejected 1",
                                  "filter stops graded skip: accepted 1, rejected 0",
                                  "fitscore spread: 3 scores, 3 distinct; 100: 1, 80-99: 1, 65-79: 0, 50-64: 0, "
                                  "under 50: 1; accepted x rejected pairs tied 0 of 1 (0%)"], out  # 0.124.0
    assert out[-2] == ("filter (prefilter.py): stopped 2 of 5 (place 1, title 1); accepted passed 1 of 2 (50%, 95% "
                       "9-91%); not accepted stopped 1 of 3"), out
    assert out[-1] == "gate: accepted in skip 0 of 1, jobs skipped 0 of 3", out  # 0.119.0: the jobs parsed
    out = ok(home, "fitbench.py", "filter").splitlines()  # 0.114.0: every recorded job, the title stop measured
    assert out == ["fitbench filter, folds all: 7 recorded jobs, 5 with a kept ad text",
                   "found date from: row 2, sent 4, none 1",  # 0.118.0: P1 and P5 dated, the rest by sent or none
                   "group | jobs | stopped without the title stop | stopped with it | the title stop's own",
                   "accepted | 2 | 0 | 1 | 1", "rejected | 1 | 0 | 0 | 0", "no answer | 3 | 1 | 1 | 0",
                   "not sent | 1 | 0 | 0 | 0", "stops without the title stop: 1 (place 1)",
                   "stops with it: 2 (place 1, title 1)",
                   "title stop on accepted: 1 of 2 stopped, none wanted: missed",
                   "accepted stops without the title stop: 0; with it: 1 (title 1)",
                   "accepted place unclear by: none", "accepted employer stop by: none",
                   "employer check dated after the job was sent: 0"], out
    out = ok(home, "fitbench.py", "filter", "--split", DAY(50)).splitlines()[-2:]  # found dates P1 80, P5 20 days ago
    assert out == [f"accepted found before {DAY(50)}: 1; stopped without the title stop 0, with it 0",
                   f"accepted found on or after {DAY(50)}: 1; stopped without the title stop 0, with it 1 "
                   "(title 1)"], out
    assert ok(home, "fitbench.py", "filter", "--folds", "0").splitlines()[0].startswith("fitbench filter, folds 0: ")
    for bad in (("filter", "--scorer", "fitscore"), ("filter", "x"), ("filter", "--folds", "9"),
                ("filter", "--split", "17 Nov"), ("run", "--split", DAY(50)), ("filter", "--split")):
        refused(home, "fitbench.py", *bad)
    assert tree(home) == before, "fitscore or fitbench wrote"
    for bad in (("show",), ("show", "a", "b"), ("score", "x"), ("show", "x", "--title")):
        refused(home, "fitscore.py", *bad)



def levels():
    """fitbench.py levels (0.124.0): each stored requirement row with a level found in the parsed rows (the title's by
    place) and judged by fitscore against a made-up record (JANE: Java, Spring Boot, PostgreSQL, Kafka, English):
    the table stored x fitscore level, a row naming nothing as none; the same with kappa; the rows the fit check
    holds and fitscore calls absent, by term; adjacent by a family alone (RabbitMQ by Kafka) where the fit check says
    absent; a job with no kept text counted apart, a stored fit with no levels left out; nothing written."""
    about = ("Initech makes the invoicing suite that accountants open first thing every morning, and it is hiring "
             "for its platform team in Rome, where the whole team sits together three days a week. The team ships "
             "small changes every day, reviews each other's code and owns what it runs.\n\nRequirements:")
    ad4 = about + "\n- RabbitMQ\n- Docker\n\nWhat we offer:\n- A transport pass and flexible hours.\n"

    def rows_of(*rows):
        return [{"text": t, "place": place, "level": level} for t, place, level in rows]
    p1 = rows_of(("Senior Backend Engineer (Java)", "title", "hands_on"),
                 ("5+ years of Java and Spring Boot", "must_years", "hands_on"), ("PostgreSQL", "must", "absent"),
                 ("Kubernetes", "nice", "adjacent"), ("German", "nice", "absent"), ("Team spirit", "nice", "hands_on"))
    p4 = rows_of(("RabbitMQ", "must", "absent"), ("Docker", "must", "absent"), ("Clean code", "must", "hands_on"))
    rows = [job("P1", "Senior Backend Engineer (Java)", "submitted", text=PARSE_AD, prep={"requirements": p1}),
            job("P2", "Backend Developer", "submitted", text=ad4, prep={"requirements": [{"text": "Docker",
                                                                                          "place": "must"}]}),
            job("P3", "Backend Developer", "submitted", prep={"requirements": p4}),  # no kept text
            job("P4", "Backend Developer", "submitted", text=ad4, prep={"requirements": p4})]
    home = home_of([("Acme", row) for row in rows])
    write(home, "career-records/career.json", JANE)
    before = tree(home)
    out = ok(home, "fitbench.py", "levels", "--folds", "all").splitlines()
    assert out == ["fitscore levels against the stored rows, folds all: 2 jobs with stored levels and a kept text (no "
                   "text 1); rows stored 9, found 7, judged 6",
                   "stored | hands_on | adjacent | absent | none", "hands_on | 2 | 0 | 0 | 0",
                   "adjacent | 0 | 0 | 1 | 0", "absent | 1 | 1 | 1 | 1", "the same 3 of 6 (50%), kappa 0.22",
                   "held by the fit check, absent by fitscore, by term: kubernetes 1",
                   "adjacent by a family alone, absent by the fit check: 1",
                   "held by the fit check, naming no term or domain of the lexicon: 0"], out
    assert ok(home, "fitbench.py", "levels", "--folds", "0").splitlines()[0].startswith(
        "fitscore levels against the stored rows, folds 0: ")
    assert tree(home) == before, "fitbench.py levels wrote"
    for bad in (("levels", "--scorer", "fitscore"), ("levels", "x"), ("levels", "--folds", "9"),
                ("levels", "--settings", os.path.join(home, "apply", "targets.json"))):
        refused(home, "fitbench.py", *bad)
    import fitbench  # the spread line: bands, distinct scores, tied pairs; kappa untested on one value alone
    assert fitbench.spread([100, 100, 70], [100], [100, 70]) == (
        "fitscore spread: 3 scores, 2 distinct; 100: 2, 80-99: 0, 65-79: 1, 50-64: 0, under 50: 0; accepted x "
        "rejected pairs tied 1 of 2 (50%)")
    assert fitbench.spread([], [], []).endswith("pairs tied 0 of 0")
    assert fitbench.kappa([("a", "a"), ("a", "a")]) is None and fitbench.kappa([]) is None
    assert fitbench.kappa([("a", "a"), ("b", "b")]) == 1.0

# --- 0.119.0: a made-up bench in four languages: fitparse's rows, fitscore's order, the gate --------------------------
JANE4 = {"schema": 2, "meta": {"name": "Jane Doe"}, "facts": [],
         "form_answers": {"years_of_experience": "9", "years_kafka": "4 years"},
         "languages": ["English", "Italian", "Turkish", "German"],
         "skills": [{"key": k, "level": "advanced", "last_used": 2026}
                    for k in ("Java", "Spring Boot", "PostgreSQL", "Docker", "Git", "JUnit", "Maven", "AWS")],
         "experience": [{"employer": "Acme", "role": "Backend Developer", "bullets": [
             {"id": "b1", "text": "Built payment REST APIs in Java and Spring Boot on PostgreSQL",
              "skills": ["Java", "Spring Boot", "PostgreSQL"], "domain": ["payments"], "years": [2017, 2021]},
             {"id": "b2", "text": "Ran Kafka streams for card settlement", "skills": ["Kafka"], "domain": ["banking"],
              "years": [2022, 2025]},
             {"id": "b3", "text": "Moved the services to Docker on AWS", "skills": ["Docker", "AWS"],
              "years": [2023, 2025]}]}]}
# (id, title, outcome, ad, stored rows (text, place, years asked)): accepted A1-A5 and U1, rejected R1-R6.
BENCH4 = [
    ("A1", "Senior Java Engineer", "accepted",
     "Globex runs the payment network behind thousands of small shops, and its backend team builds the services "
     "that settle card payments every night.\n\nWhat you'll do:\n- Build and run Spring Boot services that settle "
     "card payments\n- Own the reliability of our Kafka pipelines\n\nWhat you'll need:\n- 5+ years of professional "
     "experience with Java 17\n- Solid knowledge of relational databases such as PostgreSQL\n- Experience designing "
     "REST APIs\n- Fluent English\n\nBonus points if you have:\n- Kubernetes or Terraform in production\n- "
     "Experience in the payments industry\n\nBenefits:\n- Thirty days of holiday and a yearly learning budget\n",
     [("5+ years of professional experience with Java", "must_years", 5),
      ("Solid knowledge of relational databases such as PostgreSQL", "must", 0),
      ("Experience designing REST APIs", "must", 0), ("Fluent English", "must", 0),
      ("Kubernetes or Terraform in production", "nice", 0), ("Experience in the payments industry", "nice", 0)]),
    ("A2", "Backend Developer", "accepted",
     "Initech makes the invoicing suite that accountants open first thing every morning, and it is hiring a backend "
     "developer for its platform team in Rome, where the team sits together three days a week.\n\nWe are looking "
     "for someone with at least four years of experience in Java and Spring Boot. You know your way around Docker "
     "and you have used Kafka or another message broker. Experience with AWS is a plus. A degree in computer "
     "science or a related field is welcome but not required. Strong communication skills in English are "
     "essential.\n\nWe offer a transport pass, flexible hours and two volunteering days a year.\n",
     [("At least four years of experience in Java and Spring Boot", "must_years", 4), ("Docker", "must", 0),
      ("Kafka or another message broker", "must", 0), ("Experience with AWS", "nice", 0),
      ("A degree in computer science or a related field", "nice", 0),
      ("Strong communication skills in English", "must", 0)]),
    ("A3", "Sviluppatore Java Senior", "accepted",
     "Acme sviluppa software gestionale per banche e assicurazioni e cerca uno sviluppatore Java per il team di "
     "Roma, che lavora in presenza tre giorni a settimana.\n\nDi cosa ti occuperai:\n- Progettare e sviluppare "
     "microservizi in Spring Boot\n- Collaborare con il team di prodotto\n\nRequisiti:\n- Esperienza almeno "
     "triennale nello sviluppo Java\n- Ottima conoscenza di Spring Boot e dell'architettura a microservizi\n- "
     "Conoscenza di database relazionali (PostgreSQL o Oracle)\n- Buona conoscenza della lingua inglese\n\n"
     "Costituisce titolo preferenziale:\n- Esperienza con Apache Kafka\n- Conoscenza di Kubernetes\n\nCosa "
     "offriamo:\n- Contratto a tempo indeterminato e buoni pasto\n",
     [("Esperienza almeno triennale nello sviluppo Java", "must_years", 3),
      ("Ottima conoscenza di Spring Boot e dell'architettura a microservizi", "must", 0),
      ("Conoscenza di database relazionali (PostgreSQL o Oracle)", "must", 0),
      ("Buona conoscenza della lingua inglese", "must", 0), ("Esperienza con Apache Kafka", "nice", 0),
      ("Conoscenza di Kubernetes", "nice", 0)]),
    ("A4", "Kıdemli Java Geliştirici", "accepted",
     "Hooli, bankacılık sektörüne ödeme çözümleri geliştiren bir teknoloji şirketidir. Roma ofisimizdeki ekibimize "
     "katılacak kıdemli bir Java geliştirici arıyoruz.\n\nAranan Nitelikler:\n• Java ve Spring Boot ile en az 5 "
     "yıllık deneyim\n• Mikroservis mimarisi konusunda deneyimli\n• PostgreSQL veya Oracle veritabanlarında bilgi "
     "sahibi\n• Kafka, RabbitMQ gibi mesajlaşma sistemlerinde tecrübeli\n• İyi derecede İngilizce bilen\n\n"
     "Tercih Sebebi:\n• Docker ve Kubernetes deneyimi\n• Bankacılık veya ödeme sistemleri tecrübesi\n\nYan Haklar:"
     "\n• Özel sağlık sigortası ve yemek kartı\n",
     [("Java ve Spring Boot ile en az 5 yıllık deneyim", "must_years", 5),
      ("Mikroservis mimarisi konusunda deneyimli", "must", 0),
      ("PostgreSQL veya Oracle veritabanlarında bilgi sahibi", "must", 0),
      ("Kafka, RabbitMQ gibi mesajlaşma sistemlerinde tecrübeli", "must", 0),
      ("İyi derecede İngilizce bilen", "must", 0), ("Docker ve Kubernetes deneyimi", "nice", 0),
      ("Bankacılık veya ödeme sistemleri tecrübesi", "nice", 0)]),
    ("A5", "Senior Backend Entwickler (Java)", "accepted",
     "Umbrella liefert Wetterdaten an Landwirte und Versicherer. Für unser Backend-Team in Rom suchen wir "
     "Verstärkung, die mit uns die Datenplattform weiterentwickelt.\n\nDeine Aufgaben:\n- Du entwickelst "
     "Microservices mit Java und Spring Boot\n- Du betreibst unsere Dienste in der Cloud\n\nDas bringst du mit:\n"
     "- Mindestens 5-jährige Berufserfahrung in der Java-Entwicklung\n- Sehr gute Kenntnisse in Spring Boot und "
     "REST-Schnittstellen\n- Erfahrung mit relationalen Datenbanken wie PostgreSQL\n- Fließende "
     "Englischkenntnisse; Deutsch von Vorteil\n\nWünschenswert:\n- Kenntnisse in Kubernetes und Terraform\n- "
     "Erfahrung mit AWS\n\nWir bieten:\n- 30 Tage Urlaub und ein Jobticket\n",
     [("Mindestens 5-jährige Berufserfahrung in der Java-Entwicklung", "must_years", 5),
      ("Sehr gute Kenntnisse in Spring Boot und REST-Schnittstellen", "must", 0),
      ("Erfahrung mit relationalen Datenbanken wie PostgreSQL", "must", 0),
      ("Fließende Englischkenntnisse", "must", 0), ("Deutsch von Vorteil", "nice", 0),
      ("Kenntnisse in Kubernetes und Terraform", "nice", 0), ("Erfahrung mit AWS", "nice", 0)]),
    ("U1", "Software Engineer", "accepted",
     "Acme builds planning software for hospitals in nine countries and employs four hundred people, most of them "
     "in small teams that own one product each.\n\nWho you are:\n- You hold a degree in a technical field\n- You "
     "take ownership and like to learn\n- You write clearly and kindly\n\nBenefits:\n- A pension plan and thirty "
     "days of holiday\n",
     [("A degree in a technical field", "must", 0), ("Ownership and a wish to learn", "must", 0),
      ("Clear and kind writing", "must", 0)]),
    ("R1", "Senior Go Engineer", "rejected",
     "Vandelay builds the software import and export firms use to plan their freight, and it is growing the "
     "platform team in Rome.\n\nRequirements:\n- 6+ years of backend development, 3+ of them in Go\n- Deep knowledge "
     "of PostgreSQL and Redis\n- Experience running gRPC services on Kubernetes\n- Fluent English\n\nNice to have:"
     "\n- Rust or C++\n- Open source contributions\n\nWhat we offer:\n- A yearly learning budget and private health "
     "cover\n",
     [("6+ years of backend development, 3+ of them in Go", "must_years", 6),
      ("Deep knowledge of PostgreSQL and Redis", "must", 0),
      ("Experience running gRPC services on Kubernetes", "must", 0), ("Fluent English", "must", 0),
      ("Rust or C++", "nice", 0), ("Open source contributions", "nice", 0)]),
    ("R2", "Frontend Engineer (React)", "rejected",
     "Pied Piper makes compression tools that video teams use every day, and its web team in Rome builds the "
     "editor people open in their browsers.\n\nAbout you:\n- 4+ years building web apps with React and TypeScript"
     "\n- Strong CSS and accessibility skills\n- Experience with Next.js and GraphQL\n- Fluent English\n\nNice to "
     "have:\n- Figma\n- Experience with design systems\n\nPerks:\n- A home office allowance\n",
     [("4+ years building web apps with React and TypeScript", "must_years", 4),
      ("Strong CSS and accessibility skills", "must", 0), ("Experience with Next.js and GraphQL", "must", 0),
      ("Fluent English", "must", 0), ("Figma", "nice", 0), ("Experience with design systems", "nice", 0)]),
    ("R3", "Data Scientist", "rejected",
     "Soylent analizza i dati di vendita della grande distribuzione e cerca una persona per il team di analisi "
     "di Roma, che lavora a stretto contatto con il marketing.\n\nRequisiti richiesti:\n- Laurea in Statistica, "
     "Matematica o Informatica\n- Almeno 3 anni di esperienza con Python e pandas\n- Ottima conoscenza di machine "
     "learning e scikit-learn\n- Esperienza con SQL\n\nGraditi:\n- Conoscenza di Spark\n- Esperienza con Tableau "
     "o Power BI\n\nOffriamo:\n- Buoni pasto e smart working\n",
     [("Laurea in Statistica, Matematica o Informatica", "must", 0),
      ("Almeno 3 anni di esperienza con Python e pandas", "must_years", 3),
      ("Ottima conoscenza di machine learning e scikit-learn", "must", 0), ("Esperienza con SQL", "must", 0),
      ("Conoscenza di Spark", "nice", 0), ("Esperienza con Tableau o Power BI", "nice", 0)]),
    ("R4", "Mobil Uygulama Geliştirici (iOS)", "rejected",
     "Globex, perakende sektörü için mobil uygulamalar geliştiriyor ve Roma ofisindeki mobil ekibine yeni bir "
     "geliştirici arıyor.\n\nAranan Özellikler:\n• Swift ile en az 4 yıllık iOS geliştirme deneyimi\n• SwiftUI ve "
     "UIKit konusunda bilgi sahibi\n• REST servisleri ile çalışmış\n• Git kullanımına hakim\n\nTercih Sebebi:\n• "
     "Kotlin Multiplatform deneyimi\n\nSunduklarımız:\n• Esnek çalışma saatleri\n",
     [("Swift ile en az 4 yıllık iOS geliştirme deneyimi", "must_years", 4),
      ("SwiftUI ve UIKit konusunda bilgi sahibi", "must", 0), ("REST servisleri ile çalışmış", "must", 0),
      ("Git kullanımına hakim", "must", 0), ("Kotlin Multiplatform deneyimi", "nice", 0)]),
    ("R5", "Embedded Software Engineer (C/C++)", "rejected",
     "Massive Dynamic entwickelt Steuergeräte für die Fahrzeugindustrie und sucht für das Team in Rom "
     "Unterstützung bei der Firmware.\n\nDein Profil:\n- Abgeschlossenes Studium der Elektrotechnik oder "
     "Informatik\n- Mindestens 3 Jahre Erfahrung in der Softwareentwicklung mit C und C++\n- Kenntnisse in RTOS "
     "und Mikrocontrollern\n- Sehr gute Deutsch- und Englischkenntnisse\n\nVon Vorteil:\n- Erfahrung mit "
     "AUTOSAR\n\nWir bieten:\n- Gleitzeit und ein Jobrad\n",
     [("Abgeschlossenes Studium der Elektrotechnik oder Informatik", "must", 0),
      ("Mindestens 3 Jahre Erfahrung in der Softwareentwicklung mit C und C++", "must_years", 3),
      ("Kenntnisse in RTOS und Mikrocontrollern", "must", 0),
      ("Sehr gute Deutsch- und Englischkenntnisse", "must", 0), ("Erfahrung mit AUTOSAR", "nice", 0)]),
    ("R6", "Sviluppatore .NET", "rejected",
     "Wayne Software realizza gestionali per la pubblica amministrazione e cerca uno sviluppatore per la sede di "
     "Roma, dove il team lavora su progetti di lunga durata.\n\nIl candidato ideale possiede:\n- Almeno 5 anni di "
     "esperienza nello sviluppo con C# e .NET Core\n- Conoscenza di SQL Server e Entity Framework\n- Esperienza "
     "con Angular\n- Conoscenza della lingua inglese\n\nRappresentano un plus:\n- Certificazioni Microsoft Azure"
     "\n\nCosa offriamo:\n- Buoni pasto e assicurazione sanitaria\n",
     [("Almeno 5 anni di esperienza nello sviluppo con C# e .NET Core", "must_years", 5),
      ("Conoscenza di SQL Server e Entity Framework", "must", 0), ("Esperienza con Angular", "must", 0),
      ("Conoscenza della lingua inglese", "must", 0), ("Certificazioni Microsoft Azure", "nice", 0)]),
]


def bench4(home=None, ungraded=False, extra=()):
    """The made-up bench's home: Jane Doe's record (JANE4), the twelve ads with their stored rows and outcomes, sent
    60 days ago; ungraded: the ads as found jobs with no fit result (evaluate.py ungraded's pool); extra: (id, title,
    ad) found jobs."""
    rows = [job(job_id, title, "found", text=ad) for job_id, title, ad in extra]
    for job_id, title, _, ad, stored in BENCH4:
        reqs = [{"text": t, "place": place, "level": "hands_on", **({"years_asked": y} if y else {})}
                for t, place, y in stored]
        rows.append(job(job_id, title, "found", text=ad) if ungraded else
                    job(job_id, title, "submitted", text=ad, prep={"requirements": reqs, "grade": "normal"}))
    home = home_of([("Acme", row) for row in rows], extra="PLACES=Rome, Italy\n")
    write(home, "career-records/career.json", JANE4)
    for job_id, _, outcome, _, _ in BENCH4 if not ungraded else ():
        if outcome == "accepted":
            ok(home, "track.py", "step", job_id, "add", "name=Screening call", f"date={DAY(50)}")
        else:
            ok(home, "track.py", "outcome", job_id, "rejected", DAY(10))
    return home


def fourlang():
    """fitparse.py and fitscore.py on a made-up bench in English, Italian, Turkish and German (0.119.0): fitbench.py
    parse finds 85% or more of the stored rows (headings such as "What you'll need", "Bonus points if you have",
    "Costituisce titolo preferenziale", "Aranan Nitelikler", "Das bringst du mit"; years such as "triennale", "5
    yıllık", "5-jährige"); fitbench.py run --scorer fitscore puts every accepted job above every rejected one (AUC
    1.00), an ad naming none of its must rows unknown, never skip; the gate line: no accepted job in skip, the
    rejected skips with every must row named skipped, one with an unknown row (a degree) kept."""
    home = bench4()
    before = tree(home)
    out = ok(home, "fitbench.py", "parse", "--folds", "all").splitlines()
    got = out[1].split(" stored rows")[0]
    found, stored = (int(x) for x in re.match(r"found (\d+) of (\d+)", got).groups())
    assert found >= 0.85 * stored and (found, stored) == (67, 68), out  # the CHANGELOG's numbers
    out = ok(home, "fitbench.py", "run", "--scorer", "fitscore", "--folds", "all").splitlines()
    assert any(line.startswith("AUC of the score, accepted against rejected: 1.00 ") for line in out), out
    assert "fitscore alone (jobs the filter passed): AUC 1.00 (95% 1.00-1.00), accepted 5, rejected 6" in out, out
    assert "filter stops graded skip: accepted 0, rejected 0" in out, out
    assert "unknown | 1 | 1 | 1 | 0 | 100%" in out, out  # U1: no must row named, never a skip
    assert out[-1] == "gate: accepted in skip 0 of 6, jobs skipped 3 of 12", out
    show = ok(home, "fitscore.py", "show", os.path.join(home, "apply", "postings", "U1.md"), "--title",
              "Software Engineer").splitlines()
    assert show[-1] == "grade: unknown (gaps: none)", show
    assert "must | 0 | unknown | You write clearly and kindly" in show, show
    show = ok(home, "fitscore.py", "show", os.path.join(home, "apply", "postings", "A3.md"), "--title",
              "Sviluppatore Java Senior").splitlines()
    assert "must_years | 3 | hands_on, 5 years held | Esperienza almeno triennale nello sviluppo Java" in show, show
    assert "nice | 0 | adjacent, 0 years held | Conoscenza di Kubernetes" in show, show  # a nice row: no gap
    assert show[-1] == "grade: normal (gaps: stack)", show  # microservices: not in the record
    assert tree(home) == before, "a read-only command wrote"


# R4's ad with one must row more, each not fully named: the gate never skips it (0.119.0 review).
NOT_FULLY_NAMED = {
    "G1": "Acme has been developing software for over 20 years",  # years only: no term, domain or language
    "G2": "Experience with Snowflake and Acme-ETL",  # a technical-looking word the lexicon lacks
    "G3": "Dein Chef unterst\u00fctzt dich",  # only an ambiguous term: Chef, the boss
    "G4": "Go beyond your role",  # only an ambiguous term: Go, a verb
}


def gate():
    """FITSCORE_GATE (0.119.0): off by default, evaluate.py ungraded's sample as before; on, the sample leaves out
    the jobs fitscore puts in skip with every must row fully named (R1 Go, R2 React, R4 iOS), never an unknown one
    (U1), one with an unknown must row (R5's degree) nor one with a must row not fully named (NOT_FULLY_NAMED);
    --steps-first picks the jobs with a hiring step before the gate; a value not off or on is one line, exit 1."""
    r4 = next(ad for job_id, _, _, ad, _ in BENCH4 if job_id == "R4")
    home = bench4(ungraded=True, extra=[(job_id, "iOS Developer", r4.replace(
        "\u2022 Git kullan\u0131m\u0131na hakim\n", f"\u2022 Git kullan\u0131m\u0131na hakim\n\u2022 {line}\n"))
        for job_id, line in NOT_FULLY_NAMED.items()])
    out = ok(home, "evaluate.py", "ungraded", "20", "--seed", "1").splitlines()
    assert not any("fitscore gate" in line for line in out) and "sample 16 of 16" in out, out
    with open(os.path.join(home, "job-search.env"), "a", encoding="utf-8") as fh:
        fh.write("FITSCORE_GATE=on\n")
    out = ok(home, "evaluate.py", "ungraded", "20", "--seed", "1").splitlines()
    assert "left out by the fitscore gate (FITSCORE_GATE=on): 3" in out and "sample 13 of 13" in out, out
    ids = set(out[out.index("sample 13 of 13") + 1:][:13])
    assert ids == {"A1", "A2", "A3", "A4", "A5", "U1", "R3", "R5", "R6"} | set(NOT_FULLY_NAMED), ids
    # --steps-first picks the jobs with a hiring step before the gate: R1, gated, is judged against its outcome.
    ok(home, "track.py", "step", "R1", "add", "name=Screening call", f"date={DAY(5)}")
    out = ok(home, "evaluate.py", "ungraded", "3", "--steps-first", "--seed", "1").splitlines()
    assert "left out by the fitscore gate (FITSCORE_GATE=on): 3" in out, out
    assert "with a hiring step 1: in the sample 1, left out by a stop 0, with no kept text 0" in out, out
    assert "R1" in out[out.index("sample 3 of 14") + 1:], out
    assert "FITSCORE_GATE=on" in ok(home, "choices.py", "show").splitlines()
    with open(os.path.join(home, "job-search.env"), "a", encoding="utf-8") as fh:
        fh.write("FITSCORE_GATE=maybe\n")
    err = refused(home, "evaluate.py", "ungraded", "20")
    assert "FITSCORE_GATE" in err and "is one of off, on" in err and len(err.strip().splitlines()) == 1, err


def naming():
    """fitparse.py's rows and names (0.119.0 review): a line asking years under an other heading is a row only with
    a need word or a term, so the company's age is none, with no heading too; an alias never matches an unrelated
    phrase ("interfacce utente", "logging your hours", "unit test cases", "Schnittstellen zu ..."); loose() names
    the technical-looking words the lexicon lacks."""
    home = home_of([("Acme", job("N1", "Backend Developer", "found"))])
    ad = write(home, "in/headed.md", "Acme makes tools.\n\nAbout us:\n- Acme has been developing software for over "
               "20 years\n- 5+ years of professional experience in backend work\n\nRequirements:\n- Sviluppo di "
               "interfacce utente in React\n- Logging your hours in our tool\n- Write unit test cases for your code\n"
               "- Schnittstellen zu Fachabteilungen\n- Interfacce REST e log management\n")
    out = ok(home, "fitparse.py", "show", ad).splitlines()
    assert out == ["must_years | 5 | backend | 5+ years of professional experience in backend work",
                   "must | 0 | react | Sviluppo di interfacce utente in React",
                   "must | 0 |  | Logging your hours in our tool",
                   "must | 0 | unit testing | Write unit test cases for your code",
                   "must | 0 |  | Schnittstellen zu Fachabteilungen",
                   "must | 0 | api, monitoring | Interfacce REST e log management"], out
    ad = write(home, "in/plain.md", "Acme has been developing software for over 20 years.\nWe need strong Java "
               "skills.\n")
    assert ok(home, "fitparse.py", "show", ad).splitlines() == ["must | 0 | java | We need strong Java skills."]
    import fitparse
    assert fitparse.loose("Experience with Snowflake and Acme-ETL") == ["Acme"]
    assert fitparse.loose("Fluent English") == fitparse.loose("Deep knowledge of PostgreSQL and Redis") == []
    assert fitparse.loose("Schnittstellen zu Fachabteilungen") == ["Schnittstellen", "Fachabteilungen"]


def headings():
    """fitparse.py's sections at a heading the table lacks (0.127.1): the offer's and the company's end the
    requirements, a skill's goes on, a plus's turns them nice, an asking one opens them; a line in bold that ends a
    sentence is no heading, and under an ended part only a line that opens by asking is read."""
    import fitparse
    ad = """## Requirements

- 5+ years of Java
- **Strong SQL skills.**

### Soft skills

- Clear writing

### An added bonus if you have

- Kafka

### Life at Acme

- Private health insurance for 3 years
- Lunch with our Kubernetes team
- Experience with Docker
"""
    rows = [(r["place"], r["text"]) for r in fitparse.parse(ad)]
    assert rows == [("must_years", "5+ years of Java"), ("must", "Strong SQL skills."), ("must", "Clear writing"),
                    ("nice", "Kafka"), ("must", "Experience with Docker")], rows
    ad = ("## Your mission\n\n- Run the bakery's API\n\n**What we are looking for in you**\n\n- Java\n\n**Mindset**\n\n"
          "- Calm\n")
    assert [r["text"] for r in fitparse.parse(ad)] == ["Java"], fitparse.parse(ad)
    ad = "## What you bring\n\n- Java\n\n### Mindset\n\n- Calm under pressure\n\nWhy you'll love it:\n\n- A bike\n"
    assert [r["text"] for r in fitparse.parse(ad)] == ["Java", "Calm under pressure"], fitparse.parse(ad)
    for line, want in (("### Perks", 3), ("**Perks**", 7), ("Perks:", 8), ("- Perks", 0), ("**Java is a must.**", 0)):
        assert fitparse.rank(line) == want, (line, fitparse.rank(line))


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    globals()[oc.CASE]()
