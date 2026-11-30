"""LinkedIn searches, read in the person's signed-in Chrome (0.50.3): no script reads LinkedIn. The session opens each
address this prints, reads the list and each posting's text in the list's detail view, and saves the row's page as
<dir>/<row id>.json; collect_postings.py --linkedin <dir> then takes them in (references/sites/linkedin-search.md).

python -I linkedin.py plan --dir <dir> [--since <YYYY-MM-DD[THH:MM]>]
    one line per due LinkedIn search: <row id> | <site> | <address> | <file to save>; at most PAGES (10) a run, the
    rest named and left due. The address asks for the row's terms (else ROLE_TERMS) joined with OR, its place, the
    remote filter for mode=remote, newest first, since 2 hours (MARGIN) before the row's last read (a row never read:
    the window's start it still owes, else the start of the last finished run, else 7 days back; --since as
    collect_postings.py). A held LinkedIn (searches.py hold) prints its cause and no address.
python -I linkedin.py wait
    waits a random GAP_MIN to GAP_MAX seconds (8 to 20) and prints it: between two LinkedIn pages, and between two
    postings' texts.
At most PAGES search pages and TEXTS (60) posting texts a run, then the session stops LinkedIn and says so.
Example: linkedin.py plan --dir C:/Users/me/job-search/apply/linkedin/2026-11-27
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import json
import os
import random
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect_postings as cp  # noqa: E402
import jsenv  # noqa: E402
from trackerlib import terms  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

PAGES, TEXTS = 10, 60  # a run's LinkedIn reads in Chrome (the person's choice, 27 Nov 2026)
# The window reaches this far behind the last read: the row is marked read (searches.py done) after the Chrome read,
# and the page is opened after plan (30 Nov 2026: 20 to 60 minutes a run fell between two pages). seen drops the known.
MARGIN = 2 * 3600
GAP_MIN, GAP_MAX = 8.0, 20.0  # seconds between two reads, random: a signed-in account is read like a person reads
SEARCH = "https://www.linkedin.com/jobs/search/?{query}"


def address(row, start, words):
    """The row's search page in a signed-in browser. Example: keywords '"engineering manager" OR CTO', location Rome,
    the last 28 hours (26 since the last read, 2 of MARGIN), newest first."""
    seconds = max(3600, int((datetime.datetime.now() - start).total_seconds()) + MARGIN)
    query = {"keywords": cp.linkedin_keywords(list(words)), "location": row.get("place", ""),
             **({"f_WT": "2"} if row.get("mode") == "remote" else {}), "f_TPR": f"r{seconds}", "sortBy": "DD"}
    return SEARCH.format(query=urllib.parse.urlencode(query))


def holds(env):
    """The held sources, read as searches.py reads the file (collect_postings.saved_searches)."""
    return cp.saved_searches(env)[1]


def main():
    args = sys.argv[1:]
    opts = {}
    for flag in ("--env", "--dir", "--since"):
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
    if args != ["plan"] or not opts.get("--dir"):
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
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
    rows.sort(key=cp.rank)
    role_terms = terms(env.get("ROLE_TERMS"))
    folder = os.path.abspath(opts["--dir"])
    planned = 0
    for row in rows:
        words = terms(row.get("query")) or role_terms
        if not words:
            print(f"{row['id']} | {row['site']}: no terms and no ROLE_TERMS: skipped; it stays due")
            continue
        if planned >= PAGES:
            print(f"{row['id']} | {row['site']}: stays due ({PAGES} LinkedIn pages a run)")
            continue
        last = row.get("last_checked") or ""
        start = cp.owed_start(row) or (datetime.datetime.fromisoformat(last[:16]) if last[:10] else run_start)
        if opts.get("--since") and (last[:10] or row.get("since")) and start > run_start:
            start = run_start
        planned += 1
        target = os.path.join(folder, f"{row['id']}.json").replace(os.sep, "/")
        print(f"{row['id']} | {row['site']} | {address(row, start, words)} | {target}")
    if planned:
        os.makedirs(folder, exist_ok=True)
        print(f"{planned} LinkedIn pages to read in Chrome; at most {TEXTS} posting texts; linkedin.py wait between "
              f"two reads; then collect_postings.py --linkedin {folder.replace(os.sep, '/')}")
    else:
        print("no LinkedIn search due")


if __name__ == "__main__":
    main()
