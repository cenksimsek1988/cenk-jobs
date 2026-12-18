"""PreToolUse hook (0.116.0) and PostToolUse hook (0.119.1): the tab ledger of a job-search session. Matched
(hooks.json, after the no-screenshot guard) on Claude in Chrome's navigate, tabs_close_mcp and browser_batch: each
navigate and tabs_close_mcp call, alone or in a batch, is one row of tabs.jsonl beside the tracker (the folder of the
env file's TRACKER): {"at", "session", "tool", "tab", "url"}, and "host" (the app's session id,
CLAUDE_CODE_HOST_SESSION_ID) when the session has one. run.py tabs reads it: a tab whose last row is a navigate or a
tabs_create_mcp, on no open to-do's or task item's page, is left open (references/chrome.md, "Tabs").
A job-search session: its folder (cwd; none given: the hook's own current folder) or its project
(CLAUDE_PROJECT_DIR), or a folder above either, holds job-search.env, as for hooks/no_screenshot.py. Anywhere else
nothing is written. Before the call, a call with no tab id is no row (after it: below).
PostToolUse (0.119.1, hooks.json: navigate, tabs_create_mcp, browser_batch): a tab a call reaches with no tab id in
it gets its row after the call, the id read from the result's text (an image's data left out). A new tab (a
tabs_create_mcp, a navigate with newTab): "Opened in tab 41" or "Tab ID: 43"; a navigate in the current tab:
"Executed on tabId: 42". In a batch, as many new-tab ids as new-tab actions, in order, and a current-tab navigate
only when the result names one tab it ran on; else no row: a missed row, never a wrong tab. A call that named its tab
is written before it, never again after.
It never blocks and never speaks: no output, exit 0, whatever fails (a call that cannot be read, an env file with no
TRACKER, a folder that cannot be written). An address is kept without its query and its user part (a sign-in token
stays out of the records); a fragment with no "=" or "&" stays (Gmail's #spam). Rows of a day more than 7 days back
go at the first write that finds one first in the file (the file written by replace; a replace that fails appends).
A row a parallel call appends during that once-a-day replace can be lost: a lost close shows as a tab left open, and a
close of a tab already gone is harmless.
Example: {"tool_name": "mcp__claude-in-chrome__navigate", "tool_input": {"url": "https://acme.example/jobs/7?ref=x",
"tabId": 812}, "session_id": "3f2a...", "cwd": "<main folder>"} -> {"at": "2026-12-18T19:02:11", "session":
"3f2a...", "tool": "navigate", "tab": "812", "url": "https://acme.example/jobs/7"}.
"""
import datetime
import json
import os
import re
import sys
import urllib.parse

LEDGER = "tabs.jsonl"
KEEP_DAYS = 7
TOOLS = ("navigate", "tabs_close_mcp")
OPENERS = ("navigate", "tabs_create_mcp")  # a tab these reach with no tab id in the call: its id is in the result
OPENED = re.compile(r"(?i)\b(?:opened in tab|tab\s+id\s*:?)\s*(\d+)\b")  # a new tab: "Opened in tab 41", "Tab ID: 43"
RAN_ON = re.compile(r"(?i)\bexecuted on tab\s*id\s*:?\s*(\d+)\b")  # the tab a call ran on: "Executed on tabId: 42"
ROOM = 200000  # the most characters of a result read
SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")


def short(name):
    """A tool's own name, after its server's prefix. Example: "mcp__claude-in-chrome__navigate" -> "navigate"."""
    return str(name or "").rsplit("__", 1)[-1]


def kept_url(url):
    """The address as the ledger keeps it: a web address without its query and user part, its fragment only when it
    holds no "=" or "&"; another one (back, forward, about:blank) as given. Cut at 500 characters."""
    text = str(url or "").strip()
    try:
        parts = urllib.parse.urlsplit(text)
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
    except ValueError:
        return text[:500]
    if parts.scheme not in ("http", "https") or not host:
        return text[:500]
    fragment = "" if "=" in parts.fragment or "&" in parts.fragment else parts.fragment
    return urllib.parse.urlunsplit((parts.scheme, host + port, parts.path, "", fragment))[:500]


def events(data):
    """[(tool, tab, url)] of the call: a navigate or a tabs_close_mcp, alone or as browser_batch actions (each
    {"name", "input"}; a batch's own tabId stands for an action that names none)."""
    given = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    tool = short(data.get("tool_name"))
    if tool in TOOLS:
        calls = [(tool, given)]
    elif tool == "browser_batch" and isinstance(given.get("actions"), list):
        calls = [(short(a.get("name")), a.get("input") if isinstance(a.get("input"), dict) else {})
                 for a in given["actions"] if isinstance(a, dict)]
    else:
        calls = []
    out = []
    for name, args in calls:
        tab = args.get("tabId", given.get("tabId"))
        if name in TOOLS and named(tab):
            out.append((name, str(tab).strip(), kept_url(args.get("url")) if name == "navigate" else ""))
    return out


def named(tab):
    """True for a tab id a call gives: a number or a text, not a boolean, not blank."""
    return isinstance(tab, (int, str)) and not isinstance(tab, bool) and bool(str(tab).strip())


def texts(value):
    """The text of a tool's result: a string, and each block's "text" when its "type" is "text" (an image's data and
    any other block left out), depth first, at most ROOM characters. Example: [{"type": "image", "data": "..."},
    {"type": "text", "text": "Opened in tab 41"}] -> "Opened in tab 41"."""
    out, left = [], [ROOM]

    def walk(item):
        if left[0] <= 0:
            return
        if isinstance(item, str):
            out.append(item[:left[0]])
            left[0] -= len(out[-1])
        elif isinstance(item, dict):
            for key, part in item.items():
                if "type" not in item or (item.get("type") == "text" and key == "text"):
                    walk(part)
        elif isinstance(item, list):
            for part in item:
                walk(part)

    walk(value)
    return "\n".join(out)


def fresh(name, args):
    """True for an action that opens a new tab: a tabs_create_mcp, a navigate with newTab."""
    return name == "tabs_create_mcp" or args.get("newTab") is True


def opened(data):
    """[(tool, tab, url)] after the call (PostToolUse): each tab the call reached with no tab id in it, its id from the
    result's text. A lone call: a new tab's OPENED id, else the RAN_ON id (its result names only its own tab). A batch:
    new-tab actions take the OPENED ids in order when there are as many; a current-tab navigate takes the one RAN_ON
    id when the result names exactly one; any other action gets no row."""
    given = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    tool = short(data.get("tool_name"))
    if tool in OPENERS:
        calls = [(tool, given)]
    elif tool == "browser_batch" and isinstance(given.get("actions"), list):
        calls = [(short(a.get("name")), a.get("input") if isinstance(a.get("input"), dict) else {})
                 for a in given["actions"] if isinstance(a, dict)]
    else:
        return []
    need = [(name, args) for name, args in calls
            if name in OPENERS and not named(args.get("tabId", given.get("tabId")))]
    if not need:
        return []
    text = texts(data.get("tool_response"))
    new_ids = list(dict.fromkeys(OPENED.findall(text)))
    ran_on = list(dict.fromkeys(RAN_ON.findall(text)))
    tabs = {}
    if tool != "browser_batch":
        ids = (new_ids or ran_on) if fresh(*need[0]) else (ran_on or new_ids)
        tabs = {0: ids[0]} if ids else {}
    else:
        new_at = [i for i, (name, args) in enumerate(need) if fresh(name, args)]
        if len(new_ids) == len(new_at):
            tabs.update(zip(new_at, new_ids))
        if len(ran_on) == 1:
            tabs.update((i, ran_on[0]) for i in range(len(need)) if i not in new_at)
    return [(name, tabs[i], kept_url(args.get("url")) if name == "navigate" else "")
            for i, (name, args) in enumerate(need) if i in tabs]


def env_file(cwd):
    """The job-search.env of the session's folder or project, or a folder above either; "" when there is none."""
    for start in (cwd or os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR") or ""):
        folder = os.path.abspath(start) if start else ""
        while folder:
            if os.path.isfile(os.path.join(folder, "job-search.env")):
                return os.path.join(folder, "job-search.env")
            parent = os.path.dirname(folder)
            folder = "" if parent == folder else parent
    return ""


def ledger_of(file):
    """tabs.jsonl beside the tracker the env file names (jsenv's own reading: JOB_SEARCH_HOME, a relative path)."""
    sys.path.insert(0, SCRIPTS)
    import jsenv
    return os.path.join(os.path.dirname(jsenv.Env(file).path("TRACKER")), LEDGER)


def day_of(line):
    """The day of a ledger line's "at", "" for a line that cannot be read."""
    try:
        row = json.loads(line)
    except ValueError:
        return ""
    return str(row.get("at") or "")[:10] if isinstance(row, dict) else ""


def add(path, rows):
    """rows appended; when the file's first row is of a day more than KEEP_DAYS back (or cannot be read), the file is
    written again by replace with only the rows of the last KEEP_DAYS days, then these."""
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    oldest = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    first = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            first = fh.readline()
    if first.strip() and day_of(first) < oldest:
        tmp = f"{path}.{os.getpid()}.tmp"
        try:
            with open(path, encoding="utf-8-sig", errors="replace") as fh:
                kept = "".join(ln.rstrip("\n") + "\n" for ln in fh if day_of(ln) >= oldest)
            with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(kept + text)
            os.replace(tmp, path)
            return
        except OSError:
            if os.path.exists(tmp):
                os.remove(tmp)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        if "navigate" not in raw and "tabs_close_mcp" not in raw and "tabs_create_mcp" not in raw:
            return  # most batches are clicks and fills: no parse
        data = json.loads(raw)
        after = isinstance(data, dict) and data.get("hook_event_name") == "PostToolUse"
        found = (opened(data) if after else events(data)) if isinstance(data, dict) else []
        cwd = data.get("cwd") if found and isinstance(data.get("cwd"), str) else ""
        file = env_file(cwd) if found else ""
        if not file:
            return
        at = datetime.datetime.now().replace(microsecond=0).isoformat()
        who = {"session": str(data.get("session_id") or "")}
        if os.environ.get("CLAUDE_CODE_HOST_SESSION_ID"):
            who["host"] = os.environ["CLAUDE_CODE_HOST_SESSION_ID"]
        add(ledger_of(file), [dict(at=at, **who, tool=tool, tab=tab, url=url) for tool, tab, url in found])
    except BaseException:  # noqa: BLE001 - never blocks a call and prints nothing: a fault writes no row
        pass


if __name__ == "__main__":
    main()
