"""The employer checks' one home (0.121.0): employer.py checks-home's dry run and --apply on a made-up home whose
jobs.json companies hold checks an older track.py sync wrote, on version 1 and version 2 of jobs.json. Made-up
records only (Acme, Globex, Initech, Umbrella); run by tests/run.sh.

    python -I tests/checks_home_cases.py <scripts folder> <empty work folder> <case>

cases: plan, apply, v2.
"""
import json
import os
import subprocess
import sys

SCRIPTS, WORK, CASE = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SCRIPTS)
import newlayout as nl  # noqa: E402

DAY = "2026-12-01"
CLEAR = {"status": "clear", "fact": "no defence line", "source_url": "https://example.com/a1"}


def jobs():
    """jobs.json version 1: four employers whose checks show each kind: Acme the same as the records (and an older
    one, an earlier history item there), Globex one the records lack and one they hold as unknown, Initech one that
    differs (the records keep theirs), Umbrella no record at all."""
    return {
        "version": 1,
        "employers": {
            "Acme": {"verdict": "allow", "origin": "search-1dec",
                     "checks": {"defence": dict(CLEAR, level="direct"),
                                "climate": {"status": "unknown", "fact": "not checked", "source_url": ""}}},
            "Globex": {"checks": {"sexism": {"status": "clear", "fact": "no finding", "source_url": ""},
                                  "climate": {"status": "flagged", "level": "indirect", "fact": "Globex was fined",
                                              "source_url": "https://example.com/g1"}}},
            "Initech": {"checks": {"defence": {"status": "unknown", "fact": "a quick look", "quick": True}}},
            "Umbrella": {"checks": {"israel": {"status": "clear", "fact": "no office", "source_url": ""}}},
        },
        "jobs": {
            "J1": {"employer": "Acme", "title": "Backend Engineer", "url": "https://acme.example/1", "status": "found",
                   "history": [{"date": DAY, "status": "found", "note": "added"}]},
            "J2": {"employer": "Globex", "title": "Tech Lead", "url": "https://globex.example/2", "status": "found",
                   "history": [{"date": DAY, "status": "found", "note": "added"}]},
        },
    }


def records():
    return {"version": 1, "employers": {
        "Acme": {"verdict": "allow", "checks": {
            "defence": dict(CLEAR, checked="2026-11-20"),
            "climate": {"status": "clear", "fact": "no fine", "source_url": "https://example.com/a2",
                        "checked": "2026-11-21",
                        "history": [{"status": "unknown", "fact": "not checked", "checked": "2026-11-01",
                                     "until": "2026-11-21"}]}}},
        "Globex": {"verdict": "allow", "checks": {
            "climate": {"status": "unknown", "fact": "nothing found yet", "checked": "2026-11-02"}}},
        "Initech": {"verdict": "allow", "checks": {
            "defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/i1",
                        "checked": "2026-11-05"}}},
    }}


def home(name):
    root = os.path.join(WORK, name)
    folder = os.path.join(root, "apply")
    os.makedirs(folder)
    with open(os.path.join(folder, "jobs.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(nl.text(jobs()))
    with open(os.path.join(folder, "employer-checks.json"), "w", encoding="utf-8") as fh:
        json.dump(records(), fh)
    env = os.path.join(root, "job-search.env")
    with open(env, "w", encoding="utf-8") as fh:
        fh.write(f"JOB_SEARCH_HOME={root}\nTRACKER=apply/targets.json\nPIPELINE=apply/pipeline.json\n"
                 "LOGINS=apply/logins.json\nEMPLOYER_CHECKS=apply/employer-checks.json\n"
                 "CHANGES_LOG=apply/changes.jsonl\nQUESTIONS=apply/questions.json\nSESSIONS=apply/sessions.json\n"
                 "SEARCHES=apply/searches.json\n")
    return env, folder


def run(script, *args, code=0):
    out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    assert out.returncode == code, (script, args, out.returncode, out.stdout[-600:], out.stderr[-600:])
    return out.stdout + out.stderr


def stored(env):
    """(jobs.json as version 1's data, the employer records' checks by name), read in a child as the scripts do."""
    code = ("import json, sys; sys.path.insert(0, sys.argv[1])\n"
            "import jsenv, jobstore, newlayout as nl, employerlib as el\n"
            "e = jsenv.load(sys.argv[2])\n"
            "data = nl.read_jobs(jobstore.jobs_path(e))[0]\n"
            "print(json.dumps([data, {n: el.lookup(e, n) for n in ('Acme', 'Globex', 'Initech', 'Umbrella')}]))\n")
    out = subprocess.run([sys.executable, "-I", "-c", code, SCRIPTS, env], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    assert out.returncode == 0, out.stderr[-600:]
    return json.loads(out.stdout)


def case_plan():
    env, folder = home("plan")
    before = {f: open(os.path.join(folder, f), "rb").read() for f in os.listdir(folder)}
    out = run("employer.py", "checks-home", "--env", env)
    first = "4 companies with checks in jobs.json: 1 same, 1 older, 3 move, 1 differ (the records keep theirs), 0 of"
    assert out.startswith(first), out
    assert "move | Globex | climate, sexism" in out and "move | Umbrella | israel" in out, out
    assert "differ | Initech | defence | jobs.json unknown | records clear" in out, out
    assert "dry run: nothing written" in out, out
    after = {f: open(os.path.join(folder, f), "rb").read() for f in os.listdir(folder)}
    assert after == before, "the dry run wrote a file"
    run("employer.py", "checks-home", "--apply", "--fast", "--env", env, code=1)  # an unknown option: one line


def check_applied(env):
    data, held = stored(env)
    assert not any("checks" in e for e in data["employers"].values()), data["employers"]
    assert data["employers"]["Acme"].get("origin") == "search-1dec", "another company key went"
    assert held["Globex"]["climate"]["status"] == "flagged" and held["Globex"]["sexism"]["status"] == "clear", held
    assert held["Umbrella"]["israel"]["fact"] == "no office", held
    assert held["Initech"]["defence"]["status"] == "clear", "the records' dated check was replaced"
    assert held["Acme"]["climate"]["status"] == "clear", "an older check came back"


def case_apply():
    env, _ = home("apply")
    out = run("employer.py", "checks-home", "--apply", "--env", env)
    assert "moved 3; checks out of 4 companies" in out, out
    check_applied(env)
    out = run("employer.py", "checks-home", "--apply", "--env", env)
    assert "nothing to move: no company in jobs.json holds checks" in out, out


def case_v2():
    env, folder = home("v2")
    run("normalize_records.py", "apply", "--env", env)
    out = run("employer.py", "checks-home", "--apply", "--env", env)
    assert "moved 3; checks out of 4 companies" in out, out
    check_applied(env)
    with open(os.path.join(folder, "employers.json"), encoding="utf-8") as fh:
        assert '"checks"' not in fh.read(), "employers.json still holds checks"


CASES = {"plan": case_plan, "apply": case_apply, "v2": case_v2}
if __name__ == "__main__":
    if CASE not in CASES:
        sys.exit(f"unknown case {CASE!r}: one of {', '.join(CASES)}")
    CASES[CASE]()
    print(f"{CASE}: ok")
