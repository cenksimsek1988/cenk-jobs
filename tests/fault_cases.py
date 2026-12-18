"""The faults found on 0.101.0 (0.103.0), a case per fault with its class, on made-up homes; run by tests/run.sh.

    python -I tests/fault_cases.py <scripts folder> <empty work folder> <case> [old|new]
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import offer_cases as oc  # noqa: E402  (the same arguments: its homes and its script runner)

DAY, job, rows, script = oc.DAY, oc.job, oc.rows, oc.script
DOT, DOTLESS = chr(0x130), chr(0x131)  # the Turkish capital i with a dot, and the small one without
TR = f"T{chr(0xFC)}rkiye"
PLUGIN = os.path.dirname(oc.SCRIPTS)


def home_of(jobs=(), extra="", rules=None):
    home = oc.make_home(list(jobs), extra=extra)
    if rules is not None:
        write(home, "apply/search-rules.json", rules)
    return home


def write(home, path, data):
    path = os.path.join(home, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    return path


def load(home, path):
    return json.loads(oc.read(home, *path.split("/")))


def ok(home, name, *args):
    code, out, err = script(home, name, *args)
    assert not code and "Traceback" not in err, (name, args, code, out[-1500:], err[-1500:])
    return out


def board(home, postings, name="acme"):
    """A Greenhouse answer: postings [(number, title, place, days ago)]."""
    write(home, f"src/greenhouse-{name}.json", {"jobs": [
        {"title": t, "location": {"name": p}, "first_published": DAY(back) + "T08:00:00Z", "absolute_url": oc.gh(n)}
        for n, t, p, back in postings]})


def collect(home, *more):
    """collect_postings.py on the home's src: (what it printed, the links of the new postings)."""
    out = ok(home, "collect_postings.py", "--from", os.path.join(home, "src"), "--out",
             os.path.join(home, "search.json"), "--add", "--list", *more)
    return out, {ln.split(" | ")[4] for ln in out.splitlines() if ln.count(" | ") == 5 and not ln.startswith("left")}


def row_set(home, row_id, **values):
    data = load(home, "apply/searches.json")
    for r in data["searches"]:
        if r["id"] == row_id:
            r.update(values)
    write(home, "apply/searches.json", data)


def due_again(home, row_id, back):
    """The row as last read that many days ago, and due."""
    row_set(home, row_id, last_checked=DAY(back) + "T09:00", every_days=1)


# --- 1: the Turkish i and every accented letter --------
PAIRS = [(f"{DOT}stanbul", "Istanbul"), (f"{DOT}STANBUL", "istanbul"), ("ISTANBUL", f"{DOT.lower()}stanbul"),
         (f"{DOTLESS}zmir", f"{DOT}zmir"), ("M\u00fcnchen", "Munchen"), ("Mu\u0308nchen", "M\u00dcNCHEN"),
         ("K\u00f8benhavn", "Kobenhavn"), ("\u0141\u00f3d\u017a", "Lodz"), ("S\u00e3o Paulo", "sao paulo"),
         (f"Yaz{DOTLESS}l{DOTLESS}m M\u00fchendisi", "YAZILIM MUHENDISI"), ("Gie\u00dfen", "GIESSEN"),
         (f"\u015ei\u015fli", "sisli"), ("Krak\u00f3w", "Krakow"), ("Malm\u00f6", "malmo")]


def letters():
    """Each pair is one text in every comparison a script or the workflow makes, and two other words are not."""
    import careerlib
    import choices
    import collect_postings as cp
    import jobstore
    import jsenv
    import offers
    import reposts
    import searchterms as stt
    import trackerlib as tl
    same = {"plain": lambda a, b: jsenv.plain(a) == jsenv.plain(b),
            "a title or place holds a term": lambda a, b: tl.title_has(f"Lead, {a} (hybrid)", [b]),
            "the same title": lambda a, b: reposts.title_key(a) == reposts.title_key(b),
            "the offer's words": lambda a, b: offers.folded(a) == offers.folded(b),
            "the same employer": lambda a, b: jobstore.same_name(a, b),
            "a title's technology": lambda a, b: choices.title_technology({"text": a})
            == choices.title_technology({"text": b}),
            "a city's pay": lambda a, b: tl.pay_for({a: "x"}, f"{b}, Somewhere") == "x",
            "the page's place": lambda a, b: cp.same_place(a, b + ", Region")}
    wrong = [(name, a, b) for name, fn in same.items() for x, y in PAIRS for a, b in ((x, y), (y, x)) if not fn(a, b)]
    assert not wrong, [(n, ascii(a), ascii(b)) for n, a, b in wrong]
    other = [(name, a, b) for name, fn in same.items() for a, b in (("Rome", "Romero"), (f"{DOT}zmir", "Izmit"))
             if fn(a, b)]
    assert not other, other
    # What is kept or sent has no stray dot, and keeps its other letters.
    kept = [jsenv.low(f"{DOT}zmir M\u00fcnchen"), stt.key(f"{DOT}stanbul  Engineer"), stt.role_of(f"Senior {DOT}zmir")]
    assert kept == ["izmir m\u00fcnchen", "istanbul engineer", "izmir"], kept
    # A place filter in either spelling takes the posting; a ruled-out city in either spelling drops it.
    for place, label in ((f"{DOT}stanbul", "Istanbul, Turkey"), ("Istanbul", f"{DOT}stanbul, {TR}")):
        cp.PLACES, cp.NOT_PLACES = [jsenv.low(place)], []
        assert cp.place_ok(label, [jsenv.low(place)], []), (ascii(place), ascii(label))
        cp.PLACES, cp.NOT_PLACES = ["rome"], [jsenv.low(place)]
        assert not cp.place_ok(label, ["rome"], []), ascii(label)
    # A skill tag in either spelling proves the must-have that names it.
    for tag, words in ((f"B{DOTLESS}g Data", "big data"), ("Big Data", f"B{DOT}G DATA"), ("Caf\u00e9", "cafe")):
        record = {"experience": [{"company": "Acme", "bullets": [{"id": "b1", "text": "Did it.", "skills": [tag]}]}]}
        assert [x["id"] for x in careerlib.evidence(record, words, 3)] == ["b1"], (ascii(tag), ascii(words))
    print(f"    {len(same)} comparisons, {len(PAIRS)} pairs both ways")


def place_names():
    """A place under another of its names passes every place check (0.106.0; Cenk, 17 Dec 2026: Turkey and Turkiye
    must be one country): the collector's place rule, a page's place, a search row's scope, the hires_in rule in
    Python and the scope the workflow compares word by word."""
    import ast
    import choices
    import collect_postings as cp
    import jsenv
    import trackerlib as tl
    pairs = [("Remote, " + TR, "Turkey"), ("Istanbul, Turkey", TR), ("Praha", "Prague"), ("Czech Republic", "Czechia"),
             ("Ankara, Turchia", TR), ("M\u00fcnchen, Deutschland", "Germany")]
    wrong = [(a, b) for a, b in pairs if not tl.place_has(a, [b])] + \
        [(a, b) for a, b in (("Berlin, Germany", "Turkey"), ("Remote, Turkmenistan", "Turkey")) if tl.place_has(a, [b])]
    assert not wrong, [ascii(x) for x in wrong]
    cp.PLACES, cp.NOT_PLACES = ["turkey"], ["czech republic"]
    assert cp.place_ok("Ankara, " + TR, cp.PLACES, []) and cp.place_ok("Remote - " + TR, ["rome"], ["turkey"])
    assert not cp.place_ok("Remote, Czechia", ["remote"], ["europe"]) and not cp.place_ok("Berlin", cp.PLACES, [])
    assert cp.same_place(TR, "Turkey") and cp.nameable(TR, [])
    # searches.py runs its command on import: its outside_scope is read out of the file and run alone.
    fn = next(n for n in ast.parse(oc.read(PLUGIN, "scripts", "searches.py")).body
              if isinstance(n, ast.FunctionDef) and n.name == "outside_scope")
    ns = {"terms": tl.terms, "place_has": tl.place_has}
    exec(compile(ast.Module([fn], []), "searches.py", "exec"), ns)
    row = {"method": "script", "mode": "hybrid", "place": TR}
    assert not ns["outside_scope"](row, [], ["turkey"]) and ns["outside_scope"](row, ["turkey"], None)
    home = home_of(extra="PLACES=" + TR + "\nREMOTE_REGIONS=EU\nNOT_PLACES=Praha\n")
    scope = choices.place_scope(jsenv.load(os.path.join(home, "job-search.env")))
    assert {"turkey", "turkiye"} <= set(scope["places"]) and {"prague", "praha"} <= set(scope["not_places"]), scope
    fits = {"scope": scope}
    assert choices.hires_elsewhere({"hires_in": ["Turkey"]}, fits) == "", "hires_in Turkey against T\u00fcrkiye"
    assert choices.hires_elsewhere({"hires_in": ["Praha"]}, fits), "hires_in Praha against NOT_PLACES Praha"
    print(f"    {len(pairs)} pairs of names, every place check")


def letters_js():
    """The workflow's and the dashboard's own comparisons give what jsenv.plain gives."""
    import jsenv
    flow = oc.read(PLUGIN, "workflows", "screen-and-prepare.js")
    page = oc.read(PLUGIN, "templates", "dashboard", "index.html")
    take = lambda text, start, end: text[text.index(start):text.index(end, text.index(start)) + len(end)]  # noqa: E731
    code = "\n".join((take(flow, "const FOLDED = ", "c => FOLDED[c])\n"), take(flow, "const titleHas = ", "\n}\n"),
                     "const flowPlain = plain",
                     "{", take(page, "const FOLDED = ", "FOLDED[c]);\n"), "globalThis.pagePlain = plain", "}",
                     "const P = JSON.parse(require('fs').readFileSync(0, 'utf8'))",
                     "console.log(JSON.stringify(P.map(([a, b]) => [flowPlain(a), flowPlain(b), pagePlain(a) === "
                     "pagePlain(b), titleHas('Lead, ' + a + ' (hybrid)', [b]), titleHas(a + 'x', [b])])))"))
    res = subprocess.run(["node", "-e", code], input=json.dumps(PAIRS), capture_output=True, text=True,
                         encoding="utf-8")
    assert not res.returncode, res.stderr[-600:]
    for (a, b), (one, two, page_same, holds, longer) in zip(PAIRS, json.loads(res.stdout)):
        assert one == jsenv.plain(a) and two == jsenv.plain(b) and holds and not longer, (ascii(a), one, two, holds)
        assert page_same, (ascii(a), ascii(b))


def istanbul():
    """The whole search: a person who wants Istanbul gets the posting the board places in the Turkish spelling."""
    home = home_of(extra="PLACES=Istanbul\nROLE_TERMS=engineer\nLOCATION_CHECKS=0\n")
    board(home, [(1, "Backend Engineer", f"{DOT}stanbul, {TR}", 1), (2, "Data Engineer", "ISTANBUL", 1),
                 (3, f"YAZILIM ENG{DOT}NEER", f"{DOT}STANBUL", 1), (4, "Cloud Engineer", "Ankara", 1)])
    ok(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme", "employer=Acme")
    out, links = collect(home)
    assert links == {oc.gh(1), oc.gh(2), oc.gh(3)}, out
    # A saved search that names a site with an accented letter covers its jobs.
    host = f"jobs.m{chr(0xFC)}nchen.example"
    home = home_of([("Acme", job("J1", "Backend Engineer", url=f"https://{host}/1"))])
    assert f"{host} | 1 job | no saved search" in ok(home, "searches.py", "sites")
    ok(home, "searches.py", "add", "Munich jobs", "engineer", "alert=no")
    row_set(home, 1, note=f"read https://{host} by hand")
    assert host not in ok(home, "searches.py", "sites")


# --- 2: a wider scope and the postings before the last read --------
def window():
    """A posting left out under an earlier scope is found once the scope takes it, with no one-off read; one still out,
    or known, says nothing; a feed looks back 14 days, a board at all its open postings."""
    extra = "ROLE_TERMS=engineer\nLOCATION_CHECKS=0\nPLACES=Rome\nREMOTE_REGIONS=Europe\n"
    since = ("--since", DAY(1))  # read again though not due: the same on any day of the week
    home = home_of(extra=extra)
    board(home, [(1, "Backend Engineer", "Rome, Italy", 40), (2, "Data Engineer", "Milan, Italy", 40),
                 (3, "Night Porter", "Milan, Italy", 40), (4, "Cloud Engineer", "Turin, Italy", 40)])
    feed = [{"title": f"{t} Engineer", "company_name": "Globex", "candidate_required_location": p,
             "publication_date": DAY(back), "url": f"https://remotive.example.com/{n}"}
            for n, t, p, back in ((11, "Java", "Asia", 10), (12, "Kotlin", "Asia", 20), (13, "Go", "Europe", 1))]
    write(home, "src/remotive-feed.json", {"jobs": feed})
    ok(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme", "employer=Acme")
    ok(home, "searches.py", "add", "Remotive", "engineer", "source=remotive")
    out, links = collect(home)
    assert links == {oc.gh(1), "https://remotive.example.com/13"}, out
    out, links = collect(home, *since)
    assert not links and "0 new postings from 2 searches" in out and "left out: " not in out, out
    env = oc.read(home, "job-search.env")
    write(home, "job-search.env", env.replace("PLACES=Rome", "PLACES=Rome, Milan").replace("=Europe", "=Europe, Asia"))
    out, links = collect(home, *since)
    assert links == {oc.gh(2), "https://remotive.example.com/11"}, out  # the porter, Turin and day 20 stay out
    out, links = collect(home, *since)
    assert not links and "left out: " not in out, out
    # A Himalayas search read yesterday reads its pages on to day 14, at most three.
    import collect_postings as cp
    row = {"id": 9, "source": "himalayas-search", "board": "Italy"}
    for backs, want in (((3, 8, 20, 30), 3), ((3, 20, 30), 2), ((20, 30), 1)):
        pages = [json.dumps({"jobs": [{"title": "Engineer", "pubDate": DAY(b)}]}) for b in backs]
        asked = []
        cp.paced_fetch = lambda source, url: asked.append(url) or pages[len(asked) - 1]
        cp.answers(row, None, datetime.datetime.now() - datetime.timedelta(days=1), ["java"])
        assert len(asked) == want, (backs, asked)


def window_linkedin():
    """A LinkedIn row: never read, its window starts 14 days back; read, at its last read; with a new term, 14 days
    back once more; a term taken away or the same terms change nothing."""
    home = home_of(extra="ROLE_TERMS=engineer\nPLACES=Rome\nLOCATION_CHECKS=0\n")
    ok(home, "searches.py", "add", "LinkedIn Rome", "java engineer, go engineer", "source=linkedin", "place=Rome")
    ok(home, "searches.py", "set", "1", "geo=103350119")

    def days():
        out = ok(home, "linkedin.py", "plan", "--dir", os.path.join(home, "li"))
        return round(int(re.search(r"f_TPR=r(\d+)", out).group(1)) / 86400, 1)
    assert 13.9 < days() < 14.3, days()
    due_again(home, 1, 3)
    start = days()
    assert start < 4.1, start
    ok(home, "searches.py", "terms", "1", "remove", "go engineer")
    assert abs(days() - start) < 0.2
    ok(home, "searches.py", "terms", "1", "add", "kotlin engineer")
    assert 13.9 < days() < 15.2, days()


# --- 3: the pay figure of a remote job --------
def pay():
    """The city's figure, else the country's by any of its names, else the general one, only where no place is named."""
    import trackerlib as tl
    table = {"Remote": "general", "Italy": "it", "Turkey": "tr", "Rome": "rome", "Germany": "de"}
    for place, want in (("Remote", "general"), ("Remote, worldwide", "general"), ("", ""),
                        (f"Remote, {TR}", "tr"), ("Remote (Turkey)", "tr"), (f"{DOT}stanbul, {TR}", "tr"),
                        ("Remote - Italia", "it"), ("Remote, Italy", "it"), (f"Remote, {DOT}talya", "it"),
                        ("Rome, Italy", "rome"), ("Remote, Rome", "rome"), ("Remote, Deutschland", "de"),
                        ("Remote, Spain", ""), ("Madrid", ""), ("Remote, US", ""), ("Roma, Italia", "rome"),
                        ("Remote, Anywhere in the World", "general"), ("Remote job within Europe", "general"),
                        ("Remote (CET time zone)", "general")):
        assert tl.pay_for(table, place) == want, (ascii(place), tl.pay_for(table, place), want)
    assert tl.pay_for({TR: "tr"}, "Remote, Turkey") == "tr" and tl.pay_for({"Italia": "it"}, "Turin, Italy") == "it"
    assert tl.pay_for({"Milan": "mi", "Italy": "it"}, "Milano, Italia") == "mi"
    assert tl.pay_for({"Remote": "general", "United States": "us"}, "Remote, US") == "us"
    flow = oc.read(PLUGIN, "workflows", "screen-and-prepare.js")
    assert flow.count("${PAY_PLACE}") == 4 and "the country it hires in" in flow, flow.count("${PAY_PLACE}")
    # The search file carries the figure of the country the posting hires in.
    home = home_of(extra="ROLE_TERMS=engineer\nLOCATION_CHECKS=0\nPLACES=Italy, Turkey\nREMOTE_REGIONS=Italy, Turkey\n")
    write(home, "apply/pay-by-city.json", {"Remote": "general", "Turkey": "tr", "Italy": "it"})
    board(home, [(1, "Backend Engineer", "Remote, Turkey", 1), (2, "Data Engineer", "Remote, Italy", 1)])
    ok(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme", "employer=Acme")
    collect(home)
    got = {j["title"]: j.get("pay") for c in load(home, "search.json")["companies"] for j in c["jobs"]}
    assert got == {"Backend Engineer": "tr", "Data Engineer": "it"}, got


# --- 4 and 5: what a prepared job still needs --------
def years():
    """A "years:" need that names one skill is asked; a sentence, a list or a rule is one line that names the job, its
    text in no question and no key."""
    cases = (("Kotlin", True), ("C++", True), ("Go (in production)", True), ("CI/CD", True),
             ("Node.js", True), ("Ruby on Rails", True), ("machine learning", True), ("A/B testing", True),
             ("a programming language", False), ("any skill", False),
             ("any skill not named in form_answers (e.g. Java 9)", False), ("Kotlin, Go", False),
             ("Kotlin and Go", False), ("other skills the record lacks", False), ("Kotlin: 3", False),
             ("Kotlin / Java", False), ("Kotlin & Java", False), ("C++/C", True),
             ("a programming language the form does not name at all", False))
    jobs = [(f"Acme {n}", job(f"J{n}", "Backend Engineer", prep={"needs": ["years: " + text]}))
            for n, (text, _) in enumerate(cases)]
    jobs.append(("Globex", job("J90", "Data Engineer", prep={"needs": ["years: Kotlin, Go", "years: any skill",
                                                                       "years: Rust"]})))
    home = home_of(jobs)
    lines = [ln for ln in ok(home, "track.py", "sync", "--all").splitlines() if ln.startswith(("ask: ", "years not"))]
    for n, (text, skill) in enumerate(cases):
        mine = [ln for ln in lines if re.search(rf"\bJ{n}\b", ln)]
        assert len(mine) == 1 and mine[0].startswith("ask: " if skill else f"years not asked: J{n}: "), (text, mine)
        assert skill or text not in mine[0], mine
    mine = [ln for ln in lines if re.search(r"\bJ90\b", ln)]
    assert len(mine) == 2 and "key=years_rust job=J90" in mine[0] and mine[1].startswith("years not asked: "), mine


OPTIONAL = ("pledge: I consent to be contacted about other roles for 10 years",
            "Optional: permission to record the call", "I agree to join the talent community",
            "consent to marketing messages by SMS (not required)",
            "I agree to be contacted by Acme for up to 10 years", "subscribe to job alerts",
            "fact: consent to be contacted for 10 years", "consent: to be contacted about future roles",
            "I agree to receive SMS about other openings")
KEPT = ("pledge: I agree to the privacy notice (required)", "pledge: I certify that my answers are true",
        "consent to be contacted for future roles (required)", "essay: Would you agree that marketing matters?",
        "years: Kotlin", "portfolio link (optional)", "pledge: I consent to the processing of my data for 2 years",
        "Phone number", "Which marketing channels would you agree are your strongest?",
        "Do you have permission to work in Italy besides other jobs?",
        "fact: Do you have a non-compete agreement that limits future roles?", "login: agree to SMS code to sign in",
        "Does an agreement limit your future roles?", "fact: notice period in your agreement, optional",
        "fact: WhatsApp number so that the recruiter can contact me", "I agree to the code sent by SMS",
        "essay: Why do you agree to be contacted about other roles?")


def consent():
    """An optional consent is no open point: sync leaves it off, and one stored before waits for nobody in the queue,
    the brief and the page; every other need stays."""
    import trackerlib as tl
    assert [n for n in OPTIONAL if not tl.optional_consent(n)] == [], "optional"
    assert [n for n in KEPT if tl.optional_consent(n)] == [], "kept"
    home = home_of([("Acme", job("J1", "Backend Engineer", "found", text=oc.ad("Acme", "Payments"))),
                    ("Globex", job("J2", "Data Engineer", "found", text=oc.ad("Globex", "Search"))),
                    ("Initech", job("J3", "Cloud Engineer", text=oc.ad("Initech", "Identity"),
                                    prep={"needs": list(OPTIONAL), "apply_url": "https://example.com/J3"})),
                    ("Hooli", job("J4", "Site Engineer", text=oc.ad("Umbrella", "Logistics"),
                                  prep={"needs": [OPTIONAL[0], KEPT[0]], "apply_url": "https://example.com/J4"}))])

    def fit(i, title, needs):
        return {"id": i, "title": title, "action": "apply", "open": "yes", "read": "full", "gaps": [],
                "must_haves": ["Java"], "requirements": [{"text": "Java", "place": "must", "level": "held"}],
                "platform": "Greenhouse", "apply_url": f"https://example.com/{i}", "answers": [], "needs": needs}
    lines = []
    for n, (name, row) in enumerate((("Acme", fit("J1", "Backend Engineer", list(OPTIONAL))),
                                     ("Globex", fit("J2", "Data Engineer", [KEPT[0], OPTIONAL[2]])))):
        lines += [{"type": "started", "agentId": f"f{n}", "label": f"prep-fit:{name}"},
                  {"type": "result", "agentId": f"f{n}", "result": {"jobs": [row]}}]
    write(home, "journal.jsonl", "".join(json.dumps(x) + "\n" for x in lines))
    out = ok(home, "track.py", "sync", os.path.join(home, "journal.jsonl"))
    assert f"J1: {len(OPTIONAL)} optional consents left off" in out and "J2: 1 optional consent left off" in out, out
    store = oc.jobstore.open(oc.env_of(home))
    prep = {j["id"]: store.held_prep(j) for j in store.jobs("all") if j["id"] in ("J1", "J2")}
    assert not prep["J1"].get("needs") and prep["J2"].get("needs") == [KEPT[0]], prep
    queue = {ln.split(" | ")[1]: ln.split(" | ") for ln in ok(home, "track.py", "queue").splitlines()
             if re.match(r"\d \| J\d", ln)}
    assert {i: row[0] for i, row in queue.items()} == {"J1": "1", "J2": "3", "J3": "1", "J4": "3"}, queue
    brief = ok(home, "track.py", "brief", "J3", "J4")
    assert brief.count("NEED: " + KEPT[0]) == 1 and not any(n in brief for n in OPTIONAL), brief
    # The page's "Waits on you" line names the first need that is the person's, never the consent before it.
    ok(home, "track.py", "set", "J4", "needs-person")
    ok(home, "export_dashboard.py", os.path.join(home, "page"))
    page = "".join(oc.read(home, "page", f) for f in os.listdir(os.path.join(home, "page")) if f.endswith(".json"))
    assert "Waits on you: " + KEPT[0] in page and OPTIONAL[0] not in page, page[:1500]


# --- 6: an employer of the same name --------
def same_name():
    """Wikidata's item of the same name is this employer only with a second sign: its website in a posting's link or
    text, or given. Without one nothing is recorded, whatever the facts say."""
    home = home_of(extra="EMPLOYER_RULES=apply/employer-rules.json\n")
    write(home, "apply/employer-rules.json", {"categories": {"defence": {"action": "exclude", "indirect": "warn"}},
                                              "changes": []})
    arms = {"id": "Q1", "label": "Acme", "description": "arms maker",
            "facts": {"industry": ["arms industry"], "country": ["Italy"], "website": ["https://www.acme.example/en"]}}
    for name in ("Acme", "Globex", "Initech", "Umbrella", "Hooli"):
        write(home, f"lk/{name}.json", dict(arms, label=name))
    write(home, "lk/Vandelay.json", {"id": "Q2", "label": "Vandelay", "description": "software company",
                                     "facts": {"industry": ["software"], "country": ["Italy"]}})
    text = write(home, "apply/postings/T1.md", "Apply at https://careers.acme.example/jobs/7 before Friday.\n")
    file = write(home, "s.json", {"companies": [
        {"name": "Acme", "jobs": [{"url": "https://boards.greenhouse.io/acme/jobs/1"}]},  # a board's slug: no sign
        {"name": "Globex", "jobs": [{"url": "https://jobs.acme.example/1"}]},
        {"name": "Initech", "jobs": [{"url": "https://boards.greenhouse.io/x/1", "text_file": text}]},
        {"name": "Umbrella", "jobs": [{"url": "https://notacme.example/1", "apply_url": "https://acme.example.org/2"}]},
        {"name": "Vandelay", "jobs": [{"url": "https://vandelay.example/1"}]}]})
    out = ok(home, "employer_lookup.py", "--file", file, "--from", os.path.join(home, "lk"), "--record")
    said = {ln.split(" | ")[0]: ln.split(" | ")[1] for ln in out.splitlines() if " | " in ln}
    assert said == {"Acme": "undecided", "Globex": "exclude", "Initech": "exclude", "Umbrella": "undecided",
                    "Vandelay": "undecided"}, out
    assert "Acme | undecided | not certain it is the same employer: Wikidata Q1" in out, out
    recorded = set(load(home, "apply/employer-checks.json")["employers"])
    assert recorded == {"Globex", "Initech"}, recorded
    import employer_lookup as lk
    for site, signs, want in (("https://www.facebook.com/acme", "follow us: facebook.com/other", False),
                              ("https://www.facebook.com/acme", "follow us: facebook.com/acme.", True),
                              ("https://www.facebook.com", "facebook.com/acme", False),
                              ("https://www.apple.com/", "https://jobs.apple.com/en/1", True),
                              ("https://www.apple.com/", "get it at apple.com/app/acme", False),
                              ("https://www.apple.com/", "https://apple.com", True),
                              ("https://acme.example", "mail jobs@acme.example", True), ("", "acme", False)):
        assert lk.confirmed({"website": [site]}, signs) == want, (site, signs)
    out = ok(home, "employer_lookup.py", "Hooli", "--site", "https://acme.example/about", "--from",
             os.path.join(home, "lk"))
    assert out.startswith("Hooli | exclude"), out
    # The site given once is kept with the lookup: a later run with no sign of its own knows the employer by it.
    hooli = write(home, "h.json", {"companies": [{"name": "Hooli", "jobs": [{"url": "https://boards.x.example/9"}]}]})
    for args, want in (((), "undecided"),
                       (("Hooli", "--site", "acme.example", "--record"), "exclude"), ((), "exclude")):
        write(home, "apply/employer-checks.json", {"employers": {}})
        out = ok(home, "employer_lookup.py", *(args or ("--file", hooli)), "--from", os.path.join(home, "lk"))
        assert out.startswith(f"Hooli | {want}"), (args, out)
    write(home, "apply/employer-checks.json", {"employers": {}})
    code, out, err = script(home, "employer_lookup.py", "Acme", "Hooli", "--site", "https://acme.example")
    assert code and "--site names one employer's own site" in err, (out, err)
    # A lookup an earlier version kept, with no website, is made again, then judged by the same rule.
    cache = load(home, "apply/employers/public-lookup.json")
    for row in cache.values():
        if row.get("found"):
            row["found"][3].pop("website", None)
    write(home, "apply/employers/public-lookup.json", cache)
    write(home, "apply/employer-checks.json", {"employers": {}})
    out = ok(home, "employer_lookup.py", "--file", file, "--from", os.path.join(home, "lk"))
    assert "Globex | exclude" in out and "Acme | undecided" in out, out


# --- 7: a title rule against the saved searches --------
def rule_warning():
    """A title rule that leaves out what a saved search asks for is named with its search and term, and still counts;
    a level rule and a title no search asks for give no line."""
    rules = json.loads(oc.read(PLUGIN, "templates", "search-rules-example.json"))
    home = home_of(extra="PLACES=Rome\nROLE_TERMS=engineer\nLOCATION_CHECKS=0\n", rules=rules)
    board(home, [(1, "Solution Architect", "Rome", 1), (2, "Lead Solution Architect", "Rome", 1),
                 (3, "Junior Java Engineer", "Rome", 1), (4, "Sales Engineer", "Rome", 1),
                 (5, "Java Engineer", "Rome", 1)])
    ok(home, "searches.py", "add", "Acme jobs", "solution architect, java engineer", "source=greenhouse", "board=acme",
       "employer=Acme")
    out, links = collect(home)
    said = [ln for ln in out.splitlines() if ln.startswith("title rule ")]
    assert links == {oc.gh(5)} and len(said) == 1 and said[0].startswith(
        'title rule "no" (solution architect) leaves out 2 titles your searches ask for: search 1 "solution '
        'architect"; example "Solution Architect". The rule still counts'), (links, said)
    out = ok(home, "searches.py", "rules")
    said = [ln for ln in out.splitlines() if ln.startswith("against your searches: ")]
    assert len(said) == 1 and "solution architect" in said[0] and "search 1" in said[0] and "\\" not in said[0], out
    write(home, "apply/searches.json", "{")
    out = ok(home, "searches.py", "rules")
    assert "your searches: not read (" in out and "are not compared with the title rules" in out, out


# --- 8: a place's name is never a proposed title rule --------
PLACE_NAMES = ("Italy", "Italia", f"{DOT}talya", "Istanbul", f"{DOT}stanbul", TR, "Germany", "Deutschland", "Milano",
               "Lisbon", "Gotham", "Metropolis", "Smallville")  # a saved job's place, a setting's, a search's


def places():
    """refine proposes a kind of role, never a place in any spelling: a country's names, a city the saved jobs or the
    settings name; each is in 20 skips against 100 good fits of 480, enough to be clearly worse (0.105.0). A learned
    one from before is listed with its remove command, and stays until the person acts."""
    jobs, n = [], 0
    for good in range(200):
        row = job(f"G{good}", "Engineer Backend", "pending", prep={"grade": "high" if good < 100 else "weak"})
        jobs.append((f"Acme {good % 7}", dict(row, found_by="script:greenhouse:acme")))
    for word in (*PLACE_NAMES, "Payroll"):
        for _ in range(20):
            n += 1
            row = job(f"J{n}", f"Engineer {word} {'ABCDE'[n % 5]}", "skipped", reason="fit-hard", date=DAY(3),
                      location="Gotham, Remote" if word == "Gotham" else "Remote",
                      history=[{"date": DAY(2), "status": "skipped", "note": "fit: a hard gap: domain"}],
                      prep={"action": "skip", "read": "full", "grade": "skip", "gaps": [
                          {"kind": "domain", "text": "payroll", "hard": True}]})
            jobs.append((f"Acme {n % 7}", dict(row, found_by="script:greenhouse:acme")))
    rules = {"no": r"intern|(?<!\w)spain(?!\w)", "learned": [
        {"word": "spain", "reason": "domain", "count": 6, "date": DAY(9), "by": "auto"}]}
    home = home_of(jobs, extra="ROLE_TERMS=engineer\nPLACES=Milano, Metropolis\nREMOTE_REGIONS=Europe\n", rules=rules)
    ok(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme", "place=Smallville")
    out = ok(home, "searches.py", "refine", "--apply")
    proposed = re.findall(r'title rule proposed: "([^"]+)"', out)
    assert proposed == ["payroll"], out
    out = ok(home, "searches.py", "rules")
    assert re.search(r'^learned: "spain" .*names a place.*searches\.py rules remove ', out, re.M), out
    assert "spain" in load(home, "apply/search-rules.json")["no"], "a learned rule was changed without the person"


# --- 0.109.0: a link is http or https, or it is neither opened nor kept --------
def links():
    """A link of another scheme than http or https (file:, ftp:, data:) is never opened and never kept (0.109.0):
    web.urlopen refuses it before any request, on a redirect too, and http still reads; fetch_jd.py reads none and
    hands none to Chrome; track.py set and add refuse one with one line, sent and add --file leave it out with one,
    sync keeps no such apply link; collect_postings.py tracks no posting that has one."""
    import http.server
    import pathlib
    import threading
    import urllib.error
    import urllib.request
    import collect_postings
    import fetch_jd
    import jobstore
    import web
    os.environ["no_proxy"] = os.environ["NO_PROXY"] = "127.0.0.1"  # the local page below, past any proxy
    env_uri = pathlib.Path(oc.WORK, "h", "job-search.env").as_uri()  # the home's own env file: what a link could leak
    home = home_of([("Acme", job("J1", "Backend Developer", "found", url=env_uri, apply_url="ftp://127.0.0.1/jd")),
                    ("Acme", job("J2", "Backend Developer", "found", url="data:text/plain,JOB_SEARCH_HOME")),
                    ("Acme", job("J3", "Backend Developer", "found")),
                    ("Acme", job("J8", "Backend Developer", "found"))],
                   extra="ROLE_TERMS=engineer\nLOCATION_CHECKS=0\nPLACES=Rome\n")
    postings = os.path.join(home, "apply", "postings")

    # web.urlopen: another scheme raises NotWeb, an OSError, before any request; the opener has no file handler.
    for bad in (env_uri, env_uri.replace("file:", "FILE:"), "ftp://127.0.0.1/jd", "data:text/plain,x", "C:/x",
                urllib.request.Request(env_uri)):
        try:
            web.urlopen(bad, 5)
            raise AssertionError(f"opened {bad}")
        except web.NotWeb as problem:
            assert isinstance(problem, OSError), problem
    try:
        web.OPENER.open(env_uri, timeout=5)
        raise AssertionError("the opener read a file link")
    except web.NotWeb:
        raise AssertionError("the opener's own refusal is urllib's, not urlopen's")
    except urllib.error.URLError as problem:
        assert "unknown url type" in str(problem), problem
    assert web.web_link("https://acme.example/jobs/1") and any(
        isinstance(h, urllib.request.HTTPSHandler) for h in web.OPENER.handlers), "https is no longer read"
    try:
        collect_postings.get(env_uri)
        raise AssertionError("collect_postings.get read a file link")
    except OSError:
        pass

    # A local page: http reads, a redirect too, but never to ftp: or file:.
    class Pages(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            to = {"/to-ftp": "ftp://127.0.0.1/jd", "/to-file": env_uri, "/to-page": "/page"}.get(self.path)
            body = b"" if to else b"the posting"
            self.send_response(302 if to else 200)
            if to:
                self.send_header("Location", to)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    server = http.server.HTTPServer(("127.0.0.1", 0), Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with web.urlopen(base + "/page", 5) as answer:
            assert answer.read() == b"the posting"
        assert fetch_jd.get(base + "/to-page") == "the posting", "a redirect to an http page"
        assert collect_postings.get(base + "/page") == "the posting", "an http page"
        for path in ("/to-ftp", "/to-file"):
            try:
                got = fetch_jd.get(base + path)
                raise AssertionError(f"{path} read: {got[:60]!r}")
            except OSError as problem:
                assert path != "/to-ftp" or isinstance(problem, web.NotWeb), (path, problem)
    finally:
        server.shutdown()
        server.server_close()

    # fetch_jd.py: no link of another scheme is read or handed to Chrome; nothing is saved.
    out = ok(home, "fetch_jd.py", "J1", "J2", "--posting")
    said = [ln for ln in out.splitlines() if " left out: " in ln]
    assert [ln.split(" left out: ")[1].split(":")[0] for ln in said] == ["file", "ftp", "data"], out
    assert all(ln.endswith(" is no web link (http or https)") for ln in said), out
    assert "chrome |" not in out and not {"J1.md", "J2.md"} & set(os.listdir(postings)), out
    search = write(home, "found-missing.json",
                   {"companies": [{"name": "Acme", "jobs": [{"id": "J1", "url": env_uri}]}]})
    out = ok(home, "fetch_jd.py", "--missing", search)
    assert "chrome | J1 | no link | " in out and "file:" not in out, out

    # track.py: set and add refuse a link of another scheme, sent and add --file leave it out, sync keeps none.
    def refused(*args):
        code, out, err = script(home, "track.py", *args)
        assert code == 1 and "Traceback" not in err, (args, code, out, err)
        return err.strip().splitlines()[-1]
    before = rows(home)["J3"]
    for pair, kind in ((f"apply_url={env_uri}", "file"), ("url=data:text/plain,x", "data"),
                       ("other_urls=https://acme.example/a,ftp://acme.example/b", "ftp")):
        line = refused("set", "J3", "found", pair)
        assert line == f"{pair.split('=')[0]}= is no web link ({kind}:): only http and https are kept", line
    assert rows(home)["J3"] == before, "a refused link changed the record"
    ok(home, "track.py", "set", "J3", "found", "apply_url=http://acme.example/apply",
       "other_urls=https://acme.example/a")
    assert rows(home)["J3"]["apply_url"] == "http://acme.example/apply", rows(home)["J3"]
    assert rows(home)["J3"]["other_urls"] == ["https://acme.example/a"], rows(home)["J3"]
    out = ok(home, "track.py", "sent", "J3", f"apply_url={env_uri}")
    assert "left out: apply_url= is no web link (file:): only http and https are kept" in out, out
    assert rows(home)["J3"]["status"] == "submitted" and rows(home)["J3"]["apply_url"] == "http://acme.example/apply"
    line = refused("add", "J4", "Acme", "Backend Developer", env_uri)
    assert line == "url= is no web link (file:): only http and https are kept: J4 not added", line
    ok(home, "track.py", "add", "J5", "Acme", "Backend Developer", "https://acme.example/5")
    found = write(home, "found.json", {"companies": [{"name": "Acme", "jobs": [
        {"id": "J6", "title": "Backend Developer", "url": env_uri},
        {"id": "J7", "title": "Backend Developer", "url": "https://acme.example/7", "apply_url": "javascript:x()"}]}]})
    out = ok(home, "track.py", "add", "--file", found)
    assert "add --file: left out, url= is no web link (file:): only http and https are kept: J6" in out, out
    assert "left out: apply_url= is no web link (javascript:): only http and https are kept (J7)" in out, out
    got = rows(home)
    assert "J4" not in got and "J6" not in got and got["J5"]["url"] == "https://acme.example/5", got.keys()
    # rows() gives a job with no apply link its own link as one.
    assert got["J7"]["url"] == "https://acme.example/7" == got["J7"].get("apply_url", got["J7"]["url"]), got["J7"]
    fit = {"id": "J8", "title": "Backend Developer", "action": "apply", "open": "yes", "read": "full", "gaps": [],
           "must_haves": ["Java"], "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}],
           "platform": "Greenhouse", "apply_url": env_uri, "answers": [], "needs": []}
    journal = write(home, "journal.jsonl", "".join(json.dumps(line) + "\n" for line in (
        {"type": "started", "agentId": "f1", "label": "prep-fit:Acme"},
        {"type": "result", "agentId": "f1", "result": {"jobs": [fit]}})))
    out = ok(home, "track.py", "sync", journal)
    assert "J8: apply_url= is no web link (file:): only http and https are kept: the prep keeps none" in out, out
    st = jobstore.open(oc.env_of(home))
    prep = st.held_prep(next(j for j in st.jobs("all") if j["id"] == "J8"), True) or {}
    assert prep.get("grade") and not prep.get("apply_url"), prep

    # collect_postings.py: a board's posting whose link has another scheme is never tracked.
    write(home, "src/greenhouse-acme.json", {"jobs": [
        {"title": "Backend Engineer", "location": {"name": "Rome, Italy"}, "first_published": DAY(1) + "T08:00:00Z",
         "absolute_url": u} for u in (oc.gh(1), env_uri, "ftp://127.0.0.1/2")]})
    ok(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme", "employer=Acme")
    out, new = collect(home)
    assert new == {oc.gh(1)}, out
    assert "left out: 2 posting(s) whose link is no web link (file:, ftp:): only http and https are tracked" in out, out
    assert not any(str(j.get("url")).startswith(("file:", "ftp:")) for j in rows(home).values() if j["id"] != "J1")


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    globals()[oc.CASE]()
