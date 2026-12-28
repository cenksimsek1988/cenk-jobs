"""No offer is applied to twice, and no other offer is lost by it."""

import pytest

TEXT = (
    "We build the payment platform of a bank. You design services in Java, run them on Kafka and review the code of "
    "a team of six. You have worked with payments and like clear tests. "
)
OTHER = (
    "Our warehouse robots need a planner. You write C++ for route search, measure it on real maps and work with the "
    "people who drive the trucks at night. "
)


@pytest.fixture
def ad(cli, home):
    """Adds a posting with its saved text: ad("N1", "Globex", "Tech Lead", TEXT)."""

    def add(job, employer, title, text, url=None, **more):
        cli(
            "track.py",
            "add",
            job,
            employer,
            title,
            url or f"https://jobs.example.com/{job}",
            *[f"{k}={v}" for k, v in more.items()],
        )
        folder = home / "apply" / "postings"
        folder.mkdir(exist_ok=True)
        (folder / f"{job}.md").write_text(text * 3, encoding="utf-8")

    return add


@pytest.fixture
def brief(cli, home):
    return lambda job: cli("track.py", "brief", job, "--out", home / "briefs", code=None)


# J2 is "Tech Lead" at Globex, sent on 2026-11-20.
@pytest.mark.parametrize(
    "employer, title, text, said",
    [
        ("Globex", "Tech Lead", TEXT, "is the same offer"),
        ("GLOBEX GmbH", "Tech Lead (m/f/d)", TEXT, "is the same offer"),  # the name written another way
        ("Globex", "Tech Lead", OTHER, "may be the same offer"),  # another text: the person is asked
        ("Globex", "Data Scientist", OTHER, ""),  # another job there
        ("Cyberdyne", "Tech Lead", OTHER, ""),  # another employer
    ],
)
def test_a_brief_for_an_offer_already_sent_is_refused(cli, ad, brief, home, employer, title, text, said):
    ad("N0", "Globex", "Tech Lead", TEXT)
    (home / "apply" / "postings" / "J2.md").write_text(TEXT * 3, encoding="utf-8")
    ad("N1", employer, title, text)
    answer = brief("N1")
    assert ("no brief: N1 " + said in answer) if said else ("no brief" not in answer)


def test_the_person_can_say_it_is_another_job(cli, ad, brief, home):
    ad("N1", "Globex", "Tech Lead", TEXT)
    (home / "apply" / "postings" / "J2.md").write_text(TEXT * 3, encoding="utf-8")
    assert "no brief" in brief("N1")
    cli("offers.py", "answer", "N1", "another", "J2")
    assert "no brief" not in brief("N1")


def test_the_person_can_apply_again_and_only_for_that_job(cli, ad, brief, home):
    (home / "apply" / "postings").mkdir(exist_ok=True)
    (home / "apply" / "postings" / "J2.md").write_text(TEXT * 3, encoding="utf-8")
    ad("N1", "Globex", "Tech Lead", TEXT)
    ad("N2", "Globex", "Tech Lead", TEXT)
    cli("offers.py", "answer", "N1", "again", "J2")
    assert "no brief" not in brief("N1") and "no brief" in brief("N2")


def test_one_offer_has_one_brief_out(cli, ad, brief):
    ad("N1", "Cyberdyne", "Tech Lead", TEXT)
    ad("N2", "Cyberdyne", "Tech Lead", TEXT)
    assert "no brief" not in brief("N1")
    assert "N1" in brief("N2") and "no brief: N2" in brief("N2")
