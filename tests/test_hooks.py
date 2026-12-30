"""No screenshot and no zoom in a job-search session; other work is left alone."""

import json
import os
import re
import subprocess
import sys
import time

import pytest
from conftest import PLUGIN

CHROME = "mcp__claude-in-chrome__"
CLOUD = "mcp__remote-browser__browser_take_screenshot"


@pytest.fixture
def denied(home, tmp_path):
    """Whether the guard denies a call: denied(tool, tool_input, cwd=..., project=...)."""

    def run(tool="", tool_input=None, cwd=home, project="", raw=None, work=tmp_path / "no-run"):
        call = raw or json.dumps({"tool_name": tool, "tool_input": tool_input or {}, "cwd": str(cwd)})
        done = subprocess.run(
            [sys.executable, "-I", str(PLUGIN / "hooks" / "no_screenshot.py")],
            input=call.encode(),
            capture_output=True,
            cwd=cwd,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(project), "WORK_DIR": str(work)},
        )
        assert done.returncode == 0 and not done.stderr, done.stderr
        if not done.stdout:
            return False
        return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"

    return run


@pytest.mark.parametrize(
    "tool, tool_input, wanted",
    [
        (CHROME + "computer", {"action": "screenshot"}, True),
        (CHROME + "computer", {"action": "Zoom", "region": [0, 0, 9, 9]}, True),
        (CHROME + "browser_batch", {"actions": [{"action": "left_click"}, {"action": "screenshot"}]}, True),
        ("mcp__computer-use__app_screenshot", {}, True),
        ("mcp__remote-devices__computer_zoom", {}, True),
        (CHROME + "computer", {"action": "left_click"}, False),
        (CHROME + "computer", {"action": "type", "text": "a screenshot"}, False),
        (CLOUD, {"window": "w"}, True),
        (CLOUD, {"fullPage": True, "save": False}, True),
        (CLOUD, {"target": "e12 Security check"}, False),
        (CLOUD, {"region": [0, 0, 90, 90]}, False),
        (CLOUD, {"region": [0, 0, 1920, 992]}, True),
        (CLOUD, {"region": "all"}, True),
        (CLOUD, {"save": True, "fullPage": True}, True),
        (CLOUD, {"save": True}, False),
    ],
)
def test_a_picture_is_denied_and_a_click_is_not(denied, tool, tool_input, wanted):
    assert denied(tool, tool_input) is wanted


def test_only_a_job_search_is_guarded(denied, home, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    shot = (CHROME + "computer", {"action": "screenshot"})
    assert not denied(*shot, cwd=other)
    assert denied(*shot, cwd=home / "apply")
    assert denied(*shot, cwd=other, project=home)


def test_an_open_cloud_run_is_a_job_search_wherever_the_session_started(denied, tmp_path):
    other, work = tmp_path / "other", tmp_path / "work"
    other.mkdir()
    work.mkdir()
    assert not denied(CLOUD, cwd=other, work=work)
    run = work / "run.env"
    run.touch()  # start.sh stopped before the run began
    assert not denied(CLOUD, cwd=other, work=work)
    run.write_text("cd /records\n")
    assert denied(CLOUD, cwd=other, work=work)
    os.utime(run, (time.time() - 7 * 3600,) * 2)  # broken off
    assert not denied(CLOUD, cwd=other, work=work)
    os.utime(run)
    (work / "saved").touch()  # finish.sh ended it
    assert not denied(CLOUD, cwd=other, work=work)


def test_the_guard_is_asked_about_every_tool_it_knows():
    (entry,) = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    for tool in (CHROME + "computer", CLOUD, "mcp__computer-use__app_zoom"):
        assert re.search(entry["matcher"], tool)
    assert not re.search(entry["matcher"], "mcp__remote-browser__browser_click")


def test_a_call_that_cannot_be_read_is_denied_in_a_job_search(denied):
    assert denied(raw='{"tool_name": "x", "tool_input": {"action": "screenshot"')
