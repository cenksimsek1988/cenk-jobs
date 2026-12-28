"""One whole day on the made-up records: search, screening by made-up agents, the brief, the sending, the answer.

The agents' answers are written here; everything between them is the plugin's own code. A change of the records, the
commands or the workflow that breaks the day fails here, whichever part it is in.
"""

import json
import re
import subprocess
import sys

import home as jane
import pytest
from agents import fit_job, gap, page, screening
from conftest import SCRIPTS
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


def judged(text, ids):
    """The made-up fit check: the lead role asks something nobody of Jane's record can give."""
    permit = [gap("speak to insurers on the phone", "hard")]
    leads = set(re.findall(r'id="(\w+)">\nTitle: Tech Lead', text))
    return {"jobs": [fit_job(i, asks=permit) if i in leads else fit_job(i) for i in ids]}


def test_a_day_from_the_search_to_the_answer(home, cli, job):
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
    cli("collect.py", "--searches", "1", "--pages", web, "--out", out / "search.json")
    form = {"answers": [{"question": "Notice period?", "answer": "Two weeks", "key": "notice_period"}], "needs": []}
    asked = page("https://boards.example.com/acme/0", questions=[{"question": "Notice period?", "kind": "fact"}])
    screening(home, cli, {"fit": judged, "page": asked, "form": form}, "--search", out / "search.json")

    held = [json.loads((home / "apply" / f"{n}.json").read_text(encoding="utf-8"))["jobs"] for n in ("jobs", "ended")]
    new = {j["title"]: {"id": i, **j} for part in held for i, j in part.items() if i.startswith("P")}
    fit = new["Backend Engineer"]
    assert (fit["status"], fit["grade"]) == ("pending", "high")
    assert new["Tech Lead"]["status"] == "skipped" and "insurers on the phone" in new["Tech Lead"]["note"]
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
