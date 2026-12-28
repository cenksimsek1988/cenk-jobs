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
python -I employer.py alias "<saved name>" "<other name>"   the other name finds the saved employer from now on
                                                        (its keys go into names.json); refused when one of its
                                                        keys already points to another employer
python -I employer.py alias --not "<a>" "<b>"           a and b are different employers: never offered again
python -I employer.py record "<name>" <category> <flagged|clear|unknown> [level=direct|indirect|undecided]
                             [fact="..."] [source=<url>] [--person] [--quick]
                                                        write one category result (a flagged one needs source= and
                                                        level=; undecided: a detailed search could not settle the
                                                        level, so the person is asked and nothing waits);
                                                        --person: the person stated it themselves, so the employer
                                                        has their opinion and a shared-list update asks first;
                                                        --quick: found by a quick check (at most 2 searches), not a
                                                        full screen: saved as "quick": true, shared as such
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
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employerlib as el  # noqa: E402
import jobs  # noqa: E402
import jobstore  # noqa: E402
import model  # noqa: E402
import store  # noqa: E402
import jsenv  # noqa: E402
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
group_flag = "--group" in args
args = [a for a in args if a != "--group"]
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
if not args or args[0] not in ("check", "record", "environment", "decide", "alias", "own", "recheck-running", "rules",
                               "limit"):
    sys.exit(cli.usage(__doc__, __file__))
cmd = args[0]
# 0.101.0: an unknown option, or a word a command takes none of, is refused in one line, nothing written (seen:
# "check Acme --fulll" also checked an employer named "--fulll"; "decide Acme allow defence --grop" dropped it).
MOST_WORDS = {"rules": 0, "recheck-running": 0, "decide": 3, "alias": 2}
unknown = [a for a in args[1:] if a.startswith("--")]
if unknown:
    sys.exit(f"unknown option {unknown[0]}: employer.py --help lists them")
if len(args) - 1 > MOST_WORDS.get(cmd, len(args)):
    sys.exit(f"unknown argument {args[1 + MOST_WORDS[cmd]]!r}: employer.py --help lists what {cmd} takes")


def pairs(items):
    out = {}
    for item in items:
        if "=" not in item:
            sys.exit(f"expected key=value, got {item!r}")
        k, v = item.split("=", 1)
        out[k] = v
    return out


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
    n = 0
    with store.edit(env) as rec:
        for v in excluded:
            note = model.shorten(el.exclusion_note(v, rule_set), model.CAPS["note"])
            for job_id in jobs_of.get(v["name"], []):
                if model.is_open(rec.jobs.get(job_id) or {}):
                    jobs.end(rec, job_id, "employer-excluded", "", note)
                    n += 1
    print(f"recorded excluded: {n} job(s) of {len(excluded)} employer(s)")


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
elif cmd == "own":
    if len(args) < 4:
        sys.exit(cli.usage(__doc__, __file__))
    if args[2] not in el.categories(env):
        sys.exit(f"category must be one of {', '.join(el.categories(env))}")
    check = el.set_own(env, args[1], args[2], args[3], pairs(args[4:]).get("why", ""))
    print(args[1], args[2], "found", check["level"], "-> for the person", check["own_level"])
elif cmd == "recheck-running":
    st = jobstore.open(env)  # unset or missing: {}, as load_json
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
    st = jobstore.open(env)
    el.record(env, args[1], verdict=args[2], decided=True, category=category, group=group_flag)
    print(args[1], "->", args[2])
    # The decision is saved now, so recheck-running sees no move: the running applications are named here instead.
    if args[2] == "exclude":
        pipeline = st.pipeline()
        decided, decided_entry = el.find_own(env, args[1])
        rule_set = el.rules(env)
        for company, jobs_of in sorted(el.running(st.jobs(), pipeline).items(), key=lambda kv: kv[0] or ""):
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
    every = jobstore.open(env).jobs("all")  # read first: a broken tracker writes nothing (0.83.0)
    el.record(env, args[1], limit=int(args[2]), limit_days=days)
    print(args[1], "->", (f"at most {args[2]} applications" + (f" in {days} days" if days else ""))
          if int(args[2]) else "no limit")
    reached = el.at_limit(env, every)  # an ended application counts too
    if el.limit_hit(args[1], reached):
        print("reached:", el.limit_hit(args[1], reached), "- its other roles are left out")