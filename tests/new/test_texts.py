"""The prompts: what they point to exists, and they stay short enough to be read whole."""

import json
import re

import pytest
from conftest import PLUGIN, ROOT

TEXTS = sorted(p for p in PLUGIN.rglob("*.md") if "node_modules" not in p.parts)
WORDS = {"skills": 3400, "agents": 600, "RULES": 5800, "references": 6000}  # the largest of each today: only down


def ids(path):
    return path.relative_to(PLUGIN).as_posix()


@pytest.mark.parametrize("text", TEXTS, ids=ids)
def test_every_file_a_prompt_names_is_there(text):
    named = re.findall(
        r"(?<!CENK_BASE/)\b((?:RULES|references|templates|skills|agents|workflows|cloud)/[\w./-]+\.(?:md|py|js|mjs|json|html|sh))\b",
        text.read_text(encoding="utf-8"),
    )
    assert not [n for n in set(named) if not (PLUGIN / n).exists() and not (text.parent / n).exists()]


@pytest.mark.parametrize("text", TEXTS, ids=ids)
def test_every_script_a_prompt_names_is_there(text):
    named = set(re.findall(r"(?<![\w/-])(\w+\.py)\b", text.read_text(encoding="utf-8")))
    known = {"profile.py"} | {
        p.name for d in ("scripts", "hooks", "cloud") for p in (PLUGIN / d).glob("*.py")
    }  # profile.py: cenk-base's
    assert not named - known


@pytest.mark.parametrize("text", TEXTS, ids=ids)
def test_a_prompt_stays_within_its_size(text):
    limit = WORDS.get(text.relative_to(PLUGIN).parts[0])
    assert not limit or len(text.read_text(encoding="utf-8").split()) <= limit


def test_skills_and_agents_say_what_they_are_for():
    for text in [*PLUGIN.glob("skills/*/SKILL.md"), *PLUGIN.glob("agents/*.md")]:
        front = re.match(r"---\n(.*?)\n---\n", text.read_text(encoding="utf-8"), re.S)
        assert front and re.search(r"^description: \S", front.group(1), re.M), text


def test_the_version_is_the_newest_change():
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert (
        re.search(r"^## \[?v?([\d.]+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1) == version
    )


def test_every_published_fact_about_an_employer_has_its_source():
    data = json.loads((PLUGIN / "data" / "employer-research.json").read_text(encoding="utf-8"))
    facts = [f for employer in data["employers"] for f in employer["facts"]]
    assert facts and all(f["source"].startswith("https://") and f["fact"] and f["read"] for f in facts)
