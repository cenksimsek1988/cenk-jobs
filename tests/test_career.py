"""The career record: what an agent may read of it, how a fact gets in, and the story cards."""

import json

import pytest
from conftest import SCRIPTS

PARTS = json.loads((SCRIPTS.parent / "templates" / "career-parts.json").read_text(encoding="utf-8"))
STORY = """---
title: Moved payments to Kafka
topics: [kafka streams, leadership]
when: 2021 - 2022
sources: [R1]
---

## Situation
Messages were lost in payments-core at 3f2a9bc.

## Task
Keep every message.

## Action
Moved it to Kafka.

## Result
None lost since.

## Today
A smaller first step.
"""
REFERENCE = {
    "id": "R1",
    "type": "commit",
    "project": "payments",
    "repo": "acme/payments-core",
    "commit": "3f2a9bc",
    "date": "2021-05-01",
    "proves": "the move",
    "status": "verified",
}


@pytest.fixture
def career(home):
    path = home / "career-records" / "career.json"
    return lambda: json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def story(home):
    folder = home / "career-records"
    (folder / "stories").mkdir()
    (folder / "stories" / "kafka.md").write_text(STORY, encoding="utf-8")
    (folder / "references.json").write_text(json.dumps({"version": 1, "references": [REFERENCE]}), encoding="utf-8")
    return folder


# --- the parts ---


@pytest.mark.parametrize("part", ["fit", "form", "letter", "review", "screen"])
def test_a_part_is_short_and_its_lines_are_too(cli, part):
    said = cli("career.py", "part", part)
    assert len(said) <= PARTS[part]["budget"]
    assert max(map(len, said.splitlines())) < 2000  # a reading tool cuts a longer line


@pytest.mark.parametrize("part", ["fit", "screen"])
def test_the_agents_that_read_postings_get_no_contact(cli, part):
    said = cli("career.py", "part", part)
    assert "jane@example.com" not in said and "555 0100" not in said


@pytest.mark.parametrize("part", ["fit", "form", "letter", "review"])
def test_nothing_unconfirmed_and_no_source_goes_into_a_part(cli, part):
    said = cli("career.py", "part", part)
    assert "nightly run" not in said and "2027-01-10" not in said and "3f2a9bc" not in said


def test_each_part_holds_what_its_agent_works_with(cli):
    fit, letter, form, screen = (cli("career.py", "part", p) for p in ("fit", "letter", "form", "screen"))
    assert fit.index("English") < fit.index("Acme Bank") < fit.index("Kafka") and "Remote in Italy, or Rome" in fit
    assert "Moved payments to Kafka" in letter and "AWS certification" in letter
    assert "notice_period: Two weeks" in form and "jane@example.com" in form
    assert "No arms makers" in screen and "Initech stays allowed" in screen


def test_what_was_learned_is_found_by_a_word_and_never_whole_in_a_part(cli):
    assert "on-call rota" not in cli("career.py", "part", "letter") + cli("career.py", "part", "review")
    assert "on-call rota" in cli("career.py", "find", "terraform, KAFKA")
    assert "names none" in cli("career.py", "find", "3f2a9bc")


def test_what_was_learned_of_a_skill_is_found_by_its_name_only(home, monkeypatch, career):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import career as record
    import jsenv

    held, env = career(), jsenv.load(str(home / "job-search.env"))
    held["skills"]["levels"][0]["items"] += ["C#, Go"]
    held["learnings"] += [
        {"date": "2026-11-06", "fact": "Wrote the C# client"},
        "Go: two small tools",  # an older record's plain line
        {"date": "2026-11-07", "fact": "Python, " + "a very long story " * 10},
        {"date": "2026-11-08", "fact": "Python: the reports"},
    ]
    (home / "career-records" / "career.json").write_text(json.dumps(held), encoding="utf-8")
    rota = "2026-11-05: Ran the Kafka on-call rota for two years"
    assert record.about(env, ["Kafka at scale", "C# or Go"]) == [
        "2026-11-06: Wrote the C# client",
        "Go: two small tools",
        rota,
    ]
    assert record.about(env, ["go on-call for two years"]) == []
    assert record.about(env, ["Python"], budget=60) == ["2026-11-08: Python: the reports"]


# --- one value ---


def test_a_new_answer_keeps_the_old_one_in_the_history(home, cli, career):
    cli("career.py", "set", "form_answers.notice_period", "2 months", "--old", "1 month", code=3)
    cli("career.py", "set", "form_answers.notice_period", "2 months", "--old", "Two weeks")
    assert career()["form_answers"]["notice_period"] == "2 months"
    assert "Two weeks" in (home / "career-records" / "career-history.jsonl").read_text(encoding="utf-8")


def test_a_key_is_never_made_by_a_typo(cli, career):
    cli("career.py", "set", "form_answers.notice_priod", "2 months", code=1)
    cli("career.py", "add", "experience.acme-bank.notes", "Led four people")
    assert career()["experience"][0]["notes"] == "Led four people" and "notice_priod" not in career()["form_answers"]


def test_an_answer_nobody_gave_or_confirmed_is_never_a_guess(cli):
    assert "Two weeks" in cli("career.py", "answers", "notice_period")
    for key in ("relocation", "start_date"):
        assert "not in the records" in cli("career.py", "answers", key, code=1)


@pytest.mark.parametrize(
    "fact", ["I led Acme's team", "Earned 75000 EUR at Acme", "Had the top salary", "x" * 201, 'Said "never again"']
)
def test_a_learned_fact_is_one_plain_line_without_pay(cli, career, fact):
    cli("career.py", "learn", fact, "--source", "chat", code=1)
    cli("career.py", "learn", "Led the move to Java 21", "--source", "chat")
    cli("career.py", "learn", "led the move to java 21", "--source", "chat")
    assert len(career()["learnings"]) == 2


def test_the_persons_own_facts_are_not_kept_here(cli):
    assert "profilelib.py" in cli("career.py", "set", "person.phone", "1", code=1)


def test_the_career_record_is_never_written_where_the_records_do_not_live(home, cli, career):
    with open(home / "job-search.env", "a", encoding="utf-8") as f:
        f.write("RECORDS_HOME=the cloud\n")
    assert "REFUSED" in cli("career.py", "learn", "Led the move to Java 21", "--source", "chat", code=1)
    assert len(career()["learnings"]) == 1


def test_a_citys_pay_is_kept_under_any_spelling(cli):
    cli("career.py", "pay", "İstanbul", "--set", "75000 EUR gross a year")
    assert "75000 EUR" in cli("career.py", "pay", "istanbul")


# --- the story cards ---


def test_a_topic_finds_its_card_without_the_sources(cli, story):
    assert "kafka: Moved payments to Kafka" in cli("career.py", "stories")
    said = cli("career.py", "stories", "--topic", "Kafka,cobol")
    assert "None lost since." in said and "payments-core" not in said and "3f2a9bc" not in said and "R1" not in said
    assert "None lost" not in cli("career.py", "stories", "--topic", "cobol")


def test_a_card_and_its_references_are_checked(cli, story):
    assert "payments-core" in cli("career.py", "stories", "--check", code=1)
    card = story / "stories" / "kafka.md"
    card.write_text(STORY.replace("payments-core at 3f2a9bc", "one service"), encoding="utf-8")
    cli("career.py", "stories", "--check")
    card.write_text(STORY.replace("[R1]", "[R1, R7]"), encoding="utf-8")
    assert "no reference R7" in cli("career.py", "stories", "--check", code=1)
