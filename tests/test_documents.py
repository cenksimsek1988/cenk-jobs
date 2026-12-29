"""The CV and the cover letter as PDFs. The printer is a stand-in: it keeps the page it was given."""

import json
import pathlib
import sys

import pytest
from conftest import CENK_BASE, SCRIPTS

sys.path.insert(0, str(SCRIPTS))


@pytest.fixture
def documents(monkeypatch, home):
    """The module with its printer replaced; .pages holds each page it printed."""
    monkeypatch.setenv("CENK_BASE", CENK_BASE)
    import documents as module

    pages = []

    def printer(command, **_):
        made = next(a.split("=", 1)[1] for a in command if a.startswith("--print-to-pdf="))
        pages.append(pathlib.Path(made).with_name("page.html").read_text(encoding="utf-8"))
        pathlib.Path(made).write_bytes(module.printed)

    monkeypatch.setattr(module.subprocess, "run", printer)
    monkeypatch.setattr(module, "chrome", lambda env: "chrome")
    module.pages, module.printed = pages, b"%PDF-1.4 made up"
    (home / "letter.txt").write_text("Dear Acme,\n\nI moved payments to Kafka.\n\nKind regards,", encoding="utf-8")
    return module


@pytest.fixture
def env(home):
    import jsenv

    with open(home / "job-search.env", "a", encoding="utf-8") as f:
        f.write("PERSON_NAME=Jane McDoe\nPHOTO=me.jpg\n")
    return jsenv.load(str(home / "job-search.env"))


def test_two_roles_at_one_employer_are_two_letters(home, env, documents):
    jobs = json.loads((home / "apply" / "jobs.json").read_text(encoding="utf-8"))
    jobs["jobs"]["J2"]["employer"] = "Acme"
    (home / "apply" / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    for job in ("J1", "J2"):
        documents.job_letter(env, job, "letter.txt", "Backend")
    made = sorted(p.relative_to(home / "apply" / "letters").as_posix() for p in home.rglob("*Cover-Letter*.pdf"))
    name = "Jane-McDoe-Cover-Letter-Acme"
    assert made == [f"J1/{name}-Backend-Engineer.pdf", f"J2/{name}-Tech-Lead.pdf"]
    assert "Re: Tech Lead" in documents.pages[1] and '<div class="title">Backend Engineer</div>' in documents.pages[0]


def test_a_letter_never_names_a_repository_or_a_commit(home, env, documents):
    references = {"version": 1, "references": [{"id": "R1", "repo": "acme/payments-core"}]}
    (home / "career-records" / "references.json").write_text(json.dumps(references), encoding="utf-8")
    for word in ("payments-core", "3f2a9bc"):
        (home / "letter.txt").write_text(f"Dear Acme,\n\nI rebuilt {word}.", encoding="utf-8")
        with pytest.raises(SystemExit, match=word):
            documents.job_letter(env, "J1", "letter.txt")
    assert not documents.pages


def test_a_letters_paths_go_into_its_own_job_of_the_prepared_file(home, env, documents):
    prepared = home / "prepared.json"
    prepared.write_text(json.dumps({"company": "Acme", "jobs": [{"id": "J1"}, {"id": "J2"}]}), encoding="utf-8")
    documents.job_letter(env, "J1", "letter.txt", into=str(prepared))
    one, two = json.loads(prepared.read_text(encoding="utf-8"))["jobs"]
    assert (
        pathlib.Path(one["letter_pdf"]).is_file() and one["letter_txt"].endswith("letter.txt") and two == {"id": "J2"}
    )


def test_a_failed_print_leaves_the_old_cv_and_says_so(home, env, documents):
    documents.printed = b"nothing"
    with pytest.raises(SystemExit, match="no PDF"):
        documents.cv(env, [])
    assert (home / "CVs" / "Jane-Doe-CV-Backend.pdf").read_text(encoding="utf-8") == "%PDF-1.4 made up\n"


def test_a_cv_says_when_its_picture_is_missing(home, env, documents, capsys):
    documents.cv(env, ["backend"])
    assert "me.jpg, which is not there" in capsys.readouterr().err
    (home / "me.jpg").write_bytes(b"\xff\xd8")
    documents.cv(env, ["backend"])
    documents.cv(env, ["backend"], with_photo=False)
    assert ["<img class='photo'" in page for page in documents.pages] == [False, True, False]
    assert (home / "CVs" / "Jane-Doe-CV-Backend-no-photo.pdf").is_file()


def test_only_a_cv_that_is_printed_can_be_sent(home, cli):
    assert json.loads(cli("career.py", "cvs"))[0]["variant"] == "Backend"
    (home / "CVs" / "Jane-Doe-CV-Backend.pdf").unlink()
    said = cli("career.py", "cvs")
    assert "no PDF of Backend" in said and "[]" in said


def test_a_cheat_sheet_shows_the_next_steps_keywords_and_no_markup_of_theirs(home, cli):
    cli("track.py", "step", "J3", "add", "name=Tech call", "date=2099-01-10", "link=https://meet.example.com/x")
    (folder,) = home.glob("job-applications/J3 */01 *")
    (folder / "keywords.md").write_text("# Kafka\n- **Lag**: consumer <groups>\n$5 a day", encoding="utf-8")
    cli("cheat_sheet.py", "J3", "--columns", "2")
    page = (folder / "cheat-sheet-wide.html").read_text(encoding="utf-8")
    assert "<h2>Kafka</h2><p><b>Lag</b>: consumer &lt;groups&gt;</p><p>$5 a day</p>" in page
    assert "Tech call" in page and 'href="https://meet.example.com/x"' in page and "column-count: 2;" in page
    assert '<html lang="en">' in page and '<time id="day" datetime="2099-01-10">' in page
    cli("settings.py", "set", "PAGE_LANGUAGE=tr")
    cli("cheat_sheet.py", "J3")
    page = (folder / "cheat-sheet-wide.html").read_text(encoding="utf-8")
    assert '<html lang="tr">' in page and '"size":"yazı {size}"' in page


@pytest.mark.parametrize(
    "args, said",
    [
        (("87920", "USD", "USD", "--per", "year"), "typed: 90000 USD"),
        (("6700.01", "EUR", "EUR", "--per", "month"), "typed: 7000 EUR"),
        (("220000", "TRY", "TRY", "--per", "month"), "typed: 220000 TRY"),
        (("60000", "EUR", "USD", "--per", "year"), "= 64872 USD; typed: 65000 USD (ECB 1.0812, 2026-11-19)"),
        (
            ("4910", "EUR", "USD", "--per", "month", "--on", "2026-10", "--step", "100"),
            "typed: 5000 USD (ECB 1.0000, 2026-10-30)",
        ),
    ],
)
def test_a_pay_figure_is_rounded_as_people_say_it(home, cli, args, said):
    days = [("2026-11-19", "1.0812"), ("2026-10-30", "1.0")]
    cubes = "".join(f'<Cube time="{day}"><Cube currency="USD" rate="{rate}"/></Cube>' for day, rate in days)
    (home / "rates.xml").write_text(f'<E xmlns="http://ecb.example.com"><Cube>{cubes}</Cube></E>', encoding="utf-8")
    assert said in cli("fx.py", *args, "--rates", home / "rates.xml")


def test_an_amount_that_reads_two_ways_is_refused(cli):
    assert "two ways" in cli("fx.py", "60.000", "EUR", "EUR", "--per", "year", code=2)
