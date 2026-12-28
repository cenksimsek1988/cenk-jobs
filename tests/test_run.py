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


def test_many_problems_of_one_kind_are_two_lines_and_a_count(cli):
    cli("run.py", "start", "by-hand")
    for n in range(9):
        cli("run.py", "problem", "screen", f"posting {n} was not read", "read it by hand")
    out = cli("run.py", "finish", "ok")
    assert "problems: 9" in out and "posting 1 " in out and "posting 2 " not in out and "7 more like it" in out


def test_the_setup_check_names_what_is_missing(home, cli):
    (home / "career-records" / "career.json").unlink()
    assert "career.json" in cli("check_setup.py", code=None)


def test_the_checks_of_a_run_go_through(cli):
    cli("run.py", "start", "by-hand")
    said = cli("run.py", "checks")
    assert "setup check:" in said and "no answer for 14 days: 2" in said
