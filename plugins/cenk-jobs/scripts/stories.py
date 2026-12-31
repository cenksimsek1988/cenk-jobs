"""The person's story cards, one experience a file, and the references behind them. Both are private records.

career-records/stories/<slug>.md:
    ---
    title: Moved payments to Kafka
    topics: [kafka, migration, leadership]
    when: 2021 - 2022
    sources: [R1, R2]
    use: interview                       only on a card that no letter may tell
    ---
    ## Situation / ## Task / ## Action / ## Result / ## Today        Today: what the person would do today

career-records/references.json names each source once, {"id": "R1", "type": "commit", ...}. An id is never given to
another thing: a source that is gone keeps its line with status "missing". A letter and an interview read only the
cards that match their topics, and never a repository's name or a commit id. career.py stories shows them.
"""

import json
import os
import re

import jsenv
import store

SECTIONS = ("Situation", "Task", "Action", "Result", "Today")
WORDS = {
    "type": ("commit", "pr", "document", "measurement", "product"),
    "status": ("verified", "missing"),
}
FIELDS = ("id", "type", "project", "date", "proves", "status")
COMMIT = r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b"


def folder(env):
    return os.path.join(os.path.dirname(env.path("MASTER_RECORD")), "stories")


def _card(file):
    """One file as {slug, title, topics, when, sources, sections: {name: text}}; a part that is not there is empty."""
    with open(file, encoding="utf-8-sig") as f:
        text = f.read()
    front, _, body = text.partition("---\n")[2].partition("\n---") if text.startswith("---\n") else ("", "", text)
    pairs = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", front))
    listed = {k: [x for x in re.split(r"\s*,\s*", pairs.get(k, "").strip("[] ")) if x] for k in ("topics", "sources")}
    parts = re.split(r"(?m)^##[ \t]+(.+?)[ \t]*$", body)
    slug = os.path.splitext(os.path.basename(file))[0]
    return {"slug": slug, **{key: pairs.get(key, "") for key in ("title", "when", "use")}, **listed,
            "sections": {name: said.strip() for name, said in zip(parts[1::2], parts[2::2], strict=True)}}  # fmt: skip


def cards(env):
    names = sorted(os.listdir(folder(env))) if os.path.isdir(folder(env)) else []
    return [_card(os.path.join(folder(env), name)) for name in names if name.endswith(".md")]


def references(env):
    """The list of references.json; empty when there is none."""
    file = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), "references.json")
    if not os.path.isfile(file):
        return []
    try:
        with open(file, encoding="utf-8-sig") as f:
            return [dict(r) for r in json.load(f)["references"]]
    except (ValueError, KeyError, TypeError) as fault:
        raise SystemExit(f"{store.shown(env, file)} cannot be read ({type(fault).__name__})") from None


def _inner(env):
    """What only the person's records may name: a repository of the references, a commit id."""
    repos = {n for r in references(env) for n in (r.get("repo"), str(r.get("repo") or "").split("/")[-1]) if n}
    names = [rf"(?<![\w/-]){re.escape(n)}(?![\w/-])" for n in sorted(repos, key=len, reverse=True)]
    return re.compile("|".join([*names, COMMIT]))


def leaks(env, text):
    """The repository names and commit ids in a text: what a letter must not hold."""
    return list(dict.fromkeys(m[0] for m in _inner(env).finditer(text)))


def matching(env, topics):
    """The cards of any of these topics, by whole words: "kafka" finds a card of "kafka streams"."""
    wanted = [_words(t) for t in topics if _words(t)]
    return [c for c in cards(env) if any(f" {w} " in f" {_words(t)} " for w in wanted for t in c["topics"])]


def for_ad(env, ad, most=3):
    """The cards a letter for this ad may draw on, as text: the ones with the most topics in the ad's own words, without
    what the person would do today and what they still have to fill in, "(to fill: the year)"."""
    words, scored = f" {_words(ad)} ", []
    for card in cards(env):
        named = sum(f" {_words(topic)} " in words for topic in card["topics"])
        if named and card["use"] != "interview":
            card["sections"].pop("Today", None)
            scored.append((-named, card["slug"], re.sub(r" ?\(to fill\b[^)]*\)", "", shown(env, card))))
    return [text for *_, text in sorted(scored)[:most]]


def _words(text):
    return " ".join(re.findall(r"[a-z0-9+#]+", jsenv.plain(text)))


def shown(env, card):
    """A card whole, as an agent reads it: without its sources, a repository or a commit."""
    text = f"# {card['title']} ({card['when']})\n" + "\n".join(f"{n}: {t}" for n, t in card["sections"].items() if t)
    return clean(env, text)


def clean(env, text):
    """A text without the names of repositories and commits."""
    return _inner(env).sub("[left out]", text)


def index(env):
    return [f"{c['slug']}: {c['title']} [{', '.join(c['topics'])}]" for c in cards(env)]


def check(env):
    """What is wrong with the cards and the references, a line each."""
    refs, out = references(env), []
    ids = [str(r.get("id")) for r in refs]
    for r in refs:
        needs = (*FIELDS, "repo", "commit") if r.get("type") == "commit" else FIELDS
        faults = [f"no {k}" for k in needs if not r.get(k)]
        faults += [] if re.fullmatch(r"R\d+", str(r.get("id"))) else ["an id is R and a number"]
        faults += ["its id is there twice"] if ids.count(str(r.get("id"))) > 1 else []
        faults += [f"its {k} is none of {', '.join(words)}" for k, words in WORDS.items() if r.get(k) not in words]
        out += [f"reference {r.get('id')}: {'; '.join(faults)}"] if faults else []
    for c in cards(env):
        faults = [f"no {k}" for k in ("title", "topics", "when", "sources") if not c[k]]
        faults += [f"no {name}" for name in SECTIONS if not c["sections"].get(name)]
        faults += [f"no reference {i}" for i in c["sources"] if i not in ids]
        faults += [f"its text names {x}: that belongs in references.json" for x in leaks(env, str(c["sections"]))]
        out += [f"{c['slug']}: {'; '.join(faults)}"] if faults else []
    return out
