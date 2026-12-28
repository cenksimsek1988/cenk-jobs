"""What the search lets through, from a source's saved answer (never from the web)."""

import datetime
import json

import pytest

TODAY = datetime.date.today()
TEXT = "<p>" + "You build payment services in Java and Kafka with a team of six. " * 6 + "</p>"


def ago(days):
    return (TODAY - datetime.timedelta(days=days)).isoformat()


# One posting in each source's own words: the title, the company, a place that passes, its link.
SOURCES = {
    "greenhouse": lambda t, u: {
        "jobs": [
            {
                "id": 1,
                "title": t,
                "absolute_url": u,
                "content": TEXT,
                "location": {"name": "Rome, Italy"},
                "first_published": ago(1),
            }
        ]
    },
    "lever": lambda t, u: [
        {
            "id": "a1",
            "text": t,
            "hostedUrl": u,
            "description": TEXT,
            "createdAt": ago(1),
            "categories": {"location": "Rome, Italy"},
        }
    ],
    "ashby": lambda t, u: {
        "jobs": [
            {
                "title": t,
                "jobUrl": u,
                "location": "Italy",
                "isRemote": True,
                "isListed": True,
                "descriptionHtml": TEXT,
                "publishedAt": ago(1),
            }
        ]
    },
    "smartrecruiters": lambda t, u: {
        "totalFound": 1,
        "content": [{"id": "7", "name": t, "location": {"city": "Rome", "country": "it"}, "releasedDate": ago(1)}],
    },
    "workable": lambda t, u: {
        "name": "Acme",
        "jobs": [{"title": t, "url": u, "city": "Rome", "country": "Italy", "published_on": ago(1)}],
    },
    "himalayas": lambda t, u: {
        "jobs": [
            {
                "title": t,
                "companyName": "Acme",
                "applicationLink": u,
                "description": TEXT,
                "locationRestrictions": ["Italy"],
                "pubDate": ago(1),
            }
        ]
    },
    "remotive": lambda t, u: {
        "jobs": [
            {
                "title": t,
                "company_name": "Acme",
                "url": u,
                "description": TEXT,
                "candidate_required_location": "Europe",
                "publication_date": ago(1),
            }
        ]
    },
    "remoteok": lambda t, u: [
        {"legal": "notice"},
        {"position": t, "company": "Acme", "url": u, "description": TEXT, "location": "Europe", "date": ago(1)},
    ],
    "jobicy": lambda t, u: {
        "jobs": [
            {
                "jobTitle": t,
                "companyName": "Acme",
                "url": u,
                "jobDescription": TEXT,
                "jobGeo": "Europe",
                "pubDate": ago(1),
            }
        ]
    },
}
FEEDS = ("himalayas", "remotive", "remoteok", "jobicy")


@pytest.fixture
def setting(home):
    def write(**values):
        env = home / "job-search.env"
        lines = [x for x in env.read_text(encoding="utf-8").splitlines() if x.split("=")[0] not in values]
        env.write_text("\n".join(lines + [f"{k}={v}" for k, v in values.items()]) + "\n", encoding="utf-8")

    return write


@pytest.fixture
def search(home, cli):
    """Reads one saved answer of one source: search(answer, "lever") -> the postings that pass, as dicts."""

    def run(answer, source="greenhouse", last=None, **row):
        board = "feed" if source in FEEDS else "acme"
        rows = [
            {
                "id": 1,
                "site": "Acme board",
                "query": "",
                "alert": False,
                "every_days": 1,
                "added": "2026-11-01",
                "method": "script",
                "source": source,
                "employer": "" if source in FEEDS else "Acme",
                **({} if source in FEEDS else {"board": board}),
                **({"last_checked": last}),
                **row,
            }
        ]
        (home / "apply" / "searches.json").write_text(json.dumps({"version": 1, "searches": rows}), encoding="utf-8")
        web = home / "web"
        web.mkdir(exist_ok=True)
        (web / f"{source}-{board}.json").write_text(
            answer if isinstance(answer, str) else json.dumps(answer), encoding="utf-8"
        )
        run.said = cli("collect_postings.py", "--from", web, "--out", home / "found.json", "--add")
        found = json.loads((home / "found.json").read_text(encoding="utf-8"))
        ids = {"J1", "J6", "J7", "J8"}
        return [j for c in found["companies"] for j in c["jobs"] if j["id"] not in ids]

    return run


@pytest.fixture
def passes(search):
    """Whether one posting on Acme's own board passes: passes("Tech Lead", "Rome, Italy")."""

    def ask(title="Backend Engineer", place="Rome, Italy", text=TEXT, days=1):
        return bool(
            search(
                {
                    "jobs": [
                        {
                            "id": 1,
                            "title": title,
                            "absolute_url": "https://boards.example.com/acme/1",
                            "content": text,
                            "location": {"name": place},
                            "first_published": ago(days),
                        }
                    ]
                }
            )
        )

    return ask


@pytest.mark.parametrize("source", SOURCES)
def test_each_source_is_read(search, source):
    found = search(SOURCES[source]("Backend Engineer", "https://jobs.example.org/42"), source)
    assert [j["title"] for j in found] == ["Backend Engineer"]
    assert found[0]["date"] == ago(1) and found[0]["url"].startswith("https://")


@pytest.mark.parametrize(
    "title, wanted",
    [
        ("Senior Backend Engineer (m/f/d)", True),
        ("BACKEND ENGINEER", True),
        ("Tech Lead, Payments", True),
        ("Backend Engineering Intern", False),
        ("Sales Manager", False),
        ("Biotech Lead Scientist", False),
    ],
)
def test_a_title_must_hold_a_role_as_whole_words(passes, title, wanted):
    assert passes(title) == wanted


@pytest.mark.parametrize(
    "place, wanted",
    [
        ("Rome, Italy", True),
        ("ROME", True),
        ("Remote, Italy", True),
        ("Remote, EMEA", True),
        ("Remote", True),
        ("Remote, US only", False),
        ("Naples, Italy", False),
        ("Madrid, Spain", False),
        ("Romeo, Michigan", False),
    ],
)
def test_a_place_must_be_one_of_the_persons(passes, place, wanted):
    assert passes(place=place) == wanted


@pytest.mark.parametrize(
    "rules, title, wanted",
    [
        ({"no": ["frontend"]}, "Frontend and Backend Engineer", False),
        ({"no": ["frontend"]}, "Backend Engineer", True),
        ({"need": ["engineer", "lead"]}, "Backend Engineer", True),
    ],
)
def test_the_persons_title_rules(home, passes, rules, title, wanted):
    (home / "apply" / "search-rules.json").write_text(json.dumps({"titles": rules}), encoding="utf-8")
    assert passes(title) == wanted


def test_an_old_posting_never_seen_is_taken_once(home, search):
    old = {
        "jobs": [
            {
                "id": 1,
                "title": "Backend Engineer",
                "absolute_url": "https://boards.example.com/acme/1",
                "content": TEXT,
                "location": {"name": "Rome, Italy"},
                "first_published": ago(90),
            }
        ]
    }
    assert len(search(old)) == 1
    search(old, last=ago(1))
    held = json.loads((home / "apply" / "jobs.json").read_text(encoding="utf-8"))["jobs"]
    assert len([i for i in held if i.startswith("P")]) == 1


def test_a_link_already_known_is_not_listed_again(search):
    job = {
        "id": 1,
        "title": "Backend Engineer",
        "absolute_url": "https://jobs.example.com/J4?utm_source=x",
        "content": TEXT,
        "location": {"name": "Rome, Italy"},
        "first_published": ago(1),
    }
    assert search({"jobs": [job]}) == []


def test_a_posting_left_out_is_kept_with_its_reason(home, search):
    search(SOURCES["greenhouse"]("Sales Manager", "https://boards.example.com/acme/1"))
    (line,) = (home / "apply" / "drops.jsonl").read_text(encoding="utf-8").splitlines()
    assert "Sales Manager" in line


@pytest.mark.parametrize("bad", ["", "{", '{"jobs": null}', "<html>busy</html>"])
def test_an_answer_that_is_no_list_leaves_the_search_due(home, search, cli, bad):
    assert search(bad, "remotive") == []
    assert "1" in cli("searches.py", "due")


@pytest.mark.may_ask("jobs.example.com")  # the found job J1, read again
def test_linkedin_is_never_opened_by_a_script(cli, home):
    said = cli("collect_postings.py", "--rows", "2", "--out", home / "found.json")  # the web fixture fails on a request
    assert "not read in Chrome" in said


@pytest.mark.may_ask("jobs.example.com")
def test_a_linkedin_page_saved_from_chrome_is_read(cli, home):
    pages = home / "linkedin"
    pages.mkdir()
    (pages / "2.json").write_text(
        json.dumps(
            {
                "place": "Italy",
                "postings": [
                    {
                        "title": "Selected, Backend Engineer (Verified job)",
                        "company": "Acme",
                        "place": "Rome, Italy",
                        "id": "4012345678",
                        "date": ago(1),
                        "text": TEXT,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    cli("collect_postings.py", "--rows", "2", "--linkedin", pages, "--out", home / "found.json")
    found = [j for c in json.loads((home / "found.json").read_text(encoding="utf-8"))["companies"] for j in c["jobs"]]
    assert ("Backend Engineer", "https://www.linkedin.com/jobs/view/4012345678/") in [
        (j["title"], j["url"]) for j in found
    ]


def test_an_excluded_employer_is_left_out_before_any_model_reads_it(search):
    answer = SOURCES["remotive"]("Backend Engineer", "https://jobs.example.org/9")
    answer["jobs"][0]["company_name"] = "Stark Arms GmbH"
    assert search(answer, "remotive") == []
