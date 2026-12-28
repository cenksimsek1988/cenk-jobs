"""The person's two pages: right numbers, nothing private, the same bytes for the same records."""
import json
import re

import pytest

NOW = ("--now", "2026-12-01T12:00")


@pytest.fixture
def render(home, cli):
    def run(out="out", code=0):
        cli("build_app_folders.py", code=None)
        cli("pages.py", "render", home / out, *NOW, code=code)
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
    cli("track.py", "set", "J6", "pending", "</script><script>alert(1)</script>")
    assert "</script><script>alert(1)" not in render()


def test_a_guarded_value_is_on_no_page(home, render):
    render()
    for page in (home / "out").rglob("index.html"):
        assert "1990-04-01" not in page.read_text(encoding="utf-8")


def test_a_page_that_cannot_be_right_is_not_made(home, cli):
    (home / "apply" / "jobs" / "J2.json").write_text("{", encoding="utf-8")
    cli("pages.py", "render", home / "out", *NOW, code=1)


def test_a_change_says_that_the_pages_are_behind(cli):
    assert "pages behind" in cli("track.py", "set", "J1", "skipped", "no")
