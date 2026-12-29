"""What is known of an employer, and the person's word on it.

employer.py check <name> ...                      what the records and the person's rules say, as JSON
employer.py check --file <search file> [--record] the employers of a search, a line for each that needs a look;
                                                  --record: the jobs of the excluded ones end as excluded
employer.py record <name> <category> flagged|clear|unknown [level=direct|indirect|undecided] [fact=] [source=<link>]
employer.py own <name> <category> direct|indirect|none [why=] [excluded=yes]
                                                  a finding held against the person's own notes; excluded=yes:
                                                  their words exclude such an employer
employer.py decide <name> exclude|allow [<category>] [--group]     the person's word; --group: its units too
employer.py alias <saved name> <other name> [--not]                one employer under two names, or two employers
employer.py limit <name> <most> [<days>]          the employer's own limit on applications; 0 takes it away
employer.py reviews <name> reviews=<n> [rating=] [scale=5] [complaints="a; b"] [source=<link>]
employer.py running                               the applications running at an employer that now needs a look
employer.py rules                                 the person's rules as they apply, as JSON

Only "exclude" stops an application. A flagged result needs its level and its source; "undecided" asks the person and
holds nothing up.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employers
import jobs
import jsenv
import model
import store


def pairs(words, keys):
    out = {}
    for word in words:
        key, eq, value = word.partition("=")
        if not eq or key not in keys:
            sys.exit(f"it takes {', '.join(k + '=' for k in keys)}: got {word!r}")
        out[key] = value
    return out


def in_rules(book, category):
    if category and category not in book.rules["categories"]:
        sys.exit(f"no category {category!r}: one of {', '.join(book.rules['categories'])}")
    return category


def view(book, name):
    """What `check` prints of a name."""
    seen = book.judge(name)
    checks = seen["checks"]
    unknown = [c for c in book.rules["categories"] if c not in checks or checks[c]["status"] == "unknown"]
    out = {k: v for k, v in seen.items() if k not in ("decided", "findings")}
    out.update(why=book.why(name), unknown=unknown, research=employers.research(name))
    if book.entry(name).get("environment"):
        out["reviews"] = book.entry(name)["environment"]
    return out


def check(rec, a):
    if a.file:
        return check_search(rec, a.file, a.record)
    if not a.names:
        sys.exit("check takes names, or --file <search file>")
    return [json.dumps([view(employers.of(rec), name) for name in a.names], ensure_ascii=False, indent=1)]


def check_search(rec, file, end_excluded):
    book, ids = employers.of(rec), {}  # {employer: the ids of its jobs in the file}
    for company in (store.read_json(file) or {}).get("companies") or []:
        ids.setdefault(company["name"], []).extend(job["id"] for job in company.get("jobs") or [])
    seen = [book.judge(name) for name in ids]
    excluded = [s["name"] for s in seen if s["verdict"] == "exclude"]
    look = [s for s in seen if s["verdict"] == "exclude" or s["possible"] or s["due"]]
    never = sum(s["never_checked"] for s in seen)
    lines = [f"{s['name']} | {s['verdict']} | {'; '.join(book.why(s['name']))[:240]}" for s in look]
    lines.append(
        f"checked {len(seen)}: {len(excluded)} excluded, {len(look) - len(excluded)} to look at, {never} never checked"
    )
    if not end_excluded:
        return lines
    ended = 0
    for name in excluded:
        note = model.shorten(book.exclusion_note(name), model.CAPS["note"])
        for job_id in ids[name]:
            if model.is_open(rec.jobs.get(job_id) or {}):
                jobs.end(rec, job_id, "employer-excluded", "", note)
                ended += 1
    return [*lines, f"excluded: {ended} job(s)"]


def record(rec, a):
    book, more = employers.of(rec), pairs(a.words, ("level", "fact", "source", "quick"))
    found = {"status": a.status, "level": more.get("level"), "fact": more.get("fact"), "source_url": more.get("source"),
             "quick": bool(more.get("quick"))}  # fmt: skip
    if a.status == "flagged" and not employers.counts(found):
        sys.exit(f"a flagged result needs level={'|'.join(employers.LEVELS)} and source=<link>")
    book.record(a.name, {in_rules(book, a.category): found})
    held = book.checks(a.name)[a.category]
    return [f"{a.name}: {a.category} {held['status']} {held.get('level', '')}".rstrip()]


def own(rec, a):
    book = employers.of(rec)
    more = pairs(a.words, ("why", "excluded"))
    book.second_check(a.name, in_rules(book, a.category), a.level, more.get("why", ""), more.get("excluded") == "yes")
    return [f"{a.name}: {a.category} is {a.level} by the person's rules: {book.judge(a.name)['verdict']}"]


def decide(rec, a):
    book = employers.of(rec)
    before = {i: name for name, ids in book.running().items() if not book.excluded(name) for i in ids}
    book.decide(a.name, a.verdict, in_rules(book, a.category), group=a.group)
    now = [i for i, name in before.items() if book.excluded(name)]
    lines = [f"{a.name}: {a.verdict}" + (f" ({a.category})" if a.category else "")]
    lines += [f"running: {i} | {rec.job(i)['title']} | sent {rec.job(i)['applied']}: withdraw it?" for i in now]
    if a.verdict == "allow" and book.excluded(a.name):
        lines.append(f"{a.name} stays excluded: {'; '.join(book.why(a.name))}")
    return lines


def alias(rec, a):
    book = employers.of(rec)
    if a.apart:
        book.apart(a.name, a.other)
        return [f"{a.name} and {a.other} are two employers"]
    book.alias(a.name, a.other)
    return [f"{a.other} is {book.match(a.name)[0]}"]


def limit(rec, a):
    book = employers.of(rec)
    book.limit(a.name, a.most, a.days)
    words = f"at most {a.most} applications" + (f" in {a.days} days" if a.days else "")
    return [f"{a.name}: {words if a.most else 'no limit'}", *filter(None, [book.full(a.name)])]


def reviews(rec, a):
    keys = ("reviews", "rating", "scale", "complaints", "source")
    held = employers.of(rec).reviews(a.name, employers.review_finding(**pairs(a.words, keys)))
    return [f"{a.name}: {json.dumps(held, ensure_ascii=False)}"]


def running(rec, a):
    book, out = employers.of(rec), []
    for name, ids in sorted(book.running().items()):
        seen = book.judge(name)
        if seen["verdict"] == "exclude" or seen["due"] or book.asks(name):
            out.append(f"{name} | {seen['verdict']} | {', '.join(ids)} | {'; '.join(book.why(name))[:300]}")
    return out or ["no running application needs a look"]


def rules(rec, a):
    return [json.dumps(employers.rules(rec.env), ensure_ascii=False, indent=1)]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(run, *arguments, looks=False):
        sub = commands.add_parser(run.__name__)
        for name, options in arguments:
            sub.add_argument(name, **options)
        sub.set_defaults(run=run, looks=looks)

    name, category, words = ("name", {}), ("category", {}), ("words", {"nargs": "*"})
    flag = {"action": "store_true"}
    command(check, ("names", {"nargs": "*"}), ("--file", {}), ("--record", flag), looks=True)
    command(record, name, category, ("status", {"choices": employers.STATUSES}), words)
    command(own, name, category, ("level", {"choices": employers.OWN_LEVELS}), words)
    command(
        decide,
        name,
        ("verdict", {"choices": employers.DECISIONS}),
        ("category", {"nargs": "?", "default": ""}),
        ("--group", flag),
    )
    command(alias, name, ("other", {}), ("--not", {"action": "store_true", "dest": "apart"}))
    command(limit, name, ("most", {"type": int}), ("days", {"type": int, "nargs": "?", "default": 0}))
    command(reviews, name, words)
    command(running, looks=True)
    command(rules, looks=True)
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.looks and not getattr(a, "record", False):
        print("\n".join(a.run(store.read(env), a)))
        return
    with store.edit(env) as rec:
        said = a.run(rec, a)
    print("\n".join(said))


if __name__ == "__main__":
    main(sys.argv[1:])
