"""What a run on a cloud machine could not do, handed to the person's computer, and what it did handed back
(references/pc-round.md). The records stay the cloud's: the computer gets a list and gives one result file back.

for_pc.py add <kind> "<what>" [link=<address>] [job=<id>] [go=<YYYY-MM-DD>]
                         one thing left over; kinds: apply (an application at a site that refuses the cloud browser, or
                         one that asks for the person), site (a page or account only their Chrome reads), other. go: the
                         day the person said to send it; without it the form is filled, never sent. The same kind and
                         link (or job) again changes nothing.
for_pc.py list           what waits for the computer
for_pc.py drop <id>      one row out: done here after all, or closed
for_pc.py make <dir>     <dir>/for-pc.json: the rows, the due LinkedIn searches' addresses (linkedin.py plan), LinkedIn
                         messages and the mail's hidden folders; an apply row with its brief, no pay figure in it
for_pc.py take <from-pc.json> <dir>
                         the computer's answer to a list: its lines through track.py batch, its LinkedIn pages
                         through linkedin.py save into <dir>/linkedin (then the collect.py line it prints), the
                         rows it did out of the list. An answer to an older list counts as well, once.
"""

import datetime
import hashlib
import json
import os
import subprocess
import sys

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPTS)
import jsenv
import store
from privacy import no_pay

KINDS = ("apply", "site", "other")
FILE = "for-pc.json"  # beside the tracker: {version, made: the last list's mark, taken: the lists answered, rows}


def held(env):
    path = os.path.join(store.folder(env), FILE)
    data = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {"version": 1, "rows": []}
    return path, data


def write(path, data):
    store.write_file(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def script(*args):
    return subprocess.run(
        [sys.executable, "-I", os.path.join(SCRIPTS, args[0]), *args[1:]],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def add(env, kind, what, *pairs):
    extra = dict(p.split("=", 1) for p in pairs)
    if kind not in KINDS or not set(extra) <= {"link", "job", "go"}:
        sys.exit(__doc__)
    if "go" in extra:
        datetime.date.fromisoformat(extra["go"])
    if kind == "apply" and "job" not in extra:
        sys.exit("an apply row needs job=<id>")
    path, data = held(env)
    key = "pc-" + hashlib.sha1(f"{kind} {extra.get('job') or extra.get('link') or what}".encode()).hexdigest()[:8]
    row = {"id": key, "kind": kind, "what": what[:200], **extra, "added": datetime.date.today().isoformat()}
    old = next((r for r in data["rows"] if r["id"] == key), None)
    if old:
        if extra.get("go") and not old.get("go"):  # the person's word came after the row
            old["go"] = extra["go"]
            write(path, data)
            return print(f"{key}: to be sent, the person's word of {extra['go']}")
        return print(f"{key}: on the list already")
    data["rows"].append(row)
    write(path, data)
    print(f"{key}: on the computer's list")


def show(env):
    _, data = held(env)
    for r in data["rows"]:
        print(
            " | ".join(
                [
                    r["id"],
                    r["kind"],
                    r.get("job", "-"),
                    r["what"],
                    r.get("link", "-"),
                    f"go {r['go']}" if r.get("go") else "no go yet",
                ]
            )
        )
    print(f"{len(data['rows'])} wait for the computer")


def drop(env, key):
    path, data = held(env)
    rows = [r for r in data["rows"] if r["id"] != key]
    if len(rows) == len(data["rows"]):
        sys.exit(f"no row {key}")
    write(path, dict(data, rows=rows))
    print(f"{key}: off the list")


def brief(job, folder):
    """The applier's brief with no pay figure: the person's own job-search.env on the computer has it."""
    done = script("track.py", "brief", job, "--out", folder)
    path = os.path.join(folder, job + ".txt")
    if done.returncode or not os.path.isfile(path):
        print(f"{job}: no brief ({(done.stdout + done.stderr).strip()[:150]})")
        return ""
    return "\n".join(no_pay(line) for line in open(path, encoding="utf-8").read().splitlines())


def make(env, folder):
    os.makedirs(folder, exist_ok=True)
    path, data = held(env)
    rows = [
        dict(r, **({"brief": brief(r["job"], os.path.join(folder, "briefs"))} if r["kind"] == "apply" else {}))
        for r in data["rows"]
    ]
    plan = script("linkedin.py", "plan", "--dir", os.path.join(folder, "linkedin")).stdout.splitlines()
    pages = []
    for cells in (line.split(" | ") for line in plan):
        if len(cells) == 5 and cells[2].startswith("https://"):
            pages.append({"row": cells[0], "address": cells[2], "place": cells[4]})
        elif len(cells) == 4 and cells[1] == "needs geo":
            pages.append({"row": cells[0], "lookup": cells[2], "place": cells[3]})
    made = datetime.datetime.now().isoformat(timespec="seconds")
    roles = [w.strip() for w in str(env.get("ROLE_TERMS") or "").split(",") if w.strip()]
    out = {
        "version": 1,
        "list": made,
        "rows": rows,
        "linkedin": pages,
        "roles": roles,
        "messages": True,
        "hidden_mail": True,
    }
    with open(os.path.join(folder, FILE), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    write(path, dict(data, made=made))
    print(f"{os.path.join(folder, FILE)}: {len(rows)} rows, {len(pages)} LinkedIn pages")


def take(env, answer, folder):
    path, data = held(env)
    got = json.load(open(answer, encoding="utf-8-sig"))
    taken = data.get("taken") or []
    taken = taken if isinstance(taken, list) else [taken]  # one mark before 0.130.0
    if not got.get("list"):
        sys.exit("the answer names no list: nothing done")
    if got["list"] in taken:
        return print("taken before: nothing done")
    os.makedirs(os.path.join(folder, "linkedin"), exist_ok=True)
    lines, bad = os.path.join(folder, "from-pc.md"), 0
    if got.get("lines"):
        with open(lines, "w", encoding="utf-8") as f:
            f.write("\n".join([*got["lines"], "done"]) + "\n")
        done = script("track.py", "batch", lines)
        print((done.stdout + done.stderr).strip())
        bad += done.returncode != 0
    for page in got.get("linkedin") or []:
        file = os.path.join(folder, "linkedin", f"{int(page['row'])}.hand.json")
        with open(file, "w", encoding="utf-8") as f:
            json.dump(page, f, ensure_ascii=False)
        done = script("linkedin.py", "save", file, "--dir", os.path.join(folder, "linkedin"))
        print((done.stdout + done.stderr).strip())
    if got.get("linkedin"):
        print(
            f'next: python -I "$S/collect.py" --searches linkedin --linkedin {folder}/linkedin '
            f"--out {folder}/search.json"
        )
    if bad:  # a refused line is looked at by hand: the rows and the list's mark stay
        return print("lines refused: the list stays as it was; correct them and take the answer again")
    ended = set(got.get("done") or [])
    for r in got.get("left") or []:
        print(f"left: {r['id']} {r.get('why', '')}")
    write(path, dict(data, taken=[*taken, got["list"]][-20:], rows=[r for r in data["rows"] if r["id"] not in ended]))
    print(f"{len(ended)} done by the computer, {len(data['rows']) - len(ended & {r['id'] for r in data['rows']})} stay")


if __name__ == "__main__":
    calls = {"add": (add, 2, 5), "list": (show, 0, 0), "drop": (drop, 1, 1), "make": (make, 1, 1), "take": (take, 2, 2)}
    call, least, most = calls.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, 0, 0))
    if not call or not least <= len(sys.argv) - 2 <= most:
        sys.exit(__doc__)
    call(jsenv.load(None), *sys.argv[2:])
