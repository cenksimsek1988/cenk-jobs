"""The parts of the master record that career_view.py prints, defined as data and built here.

The defaults are templates/career-parts.json; the person's own career-parts.json narrows them (beside the master
record, or the file CAREER_PARTS names). `career_view.py --help` describes the file, its paths and what a part
leaves out. This module is shared code: career_view.py prints a part, workflow_args.py writes the parts a run's
agents read, check_setup.py reads each part's size.

    import careerlib
    parts = careerlib.load(env)                     the defaults and the person's file, checked (PartsError: its fault)
    view, note = careerlib.build(parts, "fit", careerlib.record(env), profilelib.load(env))
    for name, size, budget in careerlib.sizes(env, parts): ...

A fault of a parts file is one line, "<file>: <fault>", and holds no value of the master record: a file is checked
whole when it is loaded, before any record is read. A drop_key_patterns entry is a regular expression of at most 100
characters, compiled once when the file is loaded and matched against key names only, never against a value.

The master record has two shapes (0.65.0): schema 1 (no meta.schema, or 1) and schema 2 (meta.schema 2,
templates/schemas/career.schema.json). Every difference between them is read here, so no other script names both:
schema_of, answers_given, answer_entries, stored_answer, put_answer, bullets, never_claims. A record at 2 that
still holds a key of schema 1 (a migration step not run yet) is read by that key where the new one is missing.
Any other meta.schema ends the script: "MASTER_RECORD is at schema 3: this plugin reads 1 and 2; update the plugin".
"""
import datetime
import json
import os
import re

import jsenv
import profilelib as pl
import recordlib

DEFAULTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates",
                                         "career-parts.json"))
OWN_NAME = "career-parts.json"
READ_MAX = 90_000  # characters: one Read does not return a longer part whole
PATTERN_MAX = 100  # characters of one drop_key_patterns entry: a key's name needs no longer expression
# The only keys of the profile's person a part may show: agents read a part and write prepared answers and letters,
# so a value here would be copied. Address, birth date and any key added later stay out.
PERSON_SHOWN = ("name", "pronouns", "email", "phone", "location", "languages", "links", "nationality",
                "work_authorisation")
RECORD_EXTRA = ("form_answers", "never_claim")  # computed from the master record
PROFILE_EXTRA = ("employment", "form_facts")  # read from the profile
PROFILE_KEYS = ("person", "private", "contacts")  # the profile's own: never a path of a part (as get and answer)
# These three print the record as stored while the person has no file of their own: their output before 0.61.0.
OLD_PARTS = ("screen", "fit", "facts")
# career_view.py's own words: no part's name
COMMANDS = ("sizes", "get", "answer", "set", "cvs", "pay", "scope", "check", "evidence", "migrate", "learn")
TOP = ("version", "drop_keys", "drop_key_patterns", "parts")
SET_2 = "schema 2"  # a parts file's set of parts for a record at schema 2, shaped as "parts"
SCHEMAS = (1, 2)  # the shapes of the master record this plugin reads
GONE_2 = {"typed", "question", "history"}  # the person's wording and old values: no part at schema 2 prints them
LONG = 80  # characters: a longer answer at schema 2 is kept in "long", not "value"
KEYS_FILE = os.path.normpath(os.path.join(os.path.dirname(DEFAULTS), "answer-keys.json"))
KEYS_OWN = "answer-keys.json"  # the person's own answer keys, beside the master record
FIELDS = ("budget", "paths", "person", "extra")
NAME = re.compile(r"[a-z][a-z0-9_-]*$")
KEY = re.compile(r"[^.\[\]{}=,]+")
SELECT = re.compile(r"\[(?:([^.\[\]{}=,]+)=([^\[\]]*))?\]")
NEVER = re.compile(r"never|not_known")  # a top-level list of things never to claim, whatever the record calls it
MISSING = object()


class PartsError(Exception):
    """A parts file that cannot be used: "<file>: <fault>", one line, no value of the record."""


class Whole:
    """A value of the record as stored."""

    def __init__(self, value):
        self.value = value


class Items(dict):
    """The chosen items of a list, by their place in it."""


def parse(path):
    """A path as (steps, fields): dotted keys, [] for every item, [key=value] for the items whose field is that
    value, and a last {a,b} for the fields kept. ValueError says what is wrong, by its place in the path.
    Example: "experience[].achievements[]{id,text}" -> ([("key", "experience"), ("all",), ("key", "achievements"),
    ("all",)], ("id", "text"))."""
    text, fields = path.strip(), None
    if text.endswith("}") and "{" in text:
        text, inner = text[:-1].rsplit("{", 1)
        fields = tuple(name.strip() for name in inner.split(","))
        if not all(fields):
            raise ValueError("an empty name between { and }")
    steps, at = [], 0
    while True:
        key = KEY.match(text, at)
        if not key or not key.group().strip():
            raise ValueError(f"a key is expected at character {at + 1}")
        steps.append(("key", key.group().strip()))
        at = key.end()
        while at < len(text) and text[at] == "[":
            chosen = SELECT.match(text, at)
            if not chosen:
                raise ValueError(f"[] or [key=value] is expected at character {at + 1}")
            steps.append(("where", chosen.group(1).strip(), chosen.group(2).strip()) if chosen.group(1)
                         else ("all",))
            at = chosen.end()
        if at == len(text):
            return steps, fields
        if text[at] != ".":
            raise ValueError(f"a dot is expected at character {at + 1}")
        at += 1


def as_text(value):
    """A stored value as [key=value] writes it: a text as it is, anything else as JSON (true, 3, null)."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def choose(out, value, steps, fields):
    """What a part holds of `value` so far (`out`: None, a Whole, a dict by key or Items by place), with what the
    steps and fields name inside it added. Two paths into one list or object add up."""
    if isinstance(out, Whole):
        return out
    if not steps:
        if fields is None or not isinstance(value, (dict, list)):
            return Whole(value)  # a plain value has no fields: it stays as it is
        if isinstance(value, list):  # the fields of each item
            out = out if isinstance(out, Items) else Items()
            for at, item in enumerate(value):
                put(out, at, choose(out.get(at), item, steps, fields))
            return out
        out = {} if out is None else out
        out.update({name: Whole(inner) for name, inner in value.items() if name in fields})
        return out
    step, rest = steps[0], steps[1:]
    if step[0] == "key":
        if isinstance(out, Items):
            return out  # a list has no keys
        out = {} if out is None else out
        inside = value.get(step[1], MISSING) if isinstance(value, dict) else MISSING
        if rest and rest[0][0] == "key":
            # A key with a key under it is in the part even when the record has none: an empty object, as the
            # parts printed it before 0.61.0 (example: "preferences": {} for preferences.pay).
            out[step[1]] = choose(out.get(step[1]), {} if inside is MISSING else inside, rest, fields)
        elif inside is not MISSING:
            out[step[1]] = choose(out.get(step[1]), inside, rest, fields)
        return out
    if isinstance(value, list):
        out, items = (out if isinstance(out, Items) else Items()), enumerate(value)
    elif isinstance(value, dict):  # an object's values are its items, each under its key
        out, items = ({} if out is None else out), value.items()
    else:
        return out
    for at, item in items:
        if step[0] == "all" or (isinstance(item, dict) and step[1] in item and as_text(item[step[1]]) == step[2]):
            put(out, at, choose(out.get(at), item, rest, fields))
    return out


def put(out, at, picked):
    """An item that holds nothing of what the path names is left out, never an empty object in its place."""
    if isinstance(picked, Whole) or picked:
        out[at] = picked


def made(out):
    """The chosen values as JSON data: a list keeps its items' order, an object the order its paths named."""
    if isinstance(out, Whole):
        return out.value
    if isinstance(out, Items):
        return [made(out[at]) for at in sorted(out)]
    return {name: made(inner) for name, inner in out.items()}


def settled(value):
    """`value` without any item whose status is pending, at any depth."""
    def pending(item):
        return isinstance(item, dict) and item.get("status") == "pending"
    if isinstance(value, dict):
        return {key: settled(inner) for key, inner in value.items() if not pending(inner)}
    if isinstance(value, list):
        return [settled(inner) for inner in value if not pending(inner)]
    return value


def short_answers(answers):
    """Each form answer as its answer and date only; a plain answer (a text) as it is."""
    if not isinstance(answers, dict):
        return answers
    return {key: ({field: entry[field] for field in ("answer", "date") if field in entry}
                  if isinstance(entry, dict) and "answer" in entry else entry) for key, entry in answers.items()}


def answers_given(data):
    """{key: answer} of the master record's form answers, as the form part shows them and track.py sync compares a
    prepared answer with: no pending answer, no key that starts with "_", no empty answer; an answer stored as
    {answer, date, ...} is its answer. Example: {"notice_period": {"answer": "1 month", "date": "2026-11-05"}} ->
    {"notice_period": "1 month"}. At schema 2 the same, from answers.<key> (answer_text), over any form_answers."""
    if isinstance(data, dict) and schema_of(data) == 2:
        return {key: entry["answer"] for key, entry in answer_entries(data).items()}
    answers = settled(data.get("form_answers")) if isinstance(data, dict) else None
    if not isinstance(answers, dict):
        return {}
    given = {key: entry.get("answer") if isinstance(entry, dict) and "answer" in entry else entry
             for key, entry in answers.items() if not key.startswith("_")}
    return {key: answer for key, answer in given.items() if answer not in ("", None)}


def schema_of(data):
    """1 or 2: the master record's shape (no meta.schema is 1). Any other ends the script in one line, exit 1. A
    meta.schema that is no number is named by its kind, never by its text."""
    meta = data.get("meta") if isinstance(data, dict) else None
    schema = meta.get("schema", 1) if isinstance(meta, dict) else 1
    if isinstance(schema, bool) or not isinstance(schema, (int, float)):
        kind = {str: "a text", list: "a list", dict: "an object", bool: "true or false"}.get(type(schema), "null")
        raise SystemExit(f"MASTER_RECORD's meta.schema is {kind}, not 1 or 2: this plugin reads 1 and 2; update "
                         "the plugin")
    if schema not in SCHEMAS:
        raise SystemExit(f"MASTER_RECORD is at schema {as_text(schema)[:20]}: this plugin reads 1 and 2; update the "
                         "plugin")
    return int(schema)


def refuse_shape(what):
    """A record at schema 2 that cannot be read: one line, its place only, never a value."""
    raise SystemExit(f"MASTER_RECORD {what}: not the shape of schema 2 (templates/schemas/career.schema.json)")


PLURAL = ("day", "week", "month", "year", "hour")  # the units a number other than 1 reads in the plural


def answer_text(key, entry):
    """The text of one answer at schema 2, {value, unit, long, as_of, source}: value with its unit when value is
    there, else long; "" for none. Examples: {"value": 1, "unit": "month"} -> "1 month"; 2 -> "2 months"; 1.0 ->
    "1 month"; {"value": 75000, "unit": "EUR"} -> "75000 EUR"; {"value": true} -> "yes"."""
    if not isinstance(entry, dict):
        refuse_shape(f"answers.{key}")
    value, unit, long = entry.get("value"), entry.get("unit"), entry.get("long")
    if value is not None and not isinstance(value, (str, int, float)) or unit is not None and \
            not isinstance(unit, str) or long is not None and not isinstance(long, str):
        refuse_shape(f"answers.{key}")
    if value is None or value == "":
        return (long or "").strip()
    if isinstance(value, bool):
        text = "yes" if value else "no"
    elif isinstance(value, float) and value.is_integer():
        text = str(int(value))
    else:
        text = as_text(value)
    if unit:
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        text += " " + unit + ("s" if number and value != 1 and unit in PLURAL else "")
    return text


def answer_entries(data):
    """{key: {answer, date[, long]}} of the given answers: at schema 2 answers.<key> (date: as_of; long when the
    record holds value and long), over form_answers' entries for a key answers does not hold yet; at schema 1 the
    form answers as answers_given reads them. No pending answer, no empty one, no key that starts with "_"."""
    out = {}
    old = settled(data.get("form_answers")) if isinstance(data, dict) else None
    for key, entry in (old.items() if isinstance(old, dict) else ()):
        answer = entry.get("answer") if isinstance(entry, dict) and "answer" in entry else entry
        if key.startswith("_") or answer in ("", None):
            continue
        out[key] = {"answer": answer, **({"date": entry["date"]} if isinstance(entry, dict) and "date" in entry
                                         else {})}
    if schema_of(data) != 2:
        return out
    new = data.get("answers")
    if new is not None and not isinstance(new, dict):
        refuse_shape("answers")
    for key, entry in (new or {}).items():
        if key.startswith("_"):
            continue
        text = answer_text(key, entry)
        if entry.get("status") == "pending" or not text:
            out.pop(key, None)
            continue
        out[key] = {"answer": text, **({"date": entry["as_of"]} if entry.get("as_of") else {}),
                    **({"long": entry["long"]} if entry.get("long") and entry.get("value") not in (None, "")
                       else {})}
    return out


def bullets(data):
    """[(experience item, its bullets)]: schema 2's experience[].bullets[], or achievements[] where an item has no
    bullets, or an empty list of them and achievements (schema 1, or a record at 2 not migrated yet)."""
    out, experience = [], data.get("experience")
    for item in experience if isinstance(experience, list) else []:
        if isinstance(item, dict):
            items = item.get("bullets")
            if not (isinstance(items, list) and items) and isinstance(item.get("achievements"), list):
                items = item["achievements"]
            out.append((item, [b for b in items if isinstance(b, dict)] if isinstance(items, list) else []))
    return out


def never_claims(data):
    """{name: list} of the things never to claim: every top-level key whose name holds "never" or "not_known", as
    stored (schema 1, and a record at 2 not migrated yet); at schema 2 rules.never_claim as "never_claim", after the
    top-level never_claim's items when the record holds both, or as "rules_never_claim" when that one is no list."""
    out = {key: inner for key, inner in data.items() if NEVER.search(key)}
    rules = data.get("rules") if schema_of(data) == 2 else None
    if isinstance(rules, dict) and "never_claim" in rules:
        new, old = rules["never_claim"], out.get("never_claim", MISSING)
        if old is MISSING:
            out["never_claim"] = new
        elif isinstance(old, list):
            out["never_claim"] = old + (new if isinstance(new, list) else [new])
        else:
            out["rules_never_claim"] = new
    return out


def answer_keys(env):
    """{key: {type, unit, aliases}}: templates/answer-keys.json, then the person's answer-keys.json beside the
    master record (their own keys, added by questions.py add fact --new-key)."""
    keys = {}
    for path in (KEYS_FILE, os.path.join(os.path.dirname(env.path("MASTER_RECORD")), KEYS_OWN)):
        if not os.path.isfile(path):
            continue
        data = read(path)
        given = data.get("keys") if isinstance(data, dict) else None
        if not isinstance(given, dict):
            raise PartsError(f"{path}: no \"keys\" object")
        keys.update({k: v for k, v in given.items() if not k.startswith("_") and isinstance(v, dict)})
    return keys


def alias_of(keys, key):
    """The key whose alias `key` is, or None."""
    return next((name for name, spec in keys.items() if key in (spec.get("aliases") or [])), None)


def stored_answer(data, key):
    """(held, text, entry) of one form answer as stored, pending or not: at schema 2 answers.<key>, else (and at 2
    for a key answers does not hold yet) form_answers.<key>. held is False when neither holds the key."""
    new = data.get("answers") if schema_of(data) == 2 else None
    if new is not None and not isinstance(new, dict):
        refuse_shape("answers")
    if isinstance(new, dict) and key in new:
        return True, answer_text(key, new[key]), new[key]
    old = data.get("form_answers")
    if isinstance(old, dict) and key in old:
        entry = old[key]
        text = entry.get("answer", "") if isinstance(entry, dict) else entry
        return True, text if isinstance(text, str) else as_text(text), entry
    return False, "", None


def put_answer(data, key, value, source=None):
    """Write one answer into a record at schema 2 as answers.<key>, settled: value, or long for a text over 80
    characters, with today as as_of; the entry's other keys stay as stored. A text replaces the old value, unit and
    long; a number keeps the unit (1 month set to 2 reads 2 months). Returns the entry it replaced
    (form_answers.<key> when answers held none), or None."""
    held, _, before = stored_answer(data, key)
    store = data.setdefault("answers", {})
    if not isinstance(store, dict):
        refuse_shape("answers")
    number = isinstance(value, (int, float)) and not isinstance(value, bool)
    gone = ("value", "long", "status") if number else ("value", "unit", "long", "status")
    entry = {k: v for k, v in store[key].items() if k not in gone} if isinstance(store.get(key), dict) else {}
    text = value if isinstance(value, str) else None
    store[key] = {**({"long": value} if text is not None and len(text) > LONG else {"value": value}), **entry,
                  "as_of": datetime.date.today().isoformat(), **({"source": source} if source else {})}
    return before if held else None


# What check counts: a first-person word, a pair of quote marks (straight or curly), a fact kept as one line.
# A lone "I" in a term or a numeral is no pronoun: I/O, O/I, I-95, Phase I, Tier I, World War I.
ROMAN_I = "".join(f"(?<!{w} )" for w in ("Phase", "Level", "Tier", "Stage", "Type", "Class", "Part", "Grade",
                                         "Series", "War", "Chapter", "Section", "Book", "Volume", "Act"))
FIRST_PERSON = re.compile(r"\b(?:I'm|I've|I'd|I'll|[Mm]e|[Mm]y|[Mm]ine|[Mm]yself|[Ww]e|[Oo]ur|[Oo]urs|us)\b|"
                          r"(?<!/)" + ROMAN_I + r"\bI\b(?!/|-\w)")
QUOTES = re.compile('"[^"]+"|' + chr(0x201c) + "[^" + chr(0x201d) + "]+" + chr(0x201d))
FACT_LINE = re.compile(r"^([\w.]+): (.+) \((\d{4}-\d{2}-\d{2})\)$")


def counts(data, keys):
    """check's counts on either schema, numbers only: (values over 80 characters, values with a first-person word
    or a pair of quote marks, facts kept as one string, answer keys outside the vocabulary `keys`, experience items
    and bullets with no id). A key that starts with "_" (the plugin's notes) and an answer's long are not counted;
    the regular expressions meet the texts only to count them."""
    long_values, first, lines = 0, 0, 0

    def walk(value, under):
        nonlocal long_values, first, lines
        if isinstance(value, dict):
            for key, inner in value.items():
                if not key.startswith("_") and not (key == "long" and under[:1] == ["answers"]):
                    walk(inner, under + [key])
        elif isinstance(value, list):
            for inner in value:
                walk(inner, under)
        elif isinstance(value, str):
            long_values += len(value) > LONG
            first += bool(FIRST_PERSON.search(value) or QUOTES.search(value))
            lines += bool(FACT_LINE.match(value)) or under == ["facts"]
    walk({k: v for k, v in data.items() if k != "meta"}, [])
    names = set(keys) if isinstance(keys, dict) else set(keys or ())
    answer_keys_held = set()
    for holder in (data.get("form_answers"), data.get("answers") if schema_of(data) == 2 else None):
        if isinstance(holder, dict):
            answer_keys_held |= {key for key in holder if not key.startswith("_")}
    no_id = sum(1 for item, items in bullets(data) for x in [item] + items if not x.get("id"))
    return long_values, first, lines, len(answer_keys_held - names), no_id


def evidence(data, words, limit):
    """[{id, text}] of the bullets whose skills or domain tags are named in `words` (a job's must-haves and gaps,
    as one text, compared by jsenv.plain), most matches first, then in the record's order; at most `limit`."""
    def named(tag):
        tag = re.sub(r"[_-]+", " ", jsenv.plain(str(tag).strip()))
        return bool(tag) and re.search(r"(?<![a-z0-9])" + re.escape(tag) + r"(?![a-z0-9])", words) is not None
    # The tags' form: "event-driven" in a must-have meets the tag event_driven.
    words = re.sub(r"[_-]+", " ", jsenv.plain(words))
    found = []
    for _, items in bullets(data):
        for b in items:
            tags = [t for field in ("skills", "domain") for t in (b.get(field) or [])
                    if isinstance(b.get(field), list)]
            hits = sum(1 for t in set(map(str, tags)) if named(t))
            if hits and b.get("text"):
                found.append((-hits, len(found), {"id": b.get("id", ""), "text": b["text"]}))
    return [item for _, _, item in sorted(found, key=lambda x: x[:2])][:limit]


def without(value, names, patterns):
    """`value` without the keys dropped by name or by pattern, at any depth. A pattern meets key names only."""
    if isinstance(value, dict):
        return {key: without(inner, names, patterns) for key, inner in value.items()
                if key not in names and not any(p.search(key) for p in patterns)}
    if isinstance(value, list):
        return [without(inner, names, patterns) for inner in value]
    return value


def read(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except OSError as problem:
        raise PartsError(f"{path}: cannot be read ({problem.strerror or type(problem).__name__})") from None
    except ValueError as problem:
        raise PartsError(f"{path}: not valid JSON ({problem})") from None


def checked(path, data, defaults=None):
    """A parts file's content, checked whole: {"drop_keys", "patterns", "parts"}. `defaults`: the default parts when
    this is the person's file (load's): a part of theirs keeps each field it does not give, and shows no more of
    the profile than the default part of its name (a part with a new name: no more than the facts part). The
    "schema 2" set is checked the same way against the default "schema 2" set; "parts2" holds it."""
    def fault(why):
        raise PartsError(f"{path}: {why}")

    def strings(value, what):
        if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
            fault(f"{what} is not a list of texts")
        return [x.strip() for x in value]

    if not isinstance(data, dict):
        fault("not a JSON object")
    # "schema 2" is the set of parts for a record at schema 2: allowed, and left out of the list of known keys,
    # which the faults of schema 1 name as they did before 0.65.0.
    unknown = [key for key in data if key not in TOP + (SET_2,) and not key.startswith("_")]
    if unknown:
        fault(f"unknown key {', '.join(unknown)} (known: {', '.join(TOP)})")
    if data.get("version", 1) != 1 or isinstance(data.get("version"), bool):
        fault("its version is not 1, the one this plugin reads")
    patterns = []
    for text in strings(data.get("drop_key_patterns", []), "drop_key_patterns"):
        if len(text) > PATTERN_MAX:
            fault(f"drop_key_patterns: a pattern over {PATTERN_MAX} characters")
        try:
            patterns.append(re.compile(text))
        except re.error as problem:
            fault(f"drop_key_patterns: {text!r} is no regular expression ({problem})")
    if not isinstance(data.get("parts", {}), dict):
        fault("parts is not an object")
    if not isinstance(data.get(SET_2, {}), dict):
        fault(f"{SET_2} is not an object")
    defaults = defaults or {}
    return {"drop_keys": set(strings(data.get("drop_keys", []), "drop_keys")), "patterns": patterns,
            "parts": part_set(fault, strings, data.get("parts", {}), defaults.get("parts")),
            "parts2": part_set(fault, strings, data.get(SET_2, {}), defaults.get("parts2"), f"{SET_2} ")}


def part_set(fault, strings, given_parts, defaults=None, label=""):
    """{name: part} of one set of a parts file (parts, or "schema 2"), each checked; see checked."""
    parts = {}
    for name, given in given_parts.items():
        if name.startswith("_"):
            continue
        if not NAME.match(name) or name in COMMANDS:
            fault(f"{label}part {name!r}: a part's name is small letters, digits, - and _, and no command of "
                  "career_view.py")
        if not isinstance(given, dict):
            fault(f"{label}part {name}: not an object")
        unknown = [key for key in given if key not in FIELDS and not key.startswith("_")]
        if unknown:
            fault(f"{label}part {name}: unknown key {', '.join(unknown)} (known: {', '.join(FIELDS)})")
        base = (defaults or {}).get(name)
        part = dict(base or {"budget": None, "paths": [], "person": [], "extra": []})
        if "budget" in given:
            budget = given["budget"]
            if budget is not None and (isinstance(budget, bool) or not isinstance(budget, int) or budget <= 0):
                fault(f"{label}part {name}: budget is not a number of characters above 0 (or null for none)")
            part["budget"] = budget
        for field in ("paths", "person", "extra"):
            if field in given:
                part[field] = strings(given[field], f"{label}part {name}: {field}")
        part["parsed"] = []
        for text in part["paths"]:
            try:
                steps, fields = parse(text)
            except ValueError as problem:
                fault(f"{label}part {name}: path {text!r} cannot be read: {problem}")
            if steps[0][1] in PROFILE_KEYS:
                fault(f"{label}part {name}: path {text!r}: {steps[0][1]} is the profile's, never a path of a part")
            part["parsed"].append((steps, fields))
        may_show = base["person"] if base else PERSON_SHOWN
        more = [key for key in part["person"] if key not in may_show]
        if more:
            fault(f"{label}part {name}: person may hold only {', '.join(may_show) or 'nothing'}: not {', '.join(more)}")
        may_add = RECORD_EXTRA + tuple(x for x in PROFILE_EXTRA if not base or x in base["extra"])
        more = [key for key in part["extra"] if key not in may_add]
        if more:
            fault(f"{label}part {name}: extra may hold only {', '.join(may_add)}: not {', '.join(more)}")
        parts[name] = part
    return parts


def own_file(env):
    """The person's own parts file, or None: the file CAREER_PARTS names (a fault when there is none there), else
    career-parts.json beside the master record when it exists."""
    if env.get("CAREER_PARTS"):
        path = env.path("CAREER_PARTS")
        if not os.path.isfile(path):
            raise PartsError(f"{path}: no such file (CAREER_PARTS in job-search.env)")
        return path
    path = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), OWN_NAME)
    return path if os.path.isfile(path) else None


def defaults():
    """The plugin's default parts (templates/career-parts.json), checked."""
    return checked(DEFAULTS, read(DEFAULTS))


def load(env):
    """The parts as they apply: {"file": the person's file or None, "drop_keys", "patterns", "parts": {name:
    {"budget", "paths", "person", "extra", "parsed"}}, "parts2": the same for a record at schema 2}. PartsError:
    the file and its fault. "no_set2": the person's file holds no "schema 2" set, so at schema 2 each part it gives
    under parts applies as it is (a part they narrowed never shows more there); a part it does not name comes from
    the default "schema 2" set."""
    parts = defaults()
    parts["file"], parts["no_set2"] = own_file(env), False
    if parts["file"]:
        data = read(parts["file"])
        own = checked(parts["file"], data, parts)
        parts["drop_keys"] |= own["drop_keys"]
        parts["patterns"] += own["patterns"]
        parts["parts"].update(own["parts"])
        if isinstance(data, dict) and SET_2 in data:
            parts["parts2"].update(own["parts2"])
        else:
            parts["no_set2"] = True
            parts["parts2"].update({name: parts["parts"][name] for name in own["parts"]})
    return parts


def part_set_of(parts, data):
    """The set of parts that applies to the record `data`: "parts" at schema 1, the "schema 2" set at 2."""
    return parts["parts2"] if schema_of(data) == 2 else parts["parts"]


def record(env):
    """The master record; a file that is not one ends the script with its path, never a traceback."""
    path = env.path("MASTER_RECORD")
    try:
        data = recordlib.read_json(path)  # a BOM read away; a read during a write waits for it (0.90.0)
    except (OSError, ValueError) as problem:
        raise SystemExit(f"{path}: no readable master record: {type(problem).__name__}") from None
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: no readable master record: not a JSON object")
    schema_of(data)  # a shape this plugin does not read ends here, in one line
    return data


def needs_profile(part):
    """Whether a part shows anything of the profile: screen shows nothing, and reads no profile."""
    return bool(part["person"]) or any(item in PROFILE_EXTRA for item in part["extra"])


def build(parts, name, data, profile=None):
    """(the part `name` of the master record `data`, a note for stderr or ""). `profile`: profilelib.load's; a
    part that shows nothing of the profile (needs_profile) takes none. At schema 2 the part is of the "schema 2"
    set; it prints the answers as form_answers, each {answer, date[, long]}, and never typed, question or history."""
    schema = schema_of(data)
    part = part_set_of(parts, data)[name]
    as_stored = name in OLD_PARTS and not parts["file"] and schema == 1
    if schema == 2:
        entries = answer_entries(data)
        held = "answers" in data or "form_answers" in data
        data = {key: inner for key, inner in without(settled(data), GONE_2, []).items() if key != "answers"}
        if held:
            data["form_answers"] = entries
    elif not as_stored:
        data = settled(data)
        if "form_answers" in data:
            data = dict(data, form_answers=short_answers(data["form_answers"]))
    out = {}
    for steps, fields in part["parsed"]:
        out = choose(out, data, steps, fields)
    view = {"_about": f"The {name} part of the master record. Facts only.", **made(out)}
    for item in part["extra"]:
        if item == "form_answers" and isinstance(data.get("form_answers"), dict):
            view["form_answers"] = ({key: entry["answer"] for key, entry in data["form_answers"].items()}
                                    if schema == 2 else answers_given(data))
        elif item == "never_claim":
            view.update(never_claims(data) if schema == 1 else
                        {key: without(inner, GONE_2, []) for key, inner in never_claims(data).items()})
    note = ""
    if not needs_profile(part):
        pass
    elif profile["exists"] and not profile["error"]:
        own = profile["data"]
        if part["person"]:
            person = own.get("person") if isinstance(own.get("person"), dict) else {}
            view["person"] = {key: inner for key, inner in person.items() if key in part["person"]}
        for item in part["extra"]:
            if item == "employment" and own.get("employment"):
                view["employment"] = own["employment"] if as_stored else settled(own["employment"])
            elif item == "form_facts":
                view["form_facts"] = pl.form_facts(profile)
    elif any(item in PROFILE_EXTRA for item in part["extra"]):
        # A part with only person keys (fit) says nothing, as before 0.61.0.
        note = (f"No readable profile: the {name} view has no person facts. "
                + (pl.missing_message(profile) if not profile["exists"] else f"{profile['path']}: {profile['error']}"))
    if parts["drop_keys"] or parts["patterns"]:
        about = view.pop("_about")
        view = {"_about": about, **without(view, parts["drop_keys"], parts["patterns"])}
    return view, note


def text_of(view):
    """A part as it is printed and written: JSON with a line for each value (a reading tool cuts a long line), what
    the person is (languages, citizenship, permits) first."""
    first = {key: view[key] for key in ("_about", "person") if key in view}
    return json.dumps({**first, **view}, ensure_ascii=False, indent=1)


def sizes(env, parts=None, data=None, profile=None):
    """[(name, characters, budget or None)] for every part, in the files' order. Numbers only."""
    parts = parts or load(env)
    data = record(env) if data is None else data
    if profile is None and any(needs_profile(part) for part in part_set_of(parts, data).values()):
        profile = pl.load(env)
    return [(name, len(text_of(build(parts, name, data, profile)[0])), part["budget"])
            for name, part in part_set_of(parts, data).items()]


def size_line(name, size, budget):
    """A part's size against its budget, as career_view.py sizes prints it.
    Example: "fit 32,619 characters (budget 10,000): over"; a part with no budget: "facts 2,442 characters"."""
    return f"{name} {size:,} characters" + (f" (budget {budget:,}): {'over' if size > budget else 'ok'}"
                                             if budget else "")


# --- career learnings (0.95.0): a career fact with no key of its own, {date, source, fact} in "learnings" -----------
LEARNINGS = "learnings"
LEARNING_MAX = 200  # characters of one fact: one line a fact, never narrative
LEARNING_KEYS = ("date", "source", "fact")
# A pay figure stays out of the record's learnings (RULES.md, "Honesty and what Claude never does"): a pay word, or
# an amount next to a currency sign or code. Never "net" (.NET) or "pay" (payments).
PAY_WORDS = re.compile(r"(?i)\b(salary|salaries|wage|wages|compensation|RAL)\b")
PAY_AMOUNT = re.compile(r"(?i)(?:[$\u20ac\u00a3]\s?\d|\d[\d.,]*\s?k?\s?(?:EUR|USD|GBP|CHF|TRY)\b|"
                        r"\b(?:EUR|USD|GBP|CHF|TRY)\s?\d)")


def learning_fault(fact):
    """Why a career fact cannot be a learning, "" when it can: one line of at most LEARNING_MAX characters, no first
    person, no quote marks, no pay. Example: "I led Acme's team" -> "a first-person word: write it as a fact"."""
    if not isinstance(fact, str) or not fact.strip():
        return "an empty fact"
    if "\n" in fact.strip() or "\r" in fact:
        return "one line a fact"
    if len(fact.strip()) > LEARNING_MAX:
        return f"over {LEARNING_MAX} characters ({len(fact.strip())}): one fact a line"
    if FIRST_PERSON.search(fact) or QUOTES.search(fact):
        return "a first-person word or a quote: write it as a fact (example: Led the move to Kafka at Acme, 2021)"
    if PAY_WORDS.search(fact) or PAY_AMOUNT.search(fact):
        return ("a pay figure or word: pay stays out of the master record's learnings; a pay fact is a key "
                "(career_view.py set preferences.pay.target ..., or preferences.pay.last_salary ... --new-key the "
                "first time), a pay choice a setting "
                "(pay_on_profiles, current_salary); any other pay decision: a plugin lesson naming it")
    return ""


def same_fact(a, b):
    """Two facts are one when they differ only in case, accents and spaces (jsenv.plain)."""
    return jsenv.plain(" ".join(str(a).split())) == jsenv.plain(" ".join(str(b).split()))


def add_learning(rec, fact, source, today=None):
    """Append {date, source, fact} to rec["learnings"]: "ok", or "unchanged" when the list holds that fact already.
    A "learnings" that is no list is a SystemExit (nothing written)."""
    held = rec.get(LEARNINGS)
    if held is None:
        held = rec[LEARNINGS] = []
    if not isinstance(held, list):
        raise SystemExit(f"{LEARNINGS} in the master record is no list: put it right first, nothing written")
    fact = " ".join(fact.split())
    if any(isinstance(item, dict) and same_fact(item.get("fact", ""), fact) for item in held):
        return "unchanged"
    held.append({"date": today or datetime.date.today().isoformat(), "source": source, "fact": fact})
    return "ok"


def is_learning(item):
    """An item of today's learnings shape, {date, source, fact} (the schema 1-to-2 migration keeps these)."""
    return isinstance(item, dict) and isinstance(item.get("fact"), str) and set(item) <= set(LEARNING_KEYS)
