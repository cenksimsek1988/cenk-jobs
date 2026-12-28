"""Runs one plugin script while the old jobs whose prep file (their old form answers) is not in this copy of the
records have a stand-in.

Usage: python -I old_jobs.py <script.py> <its arguments ...>
Each such job gets an empty prep file for the command, then it is taken away again and the row keeps the prep_hash of
the real file, so the real one fits when the records go back beside it. A stand-in the command wrote into is named and
kept. Never for run.py finish: it moves finished jobs to the archive, and would move them with the empty file. Examples:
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


def rewrite(path, swaps):
    """Each prep_hash of swaps (old: new) replaced in the file at path; the ones not there exactly once are returned."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    left = []

    def new(m):
        return f'"prep_hash": "{swaps.get(m.group(1), m.group(1))}"'
    for old in swaps:
        if text.count(f'"prep_hash": "{old}"') != 1:
            left.append(old)
    for old in left:
        del swaps[old]
    text = re.sub(r'"prep_hash": "([0-9a-f]+)"', new, text)
    with open(path + ".part", "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(path + ".part", path)
    return left


def main():
    if len(sys.argv) < 2 or not sys.argv[1].endswith(".py") or sys.argv[1:3] == ["run.py", "finish"]:
        sys.exit(__doc__)
    env = open(os.environ["JOB_SEARCH_ENV"], encoding="utf-8").read()
    home = os.path.dirname(os.environ["JOB_SEARCH_ENV"])
    apply = os.path.join(home, os.path.dirname(re.search(r"^TRACKER=(.+)$", env, re.M).group(1).strip()))
    jobs = os.path.join(apply, "jobs.json")
    held = json.load(open(jobs, encoding="utf-8"))["jobs"]
    stands, swaps = {}, {}
    for job, row in held.items() if isinstance(held, dict) else [(r["id"], r) for r in held]:
        prep = os.path.join(apply, "prep", job + ".json")
        if row.get("prep_hash") and not os.path.exists(prep):
            raw = (json.dumps({"version": 1, "id": job, "prep": {}}, indent=2) + "\n").encode()
            stands[job] = (prep, raw, row["prep_hash"], hashlib.sha256(raw).hexdigest()[:12])
            swaps[row["prep_hash"]] = stands[job][3]
    missed = rewrite(jobs, swaps) if swaps else []
    stands = {k: v for k, v in stands.items() if v[2] not in missed}
    for prep, raw, _, _ in stands.values():
        os.makedirs(os.path.dirname(prep), exist_ok=True)
        with open(prep, "wb") as f:
            f.write(raw)
    try:
        script = os.path.join(os.path.dirname(HERE), "scripts", sys.argv[1])
        code = subprocess.call([sys.executable, "-I", script, *sys.argv[2:]])
    finally:
        back = {}
        for job, (prep, raw, real, stand) in stands.items():
            if os.path.exists(prep) and open(prep, "rb").read() == raw:
                back[stand] = real
                os.remove(prep)
            else:
                print(f"{job}: the command wrote into its stand-in prep file: kept; merge it with the real one later")
        for stand in rewrite(jobs, back) if back else []:
            print(f"a stand-in's row was not found again ({stand}): look at jobs.json before going on")
    sys.exit(code)


if __name__ == "__main__":
    main()
