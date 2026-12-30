"""PreToolUse guard: no screenshot and no zoom, of a browser or the desktop, in a job-search session (RULES.md, "Their
browser"). hooks.json names the tools it sees: of Claude in Chrome, the app's own browser, a linked computer, the
desktop and the cloud browser of a run without the person's computer.

A call is one when its tool is named so (screenshot, app_zoom, computer_screenshot...), or when an "action" anywhere in
its input is. The cloud browser may picture one part of a page (an element, a region: a check the person allowed is read
that way) and save a picture the person asked for, never look at a whole page.

A session is a job search when its folder or its project (CLAUDE_PROJECT_DIR), or a folder above either, holds
job-search.env, or when a run of cloud/start.sh is open on this machine: such a session starts in an empty folder. The
plugin's rules do not reach other work.

Input: the hook's JSON on stdin (tool_name, tool_input, cwd). Output: nothing (allow), or the deny JSON. Example:
{"tool_name": "mcp__claude-in-chrome__computer", "tool_input": {"action": "screenshot"}, "cwd": "<main folder>"} is
denied, the same with "left_click" is not. An input that cannot be read is denied in a job search. A python that cannot
start lets every call through: hooks.json sees each click too, and must not stop every form.
"""

import json
import os
import pathlib
import re
import sys
import time

BLOCKED = ("screenshot", "zoom")
CLOUD_BROWSER = "browser_take_screenshot"
PART = 500_000  # square pixels: a check fits (800 x 600), the window does not
BROKEN_OFF = 6 * 3600  # seconds, as in cloud/start.sh
REASON = (
    "Job search \u00b7 no screenshot or zoom in a job-search session: read the page with find, read_page (filter: "
    "interactive, max_chars 5000) or javascript_tool returning JSON, in the cloud browser with browser_snapshot (find, "
    "filter: interactive) or a picture of one element or region, a desktop app by its own tool or files, or ask the "
    'person (RULES.md, "Their browser").'
)


def is_image_tool(name, given):
    """Example: "mcp__computer-use__app_screenshot"; of the cloud browser only a look at a whole page."""
    tool = name.rsplit("__", 1)[-1].lower()
    if tool == CLOUD_BROWSER:
        if given.get("region"):
            left, top, right, bottom = given["region"]
            return abs(right - left) * abs(bottom - top) > PART
        return not given.get("target") and (given.get("save") is not True or bool(given.get("fullPage")))
    return re.sub(r"^(app|computer)_", "", tool) in BLOCKED


def asks_image(node):
    """Whether an "action" anywhere in the call's input is a screenshot or a zoom: a batch holds them in a list."""
    if isinstance(node, dict):
        return str(node.get("action")).strip().lower() in BLOCKED or any(map(asks_image, node.values()))
    return isinstance(node, list) and any(map(asks_image, node))


def is_job_search(folder):
    """Whether a folder, or one above it, holds job-search.env."""
    here = pathlib.Path(os.path.abspath(folder))
    return any((above / "job-search.env").is_file() for above in (here, *here.parents))


def run_is_open():
    """Whether a run of cloud/start.sh is open on this machine: started (one that failed to start leaves run.env empty),
    its records not saved yet, and not broken off."""
    run = pathlib.Path(os.environ.get("WORK_DIR") or "/tmp/cenk-jobs-run")
    try:
        started = (run / "run.env").stat()
    except OSError:
        return False
    return started.st_size > 0 and time.time() - started.st_mtime < BROKEN_OFF and not (run / "saved").exists()


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    if not any(word in raw.lower() for word in BLOCKED):
        return  # most calls are clicks and typing
    try:
        call = json.loads(raw)
        name, given, folder = call["tool_name"], call["tool_input"], call["cwd"]
        is_image = is_image_tool(name, given) or asks_image(given)
    except (ValueError, KeyError, TypeError, AttributeError):
        is_image, folder = True, "."
    folders = (folder, os.environ.get("CLAUDE_PROJECT_DIR") or folder)
    if is_image and (run_is_open() or any(map(is_job_search, folders))):
        answer = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": REASON}
        print(json.dumps({"hookSpecificOutput": answer}))


if __name__ == "__main__":
    main()
