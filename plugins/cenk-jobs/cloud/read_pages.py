"""The search where the shell has no network: agents read the pages with a web reader, the scripts do the rest.

    read_pages.py <dir>     plans every page the due searches need: <dir>/plan.tsv (n, key, address, the searches it is
                            for), how to read one in <dir>/ask.md; the agents write <dir>/raw/<key>.tsv. Run again, it
                            plans only the pages that are still missing or failed
    then: collect.py --pages <dir>/raw --out <dir>/search.json

A web reader often has only an old or a cut copy of a board. A browser sees the board as it is today, but costs far
more, so <dir>/live.tsv names a few of these boards a run, the longest unread first (<dir>/ask-live.md: how). The others
wait: for the next run, or for the person's computer. LinkedIn is never planned.
"""

import argparse
import collections
import datetime
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import jsenv
import searches
import sources
import store
import tasks

LEVELS = "lead manager head staff principal architect".split()
WAIT_DAYS = 7
LIVE_BOARDS = 10  # a run: with 45 boards waiting, all are read within a week
# Where a browser reads a board, None for the plan's own address. Lever refuses a browser that is not the person's.
LIVE = {"greenhouse": None, "ashby": "https://jobs.ashbyhq.com/{board}"}


def title_words(rec):
    """Every word of the person's searches and the levels of a title: what an agent copies the postings by."""
    own = (w for term in searches.words(rec) for w in re.findall(r"[\w+#.-]{3,}", term))
    return list(dict.fromkeys([*own, *LEVELS]))


def waits(row):
    """A board of which this machine's reader has only an old or a cut copy."""
    since = (datetime.date.today() - datetime.timedelta(days=WAIT_DAYS)).isoformat()
    return str(row.get("copy") or "") > since


def head(folder, key):
    """(mark, day) of a page's file, as sources.Folder reads them; ("", "") for a page nobody read."""
    try:
        with open(os.path.join(folder, "raw", key + ".tsv"), encoding="utf-8-sig") as f:
            mark, _, note = f.readline().strip().partition(" ")
    except FileNotFoundError:
        return "", ""
    return mark, note.strip()


def reader_of(row, key, folder):
    """Who reads a page next: "web", "browser", "computer", or "" when this run has it."""
    mark, day = head(folder, key)
    oldest = (datetime.date.today() - datetime.timedelta(days=sources.STALE_DAYS)).isoformat()
    poor = mark == "#cut" or (mark == "#ok" and day < oldest)
    if row["source"] in sources.BOARDS and (poor or (waits(row) and mark != "#ok")):
        return "browser" if row["source"] in LIVE else "computer"
    return "" if mark in ("#ok", "#cut") else "web"


def table(rows):
    return "".join(f"{n}\t{key}\t{url}\t{','.join(ids)}\n" for n, (key, (url, ids)) in enumerate(rows, 1))


def plan(env, folder):
    rec, web, live = store.read(env), {}, {}
    rows = [r for r in searches.due(rec) if searches.by_script(r) and r.get("source") in sources.SOURCES]
    later = [str(r["id"]) for r in rows if r["source"] == "linkedin"]
    for row in sorted((r for r in rows if r["source"] != "linkedin"), key=lambda r: r.get("last_checked") or ""):
        for page in sources.pages(row, searches.terms_of(rec, row)):
            url = page.url.replace("?content=true", "")  # with every ad's text a board is too long for this reader
            reader = reader_of(row, page.key, folder)
            if reader == "web":
                web.setdefault(page.key, (url, []))[1].append(str(row["id"]))
            elif reader == "browser" and (page.key in live or len(live) < LIVE_BOARDS):
                url = (LIVE[row["source"]] or url).format(board=urllib.parse.quote(str(row["board"])))
                live.setdefault(page.key, (url, []))[1].append(str(row["id"]))
            elif reader:
                later.append(str(row["id"]))
    os.makedirs(os.path.join(folder, "raw"), exist_ok=True)
    words = ", ".join(title_words(rec))
    store.write_file(os.path.join(folder, "plan.tsv"), table(sorted(web.items())))
    store.write_file(os.path.join(folder, "live.tsv"), table(live.items()))
    store.write_file(os.path.join(folder, "ask.md"), tasks.fill("read-pages", words=words) + "\n")
    store.write_file(os.path.join(folder, "ask-live.md"), tasks.fill("read-live", words=words) + "\n")
    count = collections.Counter(next(s for s in sources.SOURCES if k.startswith(s)) for k in web)
    ids = {name for _, names in web.values() for name in names}
    print(f"{len(web)} pages to read for {len(ids)} searches: " + ", ".join(f"{k} {n}" for k, n in count.most_common()))
    print(f"{len(live)} boards for the session's own browser: live.tsv")
    print(f"for the next run or the person's computer: searches {', '.join(dict.fromkeys(later)) or 'none'}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    parser.add_argument("folder")
    a = parser.parse_args(argv)
    plan(jsenv.load(a.env, __file__), a.folder)


if __name__ == "__main__":
    main(sys.argv[1:])
