"""The person's two pages: right numbers, nothing private, the same bytes for the same records."""

import json
import pathlib
import shutil
import subprocess

import pytest
from conftest import PLUGIN, read_page

HERE = pathlib.Path(__file__).parent

NOW = ("--now", "2026-12-01T12:00")


@pytest.fixture
def render(home, cli):
    def run(out="out", code=0):
        cli("dashboard.py", "render", home / out, *NOW, code=code)
        return (home / out / "dashboard" / "index.html").read_text(encoding="utf-8")

    return run


def test_the_same_records_give_the_same_page(render):
    assert render("a") == render("b")


def test_the_page_holds_each_application_once(render):
    ids = [row["id"] for row in read_page(render())["applications"]]
    assert sorted(ids) == ["J1", "J2", "J3", "J6", "J7", "J90"]  # not one that ended unsent, nor an excluded employer's


def test_an_event_of_the_calendar_is_a_row_with_its_job_and_its_call(home, cli):
    when = {"start": {"dateTime": "2030-01-05T10:00:00+01:00"}, "end": {"dateTime": "2030-01-05T10:30:00+01:00"}}
    mine = {"id": "e1", "summary": "Job search · Call", "location": "https://meet.example.com/1", **when}
    other = {"id": "e2", "summary": "Dentist", **when}
    cli("track.py", "step", "J2", "add", "name=Call", "date=2030-01-05", "event=e1")
    # the answer as the calendar tool gives it, with an empty list before the events
    (home / "events.json").write_text(json.dumps({"defaultReminders": [], "items": [mine, other]}), encoding="utf-8")
    cli("dashboard.py", "render", home / "out", "--calendar", home / "events.json", *NOW)
    (row,) = read_page((home / "out" / "dashboard" / "index.html").read_text(encoding="utf-8"))["events"]
    assert (row["title"], row["job"], row["where"], row["call"]) == ("Call", "J2", "", True)
    assert row["link"] == "https://meet.example.com/1"


def test_a_sign_in_is_work_only_when_something_waits_for_it(render, cli):
    for site in ("Greenhouse", "Lever"):
        cli("logins.py", "set", site, "expired")
    cli("track.py", "wait", "J1", "account-needed", "make an account", "login=Lever")
    keys = [row["key"] for row in read_page(render())["actions"]]
    assert "login:site:lever" in keys and "login:site:greenhouse" not in keys


def test_a_published_page_is_behind_once_the_records_change(home, cli):
    env = home / "job-search.env"
    link = "https://claude.ai/artifact/d"
    env.write_text(env.read_text(encoding="utf-8").replace("DASHBOARD_URL=", f"DASHBOARD_URL={link}"), encoding="utf-8")
    assert f"publish: dashboard -> over {link}" in cli("dashboard.py", "render", home / "out")
    cli("dashboard.py", "published", home / "out", "dashboard")
    assert "up to date" in cli("dashboard.py", "check")
    assert "unchanged: dashboard" in cli("dashboard.py", "render", home / "out")
    cli("track.py", "sent", "J6", "cv=Backend", "letter=none")
    assert "behind the records: dashboard" in cli("dashboard.py", "check")


def test_a_posting_cannot_break_out_of_the_page(render, cli):
    cli("track.py", "add", "Acme", "</script><script>alert(1)</script>", "https://jobs.example.com/x", "id=J20")
    cli("track.py", "sent", "J20", "cv=Backend", "letter=none", "sent")
    page = render()
    assert "alert(1)" in page and "<script>alert(1)" not in page


def test_a_guarded_value_is_on_no_page(home, render):
    render()
    for page in (home / "out").rglob("index.html"):
        assert "1990-04-01" not in page.read_text(encoding="utf-8")


def test_a_page_that_cannot_be_right_is_not_made(home, cli):
    (home / "apply" / "jobs.json").write_text("{", encoding="utf-8")
    cli("dashboard.py", "render", home / "out", *NOW, code=1)


def test_a_change_says_that_the_pages_are_behind(cli):
    assert "the pages show" in cli("track.py", "set", "J1", "skipped", "no")


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
@pytest.mark.parametrize(
    "case",
    [
        "problems",
        "filters",
        "needs",
        "due",
        "active",
        "overview",
        "applications",
        "more",
        "look",
        "answers",
        "nobody",
        "turkish",
        "words",
        "unreadable",
    ],
)
def test_the_pages_show_and_do_the_right_things(case):
    done = subprocess.run(
        ["node", str(HERE / "page_cases.js"), str(PLUGIN / "templates"), case],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert done.returncode == 0, done.stderr
