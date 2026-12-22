"""Employer checks: the shared blacklist, the person's own results and their rules (see employerlib.py).

python -I employer.py check "<name>" ["<name>" ...] [--full]
                                                        what is known per category (shared list and own results),
                                                        what the person's rules say, and the verdict: exclude |
                                                        discuss | allow. Run it before screening a new employer.
                                                        match: exact | group | possible | none; possible: the saved
                                                        employers the name may be (a possible match is "discuss"
                                                        until alias or alias --not settles it). Opens only that
                                                        employer's checks.json; --full adds environment and history.
                                                        recheck: categories whose second check against the person's
                                                        own rules (their notes) is due; "allow" is "discuss" until
                                                        it is done
python -I employer.py check --file <search.json> --brief [--record]
                                                        the employers of a search file (collect_postings.py --out),
                                                        each by check's own view: one line for each that is exclude,
                                                        a possible match or due a recheck, then one counts line.
                                                        Example: "checked 25: 1 exclude, 1 possible, 2 recheck, 9
                                                        never checked". --record: each excluded employer's jobs of
                                                        the file become excluded ("employer excluded: <category>",
                                                        reason employer-excluded; track.py end --file), one line
                                                        says how many; a job already so, sent or ended is left;
                                                        without it nothing is written
python -I employer.py own "<name>" <category> <direct|indirect|none> [why="..."]
                                                        the second check of a finding under the person's own rules
                                                        (their notes): the level for them and the rule it meets,
                                                        beside the finding, which stays as found; none = not counted
python -I employer.py recheck-running                   every employer with a running application (sent, not
                                                        rejected, closed or declined), judged again: prints those
                                                        whose verdict moved to exclude or discuss, or whose second
                                                        check is due, and saves each moved verdict
python -I employer.py rules                             the person's rules as they apply: their file filled from the
                                                        plugin's (levels, state category, what); for the workflow;
                                                        a category of theirs that counts for nothing: one "left out"
                                                        line on stderr
python -I employer.py shared-update [--from <blacklist.json>] [--apply]
                                                        take in a new version of the shared list against the
                                                        fingerprints of the one the person last took in
                                                        (EMPLOYERS_DIR/shared-seen.json):
                                                        an employer with no opinion of theirs takes the new
                                                        findings; one they gave an opinion on (a decision, or a
                                                        record --person) is listed under ask, with a question for
                                                        the Questions page, unless its level is unchanged (no
                                                        ask) or its changes, judged together, keep it excluded
                                                        (updated); a finding they stated is always asked. The
                                                        first time only
                                                        the fingerprints are saved. A dry run without --apply; --from: another
                                                        file than the plugin's data/blacklist.json
python -I employer.py alias "<saved name>" "<other name>"   the other name finds the saved employer from now on
                                                        (its keys go into names.json); refused when one of its
                                                        keys already points to another employer
python -I employer.py alias --not "<a>" "<b>"           a and b are different employers: never offered again
python -I employer.py split [--apply]                   move each employer's checks, history and environment into
                                                        EMPLOYERS_DIR/<name>/ files and write names.json; a dry run
                                                        (counts and bytes) without --apply; with it, a backup first,
                                                        every entry proved equal, and only then the summary replaced
python -I employer.py record "<name>" <category> <flagged|clear|unknown> [level=direct|indirect|undecided]
                             [fact="..."] [source=<url>] [--person] [--quick]
                                                        write one category result (a flagged one needs source= and
                                                        level=; undecided: a detailed search could not settle the
                                                        level, so the person is asked and nothing waits);
                                                        --person: the person stated it themselves, so the employer
                                                        has their opinion and a shared-list update asks first;
                                                        --quick: found by a quick check (at most 2 searches), not a
                                                        full screen: saved as "quick": true, shared as such
python -I employer.py outgoing [--since <YYYY-MM-DD>] [--out <file>]
                                                        the person's findings for the shared list: every flagged,
                                                        sourced check with a stated, settled level and a date, as
                                                        merge takes it (quick ones marked), masked as the usage
                                                        report is (one whose source link holds private text,
                                                        or of an employer named after the person, stays home),
                                                        never a decision, verdict or second check; --since: checks dated that day or later. Writes a
                                                        report file that employer.py merge reads (default:
                                                        EMPLOYERS_DIR/outgoing-<today>.json) and prints counts per
                                                        category and how many are quick
python -I employer.py environment "<name>" reviews=<n> [rating=<x>] [scale=5] [complaints="a; b"] [source=<url>]
                                                        save what employee reviews say (replaces the saved one, with
                                                        today's date); reviews=0: looked and found none, which
                                                        never replaces a saved rating
python -I employer.py decide "<name>" <exclude|allow> [<category>] [--group]
                                                        the person's answer to a "discuss": the value and the date,
                                                        with the category it was about (no quote); a decision on a
                                                        category covers that category, one without the employer;
                                                        --group: the decision covers the group's units too ("Acme":
                                                        "Acme Cloud");
                                                        exclude prints the employer's running applications ("running:
                                                        u021 | Engineer | sent 2026-11-14 | stage sent"), each one for
                                                        the withdrawal question. On a folder one-verdict merged it
                                                        writes EMPLOYER_CHECKS only, and settles a company of that
                                                        name that one-verdict left (its tracker keys go)
python -I employer.py limit "<name>" <n> [<days>]      the employer's own stated limit on applications (example: "at
                                                        most 3 applications in 90 days" -> 3 90); once its jobs
                                                        submitted in those days reach it, collect_postings.py leaves
                                                        its other roles out and track.py sync holds them; without
                                                        <days> every sent job counts; 0 removes it
python -I employer.py one-verdict [--apply]             the person's one-time step (0.85.0, the new layout): each
                                                        company's verdict in jobs.json and the employer records'
                                                        become one, the records'. A dry run prints the counts, then
                                                        one line per employer it lists, names and verdict words only:
                                                        "held | Acme | tracker exclude | records allow" (the
                                                        tracker's exclude becomes a held exclusion), found again,
                                                        override (an override touches it: kept as before the merge,
                                                        nothing recorded, never settled by decide: the override out
                                                        of TRACKER_SETTINGS and one sync first), one entry, differ
                                                        (these two keep their tracker word until employer.py decide
                                                        settles them).
                                                        --apply: backups of both files, EMPLOYER_CHECKS, then
                                                        jobs.json; "merged 9; left 3 (listed above)". Run again: what
                                                        is left, or "nothing to merge". The old layout: one line
python -I employer.py checks-home [--apply]             the person's one-time step (0.121.0): the employer checks an
                                                        older track.py sync also wrote into jobs.json's companies get
                                                        their one home, EMPLOYER_CHECKS. A dry run prints the counts
                                                        (same, older: the records hold it, or as an earlier history
                                                        item; move: the records lack the category, or hold an unknown
                                                        where jobs.json holds a result; differ: the records keep their
                                                        dated check), then one line per company that moves or differs,
                                                        names, categories and status words only: "differ | Acme |
                                                        climate | jobs.json unknown | records clear".
                                                        --apply: the moving checks into EMPLOYER_CHECKS (dated the day
                                                        of the move: jobs.json kept no date), then every company's
                                                        checks out of jobs.json in one save; "moved 9; checks out of
                                                        41 companies". Run again: "nothing to move"
python -I employer.py repair-clear [--apply]            an israel or defence "clear" with no fact or source
                                                        becomes "unknown"; prints the counts, and with --apply writes them after a backup
python -I employer.py import-tracker                    fill EMPLOYER_CHECKS from an older {companies: [...]} tracker's
                                                        screening verdicts, hits and ties (adds, never overwrites)
python -I employer.py merge <report.json> [...] [--only-excluded] [--only-flagged] [--only-hits]
                             [--into <blacklist.json>]  for the plugin's developer: merge users' usage reports into
                                                        the shared data/blacklist.json (--only-hits: leave out
                                                        checks imported from an older tracker's weaker ties)
python -I employer.py merge --from-checks [--into <blacklist.json>]
                                                        for the plugin's developer: merge their own EMPLOYER_CHECKS
                                                        (every sourced finding, direct and indirect; never their
                                                        decisions) into the shared list
Categories: israel (a state category), defence, animal_cruelty, climate, sexism, human_rights, working_conditions,
sanctions, and the person's own filters ("custom": true in their EMPLOYER_RULES; another state has "state").
The summary file EMPLOYER_CHECKS keeps per employer the verdict, decisions and a status per category; the facts sit
in the employer's detail files (employerlib.py describes the layout). EMPLOYERS_DIR (job-search.env) is their folder.
Add --env <job-search.env> anywhere to pick the env file (merge needs none).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import expand_company, flat_jobs, load_settings  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        # UTF-8 (0.101.0): a name printed as "?" was copied on by the session and saved under the wrong name
        stream.reconfigure(encoding="utf-8", errors="replace")

args = sys.argv[1:]
env_arg = None
if "--env" in args:
    i = args.index("--env")
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_arg = args[i + 1]
    del args[i:i + 2]
for flag in ("--since", "--out", "--into"):
    if flag in args and args.index(flag) + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
group_flag = "--group" in args
args = [a for a in args if a != "--group"]
apply_flag = "--apply" in args
args = [a for a in args if a != "--apply"]
full_flag = "--full" in args
args = [a for a in args if a != "--full"]
not_flag = "--not" in args
args = [a for a in args if a != "--not"]
person_flag = "--person" in args
args = [a for a in args if a != "--person"]
quick_flag = "--quick" in args
args = [a for a in args if a != "--quick"]
brief_flag = "--brief" in args
args = [a for a in args if a != "--brief"]
record_flag = "--record" in args
args = [a for a in args if a != "--record"]
search_file = None
if "--file" in args:
    i = args.index("--file")
    if i + 1 >= len(args):
        sys.exit("--file takes a search file: employer.py check --file <search.json> --brief [--record]")
    search_file = args[i + 1]
    del args[i:i + 2]
IMPORTED_UNKNOWN = "imported from an older tracker: no fact or source recorded"
MAX_FACT = 500  # a fact merge takes from a report: import-tracker's cap
if not args or args[0] not in ("check", "record", "environment", "decide", "repair-clear", "import-tracker", "merge",
                               "alias", "split", "own", "recheck-running", "rules", "shared-update", "outgoing",
                               "limit", "one-verdict", "checks-home"):
    sys.exit(cli.usage(__doc__, __file__))
cmd = args[0]
# 0.101.0: an unknown option, or a word a command takes none of, is refused in one line, nothing written (seen:
# "check Acme --fulll" also checked an employer named "--fulll"; "decide Acme allow defence --grop" dropped it).
VALUE_FLAGS = ("--since", "--out", "--into", "--from")
OPTIONS = VALUE_FLAGS + ("--from-checks", "--only-excluded", "--only-flagged", "--only-hits")
words, skip = [], False
for a in args[1:]:
    if skip:
        skip = False
    elif a in VALUE_FLAGS:
        skip = True
    elif a.startswith("--") and a not in OPTIONS:
        sys.exit(f"unknown option {a}: employer.py --help lists them")
    elif not a.startswith("--"):
        words.append(a)
MOST_WORDS = {"rules": 0, "recheck-running": 0, "split": 0, "one-verdict": 0, "repair-clear": 0, "import-tracker": 0,
              "checks-home": 0, "outgoing": 0, "shared-update": 0, "decide": 3, "alias": 2}
if len(words) > MOST_WORDS.get(cmd, len(words)):
    sys.exit(f"unknown argument {words[MOST_WORDS[cmd]]!r}: employer.py --help lists what {cmd} takes")


def pairs(items):
    out = {}
    for item in items:
        if "=" not in item:
            sys.exit(f"expected key=value, got {item!r}")
        k, v = item.split("=", 1)
        out[k] = v
    return out


def merge(reports, into, only_excluded, only_flagged, only_hits):
    data = el.employers_of(el.load_json(into, {"employers": []}), [])
    data["_about"] = ("The shared employer blacklist of the cenk-jobs plugin: per employer and category, a sourced "
                      "check (flagged, or clear when someone checked and found nothing). Built from users' usage "
                      "reports by employer.py merge; it holds no person's data. A flagged check needs its source. An "
                      "'environment' block holds what employee reviews say (rating, number of reviews, complaint "
                      "topics, source, date); it never decides anything.")
    data["categories"] = list(el.CATEGORIES)
    added = changed = 0
    missing = [p for p in reports if not isinstance(p, dict) and not os.path.isfile(p)]
    if missing:
        sys.exit(f"no such file: {missing[0]}: nothing merged")
    for path in reports:
        report = path if isinstance(path, dict) else el.load_json(path, {})
        for emp in report.get("employers") or []:
            if not (isinstance(emp, dict) and isinstance(emp.get("name"), str) and emp["name"].strip()):
                continue  # a report is foreign text: an employer with no name is left out
            if only_excluded and emp.get("verdict") != "exclude":
                continue
            given = emp.get("checks") if isinstance(emp.get("checks"), dict) else {}
            # shareable: the rules valid_shared applies when the list is taken in (a later "undecided" one would
            # replace a direct finding for everybody), the level stated, never assumed direct.
            checks = {c: dict(k, fact=str(k["fact"])[:MAX_FACT]) if k.get("fact") else k for c, k in given.items()
                      if shareable(c, k)
                      and (not only_flagged or k.get("status") == "flagged")
                      and (not only_hits or k.get("basis", "hit") == "hit")}
            # A filter on the checks asks for those checks only, so it leaves the employee reviews out too.
            environment = None
            if emp.get("environment") and not (only_flagged or only_hits):
                try:
                    environment = el.environment_from_report(emp["environment"])
                except (ValueError, TypeError, AttributeError) as problem:
                    print(f"left out the employee reviews of {emp['name']}: {problem}")
            if not checks and not environment:
                continue
            _, entry = el.find_entry(data["employers"], emp["name"])
            if entry is None:
                entry = {"name": emp["name"], "aliases": [], "checks": {}, "reports": 0}
                data["employers"].append(entry)
                added += 1
            entry["reports"] = entry.get("reports", 0) + 1
            for cat, new in checks.items():
                new = shared_fields(new)
                old = entry["checks"].get(cat)
                if not old:
                    entry["checks"][cat] = new
                elif new.get("quick") and not old.get("quick"):
                    continue  # a quick check never replaces a full screen's result, whatever its level or date
                elif old.get("quick") and not new.get("quick"):
                    entry["checks"][cat] = new  # and the mirror: one result for one set of reports, in any order
                elif new["status"] == "flagged" and old["status"] == "clear":
                    entry["checks"][cat] = new
                elif new["status"] == "flagged" and old.get("level") != "direct" and new.get("level") == "direct":
                    # A direct finding wins whatever its date, with the later date of the two: one result for one
                    # set of reports, in any order.
                    entry["checks"][cat] = dict(new, checked=max(new.get("checked", ""), old.get("checked", "")))
                elif new["status"] == old["status"] and new.get("checked", "") > old.get("checked", ""):
                    # A newer finding replaces the older one, but never a direct one by one that is not: the date
                    # alone is refreshed, as for a clear one.
                    keep = new["status"] == "clear" or (old.get("level") == "direct" and new.get("level") != "direct")
                    entry["checks"][cat] = dict(old, checked=new["checked"]) if keep else new
                elif new["status"] == "clear" and old["status"] == "flagged":
                    old["clear_reports"] = old.get("clear_reports", 0) + 1
                else:
                    continue
                changed += 1
            if environment and el.environment_rank(environment) > el.environment_rank(entry.get("environment") or {}):
                entry["environment"] = environment
                changed += 1
            entry["updated"] = el.today()
    data["employers"].sort(key=lambda e: e["name"].lower())
    data["updated"] = el.today()
    el.save_json(into, data)
    print(f"{into}: {len(data['employers'])} employers ({added} new), {changed} category checks added or changed")


def masker(person_env):
    """(the usage report's mask, a function that takes a check through it: usage.unnamed) for what leaves the folder
    (outgoing, merge --from-checks): the name, contact lines, accounts, REDACT_FILE, emails, phones, profile links;
    seen: a fact naming the developer, 6 Nov 2026. SystemExit when no name is known: nothing may leave unmasked."""
    import usage
    mask = usage.masker(person_env)
    return mask, lambda check: usage.unnamed(check, mask)


def shareable(cat, check):
    """Whether a check may go to the shared list, the one test of merge and outgoing (0.101.0: outgoing counted
    checks merge then dropped): a shared category, flagged with its source link and a stated, settled level (never
    assumed direct; an "undecided" one is one person's open question), or clear; a "checked" date, not in the
    future."""
    return isinstance(check, dict) and el.valid_shared(cat, check) \
        and (check["status"] == "clear" or check.get("level") in el.LEVELS) \
        and isinstance(check.get("checked"), str) and bool(el.DATE.fullmatch(check["checked"])) \
        and check["checked"] <= el.today()


def shared_fields(check):
    """A check's fields that go to the shared list: SHARED_FIELDS that hold a value, a level only on a flagged one
    (0.101.0: a clear check with "level" was a new finding to every reader)."""
    return {k: check[k] for k in el.SHARED_FIELDS if check.get(k) and (k != "level" or check["status"] == "flagged")}


def brief(views):
    """check --brief: one line for each employer that is exclude, a possible match or due a recheck, then the counts.
    Every verdict is check_view's, as check prints it. Returns the excluded views. Example: "Acme Defence | exclude |
    exclude: Defence (direct): ..." and "checked 25: 1 exclude, 1 possible, 2 recheck, 9 never checked"."""
    excluded, counts = [], {"exclude": 0, "possible": 0, "recheck": 0}
    plain = lambda text: str(text).replace(" | ", " / ")  # noqa: E731
    for v in views:
        if v["verdict"] == "exclude":
            excluded.append(v)
            counts["exclude"] += 1
            print(f"{plain(v['name'])} | exclude | " + plain("; ".join(v["reasons"]))[:200])
            continue
        kinds, why = [], []
        if v["possible"]:
            kinds.append("possible")
            why.append("may be " + ", ".join(f"{p['name']} ({p['verdict'] or 'no verdict'})" for p in v["possible"])
                       + ": employer.py alias or alias --not")
        if v["recheck"]:
            kinds.append("recheck")
            why.append("second check due: " + ", ".join(v["recheck"]))
        for k in kinds:
            counts[k] += 1
        if kinds:
            print(f"{plain(v['name'])} | {', '.join(kinds)} | " + plain("; ".join(why))[:240])
    never = sum(1 for v in views if v["never_checked"])
    print(f"checked {len(views)}: {counts['exclude']} exclude, {counts['possible']} possible, {counts['recheck']} "
          f"recheck, {never} never checked")
    return excluded


def record_excluded(env, excluded, jobs_of, rule_set):
    """check --brief --record: each excluded employer's jobs of the search file become "excluded" with the note
    el.exclusion_note gives and the reason code employer-excluded beside it, by track.py end --file (one tracker write,
    0.67.0; set --file before). A job already excluded with that note, sent, or ended is left as it is, so a second
    run writes nothing."""
    import subprocess
    import tempfile
    from trackerlib import CAPS, ENDED_STATUS, shorten
    st = jobstore.open(env, read="record")
    note_field = st.note_key
    rows = {str(j.get("id")): j for j in st.jobs("all")}  # an ended job counts as "same", never "absent"
    lines, same, absent = [], 0, 0
    for v in excluded:
        whole = el.exclusion_note(v, rule_set)
        note = shorten(whole, CAPS["note"])  # this script's own sentence, to the note's cap (0.68.0)
        for job_id in jobs_of.get(v["name"], []):
            row = rows.get(job_id)
            if row is None:
                absent += 1
            elif row.get("status") == "excluded" and row.get(note_field, "") in (note, whole):
                same += 1
            elif row.get("status") not in ("submitted",) + ENDED_STATUS:
                lines.append(f"{job_id}\temployer-excluded\t\t{note}\n")
            else:
                same += 1
    if lines:
        fd, batch = tempfile.mkstemp(suffix=".tsv", prefix="excluded-", dir=jobstore.records_dir(env))
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(lines))
        try:
            # -X utf8: a child under -I writes the console's code page otherwise (cp1252), which UTF-8 cannot read.
            res = subprocess.run(cli.child(os.path.join(os.path.dirname(os.path.abspath(__file__)), "track.py"), "end",
                                           "--file", batch, "--env", env.file),
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
        finally:
            os.remove(batch)
        if res.stdout is None:
            sys.exit("track.py end --file failed: its output could not be read")
        # A line track.py left out (an id on two rows) is said and not counted as recorded (0.67.0); a file of only
        # such lines is no failure.
        refused = [x for x in res.stdout.splitlines() if ", not changed: " in x]
        if res.returncode and not (refused and "no line could be written" in (res.stderr or "")):
            sys.exit(f"track.py end --file failed: {(res.stderr or '').strip()[-300:]}")
        for line in refused:
            print(line)
    written = len(lines) - len(refused) if lines else 0
    print(f"recorded excluded: {written} job{'s' if written != 1 else ''} of {len(excluded)} employer"
          f"{'s' if len(excluded) != 1 else ''} (track.py end --file); {same} already so or sent or ended"
          + (f"; {absent} not in the tracker" if absent else "")
          + (f"; {len(refused)} not changed (named above)" if lines and refused else ""))


if cmd == "merge":
    rest = [a for a in args[1:] if not a.startswith("--")]
    into = el.BLACKLIST
    if "--into" in args:
        into = args[args.index("--into") + 1]
        rest.remove(into)
    if "--from-checks" in args:
        # The developer's own checks, shaped like a usage report: the checks only, never their decisions.
        dev_env = jsenv.load(env_arg, __file__)
        mask, unnamed = masker(dev_env)
        import usage
        own = [(name, entry, {c: unnamed(k) for c, k in (entry.get("checks") or {}).items() if isinstance(k, dict)})
               for name, entry in el.merged_entries(dev_env) if mask(name) == name]
        private = sum(1 for _, _, checks in own for k in checks.values() if k is None)
        if private:
            print(f"{private} checks left out: the source link holds private text")
        rest.append({"employers": [{"name": name, "verdict": el.shared_verdict(dev_env, name, entry),
                                    "checks": {c: k for c, k in checks.items() if k is not None},
                                    "environment": usage.scrub(entry.get("environment"), mask)}
                                   for name, entry, checks in own]})
    if not rest:
        sys.exit("merge needs at least one report file, or --from-checks")
    merge(rest, into, "--only-excluded" in args, "--only-flagged" in args, "--only-hits" in args)
    sys.exit(0)

env = jsenv.load(env_arg, __file__)
if cmd == "check":
    rule_set, employers = el.check_inputs(env)  # the summary, read once for every name (the collector's stage a too)
    names, jobs_of = list(args[1:]), {}
    if not names and not search_file:  # 0.88.0: no name printed [], which reads as "nothing found"
        sys.exit(cli.usage(__doc__, __file__))
    if search_file:
        try:
            with open(search_file, encoding="utf-8-sig") as fh:  # a BOM is read (0.81.1: "not a search file")
                found = json.load(fh).get("companies")
        except (OSError, ValueError, AttributeError) as problem:
            sys.exit(f"--file: {search_file} is not a search file ({type(problem).__name__})")
        if found is not None and not isinstance(found, list):  # a text or an object: no search file (0.81.1)
            sys.exit(f"--file: {search_file} is not a search file (companies is no list)")
        for c in found or []:
            if not isinstance(c, dict):
                continue
            name = str(c.get("name") or "").strip()
            if name:
                jobs_of.setdefault(name, []).extend(str(j.get("id")) for j in c.get("jobs") or []
                                                    if isinstance(j, dict) and j.get("id"))
        names += [n for n in jobs_of if n not in names]
    names = list(dict.fromkeys(names))
    if record_flag and not (brief_flag and search_file):
        sys.exit("--record goes with --file and --brief: employer.py check --file <search.json> --brief --record")
    views_ = [el.check_view(env, name, rule_set, full_flag, employers) for name in names]
    if not brief_flag:
        print(json.dumps(views_, ensure_ascii=False, indent=1))
        sys.exit(0)
    excluded = brief(views_)
    if record_flag:
        record_excluded(env, excluded, jobs_of, rule_set)
elif cmd == "rules":
    print(json.dumps(el.rules(env), ensure_ascii=False, indent=1))
    for cat, why in el.left_out(env):  # on stderr: the workflow reads stdout as JSON
        print(f"left out: category {cat}: {why}; it checks nothing", file=sys.stderr)
elif cmd == "shared-update":
    if "--from" in args and args.index("--from") + 1 >= len(args):
        sys.exit("--from needs a file: employer.py shared-update --from <blacklist.json> [--apply]")
    source = args[args.index("--from") + 1] if "--from" in args else ""
    if source and not os.path.isfile(source):
        sys.exit(f"no such file: {source}")
    out = el.shared_update(env, el.employers_of(el.load_json(source, {"employers": []}), []) if source else None,
                           apply_flag)
    if out["first"]:
        print("first time: the shared list's fingerprints are " + ("saved; updates start with its next version"
                                                                  if apply_flag else "not saved yet (dry run): add --apply"))
    elif out["unchanged"]:
        print("the shared list is the version you took in last: nothing to do")
    else:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        print("dry run: nothing written; add --apply" if not apply_flag else
              f"{len(out['updated'])} updated, {len(out['ask'])} to ask; the fingerprints are saved")
elif cmd == "own":
    if len(args) < 4:
        sys.exit(cli.usage(__doc__, __file__))
    if args[2] not in el.categories(env):
        sys.exit(f"category must be one of {', '.join(el.categories(env))}")
    check = el.set_own(env, args[1], args[2], args[3], pairs(args[4:]).get("why", ""))
    print(args[1], args[2], "found", check["level"], "-> for the person", check["own_level"])
elif cmd == "recheck-running":
    st = jobstore.open(env, missing={"tracker": {}}, unset={"tracker": {}})  # unset or missing: {}, as load_json
    rows = el.recheck_running(env, st.jobs(), st.pipeline())
    print(json.dumps(rows, ensure_ascii=False, indent=1) if rows else "nothing moved: no running application needs the person")
elif cmd == "alias":
    if len(args) != 3:
        sys.exit(cli.usage(__doc__, __file__))
    if not_flag:
        n = el.not_same(env, args[1], args[2])
        print(f"{args[1]} and {args[2]} are different employers: {n} key pair(s) recorded in names.json")
    else:
        name, added = el.alias(env, args[1], args[2])
        print(f"{args[2]} now finds {name} (keys: {', '.join(added)})")
elif cmd == "split":
    path = env.path("EMPLOYER_CHECKS")
    data, base = recordlib.load_or_exit(env, "employer-checks", {"employers": {}})
    el.employers_of(data, {})
    summaries, files, names, pairs, st = el.plan_split(env, data)
    if not st["moved"]:
        print(f"nothing to split: {st['entries']} entries, none with checks or an environment left in the summary")
        sys.exit(0)
    print(f"{st['moved']} of {st['entries']} entries to split into {st['files']} files "
          f"({st['detail_bytes']} bytes); {os.path.basename(path)} {st['before_bytes']} -> {st['after_bytes']} bytes; "
          f"names.json {st['keys']} keys ({st['collisions']} shared by two entries, first entry wins)")
    if not apply_flag:
        print("dry run: nothing written; add --apply to split")
        sys.exit(0)
    backup = el.apply_split(env, path, data, base)
    print(f"split; every entry proved equal to its original; backup {backup}")
elif cmd == "record":
    if len(args) < 4:
        sys.exit(cli.usage(__doc__, __file__))
    name, cat, status = args[1], args[2], args[3]
    extra = pairs(args[4:])
    if status not in el.STATUSES:
        sys.exit(f"status must be one of {', '.join(el.STATUSES)}")
    if status == "flagged" and not extra.get("source"):
        sys.exit("a flagged check needs source=<url>")
    if extra.get("source") and not el.SOURCE_URL.fullmatch(extra["source"]):
        sys.exit("source= takes a link: http(s)://...")  # outgoing shares it: never a word in its place
    if status == "flagged" and not extra.get("level"):
        # Never a silent "direct": that would exclude an employer on a level nobody judged.
        sys.exit(f"a flagged check needs level=<{'|'.join(el.FOUND_LEVELS)}>; undecided asks the person and holds "
                 "nothing up")
    level = extra.get("level", "")
    if level and level not in el.FOUND_LEVELS:
        sys.exit(f"level must be one of {', '.join(el.FOUND_LEVELS)}")
    level = level if status == "flagged" else ""  # 0.101.0: a level belongs to a finding; never "direct" on a clear
    entry = el.record(env, name, {cat: {"status": status, "level": level, "fact": extra.get("fact", ""),
                                        "source_url": extra.get("source", ""), "quick": True if quick_flag else None}},
                      person=person_flag)
    held = (entry.get("checks") or {}).get(cat) or {}
    if held.get("status") != status:  # an unknown never replaces a result found earlier
        print(f"kept: {name} has a {cat} result already ({held.get('status')}): nothing written for it")
        sys.exit(0)
    print(name, cat, status, *([level] if level else []),
          "(the person's own: a shared-list update asks first)" if person_flag else "",
          "(from a quick check)" if quick_flag else "")
elif cmd == "outgoing":
    since = args[args.index("--since") + 1] if "--since" in args else ""
    if since and not re.fullmatch(r"\d{4}-\d\d-\d\d", since):
        sys.exit("--since takes a date: YYYY-MM-DD")
    if "--out" not in args and not el.employers_dir(env):
        sys.exit("outgoing: EMPLOYER_CHECKS is not set in job-search.env")
    out_path = os.path.abspath(args[args.index("--out") + 1] if "--out" in args else
                               os.path.join(el.employers_dir(env), f"outgoing-{el.today()}.json"))
    mask, unnamed = masker(env)
    report, counts, quick, named = {"employers": []}, {}, 0, 0
    for name, entry in sorted(el.merged_entries(env, ("checks",)), key=lambda x: x[0].lower()):
        # Findings only, as merge takes them (shareable): flagged, sourced, a stated level, dated; never a decision
        # or a second check. One whose source link holds private text, or an employer named after the person, stays home.
        if mask(name) != name:
            continue
        found = {c: unnamed(shared_fields(k)) for c, k in (entry.get("checks") or {}).items()
                 if shareable(c, k) and k["status"] == "flagged" and k["checked"] >= since}
        named += sum(1 for k in found.values() if k is None)
        checks = {c: k for c, k in found.items() if k is not None}
        if not checks:
            continue
        report["employers"].append({"name": name, "checks": checks})
        for c, k in checks.items():
            counts[c] = counts.get(c, 0) + 1
            quick += bool(k.get("quick"))
    el.save_json(out_path, report)
    print(f"{out_path}: {len(report['employers'])} employers, {sum(counts.values())} findings ("
          + ", ".join(f"{c} {n}" for c, n in sorted(counts.items())) + f"), {quick} from a quick check"
          + (f"; {named} left out: the source link holds private text" if named else ""))
elif cmd == "environment":
    if len(args) < 3:
        sys.exit(cli.usage(__doc__, __file__))
    extra = pairs(args[2:])
    try:
        finding = el.environment_finding(extra.get("reviews", ""), extra.get("rating"), extra.get("scale", 5),
                                         extra.get("complaints", ""), extra.get("source", ""))
    except ValueError as problem:
        sys.exit(str(problem))
    entry = el.record(env, args[1], environment=finding)
    print(args[1], json.dumps(entry["environment"], ensure_ascii=False))
    if not finding.get("reviews") and entry["environment"].get("reviews"):
        print("kept the saved rating: reviews=0 never replaces one")
elif cmd == "decide":
    if len(args) < 3 or args[2] not in el.DECISIONS:
        sys.exit(cli.usage(__doc__, __file__))
    category = args[3] if len(args) > 3 else None
    if category and category not in el.categories(env):
        sys.exit(f"category must be one of {', '.join(el.categories(env))}")
    # An older {companies: [...]} tracker keeps a verdict per company: the person's decision replaces it there. A decision
    # on one category: "exclude" still excludes the employer; "allow" replaces only a "discuss", since another category
    # may still exclude it. The new layout (0.79.0): the form's companies, written into jobs.json's employers part.
    # Read before the decision is written (0.83.0: a broken tracker ended the call after EMPLOYER_CHECKS was written).
    written = jobstore.open(env, write="employer.py")
    tracker = written.tracker()
    one = written.one_verdict()  # 0.85.0: a merged folder (employer.py one-verdict): the decision is the records' alone
    # 0.85.0: the decision alone; a category exclude and a later allow of it cancel out (the owner's answer)
    el.record(env, args[1], verdict=args[2], decided=True, category=category, group=group_flag)
    # A {jobs} tracker holds no company; nor does the new layout's twin of one, whose jobs.json has no employers part
    # (0.79.0: its form's companies have no place for a verdict).
    held = tracker.get("companies", []) if written.company_shape or "jobs" in tracker else []
    # On a merged folder every company of that name that still holds a tracker word (unmerged) is settled by the
    # decision, each in one line: its tracker keys go, through the one helper (el.drop_tracker_keys). A company an
    # override touches is never settled: its keys stay, one line. A tracker exclude goes by the one rule
    # (el.may_take_out): its own cause kept as a standing held, or this command's own lifting category allow, or a
    # whole decision; under their whole allow only a whole decision settles it. An older label's word (verifying)
    # stays under a category allow, as before.
    settled = False
    settings_ = load_settings(env).get("sync") if one else None
    settings_ = settings_ if isinstance(settings_, dict) else {}
    for company in held if one else []:
        old = company.get("verdict")
        if "verdict" not in company or not el.same(company.get("name") or "", args[1]):
            continue
        name, rule_set = company["name"], el.rules(env)
        if category and old not in el.ATTACHED_WORDS + ("exclude", None, ""):
            # 0.85.0: an older label's word (verifying, incomplete, uncertain: none of el.ATTACHED_WORDS) is
            # settled by the person's whole decision only; no category decision, in either direction, takes its keys
            # out; the records hold the decision alone (sync attaches nothing while they say exclude).
            print(f"one verdict: {name}: kept in jobs.json as {old}: only a decision on the whole employer settles it "
                  f"(employer.py decide \"{name}\" <exclude|allow>)")
            continue
        touched = el.override_touched(company, settings_.get("verdict_overrides"), settings_.get("exclude_overrides"))
        why = ""
        if old == "exclude" and not touched:
            # The one rule (el.may_take_out), with this decision in the records already; a held it gives
            # stands (none that would be lifted at once is written); the helper's guard asks the records again.
            out, found, why = el.may_take_out(env, rule_set, name, company, "tracker", (args[2], category))
            if found:
                el.record(env, name, verdict="exclude", held=found)
            if not out:
                records = el.check_view(env, name, rule_set)["verdict"]
                print(f"one verdict: {name}: kept in jobs.json as exclude (the records say {records}): a decision on "
                      f"one category does not lift it; employer.py decide \"{name}\" allow or exclude settles it")
                continue
        line = el.drop_tracker_keys(env, company, why, touched, (args[2], category))
        if line:
            print(line)
            continue
        settled = True
        print(f"one verdict: {name}: settled by this decision (its tracker word {el.word_of(old)} taken out of "
              "jobs.json)")
    if settled:
        written.save()
    for company in held if not one else []:
        old = company.get("verdict")
        replaces = old != args[2] and (not category or args[2] == "exclude" or old == "discuss")
        if replaces and el.same(company.get("name") or "", args[1]):
            company["verdict"] = args[2]
            company["decided"] = {"date": el.today(), **({"category": category} if category else {})}
            written.save()
            break
    print(args[1], "->", args[2])
    # The decision is saved now, so recheck-running sees no move: the running applications are named here instead.
    if args[2] == "exclude":
        pipeline = jobstore.open(env).pipeline()  # unset or missing: {}
        decided, decided_entry = el.find_own(env, args[1])
        rule_set = el.rules(env)
        for company, jobs_of in sorted(el.running(flat_jobs(tracker), pipeline).items(), key=lambda kv: kv[0] or ""):
            # Every running application this decision now excludes: the same employer by any name, an alias of it
            # (names.json), or a unit of it when it is a group, unless the unit's own decision allows it.
            ours = el.same(company, args[1]) or (company and el.find_own(env, company)[0] == decided) or \
                (company and (decided_entry or {}).get("group") and el.covered_by(company, [decided]))
            if ours and el.excluding(env, company, rule_set):
                for j in jobs_of:
                    print(f"running: {j.get('id', '')} | {j.get('title', '')} | sent {j.get('applied') or '?'} | "
                          f"stage {el.pipeline_row(pipeline, j.get('id')).get('stage', 'sent')}")
elif cmd == "limit":
    if len(args) not in (3, 4) or not all(a.isdigit() for a in args[2:]):
        sys.exit('limit "<name>" <n> [<days>]: numbers; n = 0 removes the limit')
    days = int(args[3]) if len(args) == 4 and int(args[3]) else None
    every = jobstore.open(env, read="record").jobs("all")  # read first: a broken tracker writes nothing (0.83.0)
    el.record(env, args[1], limit=int(args[2]), limit_days=days)
    print(args[1], "->", (f"at most {args[2]} applications" + (f" in {days} days" if days else ""))
          if int(args[2]) else "no limit")
    reached = el.at_limit(env, every)  # an ended application counts too
    if el.limit_hit(args[1], reached):
        print("reached:", el.limit_hit(args[1], reached), "- its other roles are left out")
elif cmd == "one-verdict":
    # 0.85.0: the tracker's verdict and the records' become one, the records'. Read both first: a fault ends in one
    # line, nothing written. Then (apply) the backups, EMPLOYER_CHECKS in one save (each held exclusion, the marker;
    # nothing for an override), then jobs.json in one save (the merged companies' tracker keys out, through
    # el.drop_tracker_keys). A cut between the two saves leaves each company its tracker word: every reader gives what
    # it gave before.
    if not env.get("EMPLOYER_CHECKS"):
        sys.exit("one-verdict: EMPLOYER_CHECKS is not set in job-search.env: nothing written")
    st = jobstore.open(env, write="employer.py")
    if st.layout == "old":
        sys.exit("one-verdict: this folder is on the old layout (TRACKER): migrate it first (migrate_records.py); "
                 "nothing written")
    if not st.company_shape:
        sys.exit(f"one-verdict: {recordlib.shown(env, jobstore.jobs_path(env))} holds no employers part (the twin of "
                 "a {jobs} tracker): no company verdict to merge; nothing written")
    form = st.tracker()
    marked = st.one_verdict()  # jobs.json's marker; one EMPLOYER_CHECKS lacks: its one line, exit 1
    data, base = recordlib.load_or_exit(env, "employer-checks", {"employers": {}})
    el.employers_of(data, {}).setdefault("employers", {})
    sync_settings = load_settings(env).get("sync")
    sync_settings = sync_settings if isinstance(sync_settings, dict) else {}
    fault = el.override_fault(sync_settings.get("verdict_overrides", {}))  # as track.py sync checks them
    if fault:
        sys.exit(f"one-verdict: {fault}")
    companies = [c for c in form.get("companies") or [] if isinstance(c, dict)]
    rows = el.one_verdict_plan(env, companies, sync_settings.get("verdict_overrides"),
                               sync_settings.get("exclude_overrides"), marked)
    print("\n".join(el.one_verdict_lines(rows, companies, marked)))
    writes = [r for r in rows if r["held"] or r["decide"]]
    drops = {n for r in rows if r["drop"] for n in r["names"]}
    left = sum(len(r["names"]) for r in rows if r["kind"] in ("override", "one entry", "differ"))
    if marked and not writes and not drops:
        print("nothing to merge")
        sys.exit(0)
    if not apply_flag:
        print("dry run: nothing written; add --apply")
        sys.exit(0)
    path = env.path("EMPLOYER_CHECKS")
    backups = []

    def backup():
        backups.extend(el.backup_checks(p, "one-verdict") for p in (path, jobstore.jobs_path(env)) if os.path.isfile(p))
    # 0.101.0: EMPLOYER_CHECKS' part as one step under its lock: its base checked, each entry read and merged there,
    # and every employer file written only after the summary's checks passed (el.save_entries).
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):
        recordlib.check_base(env, "employer-checks", base)
        st.ready()
        staged, changed, day = {}, [], el.today()
        for r in writes:
            for name, verdict in list(r["held"].items()) + list(r["decide"].items()):
                found, summary, how, _ = el.own_match(env, name, data["employers"])
                if how != "exact":  # a unit a group covers gets its own entry, as el.record writes one
                    found, summary = None, None
                key = found or name
                # Another name of an employer staged a moment ago: that entry, not the one on disk
                entry = staged.get(key) or (el.expand_entry(env, summary, el.SCOPES) if summary else {})
                if isinstance(verdict, dict):
                    # One written a moment ago for another name of this employer is widened, not
                    # replaced; each kind apart (el.merge_held)
                    held = el.merge_held(entry.get("held") if isinstance(entry.get("held"), dict) else None, verdict)
                    entry.update(held=held, verdict="exclude", verdict_date=day)
                else:
                    entry.setdefault("decisions", []).append({"date": day, "verdict": verdict})
                    entry.update(opinion=day, verdict=verdict, verdict_date=day)
                staged[key] = entry
                data["employers"].setdefault(key, {})  # a new entry: the next name of it matches it exactly
                changed.append(key)
        unmarked = not el.one_verdict(env)
        if unmarked:
            data["one_verdict"] = day  # EMPLOYER_CHECKS' marker first: jobs.json's comes with the keys it stands for
        if staged or unmarked:
            el.save_entries(env, data, base, staged, changed, first=backup)
        else:
            backup()
    # The one helper takes the keys out: it keeps them, with one line, for a company an override touches and
    # where its guard (an excluded company: the person's whole exclude or a standing held) does not let it through.
    why = {n: r.get("why", "") for r in rows for n in r["names"]}
    for company in companies:
        name = company.get("name", "")
        if name in drops:
            line = el.drop_tracker_keys(env, company, why.get(name, ""),
                                        el.override_touched(company, sync_settings.get("verdict_overrides"),
                                                            sync_settings.get("exclude_overrides")))
            if line:
                print(line)
                drops.discard(name)
    if drops or not marked:
        if not marked:
            st.mark_one_verdict(day)  # the same save that takes the tracker keys out
        st.save()
    print("backups: " + ", ".join(recordlib.shown(env, b) for b in backups))
    print(f"merged {len(drops)}; left {left} (listed above)")
elif cmd == "checks-home":
    # 0.121.0: the companies' checks in jobs.json (an older sync wrote them beside EMPLOYER_CHECKS, undated, read by
    # nothing) get one home. Both read first: a fault ends in one line, nothing written. Then (apply) EMPLOYER_CHECKS
    # takes the checks it lacks (el.record: one employer at a time, under its lock), then jobs.json drops every
    # company's checks in one save. A cut between the two leaves the checks in both places: a second run finds them
    # same and only drops them.
    if not env.get("EMPLOYER_CHECKS"):
        sys.exit("checks-home: EMPLOYER_CHECKS is not set in job-search.env: the checks have no other home; "
                 "nothing written")
    st = jobstore.open(env, write="employer.py")
    if not st.company_shape:
        sys.exit(f"checks-home: {recordlib.shown(env, jobstore.jobs_path(env))} holds no employers part: no company "
                 "checks to move; nothing written")
    form = st.tracker()
    companies = [c for c in form.get("companies") or [] if isinstance(c, dict) and "checks" in c]
    data, base = recordlib.load_or_exit(env, "employer-checks", {"employers": {}})
    el.employers_of(data, {}).setdefault("employers", {})
    if not companies:
        print("nothing to move: no company in jobs.json holds checks")
        sys.exit(0)
    rows = el.checks_home_plan(env, companies, data["employers"])
    print("\n".join(el.checks_home_lines(rows)))
    if not apply_flag:
        print("dry run: nothing written; add --apply")
        sys.exit(0)
    moved = 0
    for r in rows:
        if r["add"]:
            el.record(env, r["name"], r["add"])
            moved += len(r["add"])
    st.ready()
    for company in companies:
        company.pop("checks", None)
    st.save()
    print(f"moved {moved}; checks out of {len(companies)} companies")
elif cmd == "repair-clear":
    path = env.path("EMPLOYER_CHECKS")
    data, base = recordlib.load_or_exit(env, "employer-checks", {"employers": {}})
    el.employers_of(data, {})
    counts, employers, changed = {}, set(), {}
    for name, summary in data.get("employers", {}).items():
        # a split entry whose status map shows no clear israel or defence check needs no detail file opened
        if summary.get("details") and not any((summary.get("status") or {}).get(c) == "clear" for c in ("israel", "defence")):
            continue
        entry = el.expand_entry(env, summary, ("checks", "environment", "history"))
        for cat in ("israel", "defence"):  # the only categories the older import-tracker wrote as "clear"
            check = (entry.get("checks") or {}).get(cat) or {}
            if check.get("status") == "clear" and not check.get("fact") and not check.get("source_url"):
                counts[cat] = counts.get(cat, 0) + 1
                employers.add(name)
                check.update(status="unknown", fact="no fact or source was recorded for this check")
                changed[name] = entry
    print(f"{len(employers)} employers;", ", ".join(f"{c}: {n}" for c, n in sorted(counts.items())) or "nothing to repair")
    if apply_flag and employers:
        el.apply_repair(env, path, data, changed, base)
        print("written, with a backup beside it")
elif cmd == "import-tracker":
    tracker = jobstore.open(env, missing={"tracker": {}}).tracker()
    if "companies" not in tracker:
        sys.exit("import-tracker reads the older {companies: [...]} tracker, which this TRACKER is not")
    have = el.checks_file(env).get("employers", {})
    imported = 0
    for company in tracker["companies"]:
        verdict = company.get("verdict")
        if verdict not in ("exclude", "allow", "clear"):
            continue
        company = expand_company(env.path("TRACKER"), company)  # a split tracker keeps hits and ties in a detail file
        found = {}
        # basis "hit": a finding the earlier screen judged exclusion-level; "tie": one of its weaker ties.
        hits = [(h.get("criterion", ""), h.get("finding", ""), h.get("source_url", ""), "hit")
                for h in company.get("hits") or []]
        ties = [("", t, "", "tie") for k, v in company.items() if k.startswith("ties") for t in (v or [])]
        for criterion, finding, source, basis in hits + ties:
            if not criterion and el.NOT_A_FLAG.search(finding[:80]):
                continue
            cat, level = el.classify(criterion, finding)
            if not cat:
                continue
            if not source:
                urls = [w for w in finding.split() if w.startswith("http")]
                source = urls[0].rstrip(",;.)") if urls else ""
            if not source:
                continue
            old = found.get(cat)
            # A hit beats a tie, and then a direct finding an indirect one.
            rank = (basis == "hit", level == "direct")
            if old and (old["basis"] == "hit", old["level"] == "direct") >= rank:
                continue
            found[cat] = {"status": "flagged", "level": level, "fact": finding[:500], "source_url": source,
                          "basis": basis}
        for cat in ("israel", "defence"):  # the earlier screening kept no fact or source for these: nobody can tell
            found.setdefault(cat, {"status": "unknown", "fact": IMPORTED_UNKNOWN})
        _, own, how, _ = el.own_match(env, company["name"], have)
        own = own if how == "exact" else None  # a covering group's entry is not this employer's
        new = {c: k for c, k in found.items() if c not in el.entry_checks(env, own or {})}
        if new:
            # Adds, never overwrites: a saved entry keeps its verdict; read again, so a second spelling of one
            # employer ("Acme", "Acme GmbH") sees what the first one wrote.
            el.record(env, company["name"], new,
                      verdict=None if own else ("exclude" if verdict == "exclude" else "allow"))
            have = el.checks_file(env).get("employers", {})
            imported += 1
    print(f"imported checks for {imported} employers into {env.path('EMPLOYER_CHECKS')}")
