"""How a fit check's answer becomes a grade. The table is the rule: a gap that decides, or how many kinds of gaps."""

import json
import sys

import pytest
from conftest import SCRIPTS


@pytest.fixture(scope="module")
def choices():
    sys.path.insert(0, str(SCRIPTS))
    sys.argv = ["choices.py"]
    import choices

    return choices


def gap(*kinds, closest="a neighbouring fact"):
    return [{"kind": k, "what": f"a {k} gap", "closest": closest} for k in kinds]


def req(text, place="must", level="hands_on"):
    return {"text": text, "place": place, "level": level}


JAVA = [req("Java")]


@pytest.mark.parametrize(
    "gaps, requirements, grade",
    [
        ([], JAVA, "high"),
        (gap("domain"), JAVA, "normal"),
        (gap("stack", "stack"), JAVA, "normal"),  # two gaps of one kind are one kind
        (gap("stack", "domain"), JAVA, "long-shot"),
        (gap("stack", "domain", "seniority"), JAVA, "weak"),
        (gap("domain", closest="none"), JAVA, "long-shot"),  # a field with nothing near it counts twice
        (gap("hard"), JAVA, ""),
        (["Go missing"], JAVA, ""),  # a gap in a shape nobody expects decides
        ([], [], "normal"),  # nothing checked is never high
        ([], [req("Kafka", "title", "absent"), req("Java")], ""),  # the title's one technology is absent
        ([], [req("Java", "title"), req("Kafka", "title", "absent")], "long-shot"),
        ([], [req("Senior engineer", "title"), req("Java")], "high"),
    ],
)
def test_the_gaps_give_the_grade(choices, gaps, requirements, grade):
    job = {
        "action": "apply",
        "title": "Engineer",
        "read": "full",
        "gaps": gaps,
        "requirements": requirements,
        "must_haves": [r["text"] for r in requirements],
    }
    assert choices.grade(job)[0] == grade


@pytest.mark.parametrize(
    "grade_of, settings, goes",
    [
        (gap("domain"), {}, True),
        (gap("domain"), {"apply_fits": "high"}, False),
        (gap("stack", "domain"), {}, False),
        (gap("stack", "domain"), {"long_shots": 2}, True),
        (gap("stack", "domain", "seniority"), {"long_shots": 2}, False),
        (gap("stack", "domain", "seniority"), {"weak": 1}, True),
    ],
)
def test_the_persons_settings_say_how_far_down_to_go(choices, grade_of, settings, goes):
    job = {
        "action": "apply",
        "title": "Engineer",
        "read": "full",
        "must_haves": ["Java"],
        "gaps": grade_of,
        "requirements": JAVA,
    }
    assert (choices.grade(job, **settings)[1] == "") == goes


def test_a_posting_not_read_in_full_waits_and_is_no_skip(choices):
    job = {
        "action": "apply",
        "title": "Engineer",
        "read": "summary",
        "must_haves": ["Java"],
        "gaps": [],
        "requirements": JAVA,
    }
    assert choices.grade(job)[0] == "unread"


@pytest.mark.parametrize(
    "title, requirements, other",
    [
        ("Lead Golang Engineer", [], True),
        ("Senior Android Engineer", [], True),
        ("Java Engineer", [req("Python", level="absent")], False),
        ("Backend Engineer", [req("Python", level="absent")], True),
        ("Backend Engineer", [req("Go or similar")], False),
        ("Backend Engineer", [req("TypeScript", level="absent")], False),
        ("Backend Engineer", [req("Go", "nice", "absent")], False),
        ("Java/Kotlin Engineer", [], False),
        ("Google Ads Manager", [], False),
    ],
)
def test_a_role_in_another_programming_language(choices, title, requirements, other):
    settings = {**choices.FIT_DEFAULTS, "work_languages": ["Java"]}
    assert bool(choices.other_language({"title": title, "requirements": requirements}, settings)) == other


@pytest.mark.parametrize(
    "hires_in, out",
    [
        ([], False),
        (["Poland"], True),
        (["Poland", "Italy"], False),
        (["Europe"], False),
        (["Worldwide"], False),
        (["US"], True),
    ],
)
def test_a_posting_that_hires_only_elsewhere(choices, hires_in, out):
    settings = {"scope": {"places": ["Rome", "Italy"], "regions": ["EU"], "not_places": []}}
    assert bool(choices.hires_elsewhere({"hires_in": hires_in}, settings)) == out


@pytest.fixture
def sync(home, cli):
    """Hands the tracker one agent's answer as a finished workflow leaves it: sync("prep-fit:Acme", {...})."""

    def run(label, result, code=0):
        rows = [
            {"type": "started", "agentId": "a", "label": label},
            {"type": "result", "agentId": "a", "result": result},
        ]
        (home / "journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return cli("track.py", "sync", home / "journal.jsonl", code=code)

    return run


def fit(job, **more):
    return {
        "id": job,
        "title": "Backend Engineer",
        "apply_url": f"https://jobs.example.com/{job}",
        "open": "yes",
        "action": "apply",
        "reason": "",
        "platform": "Greenhouse",
        "variant": "Backend",
        "salary": 0,
        "letter_field": "no",
        "questions": [],
        "must_haves": ["Java"],
        "hires_in": [],
        "read": "full",
        "requirements": JAVA,
        "gaps": [],
        **more,
    }


def test_a_hard_gap_skips_the_job_with_its_reason(sync, job):
    sync("prep-fit:Acme", {"company": "Acme", "jobs": [fit("J1", gaps=gap("hard"))]})
    assert job("J1")["status"] == "skipped" and "a hard gap" in job("J1")["note"]


def test_a_result_for_another_employer_changes_nothing(sync, job):
    sync("prep-fit:Cyberdyne", {"company": "Cyberdyne", "jobs": [fit("J1", gaps=gap("hard"))]})
    assert job("J1")["status"] == "found"


def test_the_same_result_twice_changes_nothing_more(sync, job):
    answer = {"company": "Acme", "jobs": [fit("J1", gaps=gap("hard"))]}
    sync("prep-fit:Acme", answer)
    once = job("J1")
    sync("prep-fit:Acme", answer)
    assert job("J1") == once


def test_an_agent_that_failed_skips_nothing(sync, job):
    sync("prep-fit:Acme", None)
    assert job("J1")["status"] == "found"


def test_an_odd_job_in_a_result_costs_that_job_alone(sync, job):
    sync("prep-fit:Acme", {"company": "Acme", "jobs": ["odd", {"id": 7}, fit("J1", gaps=gap("hard"))]})
    assert job("J1")["status"] == "skipped"
