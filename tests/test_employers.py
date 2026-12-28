"""An employer the person's rules exclude is never applied to, and nothing is found by a guess."""

import json

import pytest
from conftest import SCRIPTS

SOURCE = "source=https://news.example.com/1"


@pytest.fixture
def verdict(cli):
    return lambda name: json.loads(cli("employer.py", "check", name))[0]


@pytest.fixture
def rule(home):
    """Sets the person's rule for defence: rule(action="discuss", indirect="warn")."""

    def write(category="defence", **values):
        path = home / "career-records" / "employer-rules.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["categories"].setdefault(category, {"notes": ""}).update(values)
        path.write_text(json.dumps(data), encoding="utf-8")

    return write


@pytest.mark.parametrize(
    "status, level, action, indirect, expected",
    [
        ("flagged", "direct", "exclude", "discuss", "exclude"),
        ("flagged", "direct", "discuss", "discuss", "discuss"),
        ("flagged", "direct", "allow", "discuss", "allow"),
        ("flagged", "indirect", "exclude", "exclude", "exclude"),
        ("flagged", "indirect", "exclude", "discuss", "discuss"),
        ("flagged", "indirect", "exclude", "warn", "allow"),
        ("flagged", "indirect", "exclude", "allow", "allow"),
        ("flagged", "undecided", "exclude", "exclude", "allow"),  # the person decides once a real answer comes
        ("clear", None, "exclude", "exclude", "allow"),
        ("unknown", None, "exclude", "exclude", "allow"),
    ],
)
def test_the_finding_and_the_persons_rule_give_the_verdict(
    cli, verdict, rule, status, level, action, indirect, expected
):
    rule(action=action, indirect=indirect)
    more = [f"level={level}", "fact=Acme makes radars.", SOURCE] if status == "flagged" else []
    cli("employer.py", "record", "Acme", "defence", status, *more)
    assert verdict("Acme")["verdict"] == expected


@pytest.mark.parametrize("first, second", [("defence", "climate"), ("climate", "defence")])
def test_one_reason_to_exclude_is_enough(cli, verdict, rule, first, second):
    rule("climate", action="discuss", indirect="discuss")
    for category in (first, second):
        cli("employer.py", "record", "Acme", category, "flagged", "level=direct", "fact=x", SOURCE)
    assert verdict("Acme")["verdict"] == "exclude"


@pytest.mark.parametrize("more", [["level=direct", "fact=x"], ["fact=x", SOURCE], ["level=huge", "fact=x", SOURCE]])
def test_a_finding_needs_its_level_and_its_source(cli, more):
    cli("employer.py", "record", "Acme", "defence", "flagged", *more, code=1)


def test_the_persons_decision_beats_the_rule(cli, verdict):
    cli("employer.py", "decide", "Stark Arms", "allow")
    assert verdict("Stark Arms")["verdict"] == "allow"


def test_a_decision_on_one_category_covers_that_one_alone(cli, verdict):
    cli("employer.py", "record", "Acme", "defence", "flagged", "level=direct", "fact=radars", SOURCE)
    cli("employer.py", "decide", "Acme", "allow", "climate")
    assert verdict("Acme")["verdict"] == "exclude"


@pytest.mark.parametrize(
    "name, match",
    [
        ("Stark Arms", "exact"),
        ("STARK ARMS", "exact"),
        ("Stark Arms GmbH", "exact"),
        ("Stärk Arms", "exact"),
        ("Stark Arms Systems", "possible"),
        ("Stark", "possible"),
        ("Starkist", "none"),
    ],
)
def test_a_name_finds_its_employer_and_no_other(verdict, name, match):
    assert verdict(name)["match"] == match


def test_a_name_that_may_be_an_excluded_employer_is_never_a_silent_yes(verdict):
    assert verdict("Stark Arms Systems")["verdict"] == "discuss"


def test_an_unchecked_category_is_unknown_never_clear(verdict):
    seen = verdict("Globex")
    assert "climate" in seen["unknown"] and seen["checks"]["defence"]["status"] == "clear"


def test_published_facts_are_a_lead_and_no_finding(verdict):
    seen = verdict("Datadog")
    assert seen["research"] and seen["checks"] == {} and seen["verdict"] == "allow"


def wikidata(**claims):
    """What Wikidata answers of one item named Acme: wikidata(industry="arms industry", country="Italy")."""
    codes = {"industry": "P452", "country": "P17"}
    item = {
        "labels": {"en": {"value": "Acme"}},
        "descriptions": {"en": {"value": "a company"}},
        "claims": {"P856": [{"mainsnak": {"datavalue": {"value": "https://www.acme.example/"}}}]},
    }
    for key, name in claims.items():
        item["claims"][codes[key]] = [{"mainsnak": {"datavalue": {"value": {"id": name}}}}]
    items = {"Q1": item, **{name: {"labels": {"en": {"value": name}}} for name in claims.values()}}
    return lambda **params: {"query": {"search": [{"title": "Q1"}]}, "entities": items}


@pytest.mark.parametrize(
    "claims, link, expected",
    [
        ({"industry": "arms industry"}, "https://jobs.acme.example/1", "exclude"),
        ({"industry": "arms industry"}, "https://other.example/acme", "undecided"),  # its name alone proves nothing
        ({"industry": "software"}, "https://jobs.acme.example/1", "go on"),
    ],
)
def test_a_free_look_excludes_only_the_same_employer(home, monkeypatch, claims, link, expected):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import employer_lookup as lookup
    import employers
    import jsenv
    import store

    monkeypatch.setattr(lookup, "ask", wikidata(**claims))
    book = employers.of(store.read(jsenv.load(str(home / "job-search.env"))))
    verdict, _, findings = lookup.look(book, "Acme", link, {})
    assert (verdict, bool(findings)) == (expected, expected == "exclude")
