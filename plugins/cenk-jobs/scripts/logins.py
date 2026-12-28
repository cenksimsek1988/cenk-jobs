"""The person's sign-ins: the connectors (Gmail, Calendar, Drive, Chrome) and the job sites, with what each last showed.

logins.py show [--open]              one line each; --open: only those that need the person
logins.py set <site> <status> ["<what was seen>"] [name=] [kind=connector] [link=] [fix=] [account=] [origin=person]
logins.py seen <connector> ...       connectors that answered just now
logins.py daily                      the site pages to open once a day, "<id> | <link>" each: read only
logins.py daily-done <id>=in|out|blocked ...      what those pages showed
logins.py remove <site>              refused while a job waits on it

Status: signed-in, expired (was signed in), needs-sign-in, needs-sign-up (no account yet), blocked (a bot check or terms
page), connected and needs-reconnect (connectors), excluded (a site the person's rules exclude).
A site goes by its id, its name or an alias, and a job board by any of its names: "LinkedIn Easy Apply" is LinkedIn.
"""

import argparse
import datetime
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv
import links
import model
import store

STATUSES = ("connected", "signed-in", "needs-sign-up", "expired", "needs-sign-in", "needs-reconnect", "blocked",
            "excluded", "unknown")  # fmt: skip
OK = ("connected", "signed-in")
CHECKED_DAILY = ("signed-in", "expired", "needs-sign-in")
KEYS = ("name", "kind", "fix", "link", "account", "origin")


def rows_of(rec):
    return rec["logins"].setdefault("logins", [])


def is_site(row):
    return row.get("kind", "site") == "site"


def name_of(row):
    return row.get("name") or row["id"]


def key_of(name):
    return links.site_key({"name": name})


def find(rows, ref):
    """The row a name means: by id, then name or alias, then the same site under another name; sites come first."""
    ref = ref.strip()
    rows = sorted(rows, key=lambda r: (not is_site(r), len(name_of(r))))
    tests = (
        lambda r: r["id"] == ref,
        lambda r: ref in (name_of(r), *(r.get("aliases") or [])),
        lambda r: is_site(r) and key_of(ref) in map(key_of, (name_of(r), *(r.get("aliases") or []))),
    )
    return next((r for test in tests for r in rows if ref and test(r)), None)


def waiting(rec):
    """{the row's id, or the site's name while it has no row: [the open jobs that wait for its sign-in]}"""
    rows, out = rows_of(rec), {}
    on_host = {links.workday_host(name_of(r), r.get("link")): r["id"] for r in rows if is_site(r)}
    for job_id, job in rec.jobs.items():
        site = links.login_of(job)
        if job["status"] != "account-needed" or not site:
            continue
        host, row = links.workday_host(*links.job_links(job)), find(rows, site)
        if host and host in on_host:
            known = on_host[host]
        else:
            known = row["id"] if row else site
        out.setdefault(known, []).append(job_id)
    return out


def new_id(name):
    """Example: "Workday · Acme" is "site:workday-acme"; a name that loses other letters gets a mark of its own."""
    key = key_of(name)
    slug = re.sub(r"[^a-z0-9]+", "-", key).strip("-")
    exact = slug.replace("-", " ") == re.sub(r" · ", " ", key)
    return f"site:{slug}" if slug and exact else f"site:{slug}~{hashlib.sha256(key.encode()).hexdigest()[:8]}"


def set_state(rec, ref, status, note="", **more):
    """A sign-in's new state; the one before goes into its history. A site not known yet gets a row."""
    rows = rows_of(rec)
    row = find(rows, ref)
    if row is None:
        row = _new_row(rec, ref, more.get("kind", "site"))
        rows.append(row)
    elif (row["status"], row.get("note", "")) != (status, note):
        before = {k: row[k] for k in ("checked", "status", "note", "origin") if k in row}
        row.setdefault("history", []).append(before)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    row.update({"origin": "claude", **more, "status": status, "note": note, "checked": now})
    return row


def _new_row(rec, name, kind):
    row = {"id": new_id(name) if kind == "site" else name, "name": name, "kind": kind}
    jobs = waiting(rec).get(name)
    if jobs:
        row["link"] = links.sign_in_link(rec.jobs[jobs[0]], name)
    return row


# --- the commands ---


def needs_person(row, jobs):
    """Whether the person has to sign in; jobs: how many wait for it. Example: a site they were never signed in to, with
    no job waiting on it, needs nobody."""
    if row["status"] in (*OK, "excluded"):
        return False
    return not is_site(row) or bool(jobs) or row["status"] == "expired"


def show(rec, a):
    held = waiting(rec)
    lines = []
    for row in sorted(rows_of(rec), key=lambda r: (is_site(r), name_of(r).lower())):
        jobs = held.pop(row["id"], [])
        if not a.open or needs_person(row, jobs):
            more = f", {len(jobs)} job(s) wait" if jobs else ""
            lines.append(f"{row['id']}: {row['status']}{more} | {name_of(row)} | {row.get('note') or ''}")
    return lines + [f"{site}: no row yet, {len(jobs)} job(s) wait" for site, jobs in held.items()] or ["none"]


def set_(rec, a):
    pairs, notes = {}, []
    for word in a.words:
        key, eq, value = word.partition("=")
        if eq and key in KEYS:
            pairs[key] = value
        else:
            notes.append(word)
    if len(notes) > 1:
        sys.exit(f"one text for what was seen, and {', '.join(k + '=' for k in KEYS)}: got {notes[1]!r}")
    note, cap = "".join(notes), model.CAPS["login note"]
    if len(note) > cap:
        sys.exit(f"what was seen takes {cap} characters, this has {len(note)}: nothing written")
    row = set_state(rec, a.site, a.status, note, **pairs)
    return [f"{row['id']} -> {a.status}"]


def seen(rec, a):
    found = {name: find([r for r in rows_of(rec) if not is_site(r)], name) for name in a.names}
    unknown = [name for name, row in found.items() if not row]
    if unknown:
        have = ", ".join(r["id"] for r in rows_of(rec) if not is_site(r)) or "none yet"
        sys.exit(f"no connector is named {', '.join(unknown)} (known: {have}). A new one: "
                 "logins.py set <name> connected kind=connector")  # fmt: skip
    for row in found.values():
        set_state(rec, row["id"], "connected", row["note"] if row["status"] == "connected" else "answered")
    return [f"connected: {', '.join(a.names)}"]


def daily(rec, a):
    due = [
        row
        for row in rows_of(rec)
        if is_site(row) and row["status"] in CHECKED_DAILY and row["checked"][:10] != model.today()
    ]
    bare = [name_of(row) for row in due if not row.get("link")]
    lines = [f"{row['id']} | {row['link']}" for row in due if row.get("link")]
    return [*lines, f"{len(lines)} to open today" + (f"; no link known: {', '.join(bare)}" if bare else "")]


def daily_done(rec, a):
    out = []
    for pair in a.pairs:
        name, _, word = pair.rpartition("=")
        row = find([r for r in rows_of(rec) if is_site(r)], name)
        if not row or word not in ("in", "out", "blocked"):
            sys.exit(f"<site>=in|out|blocked: got {pair!r}: nothing written")
        was_in = row["status"] in ("signed-in", "expired")
        status = {"in": "signed-in", "blocked": "blocked"}.get(word, "expired" if was_in else "needs-sign-in")
        set_state(rec, row["id"], status, "daily check")
        out.append(f"{row['id']} -> {status}")
    return out


def remove(rec, a):
    row = find(rows_of(rec), a.site)
    if not row:
        sys.exit(f"no sign-in is named {a.site!r}: logins.py show lists them")
    jobs = waiting(rec).get(row["id"])
    if jobs:
        sys.exit(f"{row['id']} stays: {', '.join(jobs)} wait on it")
    rows_of(rec).remove(row)
    return [f"{row['id']} removed"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, run, *arguments, looks=False):
        sub = commands.add_parser(name)
        for argument, options in arguments:
            sub.add_argument(argument, **options)
        sub.set_defaults(run=run, looks=looks)

    command("show", show, ("--open", {"action": "store_true"}), looks=True)
    command("set", set_, ("site", {}), ("status", {"choices": STATUSES}), ("words", {"nargs": "*"}))
    command("seen", seen, ("names", {"nargs": "+"}))
    command("daily", daily, looks=True)
    command("daily-done", daily_done, ("pairs", {"nargs": "+"}))
    command("remove", remove, ("site", {}))
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.looks:
        print("\n".join(a.run(store.read(env), a)))
        return
    with store.edit(env) as rec:
        said = a.run(rec, a)
    print("\n".join(said))


if __name__ == "__main__":
    main(sys.argv[1:])
