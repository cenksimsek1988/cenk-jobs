"""Create a person's main folder: its settings file, its record files and its folders. It never overwrites anything.

init_career_folder.py "<main folder>"

A folder that has a job-search.env gets only what is missing of it. The person's own facts go in their profile
(profilelib.py), never here."""

import argparse
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402
import settings  # noqa: E402
import store  # noqa: E402

TEMPLATES = jsenv.SCRIPTS.parent / "templates"
CAREER = {  # the shape career.py names, empty
    "profile": {"title": "", "availability": ""},
    **{key: [] for key in ("experience", "education", "certificates", "volunteering", "languages")},
    "skills": {"levels": []},
    "preferences": {
        "locations": {"search_scope": {}},
        "work_modes": [],
        "pay": {"private": True},
        "employer_rules": [],
    },
    "form_answers": {},
    **{key: [] for key in ("cv_rules", "decisions", "learnings", "card")},
}
FOLDERS = ("documents-inbox", "career-records/stories", "career-records/interview-lessons", "CVs/versions",
           "apply/letters", "apply/bodies", "job-applications")  # fmt: skip


def wanted(home):
    """{file: its text} of a new main folder."""
    env = types.SimpleNamespace(home=home)
    empty = {"version": store.VERSION, "jobs": {}}
    records = {name: empty if name in ("jobs", "ended") else {} for name in store.NAMES}
    records.update({"employer-checks": {"employers": {}}, "logins": {"logins": []}, "searches": {"searches": []}})
    career = os.path.join(home, "career-records")
    return {
        **{store.path(env, name): store.to_text(data) for name, data in records.items()},
        os.path.join(career, "career.json"): store.to_text(CAREER),
        os.path.join(career, "references.json"): store.to_text({"version": 1, "references": []}),
        os.path.join(career, "employer-rules.json"): (TEMPLATES / "employer-rules.json").read_text("utf-8"),
        os.path.join(home, jsenv.ENV_NAME): settings.template(),
    }


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    home = os.path.abspath(parser.parse_args(argv).folder)
    made = []
    for name in FOLDERS:
        path = os.path.join(home, *name.split("/"))
        if not os.path.isdir(path):
            os.makedirs(path)
            made.append(path)
    for path, text in wanted(home).items():
        if not os.path.exists(path):
            store.write_file(path, text)
            made.append(path)
    print("\n".join(["Created:", *made]) if made else "Nothing to create: everything is there.")
    print("\nNext: put your documents (CVs, letters, diplomas, certificates) as they are in documents-inbox")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
