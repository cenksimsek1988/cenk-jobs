"""What the search lets through, from a source's saved answer (never from the web), and when a search counts as read."""

import datetime
import json
import types
import urllib.error

import pytest
from conftest import SCRIPTS

TODAY = datetime.date.today()
TEXT = "<p>" + "You build payment services in Java and Kafka with a team of six. " * 6 + "</p>"
OWN = {"J1", "J6", "J7", "J8"}  # Jane's own jobs that wait for a fit check


def ago(days):
    return (TODAY - datetime.timedelta(days=days)).isoformat()


# --- one posting in each source's own words: its title, a place that passes, its link ---


def greenhouse(*jobs):
    """greenhouse(("Backend Engineer", "Rome, Italy", "https://..."), ...)"""
    return {
        "jobs": [
            {
                "title": title,
                "absolute_url": url,
                "content": TEXT,
                "location": {"name": place},
                "first_published": ago(1),
                "internal_job_id": n + 1,
            }
            for n, (title, place, url) in enumerate(jobs)
        ]
    }


def rocket(*jobs, title_page=True):
    rows = [
        {"roleTitle": t, "company": {"name": "Initrode"}, "url": u, "locationCountries": where, "created_at": ago(1)}
        for t, where, u in jobs
    ]
    data = {"query": {"jobsInput": "x"} if title_page else {}, "props": {"pageProps": {"initialJobOpenings": rows}}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script>'


SOURCES = {
    "greenhouse": lambda t, u: greenhouse((t, "Rome, Italy", u)),
    "lever": lambda t, u: [
        {"text": t, "hostedUrl": u, "description": TEXT, "createdAt": ago(1), "categories": {"location": "Rome, Italy"}}
    ],
    "ashby": lambda t, u: {
        "jobs": [
            {
                "title": t,
                "jobUrl": u,
                "location": "Italy",
                "isRemote": True,
                "descriptionHtml": TEXT,
                "publishedAt": ago(1),
            }
        ]
    },
    "smartrecruiters": lambda t, u: {
        "content": [{"id": "7", "name": t, "location": {"city": "Rome", "country": "it"}, "releasedDate": ago(1)}]
    },
    "workable": lambda t, u: {
        "jobs": [{"title": t, "url": u, "city": "Rome", "country": "Italy", "published_on": ago(1)}]
    },
    "remoterocketship": lambda t, u: rocket((t, ["Italy"], u)),
    "himalayas-search": lambda t, u: {
        "jobs": [{"title": t, "companyName": "Initrode", "applicationLink": u, "description": TEXT, "pubDate": ago(1)}]
    },
    "jobicy": lambda t, u: {
        "jobs": [{"jobTitle": t, "companyName": "Initrode", "url": u, "jobGeo": "Europe", "pubDate": ago(1)}]
    },
}
PAGES = {  # the file of each source's page, for the term "backend engineer" and the board "acme"
    "remoterocketship": "remoterocketship-country-acme-jobs-backend-engineer",
    "himalayas-search": "himalayas-search-jobs-api-search-q-backend-engineer-country-acme-sort-recent",
    "jobicy": "jobicy-api-v2-remote-jobs-count-100-geo-europe-industry-dev",
}


@pytest.fixture
def searches(home):
    """Saves these searches in place of Jane's: searches({"source": "lever"}, ...); returns one as it is stored now."""

    def write(*rows):
        rows = [
            {
                **{
                    "id": n,
                    "site": f"Search {n}",
                    "query": "backend engineer, tech lead",
                    "alert": False,
                    "every_days": 1,
                },
                **{"method": "script", "source": "greenhouse", "board": "acme", "last_checked": None, "place": ""},
                **(
                    {}
                    if row.get("source") in ("remoterocketship", "himalayas-search", "jobicy")
                    else {"employer": "Initrode"}
                ),
                **row,
            }
            for n, row in enumerate(rows, 1)
        ]
        (home / "apply" / "searches.json").write_text(json.dumps({"version": 1, "searches": rows}), encoding="utf-8")

    return write


@pytest.fixture
def stored(home):
    def read(n=1):
        held = json.loads((home / "apply" / "searches.json").read_text(encoding="utf-8"))["searches"]
        return next(row for row in held if row["id"] == n)

    return read


@pytest.fixture
def collect(home, cli):
    """Runs the search on the pages of a folder: collect({"greenhouse-acme": <answer>}) -> the postings that go on.
    A text is an agent's page of lines, anything else a source's own answer."""

    def run(pages, *more):
        folder = home / "pages"
        folder.mkdir(exist_ok=True)
        for key, answer in pages.items():
            lines = isinstance(answer, str) and answer.startswith("#")
            text = answer if isinstance(answer, str) else json.dumps(answer)
            (folder / f"{key}.{'tsv' if lines else 'json'}").write_text(text, encoding="utf-8")
        run.said = cli("collect.py", "--pages", folder, "--out", home / "found.json", *more)
        found = json.loads((home / "found.json").read_text(encoding="utf-8"))
        return [{"company": c["name"], **j} for c in found["companies"] for j in c["jobs"] if j["id"] not in OWN]

    return run


@pytest.fixture
def passes(searches, collect):
    """Whether one posting on Acme's own board passes: passes("Tech Lead", "Rome, Italy")."""

    def ask(title="Backend Engineer", place="Rome, Italy"):
        searches({})
        return bool(collect({"greenhouse-acme": greenhouse((title, place, "https://boards.example.com/acme/1"))}))

    return ask


@pytest.mark.parametrize("source", SOURCES)
def test_each_source_is_read(searches, collect, source):
    searches({"source": source, "query": "backend engineer", "place": "europe" if source == "jobicy" else ""})
    page = PAGES.get(source, f"{source}-acme")
    (found,) = collect({page: SOURCES[source]("Backend Engineer", "https://jobs.example.org/42")})
    assert found["title"] == "Backend Engineer" and found["company"] == "Initrode"
    assert found["date"] == ago(1) and found["url"].startswith("https://")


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
        ("Rome (Hybrid)", True),
        ("Home based - Worldwide", True),
        ("Home Based - Americas", False),
        ("Remote, Italy", True),
        ("Remote, EMEA", True),
        ("Remote", True),
        ("Fully remote, worldwide", True),
        ("Remote, US only", False),
        ("Naples, Italy", False),
        ("Madrid, Spain", False),
        ("Madrid (Hybrid, 2 days remote)", False),
        ("Romeo, Michigan", False),
        ("Remote, Poland, Serbia, +2 more countries", True),  # nothing says that Italy is not among them
    ],
)
def test_a_place_must_be_one_of_the_persons(passes, place, wanted):
    assert passes(place=place) == wanted


@pytest.mark.parametrize(
    "rules, title, wanted",
    [
        ({"no": ["frontend"]}, "Frontend Engineer", False),
        ({"no": ["frontend"]}, "Backend Engineer", True),
        ({"low": r"\bjunior\b"}, "Junior Backend Engineer", False),
        ({"soft_no": "customer", "need": "engineer"}, "Backend Engineer, Customer Platform", True),
        ({"soft_no": "customer", "need": "engineer"}, "Tech Lead, Customer Care", False),
        ({"no": "geliştirici"}, "Backend Engineer / GELİŞTİRİCİ", False),
    ],
)
def test_the_persons_title_rules(home, passes, rules, title, wanted):
    (home / "apply" / "search-rules.json").write_text(json.dumps(rules), encoding="utf-8")
    assert passes(title) == wanted


def test_the_career_records_scope_wins_wherever_the_record_lies(home, passes):
    record = home / "career-records" / "career.json"
    career = json.loads(record.read_text(encoding="utf-8"))
    career["preferences"]["locations"]["search_scope"] = {"any_mode_places": ["Oslo"]}
    record.unlink()
    (home / "me.json").write_text(json.dumps(career), encoding="utf-8")
    with open(home / "job-search.env", "a", encoding="utf-8") as f:
        f.write("MASTER_RECORD=me.json\n")
    assert not passes(place="Rome, Italy") and passes(place="Oslo, Norway")


def test_a_board_is_read_whole_and_an_old_posting_is_taken_once(home, searches, collect):
    answer = greenhouse(("Backend Engineer", "Rome, Italy", "https://boards.example.com/acme/1"))
    answer["jobs"][0]["first_published"] = ago(90)
    searches({"last_checked": ago(3) + "T10:00"})
    assert len(collect({"greenhouse-acme": answer}, "--searches", "1")) == 1
    collect({"greenhouse-acme": answer}, "--searches", "1")
    held = json.loads((home / "apply" / "jobs.json").read_text(encoding="utf-8"))["jobs"]
    assert len([i for i in held if i.startswith("P")]) == 1


def test_a_link_already_known_is_not_listed_again(searches, collect):
    searches({})
    known = ("Backend Engineer", "Rome, Italy", "https://jobs.example.com/J4?utm_source=x")
    assert collect({"greenhouse-acme": greenhouse(known)}) == []


def test_a_posting_left_out_is_kept_with_its_reason(home, searches, collect):
    searches({})
    collect({"greenhouse-acme": greenhouse(("Sales Manager", "Rome, Italy", "https://boards.example.com/acme/1"))})
    (line,) = (home / "apply" / "drops.jsonl").read_text(encoding="utf-8").splitlines()
    assert "Sales Manager" in line


def test_the_ad_text_is_saved_the_day_it_is_found(home, searches, collect):
    searches({})
    (job,) = collect({"greenhouse-acme": greenhouse(("Tech Lead", "Rome, Italy", "https://boards.example.com/acme/1"))})
    file = home / "apply" / "postings" / f"{job['id']}.md"
    assert "payment services" in file.read_text(encoding="utf-8")


def test_an_excluded_employer_is_left_out_before_any_model_reads_it(job, home, searches, collect):
    searches({"employer": "Stark Arms GmbH"})
    link = "https://boards.example.com/stark/1"
    assert collect({"greenhouse-acme": greenhouse(("Backend Engineer", "Rome, Italy", link))}) == []
    assert '"employer-excluded"' in (home / "apply" / "jobs.json").read_text(encoding="utf-8")


def test_a_link_the_person_sent_passes_every_rule_but_an_excluded_employer(cli, searches, collect):
    searches({"off": "2026-11-01"})
    cli(
        "track.py",
        "add",
        "Initrode",
        "Gardener",
        "https://jobs.example.com/N1",
        "id=N1",
        "found_by=person",
        "location=Oslo",
    )
    cli("track.py", "add", "Stark Arms", "Tech Lead", "https://jobs.example.com/N2", "id=N2", "found_by=person")
    assert [j["id"] for j in collect({})] == ["N1"]
    assert "your link stays out" in collect.said


# --- when a search counts as read ---


@pytest.mark.parametrize(
    "answer, why",
    [
        ("{", "not the source's answer"),
        ('{"jobs": null}', "not the source's answer"),
        ("#fail 503 on every try", "503 on every try"),
        (f"#ok {ago(30)}\nTech Lead\t\tRome\t\t\t{ago(1)}\thttps://boards.example.com/1", "too old a stored copy"),
        (f"#cut {ago(0)}\nTech Lead\t\tRome\t\t\t{ago(1)}\thttps://boards.example.com/1", "its end was cut"),
        (None, "no file"),
    ],
)
def test_a_page_not_read_whole_leaves_its_search_due_and_says_so(searches, collect, stored, answer, why):
    searches({})
    found = collect({"greenhouse-acme": answer} if answer else {})
    assert why in collect.said and "it stays due" in collect.said
    assert not stored()["last_checked"]
    assert len(found) == ("cut" in why)  # what a cut page did say is kept


def test_a_page_read_by_an_agent_is_read_like_the_sources_own(searches, collect, stored):
    searches({"source": "remoterocketship", "board": "italy", "query": "tech lead"})
    link, own = "https://www.remoterocketship.com/jobs/1", "https://acme.example/careers/1"
    line = f"Tech Lead\tInitrode\tItaly, Spain\t\tyes\t{ago(1)}\t{link}\t{own}"
    (job,) = collect({"remoterocketship-country-italy-jobs-tech-lead": f"#ok {ago(0)}\n{line}\nno posting"})
    assert (job["url"], job["apply_url"], job["location"]) == (link, own, "Remote - Italy, Spain")
    assert stored()["last_checked"] and stored()["last_found"] == 1


def test_one_page_not_read_of_a_feed_keeps_the_search_due_and_the_other_pages(searches, collect, stored):
    searches({"source": "remoterocketship", "board": "italy"})
    base = "remoterocketship-country-italy-jobs-"
    page = rocket(("Tech Lead", ["Italy"], "https://acme.example/1"))
    assert len(collect({base + "tech-lead": page, base + "backend-engineer": "#fail refused"})) == 1
    assert not stored()["last_checked"]


def test_a_title_the_site_has_no_page_for_is_named_and_does_not_hold_the_search(searches, collect, stored):
    searches({"source": "remoterocketship", "board": "italy"})
    base = "remoterocketship-country-italy-jobs-"
    page, general = rocket(("Tech Lead", ["Italy"], "https://acme.example/1")), rocket(title_page=False)
    collect({base + "tech-lead": page, base + "backend-engineer": general})
    assert "no page for backend engineer" in collect.said and stored()["last_checked"]


def test_a_title_with_no_page_beside_one_with_no_posting_is_not_a_search_that_is_gone(searches, collect, stored):
    searches({"source": "remoterocketship", "board": "italy"})
    base = "remoterocketship-country-italy-jobs-"
    for _ in range(2):
        collect({base + "tech-lead": rocket(), base + "backend-engineer": rocket(title_page=False)}, "--searches", "1")
        assert stored()["last_checked"] and not stored().get("gone")


def test_a_board_not_found_twice_is_gone(searches, collect, stored):
    searches({})
    collect({"greenhouse-acme": "#fail 404"})
    assert not stored().get("gone")
    collect({})
    assert stored()["gone"]


def test_two_searches_that_share_a_page_both_read_it(searches, collect, stored):
    row = {"source": "remoterocketship", "board": "italy", "query": "tech lead"}
    searches(row, {**row, "query": "tech lead, cto"}, {"board": "ACME"}, {"board": "acme"})
    base = "remoterocketship-country-italy-jobs-"
    posting = rocket(("Tech Lead", ["Italy"], "https://acme.example/1"))
    board = greenhouse(("Backend Engineer", "Rome, Italy", "https://boards.example.com/acme/1"))
    found = collect({base + "tech-lead": posting, base + "cto": rocket(), "greenhouse-acme": board})
    assert len(found) == 2 and all(stored(n)["last_checked"] for n in (1, 2, 3, 4))


def test_a_search_is_not_marked_read_when_its_jobs_cannot_be_written(home, cli, searches, stored):
    searches({})
    (home / "pages").mkdir()
    answer = greenhouse(("Backend Engineer", "Rome, Italy", "https://boards.example.com/acme/1"))
    (home / "pages" / "greenhouse-acme.json").write_text(json.dumps(answer), encoding="utf-8")
    ended = home / "apply" / "ended.json"
    ended.write_text(ended.read_text(encoding="utf-8")[:-20], encoding="utf-8")
    cli("collect.py", "--pages", home / "pages", "--out", home / "found.json", code=1)
    assert not stored()["last_checked"]


def test_a_dry_run_writes_nothing(home, searches, collect, cli):
    searches({})
    (home / "pages").mkdir()
    before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
    assert "nothing written" in cli("collect.py", "--pages", home / "pages", "--dry")
    assert {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and p.name != ".lock"} == before


# --- LinkedIn, read in the person's Chrome ---


def test_linkedin_is_never_opened_by_a_script(cli, home):  # the web fixture fails on a request
    (home / "pages").mkdir()
    said = cli("collect.py", "--searches", "2", "--pages", home / "pages", "--out", home / "found.json")
    assert "LinkedIn searches 2 wait for the person's Chrome" in said


@pytest.fixture
def linkedin(home, cli, searches):
    """Hands over a reader's page of a remote search in Italy: linkedin(<card>, geo="1") -> the postings that go on."""

    def run(*cards, geo="103350119", **row):
        searches({"source": "linkedin", "board": "", "place": "Italy", "geo": "103350119", "mode": "remote", **row})
        folder = home / "linkedin"
        folder.mkdir(exist_ok=True)
        cards = [{"id": f"401234567{n}", "company": "Initrode", "date": ago(1), **c} for n, c in enumerate(cards)]
        page = {"row": 1, "place": "Italy", "geo": geo, "postings": cards}
        (folder / "1.hand.json").write_text(json.dumps(page), encoding="utf-8")
        cli("linkedin.py", "save", folder / "1.hand.json", "--dir", folder)
        run.said = cli(
            "collect.py", "--searches", "linkedin", "--linkedin", folder, "--pages", folder, "--out", home / "f"
        )
        found = json.loads((home / "f").read_text(encoding="utf-8"))["companies"]
        return [j for c in found for j in c["jobs"] if j["id"] not in OWN]

    return run


def test_a_message_is_handled_once(home, cli):
    cli("linkedin.py", "handled", "2-abc==", "2026-12-01T10:00")
    said = cli(
        "linkedin.py", "messages", "2-abc===2026-12-01T10:00", "2-abc===2026-12-02T09:00", "2-new=2026-12-01T08:00"
    )
    assert said.split() == ["handled", "2-abc==", "new", "2-abc==", "new", "2-new"]
    with open(home / "job-search.env", "a", encoding="utf-8") as f:
        f.write("\nRECORDS_HOME=the computer\n")
    assert "REFUSED" in cli("linkedin.py", "handled", "2-abc==", "2026-12-03T10:00", code=1)


def test_a_linkedin_page_saved_from_chrome_is_read(linkedin):
    (job,) = linkedin({"title": "Selected, Backend Engineer (Verified job)", "place": "Rome, Italy", "text": TEXT})
    assert (job["title"], job["url"]) == ("Backend Engineer", "https://www.linkedin.com/jobs/view/4012345670/")


@pytest.mark.parametrize(
    "place, text, goes, unclear",
    [
        ("Milan, Italy (Remote)", "", True, False),
        ("Milan, Italy (Hybrid)", TEXT + "remote", False, False),
        ("Milan, Italy", TEXT + "You work remotely.", True, False),
        ("Milan, Italy", TEXT, False, False),
        ("Milan, Italy", "", True, True),  # nobody read its text: the next stage asks
    ],
)
def test_a_remote_search_returns_office_jobs_too(home, linkedin, place, text, goes, unclear):
    env = home / "job-search.env"
    env.write_text(env.read_text(encoding="utf-8").replace("\nPLACES=Rome, Italy", "\nPLACES=Rome"), encoding="utf-8")
    found = linkedin({"title": "Backend Engineer", "place": place, "text": text})
    assert [j.get("place") == "unclear" for j in found] == [unclear] * goes


def test_a_page_of_another_place_is_no_read(linkedin, stored):
    assert linkedin({"title": "Backend Engineer", "place": "Rome, Italy", "text": TEXT}, geo="7") == []
    assert "another place" in linkedin.said and not stored()["last_checked"]


def test_a_text_a_reader_called_a_fit_passes_the_title_rules(linkedin):
    card = {"title": "Solutions Consultant", "place": "Rome, Italy", "text": TEXT}
    assert linkedin(card) == [] and len(linkedin({**card, "fit": True, "id": "4099999999"})) == 1


# --- the plan of the pages where the shell has no network ---


def test_the_cloud_plans_each_page_once_and_only_what_is_missing(home, cli, searches, stored):
    row = {"source": "remoterocketship", "board": "italy", "query": "tech lead"}
    searches(row, {**row, "query": "tech lead, cto"}, {"board": "ACME"}, {"source": "linkedin"}, {"copy": ago(1)})
    run = home / "run"

    def plan():
        said = cli("../cloud/read_pages.py", run)
        return said, [line.split("\t") for line in (run / "plan.tsv").read_text(encoding="utf-8").splitlines()]

    said, rows = plan()
    base = "remoterocketship-country-italy-jobs-"
    assert [(r[1], r[3]) for r in rows] == [("greenhouse-acme", "3"), (base + "cto", "2"), (base + "tech-lead", "1,2")]
    assert "content=true" not in rows[0][2] and "person's computer: searches 4\n" in said
    (run / "raw" / "greenhouse-acme.tsv").write_text("#fail refused", encoding="utf-8")
    (run / "raw" / (base + "cto.tsv")).write_text(f"#ok {ago(0)}", encoding="utf-8")
    assert [r[1] for r in plan()[1]] == ["greenhouse-acme", base + "tech-lead"]


def test_a_board_with_only_an_old_copy_goes_to_the_sessions_browser(home, cli, searches):
    waiting = {"copy": ago(1), "last_checked": ago(9)}
    searches(
        {"board": "newer", **waiting, "last_checked": ago(8)},
        {"board": "older", **waiting},
        {"board": "Acme Labs", "source": "ashby"},
        {"board": "fresh"},
        {"board": "acme", "source": "lever", **waiting},  # it refuses such a browser
    )
    run = home / "run"

    def live():
        said = cli("../cloud/read_pages.py", run)
        lines = (run / "live.tsv").read_text(encoding="utf-8").splitlines()
        return said, {line.split("\t")[1]: line.split("\t")[2] for line in lines}

    said, boards = live()
    assert list(boards) == ["greenhouse-older", "greenhouse-newer"] and "computer: searches 5\n" in said
    assert boards["greenhouse-older"] == "https://boards-api.greenhouse.io/v1/boards/older/jobs"
    (run / "raw" / "ashby-acme labs.tsv").write_text(f"#ok {ago(60)}", encoding="utf-8")  # the web reader's
    (run / "raw" / "greenhouse-fresh.tsv").write_text(f"#ok {ago(1)}", encoding="utf-8")
    (run / "raw" / "greenhouse-older.tsv").write_text(f"#ok {ago(0)}", encoding="utf-8")  # the browser's
    said, boards = live()
    assert boards["ashby-acme labs"] == "https://jobs.ashbyhq.com/Acme%20Labs"
    assert set(boards) == {"greenhouse-newer", "ashby-acme labs"} and said.startswith("0 pages")
    many = [{"board": f"b{n}", **waiting} for n in range(12)]
    searches(*many)
    assert len(live()[1]) == 10


def test_a_techs_filter_is_asked_only_where_the_site_heeds_it(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import sources

    asked = sources.pages({"source": "remoterocketship", "board": "italy", "tech": "java"}, ["java", "tech lead"])
    assert [page.url.partition("?")[2] for page in asked] == ["techStack=java", ""]


def test_a_board_the_web_reader_has_only_an_old_copy_of_is_marked_for_a_week(searches, collect, stored):
    searches({}, {"source": "lever"})
    collect({"greenhouse-acme": f"#ok {ago(60)}", "lever-acme": "#fail refused"})
    assert stored(1)["copy"] == ago(0) and "copy" not in stored(2)


# --- the texts agents read ---


def test_a_board_that_answers_something_else_leaves_the_text_to_chrome(home, net, monkeypatch, capsys):
    link = "https://apply.workable.com/acme/j/ABCDEF1234"
    net({"https://apply.workable.com/api/v3/accounts/acme/jobs/ABCDEF1234": "[]"})
    import jsenv
    import read_text

    job = {"employer": "Acme", "title": "Tech Lead", "url": link}
    assert read_text.read(jsenv.load(str(home / "job-search.env")), "J1", job) == ""
    assert "not read (" in capsys.readouterr().out


def test_the_texts_agents_read_are_taken(home, cli, job):
    folder = home / "texts"
    folder.mkdir()
    (folder / "J1.txt").write_text(
        TEXT + "\nClosing date: 15 December 2030\nApply: https://acme.example/careers/9", "utf-8"
    )
    (folder / "J8.txt").write_text("CLOSED: this position has been filled", encoding="utf-8")
    (folder / "J6.txt").write_text("UNREAD: a sign-in page", encoding="utf-8")
    assert "1 saved, 1 closed, 1 unread" in cli("read_text.py", "take", folder)
    assert (job("J1")["ends"], job("J1")["apply_url"]) == ("2030-12-15", "https://acme.example/careers/9")
    assert job("J8")["reason"] == "posting-closed" and job("J6")["status"] == "pending"
    kept = (home / "apply" / "postings" / "J1.md").read_bytes()
    (folder / "J1.txt").write_text("Another text. " * 60, encoding="utf-8")
    cli("read_text.py", "take", folder)
    assert (home / "apply" / "postings" / "J1.md").read_bytes() == kept  # never written over


def test_a_page_only_chrome_reads_is_named(home, cli):
    cli("track.py", "add", "Initrode", "Tech Lead", "https://www.linkedin.com/jobs/view/4012345678/", "id=N1")
    assert "chrome | N1 | https://www.linkedin.com/jobs/view/4012345678/ | " in cli("read_text.py", "get", "N1")


# --- the list of searches ---


def test_a_board_has_one_search_however_it_is_written(cli):
    link = "https://boards.greenhouse.io/ACME/jobs/1234567"
    assert "reads that board already" in cli("searches.py", "add", "Acme", "engineer", f"link={link}", code=1)


def test_a_search_gets_only_its_own_keys_and_one_with_a_mail_query_is_an_alert(cli, stored):
    cli("searches.py", "add", "Acme", "engineer")
    assert "it takes query=" in cli("searches.py", "set", "3", "link=https://acme.example", code=1)
    assert not stored(3)["alert"]
    cli("searches.py", "set", "3", "gmail=from:jobs@acme.example")
    assert stored(3)["alert"] and "from:jobs@acme.example" in cli("mail.py", "query")


def test_a_source_that_refuses_waits_for_the_person(cli, home, searches, collect):
    searches({})
    cli("searches.py", "hold", "greenhouse", "429 on every page")
    assert "held: greenhouse" in cli("searches.py", "due") and collect({"greenhouse-acme": greenhouse()}) == []
    cli("searches.py", "release", "greenhouse")
    assert "read by collect.py: greenhouse 1" in cli("searches.py", "due")


def test_the_mail_check_starts_where_the_last_one_ended(cli, home):
    cli("searches.py", "add", "Acme alerts", "alerts", "gmail=from:(jobs@acme.example OR hr@acme.example)")
    cli("mail.py", "done", ago(1), "18c2f0a1b2c3d4e5")
    said = cli("mail.py", "query")
    assert f"after:{ago(2).replace('-', '/')}" in said and "from:hr@acme.example" in said
    assert "pending: 18c2f0a1b2c3d4e5" in said
    cli("mail.py", "done", ago(5), code=1)  # never backwards: mails would be read twice


# --- the web, with the answers written here ---


@pytest.fixture
def net(monkeypatch):
    """The scripts' own web module with these answers: net({address: text or HTTP code}); .asked lists the calls."""
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import web as module

    def answers(given):
        def get(url):
            answers.asked.append(url)
            answer = given.get(url, 404)
            if isinstance(answer, int):
                raise urllib.error.HTTPError(url, answer, "no", {}, None)
            return answer if isinstance(answer, tuple) else (answer, url)

        monkeypatch.setattr(module, "get", get)
        module.json_at.cache_clear()
        return module

    answers.asked = []
    return answers


def read(search, words=("tech lead",), oldest="2000-01-01"):
    import sources

    return sources.read(search, list(words), sources.Web(), oldest)


def test_two_terms_that_differ_by_a_sign_are_two_pages(net):
    net({})
    import sources

    pages = sources.pages({"source": "himalayas-search", "board": "Italy"}, ["c++ developer", "c# developer"])
    assert [page.term for page in pages] == ["c++ developer", "c# developer"]


def test_a_feed_is_read_on_while_its_postings_are_new(net):
    page = "https://himalayas.app/jobs/api/search?q=tech%20lead&country=Italy&sort=recent"
    new, old = (
        SOURCES["himalayas-search"]("A", "https://a.example/1"),
        SOURCES["himalayas-search"]("B", "https://a.example/2"),
    )
    old["jobs"][0]["pubDate"] = ago(40)
    net({page: json.dumps(new), page + "&page=2": json.dumps(old)})
    found, lacks = read({"source": "himalayas-search", "board": "Italy"}, oldest=ago(14))
    assert [p.title for p in found] == ["A", "B"] and not lacks and len(net.asked) == 2


def test_a_search_that_looks_further_back_reads_more_of_a_feed_another_one_read(net):
    page = "https://himalayas.app/jobs/api/search?q=tech%20lead&country=Italy&sort=recent"
    first, second = (json.dumps(SOURCES["himalayas-search"](t, f"https://a.example/{t}")) for t in "AB")
    net({page: first, page + "&page=2": second, page + "&page=3": second})
    import sources

    reader, search = sources.Web(), {"source": "himalayas-search", "board": "Italy"}
    short = sources.read(search, ["tech lead"], reader, ago(0))[0]
    assert len(short) == 1 and len(sources.read(search, ["tech lead"], reader, ago(14))[0]) == 3


def test_a_board_of_many_pages_is_read_to_its_end_or_said_to_be_cut(net):
    page = "https://api.smartrecruiters.com/v1/companies/acme/postings?limit=100&offset={}"
    answer = json.dumps({**SOURCES["smartrecruiters"]("A", ""), "totalFound": 150})
    net({page.format(0): answer, page.format(100): 503})
    found, lacks = read({"source": "smartrecruiters", "board": "acme", "employer": "Acme"})
    assert len(found) == 1 and [why for _, why in lacks["fail"]] == ["HTTP 503"]


def test_a_source_that_refuses_twice_is_held_and_the_others_go_on(net):
    net({"https://api.lever.co/v0/postings/acme?mode=json": json.dumps(SOURCES["lever"]("A", "https://a.example/1"))}
        | {f"https://boards-api.greenhouse.io/v1/boards/b{n}/jobs?content=true": 429 for n in range(3)})  # fmt: skip
    import collect
    import sources

    rows = [{"id": n, "source": "greenhouse", "board": f"b{n}", "site": "x"} for n in range(3)]
    rec = types.SimpleNamespace(env={"ROLE_TERMS": "tech lead"})
    readings, held = collect.read_searches(
        rec, [*rows, {"id": 9, "source": "lever", "board": "acme", "site": "x"}], sources.Web(), None
    )
    assert held == ["greenhouse"] and [len(r.postings) for r in readings] == [0, 0, 1]
    assert len([u for u in net.asked if "greenhouse" in u]) == 2


@pytest.mark.parametrize(
    "link, api, answer",
    [
        ("https://boards.greenhouse.io/acme/jobs/12345", "https://boards-api.greenhouse.io/v1/boards/acme/jobs/12345",
         SOURCES["greenhouse"]("A", "https://x.example")["jobs"][0]),
        ("https://jobs.eu.lever.co/acme/u-1/apply", "https://api.eu.lever.co/v0/postings/acme/u-1",
         SOURCES["lever"]("A", "https://x.example")[0]),
        ("https://careers.acme.example/jobs/77", "https://careers.acme.example/jobs/77",
         '<script type="application/ld+json">'
         + json.dumps({"@type": "JobPosting", "description": TEXT, "validThrough": "2030-01-31"}) + "</script>"),
    ],
)  # fmt: skip
def test_one_postings_text_is_read_from_its_own_page(net, link, api, answer):
    net({api: answer if isinstance(answer, str) else json.dumps(answer)})
    import read_text

    text, ends = read_text.fetch(link)
    assert "payment services" in text and (ends == "2030-01-31") == ("careers" in link)


@pytest.mark.parametrize(
    "page, landed, gone",
    [
        ("This position has been filled. See our other jobs.", "", True),
        ("Applications are reviewed until the position is filled. " + TEXT, "", False),
        (TEXT, "https://acme.example/careers", True),
        (TEXT, "https://acme.example/de/careers/backend-4567", False),
    ],
)
def test_a_closed_posting_is_never_saved_as_the_ad(net, page, landed, gone):
    link = "https://acme.example/careers/4567"
    net({link: (page, landed or link)})
    import read_text

    if gone:
        with pytest.raises(read_text.Gone):
            read_text.fetch(link)
    else:
        assert read_text.fetch(link)[0]


def test_only_web_links_are_opened(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import web as module

    for link in ("file:///etc/passwd", "data:text/plain,x", "ftp://a.example/x"):
        with pytest.raises(OSError):
            module.urlopen(link, 1)
