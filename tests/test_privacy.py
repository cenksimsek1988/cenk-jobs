"""What must never leave the person's folder."""

import subprocess

import pytest
from conftest import ROOT


def test_a_problem_is_logged_without_the_pay_figure(home, cli):
    cli("run.py", "start", "by-hand")
    cli("run.py", "problem", "search", "the form asks for 75000 EUR a year")
    log = (home / "apply" / "usage-log.jsonl").read_text(encoding="utf-8")
    assert "the form asks" in log and "75000" not in log


@pytest.mark.parametrize("part", ["fit", "letter", "form", "review", "screen"])
def test_no_part_an_agent_reads_holds_the_birth_date_or_a_pay_figure(cli, part):
    said = cli("career.py", "part", part)
    assert "1990-04-01" not in said and "60000" not in said


def test_no_command_prints_a_guarded_profile_value(cli):
    for call in (
        ("track.py", "list"),
        ("track.py", "show", "J6"),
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
        input="\n".join(sorted(names)).encode(),  # bytes: on Windows a text would end each name with \r
        capture_output=True,
    ).stdout.decode()
    assert sorted(names - set(out.splitlines())) == []


def test_no_file_of_the_repository_holds_a_card_or_a_token():
    shown = subprocess.run(
        ["git", "grep", "-lE", r"(sk-ant-|ghp_|github_pat_|AKIA)[A-Za-z0-9_-]{16,}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout
    assert shown == ""
