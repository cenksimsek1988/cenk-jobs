"""Whether a person's setup can carry a run: one line for each thing to put right, with what puts it right.

check_setup.py [--all]     --all: the good ones too

Exit 1 when something a run cannot do without is missing. Connectors and sign-ins cannot be seen from a script."""

import argparse
import importlib.util
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cv  # noqa: E402
import careerlib  # noqa: E402
import employerlib  # noqa: E402
import jsenv  # noqa: E402
import model  # noqa: E402
import profilelib  # noqa: E402
import recordlib  # noqa: E402
import store  # noqa: E402

FOLDERS = ("RECORDS_DIR", "CVS_DIR", "CV_VERSIONS_DIR", "CERTIFICATES_DIR", "APPLICATIONS_DIR", "LETTERS_DIR",
           "LETTER_BODIES_DIR")  # fmt: skip
GOOD_COPY = "put it back from its last good copy (Drive's version history)"


def said(act):
    """What a reader ends with when it cannot go on; "" when it can."""
    try:
        act()
        return ""
    except (SystemExit, OSError, ValueError) as fault:
        return str(fault) or type(fault).__name__


def programs(env):
    chrome, pypdf = build_cv.chrome_of(env), importlib.util.find_spec("pypdf")
    yield "FAIL", "Chrome, to print CVs and letters", chrome, "install it, or set CHROME in job-search.env"
    yield "WARN", "pypdf, to read a PDF's text", pypdf and "there", "python -m pip install pypdf"


def files(env):
    for key in FOLDERS:
        path = env.path(key) if env.get(key) else ""
        yield "FAIL", key, os.path.isdir(path) and path, f"no folder {path or '(not set)'}: create it, or correct {key}"
    rec = store.read(env)
    for name in store.NAMES:
        fault = said(lambda name=name: rec[name])
        yield "FAIL", f"{name}.json", not fault and "read", f"{fault}: {GOOD_COPY}"
    fault = said(lambda: careerlib.record(env))
    yield "FAIL", "career.json, the career record", not fault and "read", f"{fault}: {GOOD_COPY}"
    fault = said(lambda: employerlib.rules(env))
    yield "FAIL", "the employer rules", not fault and "read", fault


def person(env):
    profile = profilelib.load(env)
    if profile.get("no_base"):
        yield "FAIL", "the plugin cenk-base, which reads the profile", "", "install or update it, then a new session"
        return
    if not profile["exists"]:
        yield "WARN", "the profile", "", f"none yet: profilelib.py create {profile['suggested']}"
        return
    yield "FAIL", "the profile", not profile["error"] and profile["path"], f"{profile['error']}: {GOOD_COPY}"
    name = profilelib.person(env)["name"] if not profile["error"] else ""
    yield "FAIL", "the person's name", name, "ask for it, then profilelib.py set person.name"
    since = env.get("GMAIL_SINCE") or ""
    yield "WARN", "GMAIL_SINCE", model.is_day(since) and since, "the first mail check reads all mail: set it to a day"


def versions(env):
    folder = env.path("CV_VERSIONS_DIR") if env.get("CV_VERSIONS_DIR") else ""
    names = [n for n in sorted(os.listdir(folder)) if n.endswith(".json")] if os.path.isdir(folder) else []
    yield "WARN", "CV versions", names and f"{len(names)}", "none yet: /cenk-jobs:setup makes the first"
    for name in names:
        fault = said(lambda name=name: recordlib.read_json(os.path.join(folder, name)))
        yield "FAIL", f"CV version {name}", not fault and "read", f"{fault}: {GOOD_COPY}"


def notes(env):
    """The main folder's CLAUDE.md is read at every session's start: a long one costs each of them."""
    path = os.path.join(env.home, "CLAUDE.md")
    size = os.path.getsize(path) if os.path.isfile(path) else 0
    yield "WARN", "the main folder's CLAUDE.md", size < 5000 and "short", f"{size:,} bytes, read by every session"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--env")
    args = parser.parse_args(argv)
    env = jsenv.load(args.env, __file__)
    counts = {"OK": 0, "WARN": 0, "FAIL": 0}
    for part in (programs, files, person, versions, notes):
        for level, what, good, fix in part(env):
            counts["OK" if good else level] += 1
            if args.all or not good:
                fix = re.sub(r"\s+", " ", fix).lstrip(": ")
                print(f"{'OK' if good else level:4}  {what} - {good or fix}")
    print(f"setup check: {counts['OK']} ok, {counts['WARN']} warn, {counts['FAIL']} fail")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
