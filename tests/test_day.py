"""One whole day on the made-up records: search, screening by made-up agents, the brief, the sending, the answer.

The agents' answers are written here; everything between them is the plugin's own code. A change of the records, the
commands or the workflow that breaks the day fails here, whichever part it is in.
"""

import json
import re
import shutil
import subprocess
import sys

import home as jane
import pytest
from conftest import PLUGIN, SCRIPTS
from test_search import TEXT, ago


@pytest.fixture(params=["Jane's folder", "a new person's"])
def home(request, tmp_path):
    folder = tmp_path / "search"
    if request.param == "Jane's folder":
        jane.write(folder)
    else:
        subprocess.run([sys.executable, "-I", str(SCRIPTS / "init_career_folder.py"), str(folder)], check=True)
        jane.fill(folder)
    return folder


FITS = {"Backend Engineer": [], "Tech Lead": [{"kind": "hard", "what": "an Italian work permit"}]}


def answer(task, home):
    """What a made-up agent writes for one task file of flow.mjs."""
    label = re.match(r"# (.*?) \(role", task).group(1)
    ids = sorted(set(re.findall(r"\bP[0-9a-f]{8}\b", task)))
    if label.startswith("fit-cheap"):
        return {"jobs": [{"id": i, "place": "in", "title": "go", "why": ""} for i in ids]}
    if label.startswith("fit-req"):
        return {"jobs": [{"id": i, "verdict": "go", "gaps": [], "must_haves": ["Java"]} for i in ids]}
    if label.startswith("prep-fit"):
        rows = json.loads((home / "out" / "jobs" / "Acme.json").read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else rows["jobs"]
        return {
            "company": "Acme",
            "jobs": [
                {
                    "id": j["id"],
                    "title": j["title"],
                    "apply_url": j["url"],
                    "open": "yes",
                    "action": "apply",
                    "reason": "",
                    "platform": "Greenhouse",
                    "variant": "Backend",
                    "salary": 0,
                    "letter_field": "no",
                    "questions": [],
                    "must_haves": ["Java"],
                    "hires_in": [],
                    "read": "full",
                    "gaps": FITS[j["title"]],
                    "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}],
                }
                for j in rows
                if j["id"] in ids
            ],
        }
    if label.startswith("prep-jobs"):
        path = str(home / "out" / "acme-1.json")
        job = next(i for i in ids if i in task)
        prep = {
            "company": "Acme",
            "jobs": [
                {
                    "id": job,
                    "title": "Backend Engineer",
                    "apply_url": f"https://boards.example.com/acme/{job}",
                    "action": "apply",
                    "platform": "Greenhouse",
                    "platform_key": "greenhouse",
                    "variant": "Backend",
                    "salary": 0,
                    "setup": "",
                    "cv_pdf": "CVs/Jane-Doe-CV-Backend.pdf",
                    "letter_pdf": "",
                    "letter_txt": "",
                    "needs": [],
                    "answers": [{"question": "Notice period?", "answer": "Two weeks", "key": "notice_period"}],
                    "notes": "",
                    "review": "due",
                }
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(prep, f)
        return f"wrote {path}"
    if label.startswith("review-jobs"):
        path = str(home / "out" / "acme-1.json")
        prep = json.loads(open(path, encoding="utf-8").read())
        for j in prep["jobs"]:
            j["review"] = "done"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(prep, f)
        return {"file": path, "jobs_checked": 1, "fixes": [], "open_issues": []}
    if "excl-" in label:
        return {"verdict": "allow", "hits": [], "ties": [], "checks": [], "notes": "nothing found"}
    raise AssertionError(f"no answer for {label}")


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_a_day_from_the_search_to_the_answer(home, cli, job, tmp_path):
    lead = "<p>" + "You plan the roadmap of the claims product and speak to insurers on the phone. " * 6 + "</p>"
    board = [
        ("Backend Engineer", "Rome, Italy", TEXT),
        ("Tech Lead", "Rome, Italy", lead),
        ("Sales Manager", "Rome, Italy", TEXT),
        ("Backend Engineer", "Madrid, Spain", TEXT),
    ]
    web, out = home / "web", home / "out"
    web.mkdir()
    out.mkdir()
    (web / "greenhouse-acme.json").write_text(
        json.dumps(
            {
                "jobs": [
                    {
                        "id": n,
                        "title": title,
                        "absolute_url": f"https://boards.example.com/acme/{n}",
                        "content": text,
                        "location": {"name": place},
                        "first_published": ago(1),
                    }
                    for n, (title, place, text) in enumerate(board)
                ]
            }
        ),
        encoding="utf-8",
    )
    if job("J1"):
        cli("track.py", "end", "J1", "location")
    cli("collect_postings.py", "--rows", "1", "--from", web, "--out", out / "search.json", "--add")
    cli("workflow_args.py", "--search", out / "search.json", "--script", out / "run.js")

    flow = out / "flow"
    for _ in range(8):
        done = subprocess.run(
            ["node", str(PLUGIN / "cloud" / "flow.mjs"), str(out / "run.js"), str(flow)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if done.returncode != 3:
            break
        for task in (flow / "tasks").glob("*.md"):
            said = answer(task.read_text(encoding="utf-8"), home)
            (flow / "answers" / f"{task.stem}.json").write_text(json.dumps(said), encoding="utf-8")
    assert done.returncode == 0, done.stdout + done.stderr

    cli("track.py", "sync", flow / "journal.jsonl", "--result", flow / "result.json")
    held = [json.loads((home / "apply" / f"{n}.json").read_text(encoding="utf-8"))["jobs"] for n in ("jobs", "ended")]
    new = {j["title"]: {"id": i, **j} for part in held for i, j in part.items() if i.startswith("P")}
    fit = new["Backend Engineer"]
    assert (fit["status"], fit["grade"]) == ("pending", "high")
    assert new["Tech Lead"]["status"] == "skipped" and "Italian work permit" in new["Tech Lead"]["note"]
    assert fit["id"] in cli("track.py", "queue")

    cli("track.py", "brief", fit["id"], "--out", out)
    brief = (out / f"{fit['id']}.txt").read_text(encoding="utf-8")
    assert "Notice period? => Two weeks" in brief and "Jane-Doe-CV-Backend.pdf" in brief
    cli("track.py", "sent", fit["id"], "cv=Backend", "letter=none", "sent on Greenhouse")
    cli("track.py", "step", fit["id"], "add", "name=First call", "date=2030-01-10", "time=15:00")
    cli("track.py", "outcome", fit["id"], "rejected", ago(0))
    ended = job(fit["id"])
    assert ended["status"] == "submitted" and ended["outcome"]["kind"] == "rejected"
    assert fit["id"] not in cli("track.py", "check")
