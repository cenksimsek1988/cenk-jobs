"""PreToolUse guard: no screenshot and no zoom in any browser or on the desktop in a job-search session (RULES.md,
"Claude in Chrome"). Matched (hooks.json) on every MCP tool named `computer`, `browser_batch`, `computer_batch`,
`app_batch`, `screenshot` or `zoom` (the last two also after `app_` or `computer_`), whatever its server: Claude in
Chrome (`mcp__claude-in-chrome__*`, as agents/applier.md lists them), the app's built-in browser
(`mcp__Claude_Browser__*`), a linked computer's browser (`mcp__remote-devices__Claude_Browser__*`) and the desktop
(`mcp__computer-use__screenshot`, `__zoom`, `__app_screenshot`, `__app_zoom`, a linked computer's
`mcp__remote-devices__computer_screenshot` and `computer_zoom`, and a `computer_batch` or `app_batch` whose actions
hold one). A tool named screenshot or zoom is one, whatever its input; another tool
is one when an "action" anywhere in its input is.

A job-search session works in the main folder, which holds job-search.env: the session's folder (cwd) or its
project (CLAUDE_PROJECT_DIR, which Claude Code sets for a hook), or a folder above either, holds it. A session whose
current folder is a scratchpad or an applications folder on another drive is still one when its project is the main
folder. A session of another project is not one, and the hook lets its calls through: the plugin's rules do not
reach other work.
Input: the hook's JSON on stdin (tool_name, tool_input, cwd). Output: nothing (allow), or the deny JSON.
A guardrail for a cooperating session, not an adversary control. It fails closed: a call whose input names a
screenshot or a zoom and cannot be read is denied by the same rule as a readable one: the cwd its text names, or the
hook's own current folder when it names none, and CLAUDE_PROJECT_DIR; another project's passes. A python
that cannot start is a hook error, which Claude Code lets through: hooks.json sets no "onFailure": "block", since the
matcher takes every click and keystroke of the computer tool too, and one broken interpreter would then stop every form.
check_setup.py checks python.
Example: {"tool_name": "mcp__claude-in-chrome__computer", "tool_input": {"action": "screenshot"}, "cwd": "<main
folder>"} is denied; the same with "left_click" is allowed.
"""

import json
import os
import re
import sys

BLOCKED = ("screenshot", "zoom")
JOB = "Job search \u00b7 "  # the plugin's prefix, as its calendar events carry it
READ_INSTEAD = (
    "read the page with find, read_page (filter: interactive, max_chars 5000) or javascript_tool "
    'returning JSON (RULES.md, "Claude in Chrome").'
)


def asks_image(node):
    """True when an "action" anywhere in the call's input is a screenshot or a zoom (browser_batch nests them)."""
    if isinstance(node, dict):
        if str(node.get("action", "")).strip().lower() in BLOCKED:
            return True
        return any(asks_image(value) for value in node.values())
    if isinstance(node, list):
        return any(asks_image(value) for value in node)
    return False


def is_image_tool(name):
    """A tool that is a screenshot or a zoom by its name, with or without an "app_" or "computer_" before it (the
    desktop's mcp__computer-use__screenshot and __app_screenshot, a linked computer's
    mcp__remote-devices__computer_zoom) (0.101.0: app_screenshot and app_zoom passed)."""
    return re.sub(r"^(app|computer)_", "", str(name or "").rsplit("__", 1)[-1].lower()) in BLOCKED


def is_desktop(tool):
    """A tool of the desktop, which has no page to read: computer-use's, or a linked computer's computer_* tool."""
    tool = str(tool or "")
    return tool.startswith("mcp__computer-use__") or tool.startswith("mcp__remote-devices__computer_")


def holds_env(start):
    """start, or a folder above it, holds job-search.env; a start that cannot be read as a folder name: False."""
    try:
        folder = os.path.abspath(start) if isinstance(start, str) and start else ""
        while folder:
            if os.path.isfile(os.path.join(folder, "job-search.env")):
                return True
            parent = os.path.dirname(folder)
            folder = "" if parent == folder else parent
    except (OSError, ValueError, TypeError):
        pass
    return False


def in_main_folder(cwd):
    """The session's folder (cwd; none given: the hook's own current folder) or its project (CLAUDE_PROJECT_DIR), or a
    folder above either, holds job-search.env. No folder readable (no cwd, getcwd fails, no CLAUDE_PROJECT_DIR): False,
    and the call passes."""
    if not cwd:
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = ""
    return holds_env(cwd) or holds_env(os.environ.get("CLAUDE_PROJECT_DIR") or "")


def readable_folder(raw):
    """The cwd an unreadable call's text still names, or ""."""
    found = re.search(r'"cwd"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    try:
        return json.loads('"' + found.group(1) + '"') if found else ""
    except ValueError:
        return ""


def reason_for(tool):
    """The deny text, after the plugin's own prefix (JOB): the desktop's tools have no page to read."""
    if is_desktop(tool):
        return (
            JOB + "no screenshot or zoom of the desktop in a job-search session: read the app's text with its own "
            'tool or files, or ask the person (RULES.md, "Claude in Chrome").'
        )
    return JOB + "no screenshot or zoom in a job-search session: " + READ_INSTEAD


def deny(reason):
    """The deny line, its text as it is (the prefix's middle dot itself, no escape): main set the output to UTF-8."""
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            },
            ensure_ascii=False,
        )
    )


def main():
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console never cuts the deny line
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    if not any(word in raw.lower() for word in BLOCKED):
        return  # most calls are clicks and typing: no parse
    try:
        data = json.loads(raw)
        if (is_image_tool(data.get("tool_name")) or asks_image(data.get("tool_input"))) and in_main_folder(
            data.get("cwd")
        ):
            deny(reason_for(data.get("tool_name")))
    except Exception:  # noqa: BLE001 - fails closed in a job-search session: what could be read says it is one
        if in_main_folder(readable_folder(raw)):
            deny(
                JOB + "this call names a screenshot or zoom and could not be read, so it is denied in a job-search "
                "session: read the page's or the app's text instead (RULES.md, \"Claude in Chrome\")."
            )


if __name__ == "__main__":
    main()
