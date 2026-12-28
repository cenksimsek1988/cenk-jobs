"""What a run on a cloud machine could not do, handed to the person's computer, and what it did handed back
(skills/daily-run/weekend-pc.md). The records stay the cloud's: the computer gets a list and gives one result file back.

for_pc.py add <kind> "<what>" [link=<address>] [job=<id>] [go=<YYYY-MM-DD>]
                         one thing left over; kinds: apply (an application at a site that refuses the cloud browser, or
                         one that asks for the person), site (a page or account only their Chrome reads), other. go: the
                         day the person said to send it; without it the form is filled, never sent. The same kind and
                         job (or link) again changes nothing.
for_pc.py list           what waits for the computer
for_pc.py drop <id>      one row out: done here after all, or closed
for_pc.py make <dir>     <dir>/for-pc.json: the rows, the due LinkedIn searches' addresses (linkedin.py plan), LinkedIn
                         messages and the mail's hidden folders; an apply row with its brief, no pay figure in it
for_pc.py take <from-pc.json> <dir>
                         the computer's answer to a list: its lines through track.py batch, its LinkedIn pages
                         through linkedin.py save into <dir>/linkedin (then the collect.py line it prints), the
                         rows it did out of the list. An answer to an older list counts as well, once. Exit 1 when a
                         line was refused: they are in <dir>/refused.md, to be put right and given to track.py batch
"""

import argparse
import datetime
import hashlib
import os
import re
import subprocess
import sys

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPTS)
import brief
import jsenv
import linkedin
import model
import settings
import store
from privacy import no_pay

KINDS = ("apply", "site", "other")
FILE = "for-pc.json"  # beside the records {version, taken: the lists answered, rows}; and the list the computer gets
SENDING = re.compile(r"(?m)^sending: .*$")
TAKEN = 20  # answered lists that are remembered


def path(env):
    return os.path.join(store.folder(env), FILE)


def held(env):
    return {"version": 1, "rows": [], "taken": [], **(store.read_json(path(env)) or {})}


def save(env, data):
    store.at_home(env)
    store.write_file(path(env), store.to_text(data))


def add(env, a):
    given = {}
    for word in a.words:
        key, sep, value = word.partition("=")
        if not sep or key not in ("link", "job", "go"):
            sys.exit(f"{word[:40]!r}: it takes link=, job= and go=")
        given[key] = value
    if "go" in given and not model.is_day(given["go"]):
        sys.exit("go= is the day the person said to send it, YYYY-MM-DD")
    if a.kind == "apply" and "job" not in given:
        sys.exit("an apply row needs job=<id>")
    about = f"{a.kind} {given.get('job') or given.get('link') or a.what}"
    row_id = "pc-" + hashlib.sha1(about.encode()).hexdigest()[:8]
    data = held(env)
    old = next((row for row in data["rows"] if row["id"] == row_id), None)
    if not old:
        data["rows"].append({"id": row_id, "kind": a.kind, "what": a.what[:200], **given, "added": model.today()})
        said = "on the computer's list"
    elif given.get("go") and not old.get("go"):  # the person's word came after the row
        old["go"] = given["go"]
        said = f"to be sent, the person's word of {given['go']}"
    else:
        said = "on the list already"
    save(env, data)
    print(f"{row_id}: {said}")


def show(env, a):
    rows = held(env)["rows"]
    for row in rows:
        go = f"go {row['go']}" if row.get("go") else "no go yet"
        print(" | ".join([row["id"], row["kind"], row.get("job", "-"), row["what"], row.get("link", "-"), go]))
    print(f"{len(rows)} wait for the computer")


def drop(env, a):
    data = held(env)
    rows = [row for row in data["rows"] if row["id"] != a.id]
    if len(rows) == len(data["rows"]):
        sys.exit(f"no row {a.id}")
    save(env, {**data, "rows": rows})
    print(f"{a.id}: off the list")


def briefs(env, job_ids, folder):
    """{job id: its brief}. No pay figure is in one: the computer has the person's own files."""
    try:
        brief.brief(env, job_ids, folder)
    except SystemExit as refused:  # the other briefs are written
        print(refused)
    out = {}
    for job_id in job_ids:
        file = os.path.join(folder, f"{job_id}.txt")
        text = (store.read_bytes(file) or b"").decode("utf-8")
        out[job_id] = "\n".join(no_pay(line) for line in text.splitlines())
    return out


def make(env, a):
    rows = held(env)["rows"]
    apply = {row["job"]: row for row in rows if row["kind"] == "apply"}
    texts = briefs(env, list(apply), os.path.join(a.folder, "briefs"))
    for job_id, row in apply.items():  # what a run may send is said by the row alone, whatever the settings allow
        texts[job_id] = SENDING.sub("sending: " + ("alone" if row.get("go") else "ask first"), texts[job_id])
    pages, _ = linkedin.pages(store.read(env))
    out = {
        "version": 1,
        "list": datetime.datetime.now().isoformat(timespec="seconds"),
        "rows": [{**row, "brief": texts[row["job"]]} if row["kind"] == "apply" else row for row in rows],
        "linkedin": pages,
        "roles": settings.words(env, "ROLE_TERMS"),
        "messages": True,
        "hidden_mail": True,
    }
    file = os.path.join(a.folder, FILE)
    store.write_file(file, store.to_text(out))
    print(f"{file}: {len(rows)} rows, {len(pages)} LinkedIn pages")


def take(env, a):
    data, got = held(env), store.read_json(a.answer) or {}
    if not got.get("list"):
        sys.exit("the answer names no list: nothing done")
    if got["list"] in data["taken"]:
        print("taken before: nothing done")
        return 0
    refused = record(env, got.get("lines") or [], a.folder)
    done = {row["id"] for row in data["rows"]} & set(got.get("done") or [])
    data["rows"] = [row for row in data["rows"] if row["id"] not in done]
    data["taken"] = [*data["taken"], got["list"]][-TAKEN:]
    save(env, data)  # the lines are written: from here on this answer is taken
    if got.get("linkedin"):
        save_pages(env, got["linkedin"], a.folder)
    for row in got.get("left") or []:
        print(f"left: {row['id']} {row.get('why', '')}")
    print(f"{len(done)} done by the computer, {len(data['rows'])} stay")
    return 1 if refused else 0


def record(env, lines, folder):
    """The computer's lines through track.py batch. Returns the ones it left out, which are kept in refused.md."""
    if not lines:
        return []
    file = os.path.join(folder, "from-pc.md")
    store.write_file(file, "\n".join(lines) + "\n")
    command = [sys.executable, "-I", os.path.join(SCRIPTS, "track.py"), "--env", env.file, "batch", file]
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    print((done.stdout + done.stderr).strip())
    if done.returncode:
        sys.exit("the lines could not be written: nothing taken, take the answer again")
    refused = [line for line in lines if f"left out: {no_pay(line.strip()[:80])}" in done.stdout]
    if refused:
        store.write_file(os.path.join(folder, "refused.md"), "\n".join(refused) + "\n")
        print(f"refused: {len(refused)} line(s), in {folder}/refused.md: put them right, then track.py batch that file")
    return refused


def save_pages(env, pages, folder):
    folder = os.path.join(folder, "linkedin")
    rec = store.read(env)
    for page in pages:
        file = os.path.join(folder, f"{int(page['row'])}.hand.json")
        store.write_file(file, store.to_text(page))
        try:
            print("\n".join(linkedin.save(rec, file, folder)))
        except SystemExit as fault:
            print(fault)
    out = os.path.join(os.path.dirname(folder), "search.json")
    print(f'next: python -I "$S/collect.py" --searches linkedin --linkedin {folder} --out {out}')


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, run):
        sub = commands.add_parser(name)
        sub.set_defaults(run=run)
        return sub

    p = command("add", add)
    p.add_argument("kind", choices=KINDS)
    p.add_argument("what")
    p.add_argument("words", nargs="*", metavar="key=value")
    command("list", show)
    command("drop", drop).add_argument("id")
    command("make", make).add_argument("folder")
    p = command("take", take)
    p.add_argument("answer")
    p.add_argument("folder")
    a = parser.parse_args(argv)
    return a.run(jsenv.load(a.env, __file__), a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
