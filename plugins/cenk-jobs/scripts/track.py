"""The records of every job, one command an event. Example: track.py sent J7 cv="Backend" letter=none "sent by mail".

A word like key=value sets one of the job's keys; any other word is the text. `track.py <command> --help` says more."""

import argparse
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folders  # noqa: E402
import jobs  # noqa: E402
import jsenv  # noqa: E402
import logins  # noqa: E402
import model  # noqa: E402
import store  # noqa: E402
import views  # noqa: E402
from privacy import no_pay  # noqa: E402

PAGES = "the pages show the records as they were: dashboard.py render"


def split(words, keys):
    """(pairs, text): the key=value words and the rest. Example: "ref=A1 confirmed" is text, "letter=none" a pair."""
    pairs, text = [], []
    for word in words:
        key, eq, _ = word.partition("=")
        pair = bool(eq) and re.fullmatch(r"[a-z_]+", key) and (key in keys or " " not in word)
        (pairs if pair else text).append(word)
    if len(text) > 1:
        sys.exit(f"one text only, in quotes: got {len(text)}")
    return pairs, (text or [""])[0]


def options(pairs, known):
    """{key: value} of key=value words, each one of the known keys."""
    out = dict(p.split("=", 1) for p in pairs)
    wrong = sorted(set(out) - set(known))
    if wrong:
        sys.exit(f"{', '.join(wrong)}: it takes {', '.join(k + '=' for k in known)}")
    return out


# --- a job until it is sent ---


def add(rec, a):
    """a job by its link, as found; or every job of a search file"""
    if a.file:
        import json

        with open(a.file, encoding="utf-8-sig") as f:
            added, said = jobs.add_found(rec, json.load(f), os.path.basename(a.file))
        return [*said, f"added {len(added)} of {os.path.basename(a.file)}"]
    if len(a.words) < 4:
        sys.exit("track.py add <id> <employer> <title> <link> [key=value ...]")
    pairs, _ = split(a.words[4:], jobs.FIELDS)
    given, said = jobs.fields(rec.env, pairs, False, "track.py add")
    return said + jobs.add(rec, *a.words[:4], given)


def change(rec, a):
    """a job's status, note and keys, by hand"""
    if a.file:
        return lines(rec, a.file, lambda i, status, note="": jobs.change(rec, i, status, note))
    pairs, note = split(a.words, jobs.FIELDS)
    given, said = jobs.fields(rec.env, pairs, a.status == model.SENT or a.status in model.ENDED, "track.py set")
    return said + jobs.change(rec, need(a.id), need(a.status), note, given)


def sent(rec, a):
    """an application that went out: cv=<version or file> letter=<file|none> "<how>" """
    pairs, note = split(a.words, jobs.FIELDS)
    given, said = jobs.fields(rec.env, pairs, True, "track.py sent")
    said += jobs.sent(rec, a.id, note, given) + jobs.moved(rec, a.id, "status")
    kept = folders.keep_sent(rec.env, rec, a.id) if folders.root(rec.env) else []
    return said + [f"kept in its folder: {name}" for name in kept]


def end(rec, a):
    """a job over before it was sent: <reason> [<detail>] [<note>]"""
    if a.file:
        return lines(rec, a.file, lambda i, reason, detail="", note="": jobs.end(rec, i, reason, detail, note))
    if len(a.words) > 2:
        sys.exit("track.py end <id> <reason> [<detail>] [<note>]")
    return jobs.end(rec, need(a.id), need(a.reason), *a.words)


def lines(rec, file, act):
    """A file of tab-separated lines, one job each: the good ones are written, each bad one is named."""
    out = []
    with open(file, encoding="utf-8-sig") as f:
        rows = [line.rstrip("\r\n").split("\t") for line in f if line.strip()]
    for row in rows:
        try:
            if rec.job(row[0]) is None:
                sys.exit(f"no job {row[0]} in the records")
            out += act(*row)
        except (SystemExit, TypeError) as fault:
            out.append(f"left out: {' '.join(row)[:80]}: {fault}")
    return out


def need(word):
    return word or sys.exit("an id and what happened, or --file <file>")


def role(rec, a):
    """the role the person is really in, when the posting was another one"""
    return jobs.role(rec, a.id, a.title)


# --- waits and to-dos ---


def wait(rec, a):
    """a job that waits on the person: "<what they do>" [link=] [login=<site>] [question=<id>]"""
    return jobs.wait(rec, a.id, a.status, a.what, **options(a.words, ("link", "login", "question")))


def signed_in(rec, a):
    """the person signed in to a site: what waited for it goes on"""
    row = logins.find([r for r in logins.rows_of(rec) if logins.is_site(r)], a.site)
    if not row and a.site not in logins.waiting(rec):
        sys.exit(f"no sign-in is named {a.site!r} (logins.py show lists them): nothing written")
    held = [row or {"id": a.site}]
    said = jobs.signed_in(rec, logins.name_of(held[0]), lambda name: logins.find(held, name) is not None)
    if not row or row.get("status") != "signed-in":
        logins.set_state(rec, held[0]["id"], "signed-in", "signed in", origin="person")
    return said


def todo(rec, a):
    """a job's to-dos: list | add <kind> "<text>" [key=value ...] | done <n>|all|kind=<kind>"""
    if a.do == "list":
        held = (rec.job(a.id) or {}).get("todo") or []
        return [jobs.todo_line(n, t) for n, t in enumerate(held, 1)] or ["no to-dos"]
    if a.do == "add" and len(a.words) > 1:
        keys = ("where", "due", "link", "login", "since", "owner", "closes", "question")
        return jobs.todo_add(rec, a.id, a.words[0], a.words[1], **options(a.words[2:], keys))
    if a.do == "done" and len(a.words) == 1:
        return jobs.todo_done(rec, a.id, a.words[0])
    sys.exit("todo <id> add <kind> \"<text>\" [key=value ...] | done <n>|all|kind=<kind> | list")


# --- after it is sent ---


def step(rec, a):
    """a hiring step: add name=<step> date=<day> ... | done|cancel|not-held <n> [<day>] | answered <n> <by> [<day>] |
    set <n> key=value ..."""
    ends = {"done": "done", "cancel": "cancelled", "not-held": "not_held"}
    if a.do == "add":
        first = not model.holder(rec.all, a.id).get("steps")
        said = jobs.step_add(rec, a.id, a.words)
        owner = model.process(rec.all, a.id)[0]
        if folders.root(rec.env):
            job = rec.job(owner)
            folders.step_folder(folders.make(rec.env, rec, owner), len(job["steps"]), job["steps"][-1], job["employer"])
        return said + (first_step(rec, a.id) if first else [])
    if a.do in ends and a.words:
        return jobs.step_end(rec, a.id, ends[a.do], *a.words[:2])
    if a.do == "answered" and len(a.words) > 1:
        return jobs.step_answered(rec, a.id, *a.words[:3])
    if a.do == "set" and len(a.words) > 1:
        return jobs.step_set(rec, a.id, a.words[0], a.words[1:])
    sys.exit("step <id> add ... | done|cancel|not-held <n> [<day>] | answered <n> <by> [<day>] | set <n> key=value ...")


def first_step(rec, job_id):
    """An employer that answers for the first time gets its full check before the step, unless a fresh one is there."""
    import employerlib

    job = rec.jobs[model.process(rec.jobs, job_id)[0]]
    known = (rec["employers"].get("employers") or {}).get(job["employer"]) or {}
    if model.screen_fresh(known.get("screened")) or any(t["text"] == model.FULL_CHECK for t in job.get("todo") or []):
        return []
    said = jobs.todo_add(rec, job_id, "todo", model.FULL_CHECK, owner="claude", closes="check")
    warned = employerlib.findings(rec.env, job["employer"])[2] if rec.env.get("EMPLOYER_CHECKS") else []
    return [
        *said,
        f'{job_id}: {job["employer"]} has no full check yet: workflow_args.py --screen "{job["employer"]}" --out <dir>',
        *(f"{job['employer']}: {w['label']} ({w['level']}): {w['fact']} {w.get('src') or ''}: tell the person" for w in warned),
    ]


def outcome(rec, a):
    """how a process ended: rejected|closed|declined <day> [reason=] [mail=] [why=] [category=]"""
    return jobs.outcome(rec, a.id, a.kind, a.day, **options(a.words, ("reason", "mail", "why", "category")))


def received(rec, a):
    """the automatic receipt of an application: <day> [mail=]"""
    return jobs.received(rec, a.id, a.day, **options(a.words, ("mail",)))


def batch(rec, a):
    """a file of commands, one a line, written in one go: each line that cannot be is named and left out"""
    out, parser = [], build()
    with open(a.file, encoding="utf-8-sig") as f:
        rows = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    for row in rows:
        words = shlex.split(row)
        if words[0] not in EVENTS or words[0] == "batch":
            out.append(f"left out: {row[:80]}: one of {', '.join(k for k in EVENTS if k != 'batch')}")
            continue
        before = store.to_text(rec["jobs"]), store.to_text(rec["ended"])
        try:
            b = parser.parse_args(words)
            out += EVENTS[words[0]](rec, b)
        except SystemExit as fault:
            for name, text in zip(("jobs", "ended"), before, strict=True):  # half an event is no event
                import json

                rec[name].clear()
                rec[name].update(json.loads(text))
            out.append(f"left out: {row[:80]}: {fault}")
    return out


# --- reads ---


def show(env, a):
    """what a session needs of a job in a few lines; --full: the whole record"""
    view = views.View(env)
    if not a.full:
        return views.context(view, a.id)
    job = view.rec.job(a.id) or sys.exit(f"no job {a.id} in the records")
    return [store.to_text({a.id: job})]


def get(env, a):
    """some fields of a job in one line: <field>[,<field>...]"""
    return [views.get(views.View(env), a.id, a.fields.split(","))]


def listed(env, a):
    """the open jobs, one status, one employer's, --count, or a list: waiting, steps, outcomes, logins, stale"""
    view = views.View(env)
    if a.count:
        return views.counts(view)
    rows = (
        views.table(views.LISTS[a.what](view))
        if a.what in views.LISTS
        else views.listed(view, a.what if a.what in model.STATUSES else "", a.employer)
    )
    if a.what and a.what not in views.LISTS and a.what not in model.STATUSES:
        sys.exit(f"list {'|'.join(views.LISTS)}|<status>")
    more = [f"{len(rows) - views.LIMIT} more: --all"] if len(rows) > views.LIMIT and not a.all else []
    return rows[: None if a.all else views.LIMIT] + more or ["none"]


def queue(env, a):
    """the fits not sent yet, ready ones first; --plan: today's batch, each set to-apply"""
    rows, held, ids = views.queue(views.View(env))
    if a.plan:
        with store.edit(env) as rec:
            for i in ids:
                if rec.jobs[i]["status"] == "pending":
                    jobs.change(rec, i, "to-apply", mark={"planned": True, "note": "planned: today's batch"})
        rows, held, ids = views.queue(views.View(env))
    return [*rows, *held] or ["nothing to send"]


def brief(env, a):
    """what fills a job's form; --out <dir>: a file a job, with the contact, for whoever fills it"""
    import brief as b

    b.brief(env, a.ids, a.out)
    return []


def sync(env, a):
    """a screening run's journal into the records, then its queue"""
    import sync as s

    s.sync(env, a.journals, a.result)
    return []


def regrade(env, a):
    """the fits not sent yet, graded under today's settings"""
    import refit

    refit.regrade(env, a.apply)
    return []


def reopen(env, a):
    """the fits only a setting had cut and no longer cuts, back to found"""
    import refit

    refit.reopen(env, a.apply)
    return []


def check(env, a):
    """whether the records agree with each other"""
    import check as c

    return c.check(env) or ["the records agree"]


EVENTS = {
    "add": add, "set": change, "sent": sent, "end": end, "role": role, "wait": wait, "signed-in": signed_in,
    "todo": todo, "step": step, "outcome": outcome, "received": received, "batch": batch,
}  # fmt: skip
READS = {
    "show": show, "get": get, "list": listed, "queue": queue, "brief": brief, "sync": sync, "regrade": regrade,
    "reopen": reopen, "check": check,
}  # fmt: skip


def build():
    parser = argparse.ArgumentParser(prog="track.py", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--env", help="the job-search.env to use")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def command(name, *words):
        act = {**EVENTS, **READS}[name]
        p = commands.add_parser(name, help=" ".join(act.__doc__.split()), description=act.__doc__, epilog=EPILOG.get(name))
        for word in words:
            p.add_argument(word, nargs="*" if word == "words" else None)
        return p

    command("add", "words").add_argument("--file", default="")
    p = command("set")
    p.add_argument("id", nargs="?")
    p.add_argument("status", nargs="?")
    p.add_argument("words", nargs="*")
    p.add_argument("--file", default="", help="lines <id><TAB><status><TAB><note>")
    command("sent", "id", "words")
    p = command("end")
    p.add_argument("id", nargs="?")
    p.add_argument("reason", nargs="?")
    p.add_argument("words", nargs="*")
    p.add_argument("--file", default="", help="lines <id><TAB><reason><TAB><detail><TAB><note>")
    command("role", "id", "title")
    command("wait", "id", "status", "what", "words")
    command("signed-in", "site")
    command("todo", "id", "do", "words")
    command("step", "id", "do", "words")
    command("outcome", "id", "kind", "day", "words")
    command("received", "id", "day", "words")
    command("batch", "file")
    command("show", "id").add_argument("--full", action="store_true")
    command("get", "id", "fields")
    p = command("list")
    p.add_argument("what", nargs="?", default="")
    p.add_argument("--employer", default="")
    p.add_argument("--count", action="store_true")
    p.add_argument("--all", action="store_true")
    command("queue").add_argument("--plan", action="store_true")
    p = command("brief")
    p.add_argument("ids", nargs="*")
    p.add_argument("--out", default="")
    p = command("sync")
    p.add_argument("journals", nargs="*")
    p.add_argument("--result", default="", help="the workflow's own result, for the jobs its first stages dropped")
    for name in ("regrade", "reopen"):
        command(name).add_argument("--apply", action="store_true")
    command("check")
    return parser


EPILOG = {
    "set": f"statuses: {', '.join(model.STATUSES)}. keys: {', '.join(jobs.FIELDS)}",
    "end": f"reasons: {', '.join(model.REASONS)}",
    "wait": f"statuses: {', '.join(model.WAITING)}",
    "todo": f"kinds: {', '.join(model.TODO_KINDS)}. keys: where, due, link, login, since, owner, closes, question",
    "step": f"keys: {', '.join(jobs.STEP_KEYS)}",
}


def main(argv):
    a = build().parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command in READS:
        print("\n".join(no_pay(line) for line in READS[a.command](env, a)))
        return
    with store.edit(env) as rec:
        said = EVENTS[a.command](rec, a)
        changed = bool(rec.save())
    print("\n".join(no_pay(line) for line in said))
    if changed:
        print(PAGES)


if __name__ == "__main__":
    main(sys.argv[1:])
