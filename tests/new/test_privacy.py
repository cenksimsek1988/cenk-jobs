"""What must never leave the person's folder."""

import subprocess

import pytest
from conftest import ROOT

PRIVATE = ("jane@example.com", "+39 06 555 0100", "Jane Doe", "1990-04-01")


def test_the_usage_report_names_no_person_and_no_employer(home, cli):
    cli("run.py", "start", "local_1", "by-hand")
    cli("run.py", "problem", "local_1", "search", "Jane Doe called +39 06 555 0100, jane@example.com about the call")
    text = cli("usage.py", "report")
    assert not [p for p in PRIVATE if p in text]


@pytest.mark.parametrize("part", ["fit", "letter", "form", "review", "screen", "facts"])
def test_no_part_an_agent_reads_holds_the_birth_date(cli, part):
    assert "1990-04-01" not in cli("career_view.py", part)


def test_no_command_prints_a_guarded_profile_value(cli):
    for call in (
        ("track.py", "summary"),
        ("records.py", "show", "J6"),
        ("questions.py", "list"),
        ("track.py", "queue"),
    ):
        assert "1990-04-01" not in cli(*call)


def test_git_ignores_the_records(home):
    names = {p.relative_to(home).as_posix() for p in home.rglob("*") if p.is_file()} - {"profile/profile.json"}
    names |= {
        "apply/drops.jsonl",
        "apply/pages.json",
        "apply/from-pc.json",
        "apply/letters/J1.pdf",
        "apply/postings/J1.md",
    }
    out = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin"],
        cwd=ROOT,
        input="\n".join(sorted(names)),
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    assert sorted(names - set(out)) == []


def test_no_file_of_the_repository_holds_a_card_or_a_token():
    shown = subprocess.run(
        ["git", "grep", "-lE", r"(sk-ant-|ghp_|github_pat_|AKIA)[A-Za-z0-9_-]{16,}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout
    assert shown == ""
