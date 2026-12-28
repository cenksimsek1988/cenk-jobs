"""The person's logins: connectors (Gmail, Google Calendar, Google Drive, Claude in Chrome, ...) and job-site sign-ins.

python -I logins.py sync                                   rebuild the job-site rows from the tracker's open jobs
python -I logins.py set <id> <status> ["<note>"] [key=value]
                                                           record a check (the note is optional: a key=value
                                                           after the status is a key; keys: name, kind, fix, link,
                                                           account,
                                                           origin=person when the person said it; claude otherwise;
                                                           another key is refused with these); a note over 120
                                                           characters is refused (0.68.0)
python -I logins.py seen <id> [<id> ...]                   the connectors that answered in this run, in one write:
                                                           each row becomes connected, checked now (a row that
                                                           was not connected: its note "answered", the earlier
                                                           state in its history). An id that is no connector
                                                           row: nothing is written, and it is named
python -I logins.py show [--open]                          one line per login; --open: only the rows that need the
                                                           person (not connected or signed in, with a job waiting,
                                                           a connector, or expired: 0.99.0)
python -I logins.py remove <id>                            remove a row and its history (a wrong or duplicate row);
                                                           refused while a job waits on it
python -I logins.py daily                                  the daily sign-in check (0.99.0): one line per site row
                                                           to open today, "<id> | <link>": kind site, signed-in,
                                                           expired or needs-sign-in, with a link, not checked
                                                           today; then a count line naming the rows with no link.
                                                           Writes nothing
python -I logins.py daily-done <id>=in|out|blocked [...]   what each page showed, in one write, note "daily check":
                                                           in signed-in; out expired when the row was signed in or
                                                           expired, else needs-sign-in; blocked (a bot check)
                                                           blocked. An id that is no site row, or another word:
                                                           nothing written
Statuses: connected (a connector that answered), signed-in (a site the person is signed in to), needs-sign-up (no
account yet: the person creates it), expired (the person was signed in and the session ended: a sign-in page where
a form was), needs-sign-in, needs-reconnect (a connector that did not answer: there is no "down"; `set <id>
needs-reconnect "<what was seen>"`), blocked (a bot check or terms page waiting on the person), excluded (the
site of an employer the person's rules exclude: no sign-in needed; sync sets it, whatever the site's last state, by
its name, the part after "·" or the employers of the jobs on it; the employers themselves are in the dashboard's
Excluded employers, not in this file), unknown (older rows only; the dashboard shows it as "not signed
in"). sync makes new site rows needs-sign-in; Claude sets needs-sign-up and expired with `set`. A row's origin says
who made its state: sync, claude (a check in a session) or person; a sync row no job waits on any more goes.
sync files each job under the row of its site, one row per site (a job board by the board's name: "LinkedIn Easy
Apply" waits under "LinkedIn"); a job whose site is not named yet (a board that only forwards) gets no row.
A site no job waits on keeps its last state: signed-in with its own note, any other state with the note "no
application waits on it (since <date>)", the earlier note kept in its history.
Example: `set "Acme Jobs" signed-in "no open job: the offer closed, 6 Nov 2026"`.
The file (LOGINS in job-search.env) is the one place login state lives: the dashboard's Logins and its "Do now"
list read it, and each job-site row points at the tracker's jobs by id instead of repeating them. Claude writes it at
every session's setup check: a connector's status from one cheap call, a site's from what the person or the browser
showed. Add --env <job-search.env> anywhere to pick the env file. Every write goes through recordlib.py (STALE, exit
3: run the command again). The file is read and written through loginlib.py, in its own version: in a version 2 file
a row is shown by its name, and set, seen and remove find it by that, by an id it had before, an alias or its stored
id, never by another name of its site; the line names the id as typed. A new name there becomes a row that the write
joins to the row of its site. Example: `set "LinkedIn Easy Apply" signed-in "signed in"` sets the LinkedIn row
whose alias it is; `remove "LinkedIn Jobs"` is refused when no row has that name.
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import loginlib  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import JOB_BOARD, PER_EMPLOYER, employer_link, job_urls, login_of, workday_host  # noqa: E402
from trackerlib import PAGES_BEHIND, SYNC_NOTE, made_by_sync, site_key  # noqa: E402
from trackerlib import capped, known_pairs, set_login, waits_on_account  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")  # a site's name in full on any console

STATUSES = recordlib.vocabulary("logins", "status")
OK = ("connected", "signed-in")
DAILY = ("signed-in", "expired", "needs-sign-in")  # the site rows the daily check opens (0.99.0)
SET_KEYS = ("name", "kind", "fix", "link", "account", "origin")  # the keys set takes (0.68.0): the ones read
args = sys.argv[1:]
env_arg = None
if "--env" in args:
    i = args.index("--env")
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_arg = args[i + 1]
    del args[i:i + 2]
env = jsenv.load(env_arg, __file__)
PATH = env.path("LOGINS")
now = datetime.datetime.now().replace(microsecond=0).isoformat()


BASE = ""
DEFAULT = {"_about": "Login state: connectors and job-site sign-ins. Written by Claude at each setup check.",
           "logins": []}


def load():
    global BASE
    # A version 2 file's rows take their jobs from the store's live rows; a version 1 file never reads them.
    listed, BASE = loginlib.load(env, DEFAULT, loginlib.RAISE, live)
    if loginlib.version_of(listed) != 2:
        loginlib.checked_ids(env, listed)  # a row with no id, or two of one id: as a version 2 file says it
    return {"logins": listed}


def save(data):
    loginlib.save(env, data["logins"], BASE, "logins.py", DEFAULT)


def live():
    """The live jobs, for a version 2 file's rows. sync and remove read the tracker as before (a fault stops them);
    the other commands need none: a tracker they cannot read (missing, no JSON: the store's own line) gives
    loginlib.UNKNOWN (every listed job kept)."""
    if args[0] in ("sync", "remove"):
        return st.jobs("live")
    try:
        return st.jobs("live") if env.get("TRACKER") else loginlib.UNKNOWN
    except (OSError, ValueError, SystemExit):  # SystemExit: the store's one line for a tracker it cannot read
        return loginlib.UNKNOWN


def is_pair(arg):
    """True when an argument is a key=value pair: a word key, and the key one of SET_KEYS or no space in it."""
    key, eq, _ = arg.partition("=")
    return bool(eq) and bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)) and (key in SET_KEYS or " " not in arg)


def ref(name, same_site=False):
    """The id of the row a name finds: in a version 2 file its id, its name, an earlier id or alias, or its stored id
    (loginlib.find); with same_site (sync filing a job, as version 1's sync does) the row of its site too; in a
    version 1 file the name itself, as before."""
    row = loginlib.find(list(rows.values()), name, same_site) if V2 else None
    return row["id"] if row else name


if not args or args[0] not in ("sync", "set", "seen", "show", "remove", "daily", "daily-done") \
        or (args[0] == "remove" and len(args) != 2) or (args[0] == "daily" and len(args) != 1) \
        or (args[0] in ("seen", "daily-done") and len(args) < 2) or (args[0] == "set" and len(args) < 3):
    sys.exit(cli.usage(__doc__, __file__))
# sync takes no argument, show only --open; the others no option.
unknown = args[1:] if args[0] == "sync" else [a for a in args[1:] if a != "--open"] if args[0] == "show" else \
    [a for a in args[1:] if a.startswith("--")]
if unknown:
    sys.exit(f"unknown option or argument {unknown[0]}: logins.py --help lists them; nothing written")
# The tracker and PIPELINE through the store, each read once, at its first use, as each command read them before:
# sync: an unset or missing TRACKER ends in one line, PIPELINE unset or missing {}; the others: an unset TRACKER {}.
st = jobstore.open(env) if args[0] == "sync" else jobstore.open(env, unset={"tracker": {}})
data = load()
V2 = loginlib.version_of(data["logins"]) == 2
rows = {r["id"]: r for r in data["logins"]}
if args[0] == "remove":
    login_id = args[1]
    key = ref(login_id)
    if key not in rows:
        sys.exit(f"no login {login_id!r}: `logins.py show` lists them")
    waiting = sorted(set(rows[key].get("jobs") or []) | {
        j["id"] for j in st.jobs("live") if j.get("id") and waits_on_account(j) and login_of(j) == key})
    if waiting:
        sys.exit(f"{login_id} is kept: {len(waiting)} job(s) wait on it ({', '.join(waiting[:5])})")
    del rows[key]
    data["logins"] = sorted(rows.values(), key=lambda r: (r.get("kind") != "connector", r["id"]))
    save(data)
    print(login_id, "removed")
    print(PAGES_BEHIND)
elif args[0] == "sync":
    st.tracker()  # the tracker is read here, first, as before
    waiting, links = {}, {}
    # A Workday site is one row per tenant host: a row named by its host (older syncs) takes the employer's name, or
    # goes into the named row of the same host; a job matches the row on its host, whatever the employer's spelling.
    # Seen: a "Workday · <Employer>" row with 0 jobs while a job on its host waited under the host's name.
    on_host = {}
    for job in st.jobs("all"):
        h = workday_host(*job_urls(job))
        if h:
            on_host.setdefault(h, ref(login_of(job), True))
    named = {}
    for row in [r for r in rows.values() if r.get("kind", "site") == "site"]:
        h = workday_host(row["id"], row.get("link") or "")
        if h and row["id"].lower() != h:
            named.setdefault(h, row["id"])
    for row in [r for r in rows.values() if r.get("kind", "site") == "site" and workday_host(r["id"]) == r["id"].lower()]:
        h = row["id"].lower()
        target = named.get(h) or (on_host.get(h) if on_host.get(h) in rows else "")
        if target == row["id"]:
            continue  # the login its jobs give is this row itself (a job with no employer): it stays as it is
        if target:
            # The named row stays; the host row's last state goes into its history.
            del rows[row["id"]]
            rows[target].setdefault("history", []).append(
                {k: row[k] for k in ("checked", "status", "note") if k in row} | {"was": row["id"]})
            named[h] = target
        elif h in on_host:
            del rows[row["id"]]
            name = on_host[h]
            row.update(id=name, name=name, link=row.get("link") or f"https://{h}")
            rows[name] = row
            named[h] = name
    # One row per site: a job waits under the row already kept for its site, whatever its spelling, never a second
    # one (seen 20 Nov 2026: "linkedin" rows made beside a signed-in "LinkedIn" one asked for a sign-in). Of
    # several, the plainest name, as export_dashboard.merge_logins keeps.
    same_site = {}
    for row in sorted((r for r in rows.values() if r.get("kind", "site") == "site"),
                      key=lambda r: (len(str(r.get("name") or r["id"])), r["id"])):
        same_site.setdefault(site_key(row), row["id"])
    for job in st.jobs("live"):
        if waits_on_account(job) and job.get("id"):  # a row with no id waits on nothing (0.81.1)
            login = named.get(workday_host(*job_urls(job))) or login_of(job)
            if not login:
                continue  # no site named yet (a job board that only forwards): export_dashboard.py --check names it
            login = ref(login, True)
            if login not in rows:
                login = same_site.setdefault(site_key({"id": login}), login)
            waiting.setdefault(login, []).append(job["id"])
            if not links.get(login):
                links[login] = employer_link(job, login)
    for row in list(rows.values()):
        if row.get("status") == "banned":  # the older name of the state
            row["status"] = "excluded"
        if row.get("kind", "site") == "site":
            row["jobs"] = sorted(waiting.pop(row["id"], []))
            # An employer's own site is never signed in to through a job board's page.
            if PER_EMPLOYER.search(row["id"]) and JOB_BOARD.search(row.get("link") or ""):
                row["link"] = ""
            row["link"] = row.get("link") or links.get(row["id"], "")
            # A row sync made earlier that no job waits on any more goes; a row Claude set by hand stays, and says
            # that nothing waits on it, so an old "Sign in ..." never reads as a request (seen 20 Nov 2026: a sign-in
            # done for jobs already sent).
            if not row["jobs"] and made_by_sync(row):
                del rows[row["id"]]
            elif not row["jobs"] and row.get("status") not in OK + ("excluded",) \
                    and not str(row.get("note") or "").startswith("no application waits"):
                row.setdefault("history", []).append({k: row[k] for k in ("checked", "status", "note") if k in row})
                row["note"] = f"no application waits on it (since {now[:10]})"
            elif row["jobs"] and str(row.get("note") or "").startswith("no application waits"):
                # A job waits on it again: the note before sync's goes back (the last one in its history).
                earlier = next((h["note"] for h in reversed(row.get("history") or []) if isinstance(h, dict)
                                and h.get("note") and not str(h["note"]).startswith("no application waits")), "")
                # sync's own note only on a row sync made: on another, made_by_sync would read it as sync's
                row["note"] = earlier or (SYNC_NOTE if made_by_sync(row) else "")
    for site, ids in waiting.items():
        rows[site] = {"id": site, "name": site, "kind": "site", "status": "needs-sign-in", "origin": "sync",
                      "checked": now, "note": SYNC_NOTE, "jobs": sorted(ids), "link": links.get(site, "")}
    # Excluded employers are listed in the dashboard's Excluded employers (employerlib.excluded_list), not here: rows of
    # kind "employer" from older versions go, and a job site of an excluded employer is marked excluded.
    for rid in [k for k, r in rows.items() if r.get("kind") == "employer"]:
        del rows[rid]
    import employerlib as el
    pipeline = st.pipeline("all")
    excluded = el.excluded_list(env, st.jobs("all"), pipeline)  # an excluded employer's ended jobs too
    on_site = {}  # login id -> the employers of the tracker's jobs on it
    for job in st.jobs("all"):
        on_site.setdefault(ref(login_of(job), True), set()).add(job.get("company") or "")
    for site in [r for r in rows.values() if r.get("kind", "site") == "site" and not r.get("jobs")]:
        # Whatever its last state: "Workday · Acme", expired, is Acme's own site (employerlib.excluded_site).
        hit = el.excluded_site(site, excluded, on_site.get(site["id"], ()))
        note = f"employer excluded: {hit['employer']}, see the dashboard's Excluded employers" if hit else ""
        if hit and (site.get("status"), site.get("note")) != ("excluded", note):
            site.setdefault("history", []).append({k: site[k] for k in ("checked", "status", "note") if k in site})
            site.update(status="excluded", note=note, checked=now)
    data["logins"] = sorted(rows.values(), key=lambda r: (r.get("kind") != "connector", r["id"]))
    save(data)
    print(f"{sum(1 for r in data['logins'] if r.get('kind', 'site') == 'site')} sites, "
          f"{sum(1 for r in data['logins'] if r.get('kind') == 'connector')} connectors -> {PATH}")
elif args[0] == "set":
    login_id, status, more = args[1], args[2], args[3:]
    # The note is optional: a fourth word that is a key=value pair is a key, never the note (as track.py sent).
    note = more.pop(0) if more and not is_pair(more[0]) else ""
    if status not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)}")
    # A check is a wish to record: a note over its cap or a key no reader knows is refused, nothing written (0.68.0).
    extra = known_pairs(more, SET_KEYS, False, "logins.py set")
    # 0.97.0: the status alone is the state; the note is free text, never read for it (0.96.0 refused a signed-in
    # note holding "sign" or "login": seen 13 Dec 2026, "Signed in by a login link" had to be reworded).
    set_login(rows, ref(login_id), status, capped("login note", note, False), extra, now)
    data["logins"] = sorted(rows.values(), key=lambda r: (r.get("kind") != "connector", r["id"]))
    save(data)
    print(login_id, "->", status)
    print(PAGES_BEHIND)
elif args[0] == "daily":
    # 0.99.0: once a day each site the person has or needs a sign-in on, one page each, read only (no click, form or
    # retry: a bot check must not trip). Seen 14 Dec 2026: a site that signed the person out was found only at a form.
    due, no_link = [], []
    for r in data["logins"]:
        if r.get("kind", "site") != "site" or r.get("status") not in DAILY \
                or str(r.get("checked") or "")[:10] == now[:10]:
            continue
        (due if r.get("link") else no_link).append(r)
    for r in due:
        print(f"{r['id']} | {r['link']}")
    print(f"{len(due)} sites to check today" + (f"; no link, not checked: {', '.join(r['id'] for r in no_link)}"
                                                 if no_link else ""))
elif args[0] == "daily-done":
    seen = []
    for pair in args[1:]:
        login_id, eq, word = pair.rpartition("=")
        row = rows.get(ref(login_id)) if eq else None
        if word not in ("in", "out", "blocked") or not row or row.get("kind", "site") != "site":
            sys.exit(f"daily-done takes <site id>=in|out|blocked: got {pair!r}: nothing written")
        seen.append((login_id, row, word))
    for login_id, row, word in seen:
        status = {"in": "signed-in", "blocked": "blocked"}.get(word) or (
            "expired" if row.get("status") in ("signed-in", "expired") else "needs-sign-in")
        set_login(rows, row["id"], status, "daily check", [], now)
        print(login_id, "->", status)
    data["logins"] = sorted(rows.values(), key=lambda r: (r.get("kind") != "connector", r["id"]))
    save(data)
    print(PAGES_BEHIND)
elif args[0] == "seen":
    ids = list(dict.fromkeys(args[1:]))
    other = [i for i in ids if rows.get(ref(i), {}).get("kind") != "connector"]
    if other:
        # A guessed id would make a second row for one connector: the rows are named, and `set` makes a new one.
        have = ", ".join(r["id"] for r in data["logins"] if r.get("kind") == "connector") or "none yet"
        sys.exit(f"no connector row: {', '.join(other)} (connectors: {have}). Nothing written. A new one: logins.py "
                 "set <id> connected \"<what was seen>\" kind=connector name=<Name>")
    for login_id in ids:
        row = rows[ref(login_id)]
        if row.get("status") != "connected":
            row.setdefault("history", []).append({k: row[k] for k in ("checked", "status", "note", "origin")
                                                  if k in row})
            row["note"] = "answered"
        row.update(status="connected", checked=now, origin="claude")
    save(data)
    print("connected:", ", ".join(ids))
    print(PAGES_BEHIND)
else:
    for r in data["logins"]:
        if "--open" in args and (r.get("status") in OK + ("excluded",) or not (
                r.get("kind") == "connector" or r.get("jobs") or r.get("status") == "expired")):
            continue
        print(f"{r['id']:32} {r.get('kind') or '':9} {r.get('status') or '-':15} {len(r.get('jobs') or [])} jobs  "
              f"{str(r.get('note') or '')[:60]}")
