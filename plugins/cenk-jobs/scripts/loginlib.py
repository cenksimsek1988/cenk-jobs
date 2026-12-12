"""The logins file (LOGINS) in two versions (a library): every script reads and writes it through here.

The switch is the file's own "version": absent, null or 1, today's rows (each by its "id", the name a command takes); 2,
each row's "id" is its site id and "name" the name it is shown by, with "aliases" (the other names it had),
"listed" (the jobs a version 1 row listed that the read cannot find again: waiting with no site named) and no
"jobs". No command writes a version 2 file from a version 1 one: to_v2 makes the content, for the tests and the
migration. A version this module does not know is refused in one line.

    rows, base = loginlib.load(env, jobs=lambda: st.jobs("live"))  # today's row shape on both versions
    row = loginlib.find(rows, "LinkedIn Easy Apply")
    loginlib.save(env, rows, base, "logins.py")  # the file's own version; STALE (exit 3) as recordlib

The rows a version 2 file gives: "id" the name it is shown by (unique in the file: two rows of one name are shown
by the id each had before, its first alias, else by their stored id; a row with no name by its stored id), the
stored keys, "site" its stored id, and "jobs" made at the read: the live account-needed jobs filed on it as logins.py
sync files them (its Workday tenant host, then the site login_of names, through find), and its listed jobs still
waiting with no site named. The caller gives the jobs (a list, or a function called for a version 2 file only;
it gives UNKNOWN when it cannot read them, and every listed job then counts as waiting). A version 1 file's rows
are the file's own, unchanged. Both are a Rows list: rows.version says which file they came from.

One site is what trackerlib.site_key says, plus logins.py sync's Workday rule (a row named by its tenant host is the
site of the row whose link is on that host). Stored ids follow it (site_id, store): a connector keeps its id; a job
board its name ("linkedin", "indeed"); any other site "site:" and the slug of its site key, with "~" and 8 hex of
the key's sha256 when the slug loses a character. Example: "Acme Careers" -> site:acme-careers; "Workday · Acme"
-> site:workday-acme~<8 hex>; "Müller Karriere" and "Möller Karriere" get two ids.
"""
import copy
import errno
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recordlib  # noqa: E402
from trackerlib import BOARD_NAME, job_urls, login_of, made_by_sync, site_key, workday_host  # noqa: E402

# 0.96.0: a row's state is its status alone. A note that asks the person to sign in or to make an account contradicts
# a row that reads connected or signed in: logins.py set refuses it, and migrate_records.py --records-2 sets an older
# one needs-sign-in. No reader looks at the note. Example: signed-in with "sign in again on Monday": refused.
ASKS_SIGN_IN = re.compile(r"(?i)\b(sign[ -]?in|log[ -]?in|sign[ -]?up|register|(create|make|open)\b.{0,20}\baccount)\b")
NOT_ASKING = re.compile(r"(?i)\b(signed[ -]in|logged[ -]in|no (sign[ -]?in|account|login))\b")


def asks_sign_in(note):
    return bool(ASKS_SIGN_IN.search(NOT_ASKING.sub("", note or "")))

VERSIONS = (1, 2)
RAISE = object()  # absent=RAISE: a file with no "logins" list ends in one line, exit 1 (logins.py)
UNKNOWN = object()  # what a jobs function gives when it cannot read the jobs: every listed job counts as waiting
DERIVED = ("site", "jobs")  # keys a version 2 row gets at the read and never stores
STATE = ("status", "checked", "note", "fix", "link")  # what export_dashboard.merge_logins takes from the last check


class Rows(list):
    """The rows of a logins file in today's shape; .version: the file's version (1 or 2)."""

    def __init__(self, items=(), version=1):
        super().__init__(items)
        self.version = version


def version_of(rows):
    """The version the rows came from: 2 for a version 2 file's rows, else 1."""
    return getattr(rows, "version", 1)


def _where(env):
    return recordlib.shown(env, recordlib.path(env, "logins")) if env is not None else "LOGINS"


def version(env, data):
    """The file content's version, 1 when it names none; an unknown one exits in one line."""
    v = data.get("version", 1) if isinstance(data, dict) else 1
    v = 1 if v is None else v  # "version": null reads as version 1, as the base read such a file
    if v not in VERSIONS or isinstance(v, bool):
        sys.exit(f"{_where(env)}: logins version {v!r} is not known (this plugin reads 1 and 2): nothing read")
    return v


def _digest(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:8]


def key_id(key):
    """The stored id of a site key: a job board's name as it is; else site:<slug>, with ~<8 hex> when the slug loses
    a character, so two keys never share an id. Example: "acme careers" -> site:acme-careers."""
    if BOARD_NAME.fullmatch(key):
        return key
    slug = re.sub(r"[^a-z0-9]+", "-", key).strip("-")
    return "site:" + slug if slug and slug.replace("-", " ") == key else f"site:{slug}~{_digest(key)}"


def _host_named(row):
    """The Workday tenant host a site row is named by (an older sync's row), or ""."""
    if row.get("kind") != "site":
        return ""
    rid = str(row.get("id") or "")
    host = workday_host(rid)
    return host if host and host == rid.lower() else ""


def _tenant(row):
    """The tenant host of a site row named otherwise, as logins.py sync's "named" map takes it, or ""."""
    if row.get("kind") != "site":
        return ""
    rid = str(row.get("id") or "")
    host = workday_host(rid, row.get("link") or "")
    return host if host and rid.lower() != host else ""


def _key(row):
    """What makes two rows one site: a connector its id; a version 2 row its stored id; any other row the stored id
    of its site key (never a key made again from a loaded row's shown name)."""
    if row.get("kind", "site") == "connector":
        return ("connector", row.get("id"))
    return ("site", row["site"] if row.get("site") else key_id(site_key(row)))


def site_id(row):
    """The stored id one row gets alone: a version 2 row's own; a connector's id; else key_id of its site_key."""
    if row.get("site"):
        return row["site"]
    if row.get("kind", "site") == "connector":
        return str(row.get("id") or "")
    return key_id(site_key(row))


def _plainest(rows):
    return sorted(rows, key=lambda r: (len(str(r.get("name") or r.get("id") or "")), str(r.get("id") or "")))


def _same_site(row, key):
    """True when a site row is the site of a site key: a version 2 row by its stored id (key_id of the key), never by
    a key made again from the name it is shown by; a row with no stored id by its own site key."""
    return row.get("site") == key_id(key) if row.get("site") else site_key(row) == key


def find(rows, ref, same_site=True):
    """The row a reference names: its exact id, then its name, then an alias, then its stored id, then (site rows
    only, and only with same_site) the row of its site (_same_site), the plainest name first as logins.py sync takes
    it; None when none does. In the name, alias and stored id steps a site row comes before a connector, and a
    connector is found only by its own id (its stored one), name or alias. A command acting on the row the person
    named passes same_site=False; filing a job on its site (sync, views, check_setup, signed-in) keeps it. Example:
    "LinkedIn Easy Apply" finds the LinkedIn row; "Möller Karriere" never finds "Müller Karriere"."""
    ref = str(ref or "").strip()
    if not ref:
        return None
    rows = [r for r in rows if isinstance(r, dict)]
    row = next((r for r in rows if r.get("id") == ref), None)
    if row is not None:
        return row
    ordered = [r for r in rows if r.get("kind", "site") == "site"] + \
        [r for r in rows if r.get("kind", "site") != "site"]
    for match in (lambda r: r.get("name") == ref, lambda r: ref in (r.get("aliases") or []),
                  lambda r: r.get("site") == ref):
        row = next((r for r in ordered if match(r)), None)
        if row is not None:
            return row
    if not same_site:
        return None
    key = site_key({"id": ref})
    return next((r for r in _plainest(r for r in rows if r.get("kind", "site") == "site") if _same_site(r, key)),
                None)


def names(rows):
    """{every other name of a version 2 row: its id}: its aliases and its stored id, never one that is another
    row's shown id; {} for a version 1 file's rows."""
    if version_of(rows) != 2:
        return {}
    shown = {r.get("id") for r in rows}
    out = {}
    for r in rows:
        for other in [*(r.get("aliases") or []), r.get("site")]:
            if other and other not in shown:
                out.setdefault(other, r["id"])
    return out


def _shown(stored):
    """The id each stored row is shown by: its name; two rows of one name each by its first alias, else its stored
    id; a row with no name by its stored id. Every shown id is unique."""
    counts = {}
    for s in stored:
        if s.get("name"):
            counts[s["name"]] = counts.get(s["name"], 0) + 1
    out = []
    for s in stored:
        name = s.get("name")
        if name and counts[name] == 1:
            out.append(name)
        else:
            alias = next((a for a in s.get("aliases") or [] if a not in counts), None) if name else None
            out.append(alias or s["id"])
    # A shown id that is still twice (a name equal to another row's alias or stored id): each by its stored id, until
    # none is twice. Stored ids are unique (_view refuses two rows of one), so this ends.
    while True:
        seen = {}
        for i, shown in enumerate(out):
            seen.setdefault(shown, []).append(i)
        twice = [i for ids in seen.values() if len(ids) > 1 for i in ids if out[i] != stored[i]["id"]]
        if not twice:
            return out
        for i in twice:
            out[i] = stored[i]["id"]


def checked_ids(env, stored):
    """The rows when each is an object with an id and no id is twice, else one line naming the row, exit 1: both
    versions the same answer (logins.py reads a version 1 file through it)."""
    for n, s in enumerate(stored, 1):
        if not isinstance(s, dict):
            sys.exit(f"{_where(env)}: logins row {n} is no object: nothing read")
        if not isinstance(s.get("id"), str) or not s["id"]:
            sys.exit(f"{_where(env)}: logins row {n} has no id: nothing read")
    ids = [s["id"] for s in stored]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        sys.exit(f"{_where(env)}: two logins rows have the id {twice[0]!r}: nothing read")
    return stored


def _view(env, stored, jobs):
    """Today's rows of a version 2 file's rows, each with the jobs that wait on it."""
    checked_ids(env, stored)
    out = Rows(version=2)
    for s, shown in zip(stored, _shown(stored)):
        row = {"id": shown}
        row.update((k, copy.deepcopy(v)) for k, v in s.items() if k not in ("id",) + DERIVED)
        row.update(site=s["id"], jobs=[])
        out.append(row)
    if not out:
        return out
    if jobs is None:
        raise ValueError("loginlib: a version 2 file's rows need the live jobs: pass jobs=")
    live = jobs() if callable(jobs) else jobs
    if live is UNKNOWN:
        # The caller cannot read the jobs (TRACKER unset or unreadable for a command that needs none): every listed
        # job counts as still waiting, so a write keeps it.
        for row in out:
            row["jobs"] = sorted(dict.fromkeys(row.get("listed") or []))
        return out
    # As logins.py sync files a waiting job: the row of its Workday tenant host ("named": a row linked on that host,
    # else a lone row named by the host, which sync renames and keeps), else the site login_of names (find), else
    # none; a job naming no site: on each row that lists it.
    named = {}
    for row in out:
        host = _tenant(row)
        if host:
            named.setdefault(host, row)
    for row in out:
        host = _host_named(row)
        if host:
            named.setdefault(host, row)
    for job in live:
        if not isinstance(job, dict) or job.get("status") != "account-needed" or not job.get("id"):
            continue
        host = workday_host(*job_urls(job))
        row = named.get(host) if host else None
        ref = login_of(job)
        if row is None and not ref:
            for listing in out:
                if job.get("id") in (listing.get("listed") or []):
                    listing["jobs"].append(job["id"])
            continue
        row = row or find(out, ref)
        if row is not None:
            row["jobs"].append(job["id"])
    for row in out:
        row["jobs"] = sorted(dict.fromkeys(row["jobs"]))
    return out


def rows_of(env, data, absent=RAISE, jobs=None):
    """The rows of parsed file content in today's shape. A file with no "logins" key gives absent, one whose "logins"
    is no list gives it as it is, on both versions; with absent=RAISE either ends in one line, exit 1 (logins.py);
    content that is no object raises as before. Version 1: the file's own list; version 2: its rows as the module
    doc says; jobs: the live tracker rows, or a function giving them (version 2 only)."""
    v = version(env, data) if isinstance(data, dict) else 1
    if absent is RAISE and not (isinstance(data, dict) and isinstance(data.get("logins"), list)):
        sys.exit(f"{_where(env)}: no \"logins\" list: nothing read")
    if not isinstance(data, dict):
        return data.get("logins", absent)
    got = data["logins"] if absent is RAISE else data.get("logins", absent)
    if "logins" not in data or not isinstance(got, list):
        return got
    return _view(env, got, jobs) if v == 2 else Rows(got)


def content(env, data, jobs=None):
    """A file's content with a version 2 file's rows in today's shape (records.py check reads it so); a version 1
    file's content as it is."""
    if isinstance(data, dict) and version(env, data) == 2 and isinstance(data.get("logins"), list):
        return dict(data, logins=list(_view(env, data["logins"], jobs)))
    return data


def read(env, absent=(), jobs=None):
    """The rows of LOGINS as a plain reader read it: a missing file raises FileNotFoundError, as before; a broken one,
    or one of another shape, ends in recordlib.broken's line (SystemExit, 0.83.0); a file with no "logins" key:
    absent (default []). The read is recordlib's (0.88.0): a file missing while another process holds its lock (a
    write under way on a cloud drive) is waited for and read."""
    raw = recordlib._read(env.path("LOGINS"))  # a BOM, as recordlib.load reads it
    if raw is None:
        raise FileNotFoundError(errno.ENOENT, "No such file or directory", env.path("LOGINS"))
    try:  # 0.83.0: a file that is no JSON object is broken's one line (a JSONDecodeError traceback in the export)
        data = recordlib.parse_object(raw)
    except ValueError as problem:
        raise SystemExit(recordlib.broken(env, env.path("LOGINS"), problem))
    return rows_of(env, data, [] if absent == () else absent, jobs)


def load(env, default=None, absent=None, jobs=None):
    """(rows, base) through recordlib.load: base is the file's fingerprint ("" for a missing file, which gives
    default's rows). absent: what a file with no "logins" key gives (RAISE: one line, exit 1)."""
    data, base = recordlib.load_or_exit(env, "logins", default if default is not None else {"logins": []})
    return rows_of(env, data, absent, jobs), base


# --- writing version 2 ----------------------------------------------------------------------------------------------

def _dedup(items, drop=()):
    return [x for x in dict.fromkeys(items) if x and x not in drop]


def _stored(row, sid, convert):
    """A row of today's shape as a version 2 file keeps it, its keys in their order: sid as id, its name (a new or
    version 1 row with none: its id), no jobs, its shown id among the aliases when it is not the name, and listed:
    a version 1 row's jobs (convert), a version 2 row's listed jobs still in its jobs."""
    loaded = "site" in row
    name = row.get("name") or (None if loaded else row.get("id"))
    out = {"id": sid}
    if name:
        out["name"] = name
    aliases = _dedup([*(row.get("aliases") or []), row.get("id")], (name, sid))
    listed = _dedup(row.get("jobs") or []) if convert else \
        [j for j in row.get("listed") or [] if j in (row.get("jobs") or [])] if loaded else []
    for k, v in row.items():
        if k in ("id", "name") + DERIVED:
            continue
        if k == "aliases":
            if aliases:
                out["aliases"] = aliases
        elif k == "listed":
            if listed:
                out["listed"] = listed
        else:
            out[k] = copy.deepcopy(v)
    if aliases and "aliases" not in out:
        out["aliases"] = aliases
    if listed and "listed" not in out:
        out["listed"] = listed
    return out


def _merge(members, sid):
    """One stored row of the rows of one site (members: [(stored row, the id it had)]), as
    export_dashboard.merge_logins shows them today: the name of the plainest row (a row kept from the file first; a
    row named by its Workday host last), the state (status, checked, note, fix, link, and origin with it) of the
    latest check among the rows not made by sync (all of them when every one was), never of a row named by its
    Workday host beside a named one (sync keeps the named row's); its fix else the first one's. Every other row's
    names go into its aliases, its listed jobs into its listed, and all its other keys into one history item with
    "was": the id it had; the kept row's state it gives up (its origin too) goes into one such item. Nothing is
    dropped."""
    if len(members) == 1:
        return members[0][0]
    stored = [s for s, _ in members]
    kept = [i for i, (s, _) in enumerate(members) if s.get("_loaded")]
    plain = [i for i, (s, old) in enumerate(members) if not _host_named(dict(s, id=old))] \
        or list(range(len(members)))
    name_i = kept[0] if kept else min(plain, key=lambda i: len(str(stored[i].get("name") or members[i][1])))
    # A row named by its Workday host never gives the state when a row of another name is there: logins.py sync folds
    # it into the named row and keeps that row's state (the host row's into history).
    checked = [i for i in plain if not made_by_sync(stored[i])] or plain
    last_i = max(checked, key=lambda i: str(stored[i].get("checked") or ""))
    keep = copy.deepcopy(stored[name_i])
    history = list(keep.get("history") or [])
    if last_i != name_i:
        # The state travels with what made_by_sync reads: origin (absent on the last row: the kept row's goes too, so
        # its note decides, as on the row it came from).
        over = {k: stored[last_i][k] for k in STATE if stored[last_i].get(k)}
        given = {k: keep[k] for k in list(over) + ["origin"] if k in keep and keep[k] != stored[last_i].get(k)}
        if given:
            history.append(dict({"was": members[name_i][1]}, **copy.deepcopy(given)))
        keep.update(copy.deepcopy(over))
        if "origin" in stored[last_i]:
            keep["origin"] = stored[last_i]["origin"]
        else:
            keep.pop("origin", None)
    if not keep.get("fix"):
        fix = next((s["fix"] for s in stored if s.get("fix")), "")
        if fix:
            keep["fix"] = fix
    aliases, listed = list(keep.get("aliases") or []), list(keep.get("listed") or [])
    for i, (other, old) in enumerate(members):
        if i == name_i:
            continue
        aliases += [old, other.get("name"), *(other.get("aliases") or [])]
        listed += other.get("listed") or []
        history.append(dict({"was": old}, **{k: copy.deepcopy(v) for k, v in other.items()
                                             if k not in ("id", "aliases", "listed", "_loaded")}))
    keep["aliases"] = _dedup(aliases, (keep.get("name"), sid))
    keep["listed"] = _dedup(listed)
    keep["history"] = history
    for k in ("aliases", "listed", "history"):
        if not keep[k]:
            del keep[k]
    return keep


def store(rows, convert=False):
    """The version 2 rows of rows in today's shape: a loaded version 2 file's (each kept as its own row, under its
    stored id), with new ones among them, or a version 1 file's (convert). A new row joins the row of its site
    (_key: the stored id of its site key against a loaded row's stored id; a row named by its Workday tenant host
    joins the row linked on that host, as logins.py sync folds it); the rows of one site are one row (_merge). Ids
    are unique: a new site whose id is taken gets ~<8 hex>."""
    rows = [r for r in rows if isinstance(r, dict)]
    groups, by_key, by_tenant, by_host_row = [], {}, {}, {}

    def join(i, row, g):
        if g is None:
            g = len(groups)
            groups.append([])
        groups[g].append(i)
        by_key.setdefault(_key(row), g)
        if _tenant(row):
            by_tenant.setdefault(_tenant(row), g)
        if _host_named(row):
            by_host_row.setdefault(_host_named(row), g)

    loaded = [i for i, r in enumerate(rows) if "site" in r and not convert]
    for i in loaded:
        join(i, rows[i], None)
    new = [i for i in range(len(rows)) if i not in loaded]
    for i in [i for i in new if not _host_named(rows[i])] + [i for i in new if _host_named(rows[i])]:
        row = rows[i]
        g = by_key.get(_key(row))
        if g is None and _host_named(row):
            g = by_tenant.get(_host_named(row))
        if g is None and _tenant(row):
            g = by_host_row.get(_tenant(row))
        join(i, row, g)
    taken, ids = set(), {}
    for g in sorted(range(len(groups)), key=lambda g: (not any(i in loaded for i in groups[g]), min(groups[g]))):
        first = next((i for i in groups[g] if i in loaded), None)
        if first is not None:
            sid = rows[first]["site"]
        else:
            plain = [i for i in groups[g] if not _host_named(rows[i])] or groups[g]
            sid = site_id(_plainest([rows[i] for i in plain])[0])
            if sid in taken:
                sid = f"{sid}~{_digest(_key(rows[groups[g][0]]))}"
            n = 2
            while sid in taken:
                sid, n = f"{sid}-{n}", n + 1
        taken.add(sid)
        ids[g] = sid
    out = []
    for g in sorted(range(len(groups)), key=lambda g: min(groups[g])):
        members = []
        for i in groups[g]:
            s = _stored(rows[i], ids[g], convert)
            if i in loaded:
                s["_loaded"] = True
            members.append((s, rows[i].get("id")))
        row = _merge(members, ids[g])
        row.pop("_loaded", None)
        out.append(row)
    return out


def _checked_v1(rows):
    """Refuse, by name, a version 1 row with no place in version 2."""
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            sys.exit(f"to_v2: row {n} is no object: nothing converted")
        if not isinstance(row.get("id"), str) or not row["id"].strip():
            sys.exit(f"to_v2: row {n} has no id: nothing converted")
        for key in ("site", "listed"):
            if key in row:
                sys.exit(f"to_v2: {row['id']!r} has a key {key}, which version 2 makes itself: nothing converted")
        for key, what in (("aliases", "names"), ("jobs", "job ids")):
            if key in row and not (isinstance(row[key], list) and all(isinstance(a, str) for a in row[key])):
                sys.exit(f"to_v2: {row['id']!r} has {key} that are no list of {what}: nothing converted")
    return rows


def to_v2(content_):
    """The version 2 content of a version 1 file's content or of its rows: {"version": 2, the file's other keys,
    "logins": [one row per site]}. A row's id becomes its site's stored id, its name stays ("name": the old id when
    it had none), the old id goes into aliases when it is not the name, its jobs into listed, every other key stays
    as it is; the rows of one site are one row (store, _merge). Version 2 content comes back as it is, so to_v2
    twice equals once. Writes no file."""
    if isinstance(content_, dict) and version(None, content_) == 2:
        return copy.deepcopy(content_)
    top = {k: v for k, v in content_.items() if k not in ("version", "logins")} if isinstance(content_, dict) else {}
    rows = content_.get("logins") or [] if isinstance(content_, dict) else content_
    if not isinstance(rows, list):
        sys.exit("to_v2: the logins are no list: nothing converted")
    return dict({"version": 2}, **copy.deepcopy(top), logins=store(_checked_v1(rows), convert=True))


def _content(env, rows, base, default):
    """What save writes: the file's other keys as they are, the rows in the file's own version. A missing file:
    default with the rows (version 1). A file that moved since base: recordlib refuses it (STALE) after this."""
    file = recordlib.path(env, "logins")
    # 0.95.0: read before save takes the lock, so it can meet another writer's os.replace: Windows refuses the open
    # for that moment (a PermissionError traceback in the 0.83.0 writers check); _read_now tries again ~1 s.
    raw = recordlib._read_now(file)
    if raw is None or hashlib.sha256(raw).hexdigest() != base:
        top = copy.deepcopy(default if default is not None and raw is None else {"logins": []})
    else:
        top = json.loads(raw.decode("utf-8-sig"))  # as recordlib.load parsed it
    if isinstance(top, dict) and version(env, top) == 2:
        top["logins"] = store(rows)
    else:
        top["logins"] = list(rows)
    return top


def save(env, rows, base, script, default=None):
    """Write rows (today's shape) as LOGINS in the version the file has, through recordlib.save: STALE (exit 3) when
    it moved since base, one change-log line. default: a missing file's other keys (as the script's load gave)."""
    return recordlib.save(env, "logins", _content(env, rows, base, default), base, script)


def plan(env, rows, base, default=None):
    """("logins", content, base, []) for recordlib.save_many: save's write beside another file's."""
    return ("logins", _content(env, rows, base, default), base, [])
