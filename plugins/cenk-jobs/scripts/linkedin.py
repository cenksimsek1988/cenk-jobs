"""LinkedIn searches, read in the person's signed-in Chrome (0.50.3): no script reads LinkedIn. A reader agent
(agents/reader.md, 0.88.0) opens each address this prints, checks the place and the geoId the page shows, reads the
cards and each posting's text and writes what it read to the line's file (0.99.0); the session saves it as
<dir>/<row id>.json with "save" (below); collect_postings.py --linkedin <dir> then takes them in
(references/sites/linkedin-search.md).

python -I linkedin.py plan --dir <dir> [--since <YYYY-MM-DD[THH:MM]>] [--done <n>]
    one line per due LinkedIn search: <row id> | <site> | <address> | <file to save> | <place>; at most PAGES (10)
    a run, the rest named and left due. Rows go oldest read first (never read before all), city or remote alike, so
    no row waits past the cap for more than a run (0.97.0: remote rows ranked last were never read). --done: the LinkedIn pages read in this run so far (the hand-backs counted),
    taken off the 10: a plan after the needs geo lines (below) passes no page over the run's 10; 10 or more: no
    page, "every page of this run is read". The address is the signed-in search page (/jobs/search-results/): the
    row's terms (else ROLE_TERMS) joined with OR, geoId=<the row's geo> (searches.py set <id> geo=<digits>), newest
    first, since 2 hours (MARGIN) before the row's last read (a row never read: the window's start it still owes,
    else the start of the last finished run, else 7 days back; --since as collect_postings.py). No place name and no
    remote filter: that page takes neither, so the place is the reader's to check on the page, and each card's place
    decides a remote row's postings, as for the other sources. The file is <dir>/<row id>.hand.json: the reader
    writes its hand-back there (0.99.0). A row with no geo: <row id> | needs geo | <lookup address> | <place>, the
    address /jobs/search/?location=<place>, whose landing address holds the geoId (0.99.0: no typing; the reader
    finds the id; it counts as a page). A held LinkedIn (searches.py hold) prints its cause and no address.
python -I linkedin.py save <hand-back file> --dir <dir>
    the reader's hand-back of one search line, written by the reader to the line's file: {"row": <row id>, "place": <the
    place the page showed>, "geo": <its geoId, or "">, "postings": [{id, title, company, place, date, text, fit?}]},
    checked and saved as <dir>/<row id>.json, each posting's keys only (fit: true alone, the reader's word that the
    text is one of the person's roles: the title rules pass it, 0.97.0); prints "saved: 12 25 cards 9 texts -> <file>".
    Another shape, a row of no LinkedIn search, an id or a geo that is no number, a posting with no title or an id
    twice (0.99.0: each card's id and title from the same card), a <row id>.hand.json that holds another row (0.101.0):
    one line, exit 1, nothing written.
python -I linkedin.py wait
    waits a random GAP_MIN to GAP_MAX seconds (8 to 20) and prints it: the session's gap between two readers (a
    reader waits between its own pages and postings with a page script), and between two LinkedIn conversations.
python -I linkedin.py messages <conversation id>=<time> [...]
    LinkedIn messages from people (0.88.0), read each run in the person's signed-in Chrome (references/sites/
    linkedin-messages.md): per conversation its newest message's time (YYYY-MM-DDTHH:MM) as the inbox shows it,
    "new <id>" when it is later than the last one handled (or none was), else "handled <id>"; then a count line.
    Writes nothing. Example: messages 2-AbC=2026-12-01T09:30 -> "new 2-AbC", "1 new, 0 handled".
python -I linkedin.py handled <conversation id> <time>
    a conversation handled up to that message (a step, an outcome, a reply drafted for the person): its time kept
    in linkedin-messages.json beside the tracker ({"conversations": {id: {"last": time, "on": date}}}), so the next
    run reads only newer ones; an earlier time than the one kept changes nothing.
At most PAGES search pages and TEXTS (60) posting texts a run, then the session stops LinkedIn and says so.
Example: linkedin.py plan --dir C:/Users/me/job-search/apply/linkedin/2026-11-27
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import json
import os
import random
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect_postings as cp  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import terms  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

PAGES, TEXTS = 10, 60  # a run's LinkedIn reads in Chrome (the person's choice, 27 Nov 2026)
# The window reaches this far behind the last read: the row is marked read (searches.py done) after the Chrome read,
# and the page is opened after plan (30 Nov 2026: 20 to 60 minutes a run fell between two pages). seen drops the known.
MARGIN = 2 * 3600
GAP_MIN, GAP_MAX = 8.0, 20.0  # seconds between two reads, random: a signed-in account is read like a person reads
# The signed-in search page (30 Nov 2026): it takes no location= (another country's results came) and drops f_WT;
# geoId= names the place. Its place is also picked on the page (lesson of 2 Dec), which the reader checks.
SEARCH = "https://www.linkedin.com/jobs/search-results/?{query}"
# A place's id with no typing (0.99.0; seen 14 Dec 2026: the reader has no keyboard tool): this page takes a place
# name, and the address it lands on holds its geoId=. Example: location=Italy -> geoId=103350119.
LOOKUP = "https://www.linkedin.com/jobs/search/?{query}"


def address(row, start, words):
    """The row's search page in a signed-in browser: its geo as geoId, never a place name or a remote filter. Example:
    keywords '"engineering manager" OR CTO', geoId 103350119, the last 28 hours (26 since the last read, 2 of
    MARGIN), newest first."""
    seconds = max(3600, int((datetime.datetime.now() - start).total_seconds()) + MARGIN)
    query = {"keywords": cp.linkedin_keywords(list(words)), **({"geoId": row["geo"]} if row.get("geo") else {}),
             "f_TPR": f"r{seconds}", "sortBy": "DD"}
    return SEARCH.format(query=urllib.parse.urlencode(query))


def holds(env):
    """The held sources, read as searches.py reads the file (collect_postings.saved_searches)."""
    return cp.saved_searches(env)[1]


MESSAGES = "linkedin-messages.json"  # beside the tracker: the conversations handled, by id (0.88.0)
# A conversation's id from its link (/messaging/thread/<id>/): base64 may end in "==" and hold + or / (0.97.0).
CONVERSATION = re.compile(r"[\w.:=+/-]{1,200}")


def a_time(value):
    """A message's time as kept, YYYY-MM-DDTHH:MM; one line and exit 1 for another form."""
    try:
        return datetime.datetime.fromisoformat(value.strip()[:16]).strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        sys.exit(f"a message's time is YYYY-MM-DDTHH:MM: got {value[:40]!r}")


def handled_file(env):
    """(path, {id: {"last", "on"}}) of the conversations handled; {} for no file yet. A file that is no such record
    is one line, exit 1, nothing written."""
    path = os.path.join(jobstore.records_dir(env), MESSAGES)
    if not os.path.exists(path):
        return path, {}
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as fault:
        sys.exit(f"{recordlib.shown(env, path)}: not readable ({type(fault).__name__}): nothing read")
    held = data.get("conversations") if isinstance(data, dict) else None
    if not isinstance(held, dict):
        sys.exit(f'{recordlib.shown(env, path)}: no "conversations" object: nothing read')
    return path, held


def messages(env, pairs):
    """linkedin.py messages: "new <id>" or "handled <id>" per conversation, then the counts; writes nothing."""
    seen = []
    for pair in pairs:
        cid, eq, when = pair.rpartition("=")  # the time holds no "=", an id may
        if not eq or not CONVERSATION.fullmatch(cid):
            sys.exit(cli.usage(__doc__, __file__))
        seen.append((cid, a_time(when)))
    kept = handled_file(env)[1]
    new = [cid for cid, when in seen if when > str((kept.get(cid) or {}).get("last") or "")]
    for cid, _ in seen:
        print(("new " if cid in new else "handled ") + cid)
    print(f"{len(new)} new, {len(seen) - len(new)} handled")


def handled(env, cid, when):
    """linkedin.py handled: the conversation's last handled message, one write under the file's lock."""
    if not CONVERSATION.fullmatch(cid):
        sys.exit(cli.usage(__doc__, __file__))
    when = a_time(when)
    path = os.path.join(jobstore.records_dir(env), MESSAGES)
    with recordlib.locked(env, path):
        _, kept = handled_file(env)
        if str((kept.get(cid) or {}).get("last") or "") >= when:
            print(f"{cid}: handled up to {kept[cid]['last']} already: nothing written")
            return
        kept[cid] = {"last": when, "on": datetime.date.today().isoformat()}
        recordlib.write_file(path, json.dumps({"_about": "LinkedIn conversations handled, by id: the last message "
                                               "handled (linkedin.py handled).", "conversations": kept},
                                              ensure_ascii=False, indent=1) + "\n")
    print(f"{cid}: handled up to {when}")


DIGITS = re.compile(r"[0-9]+")
CARD_KEYS = ("title", "company", "place", "date", "text")  # a posting's keys besides its id, as the collector reads


def save(env, path, folder):
    """linkedin.py save: the reader's hand-back (the docstring's shape) as the row's page, after every check; one line
    for a fault, nothing written. Example: {"row": 12, "place": "Italy", "geo": "103350119", "postings":
    [{"id": "4123456789", "title": "Backend Engineer", "company": "Acme", ...}]} -> <dir>/12.json."""
    import recordlib
    try:
        with open(path, encoding="utf-8-sig") as fh:
            hand = json.load(fh)
    except (OSError, ValueError) as problem:
        sys.exit(f"save: {path} is not readable as JSON ({type(problem).__name__}): nothing written")
    if not isinstance(hand, dict) or not isinstance(hand.get("postings"), list):
        sys.exit(f'save: {path} is not a reader\'s hand-back ({{"row", "place", "geo", "postings": [...]}}): '
                 "nothing written")
    row = hand.get("row")
    if isinstance(row, bool) or not (isinstance(row, int) or isinstance(row, str) and DIGITS.fullmatch(row)):
        sys.exit(f"save: row is a search id, a number: got {row!r}: nothing written")
    if int(row) not in {r.get("id") for r in cp.saved_searches(env)[0] if r.get("source") == "linkedin"}:
        sys.exit(f"save: no LinkedIn search {int(row)} (searches.py list): nothing written")
    named = re.fullmatch(r"([0-9]+)\.hand\.json", os.path.basename(path))  # the line's own file: <row id>.hand.json
    if named and int(named.group(1)) != int(row):
        sys.exit(f"save: {os.path.basename(path)} is row {int(named.group(1))}'s file but holds row {int(row)}: "
                 "nothing written")
    geo = hand.get("geo") if hand.get("geo") is not None else ""
    if not (isinstance(geo, str) and (geo == "" or DIGITS.fullmatch(geo))):
        sys.exit(f"save: geo is LinkedIn's id of a place, digits only: got {geo!r}: nothing written")
    postings = []
    for p in hand["postings"]:
        card = str(p.get("id") or "") if isinstance(p, dict) else ""
        if not re.fullmatch(r"[0-9]{6,}", card):
            sys.exit(f"save: a posting's id is LinkedIn's number of the job: got {card or p!r}: nothing written")
        # 0.99.0: an id and its title come from one card (seen 14 Dec 2026: ids matched to titles by list order).
        if not str(p.get("title") or "").strip():
            sys.exit(f"save: posting {card} has no title: each card's id and title come from the same card: "
                     "nothing written")
        if any(q["id"] == card for q in postings):
            sys.exit(f"save: posting {card} is there twice: each card's id and title come from the same card: "
                     "nothing written")
        postings.append({"id": card, **{k: str(p.get(k) if p.get(k) is not None else "") for k in CARD_KEYS},
                         **({"fit": True} if p.get("fit") is True else {})})
    page = {"place": str(hand.get("place") or ""), "geo": geo, "postings": postings}
    target = os.path.join(folder, f"{int(row)}.json")
    os.makedirs(folder, exist_ok=True)
    recordlib.write_file(target, json.dumps(page, ensure_ascii=False, indent=1) + "\n")
    texts = sum(1 for p in postings if p["text"].strip())
    print(f"saved: {int(row)} {len(postings)} cards {texts} texts -> {target.replace(os.sep, '/')}")


def main():
    for stream in (sys.stdout, sys.stderr):  # a place outside cp1252 reaches the plan file as it is, not as "?"
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    opts = {}
    for flag in ("--env", "--dir", "--since", "--done"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    if args == ["wait"]:
        gap = random.uniform(GAP_MIN, GAP_MAX)
        time.sleep(gap)
        print(f"waited {gap:.1f} s")
        return
    if args[:1] in (["messages"], ["handled"]):
        if (args[0] == "messages" and len(args) < 2) or (args[0] == "handled" and len(args) != 3) \
                or any(opts.get(f) for f in ("--dir", "--since", "--done")):
            sys.exit(cli.usage(__doc__, __file__))
        env = jsenv.load(opts.get("--env"), __file__)
        if args[0] == "messages":
            messages(env, args[1:])
        else:
            handled(env, args[1], args[2])
        return
    if len(args) == 2 and args[0] == "save" and opts.get("--dir"):
        return save(jsenv.load(opts.get("--env"), __file__), args[1], os.path.abspath(opts["--dir"]))
    if args != ["plan"] or not opts.get("--dir"):
        sys.exit(cli.usage(__doc__, __file__))
    done = opts.get("--done", "0")
    if not DIGITS.fullmatch(done):
        sys.exit(f"--done takes the LinkedIn pages read in this run so far, a whole number: got {done!r}")
    pages = max(PAGES - int(done), 0)  # the run's pages left
    env = jsenv.load(opts.get("--env"), __file__)
    cp.ENV = env
    held = holds(env).get("linkedin")
    if isinstance(held, dict):
        print(f"LinkedIn is held since {held.get('since')}: {held.get('cause')}: nothing to read until the person "
              "fixes it or says skip (searches.py release linkedin)")
        return
    try:
        run_start = cp.window_start(opts.get("--since"), [] if opts.get("--since") else cp.log_rows(env))
    except ValueError:
        sys.exit("--since takes a date, YYYY-MM-DD or YYYY-MM-DDTHH:MM")
    since_args = ["--since", opts["--since"]] if opts.get("--since") else []
    rows = [r for r in json.loads(cp.run("searches.py", "due", "--json", *since_args) or "[]")
            if r.get("method") == "script" and r.get("source") == "linkedin"]
    rows.sort(key=lambda r: (str(r.get("last_checked") or "")[:16], cp.rank(r)))  # 0.97.0: oldest read first
    role_terms = terms(env.get("ROLE_TERMS"))
    folder = os.path.abspath(opts["--dir"])
    planned = needs = skipped = 0
    for row in rows:
        words = terms(row.get("query")) or role_terms
        if not words:
            skipped += 1
            print(f"{row['id']} | {row['site']}: no terms and no ROLE_TERMS: skipped; it stays due")
            continue
        if planned + needs >= pages:
            print(f"{row['id']} | {row['site']}: stays due ({PAGES} LinkedIn pages a run)")
            continue
        place = " ".join(str(row.get("place") or "").split())  # one line, whatever the row holds
        if not row.get("geo"):
            needs += 1  # the reader opens LinkedIn's search page to find the place's id: a page too
            print(f"{row['id']} | needs geo | {LOOKUP.format(query=urllib.parse.urlencode({'location': place}))}"
                  f" | {place}")
            continue
        last = row.get("last_checked") or ""
        start = cp.owed_start(row) or (datetime.datetime.fromisoformat(last[:16]) if last[:10] else run_start)
        if opts.get("--since") and (last[:10] or row.get("since")) and start > run_start:
            start = run_start
        planned += 1
        target = os.path.join(folder, f"{row['id']}.hand.json").replace(os.sep, "/")  # the reader writes it
        print(f"{row['id']} | {row['site']} | {address(row, start, words)} | {target} | {place}")
    if planned:
        os.makedirs(folder, exist_ok=True)
        print(f"{planned} LinkedIn pages to read in Chrome; at most {TEXTS} posting texts; linkedin.py wait between "
              f"two reads; then collect_postings.py --linkedin {folder.replace(os.sep, '/')}")
    if needs:
        print(f"{needs} LinkedIn rows need their place id first (needs geo): the reader finds each, the session saves "
              "it with searches.py set <id> geo=<digits>; then linkedin.py plan --done <the pages read so far>")
    if not pages and rows:
        print(f"every page of this run is read ({PAGES} LinkedIn pages a run): the rest stay due")
    elif not planned and not needs and not skipped:
        print("no LinkedIn search due")
    elif not planned and not needs:  # 0.101.0: "no LinkedIn search due" while rows were due and skipped
        print(f"no LinkedIn page to read: {skipped} due rows have no terms and ROLE_TERMS is empty")


if __name__ == "__main__":
    main()
