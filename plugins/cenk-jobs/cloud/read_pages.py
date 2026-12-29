"""The search where the shell has no network: agents read the pages with a web reader, the scripts do the rest.

    read_pages.py <dir>     plans every page the due searches need: <dir>/plan.tsv (n, key, address, the searches it is
                            for), how to read one in <dir>/ask.md; the agents write <dir>/raw/<key>.tsv. Run again, it
                            plans only the pages that are still missing or failed
    then: collect.py --pages <dir>/raw --out <dir>/search.json

LinkedIn is never planned. A board this reader got only an old or a cut copy of is left to the person's computer for a
week, and said so.
"""

import argparse
import collections
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import jsenv
import searches
import sources
import store
import tasks

LEVELS = "lead manager head staff principal architect".split()
WAIT_DAYS = 7


def title_words(rec):
    """Every word of the person's searches and the levels of a title: what an agent copies the postings by."""
    own = (w for term in searches.words(rec) for w in re.findall(r"[\w+#.-]{3,}", term))
    return list(dict.fromkeys([*own, *LEVELS]))


def waits(row):
    """A board of which this machine's reader has only an old or a cut copy."""
    since = (datetime.date.today() - datetime.timedelta(days=WAIT_DAYS)).isoformat()
    return str(row.get("copy") or "") > since


def is_read(folder, key):
    try:
        with open(os.path.join(folder, "raw", key + ".tsv"), encoding="utf-8-sig") as f:
            return f.readline().startswith(("#ok", "#cut"))
    except FileNotFoundError:
        return False


def plan(env, folder):
    rec, found, computer = store.read(env), {}, []
    rows = [r for r in searches.due(rec) if searches.by_script(r) and r.get("source") in sources.SOURCES]
    for row in rows:
        if row["source"] == "linkedin" or waits(row):
            computer.append(str(row["id"]))
            continue
        for page in sources.pages(row, searches.terms_of(rec, row)):
            url = page.url.replace("?content=true", "")  # with every ad's text a board is too long for this reader
            found.setdefault(page.key, (url, []))[1].append(str(row["id"]))
    left = {k: v for k, v in sorted(found.items()) if not is_read(folder, k)}
    os.makedirs(os.path.join(folder, "raw"), exist_ok=True)
    lines = (f"{n}\t{key}\t{url}\t{','.join(ids)}\n" for n, (key, (url, ids)) in enumerate(left.items(), 1))
    store.write_file(os.path.join(folder, "plan.tsv"), "".join(lines))
    store.write_file(os.path.join(folder, "ask.md"), tasks.fill("read-pages", words=", ".join(title_words(rec))) + "\n")
    count = collections.Counter(next(s for s in sources.SOURCES if k.startswith(s)) for k in left)
    print(f"{len(left)} pages to read for {len(rows) - len(computer)} searches: "
          + ", ".join(f"{k} {n}" for k, n in count.most_common()))  # fmt: skip
    print(f"left to the person's computer: searches {', '.join(computer) or 'none'}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    parser.add_argument("folder")
    a = parser.parse_args(argv)
    plan(jsenv.load(a.env, __file__), a.folder)


if __name__ == "__main__":
    main(sys.argv[1:])
