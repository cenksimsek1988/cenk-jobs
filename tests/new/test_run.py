"""One run of the day: its start, its end, what went wrong in it."""


def test_a_run_starts_once_and_ends(cli):
    cli("run.py", "start", "local_1", "by-hand")
    assert "no new run started" in cli("run.py", "start", "local_2", "by-hand", code=None)
    cli("run.py", "finish", "local_1", "ok", code=None)
    cli("run.py", "start", "local_2", "by-hand")


def test_a_problem_of_a_run_is_kept_and_named(home, cli):
    cli("run.py", "start", "local_1", "by-hand")
    cli("run.py", "problem", "local_1", "search", "the board of Acme answers 503", "do=read it by hand")
    assert "503" in "".join(p.read_text(encoding="utf-8") for p in (home / "apply").glob("*.jsonl"))


def test_the_setup_check_names_what_is_missing(home, cli):
    (home / "career-records" / "career.json").unlink()
    assert "career.json" in cli("check_setup.py", code=None)
