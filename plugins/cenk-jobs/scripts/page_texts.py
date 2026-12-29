"""The words of the pages, in the person's language (a library): fill(page, language, DATA=...) -> the page's HTML.

templates/texts/<language>.json holds every text a page shows that is not data, by page and key; a key a language lacks
is taken from en.json. The scripts send codes and values, {"code": "status.rejected", "values": {"day": ...}}, and
templates/texts/texts.js, which is put into each page, finds their words.
"""

import html
import json
import re

import jsenv

TEMPLATES = jsenv.SCRIPTS.parent / "templates"


def of(page, language):
    """The texts of a page: {key: a text, or its plural forms}, and the locale its days and numbers are written for."""
    files = [json.loads((TEMPLATES / "texts" / f"{n}.json").read_text(encoding="utf-8")) for n in ("en", language)]
    return {key: text for texts in files for key, text in {**texts[page], "locale": texts["locale"]}.items()}


def in_script(data):
    """Data as JSON inside a page. Every "<" is escaped, so no text of a posting can end its block."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")


def fill(page, language, **given):
    """A page's template: {{a.key}} is that text, a name in capitals what is given here, as HTML."""
    texts = of(page, language)
    tools = (TEMPLATES / "texts" / "texts.js").read_text(encoding="utf-8")
    given = {"LANGUAGE": language, "TEXTS": in_script(texts), "TEXT_TOOLS": tools, **given}
    template = (TEMPLATES / page / "index.html").read_text(encoding="utf-8")

    def part(name):  # called once a place: what is put in is never searched for more to fill
        return given[name] if name in given else html.escape(texts[name])

    return re.sub(r"\{\{([\w.-]+)\}\}", lambda m: part(m[1]), template)


def message(code, **values):
    """A text for the page to say. Example: message("status.rejected", day={"day": "2026-11-20"})."""
    return {"code": code, "values": values}
