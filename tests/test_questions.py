"""What is asked of the person, and where each answer goes."""

import json

import pytest


@pytest.fixture
def ask(cli):
    """Asks a question and gives its id: ask("job", "Why us?", "job=J6")."""
    return lambda *words: cli("questions.py", "add", *words).split()[0]


@pytest.fixture
def record(home, cli):
    """The answers of the page, as saved from it: record({"fact-notice": "two weeks"}) -> what was printed."""

    def run(answers):
        folder = home / "page" / "answers"
        folder.mkdir(parents=True)
        for question, answer in answers.items():
            (folder / f"{question}.json").write_text(json.dumps({"answer": answer}), encoding="utf-8")
        return cli("questions.py", "record", home / "page")

    return run


def test_a_question_once_answered_goes_into_the_form_answers(home, cli):
    cli("questions.py", "add", "fact", "How long is your notice?", "key=relocation", "job=J6")
    cli("questions.py", "answer", "fact-relocation", "Yes, inside Italy")
    assert "Yes, inside Italy" in (home / "career-records" / "career.json").read_text(encoding="utf-8")
    cli("questions.py", "add", "fact", "Would you move?", "key=relocation", code=1)


def test_a_private_answer_stays_in_the_profile(home, cli):
    cli("questions.py", "add", "fact", "Any allergy?", "key=allergies", "personal=yes", "job=J6")
    cli("questions.py", "answer", "fact-allergies", "peanuts")
    assert "peanuts" not in (home / "career-records" / "career.json").read_text(encoding="utf-8")
    assert "peanuts" in (home / "profile" / "profile.json").read_text(encoding="utf-8")


def test_an_answered_question_ends_the_wait_it_was_for(cli, job):
    out = cli("questions.py", "add", "general", "Which city?", "job=J1")
    question = out.split()[0]
    cli("track.py", "wait", "J1", "needs-person", "which city", f"question={question}")
    cli("questions.py", "answer", question, "Rome")
    assert job("J1")["status"] == "found" and not job("J1").get("todo")


def test_a_task_is_asked_and_done(cli, ask, record):
    task = ask("task", "Read Acme's message", "link=https://mail.example.com/1", "kind=message", "mail=m1")
    assert task in cli("questions.py", "list")
    assert "its mail m1: label it done" in record({task: "done"})
    assert task not in cli("questions.py", "list")


def test_typed_text_of_the_page_is_read_before_it_is_recorded(cli, ask, record, job):
    question = ask("job", "Why Vandelay?", "job=J6")
    said = record({question: "ask me later"})
    assert "read first" in said and question in cli("questions.py", "list")
    cli("questions.py", "answer", question, "Its products", "--typed", "coz products")
    given = job("J6")["prep"]["answers"][-1]
    assert (given["question"], given["answer"], given["typed"]) == ("Why Vandelay?", "Its products", "coz products")


@pytest.mark.parametrize("answer, status", [("skip", "skipped"), ("decline", "declined"), ("apply", "pending")])
def test_a_button_decides_whether_a_job_goes_on(ask, record, job, answer, status):
    question = ask("job", "Apply still?", "job=J6", "options=apply:Apply|skip:Skip it|decline:Decline")
    record({question: answer})
    assert job("J6")["status"] == status


def test_an_answer_that_is_no_button_is_refused(cli, ask):
    question = ask("job", "Apply still?", "job=J6", "options=apply:Apply|skip:Skip it")
    assert "it takes apply, skip" in cli("questions.py", "answer", question, "perhaps")


def test_excluding_an_employer_ends_its_open_jobs(cli, ask, record, job):
    question = ask("decision", "Allow Vandelay?", "employer=Vandelay", "category=defence", "job=J6")
    record({question: "exclude"})
    assert job("J6")["status"] == "excluded"
    assert json.loads(cli("employer.py", "check", "Vandelay"))[0]["verdict"] == "exclude"


def test_discuss_keeps_a_question_open(cli, ask, record):
    question = ask("decision", "Allow Vandelay?", "employer=Vandelay", "category=defence", "job=J6")
    assert "discuss with the person" in record({question: "discuss"})
    assert question in cli("questions.py", "list")


def test_an_employer_is_asked_about_once_it_answered(home, cli):
    finding = ("flagged", "level=indirect", "fact=owned by an arms maker", "source=https://news.example.com/1")
    cli("employer.py", "record", "Globex", "defence", *finding)
    cli("dashboard.py", "render", home / "out")
    assert "ask-globex" not in cli("questions.py", "list")
    cli("track.py", "step", "J2", "add", "name=Call", "date=2030-01-10")
    cli("dashboard.py", "render", home / "out")
    assert "ask-globex" in cli("questions.py", "list")


def test_a_question_about_a_job_goes_when_the_job_is_sent(home, cli, ask):
    question = ask("job", "Why Vandelay?", "job=J6")
    cli("track.py", "sent", "J6", "cv=Backend", "letter=none")
    cli("dashboard.py", "render", home / "out")
    assert question not in cli("questions.py", "list")


def test_a_question_asked_again_shows_the_answer_before(home, cli, ask):
    question = ask("fact", "Would you move?", "key=relocation")
    cli("questions.py", "answer", question, "No")
    ask("fact", "Would you move?", "key=relocation", "--replace")
    cli("dashboard.py", "render", home / "out")
    assert '"earlier":{"answer":"No","date":"20' in (home / "out" / "questions" / "index.html").read_text(
        encoding="utf-8"
    )
