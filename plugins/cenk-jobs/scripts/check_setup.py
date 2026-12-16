"""Check that a person's job-search setup is healthy: the env file, folders, profile, master record, CV versions,
tracker.

Usage: python -I check_setup.py [--env] [<job-search.env or main folder>]
       python -I check_setup.py --all [--env] [...]      every line, the OK ones and the two folders first
                                                         (/cenk-jobs:setup)
       python -I check_setup.py --needs [--env] [...]    the programs, connectors, sign-ins and answers the next run
                                                         waits on, one line each (/cenk-jobs:coordinate, "Each run")
       (default: $JOB_SEARCH_ENV, else the job-search.env above the current folder; --env is optional, so the
       check runs the same way as every other script)
Prints one line per check that is WARN or FAIL, then the count of all three, and exits 1 if anything FAILs. It
changes nothing. Example: "WARN  Main folder CLAUDE.md - 6,000 characters ...", then "setup check: 38 ok, 1 warn, 0
fail". Among the WARN lines: a CLAUDE.md in the main folder over 5,000 characters (every session and every agent
holds it from its first turn), and anything in handoffs/ that is no hand-off (a subfolder, or a file that is not
*.md; an *.answer.md is a write session's answer): the coordinator reads that folder at every hand-off check.
A part of the master record (career_view.py sizes) over its budget, or over 90,000 characters, which one Read
cannot return whole, is a WARN too. Example: "WARN  career part fit - 32,619 characters, budget 10,000: ...". A
parts file that cannot be used, or a CAREER_PARTS that names no file, is a FAIL with its fault, whether or not the
master record can be read. A master record at schema 2 (meta.schema 2) is measured by the parts file's "schema 2"
set and its budgets (career_view.py --help); a meta.schema this plugin does not read is a FAIL, and no part is
measured.
The stage folders under APPLICATIONS_DIR are required, each a FAIL when missing; where a folder move ended
(move_folders.py's done marker, 0.88.0) only not-applied/ is, which the build keeps for its list.
Logins and connectors (Gmail, Google Calendar, Google Drive, Claude in Chrome, job sites) cannot be seen from a
script: every run checks those with its own tools (RULES/run.md, "The setup check").
"""
import importlib.util
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import careerlib  # noqa: E402
import choices  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402  (jsenv.py sits next to this script)
import loginlib  # noqa: E402
import profilelib as pl  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import flat_jobs, login_of, site_key, waits_on_person  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
given = [a for a in sys.argv[1:] if a not in ("--env", "--needs", "--all")]
after_env = sys.argv[sys.argv.index("--env") + 1:][:1] if "--env" in sys.argv else ["-"]
# An unknown flag is no env file; --env with no value after it would read the default env file in silence.
if len(given) > 1 or any(a.startswith("--") for a in given) or not after_env or after_env[0].startswith("--"):
    sys.exit(cli.usage(__doc__, __file__))
if hasattr(sys.stdout, "reconfigure"):
    # A name in handoffs/, or a company in a --needs line, may hold a character the console cannot print.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
env = jsenv.load(given[0] if given else None, __file__)


def needs():
    """Programs, logins, connectors and answers a run waits on, from this computer and the records as last seen."""
    unread = []

    def records(kind, key, inner):
        """The record's rows; [] for a file not made yet (and the key unset: its default path), and [] with the key
        named for one that cannot be read."""
        try:
            with open(recordlib.path(env, kind), encoding="utf-8-sig") as f:
                return json.load(f).get(inner, [])
        except FileNotFoundError:
            return []
        except (OSError, SystemExit, ValueError, AttributeError):
            unread.append(key)
            return []
    store = jobstore.open(env)  # reads nothing yet: the tracker at its first use

    def live():
        """A version 2 file's jobs: a tracker that cannot be read gives loginlib.UNKNOWN here (the rows' listed jobs)
        and is named as TRACKER below."""
        try:
            return store.jobs("live")
        except (FileNotFoundError, SystemExit, ValueError):
            return loginlib.UNKNOWN
    try:  # either version of the file (loginlib); an unreadable one is named below, as before
        listed = loginlib.read(env, jobs=live)
    except (FileNotFoundError, SystemExit, ValueError):
        unread.append("LOGINS")
        listed = []
    logins = {r["id"]: r for r in listed}
    fine = ("connected", "signed-in", "excluded")
    lines = [f"install {what}: {detail}" for level, what, detail in programs() if level != "OK"]
    lines += [f"connector {r.get('name') or r['id']}: {r.get('status')}" + (f"; {r['fix']}" if r.get("fix") else "")
              for r in logins.values() if r.get("kind") == "connector" and r.get("status") not in fine]
    try:
        jobs = store.jobs()
    except (FileNotFoundError, SystemExit, ValueError):
        unread.append("TRACKER")
        jobs = []
    by_login, waiting = {}, {}
    for job in jobs:
        status = job.get("status") or ""
        if status == "to-apply":
            by_login.setdefault(login_of(job), []).append(job)
        elif waits_on_person(status):
            waiting[status] = waiting.get(status, 0) + 1
    for login, planned in sorted(by_login.items()):
        # No site named yet (a job board that only forwards): the apply session finds it; no sign-in to ask for. A
        # site with no login row takes no account, as views.queue reads it (0.68.0): no sign-in to ask for either.
        row = logins.get(login) or (loginlib.find(listed, login) if loginlib.version_of(listed) == 2 else None) \
            or next((r for r in logins.values() if r.get("kind") == "site"
                     and site_key(r) == site_key({"id": login})), None) if login else None
        if row is not None and row.get("status") not in fine:
            lines.append(f"sign in to {login}: {len(planned)} planned, first {planned[0].get('company')}, {planned[0].get('title')}")
    lines += [f"{n} job(s) wait: {status}" for status, n in sorted(waiting.items())]
    lines += [f"profile: {detail}" for level, what, detail in profile_checks()
              if level != "OK" and what.startswith("Profile")]
    questions = records("questions", "QUESTIONS", "questions")
    open_questions = [q for q in (questions.values() if isinstance(questions, dict) else questions) if q.get("status") == "open"]
    if open_questions:
        lines.append(f"{len(open_questions)} open question(s) on the Questions page")
    lines += [f"cannot read {key}: check it in job-search.env" for key in unread]
    print("\n".join(lines) if lines else "nothing needed from the person")


# The settings asked once when never set (cenk-base's list: "(default)"): unset, each reads as off. Seen 21 Nov: a
# catch-up ran the writer by hand, draft_answers unset. (topic, key, what off means, what on means).
ASKED = (("cenk-jobs", "draft_answers", "no essay is drafted", "Claude drafts each essay from the records for their "
          "approval"),
         # The on-text is short: the line's fix is a problem row's do, cut at 200 characters (variants.PROBLEM_CUT).
         ("consent", "required_to_apply", "a form with a consent it requires waits for the person", "Claude ticks "
          "a form's required consent to send it, never an optional one"))
SETTING_TOPICS = ("cenk-jobs", "contact", "consent", "common")  # the sections whose problems are cenk-jobs' reads
PROBLEM = re.compile(r"settings\.([\w-]+)(?:\.([\w-]+))? \((folder|common)\): (.*)")


def setting_checks(prof):
    """(level, what, detail) for the settings cenk-jobs reads (profilelib.setting, 0.88.0): an unset one asked once
    (ASKED), each problem of cenk-base's list in those topics with its fix. A held value is never printed (a text key
    holds an address). A cenk-base older than 0.3.0 never gets here: profilelib refuses it (0.92.0)."""
    try:
        report = pl.settings_report(prof)
    except pl.ProfileError as fault:
        return [("WARN", "Settings", "not readable, so each setting read stops (drafts off, no guarded item "
                 f"answered): put it right as this says: {str(fault).splitlines()[0]}")]
    out = []
    rows = {(r["topic"], r["key"]): r for r in report["rows"]}
    for topic, key, off, on in ASKED:
        if (rows.get((topic, key)) or {}).get("source") == "default":
            out.append(("WARN", f"Setting {key}", f"not set, so {off}: ask the person (true: {on}), then profilelib.py "
                        f"set settings.{topic}.{key} true --common --yes (false: off)"))
    for problem in report["problems"]:
        found = PROBLEM.match(problem)
        if not found or found.group(1) not in SETTING_TOPICS:
            continue
        topic, key, layer, rest = found.groups()
        name, flag = f"settings.{topic}" + (f".{key}" if key else ""), "--here" if layer == "folder" else "--common"
        if rest.startswith("holds "):
            takes = re.search(r"does not take: (.*?)\. Reading", rest)
            detail = (f"holds a value the key does not take ({layer}), so reading it fails: set it again after the "
                      f"person's yes, profilelib.py set {name} <value> {flag} --yes"
                      + (f" ({takes.group(1)})" if takes else ""))
        elif rest.startswith("set, and no such key"):
            near = re.search(r"Nearest: ([^.]*)\.", rest)
            detail = (f"set ({layer}) with no key of that name, so nothing reads it"
                      + (f" (nearest: {near.group(1)})" if near else "")
                      + f": after the person's yes, profilelib.py erase {name} {flag} --yes")
        else:
            detail = f"{rest.rstrip('.').replace(': ', ', ')} ({layer}): tell the person (profilelib.py list shows it)"
        out.append(("WARN", f"Setting {name[len('settings.'):]}", detail))
    return out


def profile_checks():
    """(level, what, detail) for the person's profile and the old copies of its facts. Names and paths only."""
    out = []
    prof = pl.load(env)
    # Every WARN and FAIL line's detail is "<what>: <fix>", the fix a sentence that starts with a word: run.py logs the
    # part after the first ": " as the problem's fix (0.88.0: every row has one).
    if prof.get("no_base"):
        # The cause first, as --needs names it ("profile: cenk-base is not loaded (<path> cannot be used (no ...))");
        # a ": " inside it would cut the line's fix, so it reads ", ".
        used = pl.MISSING.split("cenk-base is not loaded")[0].strip().rstrip(".")
        if "update cenk-base" in used:  # an old cenk-base (0.92.0: older than 0.3.0): the fix is its update
            fix = "update cenk-base (claude plugin update cenk-base@cenk), then start a new session in Git Bash"
            used = used.split(": update cenk-base")[0]
        else:
            fix = ("install or enable cenk-base (claude plugin install cenk-jobs@cenk, again), then start a new "
                   "session in Git Bash")
        out.append(("FAIL", "Profile reader (base plugin cenk-base)", "cenk-base is not loaded"
                    + (f" ({used.replace(': ', ', ')})" if used else "") + ": " + fix))
    elif not prof["exists"]:
        out.append(("WARN", "Profile (the person's own facts)",
                    f"none yet: ask the person where to create it, suggesting {prof['suggested']}; then "
                    "profilelib.py create <folder>"))
    elif prof["error"]:
        out.append(("FAIL", "Profile (the person's own facts)", "cannot be read: put it right from its last good copy "
                    f"(Drive's version history): {prof['path']} ({prof['error']})"))
    else:
        out.append(("OK", "Profile (the person's own facts)", prof["path"]))
        if prof["old"]:
            out.append(("WARN", "Profile in the cenk folder", f"at an old place: ask the person to move it "
                        f"({pl.move_message(prof)})"))
        own = prof["data"].get("person") if isinstance(prof["data"].get("person"), dict) else {}
        if not own.get("name"):
            out.append(("WARN", "Profile has person.name", "missing: ask the person, then profilelib.py set person.name"))
        # A job-search.env line that only repeats the profile is a second copy: it stays only for another wording.
        named = str(own.get("name") or "").strip()  # as profilelib.person reads it
        copied = [k for k, theirs in (("PERSON_NAME", named), ("NAME_ON_CV", named.upper()),
                                      ("CONTACT_LINE", pl.contact_line(own))) if env.get(k) and env.get(k) == theirs]
        if copied:
            out.append(("WARN", "job-search.env repeats the profile", f"{', '.join(copied)}: remove the line; "
                        "letters and file names read the profile (profilelib.person)"))
        out += setting_checks(prof)
    old = env.path("PERSONAL_RECORD") if env.get("PERSONAL_RECORD") else         os.path.join(env.home, "career-records", "personal.json")
    if os.path.exists(old):
        out.append(("WARN", "Old private record", f"still there ({old}): run move_to_profile.py, then --remove-old "
                    "after the person's OK"))
    try:
        master = recordlib.read_json(env.path("MASTER_RECORD"))  # a read during a write waits for it (0.90.0)
    except (OSError, ValueError, SystemExit):
        master = {}
    master = master if isinstance(master, dict) else {}  # its own line says so (load_json); 0.83.0: an AttributeError
    profile = master.get("profile") if isinstance(master.get("profile"), dict) else {}
    copies = [f"profile.{k}" for k in ("name", "pronouns", "email", "phone", "address", "birth_date",
                                        "work_authorisation", "citizenship", "nationality", "languages", "contact")
              if profile.get(k)] + (["references"] if master.get("references") and
                                    any(k != "_about" for k in master["references"]) else [])
    if copies:
        out.append(("WARN", "Master record holds facts the profile keeps", f"{', '.join(copies)}: run "
                    "move_to_profile.py, then --remove-old after the person's OK"))
    return out


# Google Drive for desktop's standard install places on Windows and macOS, the last fallback after the PATH.
DRIVE_PATHS = (r"C:\Program Files\Google\Drive File Stream",  # check-plugin: allow the OS's install place, after PATH
               "/Applications/Google Drive.app")


def programs():
    """(level, what, detail) for each program the job search uses. Chrome: build_cv.chrome_of, the one lookup (CHROME,
    the PATH, its standard install places). Drive for desktop: on the PATH, else its standard install places."""
    from build_cv import chrome_of
    chrome = chrome_of(env)
    drive = shutil.which("GoogleDriveFS") or next((p for p in DRIVE_PATHS if os.path.exists(p)), None)
    pypdf = importlib.util.find_spec("pypdf")
    poppler = shutil.which("pdftoppm")
    return [("OK" if chrome else "FAIL", "Google Chrome (prints CVs and letters to PDF, runs Claude in Chrome)",
             chrome or "not found: install Chrome or set CHROME in job-search.env"),
            ("OK" if drive else "WARN", "Google Drive for desktop (keeps the main folder in Drive and on this computer)",
             drive or "not found: install it, or keep the main folder somewhere that is backed up"),
            ("OK" if pypdf else "WARN", "pypdf (reads PDFs as text: old CVs, documents, each CV built)",
             os.path.dirname(pypdf.origin) if pypdf else "not found: install it with python -I -m pip install pypdf "
                                                        "(setup, step 1)"),
            ("OK" if poppler else "WARN", "Poppler pdftoppm (lets Claude see PDF pages as images)",
             poppler or "not found: install Poppler (setup, step 1), then start a new session")]


if "--needs" in sys.argv:
    needs()
    sys.exit(0)
results = []
REQUIRED_DIRS = ("RECORDS_DIR", "CVS_DIR", "CV_VERSIONS_DIR", "CERTIFICATES_DIR", "APPLICATIONS_DIR", "LETTERS_DIR",
                 "LETTER_BODIES_DIR")
OPTIONAL_DIRS = ("DOCUMENTS_INBOX_DIR", "DIPLOMAS_DIR", "PORTFOLIO_DIR")
# PERSON_NAME, NAME_ON_CV and CONTACT_LINE are optional: the profile holds the name and contact (profilelib.person).
REQUIRED_KEYS = ("MASTER_RECORD", "TRACKER", "PIPELINE") + REQUIRED_DIRS


EVERY = "--all" in sys.argv  # the OK lines too; without it only what needs a look is printed
GOOD_COPY = "put it right from its last good copy (Drive's version history)"  # a record file that cannot be used
CLAUDE_MD_MAX = 5000  # characters of the main folder's CLAUDE.md
SHOWN = 8  # names in one line


def report(level, what, detail=""):
    results.append(level)
    if EVERY or level != "OK":
        print(f"{level:4}  {what}" + (f" - {detail}" if detail else ""))


def load_json(path, what, check=None):
    """The file's JSON, after one OK line; a FAIL line and None when it is missing, no JSON, or check (a function of
    the data) exits with its one line. Example: check=lambda d: loginlib.version(env, d)."""
    try:
        data = recordlib.read_json(path)  # a read during another session's write waits for it (0.90.0)
        if not isinstance(data, dict):  # 0.83.0: a list or null went on to an AttributeError
            report("FAIL", what, f"{type(data).__name__ if data is not None else 'null'} at the top of "
                   f"{os.path.basename(path)}, not a JSON object: {GOOD_COPY}")
            return None
        if check is not None:
            try:
                check(data)
            except SystemExit as e:
                report("FAIL", what, f"refused: {GOOD_COPY} ({e.code})")
                return None
        report("OK", what, os.path.basename(path))
        return data
    except FileNotFoundError:
        report("FAIL", what, f"missing: create it, or correct its key in job-search.env: {path}")
    except json.JSONDecodeError as e:
        report("FAIL", what, f"not valid JSON ({e.msg}, line {e.lineno} column {e.colno}): {GOOD_COPY}")
    except recordlib.Busy:  # another session held the file's lock for the whole wait (0.90.0)
        report("FAIL", what, f"being written by another session: run the check again: {path}")
    except (OSError, ValueError) as e:  # not UTF-8 (an editor's UTF-16 or ANSI), a folder, no access
        report("FAIL", what, f"not readable ({type(e).__name__}): save it as UTF-8, or close what holds it: {path}")
    return None


if EVERY:
    print(f"Env file: {env.file}\nMain folder: {env.home}\n")
missing_keys = [k for k in REQUIRED_KEYS if not env.get(k)]
report("FAIL" if missing_keys else "OK", "job-search.env has every required value",
       ", ".join(missing_keys) + " empty or missing: set each in job-search.env (templates/job-search.env.template)"
       if missing_keys else "")
# 0.97.0: GMAIL_SINCE, the Gmail step's start date (after:). Not set: every job-search mail is read, a WARN since
# 0.99.0 (seen 14 Dec 2026: an env with none matched about 195 old mails back to August).
gmail_since = (env.get("GMAIL_SINCE") or "").strip()
if gmail_since and not re.fullmatch(r"20[0-9]{2}-[01][0-9]-[0-3][0-9]", gmail_since):
    report("WARN", "GMAIL_SINCE", f"{gmail_since!r} is no date: YYYY-MM-DD, or empty for every mail "
           "(job-search.env)")
elif not gmail_since:
    report("WARN", "GMAIL_SINCE", "not set: the first mail check reads every job-search mail since the account "
           "began, later ones from the last completed check: set GMAIL_SINCE=<YYYY-MM-DD> in job-search.env")
else:
    report("OK", "GMAIL_SINCE", f"mail from {gmail_since} on")
if not os.path.isdir(env.home):
    report("FAIL", "Main folder (JOB_SEARCH_HOME)", "missing: bring it back (Google Drive for desktop running), or "
           f"correct the env file's place: {env.home}")
    sys.exit(1)

report("OK" if sys.version_info >= (3, 10) else "FAIL", "Python 3.10 or newer", sys.version.split()[0] + (
    "" if sys.version_info >= (3, 10) else ": install Python 3.10 or newer"))
for level, what, detail in programs():
    report(level, what, detail)


def not_there(path, key):
    """A setting's folder or file that is not there, as a line's detail: what, then the fix, then the path."""
    return f"missing: create it, or correct {key} in job-search.env: {path}"


for key in REQUIRED_DIRS + OPTIONAL_DIRS:
    if env.get(key):
        path = env.path(key)
        ok = os.path.isdir(path)
        report("OK" if ok else ("WARN" if key in OPTIONAL_DIRS else "FAIL"), key, path if ok else not_there(path, key))
# A required key left out is the FAIL line above; what needs it is passed over, never the end of the check (0.88.0:
# env.path's exit ended it with no count line).
def moved():
    """True where a folder move ended (0.88.0, the build's own rule: the new layout and appview.moved_home): each job
    has its fixed folder, so no stage folder is required but not-applied/, which the build keeps for its list."""
    try:
        return appview.moved(env)
    except SystemExit:  # a JOBS or TRACKER key the store cannot take: its own line says so; read as before a move
        return False


import appview  # noqa: E402  (its stages: no-answer/ too, 0.89.0)
STAGE_FOLDERS = appview.STAGES + ("not-applied",)
for stage in (STAGE_FOLDERS[-1:] if moved() else STAGE_FOLDERS) if env.get("APPLICATIONS_DIR") else ():
    path = env.path("APPLICATIONS_DIR", stage)
    report("OK" if os.path.isdir(path) else "FAIL", f"applications/{stage}", "" if os.path.isdir(path)
           else f"missing: create it (init_career_folder.py makes it): {path}")
# Optional keys for older records: when set, what they name must exist (build_app_folders.py stops otherwise).
if env.get("SENT_CVS_DIR"):
    path = env.path("SENT_CVS_DIR")
    report("OK" if os.path.isdir(path) else "FAIL", "SENT_CVS_DIR (CVs sent before the current ones)",
           path if os.path.isdir(path) else not_there(path, "SENT_CVS_DIR"))
for part in (env.get("SENT_CVS_BEFORE_DIRS") or "").split(";"):
    if part.strip():
        path = os.path.normpath(part if os.path.isabs(part) else os.path.join(env.home, part.strip()))
        report("OK" if os.path.isdir(path) else "FAIL", "SENT_CVS_BEFORE_DIRS entry",
               path if os.path.isdir(path) else not_there(path, "SENT_CVS_BEFORE_DIRS"))
if env.get("REDACT_FILE"):
    path = env.path("REDACT_FILE")
    report("OK" if os.path.isfile(path) else "FAIL", "REDACT_FILE (private text kept out of the folders)",
           "found" if os.path.isfile(path) else not_there(path, "REDACT_FILE"))  # its path only: the file is private
if env.get("TRACKER_SETTINGS"):
    load_json(env.path("TRACKER_SETTINGS"), "Tracker settings (TRACKER_SETTINGS)")
if env.get("EMPLOYER_RULES"):
    load_json(env.path("EMPLOYER_RULES"), "Employer rules (EMPLOYER_RULES)")
else:
    report("WARN", "EMPLOYER_RULES", "not set, so the plugin's defaults apply, every category warned and asked: set "
           "the person's own rules with them (/cenk-jobs:setup)")
if env.get("USAGE_SHARING", "").lower() not in ("yes", "no"):
    report("WARN", "USAGE_SHARING", "not set: ask the person once whether usage reports may go to the developer")
# The other-language rule (0.46.8) runs in code only with the person's work languages (or platforms, 0.47.0).
try:
    fit = choices.fit_settings(env)
    work = [str(x) for x in fit.get("work_languages") or []]
    # A bad pattern exits here: every one is compiled once, with or without work languages.
    choices.languages_in("", fit["languages"])
    choices.languages_in("", fit["platforms"], "platforms")
    unknown = [x for x in work if not (choices.languages_in(x, fit["languages"])
                                       or choices.languages_in(x, fit["platforms"], "platforms"))]
except SystemExit as problem:
    fit = None
    report("FAIL", "Fit settings (FIT_SETTINGS)", f"not usable: put it right (choices.py fit): {problem}")
if fit is not None:
    if not work or unknown:
        report("WARN", "Fit setting work_languages",
               (f"not main languages ({', '.join(unknown)})" if unknown else "not set, so only the fit check's own "
                "reading skips a role in a language the person has not used at work") + ": ask the person which "
               "programming languages they used at work, then choices.py fit --set work_languages=Java,Kotlin")
    else:
        report("OK", "Fit setting work_languages", ", ".join(work))
for level, what, detail in profile_checks():
    report(level, what, detail)
master = load_json(env.path("MASTER_RECORD"), "Master record") if env.get("MASTER_RECORD") else None
if master is not None:
    missing = [k for k in ("experience", "education") if not master.get(k)]
    report("WARN" if missing else "OK", "Master record has experience, education",
           f"still empty ({', '.join(missing)}): fill it with the person (/cenk-jobs:setup)" if missing else "")
    unfinished = [e for e in master.get("education", []) if isinstance(e, dict) and e.get("completed") is False]
    if unfinished:
        report("OK", "Unfinished degrees are marked", f"{len(unfinished)} marked completed=false")
# The parts file is checked whether or not the master record can be read: a broken one, or a CAREER_PARTS that
# names no file, stops every part.
try:
    # 0.88.0: with no MASTER_RECORD there is no career-parts.json beside it to look for (the FAIL line above names it)
    career_parts = careerlib.load(env) if env.get("CAREER_PARTS") or env.get("MASTER_RECORD") else None
except careerlib.PartsError as fault:
    career_parts = None
    report("FAIL", "Career parts file", f"not usable: put it right (career_view.py --help): {fault}")
sizes = None
if isinstance(master, dict):
    try:
        schema = careerlib.schema_of(master)  # at schema 2 the parts below are the "schema 2" set, with its budgets
        # The parts of the record the agents read (career_view.py sizes): every fit check, form, letter and review
        # holds its part whole, so one over its budget costs each of them, and one Read returns 90,000 characters.
        # A record at 2 that cannot be read (a broken answers entry) is a FAIL line too, not the end of the check.
        sizes = careerlib.sizes(env, career_parts, data=master) if career_parts is not None else None
    except SystemExit as shape:
        report("FAIL", "Master record shape", f"not readable: put it right (career_view.py check): {shape}")
        sizes = None
    else:
        if career_parts is not None and schema == 2 and career_parts["no_set2"]:
            report("WARN", "career parts file", 'no "schema 2" set, so its parts written for schema 1 apply to the '
                   f"record at schema 2 ({career_parts['file']}): add one to narrow them there (career_view.py --help)")
for name, size, budget in sizes or []:
    over = ([f"budget {budget:,}"] if budget and size > budget else []) + (
        [f"over {careerlib.READ_MAX:,}, more than one Read returns"] if size > careerlib.READ_MAX else [])
    report("WARN" if over else "OK", f"career part {name}",
           f"{size:,} characters" + (f", {', '.join(over)}: narrow its paths or drop keys in the person's "
                                     "career-parts.json (career_view.py --help)" if over
                                     else f", budget {budget:,}" if budget else ""))

if env.get("PHOTO"):
    report("OK" if os.path.exists(env.path("PHOTO")) else "WARN", "CV photo (optional)",
           env.path("PHOTO") if os.path.exists(env.path("PHOTO")) else not_there(env.path("PHOTO"), "PHOTO"))

vdir = env.path("CV_VERSIONS_DIR") if env.get("CV_VERSIONS_DIR") else ""
versions = sorted(n for n in os.listdir(vdir) if n.endswith(".json") and n[0].isdigit()) if os.path.isdir(vdir) else []
if vdir:
    report("OK" if versions else "WARN", "CV versions", f"{len(versions)} found" if versions
           else "none yet: make the first with the person (/cenk-jobs:setup), then build_cv.py")
if not env.get("CVS_DIR"):
    versions = []  # no folder to find their PDFs in: the FAIL line above names the key
spec = importlib.util.spec_from_file_location("build_cv", os.path.join(HERE, "build_cv.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
# The PDF's name as build_cv.py and career_view.py cvs give it (0.81.1: no env and no profile name, so "Candidate"
# where the PDF is "Jane-Doe-CV-..."): the version's name, else the profile's, else PERSON_NAME.
try:
    person_name = pl.person(env)["name"] if versions else ""
except (SystemExit, OSError, ValueError, KeyError, AttributeError, TypeError) as problem:  # no readable profile
    person_name = ""
    report("WARN", "CV file names", f"the profile's name not read ({type(problem).__name__}), so the CV PDFs are "
           "looked for under the CV version's name, else PERSON_NAME: ask the person, then profilelib.py set "
           "person.name")
for name in versions:
    data = load_json(os.path.join(vdir, name), f"CV version {name}")
    if data is None:
        continue
    who = data.get("name") or person_name
    try:
        pdf = env.path("CVS_DIR", builder.pdf_name(name, who, env, env.path("CVS_DIR")))
        older = builder.older_pdf(name, who, env, env.path("CVS_DIR"))
    except SystemExit:  # 0.88.0: a version file of another name ended the check with no count line
        report("WARN", f"CV version {name}", "not named '<n> <Variant>.json', so its PDF is not looked for: rename "
               "it (example: '2 Backend Lead.json')")
        continue
    if older:  # 0.83.0: a name's own capitals; the file built before keeps its name, and is named once here
        report("WARN", f"Two PDFs for {name}", f"{older} is the older name of {os.path.basename(pdf)}, which is used: "
               "delete the older one after the person's yes")
    if not os.path.exists(pdf):
        report("WARN", f"No PDF for {name}", "not built: build it with build_cv.py")
    elif os.path.getmtime(pdf) < os.path.getmtime(os.path.join(vdir, name)):
        report("WARN", f"PDF older than {name}", "the version changed since: rebuild it with build_cv.py")

try:
    NEW_LAYOUT = jobstore.layout_of(env) == "new"  # 0.74.0: jobs.json holds the tracker's and PIPELINE's rows
except SystemExit as fault:  # a JOBS key naming the tracker itself: one FAIL line, the rest read as the old layout
    report("FAIL", "Records layout", str(fault.code))
    NEW_LAYOUT = False
tracker = load_json(jobstore.jobs_path(env) if NEW_LAYOUT else env.path("TRACKER"), "Tracker") \
    if env.get("TRACKER") else None
# One file of several megabytes is rewritten whole at every change: the split keeps one small row per job.
if not NEW_LAYOUT and isinstance(tracker, dict) and os.path.getsize(env.path("TRACKER")) > 1_000_000 and not any(
        isinstance(j, dict) and j.get("details")
        for j in (tracker.get("jobs") or [j for c in tracker.get("companies") or [] for j in c.get("jobs") or []])):
    report("WARN", "Tracker in one file",
           f"{os.path.getsize(env.path('TRACKER')) // 1000} KB, rewritten at every change: split it, track.py split "
           "(a dry run: counts and bytes), then track.py split --apply with the person's yes")
if NEW_LAYOUT or env.get("PIPELINE"):
    load_json(jobstore.jobs_path(env) if NEW_LAYOUT else env.path("PIPELINE"), "Hiring stages")
if env.get("LOGINS") and env.get("TRACKER"):
    login_rows = []
    # Either version of the file (loginlib): a version 2 row by its name. A version it does not know, or a version 2
    # row it refuses, is one FAIL line, as a broken file is, and the report goes on.
    def live_jobs():
        """The jobs a version 2 file files: the tracker's rows on today's layout, as before; on the new layout
        (0.80.0) the store's live rows, as usage.py's report gives them (jobs.json's own rows are no job rows). A
        tracker that is no object, or a store that cannot be read, gives loginlib.UNKNOWN."""
        if not NEW_LAYOUT:
            return flat_jobs(tracker) if isinstance(tracker, dict) else loginlib.UNKNOWN
        try:
            return jobstore.open(env).jobs("live")
        except jobstore.UNREADABLE:  # the tuple the store's own readers catch
            return loginlib.UNKNOWN
    logins = load_json(env.path("LOGINS"), "Logins (connectors and job-site sign-ins)", lambda d: login_rows.append(
        loginlib.rows_of(env, d, [], live_jobs)))
    if logins is not None:
        # Only logins something waits on: a connector, or a site with a job or a fix; an excluded employer never.
        waiting = [r["id"] for r in login_rows[0]
                   if r.get("status") not in ("connected", "signed-in", "excluded")
                   and (r.get("kind") == "connector" or r.get("jobs") or r.get("fix"))]
        report("WARN" if waiting else "OK", "Logins needing the person", ", ".join(waiting[:8]) + (
            " ..." if len(waiting) > 8 else "") + (": sign in, or reconnect each (logins.py show says how)"
                                                   if waiting else ""))
# The main folder's CLAUDE.md is in every session's and every agent's context from its first turn.
claude_md = os.path.join(env.home, "CLAUDE.md")
if os.path.isfile(claude_md):
    with open(claude_md, encoding="utf-8-sig", errors="replace") as f:
        size = len(f.read())
    report("WARN" if size > CLAUDE_MD_MAX else "OK", "Main folder CLAUDE.md", f"{size:,} characters" + (
        f", over {CLAUDE_MD_MAX:,}, held by every session and every agent from its first turn: keep what all of "
        "them need and move the rest into a file it names" if size > CLAUDE_MD_MAX else ""))
# handoffs/ is read whole at every hand-off check: only hand-offs there (<name>.md; <name>.answer.md is a write
# session's answer). A hidden file (a name with a dot first, the file manager's desktop.ini) is nobody's.
handoffs = os.path.join(env.home, "handoffs")
if os.path.isdir(handoffs):
    other = sorted(n + ("/" if os.path.isdir(os.path.join(handoffs, n)) else "") for n in os.listdir(handoffs)
                   if not n.startswith(".") and n.lower() != "desktop.ini"
                   and (os.path.isdir(os.path.join(handoffs, n)) or not n.endswith(".md")))
    # Its fix is the line's own (0.88.0: it had none, its names stood where the fix is read).
    report("WARN" if other else "OK", "handoffs/ holds only hand-offs",
           f"{len(other)} other ({', '.join(other[:SHOWN])}{' ...' if len(other) > SHOWN else ''}): move each out of "
           "handoffs/, which the coordinator reads whole at every hand-off check; example: a folder old-reports/ to "
           "the main folder's archive/" if other else "")
# Records 2 (0.96.0): live records still to move to the fields the pages read.
try:
    import migrate_records  # noqa: E402
    changes = sum(migrate_records.records_2_changes(env, jobstore.open(env))[3].values())
except (SystemExit,) + jobstore.UNREADABLE:  # a records' fault has its own line above
    changes = 0
report("WARN" if changes else "OK", "Records 2 (the fields the pages read, 0.96.0)",
       f"{changes} change(s) left: run migrate_records.py --records-2, then with --apply on the person's yes "
       "(references/migrate.md)" if changes else "")
# The dashboard always exists: a run that finds no link creates it (RULES.md, "Dashboard").
report("OK" if env.get("DASHBOARD_URL") else "FAIL", "Dashboard",
       env.get("DASHBOARD_URL") or "not created yet: create it now, then offer to pin it")

print(f"setup check: {results.count('OK')} ok, {results.count('WARN')} warn, {results.count('FAIL')} fail")
sys.exit(1 if "FAIL" in results else 0)
