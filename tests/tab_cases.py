"""Each Chrome tab closed when its own work ends (0.116.0): the tab ledger hook (hooks/tab_ledger.py) and its check
(run.py tabs, and run.py finish), on made-up homes (Jane Doe, Acme); run by tests/run.sh.

    python -I tests/tab_cases.py <scripts folder> <empty work folder> <case> [old|new]

cases: hook, post, check, faults. Exit 1 and one line per fault.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import offer_cases as oc  # noqa: E402  (the same arguments: its homes)
import todo_cases as tc  # noqa: E402  (home_of: a made-up home on the case's layout, with its questions)

DAY = oc.DAY
HOOK = os.path.normpath(os.path.join(oc.SCRIPTS, "..", "hooks", "tab_ledger.py"))
IDS = ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID")
ERR = []  # the last run's stderr lines
LEFT = "check: tab left open: {} {} -> close it (tabs_close_mcp), or hold it (run.py held ... link=)"


def clean_env(**more):
    """The test's environment without the session's own ids and project; more set on top."""
    env = {k: v for k, v in os.environ.items() if k not in IDS}
    env.update({k: v for k, v in more.items() if v})
    return env


def hook(raw, cwd, project="", host=""):
    """(exit code, everything it printed) of the hook on raw, run from cwd."""
    p = subprocess.run([sys.executable, "-I", "-B", HOOK], input=raw.encode("utf-8"), capture_output=True, cwd=cwd,
                       env=clean_env(CLAUDE_PROJECT_DIR=project, CLAUDE_CODE_HOST_SESSION_ID=host))
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def call(tool, given, cwd, session="s1"):
    return json.dumps({"session_id": session, "transcript_path": "t.jsonl", "cwd": cwd, "permission_mode": "default",
                       "hook_event_name": "PreToolUse", "tool_name": "mcp__claude-in-chrome__" + tool,
                       "tool_input": given})


def ledger(home):
    path = os.path.join(home, "apply", "tabs.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def run(home, *args, session="", host="", extra=None):
    """(exit code, stdout lines) of a script on the home, the calling session's ids as given; its stderr in ERR."""
    work = os.path.join(oc.WORK, "cfg")
    os.makedirs(work, exist_ok=True)
    dead = "http://127.0.0.1:9"
    env = clean_env(CLAUDE_CODE_SESSION_ID=session, CLAUDE_CODE_HOST_SESSION_ID=host)
    env.update(CENK_HOME=os.path.join(home, "cenk"), JOB_SEARCH_ENV=os.path.join(home, "job-search.env"),
               CLAUDE_CONFIG_DIR=work, HTTP_PROXY=dead, HTTPS_PROXY=dead, NO_PROXY="", RUN_PY_TIMEOUT="120",
               **(extra or {}))
    p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(oc.SCRIPTS, args[0]), *args[1:],
                        "--env", os.path.join(home, "job-search.env")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, cwd=home)
    if "Traceback" in p.stderr:
        raise AssertionError(f"{' '.join(args)}: {p.stderr.strip()[-400:]}")
    ERR[:] = p.stderr.splitlines()
    return p.returncode, [ln for ln in p.stdout.splitlines() if ln.strip()]


# --- hook: one row per navigate and tabs_close_mcp in a job-search folder; nothing elsewhere; never a word ---------
def hook_case():
    bad = []
    home = tc.home_of([("Acme", tc.job("J1"))])
    sub, scratch, other, bare = (os.path.join(oc.WORK, *p) for p in (("h", "sub"), ("scratch",), ("other",),
                                                                      ("bare",)))
    for folder in (sub, scratch, other, bare):
        os.makedirs(folder, exist_ok=True)
    with open(os.path.join(bare, "job-search.env"), "w", encoding="utf-8") as fh:
        fh.write("JOB_SEARCH_HOME=\n")  # a main folder whose env file names no tracker
    calls = [
        ("a navigate, its query and user part left out", call("navigate", {
            "url": "https://jane:pw@Acme.example:8443/jobs/7?token=abc#top", "tabId": 812}, home), home, "",
         "local_h1"),
        ("a navigate below the main folder, a fragment with = left out", call("navigate", {
            "url": "https://acme.example/apply/7#step=2", "tabId": "813"}, sub), sub, "", ""),
        ("a close", call("tabs_close_mcp", {"tabId": 812}, home), home, "", ""),
        ("a batch with a navigate, a click and a close", call("browser_batch", {"actions": [
            {"name": "navigate", "input": {"url": "https://beta.example/a", "tabId": 9}},
            {"name": "computer", "input": {"action": "left_click", "tabId": 9}},
            {"name": "mcp__claude-in-chrome__tabs_close_mcp", "input": {"tabId": 9}}]}, home), home, "", ""),
        ("a session in a scratchpad, its project the main folder", call("navigate", {
            "url": "https://gamma.example/", "tabId": 14}, scratch), scratch, home, ""),
        ("a navigate with no tab id", call("navigate", {"url": "https://acme.example/x"}, home), home, "", ""),
        ("a session of another project", call("navigate", {"url": "https://acme.example/y", "tabId": 15}, other),
         other, other, ""),
        ("a main folder whose env file names no tracker", call("navigate", {"url": "https://acme.example/z",
                                                                            "tabId": 16}, bare), bare, "", ""),
        ("a call that cannot be read", '{"tool_name": "mcp__claude-in-chrome__navigate", "tool_input": {"tabId": 1, '
         '"url": "https://acme.example/q"', home, "", ""),
        ("a call that is no object", '["navigate", "tabs_close_mcp"]', home, "", "")]
    for name, raw, cwd, project, host in calls:
        code, said = hook(raw, cwd, project, host)
        if code or said:
            bad.append(f"{name}: exit {code}, said {said[:160]!r}")
    got = [(r.get("session"), r.get("host"), r.get("tool"), r.get("tab"), r.get("url")) for r in ledger(home)]
    want = [("s1", "local_h1", "navigate", "812", "https://acme.example:8443/jobs/7#top"),
            ("s1", None, "navigate", "813", "https://acme.example/apply/7"),
            ("s1", None, "tabs_close_mcp", "812", ""),
            ("s1", None, "navigate", "9", "https://beta.example/a"),
            ("s1", None, "tabs_close_mcp", "9", ""),
            ("s1", None, "navigate", "14", "https://gamma.example/")]
    if got != want:
        bad.append(f"the ledger: {got}")
    now = (oc.DAY(0), datetime.date.today().isoformat())  # a run past midnight: either day
    if any(not str(r.get("at") or "").startswith(now) or list(r)[:2] != ["at", "session"] for r in ledger(home)):
        bad.append(f"a row's time or key order: {ledger(home)[:2]}")
    for folder in (other, bare, scratch, sub):
        for root, _, names in os.walk(folder):
            if "tabs.jsonl" in names:
                bad.append(f"a ledger outside the main folder's tracker folder: {root}")
    # Rows of a day more than 7 days back go at the next write, a line that cannot be read with them; newer stay.
    path = os.path.join(home, "apply", "tabs.jsonl")
    old = {"at": f"{DAY(9)}T10:00:00", "session": "s0", "tool": "navigate", "tab": "1", "url": "https://acme.example/"}
    kept = dict(old, at=f"{DAY(3)}T10:00:00", tab="2")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(old) + "\n{cut\n" + json.dumps(kept) + "\n")
    for tab in (2, 3):  # the replace write too: exit 0, nothing said
        code, said = hook(call("tabs_close_mcp", {"tabId": tab}, home), home)
        if code or said:
            bad.append(f"the 7 days' write, tab {tab}: exit {code}, {said!r}")
    got = [(r["tab"], r["tool"]) for r in ledger(home)]
    if got != [("2", "navigate"), ("2", "tabs_close_mcp"), ("3", "tabs_close_mcp")]:
        bad.append(f"the 7 days: {got}")
    if any(name.endswith(".tmp") for name in os.listdir(os.path.dirname(path))):
        bad.append("a .tmp file left beside the ledger")
    return bad


# --- post (0.119.1): a tab opened with no tab id in the call gets its row after it, the id from the result --------
def after(tool, given, result, cwd, session="s1"):
    raw = json.loads(call(tool, given, cwd, session))
    return json.dumps(dict(raw, hook_event_name="PostToolUse", tool_response=result))


def post_case():
    bad = []
    home = tc.home_of([("Acme", tc.job("J1"))])
    text = lambda said: [{"type": "text", "text": said}]  # noqa: E731 - an MCP result's content blocks
    calls = [
        ("a navigate in a new tab, the id in 'Opened in tab N'", after("navigate", {
            "url": "https://acme.example/jobs/41?ref=x", "newTab": True},
            text("Navigated to https://acme.example/jobs/41?tab=2. Opened in tab 41"), home)),
        ("a navigate with no tab, the id in 'Executed on tabId: N'", after("navigate", {
            "url": "https://acme.example/jobs/42"}, {"content": text("Executed on tabId: 42")}, home)),
        ("a new blank tab", after("tabs_create_mcp", {}, text("Created a new tab. Tab ID: 43"), home)),
        ("a batch: a navigate in a new tab and a click", after("browser_batch", {"actions": [
            {"name": "navigate", "input": {"url": "https://beta.example/b", "newTab": True}},
            {"name": "computer", "input": {"action": "left_click"}}]},
            text("navigate: Opened in tab 44\ncomputer: Executed on tabId: 44"), home)),
        ("a navigate that named its tab (its row was written before the call)", after("navigate", {
            "url": "https://acme.example/jobs/45", "tabId": 45}, text("Executed on tabId: 45"), home)),
        ("a result that names no tab", after("navigate", {"url": "https://acme.example/n", "newTab": True},
                                             text("Navigation failed"), home)),
        ("a batch: two new tabs and a current-tab navigate on no one tab", after("browser_batch", {"actions": [
            {"name": "tabs_create_mcp", "input": {}}, {"name": "tabs_create_mcp", "input": {}},
            {"name": "navigate", "input": {"url": "https://acme.example/m"}}]},
            text("Opened in tab 46 / Opened in tab 47 / Executed on tabId: 46 / Executed on tabId: 47"), home)),
        ("a batch: a new tab that failed beside a click on tab 12", after("browser_batch", {"actions": [
            {"name": "computer", "input": {"action": "left_click", "tabId": 12}},
            {"name": "navigate", "input": {"url": "https://acme.example/f", "newTab": True}}]},
            text("computer: Executed on tabId: 12\nnavigate: Navigation failed"), home)),
        ("an id in an image's data and in an address", after("navigate", {
            "url": "https://acme.example/jobs/50", "newTab": True},
            [{"type": "image", "data": "iVBOR+Tab ID: 99/"},
             {"type": "text", "text": "Navigated to https://acme.example/x?tabId=98. Opened in tab 50"}], home)),
        ("a result that cannot be read", '{"hook_event_name": "PostToolUse", "tool_name": '
         '"mcp__claude-in-chrome__tabs_create_mcp", "tool_input": {}, "tool_response": "Tab ID: 48"')]
    for name, raw in calls:
        code, said = hook(raw, home)
        if code or said:
            bad.append(f"{name}: exit {code}, said {said[:160]!r}")
    got = [(r.get("tool"), r.get("tab"), r.get("url")) for r in ledger(home)]
    want = [("navigate", "41", "https://acme.example/jobs/41"), ("navigate", "42", "https://acme.example/jobs/42"),
            ("tabs_create_mcp", "43", ""), ("navigate", "44", "https://beta.example/b"),
            ("tabs_create_mcp", "46", ""), ("tabs_create_mcp", "47", ""),
            ("navigate", "50", "https://acme.example/jobs/50")]
    if got != want:
        bad.append(f"the ledger: {got}")
    # run.py tabs: a created tab never navigated is left open, with no address; a close ends it.
    code, out = run(home, "run.py", "tabs", "all")
    left = [ln for ln in out if ln.startswith("check: tab left open:")]
    if code or len(left) != 7 or LEFT.format("43", "(no address)") not in out \
            or out[-1] != "tabs: 7 left open, 0 held, 0 closed":
        bad.append(f"run.py tabs: exit {code}, {out}")
    hook(call("tabs_close_mcp", {"tabId": 43}, home), home)
    code, out = run(home, "run.py", "tabs", "all")
    if code or out[-1:] != ["tabs: 6 left open, 0 held, 1 closed"]:
        bad.append(f"run.py tabs after the close: exit {code}, {out}")
    return bad


# --- check: a tab closed, held by an open to-do's or task item's page, or left open: one line each left open -------
def write_ledger(home, rows, extra=""):
    with open(os.path.join(home, "apply", "tabs.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows) + extra)


def row(n, tab, url="", session="s1", tool="navigate"):
    out = {"at": f"{DAY(0)}T10:{n:02d}:00", "session": session}
    if session == "s1":
        out["host"] = "local_h1"
    return dict(out, tool=tool, tab=str(tab), url=url)


def checked_home():
    held = {"kind": "click", "text": "type the code in the held Acme form", "link": "https://acme.example/apply/1/form",
            "owner": "person", "since": DAY(0), "closes": "status"}
    questions = {
        "t-sign-in-to-linkedin": {"kind": "task", "task": "sign-in", "status": "open", "asked": DAY(0),
                                  "text": "Sign in to LinkedIn in Chrome", "link": "https://www.linkedin.com/login",
                                  "jobs": []},
        "t-acme-reply": {"kind": "task", "task": "draft", "status": "open", "asked": DAY(0), "text": "Acme's reply",
                         "link": "https://mail.google.com/mail/u/0/#drafts", "jobs": []},
        "t-beta-test": {"kind": "task", "task": "test", "status": "answered", "asked": DAY(2), "text": "Beta's test",
                        "link": "https://beta.example/test", "jobs": []}}
    home = tc.home_of([("Acme", tc.job("J1", todo=[held])), ("Acme", tc.job("J2", "submitted"))],
                      questions=questions)
    write_ledger(home, [row(1, 1, "https://acme.example/apply/1"),  # held: the to-do's form is under its page
                        row(2, 2, "https://beta.example/test"), row(3, 2, tool="tabs_close_mcp"),  # closed
                        row(4, 3, "https://mail.google.com/mail/u/0/#spam"),  # a draft's #drafts holds no #spam
                        row(5, 4, "https://linkedin.com/login"),  # held by the sign-in task item, www. aside
                        row(6, 6, "https://acme.example/apply/1/form/2"), row(7, 6, "back"),  # held, back aside
                        row(8, 5, "https://gamma.example/jobs/1", session="s2"),  # another session's
                        row(9, 7, "https://beta.example/test")],  # the answered task item holds nothing
                 "{cut\n")
    return home


def check_case():
    bad = []
    home = checked_home()
    unread = "tabs.jsonl: 1 unreadable lines left out"
    mine = [unread, LEFT.format(3, "https://mail.google.com/mail/u/0/#spam"),
            LEFT.format(7, "https://beta.example/test"), "tabs: 2 left open, 3 held, 1 closed"]
    every = mine[:2] + [LEFT.format(5, "https://gamma.example/jobs/1"), mine[2],
                        "tabs: 3 left open, 3 held, 1 closed"]
    for name, args, ids, want in (("the id given", ("s1",), {}, mine),
                                  ("the app's id given", ("local_h1",), {}, mine),
                                  ("the calling session's id", (), {"session": "s1"}, mine),
                                  ("the calling session's app id", (), {"host": "local_h1"}, mine),
                                  ("all", ("all",), {"session": "s1"}, every),
                                  ("no id given or set", (), {}, every),
                                  ("another session", ("s9",), {}, [unread, "tabs: 0 left open, 0 held, 0 closed"])):
        code, lines = run(home, "run.py", "tabs", *args, **ids)
        if code or lines != want:
            bad.append(f"run.py tabs, {name}: exit {code}, {lines}")
    # The person's part done, the record shows it (the to-do out): its held tabs are left open now.
    run(home, "track.py", "todo", "J1", "done", "all")
    code, lines = run(home, "run.py", "tabs", "s1")
    want = [unread, LEFT.format(1, "https://acme.example/apply/1"), mine[1],
            LEFT.format(6, "https://acme.example/apply/1/form/2"), mine[2], "tabs: 4 left open, 1 held, 1 closed"]
    if code or lines != want:
        bad.append(f"run.py tabs after the to-do went: exit {code}, {lines}")
    # The end step: finish names this session's tabs left open, the id given or the calling session's.
    run(home, "run.py", "start", "local_r1", "by-hand")
    code, lines = run(home, "run.py", "finish", "local_r1", "ok", session="s1")
    if [ln for ln in lines if ln.startswith(("check: tab", "tabs"))] != want[:-1]:
        bad.append(f"run.py finish: exit {code}, {[ln for ln in lines if 'tab' in ln]}")
    # No ledger: nothing open.
    os.remove(os.path.join(home, "apply", "tabs.jsonl"))
    code, lines = run(home, "run.py", "tabs")
    if code or lines != ["tabs: 0 left open, 0 held, 0 closed"]:
        bad.append(f"run.py tabs with no ledger: exit {code}, {lines}")
    return bad


# --- faults: records or a ledger that cannot be read: one line, exit 0, no tab named --------------------------------
def faults_case():
    bad = []
    home = checked_home()
    tracker = os.path.join(home, "apply", "jobs.json" if oc.LAYOUT == "new" else "targets.json")
    with open(tracker, "w", encoding="utf-8") as fh:
        fh.write("{cut")
    code, lines = run(home, "run.py", "tabs", "all")
    if code or len(lines) != 2 or not lines[1].startswith("tabs: 6 open, not checked against the to-dos (") \
            or os.path.basename(tracker) not in lines[1]:
        bad.append(f"a tracker that cannot be read: exit {code}, {lines}")
    os.remove(os.path.join(home, "apply", "tabs.jsonl"))
    os.makedirs(os.path.join(home, "apply", "tabs.jsonl"))
    code, lines = run(home, "run.py", "tabs")
    if code or len(lines) != 1 or not lines[0].startswith("tabs: tabs.jsonl not readable ("):
        bad.append(f"a ledger that is a folder: exit {code}, {lines}")
    code, lines = run(home, "run.py", "tabs", "--x")
    if code == 0 or lines or not any("run.py tabs [<session id>|all]" in ln for ln in ERR):
        bad.append(f"a flag for a session id: exit {code}, {lines + ERR}")
    return bad


CASES = {"hook": hook_case, "post": post_case, "check": check_case, "faults": faults_case}

if __name__ == "__main__":
    shutil.rmtree(os.path.join(oc.WORK, "h"), ignore_errors=True)
    try:
        found = CASES[oc.CASE]()
    except AssertionError as fault:
        found = [str(fault)]
    sys.stdout.reconfigure(errors="replace")
    for line in found:
        print(line)
    print(f"{oc.CASE} ({oc.LAYOUT}): {'ok' if not found else f'{len(found)} fault(s)'}")
    sys.exit(1 if found else 0)
