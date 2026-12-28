"""A run without the person's computer (0.129.0: cloud/ and references/cloud-run.md). On made-up homes (Jane Doe's of
gate_cases.py), no model and no network; run by tests/run.sh.

    python -I tests/cloud_cases.py <scripts folder> <empty work folder> <case> new

cases: steps, folder, pages, flow, old.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_cases as gc  # noqa: E402  (the search's made-up run)
from fault_cases import DAY, ok, write  # noqa: E402

PLUGIN = os.path.dirname(os.path.abspath(sys.argv[1]))
CLOUD = os.path.join(PLUGIN, "cloud")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def call(args, env=None, code=0):
    done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env=env)
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout


def steps():
    """The cloud reference has every step of coordinate's "Each run", and was read again since that list last changed;
    the mark is printed when it was not. It names only files that are there."""
    section = read(PLUGIN, "skills", "coordinate", "SKILL.md").split("\n## Each run\n")[1].split("\n## ")[0]
    text = read(PLUGIN, "references", "cloud-run.md")
    numbers = re.findall(r"^(\d+)\. ", section, re.M)
    assert len(numbers) > 8 and re.findall(r"^\*\*(\d+)\*\* ", text, re.M) == numbers, numbers
    mark = hashlib.sha256(section.encode()).hexdigest()[:12]
    held = re.search(r'^Checked with "Each run": (\w+)$', text, re.M).group(1)
    assert held == mark, f'read cloud-run.md against the changed "Each run", then write its mark: {mark}'
    for name in set(re.findall(r"\$C/([\w.]+)|cloud/([\w.]+\.\w+)", text)):
        assert os.path.isfile(os.path.join(CLOUD, *[n for n in name if n])), name
    scripts = set(re.findall(r"\b(\w+\.py)\b", text)) - {"cloud_cases.py"}
    assert not [s for s in scripts if not any(os.path.isfile(os.path.join(PLUGIN, d, s)) for d in ("scripts", "cloud"))]


def folder():
    """start.sh copies the records, cloud.env wins over job-search.env there only; one run at a time; finish.sh saves
    what changed and takes away what moved; records another session changed meanwhile are never written over."""
    home, shared = gc.home_of(), os.path.join(os.path.abspath(sys.argv[2]), "shared")
    shutil.copytree(home, os.path.join(shared, "records"))
    write(shared, "cloud.env", "TZ=Europe/Rome\nLONG_SHOTS_PER_DAY=0\n# a note\n")
    work = os.path.join(os.path.abspath(sys.argv[2]), "work")
    env = {**os.environ, "WORK_DIR": work, "SAVE_WAIT": "0"}
    start, first = ["sh", os.path.join(CLOUD, "start.sh"), shared], read(shared, "records", "job-search.env")
    assert "ready. Every shell call begins with" in call(start, env)
    got = read(work, "records", "job-search.env").splitlines()
    assert "LONG_SHOTS_PER_DAY=0" in got and f"JOB_SEARCH_HOME={work}/records" in got, got
    assert len([x for x in got if x.startswith("LONG_SHOTS_PER_DAY=")]) == 1 and not [x for x in got if "TZ=" in x], got
    assert "STOP: a run is open" in call(start, env, 1)

    def inside(line, code=0):
        return call(["sh", "-c", f'. "{work}/run.env" && {line}'], env, code)
    assert inside('echo "$TZ $(pwd)"').strip() == f"Europe/Rome {work}/records"
    inside('python -I "$S/track.py" set N1 skipped "made up" && mkdir -p notes && echo x > notes/new.txt && rm '
           '"CVs/versions/1 Backend.json" && echo 1 > "$RUN/plan.tsv"')
    assert "NOT SAVED" not in inside('sh "$C/finish.sh"')
    assert read(shared, "records", "notes", "new.txt") == "x\n" and not os.path.exists(
        os.path.join(shared, "records", "CVs", "versions", "1 Backend.json"))
    assert read(shared, "records", "apply", "jobs.json") == read(work, "records", "apply", "jobs.json")
    assert read(shared, "records", "job-search.env") == first and not os.path.exists(os.path.join(shared, "scans", ".running"))
    call(start, env)
    inside("echo mine > notes/new.txt")
    write(shared, "records/notes/new.txt", "theirs\n")
    assert "STOP: the shared records changed" in inside('sh "$C/finish.sh"', 1)
    assert read(shared, "records", "notes", "new.txt") == "theirs\n" and len(os.listdir(os.path.join(shared, "scans"))) == 2
    write(os.path.abspath(sys.argv[2]), "other/mine.txt", "keep")
    env["WORK_DIR"] = os.path.join(os.path.abspath(sys.argv[2]), "other")
    assert "is not a run's folder" in call(start, env, 1) and os.path.isfile(os.path.join(env["WORK_DIR"], "mine.txt"))


def pages():
    """The due searches' pages planned; what agents read goes through the plugin's own collector; a page not read, or an
    old copy, leaves its search due; LinkedIn is counted, never planned."""
    home = gc.home_of()
    for board in ("umbrella", "globex", "initech"):
        ok(home, "searches.py", "add", board, "backend engineer", "source=greenhouse", f"board={board}")
    ok(home, "searches.py", "add", "LinkedIn", "backend engineer", "source=linkedin", "board=Italy")
    run = os.path.join(home, "run")
    env = {**os.environ, "JOB_SEARCH_ENV": os.path.join(home, "job-search.env")}
    tool = [sys.executable, "-I", os.path.join(CLOUD, "read_pages.py")]
    out = call([*tool, "plan", run], env)
    assert out.startswith("3 pages of 3 due searches") and "LinkedIn: 1 due" in out, out
    assert "backend" in read(run, "ask.md") and "{words}" not in read(run, "ask.md")
    row = "Senior Backend Engineer, Ovens\t\tRome, Italy\t\tno\t{}\thttps://job-boards.greenhouse.io/{}/jobs/1\n"
    write(run, "raw/greenhouse-umbrella.tsv", f"#ok {DAY(0)}\n" + row.format(DAY(1), "umbrella"))
    write(run, "raw/greenhouse-globex.tsv", f"#ok {DAY(40)}\n" + row.format(DAY(41), "globex"))
    out = call([*tool, "build", run], env)
    assert out.startswith("1 postings of 1 pages; 2 pages not read") and "a stored copy of" in out, out
    out = ok(home, "collect_postings.py", "--from", os.path.join(run, "answers"), "--out", os.path.join(run, "s.json"))
    assert "umbrella/jobs/1" in read(run, "s.json") and "globex/jobs/1" not in read(run, "s.json"), out
    due = ok(home, "searches.py", "due")
    assert "globex" in due and "initech" in due and "umbrella" not in due, due


def flow():
    """The plugin's own workflow script, unchanged, through task files: a task holds its agent's text and the answer's
    schema; a wrong answer is refused and asked again; the end writes what track.py sync reads."""
    home = gc.home_of()
    gc.built(home)
    run = os.path.join(home, "run")
    line = ["node", os.path.join(CLOUD, "flow.mjs"), os.path.join(run, "run.js"), os.path.join(run, "flow")]
    out, rounds, refused = call(line, code=3), 0, False
    while True:
        rounds += 1
        assert rounds < 20, out
        for key, role, label in re.findall(r"^(\w[\w-]*)\t([\w-]+)\t(.*)$", out, re.M):
            task = read(run, "flow", "tasks", key + ".md")
            assert "It must follow this JSON schema" in task and "${CLAUDE_PLUGIN_ROOT}" not in task, task[:300]
            kind = label.split(":")[0]
            if kind == "fit-cheap":
                rows = (task.split("POSTINGS (id | title | location lines):\n")[1]).split("\nRETURN")[0].splitlines()
                answer = {"jobs": [{"id": r.split(" | ")[0], "place": "in", "title": "go", "why": "fits"} for r in rows if r]}
                if not refused:
                    refused, answer = True, {"jobs": "none"}
            elif kind == "fit-req":
                answer = {"jobs": [{"id": i, "verdict": "go", "gaps": [], "must_haves": []}
                                   for i in re.findall(r"^### (\S+) \|", task, re.M)]}
            else:
                answer = None
            write(run, f"flow/answers/{key}.json", json.dumps(answer))
        done = subprocess.run(line, capture_output=True, text=True, encoding="utf-8")
        out = done.stdout
        assert done.returncode in (0, 3), (done.returncode, out, done.stderr)
        assert rounds > 1 or "answer refused, asked again: fit-cheap" in out, out
        if done.returncode == 0:
            break
    journal = [json.loads(x) for x in read(run, "flow", "journal.jsonl").splitlines()]
    assert {j["type"] for j in journal} == {"started", "result"} and json.loads(read(run, "flow", "result.json"))
    ok(home, "track.py", "sync", os.path.join(run, "flow", "journal.jsonl"), "--result", os.path.join(run, "flow", "result.json"))


def old():
    """A job whose prep file is not in this copy: the plugin's script refuses, through old_jobs.py it runs, and the row
    keeps the real file's mark; run.py finish is never run that way."""
    home = gc.home_of()
    jobs = os.path.join(home, "apply", "jobs.json")
    env = {**os.environ, "JOB_SEARCH_ENV": os.path.join(home, "job-search.env")}
    data = json.loads(read(jobs))
    data["jobs"]["R2"]["prep_hash"] = "0123456789ab"
    write(home, "apply/jobs.json", json.dumps(data, indent=2) + "\n")
    tool = [sys.executable, "-I", os.path.join(CLOUD, "old_jobs.py")]
    call([*tool, "track.py", "set", "R1", "skipped", "made up"], env)
    text = read(jobs)
    assert '"prep_hash": "0123456789ab"' in text and not os.path.exists(os.path.join(home, "apply", "prep", "R2.json"))
    done = subprocess.run([*tool, "run.py", "finish", "x", "ok"], capture_output=True, text=True, env=env)
    assert done.returncode == 1 and "Never for run.py finish" in done.stderr


if __name__ == "__main__":
    {"steps": steps, "folder": folder, "pages": pages, "flow": flow, "old": old}[sys.argv[3]]()
