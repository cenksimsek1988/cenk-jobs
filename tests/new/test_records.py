"""The record files: nothing lost, nothing half written, every fault one line."""

import concurrent.futures
import json

import pytest


def files(home):
    return {
        p.relative_to(home).as_posix(): p.read_bytes()
        for p in (home / "apply").rglob("*")
        if p.is_file() and p.suffix != ".lock"
    }


def test_a_change_of_one_job_leaves_every_other_file_as_it_was(home, cli):
    before = files(home)
    cli("track.py", "set", "J1", "skipped", "no thanks")
    changed = {k for k, v in files(home).items() if before.get(k) != v}
    assert changed == {"apply/jobs.json", "apply/jobs/J1.json", "apply/changes.jsonl"}


def test_writers_at_once_are_told_to_run_again_and_lose_nothing(cli, job):
    def write(j):
        for _ in range(20):  # exit 3: another write came between this one's read and its write
            try:
                return cli("track.py", "set", j, "found", f"seen by {j}")
            except AssertionError as fault:
                assert "exit 3" in str(fault) and "STALE" in str(fault)
        raise AssertionError(f"{j}: refused 20 times")

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(write, ["J1", "J8", "J6"]))
    assert [job(j)["note"] for j in ("J1", "J8", "J6")] == ["seen by J1", "seen by J8", "seen by J6"]


def test_a_batch_line_that_changes_nothing_adds_no_history(home, cli, job):
    (home / "lines.txt").write_text("J1\tfound\tsame\n", encoding="utf-8")
    for _ in range(2):
        cli("track.py", "set", "--file", "lines.txt")
    assert [h["note"] for h in job("J1")["history"]] == ["", "same"]


@pytest.mark.parametrize(
    "args",
    [
        ("set", "J1", "perhaps"),
        ("set", "J99", "found"),
        ("set", "J1", "found", "", "colour=red"),
        ("end", "J1", "no-such-reason"),
    ],
)
def test_an_unknown_job_status_key_or_reason_is_refused(home, cli, args):
    before = files(home)
    cli("track.py", *args, code=1)
    assert files(home) == before


@pytest.mark.parametrize("bad", ["../J1", "con", "j1", "J 1"])
def test_an_id_that_is_no_safe_file_name_is_refused(cli, bad):
    cli("track.py", "add", bad, "Acme", "Engineer", "https://jobs.example.com/new", code=1)


def test_a_cut_jobs_file_is_one_line_naming_it(home, cli):
    path = home / "apply" / "jobs.json"
    path.write_text(path.read_text(encoding="utf-8")[:200], encoding="utf-8")
    assert "jobs.json" in cli("track.py", "list", code=1)


def test_a_file_saved_with_a_byte_order_mark_is_read(home, cli):
    path = home / "apply" / "questions.json"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    cli("questions.py", "list")


def test_a_job_file_no_row_names_is_kept_and_reported(home, cli):
    lost = home / "apply" / "jobs" / "J77.json"
    lost.write_text(json.dumps({"version": 2, "id": "J77", "row": {}}), encoding="utf-8")
    cli("track.py", "set", "J1", "skipped", "x")
    assert lost.exists() and "J77.json" in cli("records.py", "check")


def test_records_that_live_elsewhere_are_never_written_here(home, cli):
    env = home / "job-search.env"
    env.write_text(env.read_text(encoding="utf-8") + "RECORDS_HOME=the cloud\n", encoding="utf-8")
    before = files(home)
    for args in (
        ("track.py", "set", "J1", "skipped", "x"),
        ("searches.py", "set", "2", "geo=103350119"),
        ("employer.py", "record", "Acme", "defence", "clear"),
        ("logins.py", "set", "workday-wonka", "signed-in"),
    ):
        assert "the cloud" in cli(*args, code=1)
    assert files(home) == before


def test_one_change_is_one_line_of_the_change_log(home, cli):
    cli("track.py", "set", "J1", "skipped", "x")
    rows = (home / "apply" / "changes.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1 and json.loads(rows[0])["ids"] == ["J1"]


def test_the_made_up_records_pass_the_plugins_own_check(cli):
    assert "layout" not in cli("records.py", "check")
