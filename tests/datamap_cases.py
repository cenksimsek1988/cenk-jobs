"""The data map (0.122.0): data-map.json passes cenk-base's lint, and records.py datamap checks a made-up records
folder against it, before and after the employer checks get their one home. Made-up records only (Acme, Globex);
run by tests/run.sh, which sets CENK_BASE.

    python -I tests/datamap_cases.py <scripts folder> <empty work folder> <case>

cases: lint, clean, twice, v1, nobase.
"""
import json
import os
import subprocess
import sys

SCRIPTS, WORK, CASE = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SCRIPTS)
import newlayout as nl  # noqa: E402

MAP = os.path.join(os.path.dirname(os.path.abspath(SCRIPTS)), "data-map.json")
DAY = "2026-12-01"
NAMES = ("Acme", "Globex")


def jobs():
    return {
        "version": 1,
        "employers": {
            "Acme": {"verdict": "allow", "origin": "search-1dec",
                     "checks": {"defence": {"status": "clear", "fact": "no defence line", "source_url": ""}}},
            "Globex": {"checks": {"climate": {"status": "unknown", "fact": "not checked", "source_url": ""}}},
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
            "defence": {"status": "clear", "fact": "no arms", "source_url": "", "checked": "2026-11-20"}}}}}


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


def run(script, *args, code=0, env=None):
    out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", env=env)
    assert out.returncode == code, (script, args, out.returncode, out.stdout[-800:], out.stderr[-800:])
    return out.stdout + out.stderr


def no_values(out):
    for name in NAMES + ("J1", "J2"):
        assert name not in out, f"datamap printed a value: {name}"


def case_lint():
    tool = os.path.join(os.environ["CENK_BASE"], "lib", "datamap.py")
    out = subprocess.run([sys.executable, "-I", tool, "lint", MAP], capture_output=True, text=True)
    assert (out.returncode, out.stdout) == (0, "lint: 0 faults\n"), (out.stdout, out.stderr)


def case_clean():
    env, _ = home("clean")
    run("employer.py", "checks-home", "--apply", "--env", env)
    run("normalize_records.py", "apply", "--env", env)
    out = run("records.py", "datamap", "--env", env)
    assert out.strip().endswith("check: 0 faults, 1 known"), out  # Acme's verdict: jobs.json and the checks
    assert "known-twice 1 employer-checks+jobs employer.verdict" in out, out
    no_values(out)


def case_twice():
    env, _ = home("twice")
    run("normalize_records.py", "apply", "--env", env)  # before checks-home: the checks in both files
    out = run("records.py", "datamap", "--env", env, code=1)
    assert "twice 1 employer-checks+employers employer.checks" in out, out
    assert "undeclared-key 2 employers checks" in out, out
    no_values(out)


def case_v1():
    env, _ = home("v1")
    out = run("records.py", "datamap", "--env", env, code=2)
    assert "not jobs.json version 2" in out, out


def case_nobase():
    env, _ = home("nobase")
    run("normalize_records.py", "apply", "--env", env)
    out = run("records.py", "datamap", "--env", env, code=2, env=dict(os.environ, CENK_BASE=""))
    assert "datamap.py is not there" in out, out


CASES = {"lint": case_lint, "clean": case_clean, "twice": case_twice, "v1": case_v1, "nobase": case_nobase}
if __name__ == "__main__":
    if CASE not in CASES:
        sys.exit(f"unknown case {CASE!r}: one of {', '.join(CASES)}")
    CASES[CASE]()
    print(f"{CASE}: ok")
