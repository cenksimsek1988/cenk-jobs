"""What 0.104.0 keeps (every left-out posting, every ad text, each step's result), its week limit and its letters, a
case each, on made-up homes; run by tests/run.sh.

    python -I tests/keep_cases.py <scripts folder> <empty work folder> <case> [old|new]
"""
import datetime
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fault_cases as fc  # noqa: E402  (the same arguments: its homes and its script runner)
from fault_cases import DAY, DOT, DOTLESS, board, collect, home_of, job, load, oc, ok, script, write  # noqa: E402

import collect_postings as cp  # noqa: E402  (the scripts folder is on the path: offer_cases)
import searchterms  # noqa: E402

PLACED = "PLACES=Rome\nROLE_TERMS=engineer\nLOCATION_CHECKS=0\n"
LONG = "In this role you will settle card transactions and reconcile the ledgers our partners upload every day. " * 5


def drops(home):
    path = os.path.join(home, "apply", "drops.jsonl")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8-sig") as fh:
        rows_ = [json.loads(line) for line in fh]
    assert len({r["id"] for r in rows_}) == len(rows_), "a posting twice"
    return {r["title"]: r for r in rows_}


# --- the postings left out at the list --------
def left_out():
    """Each posting a title rule, a search's terms or its places leave out has one line, its first one; a run that
    records nothing writes none; a line older than 90 days goes, and so does one a search takes now."""
    home = home_of(extra=PLACED, rules={"no": "architect", "low": "junior"})
    board(home, [(1, "Solution Architect", "Rome", 1), (2, "Java Engineer", "Rome", 1), (3, "Java Engineer", "Oslo", 1),
                 (4, "Payroll Clerk", "Rome", 1), (5, "Junior Engineer", "Rome", 1)])
    ok(home, "searches.py", "add", "Acme jobs", "engineer, architect", "source=greenhouse", "board=acme",
       "employer=Acme")
    write(home, "apply/drops.jsonl", "\n".join((
        json.dumps({"date": DAY(91), "id": "PX1", "title": "Too old"}),
        json.dumps({"date": DAY(89), "id": "PX2", "title": "Still kept"}),
        json.dumps({"date": DAY(5), "id": cp.job_id(oc.gh(1)), "title": "Solution Architect", "rule": "first seen"}),
        json.dumps({"date": DAY(5), "id": cp.job_id(oc.gh(2)), "title": "Taken now"}), "{cut by a cra")) + "\n")
    before = oc.read(home, "apply", "drops.jsonl")
    ok(home, "collect_postings.py", "--from", os.path.join(home, "src"), "--out", os.path.join(home, "dry.json"))
    assert oc.read(home, "apply", "drops.jsonl") == before, "a run without --add wrote"
    fc.due_again(home, 1, 3)
    out, links = collect(home)
    assert links == {oc.gh(2)}, links
    assert "drops.jsonl: 1 unreadable lines left out" in out, out
    kept = drops(home)
    assert set(kept) == {"Still kept", "Solution Architect", "Java Engineer", "Payroll Clerk", "Junior Engineer"}, kept
    assert kept["Solution Architect"] == {"date": DAY(5), "id": cp.job_id(oc.gh(1)), "title": "Solution Architect",
                                          "rule": "first seen"}, "its first line was written over"
    oslo = kept["Java Engineer"]
    assert oslo["rule"] == "outside the row's places" and "Oslo" in oslo["place"] and oslo["link"] == oc.gh(3), oslo
    assert oslo["date"] == DAY(0) and oslo["posted"] == DAY(1) and oslo["search"] == 1, oslo
    assert oslo["company"] == "Acme", oslo
    assert kept["Payroll Clerk"]["rule"] == "row's terms", kept["Payroll Clerk"]
    low = kept["Junior Engineer"]
    assert low["rule"] == "title rule" and low["word"] == "Junior" and low["why"], low
    # the rule is gone: the search takes the architect, and its line goes
    write(home, "apply/search-rules.json", {"low": "junior"})
    fc.due_again(home, 1, 3)
    _, links = collect(home)
    assert oc.gh(1) in links and "Solution Architect" not in drops(home), (links, set(drops(home)))


# --- the ad texts --------
def texts():
    """A left-out new posting's text is kept from the answer, never over a file that exists; what only a page has is
    read by fetch_jd.py, at most LEFT_TEXTS of them; a LinkedIn page is counted, not read."""
    home = home_of(extra=PLACED)
    cp.ENV = oc.env_of(home)
    folder = cp.postings_dir(cp.ENV)
    new = []
    for n, link in ((1, oc.gh(1)), (2, oc.gh(2)), (3, oc.gh(3)), (4, "https://www.linkedin.com/jobs/view/4000000004"),
                    (5, oc.gh(5))):
        new.append({"id": cp.job_id(link), "url": link, "title": f"Engineer {n}", "company": "Acme"})
    cp.TEXTS.clear()
    cp.TEXTS.update({new[0]["url"]: LONG, new[1]["url"]: LONG})
    write(home, os.path.relpath(os.path.join(folder, new[1]["id"] + ".md"), home), "the person's own copy\n")
    asked = []

    def fake(name, *ids):
        asked.append((name, ids))
        write(home, os.path.relpath(os.path.join(folder, ids[0] + ".md"), home), LONG)
    real, cp.run = cp.run, fake
    try:
        said = cp.left_texts(new, {p["id"] for p in new[:4]})
        assert said == "ad texts of left-out postings: 2 kept, 1 only Chrome reads", said
        assert asked == [("fetch_jd.py", (new[2]["id"], "--posting"))], asked  # 1 from the answer, 2 there, 5 not left
        assert oc.read(folder, new[0]["id"] + ".md").count("settle card transactions") == 5
        assert oc.read(folder, new[1]["id"] + ".md") == "the person's own copy\n"
        os.remove(os.path.join(folder, new[2]["id"] + ".md"))
        said = cp.left_texts(new[2:3], {new[2]["id"]}, live=False)
        assert said == "ad texts of left-out postings: 1 not read" and len(asked) == 1, (said, asked)
        assert cp.left_texts(new[:2], {new[0]["id"]}) == "", "nothing to say"
        many = [{"id": f"PM{n}", "url": oc.gh(1000 + n), "title": "E", "company": "Acme"}
                for n in range(cp.LEFT_TEXTS + 7)]
        said = cp.left_texts(many, {p["id"] for p in many})
        assert len(asked[-1][1]) == cp.LEFT_TEXTS + 1 and said.endswith(f"{cp.LEFT_TEXTS + 6} not read"), said

        def broken(*_):
            raise SystemExit("fetch_jd.py: no answer")
        cp.run = broken
        assert cp.left_texts(new[2:3], {new[2]["id"]}).endswith("1 not read")
    finally:
        cp.run = real


# --- a held step's result --------
def results():
    """A step held reads waiting; a next step makes it passed, a rejection failed; a result the person gives stands;
    no result on a step not held, none but the three words; a cancelled step has none."""
    home = home_of([("Acme", job("A1", "Java Engineer", "submitted")),
                    ("Globex", job("G1", "Java Engineer", "submitted")),
                    ("Initech", job("I1", "Java Engineer", "submitted")),
                    ("Umbrella", job("U1", "Java Engineer", "submitted"))], extra=PLACED)

    def steps(pid):
        return [s.get("result") for s in pipeline(home)[pid]["steps"]]

    def step(pid, *args):
        return ok(home, "track.py", "step", pid, *args)
    step("A1", "add", "name=Screening call", f"date={DAY(9)}")
    assert steps("A1") == [None], "a planned step has no result"
    code, out, err = script(home, "track.py", "step", "A1", "set", "1", "result=passed")
    assert code and "a result is for a held step" in out + err and steps("A1") == [None], (out, err)
    step("A1", "done", "1", DAY(9))
    assert steps("A1") == ["waiting"]
    out = step("A1", "add", "name=Technical interview", f"date={DAY(5)}")
    assert "A1 step 1 Screening call: passed" in out and steps("A1") == ["passed", None], out
    step("A1", "done", "2", DAY(5))
    out = ok(home, "track.py", "outcome", "A1", "rejected", DAY(1))
    assert "A1 step 2 Technical interview: failed" in out and steps("A1") == ["passed", "failed"], out
    # the process goes on after all
    out = step("A1", "add", "name=Final interview", f"date={DAY(-3)}")
    assert "A1 step 2 Technical interview: passed" in out and steps("A1") == ["passed", "passed", None], out
    for bad in (("set", "1", "result=great"), ("add", "name=Task", f"due={DAY(-3)}", "result=passed")):
        code, out, err = script(home, "track.py", "step", "A1", *bad)
        assert code and "Traceback" not in err and "result is" in out + err, (bad, out, err)
    # two held before any answer: the rejection settles the last one, the first one's result was never learned
    for n, back in ((1, 9), (2, 5)):
        step("G1", "add", f"name=Interview {n}", f"date={DAY(back)}")
    step("G1", "done", "1", DAY(9))
    step("G1", "done", "2", DAY(5))
    out = ok(home, "track.py", "outcome", "G1", "rejected", DAY(1))
    assert "G1 step 1 Interview 1: its result was never learned" in out and steps("G1") == [None, "failed"], out
    # the person's word stands, a cancelled step loses its own, a step recorded after the outcome waits for nothing
    step("I1", "add", "name=Interview", f"date={DAY(9)}")
    step("I1", "done", "1", DAY(9))
    step("I1", "set", "1", "result=passed")
    step("I1", "add", "name=Task", f"due={DAY(4)}")
    ok(home, "track.py", "outcome", "I1", "rejected", DAY(1))
    assert steps("I1") == ["passed", None]
    step("I1", "done", "2", DAY(4))
    assert steps("I1") == ["passed", "failed"], steps("I1")
    step("I1", "cancel", "1", DAY(9))
    assert steps("I1") == [None, "failed"], steps("I1")
    # a step recorded after a rejection: the one before it was passed, not failed
    step("U1", "add", "name=Interview", f"date={DAY(9)}")
    step("U1", "add", "name=Task", f"due={DAY(4)}")
    step("U1", "done", "1", DAY(9))
    ok(home, "track.py", "outcome", "U1", "rejected", DAY(1))
    assert steps("U1") == ["failed", None], steps("U1")
    step("U1", "done", "2", DAY(4))
    assert steps("U1") == ["passed", "failed"], steps("U1")
    ok(home, "records.py", "check")


def pipeline(home):
    return dict(oc.jobstore.open(oc.env_of(home)).pipeline("all"))


# --- the week's plan limit --------
def limit():
    """From PREP_ONLY_FROM percent of the week (90 with no key) a large step may not start; off, no figure and the
    person's word let it; one open run keeps that word and has the problem while it stands."""
    home = home_of(extra=PLACED)

    def asked(used, *more, sid="local_r1"):
        code, out, err = script(home, "run.py", "limit", sid, used, *more)
        assert "Traceback" not in err, err
        return code, out + err
    ONLY = "interview preparation only: "
    for used, code, said in (("37", 0, "go on: 37% of the week used, below 90%"), ("89.9", 0, "go on: 89.9%"),
                             ("90", 1, ONLY + "90% of the week used, 90% or more (PREP_ONLY_FROM)"), ("97", 1, ONLY),
                             ("none", 0, "go on: the week's use is not known")):
        got = asked(used)
        assert got[0] == code and got[1].startswith(said), (used, got)
    code, out = asked("95", "go-on")
    assert code == 0 and "(no run open: this call only)" in out and asked("95")[0] == 1, out
    for bad in ("1000", "-1", "lots"):
        assert asked(bad)[0] and "usage" in asked(bad)[1], (bad, asked(bad))
    for value, used, code in (("85", "86", 1), ("85", "84", 0), ("off", "99", 0), ("90", "86", 0)):
        ok(home, "choices.py", "set", f"PREP_ONLY_FROM={value}")
        assert asked(used)[0] == code, (value, used, asked(used))
    for bad in ("0", "101", "many"):
        code, out, err = script(home, "choices.py", "set", f"PREP_ONLY_FROM={bad}")
        assert code and "a percent from 1 to 100, or off" in out + err, (bad, out, err)
    # in an open run: the problem stands until the person lets the run go on; the next run asks again
    ok(home, "run.py", "start", "local_r1", "by-hand")
    log = lambda: [json.loads(ln) for ln in usage_log(home).splitlines()]  # noqa: E731
    assert asked("92")[0] == 1 and asked("93")[0] == 1
    stands = [r for r in log() if r.get("key") == "limit"]
    assert [r["what"][:3] for r in stands] == ["92%", "93%"], stands
    assert asked("93", "go-on")[0] == 0 and asked("94")[0] == 0, asked("94")
    assert sum(1 for r in log() if r.get("step") == "limit" and r.get("result") == "ok") == 1, log()
    out = script(home, "run.py", "finish", "local_r1", "ok")[1]
    assert "searching and applying" not in out and "% of the week used" not in out, out
    ok(home, "run.py", "start", "local_r1", "by-hand")
    assert asked("94")[0] == 1, "the word was for one run"
    out = script(home, "run.py", "finish", "local_r1", "ok")[1]
    assert "search, screening, applying and tuning stopped" in out, out


def usage_log(home):
    found = [p for p in glob.glob(os.path.join(home, "**", "usage-log*.jsonl"), recursive=True) if "broken" not in p]
    assert len(found) == 1, found
    return oc.read(found[0])


# --- letters in the rules and the searches --------
def rules_letters():
    """A title rule matches whatever the case, the Turkish i and the accents, a class of letters and a short word as
    written; a learned word is one word in every spelling; a German ss is one employer's name in both spellings."""
    i_dot = "i" + chr(0x307)
    S_, s_, g_, G_, o_ = chr(0x15E), chr(0x15F), chr(0x11F), chr(0x11E), chr(0xF6)
    u_, a_, SHARP = chr(0xFC), chr(0xE4), chr(0xDF)
    developer = f"KIDEML{DOT} YAZILIM GEL{DOT}{S_}T{DOT}R{DOT}C{DOT}"
    for rule, title, want in (
            (f"geli{s_}tirici", developer, True), ("gelistirici", developer, True),
            (developer.split()[-1], "gelistirici", True), ("yaz[iI]l[iI]m", developer, True),
            ("istanbul", "ISTANBUL", True), ("istanbul", f"{DOTLESS}stanbul", True),
            ("istanbul", f"{DOT}STANBUL", True), ("istanbul", f"x {i_dot}stanbul x", True),
            (f"{DOT}stanbul", "istanbul", True), ("izmir", f"{DOT}zmir", True), ("mugla", f"Mu{g_}la", True),
            (f"MU{G_}LA", "mugla", True), (r"\bis\b", f"{DOT}{s_} Analisti", False), (rf"\bi{s_}\b", "is", False),
            (rf"\bi{s_}\b", f"{DOT}{S_}", True), (f"[{o_}]", "Koln", False), (f"[{o_}]", f"K{o_}ln", True),
            (r"\w+ci\b", f"Geli{s_}tirici", True), ("architect", "Engineer", False)):
        assert bool(searchterms.TitleRule(rule).search(title)) is want, (ascii(rule), ascii(title), want)
    # a group's name and a class that starts with an escape stay as written; a plain form that breaks: the rule alone
    for rule in (f"(?P<stra{SHARP}e>x)(?P=stra{SHARP}e)", rf"[\]{o_}{u_}{a_}]x"):
        assert searchterms.plain_rule(rule) == rule, ascii(rule)
    assert searchterms.TitleRule(f"(?<=gro{SHARP}|abcd)x").search(f"Gro{SHARP}x"), "a lookbehind its plain form breaks"
    raw = {"no": "junior", "learned": []}
    searchterms.add_rule(raw, f"Geli{s_}tirici", "domain", 6, DAY(0))
    assert searchterms.TitleRule(raw["no"]).search(developer), ascii(raw["no"])
    assert searchterms.unlearn(raw, f"GEL{DOT}{S_}T{DOT}R{DOT}C{DOT}", DAY(0), "by hand"), raw
    assert raw["no"] == "junior" and raw["learned"][0]["removed"], raw
    # the whole way: the rule as the person types it, the title as the board writes it, the search's own terms
    home = home_of(extra=f"PLACES={DOT}stanbul, {DOT}zmir\nROLE_TERMS=yazilim\nLOCATION_CHECKS=0\n",
                   rules={"no": "stajyer"})
    board(home, [(1, developer, "ISTANBUL", 1), (2, f"Stajyer {developer}", "Istanbul", 1),
                 (3, f"STAJYER {developer.lower()}", f"{DOT}ZM{DOT}R", 1),
                 (4, f"Yaz{DOTLESS}l{DOTLESS}m Uzman{DOTLESS}", "IZMIR", 1),
                 (5, "yazilim uzmani", f"{DOTLESS}stanbul", 1)])
    ok(home, "searches.py", "add", "Acme jobs", f"Yaz{DOTLESS}l{DOTLESS}m", "source=greenhouse", "board=acme",
       "employer=Acme")
    _, links = collect(home)
    assert links == {oc.gh(1), oc.gh(4), oc.gh(5)}, links
    kept = drops(home)
    assert {r["rule"] for r in kept.values()} == {"title rule"} and len(kept) == 2, kept


# A count per file of its own .lower(), .casefold() and .upper(): settings, hosts, file names, one text's own form.
LOWERED = {
    "build_app_folders.py": 26, "cascade.py": 2, "cheat_sheet.py": 1, "check_setup.py": 3, "choices.py": 6,
    "collect_postings.py": 10, "employer.py": 2, "employer_lookup.py": 4, "employerlib.py": 4,
    "export_dashboard.py": 4, "fetch_jd.py": 8, "fx.py": 4, "jobstore.py": 1, "jsenv.py": 6, "loginlib.py": 2,
    "logins.py": 3, "migrate_records.py": 5, "migratelib.py": 1, "move_folders.py": 17, "move_to_profile.py": 2,
    "newlayout.py": 9, "paylib.py": 1, "practice.py": 3, "profilelib.py": 1, "questions.py": 1, "reposts.py": 1,
    "run.py": 4, "searches.py": 21, "searchterms.py": 1, "sessions.py": 4, "track.py": 6, "trackerlib.py": 16,
    "tune.py": 4, "usage.py": 2, "views.py": 2, "web.py": 2, "workflow_args.py": 2, "screen-and-prepare.js": 12,
    "index.html": 6}  # index.html (0.128.0): the page's own English labels
#                       web.py (0.109.0): a link's scheme, ASCII as a host


def own_lowering():
    """Two texts are compared by jsenv.plain, a text kept or sent is lowered by jsenv.low (CLAUDE.md, Checks). A new
    .lower(), .casefold(), .upper() in a script, or toLowerCase/toUpperCase in a page or a workflow, stops here."""
    found = {}
    for path in (sorted(glob.glob(os.path.join(oc.SCRIPTS, "*.py")))
                 + sorted(glob.glob(os.path.join(fc.PLUGIN, "workflows", "*.js")))
                 + sorted(glob.glob(os.path.join(fc.PLUGIN, "templates", "**", "*.html"), recursive=True))):
        n = len(re.findall(r"\.(?:lower|casefold|upper)\(\)|\.to(?:Locale)?(?:Lower|Upper)Case\(", oc.read(path)))
        if n:
            found[os.path.basename(path)] = n
    new = {k: (LOWERED.get(k, 0), found.get(k, 0)) for k in {*LOWERED, *found} if LOWERED.get(k, 0) != found.get(k, 0)}
    assert not new, (
        f"own lowering, (allowed, found): {new}. Two texts are compared by jsenv.plain, a text kept or sent is lowered "
        "by jsenv.low: the Turkish i fails otherwise. A host, a file name or a setting's value: give the file its new "
        "count in LOWERED, tests/keep_cases.py")


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    globals()[oc.CASE]()
