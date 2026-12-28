"""The texts: what they name exists, and they stay short enough to be read whole."""

import functools
import json
import re
import subprocess
import sys

import pytest
from conftest import PLUGIN, ROOT

PROMPTS = sorted(PLUGIN.rglob("*.md"))
DOCS = [ROOT / n for n in ("README.md", "CLAUDE.md", "CONTRIBUTING.md", "docs/architecture.md", "docs/decisions.md")]
FOLDERS = "references|templates|skills|agents|workflows|cloud|prompts|scripts|data|hooks|tests|docs|evals"
# The most words a text may have, by the first of these it matches. A text that needs more is two texts.
WORDS = (
    ("README.md", 900),
    ("CLAUDE.md", 500),
    ("docs/architecture.md", 900),
    ("docs/decisions.md", 700),
    ("RULES.md", 900),
    ("skills/*/*.md", 1050),
    ("agents/*.md", 250),
    ("references/sites/*.md", 200),
    ("references/*.md", 1000),
    ("prompts/*.md", 550),
)

each_prompt = pytest.mark.parametrize("text", PROMPTS, ids=lambda p: p.relative_to(PLUGIN).as_posix())
each_text = pytest.mark.parametrize("text", [*PROMPTS, *DOCS], ids=lambda p: p.relative_to(ROOT).as_posix())


def read(text):
    return text.read_text(encoding="utf-8")


@functools.cache
def code():
    """All the plugin's code as one text."""
    files = [f for d in ("scripts", "cloud", "hooks") for f in (PLUGIN / d).iterdir() if f.suffix in (".py", ".sh")]
    return "\n".join(read(f) for f in files)


@functools.cache
def script(name):
    """(the source of a script, what its --help prints); None for one that is not there."""
    file = next((f for d in ("scripts", "cloud", "hooks") if (f := PLUGIN / d / name).is_file()), None)
    if not file:
        return None
    done = subprocess.run([sys.executable, "-I", file, "--help"], capture_output=True, encoding="utf-8", timeout=60)
    return read(file), done.stdout


@each_text
def test_every_file_a_text_names_is_there(text):
    links = re.findall(r"\]\((?!https?:)([^)#]+)\)", read(text))
    paths = re.findall(
        rf"(?<![\w/<-])((?:\.\./)*(?:{FOLDERS})/[\w./-]+\.(?:md|py|js|jsonl?|html|sh|txt))\b", read(text)
    )
    gone = [n for n in [*links, *paths] if not any((d / n).exists() for d in (text.parent, PLUGIN, ROOT))]
    assert not gone


@each_text
def test_every_command_a_text_names_is_one(text):
    """`track.py sent J7 --x`: the script, its command and its options are there."""
    wrong = []
    for span in re.findall(r"`([^`\n]+)`", read(text)):
        for name, words in re.findall(r"(?<![\w/-])(\w+\.py)\b([^|]*)", span):
            found = script(name)
            if not found:
                wrong.append(name)
                continue
            source, shown = found
            command = re.match(r" ([a-z][a-z-]+)\b(?!\.)", words)
            if command and command[1] not in shown + source:
                wrong.append(f"{name} {command[1]}")
            source += "--help" + "--yes --here --common" * (name == "profilelib.py")  # cenk-base's own options
            wrong += [f"{name} {option}" for option in re.findall(r" (--[a-z-]+)", words) if option not in source]
    assert not wrong


@each_prompt
def test_every_setting_a_prompt_names_is_read(text):
    named = set(re.findall(r"\b[A-Z]+(?:_[A-Z]+)+\b", read(text)))
    assert not [n for n in named if n not in code() and n not in read(PLUGIN / "hooks" / "hooks.json")]


@each_text
def test_a_text_stays_within_its_size(text):
    limit = next((most for pattern, most in WORDS if text.match(pattern)), None)
    assert not limit or len(read(text).split()) <= limit


def test_skills_and_agents_say_what_they_are_for():
    for text in [*PLUGIN.glob("skills/*/SKILL.md"), *PLUGIN.glob("agents/*.md")]:
        front = re.match(r"---\n(.*?)\n---\n", read(text), re.S)
        name = text.parent.name if text.name == "SKILL.md" else text.stem
        assert front and f"name: {name}\n" in front[1] and re.search(r"^description: \S", front[1], re.M), text


def test_the_version_is_the_newest_change():
    version = json.loads(read(PLUGIN / ".claude-plugin" / "plugin.json"))["version"]
    assert re.search(r"^## \[?v?([\d.]+)", read(ROOT / "CHANGELOG.md"), re.M)[1] == version


def test_every_published_fact_about_an_employer_has_its_source():
    data = json.loads(read(PLUGIN / "data" / "employer-research.json"))
    facts = [f for employer in data["employers"] for f in employer["facts"]]
    assert facts and all(f["source"].startswith("https://") and f["fact"] and f["read"] for f in facts)
