"""jobs.json version 2 (0.120.0): layoutv2.py's split and join, normalize_records.py plan, apply, back and done, and
the same commands on a version 1 and a version 2 home giving the same records. Made-up records only (Jane Doe's
search: Acme, Globex, Initech); run by tests/run.sh.

    python -I tests/layout_cases.py <scripts folder> <empty work folder> <case>

cases: split, normalize, same, faults.
"""
import json
import os
import shutil
import subprocess
import sys

SCRIPTS, WORK, CASE = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SCRIPTS)
import layoutv2  # noqa: E402
import newlayout as nl  # noqa: E402

DAY = "2026-12-01"


def v1():
    """A made-up jobs.json version 1: three jobs (one with a prep file, one ended), four employers (one with no job,
    one with research and a decision), a processes item."""
    return {
        "version": 1,
        "_about": "made-up records for tests",
        "employers": {
            "Acme": {"verdict": "allow", "checks": {"defence": {"status": "clear", "fact": "no defence line"}},
                     "hits": [], "origin": "search-1dec"},
            "Globex": {"hits": [{"criterion": "defence", "finding": "a made-up finding"}], "not_counted": ["x"]},
            "Initech": {},
            "Umbrella": {"origin": "search-1dec"},
        },
        "processes": {"Q1": {"process": {"stage": "pending"}}},
        "jobs": {
            "J1": {"employer": "Acme", "title": "Backend Engineer", "url": "https://acme.example/jobs/1",
                   "status": "submitted", "applied": DAY, "note": "Sent on Acme's form",
                   "history": [{"date": DAY, "status": "found", "note": "added"},
                               {"date": DAY, "status": "submitted", "note": "Sent on Acme's form"}],
                   "needs": ["a made-up need"], "location": "Remote (EU)", "folder": "J1 Acme - Backend Engineer"},
            "J2": {"employer": "Globex", "title": "Tech Lead", "url": "https://globex.example/2", "status": "found",
                   "note": "its own note, in no history row",
                   "history": [{"date": DAY, "status": "found", "note": "added"}]},
            "J3": {"employer": "Initech", "company": "Initech", "title": "Java Engineer", "status": "submitted",
                   "applied": "2026-11-02", "url": "https://initech.example/3",
                   "process": {"outcome": {"kind": "rejected", "date": "2026-11-20"}},
                   "history": [{"date": "2026-11-02", "status": "submitted", "note": "sent"}], "note": "sent"},
        },
    }


def home(name, data, prep=None):
    """A made-up home whose records folder holds data as jobs.json (version 1) and the prep files given."""
    root = os.path.join(WORK, name)
    records = os.path.join(root, "apply")
    os.makedirs(records)
    for job_id, content in (prep or {}).items():
        raw = nl.utf8(nl.text(content), job_id)
        nl.write_raw(nl.prep_path(records, job_id), raw, sweep=False)
        data["jobs"][job_id]["prep_hash"] = nl.digest(raw)
    with open(os.path.join(records, "jobs.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(nl.text(data))
    with open(os.path.join(records, "employer-checks.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": 1, "employers": {}}, fh)
    env = os.path.join(root, "job-search.env")
    with open(env, "w", encoding="utf-8") as fh:
        fh.write(f"JOB_SEARCH_HOME={root}\nTRACKER=apply/targets.json\nPIPELINE=apply/pipeline.json\n"
                 "LOGINS=apply/logins.json\nEMPLOYER_CHECKS=apply/employer-checks.json\n"
                 "CHANGES_LOG=apply/changes.jsonl\nQUESTIONS=apply/questions.json\nSESSIONS=apply/sessions.json\n"
                 "SEARCHES=apply/searches.json\n")
    return env, records


def run(script, *args, code=0):
    out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    assert out.returncode == code, (script, args, out.returncode, out.stdout[-600:], out.stderr[-600:])
    return out.stdout + out.stderr


def load(env):
    import jsenv
    import recordlib
    return recordlib.load(jsenv.load(env), "jobs")[0]


PREP = {"J1": {"version": 1, "id": "J1", "prep": {"cv": "Team Lead", "answers": {"why": "made up"}}}}


def case_split():
    data = v1()
    index, details, employers = layoutv2.split(data)
    assert layoutv2.join(index, details, employers) == data
    assert set(index["jobs"]["J1"]) <= set(layoutv2.INDEX_KEYS) | {layoutv2.HASH}, index["jobs"]["J1"]
    assert "history" not in index["jobs"]["J1"] and "url" not in index["jobs"]["J1"]
    assert details["J1"]["row"]["note"] == 1, details["J1"]  # held once: the history row's place
    assert details["J2"]["row"]["note"] == "its own note, in no history row"
    assert index["employers"] == {"Acme": {"verdict": "allow"}}, index["employers"]  # a decision of a live job only
    assert list(employers["employers"]) == ["Acme", "Globex", "Initech", "Umbrella"]
    assert "verdict" not in employers["employers"]["Acme"] and "checks" in employers["employers"]["Acme"]
    assert index["processes"] == data["processes"] and index["_about"] == data["_about"]
    # a note place that names no history row is one line
    bad = json.loads(json.dumps(details))
    bad["J1"]["row"]["note"] = 9
    try:
        layoutv2.join(index, bad, employers)
        raise AssertionError("a note place past the history was read")
    except layoutv2.Fault as problem:
        assert "jobs/J1.json: note 9 names no history row" in str(problem), problem
    # an id that is no file name cannot split
    odd = v1()
    odd["jobs"]["a/b"] = odd["jobs"].pop("J2")
    try:
        layoutv2.split(odd)
        raise AssertionError("an id with a slash split")
    except layoutv2.Fault as problem:
        assert "is no file name" in str(problem)
    print("split ok")


def case_normalize():
    env, records = home("n", v1(), PREP)
    copy_of = os.path.join(WORK, "copy.json")
    shutil.copy(os.path.join(records, "jobs.json"), copy_of)
    with open(copy_of, "rb") as fh:
        before = fh.read()
    out = run("normalize_records.py", "plan", "--jobs", copy_of, "--out", os.path.join(WORK, "built"))
    assert out.startswith("ok plan: 3 jobs, 4 employers;") and "2 notes held once" in out, out
    with open(copy_of, "rb") as fh:
        assert fh.read() == before  # plan never writes jobs.json
    assert os.path.isfile(os.path.join(WORK, "built", "jobs", "J1.json"))
    run("normalize_records.py", "plan", "--jobs", copy_of, "--out", os.path.join(WORK, "built"), code=1)  # not empty
    was = load(env)
    out = run("normalize_records.py", "apply", "--env", env)
    assert out.startswith("ok apply: 3 jobs") and "jobs.v1.json" in out, out
    assert load(env) == was
    with open(os.path.join(records, "jobs.v1.json"), "rb") as fh:
        assert fh.read() == before
    assert sorted(os.listdir(os.path.join(records, "jobs"))) == ["J1.json", "J2.json", "J3.json"]
    assert run("normalize_records.py", "apply", "--env", env).startswith("nothing to do: jobs.json is version 2")
    assert run("normalize_records.py", "plan", "--env", env).startswith("nothing to do")
    # the store reads it as version 1 read it: the prep file joined too
    out = run("records.py", "show", "J1", "--env", env)
    assert "J1 | submitted" in out and "Acme" in out, out
    assert run("normalize_records.py", "done", "--env", env).startswith("ok done")
    assert not os.path.exists(os.path.join(records, "jobs.v1.json"))
    # back: version 1 again, with a write made since apply
    run("track.py", "set", "J2", "found", "a note written on version 2", "--env", env)
    now = load(env)
    assert run("normalize_records.py", "back", "--env", env).startswith("ok back")
    with open(os.path.join(records, "jobs.json"), encoding="utf-8") as fh:
        assert json.load(fh) == now
    assert not os.path.exists(os.path.join(records, "jobs")) and not os.path.exists(
        os.path.join(records, "employers.json"))
    # a folder with jobs.v1.json there already: apply refused, nothing written
    shutil.copy(os.path.join(records, "jobs.json"), os.path.join(records, "jobs.v1.json"))
    out = run("normalize_records.py", "apply", "--env", env, code=1)
    assert "jobs.v1.json is there already" in out and not os.path.exists(os.path.join(records, "employers.json"))
    print("normalize ok")


def same_steps(env):
    """The same commands on either home; their printed lines, the dates left out."""
    lines = []
    for args in (("track.py", "list"), ("track.py", "set", "J1", "submitted", "Recruiter wrote back"),
                 ("track.py", "add", "J4", "Umbrella", "Platform Engineer", "https://umbrella.example/4",
                  "location=Lisbon"),
                 ("track.py", "outcome", "J1", "rejected", "2026-12-10"), ("records.py", "archive"),
                 ("track.py", "list"), ("records.py", "show", "J2", "J4")):
        out = run(*args, "--env", env)
        lines.append(out)
    return lines


def case_same():
    e1, r1 = home("one", v1(), PREP)
    e2, r2 = home("two", v1(), PREP)
    run("normalize_records.py", "apply", "--env", e2)
    o1, o2 = same_steps(e1), same_steps(e2)
    assert o1 == o2, [(a, b) for a, b in zip(o1, o2) if a != b][:1]
    assert load(e1) == load(e2)
    for name in os.listdir(os.path.join(r1, "archive")):
        with open(os.path.join(r1, "archive", name), encoding="utf-8") as a, \
                open(os.path.join(r2, "archive", name), encoding="utf-8") as b:
            if name.endswith(".jsonl"):
                assert [json.loads(x) for x in a] == [json.loads(x) for x in b], name
            else:
                assert a.read() == b.read(), name
    # the archived jobs' own records are gone with their rows; the live ones are there
    assert sorted(os.listdir(os.path.join(r2, "jobs"))) == ["J2.json", "J4.json"], os.listdir(os.path.join(r2, "jobs"))
    with open(os.path.join(r2, "jobs.json"), encoding="utf-8") as fh:
        index = json.load(fh)
    assert index["version"] == 2 and set(index["jobs"]) == {"J2", "J4"}
    print("same ok")


def case_faults():
    env, records = home("f", v1(), PREP)
    run("normalize_records.py", "apply", "--env", env)
    detail = os.path.join(records, "jobs", "J2.json")
    with open(detail, encoding="utf-8") as fh:
        text = fh.read()
    with open(detail, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text.replace("its own note", "a hand-edited note"))
    out = run_check(env)
    assert "layout: jobs/J2.json: its bytes do not give its row's detail_hash" in out, out
    assert load(env)["jobs"]["J2"]["note"].startswith("a hand-edited note")  # it still reads
    run("track.py", "set", "J1", "submitted", "a write heals it", "--env", env)
    assert "layout:" not in run_check(env)
    os.remove(detail)
    out = run("track.py", "list", "--env", env, code=1)
    assert "names jobs/J2.json (its detail_hash), which does not exist" in out, out
    print("faults ok")


def run_check(env):
    out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "records.py"), "check", "--env", env],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    return out.stdout + out.stderr


{"split": case_split, "normalize": case_normalize, "same": case_same, "faults": case_faults}[CASE]()
