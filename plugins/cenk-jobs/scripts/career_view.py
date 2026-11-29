"""One part of the master record, so a job reads what it needs instead of the whole file.

python -I career_view.py screen [--out <file>]   the employer rules and the person's decisions: for screening an employer
python -I career_view.py fit [--out <file>]      what the fit check needs, about a third of facts: profile,
                                                 employment timeline, education, skills, languages, where they will
                                                 work, pay rule, availability, and the person's languages, location
                                                 and work authorisation from their profile
python -I career_view.py facts [--out <file>]    the whole of what a text may use: profile (CV wording), experience,
                                                 skills, education, where they will work, pay rule, form answers, CV
                                                 rules, never-claim lists; from the person's profile (profilelib.py):
                                                 person (name, pronouns, contact, location, languages, links,
                                                 nationality, work authorisation), employment, and the names in
                                                 the setting form_facts. Never private or contacts. A call written
                                                 before 0.61.0 reads it, and the review part starts from it; the
                                                 workflow's steps read form, letter and review.
python -I career_view.py form [--out <file>]     what the workflow's form step reads: the fit part's paths, the
                                                 answers given for forms as {key: answer}, the never-claim lists, the
                                                 person keys of facts, employment, form_facts
python -I career_view.py letter [--out <file>]   what the workflow's write step reads for letters: facts without the
                                                 form answers
python -I career_view.py review [--out <file>]   what the workflow's review step reads, and its write step when that
                                                 also drafts free-text answers: facts, each form answer as its answer
                                                 and date only
python -I career_view.py sizes                   one line a part: its size against its budget, never a value of the
                                                 record. Example: fit 32,619 characters (budget 10,000): over (or
                                                 ": ok"; a part with no budget: facts 25,104 characters)
python -I career_view.py get <dotted key>        that value of the master record as JSON; exit 1 and "no such key"
                                                 otherwise; never person, private or contacts (the profile's).
                                                 Example: get preferences.interview_scheduling
python -I career_view.py answer <key>            the answer the person gave for forms (form_answers.<key>); exit 1 and
                                                 "not in the records" when they gave none: ask, never infer.
                                                 Example: answer notice_period -> 1 month
python -I career_view.py set <dotted key> <json value> [--old <json value>] [--new-key]
                                                 write one value of the master record; the key must exist unless
                                                 --new-key; --old: refused (exit 3, both printed) when the stored
                                                 value is another; the replaced value goes to career-history.jsonl
                                                 beside the record ({at, key, old}); prints "ok <key>". Example:
                                                 set form_answers.notice_period '"2 months"' --old '"1 month"'
python -I career_view.py cvs [--out <file>]     the CV versions for the workflow's cvs: [{variant, file, use}], only
                                                 those whose PDF exists in CVS_DIR (each missing one is named on
                                                 stderr: build it with build_cv.py)
python -I career_view.py pay "<city>" [--set "<figure>"]
                                                 the person's pay figure for that city from PAY_TABLE (private;
                                                 default apply/pay-by-city.json); --set adds it, worked out once from
                                                 the pay rule. collect_postings.py gives each posting its city's figure.
python -I career_view.py scope [--set <key>=<a,b> ...]
                                                 the search scope (preferences.locations.search_scope): remote_regions
                                                 stands for REMOTE_REGIONS and any_mode_places for PLACES in the search
                                                 scripts, each when set. --set writes the keys given, only with the
                                                 person's yes; an empty value removes that key. Example: scope --set
                                                 remote_regions=EU,Worldwide any_mode_places=Springfield
Prints the JSON, or with --out writes it and prints the path and size. Add --env <job-search.env> to pick the env file.

The parts are data (careerlib.py builds them). templates/career-parts.json holds the defaults; the person's own
file narrows them: career-parts.json beside the master record, or the file CAREER_PARTS names. Shape of both:
    {"version": 1, "drop_keys": [], "drop_key_patterns": [],
     "parts": {"<name>": {"budget": <characters>, "paths": [...], "person": [...], "extra": [...]}}}
  paths    what the part holds of the master record. A path is dotted keys (skills.levels); [] takes every item
           of a list, or every value of an object; [key=value] the items whose field is that value
           (decisions[scope=employer]); a last {a,b} keeps only those fields of each item
           (experience[].achievements[]{id,text,status}). Two paths into one list add up. Never person, private
           or contacts: those are the profile's.
  person   the keys of the profile's person the part shows, out of name, pronouns, email, phone, location,
           languages, links, nationality, work_authorisation.
  extra    computed lines, by name: never_claim (every top-level key of the record whose name holds "never" or
           "not_known", as stored), form_answers (the form answers as {key: answer}), employment (the profile's
           employment), form_facts (the names in the setting form_facts).
  budget   the part's size limit in characters, or null for none: sizes and check_setup.py name a part over it;
           nothing is cut.
  drop_keys, drop_key_patterns
           key names, and regular expressions on a key's name, left out of every part at any depth. A pattern is
           at most 100 characters and is matched against key names only, never against a value. Example:
           "drop_key_patterns": ["_words$"] leaves out typed_words.
The person's file: a part it names keeps each field the file does not give (example: {"parts": {"fit": {"budget":
10000}}} keeps fit's paths), and a new name is a new part, printed by its name. No part of theirs shows more of the
profile than the default part of its name, a new one no more than facts. A file that cannot be used is one line,
"<file>: <fault>", and exit 1: not JSON, an unknown key or part, a path or a regular expression that cannot be read,
a pattern over 100 characters.
What a part leaves out: form, letter, review and a new part, and every part once the person's file exists, leave
out each item whose status is "pending" and print a form answer as its answer and date only. With no such file
screen, fit and facts print the record as stored.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402
import profilelib as pl  # noqa: E402
import cli  # noqa: E402
import careerlib  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

args = sys.argv[1:]


def option(name):
    if name not in args:
        return None
    i = args.index(name)
    value = args[i + 1]
    del args[i:i + 2]
    return value


env_arg, out, set_to, old_arg = option("--env"), option("--out"), option("--set"), option("--old")
new_key = "--new-key" in args
args = [a for a in args if a != "--new-key"]
if len(args) == 2 and args[0] == "pay":
    # One city's pay figure from PAY_TABLE; --set adds or changes it (worked out once from the pay rule).
    from trackerlib import pay_table
    env = jsenv.load(env_arg, __file__)
    path, table = pay_table(env)
    if set_to is not None:
        for key in [k for k in table if k.lower() == args[1].lower()]:
            del table[key]  # one key per city, whatever its case
        table[args[1]] = set_to
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(table, f, ensure_ascii=False, indent=1)
    figure = next((v for k, v in table.items() if k.lower() == args[1].lower()), "")
    print(figure or f"no figure for {args[1]}: work it out from the pay rule, then --set it")
    sys.exit(0)
if args and args[0] == "scope":
    # The scope a person states reaches the scripts only through these two keys (seen 20 Nov: never written, so 89 of
    # 103 postings of one run were out of scope).
    from trackerlib import json_indent
    SCOPE_KEYS = ("remote_regions", "any_mode_places")
    env = jsenv.load(env_arg, __file__)
    path = env.path("MASTER_RECORD")
    if not os.path.isfile(path):
        sys.exit(f"{path}: no master record (MASTER_RECORD in job-search.env)")
    if args[1:] and set_to is None:
        sys.exit("scope alone prints the scope; scope --set <key>=<a,b> ... writes it")
    with open(path, encoding="utf-8") as f:
        record = json.load(f)
    pairs = [set_to] + args[1:] if set_to is not None else []
    prefs = record.setdefault("preferences", {})
    if pairs:
        given = dict(p.split("=", 1) for p in pairs if "=" in p)
        if len(given) != len(pairs) or set(given) - set(SCOPE_KEYS):
            sys.exit("scope --set takes " + " ".join(k + "=<a,b>" for k in SCOPE_KEYS))
        if isinstance(prefs.get("locations"), list):
            # An older record keeps its places as a list: they stay, as locations.places.
            prefs["locations"] = {"places": prefs["locations"]}
            print("preferences.locations was a list: kept as preferences.locations.places")
        scope = prefs.setdefault("locations", {}).setdefault("search_scope", {})
        for key, value in given.items():
            values = [v.strip() for v in value.split(",") if v.strip()]
            if values:
                scope[key] = values
            else:
                scope.pop(key, None)
        indent = json_indent(path)
        with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
            json.dump(record, f, ensure_ascii=False, indent=indent)
            f.write("\n")
        os.replace(path + ".tmp", path)
    locations = prefs.get("locations")
    scope = (locations.get("search_scope") if isinstance(locations, dict) else None) or {}
    fallback = {"remote_regions": "REMOTE_REGIONS", "any_mode_places": "PLACES"}
    for key in SCOPE_KEYS:
        print(f"{key}: " + (", ".join(scope[key]) if scope.get(key) else f"not set ({fallback[key]} in job-search.env "
                                                                          "counts)"))
    sys.exit(0)
if args == ["cvs"]:
    import glob
    from build_cv import pdf_name
    env = jsenv.load(env_arg, __file__)
    found = []
    person_name = pl.person(env)["name"]  # once: it may read the profile from Drive
    for path in sorted(glob.glob(os.path.join(env.path("CV_VERSIONS_DIR"), "*.json"))):
        name = os.path.basename(path)
        if " " not in os.path.splitext(name)[0]:
            continue  # not "<n> <Variant>.json"
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        pdf = env.path("CVS_DIR", pdf_name(name, data.get("name") or person_name))
        if not os.path.isfile(pdf):
            print(f"no PDF for {name}: build it with build_cv.py; left out", file=sys.stderr)
            continue
        found.append({"variant": os.path.splitext(name)[0].split(" ", 1)[1], "file": pdf.replace(os.sep, "/"),
                      "use": data.get("use") or data.get("title", "")})
    text = json.dumps(found, ensure_ascii=False, indent=1)
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(out, len(text.encode("utf-8")), "bytes")
    else:
        print(text)
    sys.exit(0)
if len(args) == 3 and args[0] == "set":
    # One value, written through recordlib (a moved base is refused, the change is logged by its key).
    import datetime
    import recordlib

    def parsed(text):
        try:
            return json.loads(text)
        except ValueError:
            return text  # a bare word or sentence is that text

    key, parts = args[1], args[1].split(".")
    if "" in parts:
        sys.exit(f"{key!r} is no key: names joined by dots (example: form_answers.notice_period)")
    same = lambda a, b: json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)  # noqa: E731 (1 is not true)
    if parts[0] in ("private", "contacts", "person"):
        sys.exit(f"{key}: the person's own facts are in their profile: profilelib.py set <key>")
    env = jsenv.load(env_arg, __file__)
    record, base = recordlib.load(env, "career", None)
    if not isinstance(record, dict):
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record")
    holder = record
    for part in parts[:-1]:
        if not isinstance(holder.get(part), dict):
            if not new_key or part in holder:
                sys.exit(f"no such key: {key}" + ("" if part in holder else ": --new-key makes it"))
            holder[part] = {}
        holder = holder[part]
    if parts[-1] not in holder and not new_key:
        sys.exit(f"no such key: {key}: --new-key makes it")
    value, had = parsed(args[2]), parts[-1] in holder
    stored = holder.get(parts[-1])
    if old_arg is not None and not had:
        print(f"refused: {key} holds no value: --old has nothing to replace", file=sys.stderr)
        sys.exit(3)
    if old_arg is not None and not same(stored, parsed(old_arg)):
        print(f"refused: {key} holds another value than --old\nstored: {json.dumps(stored, ensure_ascii=False)}\n"
              f"--old:  {old_arg}", file=sys.stderr)
        sys.exit(3)
    if had and same(stored, value):
        print(f"unchanged {key}")
        sys.exit(0)
    holder[parts[-1]] = value
    recordlib.save(env, "career", record, base, "career_view.py", [parts[0]])
    if had:
        history = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), "career-history.jsonl")
        try:
            with open(history, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"at": datetime.datetime.now().replace(microsecond=0).isoformat(), "key": key,
                                    "old": stored}, ensure_ascii=False) + "\n")
        except OSError as problem:  # the record is written; say that its old value was not kept
            print(f"career-history: cannot append to {history}: {problem}; the old value of {key} is not kept",
                  file=sys.stderr)
    print(f"ok {key}")
    sys.exit(0)
if len(args) == 2 and args[0] in ("get", "answer"):
    # One fact, one call (0.55.0): no view of 30 to 90 KB is read for a single key.
    env = jsenv.load(env_arg, __file__)
    try:
        with open(env.path("MASTER_RECORD"), encoding="utf-8") as f:
            value = json.load(f)
    except (OSError, ValueError) as problem:
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record: {problem}")
    if args[0] == "get" and args[1].split(".")[0] in ("private", "contacts", "person"):
        sys.exit(f"{args[1]}: the person's own facts are in their profile: profilelib.py get <key>")
    for part in (["form_answers", args[1]] if args[0] == "answer" else args[1].split(".")):
        if not isinstance(value, dict) or part not in value:
            sys.exit("not in the records" if args[0] == "answer" else f"no such key: {args[1]}")
        value = value[part]
    if args[0] == "answer":
        value = value.get("answer", "") if isinstance(value, dict) else value
        if value in ("", None):
            sys.exit("not in the records")
    sys.stdout.reconfigure(errors="replace")
    print(value if isinstance(value, str) and args[0] == "answer" else json.dumps(value, ensure_ascii=False))
    sys.exit(0)
if len(args) != 1:
    sys.exit(cli.usage(__doc__, __file__))
# One part of the record, or every part's size (0.61.0): the parts are data, built by careerlib.py.
name = args[0]
try:
    try:
        env = jsenv.load(env_arg, __file__)
    except SystemExit:
        if name != "sizes" and name not in careerlib.defaults()["parts"]:
            sys.exit(cli.usage(__doc__, __file__))  # no word of this script, and no env file that could name a part
        raise
    parts = careerlib.load(env)
except careerlib.PartsError as fault:
    sys.exit(str(fault))
if name == "sizes":
    profile = pl.load(env)
    if not profile["exists"] or profile["error"]:
        print("No readable profile: each size is without the person's facts.", file=sys.stderr)
    for row in careerlib.sizes(env, parts, profile=profile):
        print(careerlib.size_line(*row))
    sys.exit(0)
if name not in parts["parts"]:
    if not parts["file"]:
        sys.exit(cli.usage(__doc__, __file__))
    sys.exit(f"{parts['file']}: no part {name!r}: the parts are {', '.join(parts['parts'])}")
view, note = careerlib.build(parts, name, careerlib.record(env),
                             pl.load(env) if careerlib.needs_profile(parts["parts"][name]) else None)
if note:
    print(note, file=sys.stderr)
text = careerlib.text_of(view)
if out:
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(out, len(text.encode()), "bytes")
else:
    print(text)
