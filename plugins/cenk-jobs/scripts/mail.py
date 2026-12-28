"""The run's one mail check: what to ask Gmail for, and how far the last check got.

mail.py query                                 the Gmail query, then "pending: <id> ...": mails an earlier check left
mail.py done <YYYY-MM-DD> [<message id> ...]  a check is complete: the day it began, and the mails it leaves for later

The query asks for the words of an application, the subjects of job alerts, the sender of each saved alert (searches.py)
and each site the person has an account at (logins.py), from the day before the last check on, never before GMAIL_SINCE.
Mails with one of the plugin's labels (GMAIL_DONE_LABEL, GMAIL_WAITING_LABEL, GMAIL_READ_LABEL) are left out.
"""

import argparse
import datetime
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv
import model
import settings
import store
from searches import live, rows

WORDS = ("interview", "availability", "application", "assessment")
SUBJECTS = ("job matches", "new vacancies", "new offers", "job alert", "jobs for you")
LABELS = ("GMAIL_DONE_LABEL", "GMAIL_WAITING_LABEL", "GMAIL_READ_LABEL")
SENDER = re.compile(r"(?i)(?<![-\w])from:(\([^)]*\)|[^\s()]+)")  # "from:a@x", "from:(a@x OR b@y)"; never "-from:me"
MAIL_ID = re.compile(r"[A-Za-z0-9_-]{6,64}")


def domain(link):
    """The mail domain of a site: "https://boards.greenhouse.io/acme" is "greenhouse.io", "careers.acme.co.uk" is
    "acme.co.uk"."""
    parts = (urllib.parse.urlsplit(str(link or "")).hostname or "").split(".")
    long = len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "net", "ac", "gov")
    return ".".join(parts[-3 if long else -2 :]) if len(parts) > 1 else ""


def senders(rec):
    """The addresses the saved alerts come from."""
    out = []
    for row in rows(rec):
        if row.get("alert") and live(row):
            for named in SENDER.findall(str(row.get("gmail") or "")):
                out += [word for word in named.strip("()").lower().split() if word != "or"]
    return out


def sites(rec):
    """The mail domains of the sites the person has an account at."""
    logins = rec["logins"].get("logins") or []
    found = [domain(login.get("link")) for login in logins if login.get("kind", "site") != "connector"]
    return [name for name in found if name]


def since(rec):
    """The first day to ask for, "" for none. The day before the last check: Gmail counts days in Pacific time."""
    first, last = settings.value(rec.env, "GMAIL_SINCE"), (rec["searches"].get("mail") or {}).get("last")
    if not model.is_day(last):
        return first
    before = datetime.date.fromisoformat(last) - datetime.timedelta(days=1)
    return max(first, before.isoformat())


def query(rec):
    subjects = [f'subject:"{subject}"' for subject in SUBJECTS]
    froms = [f"from:{sender}" for sender in senders(rec) + sites(rec)]
    parts = ["-from:me", *(f'-label:"{settings.value(rec.env, key)}"' for key in LABELS)]
    if since(rec):
        parts.append("after:" + since(rec).replace("-", "/"))
    return " ".join([*parts, "(" + " OR ".join(dict.fromkeys([*WORDS, *subjects, *froms])) + ")"])


def done(rec, day, pending):
    held = rec["searches"].get("mail") or {}
    if not model.is_day(day) or not str(held.get("last") or "") <= day <= model.today():
        sys.exit(
            f"the day the check began is YYYY-MM-DD, from {held.get('last') or 'any day'} to today: got {day[:20]!r}"
        )
    wrong = [i for i in pending if not MAIL_ID.fullmatch(i)]
    if wrong:
        sys.exit(f"{wrong[0][:40]!r} is no Gmail message id: nothing written")
    now = datetime.datetime.now().isoformat(timespec="seconds")
    rec["searches"]["mail"] = {"last": day, "at": now, "pending": list(dict.fromkeys(pending))}
    return f"mail check of {day} recorded, {len(pending)} left for later"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    commands.add_parser("query")
    p = commands.add_parser("done")
    p.add_argument("day")
    p.add_argument("pending", nargs="*", metavar="message-id")
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command == "query":
        rec = store.read(env)
        left = (rec["searches"].get("mail") or {}).get("pending") or []
        print("\n".join([query(rec), *([f"pending: {' '.join(left)}"] if left else [])]))
        return
    with store.edit(env) as rec:
        said = done(rec, a.day, a.pending)
    print(said)


if __name__ == "__main__":
    main(sys.argv[1:])
