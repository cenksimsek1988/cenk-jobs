"""career_view.py migrate: the master record from schema 1 to schema 2, the only code that sets meta.schema.

A dry run by default: it writes nothing, anywhere, and prints counts and key names only, never a value of the
record. --apply writes, in this order, each step checked before the next: a byte copy of the record
(<record>.before-migrate-<stamp>.json, read back and compared), the marker career-migrate.pending.json, the archive
files, the lines of career-log.jsonl, the record (recordlib.save, meta.schema 2), then the marker is removed. A run
cut short leaves the marker: the next run whose record still has the marker's digest writes only what is missing
(no second log line, no second archive file), then the record. Every file is in the record's own folder; the
change log recordlib.save appends to (CHANGES_LOG) is the one file outside it.

Steps, always in this order, each doing nothing when nothing of its kind is left:
  answers     form_answers.<key> -> answers.<key>: a text of at most 80 characters is value, a longer one long; date
              -> as_of; every other key of the entry stays (source, status); typed, question and history go to
              the log. A key that starts with "_" is carried over as it is. Left in form_answers, counted: a key
              answers holds already (its answer is read from answers after), an answer that is no text or an
              empty one, a date that is not YYYY-MM-DD, an entry that would read another text at schema 2.
              form_answers is removed once empty.
  log         the top-level keys the migration file names under log (a list: one line an item; else one line),
              and every key at any depth whose name meets a log_key_patterns entry, to career-log.jsonl, one line
              each: {at, migration, path, value}. A pattern never walks into meta, answers, form_answers or facts,
              and one that meets a field name of schema 2 is a fault of the file. decisions: only the items whose
              scope is not employer (case and blanks apart; employers counts too), and only when one item carries
              a scope; else the key stays whole. learnings: only the items not of career_view.py learn's shape
              ({date, source, fact}, 0.95.0), which stay.
  archive     the top-level keys named under archive, each to archive/<key>.json ({archived, migration, key,
              value}); a file of that name is never overwritten: the next is <key>-2.json.
  facts       in the lists named under fact_holders (top-level keys or dotted paths), each fact line
              "<key>: <value> (YYYY-MM-DD)" -> {key, value, as_of} in the top-level facts list; a line under facts
              is converted in place; a fact line anywhere else stays, counted by top-level key.
  bullet-ids  each experience item without an id gets e<n> (its place), each of its achievements or bullets
              without one <item id>-<n>; an id in use is never given twice (then _2, _3); an achievement that is a
              plain text becomes {id, text}.
An empty list named under log is one line too (its value []), so the record can be rebuilt from the three.
Before the first write, the planned record is read by every reader careerlib has for schema 2 (answer_entries,
answers_given, bullets, never_claims, counts, every part): a place one refuses refuses --apply, nothing written.
Each file is synced before the next step. A STALE stop after the marker removes this run's marker. A record, archive
file or log line that no file can take (a lone surrogate) refuses --apply before the backup, nothing written.

The migration file: templates/career-migrate.json, then the person's career-migrate.json beside the record (its
lists added after the template's). Shape: {"version": 1, "log": [], "archive": [], "fact_holders": [],
"log_key_patterns": []}. A file that cannot be used is one line, "<file>: <fault>", exit 1.
"""
import copy
import datetime
import hashlib
import json
import os
import re
import sys

import careerlib
import recordlib

STEPS = ("answers", "log", "archive", "facts", "bullet-ids")
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.normpath(os.path.join(HERE, "..", "templates", "career-migrate.json"))
OWN = "career-migrate.json"
MARKER = "career-migrate.pending.json"
LOG = "career-log.jsonl"
ARCHIVE = "archive"
LISTS = ("log", "archive", "fact_holders", "log_key_patterns")
KEPT = ("meta", "answers", "form_answers", "facts")  # never named under log or archive: the steps own them
GONE = ("typed", "question", "history")  # an answer's fields that go to the log
DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
FILE_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
SHOWN = 8  # key names a report line names at most; the rest as "and <n> more"


class Fault(Exception):
    """One line: what cannot be used or done, never a value of the record."""


DEVICES = re.compile(r"(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$")  # no file of these names on Windows


def schema_names():
    """Every field name of schema 2 (career.schema.json's properties at every level), the names of schema 1 the
    steps read, and the keys the steps own: no log_key_patterns entry may meet one."""
    found = set(KEPT) | {"achievements", "answer", "date"}

    def walk(node):
        if isinstance(node, dict):
            found.update((node.get("properties") or {}).keys())
            for inner in node.values():
                walk(inner)
        elif isinstance(node, list):
            for inner in node:
                walk(inner)
    walk(recordlib.schema("career"))
    return found


def lists_digest(spec):
    """A digest of the migration lists a run used: a resume with other lists stops."""
    return hashlib.sha256(json.dumps([spec[name] for name in LISTS]).encode("utf-8")).hexdigest()


def spec_of(env):
    """The migration lists, the template's then the person's: {"files": [...], "log": [...], ..., "patterns":
    [compiled]}. Fault: "<file>: <fault>", the file as the other lines name it (never an absolute path)."""
    out = {name: [] for name in LISTS}
    out["files"] = []
    fields = schema_names()
    for path in (TEMPLATE, os.path.join(os.path.dirname(env.path("MASTER_RECORD")), OWN)):
        label = "templates/career-migrate.json" if path == TEMPLATE else recordlib.shown(env, path)
        if not os.path.isfile(path):
            if path == TEMPLATE:
                raise Fault(f"{label}: no such file")
            continue
        out["files"].append(label)
        try:
            with open(path, encoding="utf-8-sig") as f:
                data = json.load(f)
        except OSError as problem:
            raise Fault(f"{label}: cannot be read ({problem.strerror or type(problem).__name__})") from None
        except ValueError as problem:
            raise Fault(f"{label}: not valid JSON ({problem})") from None
        if not isinstance(data, dict):
            raise Fault(f"{label}: not a JSON object")
        unknown = [k for k in data if k not in ("version",) + LISTS and not k.startswith("_")]
        if unknown:
            raise Fault(f"{label}: unknown key {', '.join(unknown)} (known: version, {', '.join(LISTS)})")
        if data.get("version") != 1 or isinstance(data.get("version"), bool):
            raise Fault(f"{label}: its version is not 1, the one this plugin reads")
        for name in LISTS:
            given = data.get(name, [])
            if not isinstance(given, list) or not all(isinstance(x, str) and x.strip() for x in given):
                raise Fault(f"{label}: {name} is not a list of texts")
            for text in given:
                text = text.strip()
                if name == "log_key_patterns":
                    if len(text) > careerlib.PATTERN_MAX:
                        raise Fault(f"{label}: log_key_patterns: a pattern over {careerlib.PATTERN_MAX} characters")
                    try:
                        pattern = re.compile(text)
                    except re.error as problem:
                        raise Fault(f"{label}: log_key_patterns: {text!r} is no regular expression ({problem})") \
                            from None
                    met = sorted(field for field in fields if pattern.search(field))
                    if met:
                        raise Fault(f"{label}: log_key_patterns: {text!r} meets {names(met)}, a field the steps "
                                    "own or schema 2 names")
                elif name in ("log", "archive") and text in KEPT:
                    raise Fault(f"{label}: {name}: {text} is moved by its own step, never named")
                elif name == "archive" and (not FILE_NAME.match(text) or ".." in text):
                    raise Fault(f"{label}: archive: {text!r} cannot be a file name (letters, digits, . - _)")
                elif name == "archive" and DEVICES.match(text):
                    raise Fault(f"{label}: archive: {text!r} is a device name on Windows, no file name")
                elif name == "fact_holders" and "" in text.split("."):
                    raise Fault(f"{label}: fact_holders: {text!r} is no dotted path")
                if text not in out[name]:
                    out[name].append(text)
    both = [k for k in out["log"] if k in out["archive"]]
    if both:
        raise Fault(f"{out['files'][-1]}: {', '.join(both)} under both log and archive")
    out["patterns"] = [re.compile(p) for p in out["log_key_patterns"]]
    out["digest"] = lists_digest(out)
    return out


def where(path, key):
    return f"{path}.{key}" if path else key


def put_before(record, anchor, key, value):
    """record with key set to value, placed right before anchor when key is new (the record keeps its order)."""
    if key in record or anchor not in record:
        record[key] = value
        return record
    out = {}
    for name, inner in record.items():
        if name == anchor:
            out[key] = value
        out[name] = inner
    record.clear()
    record.update(out)
    return record


def converted(key, entry):
    """(the entry at schema 2, {field: value} for the log) or None when it is left in form_answers."""
    if isinstance(entry, str):
        text, rest, logged = entry, {}, {}
    elif isinstance(entry, dict) and isinstance(entry.get("answer"), str):
        text = entry["answer"]
        date = entry.get("date")
        if date is not None and not (isinstance(date, str) and DATE.match(date)):
            return None
        if any(name in entry for name in ("value", "long", "as_of", "unit")):
            return None  # a field of schema 2 already in the old entry: no guess which one wins
        logged = {name: entry[name] for name in GONE if name in entry}
        rest = {name: inner for name, inner in entry.items() if name not in GONE + ("answer", "date")}
        if date is not None:
            rest = {"as_of": date, **rest}
    else:
        return None
    if text == "":
        return None  # an empty answer is no answer: left as it is
    new = {**({"long": text} if len(text) > careerlib.LONG else {"value": text}), **rest}
    if careerlib.answer_text(key, new) != text:
        return None  # it would read another text (a long one with spaces around it)
    return new, logged


def step_answers(rec, at, lines):
    n = {"keys": 0, "long": 0, "typed": 0, "question": 0, "history": 0, "held": [], "odd": 0, "notes": 0}
    said = []
    old = rec.get("form_answers")
    if old is None:
        return n, said
    if not isinstance(old, dict):
        return n, ["form_answers is not an object: left"]
    new = rec.get("answers", {})
    if not isinstance(new, dict):
        return n, ["answers is not an object: form_answers left"]
    moved = {}
    for key, entry in list(old.items()):
        if key in new:
            n["held"].append(key)
            continue
        if key.startswith("_"):
            moved[key] = entry
            n["notes"] += 1
            del old[key]
            continue
        made = converted(key, entry)
        if made is None:
            n["odd"] += 1
            continue
        entry2, logged = made
        moved[key] = entry2
        n["keys"] += 1
        n["long"] += "long" in entry2
        for name, value in logged.items():
            n[name] += 1
            lines.append({"at": at, "migration": at, "path": f"form_answers.{key}.{name}", "value": value})
        del old[key]
    if moved:
        put_before(rec, "form_answers", "answers", {**new, **moved})
    if not old:
        del rec["form_answers"]
    return n, said


def walk_patterns(value, path, patterns, at, lines, hits):
    """Every key whose name meets a pattern, at any depth, to the log; the value is not walked into."""
    if isinstance(value, dict):
        for key in list(value):
            if any(p.search(key) for p in patterns):
                inner = value.pop(key)
                lines.append({"at": at, "migration": at, "path": where(path, key), "value": inner})
                hits.append(key)
            else:
                walk_patterns(value[key], where(path, key), patterns, at, lines, hits)
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            walk_patterns(inner, f"{path}[{i + 1}]", patterns, at, lines, hits)


def is_employer(scope):
    """A decision about an employer: scope employer or employers, with case and blanks apart. Example: " Employer"."""
    return isinstance(scope, str) and scope.strip().lower() in ("employer", "employers")


def step_log(rec, spec, at, lines):
    per, said = {}, []
    for name in spec["log"]:
        if name not in rec:
            continue
        value = rec[name]
        if name == "decisions":
            if not isinstance(value, list) or not any(isinstance(d, dict) and "scope" in d for d in value):
                said.append("decisions: no item carries a scope: kept whole")
                continue
            kept = []
            for i, item in enumerate(value):
                if isinstance(item, dict) and is_employer(item.get("scope")):
                    kept.append(item)
                else:
                    lines.append({"at": at, "migration": at, "path": f"decisions[{i + 1}]", "value": item})
                    per[name] = per.get(name, 0) + 1
            if kept:
                rec[name] = kept
            else:
                del rec[name]
            continue
        if name == careerlib.LEARNINGS and isinstance(value, list):
            # 0.95.0: career_view.py learn's items ({date, source, fact}) stay; only the older items are logged.
            kept = [item for item in value if careerlib.is_learning(item)]
            for i, item in enumerate(value):
                if not careerlib.is_learning(item):
                    lines.append({"at": at, "migration": at, "path": f"{name}[{i + 1}]", "value": item})
                    per[name] = per.get(name, 0) + 1
            if kept:
                rec[name] = kept
            else:
                del rec[name]
            continue
        if isinstance(value, list) and value:
            for i, item in enumerate(value):
                lines.append({"at": at, "migration": at, "path": f"{name}[{i + 1}]", "value": item})
            per[name] = len(value)
        else:
            lines.append({"at": at, "migration": at, "path": name, "value": value})
            per[name] = 1
        del rec[name]
    hits = []
    if spec["patterns"]:
        skip = set(spec["log"]) | set(spec["archive"]) | set(KEPT)  # the steps own meta, answers and facts
        for key in [k for k in rec if k not in skip]:
            if any(p.search(key) for p in spec["patterns"]):
                lines.append({"at": at, "migration": at, "path": key, "value": rec.pop(key)})
                hits.append(key)
            else:
                walk_patterns(rec[key], key, spec["patterns"], at, lines, hits)
    return per, hits, said


def step_archive(rec, spec):
    return [(name, rec.pop(name)) for name in spec["archive"] if name in rec]


def holder_of(rec, path):
    holder = rec
    for part in path.split("."):
        if not isinstance(holder, dict) or part not in holder:
            return None
        holder = holder[part]
    return holder


def as_fact(text):
    found = careerlib.FACT_LINE.match(text)
    return {"key": found.group(1), "value": found.group(2), "as_of": found.group(3)} if found else None


def count_lines(value):
    if isinstance(value, str):
        return 1 if careerlib.FACT_LINE.match(value) else 0
    if isinstance(value, dict):
        return sum(count_lines(inner) for inner in value.values())
    if isinstance(value, list):
        return sum(count_lines(inner) for inner in value)
    return 0


def step_facts(rec, spec):
    n = {"moved": 0, "in_place": 0, "not_lines": 0, "elsewhere": {}, "per": {}}
    said = []
    facts = rec.get("facts")
    if facts is not None and not isinstance(facts, list):
        said.append("facts is not a list: no fact line moved")
        facts = None
        can_move = False
    else:
        can_move = True
        if isinstance(facts, list):
            for i, item in enumerate(facts):
                if isinstance(item, str):
                    fact = as_fact(item)
                    if fact:
                        facts[i] = fact
                        n["in_place"] += 1
                    else:
                        n["not_lines"] += 1
    moved = []
    for path in spec["fact_holders"]:
        holder = holder_of(rec, path)
        if holder is None:
            continue
        if not isinstance(holder, list):
            said.append(f"{path} is not a list: left")
            continue
        if not can_move:
            continue
        keep = []
        for item in holder:
            fact = as_fact(item) if isinstance(item, str) else None
            if fact:
                moved.append(fact)
                n["per"][path] = n["per"].get(path, 0) + 1
            else:
                keep.append(item)
        holder[:] = keep
    if moved:
        if facts is None:
            rec["facts"] = facts = []
        facts.extend(moved)
        n["moved"] = len(moved)
    # Elsewhere: the record without meta, facts and the holders (what a holder keeps is no fact line, or the facts
    # list is not one, said above).
    probe = {k: v for k, v in copy.deepcopy(rec).items() if k not in ("meta", "facts")}
    for path in spec["fact_holders"]:
        parts = path.split(".")
        parent = holder_of(probe, ".".join(parts[:-1])) if len(parts) > 1 else probe
        if isinstance(parent, dict) and isinstance(parent.get(parts[-1]), list):
            parent.pop(parts[-1])
    for key, value in probe.items():
        found = count_lines(value)
        if found:
            n["elsewhere"][key] = found
    return n, said


def parts_losing(parts, holders):
    """{holder: [part]}: the parts (careerlib.load's) whose paths at schema 1 show the holder and whose set at
    schema 2 shows no facts, so its fact lines leave them. Example: {"profile.facts": ["fit", "form"]}."""

    def covers(steps, path):
        keys = []
        for one in steps:
            if one[0] != "key":
                break
            keys.append(one[1])
        given = path.split(".")
        n = min(len(keys), len(given))
        return n > 0 and keys[:n] == given[:n]

    out = {}
    for holder in holders:
        gone = [name for name, part in parts["parts"].items()
                if any(covers(steps, holder) for steps, _ in part["parsed"])
                and not any(covers(steps, "facts") for steps, _ in (parts["parts2"].get(name) or {"parsed": []})[
                    "parsed"])]
        if gone:
            out[holder] = gone
    return out


def step_ids(rec):
    n = {"items": 0, "bullets": 0, "texts": 0, "odd": 0}
    experience = rec.get("experience")
    if not isinstance(experience, list):
        return n
    used = set()
    for item in experience:
        if isinstance(item, dict):
            if item.get("id") not in ("", None):
                used.add(str(item["id"]))
            for name in ("achievements", "bullets"):
                for b in item.get(name) if isinstance(item.get(name), list) else []:
                    if isinstance(b, dict) and b.get("id") not in ("", None):
                        used.add(str(b["id"]))

    def free(want):
        name, k = want, 2
        while name in used:
            name, k = f"{want}_{k}", k + 1
        used.add(name)
        return name

    for i, item in enumerate(experience):
        if not isinstance(item, dict):
            n["odd"] += 1
            continue
        if item.get("id") in ("", None):
            new = {"id": free(f"e{i + 1}"), **{k: v for k, v in item.items() if k != "id"}}
            item.clear()
            item.update(new)
            n["items"] += 1
        for name in ("achievements", "bullets"):
            items = item.get(name)
            for j, b in enumerate(items if isinstance(items, list) else []):
                if isinstance(b, str):
                    items[j] = {"id": free(f"{item['id']}-{j + 1}"), "text": b}
                    n["texts"] += 1
                elif isinstance(b, dict) and b.get("id") in ("", None):
                    items[j] = {"id": free(f"{item['id']}-{j + 1}"), **{k: v for k, v in b.items() if k != "id"}}
                    n["bullets"] += 1
                elif not isinstance(b, dict):
                    n["odd"] += 1
    return n


def plan(data, spec, steps, at):
    """(the record after the steps, {step: counts}, the log lines, the archive values [(key, value)]). Pure: the
    record given is not changed."""
    rec = copy.deepcopy(data)
    lines, archives, done = [], [], {}
    if "answers" in steps:
        done["answers"] = step_answers(rec, at, lines)
    if "log" in steps:
        done["log"] = step_log(rec, spec, at, lines)
    if "archive" in steps:
        archives = done["archive"] = step_archive(rec, spec)
    if "facts" in steps:
        done["facts"] = step_facts(rec, spec)
    if "bullet-ids" in steps:
        done["bullet-ids"] = step_ids(rec)
    meta = rec.get("meta", {})
    if not isinstance(meta, dict):
        raise Fault("MASTER_RECORD meta is not an object: no migration")
    migrated = meta.get("migrated", {})
    if not isinstance(migrated, dict):
        raise Fault("MASTER_RECORD meta.migrated is not an object: no migration")
    day = at[:10]
    rec["meta"] = {**{k: v for k, v in meta.items() if k not in ("schema", "migrated")}, "schema": 2,
                   "migrated": {**migrated, **{s: migrated.get(s, day) for s in steps}}}
    if "meta" not in data:  # meta first, as a new record has it
        rec = {"meta": rec.pop("meta"), **rec}
    return rec, done, lines, archives


def names(items):
    items = list(items)
    shown = ", ".join(items[:SHOWN])
    return shown + (f" and {len(items) - SHOWN} more" if len(items) > SHOWN else "")


def sized(pairs):
    """"key 1,234 characters, other 56" for (key, size) pairs, largest first."""
    pairs = sorted(pairs, key=lambda p: -p[1])
    text = ", ".join(f"{k} {s:,}" + (" characters" if i == 0 else "") for i, (k, s) in enumerate(pairs[:SHOWN]))
    return text + (f" and {len(pairs) - SHOWN} more" if len(pairs) > SHOWN else "")


def report(done, past):
    """The steps' lines, counts and key names only. past: --apply's wording."""
    out = []
    to = "moved" if past else "would move"
    if "answers" in done:
        n, said = done["answers"]
        bits = [f"{n['keys']} keys to answers", f"{n['long']} to long",
                f"{n['typed']} with typed words to the log", f"{n['question']} with the question and {n['history']} "
                f"with a history to the log"]
        if n["notes"]:
            bits.append(f"{n['notes']} note keys (_) carried as they are")
        if n["held"]:
            bits.append(f"{len(n['held'])} keys answers holds already, read from answers after: "
                        f"{names(n['held'])}: left in form_answers")
        if n["odd"]:
            bits.append(f"{n['odd']} entries that are no text answer, an empty one, one whose date is not "
                        "YYYY-MM-DD or one that would read otherwise: left")
        out.append(f"answers: {to} " + ", ".join(bits + said))
    if "log" in done:
        per, hits, said = done["log"]
        bits = [f"{sum(per.values())} lines from {len(per)} keys" + (f" ({names(f'{k} {v}' for k, v in per.items())})"
                                                                     if per else "")]
        if hits:
            bits.append(f"{len(hits)} keys by pattern ({names(sorted(set(hits)))})")
        out.append(f"log: {to} " + ", ".join(bits + said) + " to career-log.jsonl")
    if "archive" in done:
        files = done["archive"]
        out.append(f"archive: {to} {len(files)} keys to archive/" + (f" ({names(k for k, _ in files)})" if files
                                                                       else ""))
    if "facts" in done:
        n, said = done["facts"]
        bits = [f"{n['moved']} fact lines into facts" + (f" ({names(f'{k} {v}' for k, v in n['per'].items())})"
                                                         if n["per"] else ""),
                f"{n['in_place']} converted under facts"]
        if n["not_lines"]:
            bits.append(f"{n['not_lines']} texts under facts that are no fact line: left")
        if n["elsewhere"]:
            bits.append("fact lines left elsewhere: " + names(f"{k} {v}" for k, v in n["elsewhere"].items()))
        out.append(f"facts: {to} " + ", ".join(bits + said))
    if "bullet-ids" in done:
        n = done["bullet-ids"]
        bits = [f"ids to {n['items']} items and {n['bullets']} bullets",
                f"{n['texts']} plain achievements made {{id, text}}"]
        if n["odd"]:
            bits.append(f"{n['odd']} items that are no object: left")
        out.append(f"bullet-ids: {'gave' if past else 'would give'} " + ", ".join(bits))
    return out


def text_like(raw, data):
    """data as recordlib.save writes it over the file whose bytes are raw."""
    return recordlib._text(data, recordlib._style(raw))


def sha(text):
    """The digest of a text as recordlib.save writes it (a lone surrogate, which no write can take, passes here)."""
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def stored(path):
    with open(path, "rb") as f:
        return f.read()


def synced(f):
    """A file's bytes on disk before the next step: flushed and synced."""
    f.flush()
    os.fsync(f.fileno())


def write_new(path, text):
    """A file that did not exist, synced; never one that does. A text that cannot be encoded (ValueError) leaves no
    file: it is encoded before the file is made."""
    data = text.encode("utf-8")
    with open(path, "xb") as f:
        f.write(data)
        synced(f)


def free_name(folder, stem, ext):
    path, n = os.path.join(folder, stem + ext), 2
    while os.path.exists(path):
        path, n = os.path.join(folder, f"{stem}-{n}{ext}"), n + 1
    return path


def archived_by(folder, key, migration, shown):
    """The archive file of this key written by this migration, or None. A file of the key's names that cannot be
    read is named on stderr, once: the next file takes a number beside it."""
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        if name == f"{key}.json" or re.fullmatch(re.escape(key) + r"-[0-9]+\.json", name):
            try:
                with open(os.path.join(folder, name), encoding="utf-8-sig") as f:
                    held = json.load(f)
            except (OSError, ValueError) as problem:
                print(f"{shown(os.path.join(folder, name))}: cannot be read ({type(problem).__name__}): kept; "
                      "this migration's file takes the next number", file=sys.stderr)
                continue
            if isinstance(held, dict) and held.get("migration") == migration and held.get("key") == key:
                return os.path.join(folder, name)
    return None


def logged_paths(path, migration):
    """The paths of the lines this migration wrote to the log already; a broken line, or one whose path is no
    text, is skipped."""
    out = set()
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for text in f:
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if isinstance(line, dict) and line.get("migration") == migration and isinstance(line.get("path"), str):
                out.add(line["path"])
    return out


def unreadable(new, parts, keys):
    """The place where a reader of careerlib refuses the planned record at schema 2, or None: answer_entries,
    answers_given, bullets, never_claims, counts and build of every part of the schema-2 set. The place only."""
    profile = {"exists": True, "error": "not read", "path": "", "data": {}}  # no part reads a profile here
    try:
        careerlib.answer_entries(new)
        careerlib.answers_given(new)
        careerlib.bullets(new)
        careerlib.never_claims(new)
        careerlib.counts(new, keys)
        for name in parts["parts2"]:
            careerlib.build(parts, name, new, profile)
    except SystemExit as said:
        found = re.match(r"MASTER_RECORD (.+?): not the shape of schema 2", str(said))
        return found.group(1) if found else "the record"
    except Exception as problem:  # noqa: BLE001 (any fault of a reader: its kind, never a value)
        return f"the record ({type(problem).__name__})"
    return None


def main(env, apply=False, steps_arg=None):
    """career_view.py migrate. Returns the exit code; every line it prints holds counts, key names and paths."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        return run(env, apply, steps_arg)
    except Fault as fault:
        print(str(fault), file=sys.stderr)
        return 1


def read_marker(path, shown, backup_glob):
    """The marker of a run cut short: {migration, digest, after, lists, steps, backup}. One that cannot be read, or
    is no marker, is one line (the error's kind): the person decides."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            marker = json.load(f)
        if not isinstance(marker, dict) or not isinstance(marker.get("migration"), str) \
                or not isinstance(marker.get("steps"), list) or not marker["steps"] \
                or not all(s in STEPS for s in marker["steps"]) \
                or not isinstance(marker.get("backup", ""), str) or not isinstance(marker.get("digest", ""), str):
            raise ValueError("not a marker")
    except (OSError, ValueError) as problem:
        raise Fault(f"{shown(path)}: cannot be read ({type(problem).__name__}): the person decides (the backups: "
                    f"{backup_glob})") from None
    return marker


def run(env, apply, steps_arg):
    if steps_arg is not None:
        asked = [s.strip() for s in steps_arg.split(",") if s.strip()]
        wrong = [s for s in asked if s not in STEPS]
        if wrong or not asked:
            raise Fault(f"--steps: no step {', '.join(wrong) or '(none given)'} (the steps: {', '.join(STEPS)})")
        steps = [s for s in STEPS if s in asked]
    else:
        steps = list(STEPS)
    path = env.path("MASTER_RECORD")
    folder = os.path.dirname(path)
    shown = lambda p: recordlib.shown(env, p)  # noqa: E731
    try:
        raw = stored(path)
        data = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError) as problem:
        raise Fault(f"{shown(path)}: no readable master record: {type(problem).__name__}") from None
    if not isinstance(data, dict):
        raise Fault(f"{shown(path)}: no readable master record: not a JSON object")
    schema = careerlib.schema_of(data)  # another schema ends here, in one line
    spec = spec_of(env)
    try:
        parts, keys = careerlib.load(env), careerlib.answer_keys(env)
    except careerlib.PartsError as fault:
        raise Fault(str(fault)) from None
    base = hashlib.sha256(raw).hexdigest()
    marker_path = os.path.join(folder, MARKER)
    marker = None
    if os.path.exists(marker_path):
        marker = read_marker(marker_path, shown, f"{os.path.basename(path)}.before-migrate-*.json")
        if marker.get("after") == base:
            # The record was written; only the marker was left: the migration is done.
            if apply:
                try:
                    os.remove(marker_path)
                except OSError as problem:
                    raise Fault(f"{shown(marker_path)}: the record is migrated, but the marker cannot be removed "
                                f"({type(problem).__name__}): remove it by hand") from None
            print(f"{shown(marker_path)}: the migration {marker['migration']} wrote the record already"
                  + (": marker removed" if apply else ": --apply removes the marker"))
            marker = None
        elif marker.get("digest") != base:
            raise Fault(f"{shown(marker_path)}: a migration ({marker['migration']}) is pending for the record as it "
                        "was then, not as it is now: nothing written; the person decides (its backup: "
                        f"{marker.get('backup') or 'not named'}; references/career-migration.md)")
        elif marker.get("lists") != spec["digest"]:
            raise Fault(f"{shown(marker_path)}: the migration {marker['migration']} was cut short with other "
                        "migration lists than career-migrate.json holds now: nothing written; put the lists back and "
                        "run migrate --apply again, or delete the marker to start anew (that try's archive files and "
                        "log lines stay)")
        else:
            steps = [s for s in STEPS if s in marker["steps"]]
            print(f"{shown(marker_path)}: the migration {marker['migration']} was cut short: "
                  + ("it is finished now" if apply else "--apply finishes it") + f" (steps {', '.join(steps)})")
    at = marker["migration"] if marker else datetime.datetime.now().replace(microsecond=0).isoformat()
    new, done, lines, archives = plan(data, spec, steps, at)
    text_after = text_like(raw, new)
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    to_do = schema == 1 or any(s not in (meta.get("migrated") or {}) for s in steps) or \
        {k: v for k, v in new.items() if k != "meta"} != {k: v for k, v in data.items() if k != "meta"}
    root = recordlib.schema("career")
    wrong = [w for w, _ in recordlib.changed(data, new, root, root, "career")]
    refused = unreadable(new, parts, keys)
    if refused:
        check_line = "check: not counted: the record would not read at schema 2"
    else:
        n = careerlib.counts(new, keys)
        check_line = (f"check: {n[0]} values over 80 characters, {n[1]} with first-person words, {n[2]} facts as "
                      f"one string, {n[3]} keys outside the vocabulary, {n[4]} items with no id")
    taken = {"meta", "answers", "form_answers", "facts", "experience"}
    not_taken = [(k, len(json.dumps(v, ensure_ascii=False))) for k, v in new.items() if k not in taken]
    losing = parts_losing(parts, done["facts"][0]["per"]) if "facts" in done else {}
    body = report(done, apply) + [
        f"facts: the lines of {holder} {'left' if apply else 'leave'} the parts {', '.join(gone)}: their set at "
        "schema 2 shows no facts" for holder, gone in losing.items()] + [
        f"size: {len(raw.decode('utf-8-sig')):,} characters before, {len(text_after):,} after",
        "not taken: " + (sized(not_taken) if not_taken else "none")]
    if wrong:
        body.append(f"schema 2: {len(wrong)} places the steps write would not pass (career.schema.json): "
                    + names(wrong))
    unfit = [w for w, _ in recordlib.faults(new, root, root, "career", unknown=False) if w not in wrong]
    if unfit:
        body.append(f"schema 2: {len(unfit)} places no step writes do not fit career.schema.json, kept as they are: "
                    + names(unfit))
    if refused:
        body.append(f"--apply would be refused: {refused}: not the shape of schema 2: settle it with the person "
                    "first")
    if not apply:
        print(f"dry run, nothing written: migrate of {shown(path)} at schema {schema}, steps {', '.join(steps)}"
              + ("" if to_do else ": nothing to do"))
        for line in body:
            print(line)
        print(check_line + " (after)")
        return 0
    if not to_do:
        print(f"nothing to do: {shown(path)} is at schema 2 and steps {', '.join(steps)} are done")
        return 0
    if refused:
        raise Fault(f"refused: {refused}: not the shape of schema 2: settle it with the person first: nothing "
                    "written")
    if wrong:
        raise Fault(f"refused: {len(wrong)} places of the record would not pass career.schema.json at schema 2 "
                    f"({names(wrong)}): nothing written")
    # Every text this run writes encodes (a lone surrogate, as JSON's escape, in any key): refused before the first.
    for where, text in [(shown(path), text_after)] + [
            (f"its archived key {key}", json.dumps(value, ensure_ascii=False)) for key, value in archives] + [
            (f"its log line of {line['path']}", json.dumps(line, ensure_ascii=False)) for line in lines]:
        try:
            text.encode("utf-8")
        except UnicodeEncodeError as problem:
            raise Fault(f"refused: {where} holds a text no file can take (UnicodeEncodeError: {problem.reason}): "
                        "put it right first: nothing written") from None
    written, own_marker = [], False
    backup = None

    def stop(stage, problem, more=""):
        name = type(problem).__name__ + (f" {problem.strerror}" if getattr(problem, "strerror", None) else "")
        raise Fault(f"migrate stopped at {stage} ({name}): written: {', '.join(written) or 'nothing'}; not "
                    f"written: the record, as it was{'' if not written else '; run migrate --apply again to finish'}"
                    + (f"; the backup: {shown(backup)}" if backup else "") + more) from None

    def drop_own_marker():
        """The marker this run wrote, removed: a record that moved is never finished by a later resume."""
        if own_marker:
            try:
                os.remove(marker_path)
            except OSError:
                pass
            print(f"the record changed while it was migrated: not written; this try's archive files and log lines "
                  f"stay (migration {at}); run migrate again", file=sys.stderr)
        elif written:
            print(f"written: {', '.join(written)}; not written: the record, as it was", file=sys.stderr)

    def refuse_if_moved():
        """STALE (exit 3) when the record moved since it was read, with what stays."""
        if recordlib.fingerprint(path) != base:
            drop_own_marker()
            recordlib.stale(env, path)

    refuse_if_moved()
    # 1. The backup: a byte copy, synced, then read back and compared. No backup, no migration.
    made_backup = False
    try:
        if marker and marker.get("backup") and os.path.isfile(os.path.join(folder, marker["backup"])) \
                and stored(os.path.join(folder, marker["backup"])) == raw:
            backup = os.path.join(folder, marker["backup"])
            written.append(f"the backup {shown(backup)} (by the run cut short)")
        else:
            stamp = at.replace("-", "").replace(":", "").replace("T", "-")
            backup = free_name(folder, f"{os.path.basename(path)}.before-migrate-{stamp}", ".json")
            with open(backup, "xb") as f:
                made_backup = True
                f.write(raw)
                synced(f)
            if stored(backup) != raw:
                raise OSError(0, "it does not read back as the record")
            written.append(f"the backup {shown(backup)}")
    except OSError as problem:
        more = ""
        if made_backup:
            try:
                os.remove(backup)
            except OSError:
                more = f"; {shown(backup)} is incomplete: no backup, never copy it over the record"
        backup = None
        stop("the backup", problem, more)
    # 2. The marker: what this migration is, for a run that finds it cut short.
    refuse_if_moved()
    try:
        if not marker:
            with open(marker_path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
                json.dump({"migration": at, "digest": base, "after": sha(text_after), "lists": spec["digest"],
                           "steps": steps, "backup": os.path.basename(backup)}, f, indent=1)
                synced(f)
            os.replace(marker_path + ".tmp", marker_path)
            own_marker = True
            written.append(f"the marker {shown(marker_path)}")
    except OSError as problem:
        stop("the marker", problem)
    # 3. The archive files, then 4. the log lines: each once, also when a run cut short wrote some.
    files = []
    try:
        archive = os.path.join(folder, ARCHIVE)
        for key, value in archives:
            held = archived_by(archive, key, at, shown) if marker else None
            if held:
                files.append(held)
                continue
            os.makedirs(archive, exist_ok=True)
            target = free_name(archive, key, ".json")
            write_new(target, json.dumps({"archived": at[:10], "migration": at, "key": key, "value": value},
                                         ensure_ascii=False, indent=1) + "\n")
            files.append(target)
            written.append(shown(target))
    except (OSError, ValueError) as problem:
        stop("the archive", problem)
    log = os.path.join(folder, LOG)
    try:
        have = logged_paths(log, at) if marker else set()
        todo = [line for line in lines if line["path"] not in have]
        if todo:
            ends = True
            if os.path.isfile(log) and os.path.getsize(log):
                with open(log, "rb") as f:
                    f.seek(-1, os.SEEK_END)
                    ends = f.read(1) == b"\n"
            data_out = (("" if ends else "\n") + "".join(json.dumps(line, ensure_ascii=False) + "\n"
                                                         for line in todo)).encode("utf-8")
            with open(log, "ab") as f:
                f.write(data_out)
                synced(f)
            written.append(f"{len(todo)} lines in {shown(log)}")
    except (OSError, ValueError) as problem:
        stop("the log", problem)
    # 5. The record, through recordlib (a moved base is STALE), then the marker goes. recordlib.save never fails
    # after its replace (a change-log row it cannot write is its own stderr line).
    refuse_if_moved()
    try:
        recordlib.save(env, "career", new, base, "career_view.py migrate", ["meta"])
    except SystemExit:
        if recordlib.fingerprint(path) != base:
            drop_own_marker()
        else:
            print(f"written: {', '.join(written)}; not written: the record, as it was; the backup: "
                  f"{shown(backup)}", file=sys.stderr)
        raise
    except (OSError, ValueError) as problem:
        stop("the record", problem)
    try:
        os.remove(marker_path)
    except OSError:
        print(f"{shown(marker_path)}: cannot be removed: the record is migrated; the next run removes it",
              file=sys.stderr)
    print(f"migrated: {shown(path)} is at schema 2, steps {', '.join(steps)}")
    for line in body:
        print(line)
    print(check_line)
    print("wrote: " + ", ".join([shown(backup)] + [shown(f) for f in files]
                                + ([f"{len(lines)} lines in {shown(log)}"] if lines else []) + [shown(path)]))
    return 0
