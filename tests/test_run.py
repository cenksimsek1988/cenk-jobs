"""One run of the day: its start, its end, what went wrong in it."""


def test_a_run_starts_once_and_ends(cli):
    cli("run.py", "start", "by-hand")
    assert "no new run started" in cli("run.py", "start", "by-hand", code=None)
    cli("run.py", "finish", "ok", code=None)
    cli("run.py", "start", "by-hand")


def test_a_problem_of_a_run_is_kept_and_named(home, cli):
    cli("run.py", "start", "by-hand")
    cli("run.py", "problem", "search", "the board of Acme answers 503", "read it by hand")
    assert "503" in "".join(p.read_text(encoding="utf-8") for p in (home / "apply").glob("*.jsonl"))


def test_the_setup_check_names_what_is_missing(home, cli):
    (home / "career-records" / "career.json").unlink()
    assert "career.json" in cli("check_setup.py", code=None)


def test_the_checks_of_a_run_go_through(cli):
    cli("run.py", "start", "by-hand")
    said = cli("run.py", "checks")
    assert "setup check:" in said and "no answer for 14 days: 2" in said


def test_the_end_of_a_run_names_the_pages_that_are_behind(home, cli):
    env = home / "job-search.env"
    link = "https://claude.ai/artifact/dashboard"
    env.write_text(env.read_text(encoding="utf-8") + f"\nDASHBOARD_URL={link}\n", encoding="utf-8")
    cli("run.py", "start", "by-hand")
    assert "PROBLEM behind the records: dashboard" in cli("run.py", "finish", "ok", code=1)
