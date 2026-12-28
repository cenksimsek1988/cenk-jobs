"""No offer is applied to twice, and no other offer is lost by it."""

import pytest

GREENHOUSE = "https://boards.greenhouse.io/globex/jobs/{}"


@pytest.fixture
def ad(cli):
    """Adds a posting: ad("N1", "Globex", "Tech Lead", location="Rome, Italy")."""

    def add(job, employer, title, url=None, **more):
        words = [f"{k}={v}" for k, v in more.items()]
        cli("track.py", "add", job, employer, title, url or f"https://jobs.example.com/{job}", *words)

    return add


@pytest.fixture
def brief(cli, home):
    return lambda job: cli("track.py", "brief", job, "--out", home / "briefs", code=None)


# J2 is "Tech Lead" at Globex, sent on 2026-11-20.
@pytest.mark.parametrize(
    "employer, title, more, same",
    [
        ("Globex", "Tech Lead", {}, True),
        ("GLOBEX GmbH", "Lead, Tech (m/f/d)", {}, True),  # the names written another way
        ("Globex", "Tech Lead - Rome (Hybrid)", {"location": "Rome, Italy"}, True),  # its own place in its title
        ("Globex", "Tech Lead", {"location": "Milan, Italy"}, False),  # J2 is in Rome
        ("Globex", "Tech Lead", {"location": "Remote - Italy"}, True),
        ("Globex", "Senior Tech Lead", {}, False),
        ("Globex", "Data Scientist", {}, False),
        ("Cyberdyne", "Tech Lead", {}, False),
        ("Cyberdyne", "Data Scientist", {"url": GREENHOUSE.format("1234567?gh_src=x")}, True),  # J2's number
        ("Globex", "Data Scientist", {"url": GREENHOUSE.format(7654321)}, False),
    ],
)
def test_a_brief_for_an_offer_already_sent_is_refused(cli, ad, brief, employer, title, more, same):
    cli("track.py", "set", "J2", "submitted", "location=Rome, Italy", f"apply_url={GREENHOUSE.format(1234567)}")
    ad("N1", employer, title, **more)
    answer = brief("N1")
    assert ("no brief: N1 is the same offer as J2" in answer) if same else ("no brief" not in answer)


def test_a_renamed_job_is_still_the_offer_it_was_posted_as(cli, ad, brief):
    cli("track.py", "role", "J2", "Java Architect")
    ad("N1", "Globex", "Tech Lead")
    ad("N2", "Globex", "Java Architect")
    assert "no brief" in brief("N1") and "no brief" in brief("N2")


def test_the_persons_word_beats_every_rule(cli, ad, brief):
    ad("N1", "Globex", "Tech Lead")
    ad("N2", "Globex", "Data Scientist")
    assert "no brief" in brief("N1") and "no brief" not in brief("N2")
    cli("offers.py", "answer", "N1", "another", "J2")
    cli("offers.py", "answer", "N2", "same", "J2")
    assert "no brief" not in brief("N1") and "no brief" in brief("N2")


def test_the_person_can_apply_again_and_only_for_that_job(cli, ad, brief, job):
    ad("N1", "Globex", "Tech Lead")
    ad("N2", "Globex", "Tech Lead")
    cli("offers.py", "answer", "N1", "again", "J2")
    assert "no brief" not in brief("N1") and "no brief" in brief("N2")
    assert job("N1")["repeat_of"] == "J2"


def test_one_offer_has_one_brief_out(cli, ad, brief):
    ad("N1", "Cyberdyne", "Tech Lead")
    ad("N2", "Cyberdyne", "Tech Lead")
    assert "no brief" not in brief("N1")
    assert "N1" in brief("N2") and "no brief: N2" in brief("N2")


def test_a_look_at_a_brief_does_not_block_the_other(cli, ad, brief):
    ad("N1", "Cyberdyne", "Tech Lead")
    ad("N2", "Cyberdyne", "Tech Lead")
    cli("track.py", "brief", "N1")
    assert "no brief" not in brief("N2")


def test_an_offer_already_sent_is_left_out_under_another_link(home, cli, ad, job):
    ad("N1", "Globex", "Tech Lead")
    ad("N2", "Umbrella", "Engineering Manager")  # J4 was skipped for its fit
    ad("N3", "Hooli", "Backend Developer")  # J5's posting closed before it was sent: a new one goes on
    ad("N4", "Hooli", "Backend Developer")  # the same as N3
    (home / "pages").mkdir()
    cli("collect.py", "--searches", "1", "--pages", home / "pages", "--out", home / "found.json")
    said = {i: (job(i)["status"], job(i).get("reason_detail", "")) for i in ("N1", "N2", "N3", "N4")}
    assert said == {"N1": ("skipped", "J2"), "N2": ("skipped", "J4"), "N3": ("found", ""), "N4": ("skipped", "N3")}


def test_a_form_that_shows_a_number_sent_before_is_named_in_the_brief(cli, ad, brief, home):
    cli("track.py", "set", "J2", "submitted", f"apply_url={GREENHOUSE.format(1234567)}")
    ad("N1", "Globex", "Data Scientist")
    brief("N1")
    assert "job numbers: 1234567 (J2)" in (home / "briefs" / "N1.txt").read_text(encoding="utf-8")
