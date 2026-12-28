"""LinkedIn, read by an agent in the person's own Chrome: which pages, and what it read. No script opens LinkedIn.

linkedin.py plan --dir <dir> [--done <n>]     a line a due search: <id> | <site> | <address> | <file> | <place>;
                                              "<id> | needs geo | <address> | <place>": the reader looks the place's
                                              number up there (searches.py set <id> geo=<number>), then plan again with
                                              --done <the pages read so far>
linkedin.py save <file> --dir <dir>           what the reader wrote, checked, for collect.py --linkedin <dir>
linkedin.py wait                              the random pause between two pages or conversations
linkedin.py messages <conversation id>=<time> ...    which conversations hold a message not handled yet
linkedin.py handled <conversation id> <time>         handled up to that message

At most 10 pages and 60 posting texts a run, 8 to 20 seconds apart. The reader writes {"row": <id>, "place": <the place
the page showed>, "geo": <its number>, "postings": [{"id", "title", "company", "place", "date", "text", "fit"}]}; fit:
true when the text it read is one of the person's roles, whatever the title says.
"""

import argparse
import datetime
import json
import os
import random
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv
import places
import searches
import store
from posting import Posting, day
from sources import MIN_TEXT, Answer

PAGES, TEXTS = 10, 60  # a run: a signed-in account is read like a person reads
GAP = (8.0, 20.0)
MARGIN = 2 * 3600  # the window reaches this far behind the last read, which ended before the pages were opened
SEARCH = "https://www.linkedin.com/jobs/search-results/?"  # takes a place's number only, never its name
LOOKUP = "https://www.linkedin.com/jobs/search/?"  # takes a name and lands on an address with the number
REMOTE = re.compile(
    r"(?i)\b(remote|remotely|da remoto|in remoto|telelavoro|uzaktan|work from (home|anywhere)|distributed team)\b"
)
CARD = re.compile(r"(?:Selected,\s+)?(.*?)(?:\s+\(Verified job\))?")  # the page's own words around a title


def slashed(path):
    return path.replace(os.sep, "/")


# --- the plan ---


def address(row, words):
    """The search page: any of the terms, in the row's place, newest first, since the search was read last."""
    seconds = int((datetime.datetime.now() - searches.start(row)).total_seconds()) + MARGIN
    keywords = " OR ".join(f'"{w}"' if " " in w else w for w in words)
    return SEARCH + urllib.parse.urlencode(
        {"keywords": keywords, "geoId": row["geo"], "f_TPR": f"r{seconds}", "sortBy": "DD"}
    )


def pages(rec, done=0):
    """(the pages of today, the due searches that wait), the one read longest ago first. A page is {row, place,
    address}, or {row, place, lookup} for a search whose place has no number yet. A held site has none."""
    due = [row for row in searches.due(rec) if row.get("source") == "linkedin"]
    due.sort(key=lambda row: str(row.get("last_checked") or ""))
    left = max(PAGES - done, 0)
    today = []
    for row in due[:left]:
        page = {"row": str(row["id"]), "place": " ".join(str(row.get("place") or "").split())}
        if row.get("geo"):
            page["address"] = address(row, searches.terms_of(rec, row))
        else:
            page["lookup"] = LOOKUP + urllib.parse.urlencode({"location": page["place"]})
        today.append(page)
    return today, due[left:]


def plan(rec, folder, done):
    held = searches.holds(rec).get("linkedin")
    if held:
        return [
            f"LinkedIn is held since {held['since']}: {held['cause']}: read nothing until searches.py release linkedin"
        ]
    today, later = pages(rec, done)
    lines = []
    for page in today:
        if "address" in page:
            site = searches.find(rec, page["row"])[0]["site"]
            file = slashed(os.path.join(folder, f"{page['row']}.hand.json"))
            lines.append(f"{page['row']} | {site} | {page['address']} | {file} | {page['place']}")
        else:
            lines.append(f"{page['row']} | needs geo | {page['lookup']} | {page['place']}")
    if later:
        lines.append(f"stay due, {PAGES} pages a run: {', '.join(str(r['id']) for r in later)}")
    os.makedirs(folder, exist_ok=True)
    return [
        *lines,
        f"{len(today)} page(s) to read in Chrome, at most {TEXTS} posting texts; then linkedin.py save each file",
    ]


# --- what the reader wrote ---


def save(rec, file, folder):
    """Refused whole when an id and its title may not be from one card: a wrong pair is a wrong application."""

    def wrong(what):
        sys.exit(f"{os.path.basename(file)}: {what}: nothing saved")

    try:
        with open(file, encoding="utf-8-sig") as f:
            hand = json.load(f)
        row, geo, cards = str(int(hand["row"])), str(hand.get("geo") or ""), hand["postings"]
        ids = [str(card["id"]) for card in cards]
    except (OSError, ValueError, KeyError, TypeError) as fault:
        wrong(f'no hand-back {{"row", "place", "geo", "postings": [{{"id", "title", ...}}]}} ({type(fault).__name__})')
    if not any(r.get("source") == "linkedin" and str(r["id"]) == row for r in searches.rows(rec)):
        wrong(f"no LinkedIn search {row}")
    if re.fullmatch(r"\d+\.hand\.json", os.path.basename(file)) and os.path.basename(file) != f"{row}.hand.json":
        wrong(f"it holds the search {row}")
    if geo and not geo.isdecimal() or not all(re.fullmatch(r"\d{6,}", i) for i in ids):
        wrong("geo and every posting's id are LinkedIn's numbers")
    if len(set(ids)) < len(ids) or not all(str(card.get("title") or "").strip() for card in cards):
        wrong("a posting is there twice, or has no title")
    store.write_file(os.path.join(folder, f"{row}.json"), store.to_text({**hand, "geo": geo}))
    texts = sum(len(str(card.get("text") or "")) >= MIN_TEXT for card in cards)
    return [f"saved: {row} {len(cards)} cards {texts} texts"]


class Chrome:
    """The saved pages, as the collector reads them (sources.py names what a reader answers)."""

    def __init__(self, folder):
        self.folder = folder

    def read(self, row):
        try:
            with open(os.path.join(self.folder or "", f"{row['id']}.json"), encoding="utf-8-sig") as f:
                page = json.load(f)
            cards = page["postings"]
        except FileNotFoundError:
            return Answer([], "not read in the person's Chrome", "chrome")
        except (ValueError, KeyError, TypeError) as fault:
            return Answer([], f"its page cannot be read ({type(fault).__name__})", "fail")
        if not of_place(row, page):
            return Answer([], f"the page showed another place, {str(page.get('place'))[:40]!r}", "fail")
        return Answer([of_card(row, card) for card in cards])


def of_place(row, page):
    """Whether a page is of the search's place: by its number, else by its name. Example: "Rome, Lazio, Italy" is for
    "Rome", "Milan, Lombardy, Italy" is not for "Italy"."""
    if page.get("geo") and row.get("geo"):
        return str(page["geo"]) == str(row["geo"])
    shown = places.english(str(page.get("place") or "").split(",")[0]).strip()
    wanted = [places.english(name).strip() for name in places.terms(row.get("place"))]
    return not shown or not wanted or shown in wanted


def of_card(row, card):
    """One card as a posting. A remote search returns office jobs too: a card that names no work mode is remote when its
    text says so, an office job when the text does not, and unclear with no text."""
    text, place = str(card.get("text") or ""), str(card.get("place") or "").strip()
    remote = {"remote": True, "hybrid": False, "on-site": False}.get(places.mode_key(place))
    unclear = remote is None and row.get("mode") == "remote" and not text
    if remote is None and row.get("mode") == "remote" and REMOTE.search(text):
        remote = True
    return Posting(
        title=CARD.fullmatch(" ".join(str(card["title"]).split()))[1],
        employer=str(card.get("company") or "").strip(),
        url=f"https://www.linkedin.com/jobs/view/{card['id']}/",
        places=[place] if place else [],
        remote=remote,
        date=day(card.get("date")),
        text=text if len(text) >= MIN_TEXT else "",
        fit=card.get("fit") is True and bool(text),
        unclear=unclear,
    )


# --- messages ---


def conversations(rec):
    """The file, and {conversation id: {"last": the newest message handled, "on": the day}}."""
    file = store.path(rec.env, "linkedin-messages")
    try:
        with open(file, encoding="utf-8-sig") as f:
            return file, json.load(f)["conversations"]
    except FileNotFoundError:
        return file, {}
    except (ValueError, KeyError, TypeError) as fault:
        sys.exit(
            f"{store.shown(rec.env, file)} cannot be read ({type(fault).__name__}): put it back from its last good copy"
        )


def moment(text):
    try:
        return datetime.datetime.fromisoformat(text.strip()[:16]).isoformat(timespec="minutes")
    except ValueError:
        sys.exit(f"a message's time is YYYY-MM-DDTHH:MM: got {text[:30]!r}")


def messages(rec, pairs):
    held, lines = conversations(rec)[1], []
    for pair in pairs:
        name, _, when = pair.rpartition("=")  # an id may hold "=", a time does not
        lines.append(("new " if moment(when) > (held.get(name) or {}).get("last", "") else "handled ") + name)
    return lines


def handled(rec, name, when):
    store.at_home(rec.env)
    file, held = conversations(rec)
    held[name] = {
        "last": max(moment(when), (held.get(name) or {}).get("last", "")),
        "on": datetime.date.today().isoformat(),
    }
    store.write_file(file, store.to_text({"conversations": held}))
    return [f"{name}: handled up to {held[name]['last']}"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    p = commands.add_parser("plan")
    p.add_argument("--dir", required=True)
    p.add_argument("--done", type=int, default=0)
    p = commands.add_parser("save")
    p.add_argument("file")
    p.add_argument("--dir", required=True)
    commands.add_parser("wait")
    commands.add_parser("messages").add_argument("pairs", nargs="+", metavar="id=time")
    p = commands.add_parser("handled")
    p.add_argument("name", metavar="id")
    p.add_argument("time")
    a = parser.parse_args(argv)
    if a.command == "wait":
        pause = random.uniform(*GAP)
        time.sleep(pause)
        print(f"waited {pause:.0f} s")
        return
    env = jsenv.load(a.env, __file__)
    with store.lock(env):
        rec = store.read(env)
        if a.command == "plan":
            said = plan(rec, os.path.abspath(a.dir), a.done)
        elif a.command == "save":
            said = save(rec, a.file, os.path.abspath(a.dir))
        else:
            said = messages(rec, a.pairs) if a.command == "messages" else handled(rec, a.name, a.time)
    print("\n".join(said))


if __name__ == "__main__":
    main(sys.argv[1:])
