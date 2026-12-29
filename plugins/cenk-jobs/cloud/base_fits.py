"""Whether a cenk-base does what this plugin asks of it, tried on a made-up profile: start.sh, before a run uses a new
version. Prints nothing when it fits, else what failed (exit 1).

    base_fits.py <cenk-base folder>
"""

import os
import pathlib
import subprocess
import sys
import tempfile

PROFILELIB = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "profilelib.py"
# (command, what it must print); None: anything
STEPS = (
    (("set", "person.name", "Jane Doe"), None),
    (("get", "person.name"), "Jane Doe"),
    (("get", "cenk-jobs", "form_facts"), "none"),
    (("get", "contact", "preferred_channel"), "email"),
)


def fault(base):
    if not (base / "rules" / "common.md").is_file():
        return "no rules/common.md"
    with tempfile.TemporaryDirectory() as folder:
        around = {k: v for k, v in os.environ.items() if k != "JOB_SEARCH_ENV"}
        around.update(
            CENK_BASE=str(base), CENK_HOME=os.path.join(folder, "cenk"), CLAUDE_CONFIG_DIR=folder, HOME=folder
        )
        for command, want in ((("create", around["CENK_HOME"]), None), *STEPS):
            done = subprocess.run(
                [sys.executable, "-I", PROFILELIB, *command],
                capture_output=True,
                encoding="utf-8",
                env=around,
                timeout=60,
            )
            if done.returncode or (want is not None and done.stdout.strip().strip('"') != want):
                return f"profilelib.py {command[0]} {command[1]}: {(done.stderr or done.stdout).strip()[-200:]}"
    return None


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__.strip())
        sys.exit(0 if "--help" in sys.argv else 2)
    problem = fault(pathlib.Path(sys.argv[1]).resolve())
    if problem:
        sys.exit(problem)
