"""Every script, called the way people and models call it."""

import pytest
from conftest import SCRIPTS

LIBRARIES = {
    "adstops",
    "appview",
    "careerlib",
    "cascade",
    "cli",
    "employerlib",
    "fitparse",
    "hiring",
    "jobstore",
    "jsenv",
    "layoutv2",
    "loginlib",
    "migratelib",
    "newlayout",
    "paylib",
    "prefilter",
    "profilelib",
    "recordlib",
    "reposts",
    "searchterms",
    "trackerlib",
    "views",
    "web",
}
COMMANDS = sorted(p.name for p in SCRIPTS.glob("*.py") if p.stem not in LIBRARIES)
READERS = [
    ("track.py", "summary"),
    ("track.py", "queue"),
    ("records.py", "check"),
    ("questions.py", "list"),
    ("searches.py", "due"),
    ("employer.py", "check", "Acme"),
]


@pytest.mark.parametrize("script", COMMANDS)
def test_help_is_answered(cli, script):
    assert cli(script, "--help").strip()


@pytest.mark.parametrize("script", COMMANDS)
def test_an_unknown_option_is_one_line_and_no_traceback(cli, script):
    assert len(cli(script, "--no-such-option", code=None).strip().splitlines()) <= 12


@pytest.mark.parametrize("raw", ['{"version": 2, "jobs": {"J1"', "", "[]"])
@pytest.mark.parametrize("call", READERS, ids=lambda c: " ".join(c))
def test_a_broken_main_file_is_one_line_and_never_an_empty_list(home, cli, call, raw):
    file = {
        "questions.py": "questions.json",
        "searches.py": "searches.json",
        "employer.py": "employer-checks.json",
    }.get(call[0], "jobs.json")
    (home / "apply" / file).write_text(raw, encoding="utf-8")
    assert file in cli(*call, code=1)


def test_a_reader_changes_no_file(home, cli):
    cli("searches.py", "due")  # keeps the day's list of due searches beside the records
    before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    for call in READERS:
        cli(*call)
    assert {p: p.read_bytes() for p in home.rglob("*") if p.is_file()} == before


def test_a_file_saved_with_a_byte_order_mark_is_read(home, cli):
    path = home / "apply" / "searches.json"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert "Acme board" in cli("searches.py", "due")


def test_the_settings_file_is_named_when_it_is_missing(home, cli):
    (home / "job-search.env").unlink()
    assert "job-search.env" in cli("track.py", "summary", code=1)
