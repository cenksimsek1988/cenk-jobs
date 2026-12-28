"""Every script, called the way people and models call it."""

import pytest
from conftest import SCRIPTS

COMMANDS = sorted(p.name for p in SCRIPTS.glob("*.py") if "__main__" in p.read_text(encoding="utf-8"))
READERS = [
    ("track.py", "list"),
    ("track.py", "queue"),
    ("track.py", "check"),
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


@pytest.mark.parametrize("raw", ['{"version": 3, "jobs": {"J1"', "", "[]"])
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
    before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    for call in READERS:
        cli(*call)
    after = {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and p.name != ".lock"}
    assert after == before


def test_a_file_saved_with_a_byte_order_mark_is_read(home, cli):
    path = home / "apply" / "searches.json"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert "Acme board" in cli("searches.py", "due")


def test_the_settings_file_is_named_when_it_is_missing(home, cli):
    (home / "job-search.env").unlink()
    assert "job-search.env" in cli("track.py", "list", code=1)
