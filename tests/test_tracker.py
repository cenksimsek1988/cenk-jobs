"""One job's way: found, sent, answered, ended."""

import json

import pytest

PAST, FUTURE = "2026-12-02", "2030-01-10"


def test_a_job_is_added_with_its_link_and_place(cli, job):
    cli(
        "track.py",
        "add",
        "J20",
        "Cyberdyne",
        "Backend Engineer",
        "https://jobs.example.com/new",
        "location=Rome, Italy",
    )
    assert (job("J20")["status"], job("J20")["location"]) == ("found", "Rome, Italy")


def test_an_application_sent_keeps_its_cv_letter_and_day(cli, job):
    cli("track.py", "sent", "J6", "cv=Backend", "letter=none", "sent on Greenhouse")
    sent = job("J6")
    assert sent["status"] == "submitted" and sent["applied"] and sent["cv_variant"] == "Backend"
    assert sent["note"] == "sent on Greenhouse"


@pytest.mark.parametrize("args", [("set", "J2", "closed", "x"), ("end", "J2", "fit-hard")])
def test_a_sent_job_is_never_ended_as_if_it_were_not_sent(cli, job, args):
    cli("track.py", *args, code=1)
    assert job("J2")["status"] == "submitted"


def test_ending_a_job_keeps_the_reason_and_drops_its_to_dos(cli, job):
    cli("track.py", "todo", "J1", "add", "click", "fill the form")
    cli("track.py", "end", "J1", "repost", "J2")
    ended = job("J1")
    assert (ended["status"], ended["reason"], ended["reason_detail"]) == ("skipped", "repost", "J2")
    assert not ended.get("todo")


def test_a_batch_writes_the_good_lines_and_names_the_bad_one(home, cli, job):
    (home / "lines.txt").write_text("J1\tskipped\tno\nJ99\tskipped\tno\n", encoding="utf-8")
    assert "J99" in cli("track.py", "set", "--file", "lines.txt")
    assert job("J1")["status"] == "skipped"


def test_signing_in_frees_the_job_that_waited_for_it(cli, job):
    cli("track.py", "signed-in", "Workday · Wonka")
    assert job("J7")["status"] == "pending" and not job("J7").get("todo") and not job("J7").get("waits_on")


def test_a_wait_names_what_the_person_must_do_once(cli, job):
    for _ in range(2):
        cli("track.py", "wait", "J1", "needs-person", "write the essay")
    assert job("J1")["status"] == "needs-person"
    assert [t["text"] for t in job("J1")["todo"]] == ["write the essay"]


def test_the_queue_lists_the_fits_not_sent_yet_the_ready_one_first(cli):
    rows = [line.split(" | ")[1] for line in cli("track.py", "queue").splitlines() if " | " in line]
    assert rows == ["J6", "J7"]


def test_a_hiring_step_is_kept_with_its_day_and_kind(cli, job):
    cli("track.py", "step", "J3", "add", "name=Tech call", f"date={FUTURE}", "time=15:00", "kind=interview")
    (step,) = job("J3")["process"]["steps"]
    assert (step["name"], step["date"], step["kind"]) == ("Tech call", FUTURE, "interview")


@pytest.mark.parametrize("bad", [["name=Call"], ["name=Call", "date=tomorrow"], ["name=Call", "date=2030-13-40"]])
def test_a_step_with_no_real_day_is_refused(cli, job, bad):
    cli("track.py", "step", "J3", "add", *bad, code=1)
    assert "process" not in job("J3") or not job("J3")["process"].get("steps")


def test_a_next_step_means_the_held_one_was_passed(cli, job):
    cli("track.py", "step", "J3", "add", "name=Call", f"date={PAST}")
    cli("track.py", "step", "J3", "done", "1", PAST)
    cli("track.py", "step", "J3", "add", "name=Interview", f"date={FUTURE}")
    assert job("J3")["process"]["steps"][0]["result"] == "passed"


def test_a_rejection_is_an_outcome_and_fails_the_last_step(cli, job):
    cli("track.py", "step", "J3", "add", "name=Call", f"date={PAST}")
    cli("track.py", "step", "J3", "done", "1", PAST)
    cli("track.py", "outcome", "J3", "rejected", "2026-12-05", "reason=another candidate")
    process = job("J3")["process"]
    assert (process["outcome"]["kind"], process["steps"][0]["result"]) == ("rejected", "failed")


def test_a_second_outcome_keeps_the_first(cli, job):
    cli("track.py", "outcome", "J3", "closed", "2026-12-01")
    cli("track.py", "outcome", "J3", "rejected", "2026-12-05")
    assert job("J3")["process"]["outcome"]["kind"] == "rejected" and "2026-12-01" in json.dumps(job("J3")["process"])


def test_two_weeks_with_no_word_is_no_answer(cli, job):
    cli("track.py", "no-answer", "--apply")
    assert {j: (job(j).get("process") or {}).get("stage") for j in ("J2", "J3")} == {
        "J2": "no-answer",
        "J3": "no-answer",
    }


def test_a_receipt_counts_as_a_word(cli, job):
    import datetime

    cli("track.py", "received", "J3", datetime.date.today().isoformat())
    cli("track.py", "no-answer", "--apply")
    assert (job("J3")["process"]).get("stage") != "no-answer"


def test_a_to_do_goes_by_its_number(cli, job):
    for text in ("one", "two"):
        cli("track.py", "todo", "J1", "add", "task", text)
    cli("track.py", "todo", "J1", "done", "1")
    assert [t["text"] for t in job("J1")["todo"]] == ["two"]


def test_a_write_to_an_archived_job_brings_it_back_whole(home, cli, job):
    cli("track.py", "outcome", "J90", "closed", "2026-12-01")
    back = job("J90")
    assert back["applied"] == "2026-08-01" and back["process"]["outcome"]["kind"] == "closed"
    assert "J90" not in "".join(p.read_text(encoding="utf-8") for p in (home / "apply" / "archive").glob("2*.jsonl"))


def test_a_new_role_keeps_the_old_title_in_the_history(cli, job):
    cli("track.py", "role", "J1", "Staff Engineer")
    assert job("J1")["title"] == "Staff Engineer" and "Backend Engineer" in json.dumps(job("J1")["history"])


def test_the_replies_are_counted_by_grade(cli):
    cli("track.py", "outcome", "J2", "rejected", "2026-12-01")
    total = [line.split() for line in cli("track.py", "replies").splitlines() if line.startswith("total")][0]
    assert total[1:4] == ["3", "0", "2"]  # sent, invited, rejected: J2, J3 and the archived J90
