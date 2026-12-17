"""The offer check (offers.py, 0.102.0) on made-up postings and made-up homes; run by tests/run.sh.

    python -I tests/offer_cases.py <scripts folder> <empty work folder> <case> [old|new]

Pairs of postings: 4 employers x 4 teams, each in the KINDS below. The sentences are made up and cleaner than real
ads: the cases prove the rules, not the limits HI and LO.
"""
import collections
import contextlib
import datetime
import io
import json
import os
import shutil
import subprocess
import sys

SCRIPTS, WORK, CASE = sys.argv[1:4]
LAYOUT = sys.argv[4] if len(sys.argv) > 4 else "old"
sys.dont_write_bytecode = True
sys.path.insert(0, SCRIPTS)
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import newlayout  # noqa: E402
import offers  # noqa: E402

TODAY = datetime.date.today()
DAY = lambda back: (TODAY - datetime.timedelta(days=back)).isoformat()  # noqa: E731
ABOUT = {
    "Acme": ("Acme builds planning software for hospitals in nine countries and employs four hundred people.",
             "We offer a yearly learning budget, thirty days of holiday and a pension plan.",
             "Acme welcomes applications from everyone, whatever their background or age."),
    "Globex": ("Globex runs the payment network behind two thousand small shops across southern Europe.",
               "Our people choose their own laptop and get a meal card and private health cover.",
               "Globex is an equal opportunity employer and adapts interviews on request."),
    "Initech": ("Initech makes the invoicing suite that accountants open first thing every morning.",
                "You get a transport pass, flexible hours and two volunteering days a year.",
                "Initech answers every candidate within ten working days of the last talk."),
    "Umbrella": ("Umbrella supplies weather data to farms, airlines and insurers from its own stations.",
                 "The package holds a bonus, a home office allowance and lunch on Thursdays.",
                 "Umbrella decides on skills alone and publishes its hiring steps in advance."),
}
TEAMS = {
    "Payments": ("settle card transactions with acquiring banks before midnight",
                 "reconcile ledgers against the files our partners upload",
                 "guard refunds and chargebacks with clear audit trails",
                 "replace a batch importer by an event stream on Kafka",
                 "5 years of Java and Spring in production", "Solid PostgreSQL modelling and query tuning",
                 "Practical knowledge of PCI DSS audits", "Calm on-call handling of money incidents"),
    "Search": ("rank product listings with relevance signals collected from shoppers",
               "shard indexes so that a launch day never slows queries",
               "measure click quality through controlled interleaving tests",
               "tune analyzers for seven languages with linguists nearby",
               "4 years around Elasticsearch or Lucene internals", "Fluent Kotlin plus some Python for notebooks",
               "Feeling for statistics and offline evaluation", "Patience when explaining ranking to merchants"),
    "Identity": ("issue login tokens for every app and partner portal",
                 "retire the homemade session store in favour of Keycloak",
                 "review threat models together with the security guild",
                 "automate key rotation across all our environments",
                 "6 years building OAuth and SAML integrations", "Go or Rust for low latency gateways",
                 "Understanding of hardware tokens and passkeys", "Clear written guidance for client teams"),
    "Logistics": ("plan delivery routes under tight driver time windows",
                  "forecast depot load using weather and holiday calendars",
                  "connect handheld scanners to the dispatch board",
                  "simulate truck fleets before a new city opens",
                  "3 years of C++ or Scala for optimisation work", "Experience with constraint solvers",
                  "Knowledge of geospatial data formats", "Readiness to ride along with drivers twice a year"),
}
ITALIAN = ("Cerchiamo una persona per il nostro gruppo che lavora con calma e attenzione ogni giorno.",
           "Il lavoro si svolge con colleghi di tre sedi e una parte della settimana da casa.",
           "Offriamo un contratto stabile e una formazione continua per chi vuole crescere con noi.")


def ad(employer, team, change=""):
    """A posting's text. change: "line" one line differs, "light", "heavy" (a third rewritten), "short", "rewritten",
    "copy" (a recruiter's, without the employer's own lines), "italian"."""
    duties, asks = list(TEAMS[team][:4]), list(TEAMS[team][4:])
    about, offer, fair = ABOUT[employer]
    if change == "italian":
        facts = [w for a in asks for w in a.replace(",", "").split() if w.lower() in offers.TECH or w.isdigit()]
        return "\n".join(ITALIAN + ("Requisiti con esperienza di " + " e di ".join(facts),
                                    "Per candidarsi basta inviare il curriculum dal nostro sito con una breve nota."))
    if change == "rewritten":
        return "\n".join((about, "A newly shaped position awaits somebody curious enough to own hard problems.",
                          "Expect mentoring sessions, quarterly demos, honest retrospectives plus plenty of focus.",
                          "Colleagues describe daily work as quiet, deliberate, occasionally messy yet always useful.",
                          "Bring stories about systems you kept alive, documents you wrote, juniors you helped.",
                          offer, fair))
    if change == "line":
        duties[0] = "own the reporting screens that colleagues use each week"
    if change == "light":
        duties[1] = "check " + duties[1]
    if change == "heavy":
        duties[0], duties[1] = ("host workshops where analysts challenge roadmaps every spring",
                                "prepare migration manuals nobody needs to read twice")
        asks[0] = "Background in distributed systems gained anywhere"
    lines = [f"In this role you will {duties[0]}.", f"You will also {duties[1]}.", f"Each quarter you {duties[2]}.",
             f"Next year the team wants to {duties[3]}.", "Requirements:"] + [f"- {a}" for a in asks]
    if change == "short":
        return "\n".join(lines)
    if change == "copy":
        return "\n".join(["Our client is hiring through us, send your file today."] + lines)
    return "\n".join([about] + lines + ["Benefits:", offer, fair])


# kind: (the answers allowed against a job applied to, how the new posting differs from it)
KINDS = {
    "the same number on another site": ({"same"}, {"number": "same", "text": ""}),
    "the same number, another place": ({"place"}, {"number": "same", "place": "Milan, Italy"}),
    "the same number, all else differs": ({"same"}, {"number": "same", "other": True, "title": "Night Porter",
                                                     "employer": "Hooli"}),
    "the employer's number, another title": ({"unsure"}, {"same_req": True, "other": True, "title": "Night Porter"}),
    "the employer's number, another employer": ({"new"}, {"same_req": True, "other": True, "title": "Night Porter",
                                                          "employer": "Hooli"}),
    "posted again, a new number": ({"same"}, {"number": "new"}),
    "renamed": ({"unsure"}, {"title": "Platform Developer"}),
    "shortened": ({"same"}, {"change": "short"}),
    "a light edit": ({"same"}, {"change": "light"}),
    "a heavy edit": ({"same", "unsure"}, {"change": "heavy"}),
    "rewritten": ({"unsure"}, {"change": "rewritten"}),
    "a recruiter's copy": ({"unsure"}, {"change": "copy", "employer": "Vandelay Recruiting"}),
    "translated": ({"unsure"}, {"change": "italian", "title": "Sviluppatore"}),
    "no text": ({"unsure"}, {"text": ""}),
    "a summary": ({"unsure"}, {"text": "We look for an engineer. Apply on our site."}),
    "another level": ({"unsure"}, {"title": "Staff Backend Engineer"}),
    "one role, another place": ({"place"}, {"place": "Milan, Italy"}),
    "the place in the title": ({"place"}, {"place": "Milan, Italy", "title": "Backend Engineer - Milan (Hybrid)"}),
    "another team, both listed on one system": ({"new"}, {"other": True, "listed": True, "number": "new"}),
    "another team, listed on two sites": ({"unsure"}, {"other": True, "listed": True}),
    "another team, the old ad gone": ({"unsure"}, {"other": True}),
    "another team and place": ({"new"}, {"other": True, "place": "Milan, Italy"}),
    "one line differs, the team named": ({"unsure"}, {"change": "line", "team": "Reporting"}),
    "one line differs, the employer's job number": ({"unsure"}, {"change": "line", "req": True}),
    "one line differs, two numbers listed at once": ({"unsure"}, {"change": "line", "number": "new", "listed": True}),
    "one line differs, neither": ({"same"}, {"change": "line"}),  # the known limit: nothing tells them apart
    "the same title at another employer": ({"new"}, {"other": True, "employer": "Hooli"}),
}


def env_of(home):
    return jsenv.load(os.path.join(home, "job-search.env"))


def make_home(jobs, extra=""):
    """A made-up home: jobs [(employer, row)], each row's text in its "_text"."""
    home = os.path.join(WORK, "h")
    for folder in ("apply/postings", "career-records", "job-applications", "cenk"):
        os.makedirs(os.path.join(home, folder), exist_ok=True)

    def write(path, data):
        with open(os.path.join(home, path), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    companies = {}
    for employer, row in jobs:
        row = dict(row)
        text = row.pop("_text", "")
        if text:
            write(f"apply/postings/{row['id']}.md", f"# Job description: {employer} - {row['title']}\n\n- **Source:** "
                  f"{row.get('url')}\n- **Fetched:** 1 Dec 2026 (the posting can change)\n\n{text}\n")
        companies.setdefault(employer, {"name": employer, "verdict": "allow", "jobs": []})["jobs"].append(row)
    write("apply/targets.json", {"companies": list(companies.values())})
    write("apply/pipeline.json", {})
    write("apply/logins.json", {"logins": []})
    write("apply/questions.json", {"questions": {}})
    write("apply/searches.json", {"searches": []})
    write("apply/employer-checks.json", {"employers": {}})
    write("career-records/career.json", {"meta": {"name": "Jane Doe"}, "facts": [], "form_answers": {}})
    write("cenk/profile.json", {"schema": 1, "person": {"first_name": "Jane", "last_name": "Doe"}})
    write("job-search.env", f"JOB_SEARCH_HOME={home}\nTRACKER=apply/targets.json\nPIPELINE=apply/pipeline.json\n"
          "LOGINS=apply/logins.json\nQUESTIONS=apply/questions.json\nSEARCHES=apply/searches.json\n"
          "EMPLOYER_CHECKS=apply/employer-checks.json\nMASTER_RECORD=career-records/career.json\n"
          f"APPLICATIONS_DIR=job-applications\nPOSTINGS_DIR=apply/postings\n{extra}")
    if LAYOUT == "new":
        env = env_of(home)
        target = os.path.join(WORK, "new")
        shutil.rmtree(target, ignore_errors=True)
        newlayout.convert(jobstore.open(env, layout="old"), target)
        for name in ("targets.json", "pipeline.json"):
            os.remove(os.path.join(home, "apply", name))
        shutil.copytree(target, os.path.join(home, "apply"), dirs_exist_ok=True)
    return home


def script(home, name, *args):
    """(exit code, stdout, stderr) of a script on the home; the web is a closed local port."""
    dead = "http://127.0.0.1:9"
    env = dict(os.environ, CENK_HOME=os.path.join(home, "cenk"), JOB_SEARCH_ENV=os.path.join(home, "job-search.env"),
               HTTP_PROXY=dead, HTTPS_PROXY=dead, http_proxy=dead, https_proxy=dead, NO_PROXY="", no_proxy="")
    res = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(SCRIPTS, name), *args, "--env",
                          os.path.join(home, "job-search.env")], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", env=env, cwd=home)
    return res.returncode, res.stdout, res.stderr


def rows(home):
    return {j["id"]: j for j in jobstore.open(env_of(home)).jobs("all")}


def read(home, *path):
    with open(os.path.join(home, *path), encoding="utf-8") as fh:
        return fh.read()


def held(home):
    return json.loads(read(home, "apply", "offers.json"))["jobs"]


def questions(home):
    return json.loads(read(home, "apply", "questions.json"))["questions"]


def gh(n):
    return f"https://boards.greenhouse.io/acme/jobs/{n}"


def job(job_id, title, status="pending", url="", text="", prep=None, **more):
    row = {"id": job_id, "title": title, "url": url or f"https://example.com/{job_id}", "status": status,
           "location": "Rome, Italy", "_text": text, **more}
    if prep is not None or status in ("pending", "to-apply"):
        row["prep"] = {"title": title, "action": "apply", "grade": "high", "open": "yes", "read": "full", "gaps": [],
                       "must_haves": ["Java"], "requirements": [], "answers": [], **(prep or {})}
    if status == "submitted":
        row.setdefault("applied", DAY(60))
    return row


# --- the comparison ---------------------------------------------------------------------------------------------------
def pairs():
    """Every kind of pair, 16 of each, against a job applied to: the answer is one the rules allow, a repeat is never
    "new", and the one wrong "same" is two teams whose ads differ in one line with nothing else to tell them apart."""
    wrong, seen = [], collections.Counter()
    teams = list(TEAMS)
    number = 100000
    for employer in ABOUT:
        # The employer's other ads, so that its own sentences are known to be repeated.
        others = [(employer, job(f"B{i}", f"{t} Analyst", "skipped", text="\n".join(
            [*ABOUT[employer], f"Work on {t} data with four analysts, two designers and one very patient planner."])))
            for i, t in enumerate(teams)]
        for team in teams:
            number += 10
            old_job = job("R1", "Backend Engineer", "submitted", gh(number), ad(employer, team))
            env = env_of(make_home(others + [(employer, old_job)]))
            for kind, (allowed, how) in KINDS.items():
                book = offers.Offers(env)
                old = book.posts["R1"]
                old.first, old.last = DAY(90), DAY(0) if how.get("listed") else DAY(30)
                source = teams[(teams.index(team) + 1) % 4] if how.get("other") else team
                name = how.get("employer", employer)
                text = how["text"] if "text" in how else ad(employer, source, how.get("change", ""))
                link = gh(number) if how.get("number") == "same" else gh(number + 5) if how.get("number") == "new" \
                    else f"https://www.linkedin.com/jobs/view/{number}77/"
                numbers = []
                if "team" in how:
                    old.team = team
                if how.get("req"):
                    old.numbers.add("req:r-1")
                    numbers = ["req:r-2"]
                if how.get("same_req"):
                    old.numbers.add("req:r-1")
                    numbers = ["req:r-1"]
                new = offers.Post("N1", name, how.get("title", "Backend Engineer"), how.get("place", "Rome, Italy"),
                                  [link], text=text, held={"first": DAY(0), "last": DAY(0), "team": how.get("team", ""),
                                                           "numbers": numbers})
                book.add(new)
                answer, found, why = book.against_sent(new)
                seen[kind, answer] += 1
                if answer not in allowed:
                    wrong.append((employer, team, kind, answer, why, found and found.id))
    assert not wrong, (len(wrong), wrong[:6])
    assert sum(seen.values()) == len(KINDS) * 16, seen


def no_text():
    """A job applied to with no text: another title is no question; the same title is, in another place too; the
    requirement lines its fit check kept stand for the text."""
    asks = [{"text": t, "place": "must"} for t in TEAMS["Identity"][4:]] + [{"text": TEAMS["Identity"][1]}]
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted")),
                      ("Globex", job("R2", "Backend Engineer", "submitted", prep={"requirements": asks}))])
    book = offers.Offers(env_of(home))

    def told(employer, title, place, team):
        post = offers.Post("N", employer, title, place, ["https://example.com/n"], text=ad(employer or "Acme", team))
        return book.against_sent(post)[0]
    assert told("Acme", "Data Analyst", "Rome, Italy", "Search") == "new"
    assert told("Acme", "Backend Engineer", "Rome, Italy", "Search") == "unsure"
    assert told("Acme", "Backend Engineer", "Milan, Italy", "Search") == "unsure"
    assert told("Acme", "Backend Software Engineer", "Rome, Italy", "Search") == "unsure"
    assert told("Globex", "Backend Engineer", "Rome, Italy", "Identity") == "same"
    assert told("Globex", "Backend Engineer", "Milan, Italy", "Search") == "unsure"  # lines alone prove no other job
    assert told("Globex", "Data Analyst", "Rome, Italy", "Search") == "new"
    assert told("Globex", "Backend Engineer", "Rome, Italy", "Search") == "unsure"
    assert told("Acme", "Backend Engineer - Milan (Hybrid)", "Milan, Italy", "Search") == "unsure"
    assert told("Acme", "Senior Backend Engineer", "Rome, Italy", "Search") == "unsure"
    assert told("", "Backend Engineer", "Rome, Italy", "Search") == "unsure"  # no employer named


def shapes():
    """The traps of real ads: one ad in three cities repeats itself; a country alone is no other city; few
    technologies in another language; two numbers of a department are no job's."""
    home = make_home([("Acme", job("R1", "Backend Engineer Rome", "submitted", text=ad("Acme", "Payments")
                                   + "\nYou sit in our Rome office beside the river.")),
                      ("Acme", job("B2", "Backend Engineer Turin", "skipped", text=ad("Acme", "Payments")
                                   + "\nYou sit in our Turin office beside the arcades.")),
                      ("Globex", job("R3", "Product Manager", "submitted", text=ad("Globex", "Logistics")
                                     .replace("C++ or Scala", "planning")))])
    book = offers.Offers(env_of(home))

    def told(*post, **more):
        return book.against_sent(offers.Post("N", *post, **more))[0]
    text = ad("Acme", "Payments") + "\nYou sit in our Milan office beside the canal."
    assert told("Acme", "Backend Engineer Milan", "Milan, Italy", text=text) in ("place", "unsure")
    assert told("Acme", "Backend Engineer Rome", "Italy", text=ad("Acme", "Payments", "rewritten")) == "unsure"
    assert told("Globex", "Responsabile di prodotto", "Rome, Italy",
                text=ad("Globex", "Logistics", "italian")) == "unsure"
    assert offers.numbers_of(["https://acme.example/careers?gh_jid=4567890"]) == offers.numbers_of([gh(4567890)])
    for link in ("https://acme.example/careers?jobId=1234567", "https://acme.example/career?career_job_req_id=1234567",
                 "https://acme.example/jobs?positionId=1234567"):
        assert len(offers.numbers_of([link])) == 1, link
    assert not offers.places_differ("Italy, Rome", "Rome, Italy")
    assert offers.places_differ("Italy, Milan", "Rome, Italy")
    book.posts["R1"].numbers.add("page:linkedin:111111111")
    assert "111111111 (R1)" in book.sent_numbers(offers.Post("N9", "Acme", "Cook"))
    for link in ("https://acme.example/careers?department=10001", "https://jobs.example/company/acme-12345"):
        assert offers.numbers_of([link]) == set(), link


def alike():
    """The limits of the comparison: the employer's repeated sentences do not count, yet an ad alike only with them is a
    question; 60 to 79% is a question; a run checks one job of an offer; what lifts a fit skip."""
    things = ("garden library kitchen workshop archive terrace cellar attic studio orchard lunch bikes lockers music "
              "visits coffee plants lamps chairs maps stairs windows").split()
    house = "\n".join("We share " + " ".join(things[n:] + things[:n:-2]) + "." for n in range(10)) + "\n" + "\n".join(
        " ".join(things[i * k % 22] for i in range(1, 22)) + "." for k in (3, 5, 7, 9, 13, 15, 17, 19))
    roles = ["You keep the night trains moving, calling drivers, depots and signal boxes until the first morning "
             "service.\nA late freight wagon means new slots for eleven stations before anyone wakes up.",
             "You teach new bakers to fold croissant dough, judge an oven by smell and order flour for nine small "
             "shops.\nOn Fridays a tasting table opens where children pick their favourite tart."]
    words = "amber birch cedar delta ember fjord grove heron inlet jetty".split()
    lines = [f"The {w} crew of {w} street repairs {w} boats with {w} paint and tools." for w in words]
    other = [f"A {w} reader for {w} letters sorts {w} mail by {w} date each day." for w in reversed(words)]
    licence = "We ask for a valid forklift licence, two references and a clean driving record from the last five years."
    skipped = {"location": "Rome, Italy", "reason": "fit-hard", "note": "fit: a hard gap"}
    home = make_home([
        ("Acme", job("R1", "Planner", "submitted", text=house + "\n" + roles[0])),
        ("Acme", job("B2", "Cook", "skipped", text=house + "\nYou cook.")),
        ("Globex", job("R3", "Painter", "submitted", text="\n".join(lines))),
        ("Hooli", job("S4", "Driver", "skipped", text=licence * 3, prep={"gaps": [{"kind": "relocation", "text": "x"}]},
                      **skipped)),
        ("Initech", job("S5", "Clerk", "skipped", text=licence * 3, prep={}, **dict(
            skipped, reason="fit-cut-apply-fits", note="fit: not a high fit (APPLY_FITS=high): Go"))),
        ("Umbrella", job("S6", "Guard", "skipped", text=licence * 3, prep={}, **skipped))],
        extra="APPLY_FITS=normal\n")
    book = offers.Offers(env_of(home))

    def post(i, employer, title, text, place="Rome, Italy"):
        new = offers.Post(i, employer, title, place, text=text)
        book.add(new)
        return new
    planner = post("N1", "Acme", "Planner", house + "\n" + roles[1])
    told = book.alike(book.posts["R1"], planner), book.one_text(book.posts["R1"], planner)
    assert told[0] < offers.LO and told[1], (told, len(book.said_elsewhere(book.posts["R1"], planner)))
    assert book.against_sent(planner)[0] == "unsure"
    painter = post("N2", "Globex", "Painter", "\n".join(lines[:7] + other[:3]))
    assert offers.LO <= book.alike(book.posts["R3"], painter) < offers.HI, book.alike(book.posts["R3"], painter)
    assert book.against_sent(painter)[0] == "unsure"
    assert not book.repeat_of(post("N3", "Hooli", "Driver", licence * 3, "Milan, Italy"))
    assert not book.repeat_of(post("N4", "Initech", "Clerk", licence * 3))
    assert "skipped for fit" in book.repeat_of(post("N5", "Umbrella", "Guard", licence * 3))
    assert "skipped for fit" in book.repeat_of(post("N6", "Umbrella", "Guard", licence * 3, "Milan, Italy"))
    assert book.twin_of(book.posts["N6"], ["N5"]) == "N5" and not book.twin_of(book.posts["N6"], ["N4"])


def sent_twice():
    """Two real ways an offer was applied to twice: the second posting came from another source, and only the apply
    link named the board's number; the old title was another one, or the employer's name had an accent and a legal
    form. The same number stops it whatever the title and the name; so does a link learned later."""
    cafe = "Caf" + chr(0xe9) + " Acme S.p.A."
    home = make_home([
        ("Acme", job("R1", "Java Developer", "submitted", "https://www.linkedin.com/jobs/view/111111111/",
                     ad("Acme", "Payments"), prep={"apply_url": gh(4567890)})),
        ("Acme", job("J2", "Platform Specialist", url="https://www.indeed.com/viewjob?jk=abc1234567890def",
                     text=ad("Acme", "Search"), prep={"apply_url": gh(4567890) + "?gh_src=feed"})),
        (cafe, job("R3", "Backend Engineer", "submitted", gh(5550001))),
        ("CAFE ACME", job("J4", "Backend Engineer", url="https://feed.example/a", apply_url=gh(5550001))),
        ("Quite Another Name", job("J5", "Backend Engineer", url="https://feed.example/b", apply_url=gh(5550001))),
        ("CAFE ACME", job("J6", "Backend Engineer", url="https://feed.example/c", text=ad("Acme", "Search"))),
        ("Acme", job("J7", "Night Porter", url="https://feed.example/d", text=ad("Acme", "Logistics")))])
    code, out, err = script(home, "track.py", "brief", "J2", "J4", "J5", "J6")
    assert code == 1 and "==" not in out, (out, err)
    for line in ("J2 is the same offer as R1", "J4 is the same offer as R3", "J5 is the same offer as R3",
                 "J6 may be the same offer as R3"):
        assert line in err, (line, err)
    code, out, err = script(home, "track.py", "set", "J7", "pending", "", "apply_url=" + gh(4567890))
    assert not code and "J7 is the same offer as R1" in out and "track.py end J7 repost R1" in out, (out, err)


def again():
    """The person's yes to apply again to a reposted role: this job alone goes on, the next search and sync keep it,
    and the sent row holds repeat_of; a third posting is refused again. The question has the same choice."""
    text = ad("Acme", "Payments")
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", gh(4567890), text)),
                      ("Acme", job("J2", "Backend Engineer", text=text)),
                      ("Acme", job("J3", "Backend Engineer", text=text)),
                      ("Globex", job("R4", "Analyst", "submitted")), ("Globex", job("J5", "Analyst"))])
    assert script(home, "track.py", "brief", "J2")[0] == 1
    code, out, err = script(home, "offers.py", "answer", "J2", "again", "R1")
    assert not code and "applied to again after R1" in out, (out, err)
    book = offers.Offers(env_of(home))
    assert not book.repeat_of(book.posts["J2"], carried=True) and book.repeat_of(book.posts["J3"], carried=True)
    code, out, err = script(home, "track.py", "brief", "J2", "--out", os.path.join(home, "briefs"))
    assert not code and os.path.exists(os.path.join(home, "briefs", "J2.txt")), (out, err)
    code, out, err = script(home, "track.py", "sent", "J2", "cv=Backend", "letter=none")
    assert not code and rows(home)["J2"].get("repeat_of") == "R1", (rows(home)["J2"], err)
    assert "dupes:" not in script(home, "records.py", "check")[1]
    code, out, err = script(home, "track.py", "brief", "J3")
    assert code == 1 and "J3 is the same offer as" in err, err
    assert script(home, "track.py", "brief", "J5")[0] == 1
    (qid, q), = questions(home).items()
    assert [o["value"] for o in q["options"]] == ["apply", "again", "skip"], q
    code, out, err = script(home, "questions.py", "answer", qid, "again")
    assert not code and held(home)["J5"]["again"] == ["R4"] and rows(home)["J5"]["status"] == "pending", (out, err)
    assert not script(home, "track.py", "brief", "J5")[0]


def broken():
    """What cannot be read stops the check before sending in one line, never a silent send: PIPELINE, the offers
    file's shape; a text that could not be fetched is said and tried again."""
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted")), ("Acme", job("J2", "Backend Engineer")),
                      ("Acme", job("J3", "Night Porter"))])
    for wrong in ('{"jobs": []}', '{"jobs": {"J3": []}}', '{"jobs": {"J3": {"numbers": 5}}}'):
        with open(os.path.join(home, "apply", "offers.json"), "w", encoding="utf-8") as fh:
            fh.write(wrong)
        code, out, err = script(home, "track.py", "brief", "J3")
        assert code == 1 and "another shape" in err and "Traceback" not in err, (wrong, err)
        # An application already sent is recorded whatever the offers file holds.
        assert not script(home, "track.py", "set", "R1", "submitted", "", "apply_url=" + gh(4567890))[0], wrong
    with open(os.path.join(home, "apply", "offers.json"), "w", encoding="utf-8") as fh:
        fh.write('{"jobs": {"J3": {"again": [5]}}}')
    assert offers.again_of(env_of(home), "J3") == ""
    os.remove(os.path.join(home, "apply", "offers.json"))
    if LAYOUT == "old":
        with open(os.path.join(home, "apply", "pipeline.json"), "w", encoding="utf-8") as fh:
            fh.write('{"J')
        code, out, err = script(home, "track.py", "brief", "J3")
        assert code == 1 and "== J3" not in out and "Traceback" not in err, (out, err)
        with open(os.path.join(home, "apply", "pipeline.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
    os.environ.update({k: "http://127.0.0.1:9" for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")},
                      NO_PROXY="", no_proxy="", CENK_HOME=os.path.join(home, "cenk"))
    seen = io.StringIO()
    with contextlib.redirect_stdout(seen):
        ends, waits = offers.settle(env_of(home), ["J2"])
    assert not ends and "J2" in waits and "text not read: J2, R1" in seen.getvalue(), (ends, waits, seen.getvalue())
    assert not any(r.get("fetched") for r in held(home).values()), held(home)


def fetched():
    """settle reads a missing text once, and the text decides: no question."""
    text = ad("Acme", "Payments")
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", text=text)),
                      ("Acme", job("J2", "Backend Engineer"))])
    calls = []

    def run(command, **more):
        calls.append(command)
        with open(os.path.join(home, "apply", "postings", "J2.md"), "w", encoding="utf-8") as fh:
            fh.write(f"# Job description: Acme - Backend Engineer\n\n- **Source:** x\n- **Fetched:** x\n\n{text}\n")
        return subprocess.CompletedProcess(command, 0, f"J2 saved {len(text)} chars -> postings\n", "")
    real, offers.subprocess.run = subprocess.run, run
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            ends, waits = offers.settle(env_of(home), ["J2"])
    finally:
        offers.subprocess.run = real
    assert ends["J2"][:2] == ("repost", "R1") and not waits and len(calls) == 1, (ends, waits, calls)
    assert held(home)["J2"]["fetched"] == DAY(0) and not questions(home), held(home)


def first_seen():
    """The first day a job was seen: the earlier of its first history row and the day it was sent."""
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", applied="2026-10-01",
                                   history=[{"date": "2026-10-20", "status": "submitted", "note": "sent"}])),
                      ("Acme", job("J2", "Analyst", history=[{"date": "2026-10-10", "status": "found", "note": ""}]))])
    book = offers.Offers(env_of(home))
    assert [offers.found_day(book.posts[i]) for i in ("R1", "J2")] == ["2026-10-01", "2026-10-10"]


def parts():
    """The small readings: numbers of links and boards, places, teams."""
    assert offers.numbers_of([gh(4567890), "https://acme.example/careers", None]) == {"greenhouse:4567890"}
    assert offers.numbers_of(["https://acme.example/careers/job/1234567?utm_source=x"]) == \
        {"page:acme.example/careers/job/1234567"}
    assert offers.numbers_of(["https://acme.example/2026/jobs"]) == set()
    assert offers.board_numbers("greenhouse", {"internal_job_id": 12, "requisition_id": " R-7 ", "departments": [
        {"name": "Data"}]}) == (["greenhouse-job:12", "req:r-7"], "Data")
    assert offers.board_numbers("greenhouse", {"requisition_id": "See opening"}) == ([], "")
    assert offers.board_numbers("ashby", {"team": "Core", "department": "R&D"}) == ([], "Core")
    assert offers.board_numbers("lever", {"categories": {"department": "R&D"}}) == ([], "R&D")
    assert offers.places_differ("Roma, Italia", "Milan, Italy") and not offers.places_differ("Roma", "Rome, Italy")
    assert not offers.places_differ("Remote - Italy", "Rome, Italy") and not offers.places_differ("", "Rome")
    assert offers.teams_differ("Payments", "Search") and not offers.teams_differ("Payments", "Payments Core")


# --- the check before sending -----------------------------------------------------------------------------------------
def before_sending():
    """No offers.json: the records alone refuse a job applied to, the same job number known from the form's link only,
    and the same number on the row; one that may be the same asks once and waits; the answer decides."""
    home = make_home([
        ("Acme", job("R1", "Backend Engineer", "submitted", gh(4567890))),
        ("Acme", job("J2", "Developer, Payments", prep={"apply_url": gh(4567890) + "?gh_src=x"})),
        ("Acme", job("J3", "Platform Developer", url=gh(4567890))),
        ("Acme", job("J4", "Backend Engineer", text=ad("Acme", "Search"))),
        ("Acme", job("J5", "Data Analyst", text=ad("Acme", "Logistics"))),
        ("Acme", job("J6", "Backend Engineer", text=ad("Acme", "Identity")))])
    out_dir = os.path.join(home, "briefs")
    os.makedirs(out_dir)
    with open(os.path.join(out_dir, "J2.txt"), "w", encoding="utf-8") as fh:
        fh.write("an earlier brief")
    code, out, err = script(home, "track.py", "brief", "R1", "J2", "J3", "J4", "J5", "--out", out_dir)
    assert code == 1 and os.listdir(out_dir) == ["J5.txt"], (code, out, err, os.listdir(out_dir))
    assert f"no brief: R1 (applied {DAY(60)}) already" in err and "J2 is the same offer as R1" in err, err
    assert "J3 is the same offer as R1" in err and "J4 may be the same offer as R1" in err and "asked (job-j4" in err, \
        err
    assert "applied before, job numbers: 4567890 (R1) (" in read(out_dir, "J5.txt"), read(out_dir, "J5.txt")
    asked = questions(home)
    assert len(asked) == 1, asked
    qid, q = next(iter(asked.items()))
    assert q["same_as"] == "R1" and q["jobs"] == ["J4"] and gh(4567890) in q["detail"] and "/J4" in q["detail"], q
    assert rows(home)["J4"]["status"] == "needs-person", rows(home)["J4"]
    script(home, "track.py", "brief", "J4", "J6")  # J4 again: no second question, no second wait
    asked = questions(home)
    waits = [h for h in jobstore.open(env_of(home)).full(rows(home)["J4"])["history"]
             if h.get("status") == "needs-person"]
    assert len(asked) == 2 and len(waits) == 1, (asked, waits)
    six = next(i for i, x in asked.items() if x["jobs"] == ["J6"])
    code, out, err = script(home, "questions.py", "answer", qid, "apply")
    assert not code and held(home)["J4"]["another"] == ["R1"] and rows(home)["J4"]["status"] == "pending", (out, err)
    code, out, err = script(home, "questions.py", "answer", six, "skip")
    row = rows(home)["J6"]
    assert not code and (row["status"], row.get("reason"), row.get("reason_detail")) == ("skipped", "repost", "R1"), \
        (row, err)
    code, out, err = script(home, "track.py", "brief", "J4")
    assert not code and "== J4" in out, (out, err)
    code, out, err = script(home, "offers.py", "answer", "J2", "another", "R1")  # "send it anyway", in the chat
    assert not code, err
    code, out, err = script(home, "track.py", "brief", "J2")
    assert not code and "job numbers" not in out, (out, err)
    # Known only through an unsent job of the sent one's offer (OFFERS): no rule on the pair itself, so one question,
    # never a refusal (0.106.0, decided 17 Dec 2026).
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", text=ad("Acme", "Payments"))),
                      ("Acme", job("J8", "Data Clerk", "found", text=ad("Acme", "Search"))),
                      ("Acme", job("J9", "Data Clerk", text=ad("Acme", "Search")))])
    with open(os.path.join(home, "apply", "offers.json"), "w", encoding="utf-8") as fh:
        json.dump({"jobs": {"J8": {"offer": "R1"}, "J9": {"offer": "R1"}}}, fh)
    code, out, err = script(home, "track.py", "brief", "J9")
    assert code == 1 and "J9 may be the same offer as R1" in err and "offers file alone" in err and "asked (" in err, \
        (out, err)
    assert [q["jobs"] for q in questions(home).values()] == [["J9"]], questions(home)


def brief_out():
    """A second job of one offer gets no brief while the first one's is out; it does once the first has ended."""
    text = ad("Acme", "Payments")
    home = make_home([("Acme", job("J1", "Backend Engineer", text=text)),
                      ("Acme", job("J2", "Backend Engineer", text=text)),
                      ("Acme", job("J3", "Backend Engineer", text=text, location="Milan, Italy")),
                      ("Acme", job("J4", "Backend Engineer"))])
    assert not script(home, "track.py", "brief", "J2", "J3")[0]  # only looked at: nothing is out
    briefs = os.path.join(home, "briefs")
    assert not script(home, "track.py", "brief", "J1", "--out", briefs)[0]
    code, out, err = script(home, "track.py", "brief", "J1", "J2", "J3", "J4")
    assert "J4 may be the same offer as J1, whose brief is out" in err and not questions(home), err
    assert code == 1 and "== J1" in out and "== J2" not in out and "J2 is the same offer as J1, whose brief is out" \
        in err and "J3 is the same offer as J1" in err, (out, err)
    assert not script(home, "track.py", "brief", "J1")[0]
    script(home, "track.py", "end", "J1", "posting-closed")
    code, out, err = script(home, "track.py", "brief", "J2")
    assert not code and "== J2" in out, (out, err)


def after_fit():
    """track.py sync: a repeat of a job applied to ends (its own form's link tells), two of one offer become one, one
    that may be a repeat waits on a question and leaves the queue; the rest stay."""
    found = lambda i, title, team: ("Acme", job(i, title, "found", text=ad("Acme", team)))  # noqa: E731
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", gh(4567890))),
                      found("J2", "Developer", "Logistics"), found("J3", "Backend Engineer", "Payments"),
                      found("J4", "Site Analyst", "Search"), found("J5", "Site Analyst", "Search")])

    def fit(i, title, url=""):
        return {"id": i, "title": title, "action": "apply", "open": "yes", "read": "full", "gaps": [],
                "must_haves": ["Java"], "requirements": [{"text": "Java", "place": "must", "level": "held"}],
                "platform": "Greenhouse", "apply_url": url or f"https://example.com/{i}", "answers": [], "needs": []}
    journal = os.path.join(home, "journal.jsonl")
    with open(journal, "w", encoding="utf-8") as fh:
        for line in ({"type": "started", "agentId": "f1", "label": "prep-fit:Acme"},
                     {"type": "result", "agentId": "f1", "result": {"jobs": [
                         fit("J2", "Developer", gh(4567890)), fit("J3", "Backend Engineer"),
                         fit("J4", "Site Analyst"), fit("J5", "Site Analyst")]}}):
            fh.write(json.dumps(line) + "\n")
    code, out, err = script(home, "track.py", "sync", journal)
    got = {i: (r["status"], r.get("reason", ""), r.get("reason_detail", "")) for i, r in rows(home).items()}
    assert not code and got["J2"] == ("skipped", "repost", "R1") and got["J3"][0] == "needs-person", (got, out, err)
    assert sorted((got["J4"][0], got["J5"][0])) == ["pending", "skipped"], (got, out)
    assert "same offer, left out: J2" in out and "held: J3 | Acme | the same job as R1 (applied" in out \
        and "queue: 1" in out, out


# --- the search -----------------------------------------------------------------------------------------------------
def search():
    """collect_postings.py: the place before the offer, in the records and in the run; two teams of one title both go
    on; a repeat of a job applied to is named and its text kept; a fit skip holds with no end date until the ad asks
    for something else."""
    note = "fit: a hard gap: stack"

    def skip(i, team, title):
        return "Acme", job(i, title, "skipped", text=ad("Acme", team), reason="fit-hard", note=note,
                           history=[{"date": DAY(200), "status": "skipped", "note": note}],
                           prep={"action": "skip", "reason": "the role needs a licence"})
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", text=ad("Acme", "Payments"))),
                      skip("S1", "Search", "Search Engineer"), skip("S2", "Identity", "Identity Engineer"),
                      ("Acme", job("L1", "Route Engineer", "skipped", text=ad("Acme", "Logistics"), reason="location",
                                   location="Turin, Italy", note="location: Turin"))],
                     extra="PLACES=Rome, Italy\nNOT_PLACES=Turin\nROLE_TERMS=engineer\nLOCATION_CHECKS=0\n")
    board = [("Backend Engineer", "Rome, Italy", ad("Acme", "Payments"), 11, "Payments"),
             ("Search Engineer", "Rome, Italy", ad("Acme", "Search"), 12, "Search"),
             ("Identity Engineer", "Rome, Italy", ad("Acme", "Identity").replace("6 years", "2 years"), 13, "Identity"),
             ("Route Engineer", "Rome, Italy", ad("Acme", "Logistics"), 14, "Logistics"),
             ("Senior Engineer", "Turin, Italy", ad("Globex", "Payments"), 15, "Core"),
             ("Senior Engineer", "Rome, Italy", ad("Globex", "Payments"), 15, "Core"),
             ("Principal Engineer", "Rome, Italy", ad("Initech", "Payments"), 16, "Cards"),
             ("Principal Engineer", "Rome, Italy", ad("Initech", "Search"), 17, "Ranking"),
             ("Lead Engineer", "Rome, Italy", ad("Umbrella", "Identity"), 18, "Access"),
             ("Lead Engineer", "Rome, Italy", ad("Umbrella", "Identity"), 18, "Access")]
    source = os.path.join(home, "src")
    os.makedirs(source)
    with open(os.path.join(source, "greenhouse-acme.json"), "w", encoding="utf-8") as fh:
        json.dump({"jobs": [{"title": t, "location": {"name": p}, "content": text.replace("\n", "<br>"),
                             "updated_at": DAY(0) + "T08:00:00Z", "absolute_url": gh(7000000 + n),
                             "internal_job_id": inner, "departments": [{"name": team}]}
                            for n, (t, p, text, inner, team) in enumerate(board)]}, fh)
    code, out, err = script(home, "searches.py", "add", "Acme jobs", "engineer", "source=greenhouse", "board=acme",
                            "employer=Acme")
    assert not code, err
    file = os.path.join(home, "search.json")
    code, out, err = script(home, "collect_postings.py", "--from", source, "--out", file, "--add", "--list")
    assert not code, (out, err)
    taken = [j for c in json.loads(read(file))["companies"] for j in c["jobs"]]
    links = sorted(int(j["url"].rpartition("/")[2]) - 7000000 for j in taken)
    assert links[:5] == [2, 3, 5, 6, 7] and len(links) == 6 and links[5] in (8, 9), (links, out)
    assert "applied to before: " in out and "repost of R1" in out and "the same job as S1, skipped for fit" in out, out
    by_link = {j["url"]: j for j in rows(home).values()}
    repeat, cards = by_link[gh(7000000)], by_link[gh(7000006)]
    assert (repeat["status"], repeat["reason"], repeat["reason_detail"]) == ("skipped", "repost", "R1"), repeat
    assert "settle card transactions" in read(home, "apply", "postings", repeat["id"] + ".md")
    kept = held(home)
    assert kept[repeat["id"]]["offer"] == "R1" and kept[cards["id"]] == {
        "numbers": ["greenhouse-job:16", "greenhouse:7000006"], "team": "Cards", "first": DAY(0), "last": DAY(0),
        "offer": cards["id"]}, kept


# --- the commands -----------------------------------------------------------------------------------------------------
def commands():
    """build counts and writes only with --apply, keeps the person's word and joins one offer's jobs; show and check
    name and count; a wrong id and a broken file are one line, exit 1."""
    text = ad("Acme", "Payments")
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", gh(4567890), text)),
                      ("Acme", job("J2", "Backend Engineer", text=text)),
                      ("Acme", job("J3", "Backend Engineer", text=ad("Acme", "Search"), url=gh(4567899)))])
    code, out, err = script(home, "offers.py", "build")
    assert not code and "3 jobs, 2 offers; 1 jobs repeat an earlier one; with a job number: 2; with a saved text: 3" \
        in out and not os.path.exists(os.path.join(home, "apply", "offers.json")), (out, err)
    assert not script(home, "offers.py", "answer", "J3", "another", "R1")[0]
    code, out, err = script(home, "offers.py", "build", "--apply")
    kept = held(home)
    assert not code and kept["R1"]["offer"] == kept["J2"]["offer"] != kept["J3"]["offer"] \
        and kept["J3"]["another"] == ["R1"], (kept, err)
    code, out, err = script(home, "offers.py", "show", "J2")
    assert not code and "J2 repeats R1 (applied " in out, out
    assert "J3 repeats no job" in script(home, "offers.py", "show", "J3")[1]
    code, out, err = script(home, "offers.py", "check")
    assert not code and "3 jobs, 3 in the offers file" in out and "its text 1" in out, out
    assert not script(home, "offers.py", "answer", "J3", "same", "R1")[0]  # the later word replaces the earlier
    row = held(home)["J3"]
    assert row["same"] == ["R1"] and not row.get("another") and row["offer"] == kept["R1"]["offer"], row
    assert not script(home, "offers.py", "answer", "J3", "another", "R1")[0]
    row = held(home)["J3"]
    assert row["another"] == ["R1"] and not row.get("same") and row["offer"] == "J3", row
    for wrong in (("show", "X9"), ("answer", "J2", "same", "X")):
        code, out, err = script(home, "offers.py", *wrong)
        assert code and len(err.strip().splitlines()) == 1 and "X" in err, (wrong, err)
    with open(os.path.join(home, "apply", "offers.json"), "w", encoding="utf-8") as fh:
        fh.write("{")
    code, out, err = script(home, "track.py", "brief", "J3")
    assert code == 1 and "offers.json is no valid JSON" in err and "== J3" not in out, (out, err)


def routes():
    """check puts every job the offers file joins to an earlier one in one group, by the rule that joins it today
    (0.106.0; seen 17 Dec 2026: most joins were in no printed group), and counts the open jobs a brief refuses
    that way: a job number, a text 80% alike, through another job of the offer, or the file alone."""
    seen = lambda back: [{"date": DAY(back), "status": "found", "note": ""}]  # noqa: E731
    page = "https://acme.example/careers/job/5000777"
    home = make_home([("Acme", job("R1", "Backend Engineer", "submitted", gh(5000001), ad("Acme", "Payments"),
                                   history=seen(70))),
                      ("Acme", job("J2", "Backend Engineer", url=gh(5000001), apply_url=page, history=seen(20))),
                      ("Acme", job("J3", "Backend Engineer", text=ad("Acme", "Payments"), history=seen(15))),
                      ("Acme", job("J4", "Backend Engineer", url=page, text=ad("Acme", "Search"), history=seen(10))),
                      ("Acme", job("J5", "Data Analyst", text=ad("Acme", "Search"), history=seen(5)))])
    code, out, err = script(home, "offers.py", "build", "--apply")
    kept = held(home)
    assert not code and [kept[i]["offer"] for i in ("J2", "J3", "J4", "J5")] == ["R1", "R1", "R1", "J5"], (kept, out)
    data = json.loads(read(home, "apply", "offers.json"))
    data["jobs"]["J5"]["offer"] = "R1"  # a join no rule makes today
    with open(os.path.join(home, "apply", "offers.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    code, out, err = script(home, "offers.py", "check")
    want = ("jobs the offers file joins to an earlier one: 4, in an offer with a job applied to 4; by the rule that "
            "joins each to its offer's first job: 80% or more alike with the same title 1, no rule joins it today 1, "
            "one job number 1, through another job of its offer 1")
    assert not code and want in out, out
    assert "open jobs not sent that a brief refuses as one offer with a job applied to: 2; by the rule: 80% or more " \
        "alike with the same title 1, one job number 1" in out, out
    assert "a brief asks about instead, one offer with a job applied to in the offers file: 2; by the join: no rule " \
        "joins it today 1, through another job of its offer 1" in out, out
    # A refusal needs a rule on the pair itself; the offers file alone asks once (0.106.0).
    said = "".join(script(home, "track.py", "brief", "J2", "J4", "J5")[1:])
    assert "J2 is the same offer as" in said and "the same job number" in said, said
    for i in ("J4", "J5"):
        assert f"{i} may be the same offer as" in said and f"{i} is the same offer" not in said, said
    asked = {i for q in questions(home).values() for i in q.get("jobs") or []}
    assert asked == {"J4", "J5"}, questions(home)
    print("    4 joins, 4 groups; 2 briefs refused by a rule, 2 asked")


def writers():
    """Two answers written at once, 8 rounds: neither loses the other's row."""
    home = make_home([("Acme", job(f"J{n}", f"Role {n}")) for n in range(17)])
    for k in range(8):
        pair = [subprocess.Popen([sys.executable, "-I", "-B", os.path.join(SCRIPTS, "offers.py"), "answer", f"J{n}",
                                  "another", "J16", "--env", os.path.join(home, "job-search.env")],
                                 env=dict(os.environ, CENK_HOME=os.path.join(home, "cenk")), cwd=home,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for n in (2 * k, 2 * k + 1)]
        said = [p.communicate()[1] for p in pair]
        assert not any(p.returncode for p in pair), said
    assert all(held(home)[f"J{n}"]["another"] == ["J16"] for n in range(16)), held(home)


if __name__ == "__main__":  # fault_cases.py takes its homes and its runner
    os.makedirs(WORK, exist_ok=True)
    globals()[CASE]()
