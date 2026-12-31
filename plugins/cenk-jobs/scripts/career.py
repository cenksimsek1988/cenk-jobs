"""The career record (career-records/career.json): what the person did, wants and answers, as facts.

    career.py part fit|screen|form|letter|review [--out <file>]     what one kind of agent may read of it
    career.py find "kafka, consumer groups"                         the record's facts that name one of these words
    career.py stories [--topic kafka,leadership | --check]          the story cards: a list, the matching ones, faults
    career.py answers [notice_period]                               the answers given for forms, or one of them
    career.py get preferences.interview_scheduling                  one value, as JSON
    career.py set form_answers.notice_period "2 months" [--old "1 month"]     change a value that is there
    career.py add experience.acme.notes "Led the move to Java 21"   a new key, or one item more in a list
    career.py learn "Led the move to Kafka at Acme, 2021" --source <name>     a fact with no key of its own
    career.py cvs                                                   the CV versions with a PDF, as JSON
    career.py pay "Rome" [--set "75000 EUR gross a year"]           the person's figure for a city or country

A key's names are joined by dots, and an item of a list is named by its id (experience.acme). A value is JSON, or a
text as typed. An old value goes to career-history.jsonl. An answer nobody gave prints "not in the records": ask, never
infer. The person's own facts (name, contact, birth date) are in their profile (profilelib.py), never here.

The record's keys: profile {title, availability, ...}, experience [{id, employer, role, dates, summary, achievements
[{text}]}], education, certificates, skills {levels [{level, items}]}, languages, preferences {locations, work_modes,
pay, employer_rules}, form_answers, cv_rules, decisions, learnings, card (a page of facts every reading agent gets).
An item with "status": "pending" was confirmed by nobody, one with "private": true goes to no agent.
"""

import argparse
import collections
import contextlib
import datetime
import itertools
import json
import os
import re
import sys
import textwrap
import typing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import documents
import jsenv
import places
import profilelib
import store
import stories
from privacy import no_pay

PARTS = json.loads((jsenv.SCRIPTS.parent / "templates" / "career-parts.json").read_text(encoding="utf-8"))
PARTS.pop("_about")
OF_PROFILE = ("person", "private", "contacts")
FOUND = 20  # lines find prints
EMPTY = ("", None, {}, [])
LINE = 1500  # characters of a line: a reading tool cuts a longer one


# --- the file ---


def record(env):
    """The career record to look at; a file that is none ends the command."""
    file = env.path("MASTER_RECORD")
    said = f"{store.shown(env, file)}, the career record,"
    try:
        with open(file, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as fault:
        sys.exit(f"{said} cannot be read ({type(fault).__name__})")
    if not isinstance(data, dict) or (data.get("meta") or {}).get("schema", 1) != 1:
        sys.exit(f"{said} is not in the shape this plugin reads")
    return data


@contextlib.contextmanager
def edit(env):
    """The career record to change: written whole when the block ends, one writer at a time."""
    with store.lock(env):
        data = record(env)
        before = json.dumps(data)
        yield data
        if json.dumps(data) == before:
            return
        store.at_home(env)
        store.write_file(env.path("MASTER_RECORD"), json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# --- what an agent may read ---


def _left_out(item):
    """An item no agent gets: confirmed by nobody, replaced by a later one, or private."""
    if not isinstance(item, dict):
        return False
    flagged = item.get("private") is True or item.get("pending") is True or item.get("superseded")
    return bool(flagged or re.match("pending|.*(superseded|replaced)", f"{item.get('status')} {item.get('kind')}"))


def _own_words(key):
    """A key of the record's own bookkeeping: the person's wording, where a fact came from, what it was before."""
    return key.startswith("_") or bool(re.search(r"(^|_)(words|typed|source|history|evidence|changes)$", key))


def settled(value):
    """A value without the items no agent gets and without the bookkeeping, at any depth."""
    if isinstance(value, dict):
        return {k: settled(v) for k, v in value.items() if not _own_words(k) and not _left_out(v)}
    return [settled(v) for v in value if not _left_out(v)] if isinstance(value, list) else value


def fields(text):
    """A part's "show" as {key: its inner keys, {} for all of them}. Example: "a b{c,d}" is {"a": {}, "b": {"c": {},
    "d": {}}}."""
    out = last = {}
    around = [out]
    for word in re.findall(r"[^{},\s]+|[{}]", text):
        if word == "{":
            around.append(last)
        elif word == "}":
            around.pop()
        else:
            last = around[-1][word] = {}
    return out


def chosen(value, wanted):
    """The wanted keys of a value; of a list, those of each item. A plain value has no keys: it stays."""
    if isinstance(value, list):
        return [chosen(v, wanted) for v in value]
    if not wanted or not isinstance(value, dict):
        return value
    return {k: chosen(value[k], inner) for k, inner in wanted.items() if k in value}


def _merged(one, two):
    """Two selections as one: a key that either names whole is whole."""
    out = {**one, **two}
    for key in one.keys() & two.keys():
        out[key] = _merged(one[key], two[key]) if one[key] and two[key] else {}
    return out


class Part(typing.NamedTuple):
    show: dict  # the record's keys, as `fields` gives them
    person: list  # the keys of the profile's person
    also: list  # the lists _made makes


def part_of(name):
    """A part as templates/career-parts.json describes it, with the parts it joins."""
    said = PARTS[name]
    show, person, also = fields(" ".join(said.get("show", []))), said.get("person", []), said.get("also", [])
    for other in map(part_of, said.get("of", [])):
        show, person, also = _merged(show, other.show), person + other.person, also + other.also
    return Part(show, list(dict.fromkeys(person)), list(dict.fromkeys(also)))


def lines(name, value, deep=0):
    """A value as text: a line for each plain value and for each item of a list. An empty value gives no line."""
    lead = " " * deep
    if isinstance(value, dict):
        inner = [line for k, v in value.items() for line in lines(k, v, deep + 1)]
        return [f"{lead}{name}:", *inner] if inner else []
    if isinstance(value, list):
        items = [v for v in value if v not in EMPTY]
        if all(isinstance(v, str) and len(v) < 40 for v in items):
            return lines(name, ("; " if any("," in v for v in items) else ", ").join(items), deep)
        return [f"{lead}{name}:", *(line for v in items for line in _item(v, deep + 1))]
    return [] if value in EMPTY else _wrapped(f"{name}: {_said(value)}", lead)


def _item(value, deep):
    """An item of a list: its plain values on one line after a dash, its lists under it."""
    held = value if isinstance(value, dict) else {"": value}
    flat = {k: _said(v) for k, v in held.items() if not isinstance(v, (dict, list)) and v not in EMPTY}
    head = "; ".join(f"{k}: {v}" if len(flat) > 1 else v for k, v in flat.items())
    under = [line for k, v in held.items() if isinstance(v, (dict, list)) for line in lines(k, v, deep + 1)]
    return (_wrapped(f"- {head}", " " * deep) if head or under else []) + under


def _said(value):
    return ("yes" if value else "no") if isinstance(value, bool) else str(value)


def _wrapped(text, lead):
    keep = {"break_long_words": False, "break_on_hyphens": False}
    return textwrap.wrap(" ".join(text.split()), LINE, initial_indent=lead, subsequent_indent=lead + " ", **keep)


def never_claims(data):
    """{name: what is never to be claimed}: every key of that name, whichever part of the record holds it."""
    out = {}

    def walk(value, name):
        if isinstance(value, list):
            value = {str(v["id"]): v for v in value if isinstance(v, dict) and v.get("id")}
        for key, inner in value.items() if isinstance(value, dict) else ():
            if key in ("never_claim", "not_known"):
                out[f"{name}{key}"] = inner
            else:
                walk(inner, f"{name}{key}.")

    walk(data, "")
    return out


def _made(env, kind, data, profile):
    """One of the lists a part gets besides the record's own keys."""
    if kind == "form_answers":
        given = answers_given(data)
        return {k: "[private]" if "[private]" in no_pay(v) else v for k, v in given.items()}
    if kind == "never_claim":
        return never_claims(data)
    if kind == "employer_decisions":
        return [chosen(d, fields("date text")) for d in data.get("decisions") or [] if d.get("scope") == "employer"]
    if kind == "employment":
        return settled((profile.get("data") or {}).get("employment"))
    return profilelib.form_facts(profile)


def view(env, name, data, profile):
    """A part as {key: value}: what the person is first, then the record's keys, then the made lists."""
    wanted, clean = part_of(name), settled(data)
    own = (profile.get("data") or {}).get("person") or {}
    return {
        "person": {key: settled(own[key]) for key in wanted.person if key in own},
        **chosen(clean, wanted.show),
        **{kind: _made(env, kind, clean, profile) for kind in wanted.also},
    }


def part(env, name, data=None, profile=None):
    """The text of a part. No pay figure is in one: the code compares pay and fills it in."""
    held = view(env, name, data or record(env), profile or profilelib.load(env))
    out = [f"The {name} part of the person's career record. Facts only: claim nothing it does not say."]
    out += [line for key, value in held.items() for line in lines(key, value)]
    return "\n".join(_without_pay(line) for line in out) + "\n"


def _without_pay(line):
    """A line with no figure stays as it is: a rule about pay is no pay."""
    lead = line[: len(line) - len(line.lstrip())]
    return lead + no_pay(line) if re.search(r"\d", line) else line


def sizes(env):
    """[(part, characters, budget)]."""
    data, profile = record(env), profilelib.load(env)
    return [(name, len(part(env, name, data, profile)), PARTS[name]["budget"]) for name in PARTS]


def _texts(value, name):
    """(the key it stands under, the text) of every text in a value."""
    if isinstance(value, str):
        yield name, " ".join(value.split())
    for key, inner in value.items() if isinstance(value, dict) else ():
        yield from _texts(inner, name if key in ("fact", "text") else key)
    for inner in value if isinstance(value, list) else ():
        yield from _texts(inner, name)


def find(env, words):
    """The facts that name one of the words, by whole words: of the experience first, then of what was learned."""
    wanted = [re.escape(jsenv.plain(w.strip())) for w in words.split(",") if w.strip()]
    if not wanted:
        sys.exit("find takes one word or more, with commas between")
    pattern, data = re.compile(rf"(?<!\w)(?:{'|'.join(wanted)})(?!\w)"), settled(record(env))
    keys = ("experience", "people_management", "personal_projects", "education", "learnings")
    found = [f"{name}: {text}" for key in keys for name, text in _texts(data.get(key), key)]
    return list(dict.fromkeys(no_pay(f) for f in found if pattern.search(jsenv.plain(f.partition(": ")[2]))))


def about(env, texts, budget=6000):
    """What was learned of each skill these texts name. No part shows it. Example: a gap "limited front end (React)"
    brings the pages they built in React. The skills take turns, the shortest facts first, and one too long for the rest
    of the budget is left out. A fact has its day in front: of two that disagree the newer counts."""
    data = settled(record(env))
    facts = {}
    for row in data.get("learnings") or []:
        text, day = (row.get("fact"), row.get("date")) if isinstance(row, dict) else (row, "")
        text = no_pay(" ".join(str(text or "").split()))
        facts[f"{day}: {text}" if day else text] = _tokens(text)
    # Only the names of skills count: the plain words of a gap would bring notes on the search itself.
    wanted = sorted(_skill_names(data, facts) & set().union(*map(_tokens, texts)))
    piles = [sorted((f for f, tokens in facts.items() if skill in tokens), key=len) for skill in wanted]
    out = []
    for fact in dict.fromkeys(f for turn in itertools.zip_longest(*piles) for f in turn if f):
        if len(fact) <= budget:
            out.append(fact)
            budget -= len(fact)
    return out


def _tokens(text):
    """The words of a text, a short one in its own letters: "Go" and "R" are skills, "go" is none."""
    words = re.findall(r"[^\W\d_][\w+#]*", text)
    return {w if len(w) <= 3 else jsenv.plain(w) for w in words}


def _skill_names(data, facts):
    """The words of the skill lists that are names: written with a capital there, and mostly so in the facts."""
    held = data.get("skills") if isinstance(data.get("skills"), dict) else {}
    jobs = [job.get("technologies") for job in data.get("experience") or [] if isinstance(job, dict)]
    said = [text.partition(": ")[0] for _, text in _texts([held.get("levels"), held.get("not_known"), jobs], "")]
    said.append(str(held.get("kept_off") or ""))
    written = collections.Counter(w for text in [*facts, *said] for w in re.findall(r"[^\W\d_][\w+#]*", text))
    names = [w for w in re.findall(r"[^\W\d_][\w+#]*", " ".join(said)) if w != w.lower()]
    return _tokens(" ".join(w for w in names if written[w] > written[w.lower()]))


# --- one value ---


def answers_given(data):
    """{key: answer} of the answers the person gave for forms: no pending one, no empty one."""
    out = {}
    for key, held in settled(data.get("form_answers") or {}).items():
        answer = held.get("answer") if isinstance(held, dict) else held
        if answer not in ("", None):
            out[key] = answer
    return out


def _place(data, key):
    """(what holds the key's last name, that name). A list's item is found by its id; "" for a key that is wrong."""
    names = key.split(".")
    if names[0] in OF_PROFILE:
        sys.exit(f"{key}: the person's own facts are in their profile: profilelib.py get|set {key}")
    here = data
    for name in names[:-1]:
        here = _step(here, name)
    if not isinstance(here, (dict, list)) or not all(names):
        sys.exit(f"no such key: {key}")
    return here, names[-1]


def _step(value, name):
    if isinstance(value, list):
        return next((v for v in value if isinstance(v, dict) and v.get("id") == name), None)
    return value.get(name) if isinstance(value, dict) else None


def get(env, key):
    found = _step(*_place(record(env), key))
    if found is None:
        sys.exit(f"no such key: {key}")
    print(json.dumps(found, ensure_ascii=False, indent=1))


def answers(env, key):
    given = answers_given(record(env))
    if key and key not in given:
        sys.exit("not in the records")
    print(given[key] if key else "\n".join(lines("form_answers", given)) or "no answer yet")


def _parsed(text):
    try:
        return json.loads(text)
    except ValueError:
        return text  # a bare word or sentence is that text


def _same(one, two):
    return json.dumps(one, sort_keys=True) == json.dumps(two, sort_keys=True)


def set_value(env, key, text, old):
    """A value that is there gets a new one. An answer kept with its date keeps its other keys."""
    with edit(env) as data:
        holder, name = _place(data, key)
        held = _step(holder, name)
        if held is None or isinstance(holder, list):
            sys.exit(f"no such value: {key}: career.py add makes a new one")
        answer = held["answer"] if key.startswith("form_answers.") and _is_dated(held) else held
        if old is not None and not (_same(_parsed(old), held) or _same(_parsed(old), answer)):
            print(f"refused: {key} holds another value: {json.dumps(held, ensure_ascii=False)}", file=sys.stderr)
            sys.exit(3)
        value = _parsed(text)
        if answer is not held and not isinstance(value, (dict, list)):
            kept = {k: v for k, v in held.items() if k not in ("status", "typed", "source", "words")}
            value = {**kept, "answer": value, "date": datetime.date.today().isoformat()}
        holder[name] = value
    if _same(held, value):
        print(f"unchanged {key}")
        return
    _kept(env, key, held)
    print(f"ok {key}")


def _is_dated(held):
    return isinstance(held, dict) and "answer" in held


def _kept(env, key, held):
    row = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "key": key, "old": held}
    file = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), "career-history.jsonl")
    with open(file, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def add(env, key, text):
    """A key nobody wrote yet, or one item more of a list."""
    with edit(env) as data:
        holder, name = _place(data, key)
        held, value = _step(holder, name), _parsed(text)
        if isinstance(held, list):
            taken = {v.get("id") for v in held if isinstance(v, dict)} - {None}
            if isinstance(value, dict) and value.get("id") in taken:
                sys.exit(f"{key} holds an item {value['id']} already: career.py set changes it")
            held += [] if value in held else [value]
        elif isinstance(holder, list):
            sys.exit(f"{key} would be an item of a list: career.py add {key.rpartition('.')[0]} '{{\"id\": ...}}'")
        elif held is not None:
            sys.exit(f"{key} is there already: career.py set changes it")
        else:
            holder[name] = value
    print(f"ok {key}")


# --- a fact with no key of its own ---

LEARNING_MAX = 200
NOT_A_FACT = re.compile(
    r"\b(I'm|I've|I'd|I'll|[Mm]y|[Mm]yself|[Ww]e|[Oo]ur)\b|(?<![/\w])I\b(?!/|-\w)|[\"“][^\"”]+[\"”]"
)


def not_a_fact(text):
    """Why a text is no fact to keep, "" when it is one."""
    if not text:
        return "an empty fact"
    if len(text) > LEARNING_MAX:
        return f"over {LEARNING_MAX} characters"
    if NOT_A_FACT.search(text):
        return "it is told in the first person or quotes: write it as a fact"
    if "[private]" in no_pay(text):
        return "pay is no fact of a career: it goes into preferences.pay"
    return ""


def learn(env, fact, source):
    """One more line of what was learned. It reaches a letter through about, when a gap names its skill."""
    fact = " ".join(fact.split())
    why = not_a_fact(fact)
    if why:
        sys.exit(f"refused: {why}: nothing written")
    with edit(env) as data:
        held = data.setdefault("learnings", [])
        known = any(jsenv.plain(x.get("fact", "")) == jsenv.plain(fact) for x in held if isinstance(x, dict))
        if not known:
            held.append({"date": datetime.date.today().isoformat(), "source": source.strip()[:60], "fact": fact})
    print("unchanged learnings" if known else "ok learnings")


# --- pay ---


def pay(env, place, figure):
    table = places.pay_table(env)
    held = next((name for name in table if jsenv.plain(name) == jsenv.plain(place)), place)
    if figure is not None:
        table[held] = figure
        store.write_file(env.path("PAY_TABLE"), store.to_text(table))
    print(table.get(held) or f"no figure for {place}: work it out from preferences.pay, then --set it")


# --- the commands: each gets (env, the arguments) and returns its exit code, None for 0 ---


def show_part(env, a):
    text, budget = part(env, a.name), PARTS[a.name]["budget"]
    if len(text) > budget:
        print(f"{a.name}: {len(text):,} characters, over its {budget:,}", file=sys.stderr)
    if a.out:
        store.write_file(os.path.abspath(a.out), text)
        print(f"{a.out}: {len(text):,} characters")
    else:
        print(text, end="")


def show_found(env, a):
    found = find(env, a.words)
    print("\n".join(found[:FOUND]) or "the record names none of them")
    if len(found) > FOUND:
        print(f"... {len(found) - FOUND} more: use a narrower word")


def show_stories(env, a):
    if a.check:
        faults = stories.check(env)
        good = f"{len(stories.cards(env))} card(s), {len(stories.references(env))} reference(s): ok"
        print("\n".join(faults) or good)
        return 1 if faults else 0
    if a.topic:
        print("\n\n".join(stories.shown(env, card) for card in stories.matching(env, a.topic.split(","))))
    else:
        print("\n".join(stories.index(env)) or "no story cards yet (templates/story.example.md)")
    return 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", help="the job-search.env to use")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, run):
        sub = commands.add_parser(name)
        sub.set_defaults(run=run)
        # --env reads the same before and after the command
        sub.add_argument("--env", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        return sub

    p = command("part", show_part)
    p.add_argument("name", choices=PARTS)
    p.add_argument("--out")
    command("find", show_found).add_argument("words")
    p = command("stories", show_stories)
    p.add_argument("--topic")
    p.add_argument("--check", action="store_true")
    command("answers", lambda env, a: answers(env, a.key)).add_argument("key", nargs="?")
    command("get", lambda env, a: get(env, a.key)).add_argument("key")
    p = command("set", lambda env, a: set_value(env, a.key, a.value, a.old))
    p.add_argument("key")
    p.add_argument("value")
    p.add_argument("--old")
    p = command("add", lambda env, a: add(env, a.key, a.value))
    p.add_argument("key")
    p.add_argument("value")
    p = command("learn", lambda env, a: learn(env, a.fact, a.source))
    p.add_argument("fact")
    p.add_argument("--source", required=True)
    command("cvs", lambda env, a: print(json.dumps(documents.cvs(env), ensure_ascii=False, indent=1)))
    p = command("pay", lambda env, a: pay(env, a.place, a.set))
    p.add_argument("place")
    p.add_argument("--set", metavar="FIGURE")
    a = parser.parse_args(argv)
    return a.run(jsenv.load(a.env, __file__), a)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # a value is copied into a form as it is printed
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
