"""PreToolUse guard: no screenshot and no zoom, of a browser or the desktop, in a job-search session (RULES.md, "Claude
in Chrome"). hooks.json names the tools it sees: of Claude in Chrome, the app's own browser, a linked computer and the
desktop.

A call is one when its tool is named so (screenshot, app_zoom, computer_screenshot...), or when an "action" anywhere in
its input is. A session is a job search when its folder or its project (CLAUDE_PROJECT_DIR), or a folder above either,
holds job-search.env; the plugin's rules do not reach other work.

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

BLOCKED = ("screenshot", "zoom")
REASON = (
    "Job search \u00b7 no screenshot or zoom in a job-search session: read the page with find, read_page (filter: "
    "interactive, max_chars 5000) or javascript_tool returning JSON, a desktop app by its own tool or files, or ask "
    'the person (RULES.md, "Claude in Chrome").'
)


def is_image_tool(name):
    """Example: "mcp__computer-use__app_screenshot"."""
    return re.sub(r"^(app|computer)_", "", name.rsplit("__", 1)[-1].lower()) in BLOCKED


def asks_image(node):
    """Whether an "action" anywhere in the call's input is a screenshot or a zoom: a batch holds them in a list."""
    if isinstance(node, dict):
        return str(node.get("action")).strip().lower() in BLOCKED or any(map(asks_image, node.values()))
    return isinstance(node, list) and any(map(asks_image, node))


def is_job_search(folder):
    """Whether a folder, or one above it, holds job-search.env."""
    here = pathlib.Path(os.path.abspath(folder))
    return any((above / "job-search.env").is_file() for above in (here, *here.parents))


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    if not any(word in raw.lower() for word in BLOCKED):
        return  # most calls are clicks and typing
    try:
        call = json.loads(raw)
        is_image, folder = is_image_tool(call["tool_name"]) or asks_image(call["tool_input"]), call["cwd"]
    except (ValueError, KeyError, TypeError):
        is_image, folder = True, "."
    if is_image and any(map(is_job_search, (folder, os.environ.get("CLAUDE_PROJECT_DIR") or folder))):
        answer = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": REASON}
        print(json.dumps({"hookSpecificOutput": answer}))


if __name__ == "__main__":
    main()
