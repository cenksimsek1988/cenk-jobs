"""What goes into a form, and what never does."""

import pytest


@pytest.fixture
def brief(cli, home):
    def read(job):
        said = cli("track.py", "brief", job, "--out", home / "briefs", code=None)
        path = home / "briefs" / f"{job}.txt"
        return path.read_text(encoding="utf-8") if path.exists() else said

    return read


def test_a_brief_holds_the_answers_the_link_and_the_contact(brief):
    text = brief("J6")
    assert "Notice period? => Two weeks" in text and "https://jobs.example.com/J6/apply" in text
    assert "jane@example.com" in text


def test_a_guarded_value_is_never_in_a_brief(brief):
    assert "1990" not in brief("J6")


@pytest.mark.parametrize("ask_first, sending", [("send,free_text", "ask first"), ("free_text", "alone"), ("", "alone")])
def test_a_brief_says_whether_to_send_alone(home, brief, ask_first, sending):
    env = home / "job-search.env"
    env.write_text(
        env.read_text(encoding="utf-8").replace("ASK_FIRST=send,free_text", f"ASK_FIRST={ask_first}"), encoding="utf-8"
    )
    assert f"sending: {sending}\n" in brief("J6")


@pytest.mark.parametrize(
    "job, why", [("J2", "already"), ("J4", "skipped"), ("J5", "closed"), ("J8", "exclude"), ("J90", "already")]
)
def test_no_brief_for_a_job_sent_ended_or_excluded(brief, job, why):
    text = brief(job)
    assert text.startswith("no brief") and why in text


def test_an_unknown_id_writes_no_brief_and_keeps_the_others(cli, home, brief):
    brief("J6")
    cli("track.py", "brief", "J99", "--out", home / "briefs", code=1)
    assert (home / "briefs" / "J6.txt").exists()
