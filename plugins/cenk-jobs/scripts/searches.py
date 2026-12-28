"""The person's saved searches (apply/searches.json): what is looked at, how often, and when it was read last.

searches.py list [--off]                     one line a search; --off: the ones turned off too
searches.py results                          what each search brought: jobs found, fits, sent
searches.py due [--json]                     the ones to read today
searches.py add "<site>" "<terms>" [key=value ...]    source= and board= (or link=<a job's link there>): read by script;
                                             without: a site an agent reads, or an email alert with gmail="<query>"
searches.py set <id> key=value [...]         query= (its terms), every= (days), place=, geo=, mode=, tech=, tag=, ...
searches.py off <id|source> | on <id|source>
searches.py done <id> <n>                    a search an agent read, and how many postings it brought
searches.py hold <source> "<cause>" | release <source>     a site that refuses: its searches wait for the person
searches.py boards [<file of links>] [--add] the employers' boards that links name (without a file: the links of the
                                             recorded jobs) and that no search reads yet; --add: read them weekly
searches.py seen <file of links>             which links the records do not hold yet

Example: searches.py add "Remote Rocketship Italy" "tech lead, java developer" source=remoterocketship board=italy
"""

import argparse
import collections
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employers
import jsenv
import links
import model
import store
from filters import all_links
from places import terms
from sources import BOARDS, SOURCES, board_of

KEYS = ("query", "every", "board", "region", "place", "geo", "mode", "tech", "tag", "employer", "gmail", "note")
WEEK = 7
LOOK_BACK = 14  # days a search never read looks back, and one that got new terms


def rows(rec):
    return rec["searches"].setdefault("searches", [])


def holds(rec):
    return rec["searches"].setdefault("holds", {})


def live(row):
    return not (row.get("off") or row.get("gone"))


def is_alert(row):
    """Whether a search is read from its mails; a script reads the ones with a source."""
    return bool(row.get("gmail")) and not row.get("source")


def by_script(row):
    return row.get("method") == "script"


def named(row):
    source = "" if str(row.get("source") or "") in row["site"].lower() else f" ({row['source']})"
    return f"search {row['id']} {row['site']}{source}"


def terms_of(rec, row):
    """The titles a search asks for: its own, else ROLE_TERMS."""
    return terms(row.get("query")) or terms(rec.env.get("ROLE_TERMS"))


def words(rec):
    """The terms of every live search a script reads, with ROLE_TERMS: what a title must hold one of. All of them, so it
    is the same whichever searches are due today."""
    own = [word for row in rows(rec) if live(row) and by_script(row) for word in terms(row.get("query"))]
    return list(dict.fromkeys(terms(rec.env.get("ROLE_TERMS")) + own))


# --- when a search is read ---


def is_due(row, today=None):
    """A site is read on weekdays, every so many days; alert mails and LinkedIn on any day."""
    today, last = today or datetime.date.today(), row.get("last_checked")
    if not live(row) or not last:
        return live(row)
    waited = (today - datetime.date.fromisoformat(last[:10])).days
    if row.get("alert"):
        return waited >= 1
    return waited >= int(row.get("every_days") or 1) and (today.weekday() < 5 or row.get("source") == "linkedin")


def due(rec):
    return [row for row in rows(rec) if is_due(row) and row.get("source") not in holds(rec)]


def start(row):
    """The moment a search's window starts: its last read; LOOK_BACK days back for a new one. One with new terms goes
    back to `since`, so that the older postings of a new term are read once."""
    back = (datetime.datetime.now() - datetime.timedelta(days=LOOK_BACK)).isoformat()
    last = row.get("last_checked") or back
    return datetime.datetime.fromisoformat(min(last, row.get("since") or last)[:16])


def was_read(row, found):
    """The search was read whole. The next window starts here."""
    row.update(last_checked=datetime.datetime.now().isoformat(timespec="minutes"), last_found=found)
    for key in ("fails", "since", "copy"):
        row.pop(key, None)


def not_found(row):
    """Its address answers "not found": after the second time it is gone, and no longer due."""
    row["fails"] = row.get("fails", 0) + 1
    if row["fails"] == 1:
        return f"{named(row)}: not found, it stays due"
    row["gone"] = model.today()
    return f"{named(row)}: not found, the second time: it is gone and no longer read"


def find(rec, which):
    """The searches an id or a source names."""
    hit = [r for r in rows(rec) if which in (str(r["id"]), r.get("source"))]
    return hit or sys.exit(f"no search with id or source {which!r}: searches.py list")


# --- the commands ---


def held_lines(rec):
    return [f"held: {s} since {h['since']}: {h['cause']} (searches.py release {s})" for s, h in holds(rec).items()]


def shown(row):
    how = "alert" if row.get("alert") else f"every {row.get('every_days') or 1} days"
    more = [f"{k} {row[k]}" for k in ("board", "place", "geo", "gone", "off", "note") if row.get(k)]
    terms = str(row.get("query") or "(ROLE_TERMS)")
    return " | ".join([named(row), model.shorten(terms, 80), how, f"last {row.get('last_checked') or 'never'}", *more])


def listed(rec, a):
    """one line a search"""
    return held_lines(rec) + [shown(r) for r in rows(rec) if a.off or live(r)] or ["no saved search: searches.py add"]


def due_now(rec, a):
    """the searches to read today"""
    if a.json:
        return [json.dumps(due(rec))]
    script = collections.Counter(r["source"] for r in due(rec) if by_script(r))
    counts = [f"read by collect.py: {', '.join(f'{s} {n}' for s, n in script.items())}"] if script else []
    return held_lines(rec) + counts + [shown(r) for r in due(rec)] or ["no search is due"]


def results(rec, a):
    """what each search brought"""
    found = collections.defaultdict(collections.Counter)
    for job in rec.all.values():
        row = found[str((job.get("found") or {}).get("search") or "")]
        row["jobs"] += 1
        row["fits"] += (job.get("prep") or {}).get("action") == "apply" or model.is_sent(job)
        row["sent"] += model.is_sent(job)
    lines = [(found[str(r["id"])], r) for r in rows(rec) if live(r)]
    lines.sort(key=lambda x: (-x[0]["sent"], -x[0]["fits"], -x[0]["jobs"]))
    return [f"{n['jobs']:4} jobs {n['fits']:3} fits {n['sent']:3} sent | {named(r)}" for n, r in lines]


def options(pairs, keys):
    out = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep or key not in keys:
            sys.exit(f"{pair[:40]!r}: it takes {', '.join(k + '=' for k in keys)}")
        out[key] = value
    if out.get("every") and not (out["every"].isdecimal() and int(out["every"])):
        sys.exit("every= is a number of days")
    if out.get("geo") and not out["geo"].isdecimal():
        sys.exit("geo= is LinkedIn's number of a place (geoId)")
    if out.get("mode", "any") not in ("remote", "any"):
        sys.exit("mode= is remote or any")
    return out


def new(rec, site, terms, source="", board="", every=0, **more):
    """A saved search, with the next id. One board has one search, however its name is written."""
    if source and source not in SOURCES:
        sys.exit(f"source= is one of {', '.join(SOURCES)}: without it an agent reads the site")
    if source in (*BOARDS, "remoterocketship", "himalayas-search") and not board:
        sys.exit(f"source={source} needs board=: its name in the board's address, or the country")
    if source and not terms and not rec.env.get("ROLE_TERMS"):
        sys.exit("a search needs terms: a title must hold one (or set ROLE_TERMS in job-search.env)")
    if source in BOARDS:
        for row in rows(rec):
            if (row.get("source"), str(row.get("board")).lower()) == (source, board.lower()):
                sys.exit(f"{named(row)} reads that board already (searches.py on|set {row['id']})")
    row = {
        "id": max((r["id"] for r in rows(rec)), default=0) + 1,
        "site": site, "query": terms, "alert": is_alert({**more, "source": source}), "gmail": "",
        "every_days": int(every or (WEEK if source in BOARDS else 1)), "added": model.today(), "last_checked": "",
        "last_found": None, "method": "script" if source else "agent",
        **{k: v for k, v in (("source", source), ("board", board), *more.items()) if v},
    }  # fmt: skip
    rows(rec).append(row)
    return row


def add(rec, a):
    """a search more"""
    more = options(a.words, (*KEYS, "source", "link", "alert"))
    if more.pop("alert", "no") == "yes" and not more.get("gmail"):
        sys.exit('an alert is read from its mails: gmail="from:<its sender>"')
    link = more.pop("link", "")
    if link:
        board = board_of(link) or sys.exit(f"{link[:80]} is on no board read here ({', '.join(BOARDS)})")
        more.update(zip(("source", "board", "region"), board, strict=True))
    return [f"added {shown(new(rec, a.site, a.terms, **more))}"]


def change(rec, a):
    """a search's keys; an empty value takes a key out"""
    row, given = find(rec, a.id)[0], options(a.words, KEYS)
    if "query" in given:
        row["since"] = (datetime.date.today() - datetime.timedelta(days=LOOK_BACK)).isoformat() + "T00:00"
    if given.get("every"):
        row["every_days"] = int(given.pop("every"))
    for key, value in given.items():
        row.pop(key, None)
        if value or key == "query":
            row[key] = value
    row["alert"] = is_alert(row)
    return [shown(row)]


def turned_off(rec, a):
    """no longer read"""
    hit = find(rec, a.which)
    for row in hit:
        row["off"] = model.today()
    return [f"{len(hit)} search(es) off"]


def turned_on(rec, a):
    """read again"""
    hit = find(rec, a.which)
    for row in hit:
        for key in ("off", "gone", "fails"):
            row.pop(key, None)
    return [f"{len(hit)} search(es) on"]


def done(rec, a):
    """a search an agent read"""
    row = find(rec, a.id)[0]
    was_read(row, a.found)
    return [f"{named(row)}: read, {a.found} found"]


def hold(rec, a):
    """a site that refuses to be read"""
    if a.source not in SOURCES:
        sys.exit(f"a source is one of {', '.join(SOURCES)}")
    holds(rec)[a.source] = {"cause": a.cause, "since": model.today()}
    return [f"held: {a.source}: {a.cause}: tell the person; searches.py release {a.source} once it answers"]


def release(rec, a):
    """a held site is read again"""
    return [f"{a.source}: " + ("its searches are due again" if holds(rec).pop(a.source, None) else "it was not held")]


def in_file(file):
    try:
        with open(file, encoding="utf-8-sig") as f:
            return [line.strip() for line in f if line.strip()]
    except (OSError, ValueError) as fault:
        sys.exit(f"{file} cannot be read ({type(fault).__name__})")


def boards(rec, a):
    """the employers' boards no search reads yet"""
    have = {(r.get("source"), str(r.get("board")).lower()) for r in rows(rec)}
    book, out = employers.of(rec), []
    if a.file:
        told = [("", url) for url in in_file(a.file)]
    else:
        told = [(job["employer"], url) for job in rec.all.values() for url in all_links(job)]
    for name, url in told:
        source, board, region = board_of(url) or ("", "", "")
        if not source or (source, board.lower()) in have or name and book.excluded(name):
            continue
        have.add((source, board.lower()))
        out.append(f"new: {source} {board} | {name or 'its employer: see'} {url[:120]}")
        if a.add:
            new(rec, name or board, rec.env.get("ROLE_TERMS", ""), source, board, region=region, employer=name)
    more = " added" if a.add else ': add one with searches.py add "<employer>" "" link=<link>'
    return [*out, f"{len(out)} new board(s)" + more]


def seen(rec, a):
    """which links the records do not hold yet"""
    known = {links.link_key(u): i for i, job in rec.all.items() for u in all_links(job)}
    return [f"{known.get(links.link_key(u), 'new')} {u}" for u in in_file(a.file)]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, run, *arguments, reads=False):
        sub = commands.add_parser(name, help=run.__doc__)
        for word, given in arguments:
            sub.add_argument(word, **given)
        sub.set_defaults(run=run, reads=reads)

    flag, text, words_ = {"action": "store_true"}, {}, ("words", {"nargs": "*", "metavar": "key=value"})
    command("list", listed, ("--off", flag), reads=True)
    command("due", due_now, ("--json", flag), reads=True)
    command("results", results, reads=True)
    command("add", add, ("site", text), ("terms", text), words_)
    command("set", change, ("id", text), words_)
    command("off", turned_off, ("which", text))
    command("on", turned_on, ("which", text))
    command("done", done, ("id", text), ("found", {"type": int}))
    command("hold", hold, ("source", text), ("cause", text))
    command("release", release, ("source", text))
    command("boards", boards, ("file", {"nargs": "?"}), ("--add", flag))
    command("seen", seen, ("file", text), reads=True)
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.reads:
        print("\n".join(a.run(store.read(env), a)))
        return
    with store.edit(env) as rec:
        said = a.run(rec, a)
    print("\n".join(said))


if __name__ == "__main__":
    main(sys.argv[1:])
