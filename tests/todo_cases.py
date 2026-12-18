"""To-dos that close by data (0.115.0): each to-do's closes, the write that meets it, the dashboard's check lines; on
made-up homes (Jane Doe, Acme), run by tests/run.sh.

    python -I tests/todo_cases.py <scripts folder> <empty work folder> <case> [old|new]

cases: kinds, employer, own, check, writers. Exit 1 and one line per fault.
"""
import datetime
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import offer_cases as oc  # noqa: E402  (the same arguments: its homes and its script runner)

DAY, script, rows = oc.DAY, oc.script, oc.rows
TODAY = DAY(0)
URL = "https://example.com/jobs/{}"
TEXT = "Apply on the post first; the AI-interview link comes by mail"
WD = f"Workday {chr(0xB7)} Acme"  # a site's name with its middle dot


def job(job_id, status="found", **more):
    row = {"id": job_id, "title": f"Engineer {job_id}", "url": URL.format(job_id), "status": status,
           "applied": DAY(20) if status == "submitted" else "",
           "history": [{"date": DAY(30), "status": "found"}]}
    if status == "submitted":
        row["history"].append({"date": row["applied"], "status": "submitted"})
    row.update(more)
    return row


def write(home, rel, data):
    path = os.path.join(home, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def home_of(jobs, pipeline=None, employers=None, aliases=(), questions=None):
    """A made-up home on the case's layout: jobs [(employer, row)], PIPELINE entries, EMPLOYER_CHECKS entries, names
    joined by employer.py alias [(saved, other)], QUESTIONS items; written on the old layout, then converted."""
    shutil.rmtree(os.path.join(oc.WORK, "h"), ignore_errors=True)
    layout, oc.LAYOUT = oc.LAYOUT, "old"
    try:
        home = oc.make_home(list(jobs))
    finally:
        oc.LAYOUT = layout
    write(home, "apply/pipeline.json", pipeline or {})
    write(home, "apply/employer-checks.json", {"employers": employers or {}})
    write(home, "apply/questions.json", {"questions": questions or {}})
    for saved, other in aliases:
        ok(home, "employer.py", "alias", saved, other)
    if layout == "new":
        import jobstore
        import newlayout
        target = os.path.join(oc.WORK, "new")
        shutil.rmtree(target, ignore_errors=True)
        newlayout.convert(jobstore.open(oc.env_of(home), layout="old"), target)
        for name in ("targets.json", "pipeline.json"):
            os.remove(os.path.join(home, "apply", name))
        shutil.copytree(target, os.path.join(home, "apply"), dirs_exist_ok=True)
    return home


def ok(home, name, *args):
    code, out, err = script(home, name, *args)
    if code or "Traceback" in err:
        raise AssertionError(f"{name} {' '.join(args)}: exit {code}: {(err or out).strip()[-400:]}")
    return out


def refused(home, name, *args):
    code, out, err = script(home, name, *args)
    return code == 1 and "Traceback" not in err, (out + err).strip()[-300:]


def every(home, job_id):
    return rows(home)[job_id].get("todo") or []


def todos(home, job_id):
    """The job's to-dos but the full employer check's, which a first step at an employer with none adds."""
    return [t for t in rows(home)[job_id].get("todo") or [] if t.get("closes") != "check"]


def full(home, job_id):
    """The job's full row (its history too) as the store gives it."""
    import jobstore
    st = jobstore.open(oc.env_of(home))
    return st.full(st.find(job_id)[1])


def steps(home, job_id):
    import jobstore
    import trackerlib
    return trackerlib.pipeline_entry(jobstore.open(oc.env_of(home)).pipeline("all"), job_id).get("steps") or []


# --- kinds: each new to-do names its condition; a given one is checked ------------------------------------------
def kinds():
    bad = []
    home = home_of([("Acme", job("J1")), ("Acme", job("J2", "submitted"))])
    adds = [(["J1", "waiting", "feedback on the take-home"], "answer"),
            (["J1", "working", "reading the posting"], "hand"),
            (["J1", "todo", "answer the essay"], "status"),
            (["J2", "task", "send the references"], "step"),
            (["J1", "click", "sign in", f"login={WD}"], f"login:{WD}"),
            (["J1", "todo", "full employer check before the step", "owner=claude", "closes=check"], "check"),
            (["J1", "todo", "calendar event for step 1", "owner=claude", "closes=event"], "event"),
            (["J1", "todo", "which city first?", "closes=question:q-which-city"], "question:q-which-city"),
            (["J1", "todo", TEXT, "closes=step@employer"], "step@employer")]
    for argv, want in adds:
        ok(home, "track.py", "todo", argv[0], "add", *argv[1:])
        got = every(home, argv[0])[-1]
        if got.get("closes") != want:
            bad.append(f"todo add {argv[1]} {argv[2]!r}: closes {got.get('closes')!r}, want {want!r}")
    if every(home, "J1")[-2].get("question") != "q-which-city":
        bad.append(f"closes=question: names no question: {every(home, 'J1')[-2]}")
    before = rows(home)["J1"].get("todo")
    for extra in (["todo", "x", "closes=bogus"], ["todo", "x", "closes=hand"], ["todo", "x", "closes=check"],
                  ["todo", "x", "closes=event"], ["todo", "x", "closes=login:Workday"],
                  ["click", "x", "login=A", "closes=login:B"], ["todo", "x", "closes=hand@employer"]):
        done, said = refused(home, "track.py", "todo", "J1", "add", *extra)
        if not done or "nothing written" not in said:
            bad.append(f"todo add {' '.join(extra)}: not refused: {said!r}")
    if rows(home)["J1"].get("todo") != before:
        bad.append("a refused closes= wrote a to-do")
    out = ok(home, "track.py", "todo", "J1", "list")
    if "closes answer" not in out or "closes step@employer" not in out:
        bad.append(f"todo list names no closes: {out[-300:]!r}")
    # A wait's to-do names what ends it: its question, else its site's sign-in, else its kind's default.
    ok(home, "track.py", "wait", "J1", "needs-person", "the phone number", "question=q-phone")
    ok(home, "track.py", "wait", "J2", "account-needed", "an account on Workday", f"login={WD}")
    got = {t["text"]: t.get("closes") for t in todos(home, "J1") + todos(home, "J2")}
    if got.get("the phone number") != "question:q-phone" or got.get("an account on Workday") != f"login:{WD}":
        bad.append(f"wait's to-dos: {got}")
    return bad


# --- employer: the bug of 18 Dec 2026, three to-dos at one employer, the step at a joined one --------------------
def employer():
    bad = []
    home = home_of([("Acme", job("J1")), ("Acme", job("J2")), ("Acme", job("J3")),
                    ("Globex", job("J4", "submitted")), ("Hooli", job("J5")),
                    ("Initech Cloud", job("J6", "submitted")), ("Initech", job("J7", "submitted"))],
                   employers={"Acme": {"checks": {}, "verdict": "allow"},
                              "Initech": {"group": True, "checks": {}, "verdict": "allow"}},
                   aliases=[("Acme", "Globex")])
    for job_id in ("J1", "J2", "J3", "J5"):
        ok(home, "track.py", "todo", job_id, "add", "waiting", TEXT, "owner=person", "closes=step@employer",
           f"since={DAY(7)}")
    ok(home, "track.py", "todo", "J1", "add", "todo", "answer the essay", "owner=person")  # its own job alone
    ok(home, "track.py", "todo", "J6", "add", "waiting", "the test link", "closes=answer@employer")
    out = ok(home, "track.py", "step", "J4", "add", "name=AI interview", f"due={DAY(-4)}", "kind=ai-interview")
    left = {j: [t["text"] for t in todos(home, j)] for j in ("J1", "J2", "J3", "J5")}
    if left != {"J1": ["answer the essay"], "J2": [], "J3": [], "J5": [TEXT]}:
        bad.append(f"a step at Globex (Acme's alias): to-dos left {left}; {out[-400:]!r}")
    for job_id in ("J1", "J2", "J3"):
        rows_ = [h for h in full(home, job_id).get("history") or [] if h.get("todo_dropped")]
        said = (rows_[-1].get("note") or rows_[-1].get("outcome") or "") if rows_ else ""  # the older shape's note
        if not rows_ or rows_[-1]["todo_dropped"][0].get("text") != TEXT or "a step added to J4" not in said:
            bad.append(f"{job_id}: no history row names the to-do and the step: {rows_}")
    if out.count("is met (step@employer: a step added to J4)") != 3:
        bad.append(f"the closer's lines: {out[-500:]!r}")
    if steps(home, "J4")[-1].get("added") not in (TODAY, datetime.date.today().isoformat()):  # past midnight
        bad.append(f"step add wrote no added day: {steps(home, 'J4')}")
    ok(home, "track.py", "step", "J7", "add", "name=Call", f"date={DAY(-3)}")  # the group Initech covers J6
    if todos(home, "J6"):
        bad.append(f"a step at Initech (a group covering Initech Cloud): J6 keeps {todos(home, 'J6')}")
    return bad


# --- own: a job's own moves and its process's; status@employer; a task item; a sent job's wait -------------------
def own():
    bad = []
    home = home_of([("Acme", job("J1", "submitted")), ("Acme", job("J2", "submitted")),
                    ("Acme", job("J3", "submitted")), ("Acme", job("J4")), ("Acme", job("J5")),
                    ("Acme", job("J6")), ("Zeta", job("J8", "submitted"))],
                   pipeline={"J3": {"same_as": "J1"}})
    ok(home, "track.py", "todo", "J1", "add", "waiting", "feedback on the call")
    ok(home, "track.py", "todo", "J2", "add", "waiting", "feedback on the form")
    ok(home, "track.py", "todo", "J3", "add", "task", "send the references")
    ok(home, "track.py", "todo", "J4", "add", "todo", "apply through the referral", "closes=status@employer")
    ok(home, "track.py", "todo", "J8", "add", "task", "do the test")
    ok(home, "track.py", "received", "J2", TODAY)  # an answer of J2: J2's waiting goes, J1's stays (its own job)
    if todos(home, "J2") or [t["text"] for t in todos(home, "J1")] != ["feedback on the call"]:
        bad.append(f"received J2: J1 {todos(home, 'J1')}, J2 {todos(home, 'J2')}")
    ok(home, "track.py", "step", "J1", "add", "name=Interview", f"date={DAY(-3)}")
    if todos(home, "J1") or todos(home, "J3"):
        bad.append(f"step J1 add: J1 {todos(home, 'J1')}, J3 (same_as J1) {todos(home, 'J3')}")
    ok(home, "track.py", "todo", "J1", "add", "waiting", "the decision")
    ok(home, "track.py", "outcome", "J1", "rejected", TODAY)
    if todos(home, "J1"):
        bad.append(f"outcome J1: {todos(home, 'J1')}")
    ok(home, "track.py", "sent", "J5", "cv=none", "letter=none")
    if todos(home, "J4"):
        bad.append(f"sent J5: J4's closes=status@employer stays: {todos(home, 'J4')}")
    out = ok(home, "questions.py", "add", "task", "Take the Zeta test", "link=https://example.com/zeta", "kind=test",
             "job=J8")
    if todos(home, "J8") or 'J8: the to-do "do the test" is met (step: a step added to J8): taken out' not in out:
        bad.append(f"a task item for J8: its to-do stays: {todos(home, 'J8')}; {out[-300:]!r}")
    out = ok(home, "track.py", "todo", "J8", "met", "answer")
    if out.strip() != "J8: no to-do met by its answer":
        bad.append(f"todo met with nothing met: {out!r}")
    done, said = refused(home, "track.py", "todo", "J8", "met", "hand")
    if not done:
        bad.append(f"todo met hand: not refused: {said!r}")
    ok(home, "track.py", "todo", "J8", "add", "waiting", "the test result")  # closes=answer, met by todo met
    out = ok(home, "track.py", "todo", "J8", "met", "answer")
    if todos(home, "J8") or "the test result" not in out:
        bad.append(f"todo met answer: J8 keeps {todos(home, 'J8')}; {out!r}")
    ok(home, "track.py", "todo", "J4", "add", "todo", "ask the referral again", "closes=status@employer")
    ok(home, "track.py", "end", "J6", "posting-closed")  # J6 at Acme ended: no move of the employer's
    if [t["text"] for t in todos(home, "J4")] != ["ask the referral again"]:
        bad.append(f"end J6: J4's closes=status@employer is not met by an end: {todos(home, 'J4')}")
    # A sent job's wait: its to-do (closes=step) goes with the next step, and the wait with it, as under todo done.
    ok(home, "track.py", "wait", "J2", "needs-person", "the references")
    ok(home, "track.py", "step", "J2", "add", "name=Call", f"date={DAY(-2)}")
    if todos(home, "J2") or rows(home)["J2"].get("waits_on"):
        bad.append(f"a sent job's wait after its step: {todos(home, 'J2')}, {rows(home)['J2'].get('waits_on')}")
    return bad


# --- check: the dashboard's lines on rows written before 0.115.0 (no closes) and outside track.py --------------
def check():
    bad = []
    q = {"q-which": {"kind": "general", "text": "Which city first?", "status": "answered", "asked": DAY(9),
                     "jobs": ["J7"]},
         "t-zeta-test": {"kind": "task", "text": "Take the Zeta test", "status": "open", "asked": DAY(2),
                         "jobs": ["J8"], "task": "test", "link": "https://example.com/zeta"}}
    home = home_of(
        [("Acme", job("J1", "submitted", todo=[{"kind": "waiting", "text": "feedback", "since": DAY(10)}])),
         ("Acme", job("J2", todo=[{"kind": "todo", "text": TEXT, "since": DAY(7)}])),
         ("Acme", job("J3", todo=[{"kind": "todo", "text": "another one", "since": DAY(1)}])),
         ("Globex", job("J4", "submitted", applied=DAY(6))),
         ("Acme", job("J5", todo=[{"kind": "todo", "text": "x", "since": DAY(9), "closes": "status@employer"}])),
         ("Hooli", job("J6", todo=[{"kind": "todo", "text": "y", "since": DAY(9)}])),
         ("Acme", job("J7", "submitted", todo=[{"kind": "todo", "text": "q", "since": DAY(9), "question": "q-which"}])),
         ("Zeta", job("J8", "submitted", todo=[{"kind": "task", "text": "do the test", "since": DAY(9)}])),
         ("Umbrella", job("J9", "submitted", todo=[{"kind": "waiting", "text": "z", "since": DAY(10)}])),
         ("Vandelay", job("J10", "submitted", todo=[{"kind": "todo", "text": "calendar event for step 1",
                                                      "since": DAY(5), "owner": "claude"}]))],
        pipeline={"J1": {"stage": "approved", "steps": [{"name": "Call", "date": DAY(2), "kind": "call",
                                                         "added": DAY(5)}]},
                  "J4": {"stage": "approved", "steps": [{"name": "AI interview", "date": DAY(4),
                                                         "kind": "ai-interview"}]},
                  "J9": {"stage": "approved", "steps": [{"name": "Call", "date": DAY(3), "kind": "call"}]},
                  "J10": {"stage": "approved", "steps": [{"name": "Call", "date": DAY(-2), "kind": "call",
                                                          "event": "ev-1"}]}},
        employers={"Acme": {"checks": {}, "verdict": "allow"}}, aliases=[("Acme", "Globex")], questions=q)
    code, out, err = script(home, "export_dashboard.py", "--check", "--all")
    lines = [ln[7:] for ln in out.splitlines() if ln.startswith("check: ")]
    if code or "Traceback" in err:
        return [f"export --check: exit {code}: {err[-300:]!r}"]
    want = ["to-do met, still open: J1 #1 (answer) -> track.py todo J1 done 1",
            "to-do met, still open: J5 #1 (status@employer) -> track.py todo J5 done 1",
            "to-do met, still open: J7 #1 (question:q-which) -> track.py todo J7 done 1",
            "to-do met, still open: J8 #1 (step) -> track.py todo J8 done 1",
            "to-do met, still open: J10 #1 (event) -> track.py todo J10 done 1",
            f"to-do at a moved employer: J2 #1 -> J4 at Globex got a step ({DAY(4)}), after {DAY(7)}: close it "
            f"(track.py todo J2 done 1), or done 1 and add it again with closes=step@employer"]
    ours = [ln for ln in lines if ln.startswith(("to-do met, still open: ", "to-do at a moved employer: "))]
    if sorted(ours) != sorted(want):
        bad.append(f"the check lines: {ours}")
    # J3: its since is after every move at Acme and Globex; J6: Hooli, no move; J9: a step with no added day is no
    # proof (its date only): no line names them.
    return bad


# --- writers: every script that adds a to-do names its closes, or says its kind's default stands -----------------
def writers():
    bad = []
    call, found = re.compile(r'"todo", [^,\n]+, "add"|todo_command\(row, "add"'), 0
    for name in sorted(os.listdir(oc.SCRIPTS)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(oc.SCRIPTS, name), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for n, line in enumerate(lines):
            near = " ".join(lines[max(n - 2, 0):n + 2])
            found += bool(call.search(line))
            if call.search(line) and "closes=" not in near and "closes: left out" not in near:
                bad.append(f"{name}:{n + 1} adds a to-do with no closes= (or a 'closes: left out' line)")
    if not found:
        bad.append("no script adds a to-do by the pattern: the pattern is out of date")
    return bad


CASES = {"kinds": kinds, "employer": employer, "own": own, "check": check, "writers": writers}

if __name__ == "__main__":
    if oc.CASE not in CASES:
        sys.exit(f"unknown case {oc.CASE}: one of {', '.join(CASES)}")
    try:
        faults = CASES[oc.CASE]()
    except AssertionError as fault:
        faults = [str(fault)]
    sys.stdout.reconfigure(errors="replace")
    for line in faults:
        print(line)
    print(f"{oc.CASE} ({oc.LAYOUT}): {'ok' if not faults else f'{len(faults)} fault(s)'}")
    sys.exit(1 if faults else 0)
