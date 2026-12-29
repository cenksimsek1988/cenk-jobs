import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import threading

import home as jane
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGIN = pathlib.Path(os.environ.get("PLUGIN", ROOT / "plugins" / "cenk-jobs"))
SCRIPTS = PLUGIN / "scripts"
CENK_BASE = os.environ.get("CENK_BASE") or str(ROOT.parent / "cenk-base")


def read_page(page, block="ja-data"):
    """The data a page holds, or its texts ("ja-texts")."""
    return json.loads(re.search(rf'<script type="application/json" id="{block}">(.*?)</script>', page, re.S)[1])


def pytest_configure(config):
    if not os.path.isfile(os.path.join(CENK_BASE, "lib", "profile.py")):
        pytest.exit(f"no cenk-base in {CENK_BASE}: clone it beside this repository, or name it in CENK_BASE", 2)
    config.addinivalue_line(
        "markers", "may_ask(host): the script under test may ask this host; the answer is a refusal"
    )


@pytest.fixture
def web(request):
    """A proxy that refuses every request and remembers it: a script that swallows a failed fetch is caught too.
    A test whose script may ask one host says so: @pytest.mark.may_ask("jobs.example.com"); still refused."""
    asked = request.node.get_closest_marker("may_ask")
    seen, server = [], socket.create_server(("127.0.0.1", 0))

    def answer():
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            with conn:
                seen.append(conn.recv(2048).split(b"\r\n")[0].decode("latin-1"))
                conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")

    threading.Thread(target=answer, daemon=True).start()
    yield f"http://127.0.0.1:{server.getsockname()[1]}"
    server.close()
    seen = [line for line in seen if not (asked and f" {asked.args[0]}:443 " in line)]
    assert not seen, f"a script opened the web: {seen}"


@pytest.fixture
def home(tmp_path):
    """Jane Doe's made-up job search in a folder of its own."""
    jane.write(tmp_path / "search")
    return tmp_path / "search"


@pytest.fixture
def cli(home, web, tmp_path):
    """Runs one script of the plugin on Jane's records: cli("track.py", "show", "J1") -> what it printed.
    code: the exit code it must end with; None when the test reads the answer from the words."""

    def run(script, *args, code=0, stdin=""):
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.upper().startswith(("CLAUDE", "CENK", "JOB_SEARCH", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"))
        }
        user = str(tmp_path / "user")
        env.update(
            CENK_BASE=CENK_BASE,
            CENK_HOME=str(home / "profile"),
            HOME=user,
            USERPROFILE=user,
            CLAUDE_CONFIG_DIR=str(tmp_path / "claude"),
            JOB_SEARCH_ENV=str(home / "job-search.env"),
            HTTP_PROXY=web,
            HTTPS_PROXY=web,
            NO_PROXY="",
            PYTHONDONTWRITEBYTECODE="1",
        )
        done = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", str(SCRIPTS / script), *map(str, args)],
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=home,
        )
        out = done.stdout + done.stderr
        assert "Traceback" not in out, out
        assert code is None or done.returncode == code, f"exit {done.returncode}, expected {code}: {out}"
        return out

    return run


@pytest.fixture
def job(home):
    """One job as stored now: job("J1")["status"]."""
    return lambda job_id: jane.read(home, job_id)
