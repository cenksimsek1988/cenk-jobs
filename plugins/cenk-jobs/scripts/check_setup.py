"""Whether a person's setup can carry a run: one line for each thing to put right, with what puts it right.

check_setup.py [--all]     --all: the good ones too

Exit 1 when something a run cannot do without is missing. Connectors and sign-ins cannot be seen from a script."""

import argparse
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import career
import documents
import employers
import jsenv
import profilelib
import settings
import store
import stories

FOLDERS = ("CVS_DIR", "CV_VERSIONS_DIR", "LETTERS_DIR", "LETTER_BODIES_DIR")
GOOD_COPY = "put it back from its last good copy (Drive's version history)"


def fault_of(act):
    """What a reader ends with when it cannot go on; "" when it can."""
    try:
        act()
        return ""
    except (SystemExit, OSError, ValueError) as fault:
        return str(fault) or type(fault).__name__


def programs(env):
    yield "FAIL", "Chrome, to print CVs and letters", documents.chrome(env), "install it, or settings.py set CHROME=..."
    pypdf = importlib.util.find_spec("pypdf")
    yield "WARN", "pypdf, to read a PDF's text", pypdf and "there", "python -m pip install pypdf"


def choices(env):
    """The settings file: a value that is none, a key nothing reads."""
    wrong = [fault for key in settings.SETTINGS if (fault := fault_of(lambda key=key: settings.value(env, key)))]
    yield "FAIL", "the settings", not wrong and "read", "; ".join(wrong)
    old = settings.unknown(env)
    yield "WARN", "keys of job-search.env nothing reads", not old and "none", f"{', '.join(old)}: take the lines out"
    picture = env.get("PHOTO") and env.path("PHOTO")
    good = os.path.isfile(picture) and picture if picture else "none wanted"
    yield "WARN", "PHOTO", good, f"no file {picture}: the CVs have no picture"
    since = settings.value(env, "GMAIL_SINCE") if not wrong else "?"
    yield "WARN", "GMAIL_SINCE", since, "the first mail check reads all mail: set it to a day"


def files(env):
    for key in FOLDERS:
        path = env.path(key)
        yield "FAIL", key, os.path.isdir(path) and path, f"no folder {path}: create it, or correct {key}"
    rec = store.read(env)
    for name in store.NAMES:
        fault = fault_of(lambda name=name: rec[name])
        yield "FAIL", f"{name}.json", not fault and "read", f"{fault}: {GOOD_COPY}"
    fault = fault_of(lambda: employers.rules(env))
    yield "FAIL", "the employer rules", not fault and "read", fault


def record(env):
    fault = fault_of(lambda: career.record(env))
    yield "FAIL", "career.json, the career record", not fault and "read", f"{fault}: {GOOD_COPY}"
    if fault:
        return
    long = [f"{name} {size:,} of {budget:,} characters" for name, size, budget in career.sizes(env) if size > budget]
    yield "WARN", "the parts agents read", not long and "short enough", f"{'; '.join(long)}: shorten the record"
    faults = stories.check(env)
    good = not faults and f"{len(stories.cards(env))}"
    yield "WARN", "story cards", good, f"{len(faults)} fault(s): career.py stories --check"


def person(env):
    profile = profilelib.load(env)
    if profile.get("no_base"):
        yield "FAIL", "the plugin cenk-base, which reads the profile", "", "install or update it, then a new session"
        return
    common = os.path.isfile(os.path.join(os.environ["CENK_BASE"], "rules", "common.md"))
    yield "FAIL", "the rules all cenk plugins share", common and "in cenk-base", "update cenk-base: 0.8.0 or later"
    if not profile["exists"]:
        yield "WARN", "the profile", "", f"none yet: profilelib.py create {profile['suggested']}"
        return
    yield "FAIL", "the profile", not profile["error"] and profile["path"], f"{profile['error']}: {GOOD_COPY}"
    name = profilelib.person(env)["name"] if not profile["error"] else ""
    yield "FAIL", "the person's name", name, "ask for it, then profilelib.py set person.name"


def versions(env):
    held = documents.version_files(env)
    yield "WARN", "CV versions", held and f"{len(held)}", "none yet: /cenk-jobs:setup makes the first"
    for file in held:
        fault = fault_of(lambda file=file: documents.version(file))
        yield "FAIL", f"CV version {documents.variant(file)}", not fault and "read", f"{fault}: {GOOD_COPY}"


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
    for part in (programs, choices, files, record, person, versions, notes):
        for level, what, good, fix in part(env):
            counts["OK" if good else level] += 1
            if args.all or not good:
                print(f"{'OK' if good else level:4}  {what} - {' '.join(str(good or fix).split())}")
    print(f"setup check: {counts['OK']} ok, {counts['WARN']} warn, {counts['FAIL']} fail")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
