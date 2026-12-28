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
import store  # noqa: E402

TEMPLATES = jsenv.SCRIPTS.parent / "templates"
CAREER = {
    "meta": {"about": "CV wording, decisions and form answers. Facts come only from the person or their documents; one "
                      'nobody confirmed has "status": "pending" and never goes on a CV.'},
    "profile": {"headline": ""},
    **{key: [] for key in ("experience", "education", "certificates", "volunteering", "interests", "portfolio")},
    "skills": {},
    "form_answers": {},
    "preferences": {"locations": [], "work_modes": [], "pay": {"private": True, "rules": []}},
    **{key: [] for key in ("cv_rules", "decisions", "learnings")},
}  # fmt: skip
FOLDERS = ("documents-inbox", "career-records/previous-documents", "career-records/interview-lessons", "CVs/versions",
           "certificates", "diplomas", "portfolio", "apply/letters", "apply/bodies", "job-applications")  # fmt: skip


def wanted(home):
    """{file: its text} of a new main folder."""
    env = types.SimpleNamespace(home=home)
    template = (TEMPLATES / "job-search.env.template").read_text(encoding="utf-8")
    empty = {"version": store.VERSION, "jobs": {}}
    records = {name: empty if name in ("jobs", "ended") else {} for name in store.NAMES}
    records.update({"employer-checks": {"employers": {}}, "logins": {"logins": []}, "searches": {"searches": []}})
    return {
        **{store.path(env, name): store.to_text(data) for name, data in records.items()},
        os.path.join(home, "career-records", "career.json"): store.to_text(CAREER),
        os.path.join(home, "career-records", "employer-rules.json"): (TEMPLATES / "employer-rules.json").read_text("utf-8"),
        os.path.join(home, "job-search.env"): template.replace("{home}", home.replace(os.sep, "/")),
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
    print(f"\nNext: put your documents (CVs, letters, diplomas, certificates) as they are in {home}{os.sep}documents-inbox")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
