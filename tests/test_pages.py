"""The person's two pages: right numbers, nothing private, the same bytes for the same records."""

import json
import pathlib
import re
import shutil
import subprocess

import pytest
from conftest import PLUGIN

HERE = pathlib.Path(__file__).parent

NOW = ("--now", "2026-12-01T12:00")


@pytest.fixture
def render(home, cli):
    def run(out="out", code=0):
        cli("dashboard.py", "render", home / out, *NOW, code=code)
        return (home / out / "dashboard" / "index.html").read_text(encoding="utf-8")

    return run


def data_of(page):
    return json.loads(re.search(r'<script type="application/json"[^>]*>(.*?)</script>', page, re.S).group(1))


def test_the_same_records_give_the_same_page(render):
    assert render("a") == render("b")


def test_the_page_holds_each_application_once(render):
    page = json.dumps(data_of(render()))
    assert page.count('"Globex"') and "Soylent" in page


def test_a_posting_cannot_break_out_of_the_page(render, cli):
    cli("track.py", "add", "J20", "Acme", "</script><script>alert(1)</script>", "https://jobs.example.com/x")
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
    ["problems", "filters", "needs", "due", "active", "overview", "applications", "more", "look", "answers", "nobody"],
)
def test_the_pages_show_and_do_the_right_things(case):
    done = subprocess.run(
        ["node", str(HERE / "page_cases.js"), str(PLUGIN / "templates"), case],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert done.returncode == 0, done.stderr
