"""Create a new person's job-search main folder and its job-search.env. Never overwrites anything.

Usage: python -I init_career_folder.py "<main folder, e.g. G:/My Drive/cenk/jobs>"
The person's name is the profile's person.name (profilelib.py set person.name), not a line here; a name given after
the folder (older calls) is not written anywhere.
Creates in the main folder:
  job-search.env               every folder and file name the scripts use (edit the values, never the scripts)
  documents-inbox/             the person drops all their documents here as they are; Claude sorts them
  career-records/career.json   the master record: CV wording, decisions and form answers, as JSON; the person's own
                               facts (name, contact, private answers, referees, employment) go in their profile
                               (profilelib.py)
  CVs/versions/                one JSON per CV version; build_cv.py prints them to PDF into CVs/
  certificates/ diplomas/ portfolio/   the person's documents (portfolio: e.g. an architect's project catalogue)
  job-applications/{pending,no-answer,approved,rejected,closed,declined,not-applied}/   one folder per application;
                               after a folder move (appview.moved) only not-applied/
  apply/targets.json, apply/pipeline.json, apply/letters/, apply/bodies/   tracker, hiring stages, cover letters
  career-records/employer-rules.json, apply/employer-checks.json   employer rules (defaults) and the person's checks
  career-records/interview-lessons/{technical,screening,roadmap}.md   interview study notes, empty (study only)
A folder that has its job-search.env gets only what that env names and lacks; on the new layout (jobs.json) no
tracker or PIPELINE file. Any argument that starts with "-" is one line naming it, exit 1 (it takes no option).
The scripts stay in the plugin; the main folder holds only the person's own files.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
    if hasattr(sys.stdout, "reconfigure"):  # a cp1252 console and a folder named "Łukasz" (0.81.0)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the letter itself, never "?"
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv) < 2:
    sys.exit(cli.usage(__doc__, __file__))
if any(a.startswith("-") for a in sys.argv[1:]):  # 0.81.0: "--env" was made as a folder; it takes no option (0.83.0:
    # a trailing "--env" was read as the person's name and the folder made)
    sys.exit(f"unknown option {next(a for a in sys.argv[1:] if a.startswith('-'))}: init_career_folder.py takes "
             "the main folder only; --help: the usage")
home = os.path.abspath(sys.argv[1])
if len(sys.argv) > 2:
    print("The name given is not written here: the profile holds it (profilelib.py set person.name).")
made = []

# A folder that has its job-search.env (a second run): the paths it names, and on the new layout (jobs.json) no
# tracker or PIPELINE file: the migration renamed them away (0.81.0: the default-named files were made again).
import jsenv  # noqa: E402
import jobstore  # noqa: E402
import recordlib  # noqa: E402  (every file written whole: a tmp and a replace)
import appview  # noqa: E402
ENV = jsenv.Env(os.path.join(home, "job-search.env")) if os.path.isfile(os.path.join(home, "job-search.env")) else None
NEW = ENV is not None and jobstore.layout_of(ENV) == "new"


def moved():
    """appview.moved (check_setup.py's rule): a folder move ended here, so no stage folder is made but not-applied/
    (0.89.0: before, each was made again on a second run). A key the store cannot take: read as before a move."""
    try:
        return ENV is not None and appview.moved(ENV)
    except SystemExit:
        return False


def at(key, default):
    """The path a key names: on a first run the default under the main folder; on a second run the env's own, or None
    for a key it does not name or leaves empty: nothing is made for it (0.101.0: the default was made)."""
    if ENV is None:
        return os.path.join(home, default)
    return ENV.path(key) if ENV.get(key) else None


def under(folder, *names):
    """Each name under a folder at() gave; none when the env names no such folder."""
    return [os.path.join(folder, n) for n in names] if folder else []


LESSONS = os.path.join("career-records", "interview-lessons")  # INTERVIEW_LESSONS_DIR's default
for path in (at("DOCUMENTS_INBOX_DIR", "documents-inbox"), at("RECORDS_DIR", "career-records"),
             *under(at("RECORDS_DIR", "career-records"), "previous-documents"),
             at("INTERVIEW_LESSONS_DIR", LESSONS), at("CV_VERSIONS_DIR", os.path.join("CVs", "versions")),
             at("CERTIFICATES_DIR", "certificates"), at("DIPLOMAS_DIR", "diplomas"), at("PORTFOLIO_DIR", "portfolio"),
             at("LETTERS_DIR", os.path.join("apply", "letters")),
             at("LETTER_BODIES_DIR", os.path.join("apply", "bodies")),
             *under(at("APPLICATIONS_DIR", "job-applications"),
                    *(() if moved() else appview.STAGES), "not-applied")):
    if path and not os.path.isdir(path):
        os.makedirs(path)
        made.append(path)

SKELETON = {
    "meta": {"about": "The person's master record: CV wording, decisions and form answers. Facts come only from "
                      "the person or their documents; a claim nobody confirmed has \"status\": \"pending\" and never "
                      "goes on a CV. Add each new fact at once, dated, as one fact line (no narrative, no quoted "
                      "chat); a decision is a value and a date. The person's own facts (name, contact, nationality, "
                      "languages, birth date, address, private answers, referees, the true employment dates) live only "
                      "in their profile (profilelib.py)."},
    "profile": {"_about": "How CVs and letters present the person (headline, the name as the CV shows it); the facts "
                          "themselves are in the profile.", "headline": ""},
    "experience": [], "education": [], "certificates": [], "skills": {}, "volunteering": [], "interests": [],
    "portfolio": [],
    "form_answers": {"_about": "Answers the person gave for application forms; add each new one with its date."},
    "preferences": {"locations": [], "work_modes": [], "pay": {"private": True, "rules": []},
                    "interview_scheduling": []},
    "employer_rules": [], "cv_rules": [], "decisions": [], "open_questions": [],
    "learnings": [], "sources": [],
}
FILES = {
    at("MASTER_RECORD", os.path.join("career-records", "career.json")): SKELETON,
    at("TRACKER", os.path.join("apply", "targets.json")): {
        "_about": "One row per job: id, company, title, url, location, work_mode, cv, letter, status, applied, note, "
                  "history. Statuses: found, pending, to-apply, account-needed, needs-person, needs-captcha, "
                  "submitted, skipped, excluded, failed, closed (posting closed before sending), declined (the person chose "
                  "not to apply).",
        "jobs": []},
    at("LOGINS", os.path.join("apply", "logins.json")): {
        "_about": "Login state: connectors and job-site sign-ins. Written by Claude at each setup check (logins.py).",
        "logins": []},
    at("PIPELINE", os.path.join("apply", "pipeline.json")): {
        "_about": "Hiring stage per sent job (key = job id), written only by track.py step, outcome, received and "
                  "no-answer. stage: approved | no-answer (sent, no answer for 2 weeks) | rejected | closed | declined "
                  "(missing = pending); receipt: {date, mail} of an automatic receipt mail. "
                  "approved: steps in order, each {date, time, name, with, how, due, link, mail, done, cancelled} "
                  "(link: the step's own page; mail: the Gmail link of the email that set it); same_as: another "
                  "job id whose process this one shares; reminder. rejected and closed: date and reason. declined: "
                  "date, why (ethics | relocation | pay | other) and reason."},
    at("EMPLOYER_CHECKS", os.path.join("apply", "employer-checks.json")): {
        "_about": "The person's own employer checks per category (employer.py): {employers: {name: {checks, verdict, "
                  "decisions}}}.",
        "employers": {}},
    # The person's employer rules start as the plugin's defaults: every category "warn and ask".
    at("EMPLOYER_RULES", os.path.join("career-records", "employer-rules.json")):
        json.load(open(os.path.join(HERE, "..", "templates", "employer-rules.json"), encoding="utf-8-sig")),
}
OLD_ONLY = {at("TRACKER", os.path.join("apply", "targets.json")),
            at("PIPELINE", os.path.join("apply", "pipeline.json"))}
for path, content in FILES.items():
    if path is None or (NEW and path in OLD_ONLY):  # None: a key the env does not name
        continue
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        recordlib.write_file(path, json.dumps(content, ensure_ascii=False, indent=2))
        made.append(path)
# Empty: a prep session reads them first, so a missing file would fail on the first interview.
for path in under(at("INTERVIEW_LESSONS_DIR", LESSONS), "technical.md", "screening.md", "roadmap.md"):
    if not os.path.exists(path):
        recordlib.write_file(path, "")
        made.append(path)

env_path = os.path.join(home, "job-search.env")
if not os.path.exists(env_path):
    template = open(os.path.join(HERE, "..", "templates", "job-search.env.template"), encoding="utf-8-sig").read()
    recordlib.write_file(env_path, template.replace("{home}", home.replace(os.sep, "/")))
    made.append(env_path)

print("\n".join(["Created:"] + made) if made else "Nothing to create: the folders already exist.")
inbox = at("DOCUMENTS_INBOX_DIR", "documents-inbox")  # the env's own inbox on a second run; None: it names none
documents = "your documents (CVs, cover letters, diplomas, certificates, references, portfolio)"
print(f"\nNext: put all {documents} as they are\nin {inbox}, or tell Claude where they are; then tell Claude you have "
      "finished." if inbox else f"\nNext: tell Claude where {documents} are.")
