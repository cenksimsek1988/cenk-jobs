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
                                                 set form_answers.notice_period '"2 months"' --old '"1 month"'. At
                                                 schema 1 an answer stored as {answer, date, ...}: --old is compared
                                                 with its answer too, and a text or number replaces the answer
                                                 (date today, its "typed" and "source" gone, the other keys kept, a
                                                 pending answer settled)
python -I career_view.py learn "<fact>" --source <name>
                                                 a career fact with no key of its own, appended to learnings as
                                                 {date, source, fact} (0.95.0); the same fact again (case and spaces
                                                 aside): "unchanged learnings"; refused, nothing written: over 200
                                                 characters, more than one line, a first-person word or a quote, a
                                                 pay word or figure. Prints "ok learnings"; the source is cut at 60
                                                 characters. The fit, facts, letter and review parts carry date and
                                                 fact. Example: learn "Led the move to Kafka at Acme, 2021" --source
                                                 write-acme
python -I career_view.py check                  counts only, never a value: values over 80 characters, values with a
                                                 first-person word or a pair of quote marks, facts kept as one
                                                 string, answer keys outside the vocabulary, experience items and
                                                 bullets with no id. Example: check: 12 values over 80 characters, 3
                                                 with first-person words, 40 facts as one string, 5 keys outside the
                                                 vocabulary, 9 items with no id
python -I career_view.py migrate [--apply] [--steps <a,b,...>]
                                                 the master record from schema 1 to 2, the only command that sets
                                                 meta.schema: a dry run by default (writes nothing; counts and key
                                                 names, never a value); --apply writes a byte copy first
                                                 (<record>.before-migrate-<stamp>.json). Steps, in this order:
                                                 answers, log, archive, facts, bullet-ids (default: all); the moves
                                                 come from templates/career-migrate.json and the person's
                                                 career-migrate.json beside the record. A second run changes nothing.
                                                 More: migratelib.py, references/career-migration.md
python -I career_view.py evidence --job <id> [--limit <n>]
                                                 a record at schema 2: the bullets whose skills or domain tags meet the
                                                 job's must-haves, gaps and requirements (its fit result in the
                                                 tracker), most matches first, as [{id, text}]; --limit: at most n
                                                 (default 10). A record at schema 1, or a job with no fit result: one
                                                 line, exit 1
python -I career_view.py cvs [--out <file>]     the CV versions for the workflow's cvs: [{variant, file, use}], only
                                                 those whose PDF exists in CVS_DIR (each missing one is named on
                                                 stderr: build it with build_cv.py)
python -I career_view.py pay "<city>" [--set "<figure>"]
                                                 the person's pay figure for that city from PAY_TABLE (private;
                                                 default apply/pay-by-city.json); --set adds it, worked out once from
                                                 the pay rule. collect_postings.py gives each posting its city's
                                                 figure, else its country's (0.103.0: by any of its names); "Remote" is
                                                 for a posting that names no place.
python -I career_view.py scope [--set <key>=<a,b> ...]
                                                 the search scope (preferences.locations.search_scope): remote_regions
                                                 stands for REMOTE_REGIONS and any_mode_places for PLACES in the search
                                                 scripts, each when set. --set writes the keys given, only with the
                                                 person's yes; an empty value removes that key. Example: scope --set
                                                 remote_regions=EU,Worldwide any_mode_places=Springfield. Each
                                                 earlier period is a line: "period until <day>: <key> <a, b>; ..."
                                                 and a period that cannot be read its fault line, "... -> fix: ...".
python -I career_view.py scope --until <YYYY-MM-DD> --set <key>=<a,b> ...
                                                 an earlier period of the scope (0.118.0), its last day in force
                                                 before today, with any of any_mode_places, remote_regions and
                                                 not_places (a key it lacks: the current scope's); a recorded job is
                                                 judged by the period of its found date, a new posting by the
                                                 current scope. Refused, nothing written: a day that is no date or
                                                 not before today, a period with that day already, a key outside
                                                 the three, an empty value. Prints one line. Example: scope --until
                                                 2026-11-16 --set any_mode_places=Rome,Milan -> scope period added:
                                                 until 2026-11-16, places Rome, Milan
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
A record at schema 2 (meta.schema 2; templates/schemas/career.schema.json): the parts are the file's "schema 2" set
(same shape as parts; the person's file may hold its own), with budgets (fit 10,000, form 8,000, letter 24,000,
review 32,000, screen 8,000). Every part there leaves out pending items, prints the answers (answers.<key>) as
form_answers, each {answer, date} with long when the record holds value and long, and never typed, question or
history. form_answers.<key> stays a name for answers.<key>: get prints its text, answer prints it, set stores the
new text (value, or long over 80 characters; a number keeps the unit; as_of today; a pending answer becomes settled)
after --old is compared with the text; the history line's key is answers.<key>. Example: set
form_answers.notice_period '"2 months"' --old '"1 month"'. Any other meta.schema: one line, exit 1. set meta.schema
and set meta are refused at both schemas: "meta.schema is set by career_view.py migrate only".
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402
import profilelib as pl  # noqa: E402
import cli  # noqa: E402
import careerlib  # noqa: E402
import recordlib  # noqa: E402
from build_cv import why  # noqa: E402  (a JSON fault with its line and column)

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
# A value is typed into a form as printed: never "?" for a letter outside the console's code page, never a traceback.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):  # a caller that captures stdout gives no file stream
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")  # a lone surrogate in a value: no traceback

args = sys.argv[1:]


def option(name):
    if name not in args:
        return None
    i = args.index(name)
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    value = args[i + 1]
    del args[i:i + 2]
    return value


env_arg, out, set_to, old_arg = option("--env"), option("--out"), option("--set"), option("--old")
job_arg, limit_arg, steps_arg = option("--job"), option("--limit"), option("--steps")
until_arg = option("--until")  # scope --until: an earlier period (0.118.0)
source_arg = option("--source")
new_key, apply_arg = "--new-key" in args, "--apply" in args
args = [a for a in args if a not in ("--new-key", "--apply")]
if any(a.startswith("--") for a in args):  # never read as a key, a part or a value: nothing read or written
    sys.exit(f"unknown option {next(a for a in args if a.startswith('--'))}: career_view.py --help lists them")
if args == ["migrate"]:
    # Schema 1 to 2 (0.66.0): a dry run unless --apply; migratelib.py holds the steps and the order of writes.
    import migratelib
    sys.exit(migratelib.main(jsenv.load(env_arg, __file__), apply_arg, steps_arg))
if len(args) == 2 and args[0] == "pay":
    # One city's pay figure from PAY_TABLE; --set adds or changes it (worked out once from the pay rule).
    env = jsenv.load(env_arg, __file__)
    path = env.path("PAY_TABLE") if env.get("PAY_TABLE") else os.path.join(env.home, "apply", "pay-by-city.json")
    # A table that is there but not readable is never taken for an empty one: a --set would replace every city.
    try:
        with open(path, encoding="utf-8-sig") as f:
            table = json.load(f)
    except FileNotFoundError:
        table = {}
    except (OSError, ValueError) as problem:
        sys.exit(f"{path}: not readable as JSON ({why(problem)}): fix or move the file; nothing written")
    if not isinstance(table, dict):
        sys.exit(f"{path}: not a pay table ({{city: figure}}): fix or move the file; nothing written")
    if set_to is not None:
        for key in [k for k in table if jsenv.plain(k) == jsenv.plain(args[1])]:
            del table[key]  # one key per city, whatever its case
        table[args[1]] = set_to
        import recordlib
        recordlib.write_file(path, json.dumps(table, ensure_ascii=False, indent=1))
    figure = next((v for k, v in table.items() if jsenv.plain(k) == jsenv.plain(args[1])), "")
    print(figure or f"no figure for {args[1]}: work it out from the pay rule, then --set it")
    sys.exit(0)
if until_arg is not None and (not args or args[0] != "scope" or set_to is None):
    sys.exit("--until goes with scope --set: career_view.py scope --until <YYYY-MM-DD> --set <key>=<a,b> ...")
if args and args[0] == "scope":
    # The scope a person states reaches the scripts only through these two keys (seen 20 Nov: never written, so 89 of
    # 103 postings of one run were out of scope).
    import datetime
    import recordlib
    import trackerlib as tl
    SCOPE_KEYS = tl.SCOPE_KEYS
    env = jsenv.load(env_arg, __file__)
    path = env.path("MASTER_RECORD")
    if not os.path.isfile(path):
        sys.exit(f"{path}: no master record (MASTER_RECORD in job-search.env)")
    if args[1:] and set_to is None:
        sys.exit("scope alone prints the scope; scope --set <key>=<a,b> ... writes it")
    # Read and written as set writes: a moved base is refused, the change is logged, the file keeps its style.
    try:
        record, base = recordlib.load(env, "career", None)
    except (OSError, ValueError) as problem:
        sys.exit(f"{path}: no readable master record: {why(problem)}")
    if not isinstance(record, dict):
        sys.exit(f"{path}: no readable master record: not a JSON object")
    careerlib.schema_of(record)  # the scope is the same key in both shapes; another shape ends here
    pairs = [set_to] + args[1:] if set_to is not None else []
    prefs = record.setdefault("preferences", {})
    if until_arg is not None:
        # An earlier period (0.118.0): its own keys beside its last day; the current scope stays as it is.
        given = dict(p.split("=", 1) for p in pairs if "=" in p)
        if len(given) != len(pairs) or set(given) - set(tl.PERIOD_KEYS):
            sys.exit("scope --until <day> --set takes " + " ".join(k + "=<a,b>" for k in tl.PERIOD_KEYS))
        values = {k: [v.strip() for v in given[k].split(",") if v.strip()] for k in tl.PERIOD_KEYS if k in given}
        if not all(values.values()):
            sys.exit(f"scope --until: {next(k for k, v in values.items() if not v)} is empty: a key the period lacks "
                     "is the current scope's; nothing written")
        if not tl.is_day(until_arg) or until_arg >= datetime.date.today().isoformat():
            sys.exit(f"scope --until: {until_arg} is no day before today (YYYY-MM-DD, the period's last day in "
                     "force); nothing written")
        if isinstance(prefs.get("locations"), list):
            prefs["locations"] = {"places": prefs["locations"]}  # as --set keeps an older record's list
        scope = prefs.setdefault("locations", {}).setdefault("search_scope", {})
        held = scope.get("periods", [])
        faults = tl.scope_periods({"periods": held + [{"until": until_arg, **values}]})[1] \
            if isinstance(held, list) else tl.scope_periods(scope)[1]
        if faults:
            sys.exit(f"{faults[0]}; nothing written")
        scope["periods"] = sorted(held + [{"until": until_arg, **values}], key=lambda x: str(x.get("until")))
        recordlib.save(env, "career", record, base, "career_view.py", ["preferences"])
        names = {"any_mode_places": "places", "remote_regions": "remote regions", "not_places": "not places"}
        print(f"scope period added: until {until_arg}, "
              + "; ".join(f"{names[k]} {', '.join(v)}" for k, v in values.items()))
        sys.exit(0)
    if pairs:
        given = dict(p.split("=", 1) for p in pairs if "=" in p)
        if len(given) != len(pairs) or set(given) - set(SCOPE_KEYS):
            sys.exit("scope --set takes " + " ".join(k + "=<a,b>" for k in SCOPE_KEYS))
        was_list = isinstance(prefs.get("locations"), list)
        if was_list:
            # An older record keeps its places as a list: they stay, as locations.places (said after the save).
            prefs["locations"] = {"places": prefs["locations"]}
        scope = prefs.setdefault("locations", {}).setdefault("search_scope", {})
        for key, value in given.items():
            values = [v.strip() for v in value.split(",") if v.strip()]
            if values:
                scope[key] = values
            else:
                scope.pop(key, None)
        recordlib.save(env, "career", record, base, "career_view.py", ["preferences"])
        if was_list:
            print("preferences.locations was a list: kept as preferences.locations.places")
    locations = prefs.get("locations")
    scope = (locations.get("search_scope") if isinstance(locations, dict) else None) or {}
    fallback = {"remote_regions": "REMOTE_REGIONS", "any_mode_places": "PLACES"}
    for key in SCOPE_KEYS:
        print(f"{key}: " + (", ".join(scope[key]) if scope.get(key) else f"not set ({fallback[key]} in job-search.env "
                                                                          "counts)"))
    periods, faults = tl.scope_periods(scope)
    for period in periods:
        print(f"period until {period['until']}: " + ("; ".join(f"{k} {', '.join(map(str, period[k]))}"
                                                                for k in tl.PERIOD_KEYS if period.get(k))
                                                     or "the current scope's"))
    for fault in faults:
        print(fault)
    sys.exit(0)
if args == ["cvs"]:
    from build_cv import cv_person, pdf_name, version_files
    env = jsenv.load(env_arg, __file__)
    found = []
    person_name = pl.person(env)["name"]  # once: it may read the profile from Drive
    folder = env.path("CV_VERSIONS_DIR")
    versions = version_files(folder)  # the files build_cv.py builds
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".json") and (name not in versions or " " not in os.path.splitext(name)[0]):
            print(f"{name}: not named \"<number> <Variant>.json\": no CV version; left out", file=sys.stderr)
    for name in versions:
        path = os.path.join(folder, name)
        if " " not in os.path.splitext(name)[0]:
            continue
        try:
            with open(path, encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, ValueError) as problem:
            data = problem
        if not isinstance(data, dict):
            print(f"{name}: not readable as a CV version ({why(data)}); left out", file=sys.stderr)
            continue
        pdf = env.path("CVS_DIR", pdf_name(name, cv_person(env, data, person_name), env, env.path("CVS_DIR")))
        if not os.path.isfile(pdf):
            print(f"no PDF for {name}: build it with build_cv.py; left out", file=sys.stderr)
            continue
        found.append({"variant": os.path.splitext(name)[0].split(" ", 1)[1], "file": pdf.replace(os.sep, "/"),
                      "use": data.get("use") or data.get("title", "")})
    text = json.dumps(found, ensure_ascii=False, indent=1)
    if out:
        recordlib.write_file(os.path.abspath(out), text)
        print(out, len(text.encode("utf-8")), "bytes")
    else:
        print(text)
    sys.exit(0)
if len(args) == 2 and args[0] == "learn":
    # A career fact with no key of its own (0.95.0): {date, source, fact} in "learnings", the coordinator's write.
    fault = careerlib.learning_fault(args[1])
    if fault:
        sys.exit(f"refused: {fault}: nothing written")
    if not source_arg or not source_arg.strip():
        sys.exit("learn takes --source <the session or step that learned it>: nothing written")
    env = jsenv.load(env_arg, __file__)
    try:
        record, base = recordlib.load(env, "career", None)
    except (OSError, ValueError) as problem:
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record: {why(problem)}")
    if not base or not isinstance(record, dict):
        sys.exit(f"{env.path('MASTER_RECORD')}: no master record (MASTER_RECORD in job-search.env)")
    careerlib.schema_of(record)  # learnings are the same key at 1 and 2; another shape ends here, nothing written
    result = careerlib.add_learning(record, args[1], " ".join(source_arg.split())[:60])
    if result == "ok":
        recordlib.save(env, "career", record, base, "career_view.py", [careerlib.LEARNINGS])
    print(f"{result} learnings")
    sys.exit(0)
if len(args) == 3 and args[0] == "set":
    # One value, written through recordlib (a moved base is refused, the change is logged by its key).
    import copy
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
    if parts[0] == "meta" and (len(parts) == 1 or parts[1] == "schema"):
        sys.exit("meta.schema is set by career_view.py migrate only")  # the record's shape: no hand edit
    env = jsenv.load(env_arg, __file__)
    try:
        record, base = recordlib.load(env, "career", None)
    except (OSError, ValueError) as problem:
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record: {why(problem)}")
    if not base:  # a typo in MASTER_RECORD, a folder not synced yet: never a new record of one key
        sys.exit(f"{env.path('MASTER_RECORD')}: no master record (MASTER_RECORD in job-search.env)")
    if not isinstance(record, dict):
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record")
    history = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), "career-history.jsonl")

    def keep_old(old, name=key):
        try:
            with open(history, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"at": datetime.datetime.now().replace(microsecond=0).isoformat(), "key": name,
                                    "old": old}, ensure_ascii=False) + "\n")
        except OSError as problem:  # the record is written; say that its old value was not kept
            print(f"career-history: cannot append to {history}: {problem}; the old value of {key} is not kept",
                  file=sys.stderr)
    if careerlib.schema_of(record) == 2 and parts[0] == "form_answers" and len(parts) == 2:
        # form_answers.<key> names answers.<key> at schema 2: --old is compared with the answer's text.
        had, text, stored = careerlib.stored_answer(record, parts[1])
        value = parsed(args[2])
        if not isinstance(value, (str, int, float)) or isinstance(value, bool):
            sys.exit(f"{key}: an answer at schema 2 is a text or a number")
        if not had and not new_key:
            sys.exit(f"no such key: {key}: --new-key makes it")
        if old_arg is not None and not had:
            print(f"refused: {key} holds no value: --old has nothing to replace", file=sys.stderr)
            sys.exit(3)
        if old_arg is not None and not (same(text, parsed(old_arg)) or same(stored, parsed(old_arg))):
            print(f"refused: {key} holds another value than --old\nstored: {json.dumps(text, ensure_ascii=False)}\n"
                  f"--old:  {old_arg}", file=sys.stderr)
            sys.exit(3)
        # The text the answer reads once written (a number keeps its unit); a pending answer is never unchanged:
        # it is stored as settled, as the command replaces the entry at schema 1.
        trial = copy.deepcopy(record)
        careerlib.put_answer(trial, parts[1], value)
        pending = isinstance(stored, dict) and stored.get("status") == "pending"
        if had and not pending and text == careerlib.stored_answer(trial, parts[1])[1]:
            print(f"unchanged {key}")
            sys.exit(0)
        old = careerlib.put_answer(record, parts[1], value)
        recordlib.save(env, "career", record, base, "career_view.py", ["answers"])
        if had:
            keep_old(old, f"answers.{parts[1]}")
        print(f"ok {key}")
        sys.exit(0)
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
    # A schema-1 answer stored as {answer, date, source, ...} (questions.py's shape): --old may name its answer, and
    # a text or number replaces the answer, dated today, a pending one settled; the old one's own words and source
    # ("typed", "source") go with it into the history, and its other keys stay (its question, its options).
    entry = parts[0] == "form_answers" and len(parts) == 2 and isinstance(stored, dict) and "answer" in stored
    if old_arg is not None and not had:
        print(f"refused: {key} holds no value: --old has nothing to replace", file=sys.stderr)
        sys.exit(3)
    if old_arg is not None and not (same(stored, parsed(old_arg))
                                    or entry and same(stored["answer"], parsed(old_arg))):
        print(f"refused: {key} holds another value than --old\nstored: {json.dumps(stored, ensure_ascii=False)}\n"
              f"--old:  {old_arg}", file=sys.stderr)
        sys.exit(3)
    if entry and isinstance(value, (str, int, float)) and not isinstance(value, bool):
        if stored.get("status") != "pending" and same(stored["answer"], value):
            print(f"unchanged {key}")
            sys.exit(0)
        value = {**{k: v for k, v in stored.items() if k not in ("status", "typed", "source")}, "answer": value,
                 "date": datetime.date.today().isoformat()}
    if had and same(stored, value):
        print(f"unchanged {key}")
        sys.exit(0)
    holder[parts[-1]] = value
    recordlib.save(env, "career", record, base, "career_view.py", [parts[0]])
    if had:
        keep_old(stored)
    print(f"ok {key}")
    sys.exit(0)
if len(args) == 2 and args[0] in ("get", "answer"):
    # One fact, one call (0.55.0): no view of 30 to 90 KB is read for a single key.
    env = jsenv.load(env_arg, __file__)
    try:
        value = recordlib.read_json(env.path("MASTER_RECORD"))  # a read during a write waits for it (0.90.0)
    except (OSError, ValueError) as problem:
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record: {problem}")
    if not isinstance(value, dict):  # 0.83.0: a list or null read as a record with no such key
        sys.exit(f"{env.path('MASTER_RECORD')}: no readable master record: not a JSON object")
    if args[0] == "get" and args[1].split(".")[0] in ("private", "contacts", "person"):
        sys.exit(f"{args[1]}: the person's own facts are in their profile: profilelib.py get <key>")
    if careerlib.schema_of(value) == 2 and (args[0] == "answer" or args[1].split(".")[0] == "form_answers"):
        # form_answers names answers at schema 2: the answers' texts, as answer reads them.
        given, names = careerlib.answers_given(value), args[1].split(".")
        if args[0] == "answer" or len(names) == 2:
            name = args[1] if args[0] == "answer" else names[1]
            if name not in given:
                sys.exit("not in the records" if args[0] == "answer" else f"no such key: {args[1]}")
            # A text as it is; any other answer (one left in form_answers) as JSON, as at schema 1.
            print(given[name] if args[0] == "answer" and isinstance(given[name], str)
                  else json.dumps(given[name], ensure_ascii=False))
        elif len(names) == 1:
            print(json.dumps(given, ensure_ascii=False))
        else:
            sys.exit(f"no such key: {args[1]}: at schema 2 an answer is answers.{names[1]}")
        sys.exit(0)
    if args[0] == "answer" and args[1] not in careerlib.answers_given(value):
        sys.exit("not in the records")  # none given, or one nobody confirmed (status pending): never used
    for part in (["form_answers", args[1]] if args[0] == "answer" else args[1].split(".")):
        if not isinstance(value, dict) or part not in value:
            sys.exit("not in the records" if args[0] == "answer" else f"no such key: {args[1]}")
        value = value[part]
    if args[0] == "answer":
        value = value.get("answer", "") if isinstance(value, dict) else value
        if value in ("", None):
            sys.exit("not in the records")
    print(value if isinstance(value, str) and args[0] == "answer" else json.dumps(value, ensure_ascii=False))
    sys.exit(0)
if args == ["check"]:
    # Counts only (0.65.0): where the record keeps the person's wording, never the wording itself.
    env = jsenv.load(env_arg, __file__)
    record = careerlib.record(env)
    try:
        keys = careerlib.answer_keys(env)
    except careerlib.PartsError as fault:
        sys.exit(str(fault))
    n = careerlib.counts(record, keys)
    print(f"check: {n[0]} values over 80 characters, {n[1]} with first-person words, {n[2]} facts as one string, "
          f"{n[3]} keys outside the vocabulary, {n[4]} items with no id")
    sys.exit(0)
if args == ["evidence"]:
    # The bullets a letter or a form answer can cite for one job, by the tags of a record at schema 2.
    import jobstore
    env = jsenv.load(env_arg, __file__)
    if not job_arg:
        sys.exit("evidence --job <id> [--limit <n>]")
    record = careerlib.record(env)
    if careerlib.schema_of(record) != 2:
        sys.exit("evidence: the master record is at schema 1: its bullets have no tags (career_view.py migrate)")
    try:
        limit = int(limit_arg) if limit_arg is not None else 10
    except ValueError:
        sys.exit("evidence: --limit takes a number")
    if limit < 1:
        sys.exit("evidence: --limit takes a number above 0")
    st = jobstore.open(env, read="record")
    row = next((j for j in st.jobs("all") if str(j.get("id")) == job_arg), None)
    if row is None:
        sys.exit(f"evidence: no job {job_arg} in the tracker")
    prep = st.full(row).get("prep") or {}
    if not isinstance(prep, dict) or not any(isinstance(prep.get(k), list) for k in ("must_haves", "gaps")):
        sys.exit(f"evidence: {job_arg} has no fit result (must_haves, gaps) in the tracker")
    listed = lambda name: prep.get(name) if isinstance(prep.get(name), list) else []  # noqa: E731 (no list: none)
    words = [str(x) for x in listed("must_haves")]
    words += [str(g.get("what", "")) for g in listed("gaps") if isinstance(g, dict)]
    words += [str(r.get("text", "")) for r in listed("requirements") if isinstance(r, dict)]
    print(json.dumps(careerlib.evidence(record, " ".join(words), limit), ensure_ascii=False))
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
if name not in parts["parts"] and name not in parts["parts2"]:
    if not parts["file"]:
        sys.exit(cli.usage(__doc__, __file__))
    sys.exit(f"{parts['file']}: no part {name!r}: the parts are {', '.join(parts['parts'])}")
record = careerlib.record(env)
part_set = careerlib.part_set_of(parts, record)
if name not in part_set:  # a part of the other schema's set only
    sys.exit(f"{parts['file'] or careerlib.DEFAULTS}: no part {name!r} for a record at schema "
             f"{careerlib.schema_of(record)}: the parts are {', '.join(part_set)}")
view, note = careerlib.build(parts, name, record, pl.load(env) if careerlib.needs_profile(part_set[name]) else None)
if note:
    print(note, file=sys.stderr)
text = careerlib.text_of(view)
if out:
    recordlib.write_file(os.path.abspath(out), text)  # a tmp and a replace; its folder made
    print(out, len(text.encode()), "bytes")
else:
    print(text)
