"""The pages' words: every one is in a file for each language, and none is left in a template or a script."""

import html
import json
import re
import sys

import pytest
from conftest import PLUGIN, SCRIPTS, read_page

sys.path.insert(0, str(SCRIPTS))
import dashboard_data  # noqa: E402
import employers  # noqa: E402
import logins  # noqa: E402
import model  # noqa: E402
import page_texts  # noqa: E402
import questions  # noqa: E402
import runlog  # noqa: E402
import settings  # noqa: E402

FILES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (PLUGIN / "templates" / "texts").glob("*.json")}
PAGES = ("dashboard", "questions", "cheat-sheet")
TOOLS = (PLUGIN / "templates" / "texts" / "texts.js").read_text(encoding="utf-8")
NOW = ("--now", "2026-12-01T12:00")
KEY = r"[a-z]+(?:-[a-z]+)*(?:\.[a-z]+(?:-[a-z]+)*)+"  # "app.show-all"

# Where a page or a script puts a key together: its first part, and every code that can follow.
STEPS = {w.replace(" ", "-") for w in model.STEP_ENDS.values()} | {"ended", "proposed", "upcoming", "waiting", "past"}
CODES = {
    "dashboard": {
        "stage.": dashboard_data.STAGE_ORDER,
        "status.": dashboard_data.STAGE_ORDER,
        "why.": model.WHY,
        "level.": {*employers.LEVELS, *employers.OWN_LEVELS},
        "mode.": model.MODES,
        "login.": {*logins.STATUSES} - {"excluded"},
        "state.": STEPS,
        "action.": [*dashboard_data.RECONNECT, "sign-in"],
        "queued.": ("no-login", "signed-in", "send", "unread", "new"),
        "run.state.": {*runlog.RESULTS, "running", "no-end"} - {"started"},
        "run.next.": ("daily", "weekdays"),
        "excluded.by.": ("decision", "rules", "screening"),
        "kind.": ("urgent", "late", "task", "click", "todo", "sign-in"),
        "place.": ("pc", "phone"),
        "result.": ("positive", "awaiting", "negative", "withdrawn"),
        "weeks.": ("positive", "awaiting", "negative", "withdrawn"),
        "logins.group.": ("needs", "idle", "signed-in", "connected", "out"),
        "steps.": ("ahead", "awaited", "behind"),
        "steps.n-": ("ahead", "awaited", "behind"),
        "claude.": ("working", "queued"),
        "problem.": {"other"},
    },
    "questions": {
        "open.": questions.TASKS,
        "button.": {*employers.DECISIONS, "discuss", "done"},
        "by.": ("claude", "done", "sent"),
    },
    "cheat-sheet": {},
}


def source(page):
    return (PLUGIN / "templates" / page / "index.html").read_text(encoding="utf-8")


def forms(text):
    return list(text.values()) if isinstance(text, dict) else [text]


def scripts_of(page):
    """The page's own code without its comments, its regular expressions, its notes in the browser's console and what it
    writes to Claude in English."""
    code = source(page).rpartition("<script>")[2]
    code = re.sub(r"// --- to Claude:.*?(?=// ---)", "", code, flags=re.S)
    code = re.sub(r"(?m)(^|\s)//.*$|\bconsole\.\w+\('[^']*'", "", code)
    return re.sub(r"(?<=[(,])/(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*", "''", code)


def strings(code):
    """The texts in quotes of some code; of one in backquotes the parts around its values, and the texts in those."""
    out = []
    for text in re.findall(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"|`(?:[^`\\]|\\.)*`", code):
        if text[0] == "`":
            value = r"\$\{((?:[^{}]|\{[^{}]*\})*)\}"
            out += [part for inner in re.findall(value, text) for part in strings(inner)]
            text = re.sub(value, " | ", text)
        out.append(text[1:-1])
    return out


def prose(page):
    """The texts of a page's code that a person would read: a word with a capital, or two words in a row that are no
    classes of its style sheet."""
    known, out = set(re.findall(r"\.([a-zA-Z][\w-]*)", source(page).partition("</style>")[0])), []
    for text in strings(scripts_of(page)):
        if text == "noopener noreferrer" or text.startswith("http://www.w3.org/"):
            continue
        plain = [word for word in re.findall(r"(?<![\w.-])[a-z]{2,}(?![\w.-])", text) if word not in known]
        if re.search(r"(?<![\w-])[A-Z][a-z]", text) or len(plain) > 1:
            out.append(text)
    return out


def test_the_languages_are_those_the_setting_takes():
    assert set(FILES) == set(settings.SETTINGS["PAGE_LANGUAGE"][1].split("|"))
    assert settings.SETTINGS["PAGE_LANGUAGE"][0] == "en"


@pytest.mark.parametrize("language", sorted(FILES))
@pytest.mark.parametrize("page", PAGES)
def test_a_language_has_every_text_with_the_same_values(page, language):
    english, own = FILES["en"][page], FILES[language][page]
    missing = sorted(set(own) ^ set(english))
    assert not missing
    for key, text in own.items():
        assert all(form.strip() for form in forms(text)), key
        assert not isinstance(text, dict) or "other" in text, key
        named = [set(re.findall(r"\{(\w+)\}", " ".join(forms(t)))) for t in (text, english[key])]
        assert named[0] == named[1], key
        assert not re.search(r"[{}]", re.sub(r"\{\w+\}", "", " ".join(forms(text)))), key


@pytest.mark.parametrize("page", PAGES)
def test_every_key_a_page_names_has_a_text_and_every_text_is_shown(page):
    texts, code = FILES["en"][page], scripts_of(page)
    named = set(re.findall(r"\{\{([a-z][\w.-]*)\}\}", source(page)))  # in the markup
    named |= set(re.findall(r"\bt\('([\w.-]+)'[,)]", code))
    named |= {text for text in strings(code) if re.fullmatch(KEY, text)}
    if page != "cheat-sheet":  # the codes the scripts send
        sent = (SCRIPTS / ("dashboard_data.py" if page == "dashboard" else "questions.py")).read_text(encoding="utf-8")
        named |= set(re.findall(r"\bmessage\(\"([\w.-]+)\"", sent))
        put_together = set(re.findall(r"\bmessage\(f\"([\w.-]+)\{", sent))
    else:
        put_together = set()
    put_together |= set(re.findall(r"\bt\('([\w.-]+)' \+", code))
    put_together |= {f"{name}." for name in re.findall(r"\bnameOf\('([\w-]+)'", code)}
    assert put_together <= set(CODES[page]), "a new set of codes: add it to CODES"
    named |= {first + code for first, codes in CODES[page].items() for code in codes}
    named |= {f"problem.{name}" for name in noted()} if page == "dashboard" else set()
    whole = {text for text in strings(code) if text in texts}  # a key that is chosen first, or read by name
    whole |= {key for key in re.findall(r"\bTEXTS\.(\w+)", code) if key in texts}
    without_a_text, shown_nowhere = sorted(named - set(texts)), sorted(set(texts) - named - whole)
    assert not without_a_text
    assert not shown_nowhere


def noted():
    """The steps of a run whose problems the scripts note themselves."""
    code = "\n".join(f.read_text(encoding="utf-8") for f in SCRIPTS.glob("*.py"))
    found = re.findall(r"\b(?:runlog\.note|problem)\((?:run\.)?env, \"([a-z ]+)\"", code)
    return {name.replace(" ", "-") for name in found}


@pytest.mark.parametrize("page", PAGES)
def test_no_text_is_left_in_a_template(page):
    markup = re.sub(r"<style>.*?</style>|<script.*?</script>|<!--.*?-->|\{\{[\w.-]+\}\}", "", source(page), flags=re.S)
    shown = [text.strip() for text in re.findall(r">([^<]*)<", markup)]
    shown += re.findall(r"(?:placeholder|title|alt|aria-label)=\"([^\"]*)\"", markup)
    assert not [text for text in shown if re.search(r"[^\W\d_]", text)]
    assert not prose(page)


def test_a_text_a_language_lacks_is_the_english_one(monkeypatch, tmp_path):
    folder = tmp_path / "texts"
    folder.mkdir()
    for name, texts in (("en", {"a": "one", "b": "two"}), ("tr", {"a": "bir"})):
        (folder / f"{name}.json").write_text(json.dumps({"locale": name, "dashboard": texts}), encoding="utf-8")
    monkeypatch.setattr(page_texts, "TEMPLATES", tmp_path)
    assert page_texts.of("dashboard", "tr") == {"a": "bir", "b": "two", "locale": "tr"}


@pytest.mark.parametrize("language", sorted(FILES))
def test_the_setting_chooses_the_language_of_both_pages(home, cli, language):
    cli("settings.py", "set", f"PAGE_LANGUAGE={language}")
    cli("dashboard.py", "render", home / "out", *NOW)
    for page in ("dashboard", "questions"):
        made, texts = (home / "out" / page / "index.html").read_text(encoding="utf-8"), FILES[language][page]
        assert f'<html lang="{language}">' in made and f"<title>{html.escape(texts['title'])}</title>" in made
        assert not re.search(r"\{\{[\w.-]+\}\}", made) and TOOLS in made
        assert read_page(made, "ja-texts") == {**texts, "locale": FILES[language]["locale"]}


def test_a_new_language_puts_both_published_pages_behind(home, cli):
    links = [f"{key}=https://claude.ai/artifact/{key}" for key in ("DASHBOARD_URL", "QUESTIONS_PAGE")]
    cli("settings.py", "set", *links)
    cli("dashboard.py", "render", home / "out")
    cli("dashboard.py", "published", home / "out", "dashboard", "questions")
    assert "up to date" in cli("dashboard.py", "check")
    cli("settings.py", "set", "PAGE_LANGUAGE=tr")
    assert "behind the records: dashboard, questions" in cli("dashboard.py", "check")


def test_a_text_of_the_records_that_looks_like_a_place_for_one_stays_as_it_is(home, cli):
    cli("track.py", "add", "Acme {{title}}", "{{DATA}} {n}", "https://jobs.example.com/x", "id=J20")
    cli("track.py", "sent", "J20", "cv=Backend", "letter=none", "sent")
    cli("dashboard.py", "render", home / "out", *NOW)
    made = (home / "out" / "dashboard" / "index.html").read_text(encoding="utf-8")
    row = next(row for row in read_page(made)["applications"] if row["id"] == "J20")
    assert (row["company"], row["role"]) == ("Acme {{title}}", "{{DATA}} {n}")


def test_a_figure_after_the_word_pay_stays_hidden():
    assert dashboard_data.after("pay", "58000 to 62000") == "[private]"
    assert dashboard_data.after("other", "no word since 2026") == "no word since 2026"


def test_a_figure_that_the_cut_drops_does_not_hide_the_sentence():
    text = "they went on with somebody who already knew the product and the team and the market, and would only pay 90k"
    text = "after the call " + text
    assert len(text) > 115
    shown = dashboard_data.after("other", text)
    assert shown.startswith("after the call they went on") and "90k" not in shown


def test_the_texts_for_claude_name_the_tabs_of_every_language():
    said = (PLUGIN / "references" / "pages.md").read_text(encoding="utf-8")
    tabs = [text for of in FILES.values() for key, text in of["dashboard"].items() if key.startswith("tab.")]
    assert not [tab for tab in tabs if tab not in said]
