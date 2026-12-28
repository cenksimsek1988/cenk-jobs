"""Runs one plugin script while the old jobs whose prep file (their old form answers) is not in this copy of the
records have a stand-in.

Usage: python -I old_jobs.py <script.py> <its arguments ...>
       python -I old_jobs.py --repair     takes back the stand-ins of a command that was killed (finish.sh runs it)
Each such job gets an empty prep file for the command, then it is taken away again and the row keeps the prep_hash of
the real file, so the real one fits when the records go back beside it. A stand-in the command wrote into is named and
kept. What was put in is written down first (stand-ins.json beside the records), so a command that is killed is put
right by the next call. Never for run.py finish: it moves finished jobs to the archive, and would move them with the
empty file. Examples:
python -I old_jobs.py track.py outcome J7 rejected 2026-12-22 mail=18c2a
python -I old_jobs.py track.py sync flow/journal.jsonl --result flow/result.json
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def places():
    """(jobs.json, prep/, the note of stand-ins) of the records JOB_SEARCH_ENV names."""
    path = os.environ["JOB_SEARCH_ENV"]
    env, home = open(path, encoding="utf-8").read(), os.path.dirname(path)
    apply = os.path.join(home, os.path.dirname(re.search(r"^TRACKER=(.+)$", env, re.M).group(1).strip()))
    return os.path.join(apply, "jobs.json"), os.path.join(apply, "prep"), os.path.join(home, "stand-ins.json")


def replace(path, text):
    with open(path + ".part", "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(path + ".part", path)


def stand_in(job):
    return (json.dumps({"version": 1, "id": job, "prep": {}}, indent=2) + "\n").encode()


def swap(path, hashes):
    """Each prep_hash of hashes (old: new) replaced in jobs.json; the ones not there exactly once are returned."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    left = [old for old in hashes if text.count(f'"prep_hash": "{old}"') != 1]
    todo = {old: new for old, new in hashes.items() if old not in left}
    if todo:
        replace(path, re.sub(r'"prep_hash": "([0-9a-f]+)"',
                             lambda m: f'"prep_hash": "{todo.get(m.group(1), m.group(1))}"', text))
    return left


def take_back(jobs, prep, note):
    """Removes the stand-ins the note names and gives their rows the real hash again."""
    if not os.path.isfile(note):
        return
    with open(note, encoding="utf-8") as f:
        held = json.load(f)
    back = {}
    for job, real in held.items():
        path, raw = os.path.join(prep, job + ".json"), stand_in(job)
        if os.path.exists(path) and os.path.getsize(path) and open(path, "rb").read() != raw:
            print(f"{job}: the command wrote into its stand-in prep file: kept; merge it with the real one later")
            continue
        back[job] = (hashlib.sha256(raw).hexdigest()[:12], real)
    with open(jobs, encoding="utf-8", newline="") as f:
        text = f.read()
    # A row that holds the real hash already was put right before a kill, or never changed.
    left = swap(jobs, {fake: real for fake, real in back.values() if f'"prep_hash": "{real}"' not in text})
    for job, (fake, real) in back.items():
        if fake in left:  # the command took the row out of jobs.json, or its prep from it
            print(f"{job}: its row no longer names its prep file ({real}): an archived line naming {fake} needs {real}")
    for job in held:
        path = os.path.join(prep, job + ".json")
        if os.path.exists(path) and open(path, "rb").read() in (stand_in(job), b""):
            os.remove(path)
    os.remove(note)


def main():
    repair = sys.argv[1:] == ["--repair"]
    if not repair and (len(sys.argv) < 2 or not sys.argv[1].endswith(".py") or sys.argv[1:3] == ["run.py", "finish"]):
        sys.exit(__doc__)
    jobs, prep, note = places()
    take_back(jobs, prep, note)  # an earlier command's, killed before its own end
    if repair:
        return
    with open(jobs, encoding="utf-8") as f:
        held = json.load(f)["jobs"]
    rows = held.items() if isinstance(held, dict) else [(r["id"], r) for r in held]
    real = {job: row["prep_hash"] for job, row in rows
            if row.get("prep_hash") and not os.path.exists(os.path.join(prep, job + ".json"))}
    os.makedirs(prep, exist_ok=True)
    replace(note, json.dumps(real, indent=1))
    missed = swap(jobs, {old: hashlib.sha256(stand_in(job)).hexdigest()[:12] for job, old in real.items()})
    for job, old in real.items():
        if old not in missed:
            with open(os.path.join(prep, job + ".json"), "wb") as f:
                f.write(stand_in(job))
    try:
        script = os.path.join(os.path.dirname(HERE), "scripts", sys.argv[1])
        code = subprocess.call([sys.executable, "-I", script, *sys.argv[2:]])
    finally:
        take_back(jobs, prep, note)
    sys.exit(code)


if __name__ == "__main__":
    main()
