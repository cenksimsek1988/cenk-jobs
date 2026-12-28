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
import jsenv  # noqa: E402
import model  # noqa: E402
import store  # noqa: E402
from searches import live, rows  # noqa: E402

WORDS = ("interview", "availability", "application", "assessment")
SUBJECTS = ("job matches", "new vacancies", "new offers", "job alert", "jobs for you")
LABELS = (("GMAIL_DONE_LABEL", "Done"), ("GMAIL_WAITING_LABEL", "Waiting"), ("GMAIL_READ_LABEL", "Read"))
SENDER = re.compile(r"(?i)(?<![-\w])from:(\([^)]*\)|[^\s()]+)")  # "from:a@x", "from:(a@x OR b@y)"; never "-from:me"
MAIL_ID = re.compile(r"[A-Za-z0-9_-]{6,64}")


def domain(link):
    """The mail domain of a site: "https://boards.greenhouse.io/acme" is "greenhouse.io", "careers.acme.co.uk" is
    "acme.co.uk"."""
    parts = (urllib.parse.urlsplit(str(link or "")).hostname or "").split(".")
    long = len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "net", "ac", "gov")
    return ".".join(parts[-3 if long else -2 :]) if len(parts) > 1 else ""


def query(rec):
    env, last = rec.env, (rec["searches"].get("mail") or {}).get("last")
    since = [env["GMAIL_SINCE"]] if model.is_day(env.get("GMAIL_SINCE")) else []
    if model.is_day(last):  # the day before: Gmail counts days in Pacific time
        since.append((datetime.date.fromisoformat(last) - datetime.timedelta(days=1)).isoformat())
    senders = [s for r in rows(rec) if r.get("alert") and live(r) for found in SENDER.findall(str(r.get("gmail") or ""))
               for s in found.strip("()").lower().split() if s != "or"]  # fmt: skip
    sites = [domain(r.get("link")) for r in rec["logins"].get("logins") or [] if r.get("kind", "site") != "connector"]
    asked = [*WORDS, *(f'subject:"{s}"' for s in SUBJECTS), *(f"from:{s}" for s in (*senders, *sites) if s)]
    return " ".join([
        "-from:me",
        *(f'-label:"{env.get(key) or "cenk-jobs/" + name}"' for key, name in LABELS),
        *(["after:" + max(since).replace("-", "/")] if since else []),
        "(" + " OR ".join(dict.fromkeys(asked)) + ")",
    ])  # fmt: skip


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
