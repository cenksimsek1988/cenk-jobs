"""A run without the person's computer: the records copied out and back, one run at a time, nothing lost."""

import hashlib
import json
import os
import shutil
import subprocess
import sys

import home as jane
import pytest
from conftest import CENK_BASE, PLUGIN

CLOUD = PLUGIN / "cloud"
pytestmark = pytest.mark.skipif(os.name == "nt", reason="the cloud run is Linux")


@pytest.fixture
def shared(tmp_path):
    """The folder the cloud runs share: the records, the profile, the cloud's own settings."""
    folder = tmp_path / "shared"
    jane.write(folder / "records")
    shutil.move(folder / "records" / "profile", folder / "home")
    (folder / "cloud.env").write_text("TZ=Europe/Rome\nLONG_SHOTS_PER_DAY=2\n", encoding="utf-8")
    return folder


@pytest.fixture
def start(shared, tmp_path):
    def run(code=0, work="work"):
        env = {**os.environ, "WORK_DIR": str(tmp_path / work), "SAVE_WAIT": "0", "CENK_BASE_SRC": CENK_BASE}
        done = subprocess.run(["sh", str(CLOUD / "start.sh"), str(shared)], capture_output=True, text=True, env=env)
        assert done.returncode == code, done.stdout + done.stderr
        return done.stdout

    return run


@pytest.fixture
def inside(tmp_path):
    """One shell line inside the started run."""

    def run(line, code=0):
        done = subprocess.run(
            ["sh", "-c", f'. "{tmp_path}/work/run.env" && {line}'],
            capture_output=True,
            text=True,
            env={**os.environ, "SAVE_WAIT": "0"},
        )
        assert done.returncode == code, done.stdout + done.stderr
        return done.stdout

    return run


def test_a_run_saves_what_it_changed_and_what_it_took_away(shared, start, inside, tmp_path):
    start()
    inside(
        'python -I "$S/track.py" set J1 skipped "made up" && mkdir -p notes && echo x > notes/new.txt '
        '&& rm "CVs/versions/1 Backend.json" && sh "$C/finish.sh"'
    )
    records = shared / "records"
    assert jane.read(records, "J1")["status"] == "skipped" and (records / "notes" / "new.txt").read_text() == "x\n"
    assert not (records / "CVs" / "versions" / "1 Backend.json").exists()
    assert "LONG_SHOTS_PER_DAY=0" in (records / "job-search.env").read_text()  # the cloud's settings stay the cloud's
    assert not (shared / "scans" / ".running").exists()


def test_one_run_at_a_time(start):
    start()
    assert "STOP: a run is open" in start(code=1)


def test_a_record_changed_by_someone_else_is_never_written_over(shared, start, inside):
    start()
    inside("mkdir -p notes && echo mine > notes/a.txt")
    (shared / "records" / "notes").mkdir()
    (shared / "records" / "notes" / "a.txt").write_text("theirs\n")
    assert "STOP" in inside('sh "$C/finish.sh"', code=1)
    assert (shared / "records" / "notes" / "a.txt").read_text() == "theirs\n"
    (kept,) = (shared / "scans").glob("*/unsaved/notes/a.txt")
    assert kept.read_text() == "mine\n"


def test_a_run_that_broke_off_loses_nothing(shared, start, inside, tmp_path):
    start()
    inside("mkdir -p notes && echo lost > notes/a.txt")
    (shared / "scans" / ".running").unlink()
    start()
    (aside,) = tmp_path.glob("work.unsaved-*")
    assert (aside / "records" / "notes" / "a.txt").read_text() == "lost\n"


def test_a_folder_that_is_no_runs_is_left_alone(start, tmp_path):
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine" / "a.txt").write_text("keep")
    start(code=1, work="mine")
    assert (tmp_path / "mine" / "a.txt").read_text() == "keep"


def test_old_jobs_lets_a_script_run_when_a_prep_file_is_not_here(home):
    jobs = home / "apply" / "jobs.json"
    data = json.loads(jobs.read_text(encoding="utf-8"))
    data["jobs"]["J2"]["prep_hash"] = "0123456789ab"
    jobs.write_text(jane.text(data), encoding="utf-8")
    env = {
        **os.environ,
        "JOB_SEARCH_ENV": str(home / "job-search.env"),
        "CENK_HOME": str(home / "profile"),
        "CENK_BASE": CENK_BASE,
    }
    done = subprocess.run(
        [sys.executable, "-I", str(CLOUD / "old_jobs.py"), "track.py", "set", "J1", "skipped", "x"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert done.returncode == 0, done.stderr
    data = json.loads(jobs.read_text(encoding="utf-8"))["jobs"]
    assert (data["J1"]["status"], data["J2"]["prep_hash"]) == ("skipped", "0123456789ab")
    assert not (home / "apply" / "prep" / "J2.json").exists()


def test_the_cloud_text_follows_the_coordinators_list():
    """When "Each run" changes, cloud-run.md must be read against it; its mark says that this was done."""
    steps = (PLUGIN / "skills" / "coordinate" / "SKILL.md").read_text(encoding="utf-8")
    steps = steps.split("\n## Each run\n")[1].split("\n## ")[0]
    mark = hashlib.sha256(steps.encode()).hexdigest()[:12]
    assert f'Checked with "Each run": {mark}' in (PLUGIN / "references" / "cloud-run.md").read_text(encoding="utf-8")
