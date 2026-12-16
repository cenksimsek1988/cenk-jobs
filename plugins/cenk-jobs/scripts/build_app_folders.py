"""Build the job-applications folder from the tracker and the hiring stages: one folder per application.

Usage: python -I build_app_folders.py [--env <job-search.env>]
Layout under APPLICATIONS_DIR:
  README.md       fast-lookup summary: next steps first, then one table per stage
  index.json      the build's index (appview.py): each job's folder and the fingerprint of what made its files
  pending/        sent, no answer yet
  no-answer/      sent, no answer for 2 weeks (0.86.0: PIPELINE stage no-answer, set by track.py no-answer)
  approved/       moved forward; one subfolder per hiring step ("NN <date> <name>") for prep.md, cheat-sheet.md and
                  feedback.md
  rejected/       turned down, with the date and the reason given
  closed/         the position closed, was filled or put on hold before a decision on the person: not a rejection
  declined/       the person said no at some step, with the date and why (ethics, relocation, pay, other)
  not-applied/    prepared or found but not sent, with what blocks each one (and its own README.md)
  _cv-versions/   only with SENT_CVS_DIR: the CVs sent before the current ones in CVS_DIR, as they were sent
Every application folder holds overview.md (with the fit check's reason), company.md and the cover letter. A job
whose fingerprint (its row, detail and PIPELINE entry, its company's, its folder's file names) is the one in the
index, and whose folder is there, is left alone: no file of it is opened or written. Any other job's two files are
written again only where their text changed (an unchanged file keeps its time, so Google Drive syncs nothing); a
row's detail file is read only for a job that gets a folder. role.md and the application-level prep.md are no longer
written (0.69.0); existing ones stay. Files written later (job-description.md, notes.md and every file inside a step
folder) are never overwritten, and a folder whose stage changed is moved, not recreated; so is one named by a title
`track.py role` replaced, the one the index names for a job whose title, employer or applied date changed, and a step
folder whose date or name changed (0.81.0). A job keeps its folder when another job of its name comes or goes; a
folder another job holds is never written into (the job's name gets its id). A move that fails (a file open in a
viewer) leaves both folders and prints one line. The run prints "<n> applications: <k> written, <m> unchanged".
A step folder gets a feedback.md form once; Claude writes prep.md and cheat-sheet.md there before the step, and the
overview links them once they exist. A sent job's CV and letter are copied into its folder once, so the folder keeps
what was really sent. When a not-applied job is sent or dropped, the files the person or Claude wrote in its folder
(job-description.md, notes.md, ...) move to its new folder, and the old folder is removed only when its overview.md
names a job and nothing is left but files this script wrote; otherwise it stays and the run names it. Nothing else is ever deleted, and a
folder is moved only onto a name that does not exist yet.
One fixed folder a job (0.87.0, appview.py): on the new layout a job whose row holds a valid "folder" is built in
APPLICATIONS_DIR/<folder> ("J7 Acme - Engineer") at every stage: never moved, renamed or claimed, made again when
gone; its links go "../" up. Where move_folders.py --apply ended (its done marker), a job with no key and no folder
today's rules find gets one at once, and its key is written at the end of the build ("folder keys: 1 written ...";
another session's write since this build read the records: "folder keys: not written (STALE ...)", exit 3, and the
next build writes it; another refusal: exit 1). With no done marker a new job gets a stage folder (a line says so
when jobs hold keys). With move.pending.json there (a move cut short) nothing is written: one line, exit 1. After
the move (0.88.0) no stage folder of a sent stage is made: one the person removed stays gone; not-applied/ stays for
its README.md, and a job left in a stage folder makes that one. No folder is deleted.

Reads TRACKER (either shape, see trackerlib.py), PIPELINE, CVS_DIR and the person's name (profilelib.person: the
profile's person.name, or PERSON_NAME where set), and these optional keys:
  SENT_CVS_DIR          CVs sent before the ones now in CVS_DIR: each is copied once into _cv-versions/, and a sent
                        job without its own "cv" path links its CV there.
  SENT_CVS_BEFORE_DIRS  ';'-separated folders with earlier copies of some of those CVs; a copy found there is the one
                        that was really sent, so it goes into _cv-versions/ instead.
  REDACT_FILE           lines "<regex> => <replacement>" ('#' starts a comment): private text, such as a home address
                        or an ID number typed into a form, is replaced in every file written here. Keep that file
                        outside shared folders.
  TRACKER_SETTINGS      a JSON file; this script reads "cv_names": [[<regex>, <CV file name>], ...] for notes that
                        name a CV in words ("sent with the TD CV"), and "cv_copied_when_note_has": a phrase in a sent
                        job's note meaning its CV is the current one in CVS_DIR rather than one in _cv-versions/.
Pipeline entries (written by track.py step, outcome, received and no-answer; templates/schemas/pipeline.schema.json):
{"stage": "approved", "steps": [{date, time, name, with, how, due, link, mail, done, cancelled}],
"same_as": <job id>, "reminder": ...} (a step's "done" is the date it was done: it leaves Next steps and its line says
so; an entry with "same_as" and no stage of its own takes the stage, date and reason of the entry it names) or {"stage": "rejected", "date": ..., "reason": ...} ("rejected": {date, reason} works too), or
{"stage": "closed", "date": ..., "reason": ...} (the role closed, was filled or put on hold), or {"stage": "declined",
"date": ..., "why": ethics|relocation|pay|other, "reason": ...} (the person said no).
A step's link is its own page (meeting, test, booking, interview) and mail the Gmail link of the email that set it;
the overview's step line links both.
"""
import datetime
import filecmp
import functools
import hashlib
import os
import re
import shutil
import stat
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appview as av  # noqa: E402
import cli  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from appview import DECLINED_WHY, STAGES  # noqa: E402
from trackerlib import DETAILS, applied_on, no_pay, step_closed  # noqa: E402

cli.helped(__doc__, __file__)
# Folder names are record text: a cp1252 console would end the run in a traceback after every write.
if hasattr(sys.stdout, "reconfigure"):  # a caller that captures stdout gives no file stream
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
args = sys.argv[1:]
env_file = None
if "--env" in args:
    _i = args.index("--env")
    if _i + 1 >= len(args) or args[_i + 1].startswith("--"):
        sys.exit(cli.usage(__doc__, __file__))
    env_file = args[_i + 1]
    del args[_i:_i + 2]
if args:  # a mistyped flag ("--evn") would build the default env's folders: refused, nothing written
    sys.exit(f"unknown argument {args[0]}: build_app_folders.py --help lists the options")
env = jsenv.load(env_file, __file__)
out = env.path("APPLICATIONS_DIR")
# Every job, ended ones too: a sent job keeps its folder after it ended. PIPELINE unset stops the run, as before.
ST = jobstore.open(env, unset={"pipeline": jobstore.RAISE})
data = ST.tracker()  # summary rows: a row's detail (prep, history, ties) is read only for a job the run keeps
ST.one_verdict()  # 0.85.0: a merged jobs.json beside an EMPLOYER_CHECKS without its marker: one line, nothing built
pipeline = ST.pipeline("all")
today = datetime.date.today().isoformat()
REC = av.Records(env, data, pipeline, ST)  # the overview's head and step lines, the CV and place, from the records
if not REC.first_name:  # every folder would be built again for "Candidate", and back on the next run with the name
    sys.exit("no name for the folders: set person.name in the profile (profilelib.py set person.name '\"<name>\"'), "
             "or PERSON_NAME in job-search.env; nothing written")
if ST.layout == "new" and av.move_under_way(env, "build_app_folders"):  # 0.87.0: move_folders.py --apply cut short
    sys.exit(av.move_under_way(env, "build_app_folders"))
# 0.87.0: a row's valid "folder" is its fixed folder always (new layout); a new job is made one only where a folder
# move ended (its done marker); with none (no move ran, or move-folders/ was deleted) a new job gets a stage folder.
MOVED = ST.layout == "new" and av.moved_home(env)
settings = REC.settings
NOTE = REC.note
full = REC.full
clean = REC.clean
line = REC.line
note_of = REC.note_of
cv_sent = REC.cv_sent
where = REC.where
CV_PREFIX = REC.cv_prefix
FIRST_NAME = REC.first_name
OPEN_ORDER = ["waiting on you", "waiting on you (captcha)", "needs your account on the site", "ready to send",
              "not prepared yet"]
# The generated files' format: a new number builds every folder again once.
FORMAT = 1
FEEDBACK = """# Feedback: {step} - {company}

Filled in after the step, from {who} account of it in chat.

- **When:** {when}
- **With:** {with_}
- **Format:** {how}

## How it went

## Questions they asked

## What they told me (team, product, process, pay, timeline)

## What I would answer better next time

## Follow-ups and open questions

## Outcome and next step
"""


def resolve(path):
    path = (path or "").strip()
    if not path:
        return ""
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(env.home, path))


LIVE_CVS = env.path("CVS_DIR")
try:
    LIVE_LINK = os.path.relpath(LIVE_CVS, out).replace(os.sep, "/")
    LIVE_FROM = "../../" + LIVE_LINK  # from an application folder
except ValueError:  # CVS_DIR on another drive than APPLICATIONS_DIR: an absolute link
    LIVE_LINK = LIVE_FROM = LIVE_CVS.replace(os.sep, "/")
SENT_CVS = env.path("SENT_CVS_DIR") if env.get("SENT_CVS_DIR") else ""
if SENT_CVS and not os.path.isdir(SENT_CVS):
    sys.exit(f"SENT_CVS_DIR: no folder {SENT_CVS}: fix the line in job-search.env; nothing written")
SENT_BEFORE = [resolve(p) for p in (env.get("SENT_CVS_BEFORE_DIRS") or "").split(";") if p.strip()]
NEW_CV_MARK = settings.get("cv_copied_when_note_has", "")

FULL = 10 ** 6  # safe()'s limit for a name unique() cuts itself
safe = av.safe  # one rule for a folder name (0.87.0: in appview, which the fixed folder's name takes too)


def applied(job):
    return applied_on(job, NOTE) or "undated"


def cell(text):
    """A README table cell: a "|" in a title or a name would split the row."""
    return clean(text).replace("|", "/")


EMPLOYERS_SHARED, EMPLOYERS_OWN = el.blacklist(), el.checks_file(env)


@functools.lru_cache(maxsize=None)
def environment_section(name):
    """company.md's section on what employee reviews say, or "" when nobody has looked yet; once per employer."""
    found = el.environment_of(env, name, EMPLOYERS_SHARED, EMPLOYERS_OWN)
    if not found:
        return ""
    head = "\n## Working environment\n\n"
    if not found.get("reviews"):
        return head + f"No employee reviews found (checked {found.get('checked', '')}).\n"
    return (head + line("Rating", f"{found['rating']:g} of {found.get('scale', 5):g}, from {found['reviews']} reviews")
            + line("Repeated complaints", ", ".join(found.get("complaints") or []))
            + line("Source", found.get("source_url")) + line("Checked", found.get("checked")))


def cv_link(cv, sent, job, path, up="../../"):
    """A sent job keeps its own copy of the CV it was sent with; one sent before CVS_DIR's CVs links _cv-versions;
    an unsent one links the current CV. up: the way from the folder to APPLICATIONS_DIR ("../" from a fixed one)."""
    own = os.path.join(path, cv)
    if sent and job.get("cv"):
        src = resolve(job["cv"])
        if not os.path.exists(own) and os.path.isfile(src):
            copy_in(src, own)
        return f"[{cv}](<{cv}>)"
    if sent and SENT_CVS and not (NEW_CV_MARK and NEW_CV_MARK in note_of(job)):
        return f"[{cv}](<{up}_cv-versions/{cv}>)"
    if sent:
        if not os.path.exists(own) and os.path.exists(os.path.join(LIVE_CVS, cv)):
            copy_in(os.path.join(LIVE_CVS, cv), own)
        return f"[{cv}](<{cv}>)"
    return f"[{cv}](<{LIVE_FROM if up == '../../' or LIVE_FROM == LIVE_LINK else up + LIVE_LINK}/{cv}>)"


def step_folder(n, step):
    return safe(f"{n:02d} {step.get('date', '')} {step.get('name', 'Step')}", 60)


def write(path, text):
    """The file, written only when its text changed: an unchanged one keeps its time, so Google Drive syncs nothing."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            if f.read() == text:
                return
    except (OSError, UnicodeDecodeError):
        pass
    try:  # a temporary file, then a replace: a kill leaves the old file whole, never a cut overview.md
        recordlib.write_file(path, text)
    except OSError as exc:
        refused(path, exc)


FAULTS = []  # the files this run could not write or copy (a file open in a viewer): one line each, the run goes on


def refused(path, exc):
    """One line for a file not written or copied; its job's stored fingerprint will not match, so the next build
    tries again."""
    FAULTS.append(path)
    print(f"{os.path.relpath(path, out)}: not written ({exc.strerror or exc}): the next build tries again"
          .replace(os.sep, "/"))


def copy_in(src, dest):
    """src copied to dest (a CV or letter into a folder); a refusal is one line."""
    try:
        shutil.copy2(src, dest)
    except OSError as exc:
        refused(dest, exc)


UNREAD = av.UNREAD  # id_in of an overview.md that is there and cannot be read: no job's, and not free either
id_in = av.id_in  # the job id an overview.md names (0.87.0: in appview, which move_folders.py reads it by too)


def own(folder, job_id):
    """True when the folder may hold this job: its overview.md names this id, or no id."""
    return id_in(os.path.join(folder, "overview.md")) in ("", job_id)


def moved(old, target):
    """old renamed to target, which does not exist: True; False when the rename fails (a file open in a viewer, a
    synced drive): both stay as they are, one line says so and the run goes on. A rename, never a copy: nothing is
    half moved, nothing overwritten."""
    try:
        os.rename(old, target)
        return True
    except OSError as exc:
        print(f"{os.path.relpath(old, out)}: not moved to {os.path.relpath(target, out)} ({exc.strerror or exc}): "
              "its files stay; the next build tries again".replace(os.sep, "/"))
        return False


def unread(indexed, target):
    """True, with one line, when the folder the index names for a job has an overview.md that cannot be read (a
    lock, a Drive file not on disk): a move that failed. The job keeps that folder for this run and the next build
    tries again; never a second folder."""
    if id_in(os.path.join(indexed, "overview.md")) != UNREAD:
        return False
    print(f"{os.path.relpath(indexed, out)}: not moved to {os.path.relpath(target, out)} (its overview.md cannot be "
          "read): its files stay; the next build tries again".replace(os.sep, "/"))
    return True


def place_folder(folder, target_dir, olds=(), job_id=""):
    """The application's folder in its stage directory: an existing folder of this job moved there, else a new one.
    Candidates, each only when its overview names this job or no id: the folder the index names for it (a title,
    employer or applied date changed), then the same name in another stage (the stage changed), then the names its
    earlier titles gave it (old_names), whose overview must name this job. Returns the folder's path: the old one when
    the move failed."""
    target = os.path.join(target_dir, folder)
    if not os.path.isdir(target):
        dirs = [out] + [os.path.join(out, s) for s in STAGES]
        indexed = indexed_folder(job_id, STAGES)  # a not-applied one is the stale pass's: only its own files move
        if indexed and unread(indexed, target):
            return indexed
        old = next((p for p in [indexed] if p and os.path.normcase(p) != os.path.normcase(target)
                    and own(p, job_id)), "") or next(
            (os.path.join(d, name) for name in (folder, *olds) for d in dirs
             if os.path.join(d, name) != target and os.path.isdir(os.path.join(d, name))
             and (own(os.path.join(d, name), job_id) if name == folder
                  else id_in(os.path.join(d, name, "overview.md")) == job_id)), "")
        if old and not moved(old, target):
            return old
    os.makedirs(target, exist_ok=True)
    return target


def role_titles(job):
    """The titles a job had before track.py role gave it the role the person is really in (0.47.0): its folder may
    still be named by one, and moves to the new name instead of being left behind. Example: "Senior Golang
    Engineer" before "Backend developer, Java + Kafka"."""
    found = []
    for h in job.get("history") or []:
        if isinstance(h, dict) and h.get("posting_title"):
            for t in (h.get("title_before"), h["posting_title"], (h.get("prep") or {}).get("title")):
                if t and t not in found:
                    found.append(t)
    return found


def old_names(job, prefix, title=""):
    """The folder names the job's earlier titles gave it, each also with the id unique() adds to a shared one.
    prefix: "<date> <employer> - " for a sent job, "<employer> - " for one not sent. title: the current one, whose
    name cut at 70 characters without the id (before 0.51.0) moves to the name with it."""
    names = [safe(f"{prefix}{title}")] if title else []
    for t in role_titles(job):
        name = safe(f"{prefix}{t}")
        names += [name, f"{safe(name, max(0, 70 - len(job['id']) - 3))} ({job['id']})"]
    return names


def earlier_notes(job):
    """Notes a job had before its current one (track.py keeps them in its history when it replaces one)."""
    current, rows = note_of(job), []
    for h in job.get("history") or []:
        text = h.get(NOTE) or h.get("note") or h.get("outcome") or ""
        if text and text != current and text != "added":
            when = h.get("date") or f"until {h.get('until', '?')}"
            rows.append(f"- {when}, {h.get('status', '')}: {clean(text)}")
    return "## Earlier notes\n\n" + "\n".join(rows) + "\n\n" if rows else ""


def fit_section(job, prep):
    """The fit check's verdict and reason (role.md showed them before 0.69.0), pay figures masked."""
    fit = no_pay(clean(job.get("fit") or ""))
    # Each line masked on its own: a reason of three paragraphs stays three paragraphs.
    reason = "\n".join(no_pay(x) for x in clean(prep.get("reason") or "").splitlines()).strip("\n")
    if not (fit or reason):
        return ""
    return "## Fit check\n\n" + (f"- **Fit:** {fit}\n" if fit else "") + (f"\n{reason}\n" if reason else "") + "\n"


def stat_of(path):
    """[size, mtime] of a source file a folder copies (a CV, a letter), or None: no file is opened."""
    try:
        st = os.stat(path)
        return [st.st_size, st.st_mtime_ns]
    except (OSError, ValueError):
        return None


def bare(row):
    """A row as its fingerprint reads it: without the detail file's name and, for a company, its jobs."""
    return {k: v for k, v in row.items() if k not in (DETAILS, "jobs")}


os.makedirs(out, exist_ok=True)
kept_jobs, problem = av.load_index(out)  # the old index's jobs
if problem:
    print(f"{av.INDEX}: not readable ({problem}): every folder is built again")
# Where each job's folder is: the index's entry while its folder is there; for a job with none (no index, an entry
# whose folder is gone), the first folder the index does not name whose overview.md names the job. Only those
# folders are opened: a hand-made one, a stale one, all of them when the index is gone.
_there = {}  # "<stage>/<name>", lower case -> it is a folder: one listing per stage folder, no stat per job
for _stage in ("not-applied",) + STAGES:
    if os.path.isdir(os.path.join(out, _stage)):
        with os.scandir(os.path.join(out, _stage)) as _entries:
            _there.update({f"{_stage}/{e.name}".lower(): e.is_dir() for e in _entries})
known = {jid: e for jid, e in (kept_jobs or {}).items() if _there.get(str(e.get("folder", "")).lower())}
_named = {e["folder"].lower() for e in known.values()}
claims = {}  # job id -> [(stage, name)] of the folders the index does not name whose overview.md names it
for stage in ("not-applied",) + STAGES:
    base = os.path.join(out, stage)
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if _there.get(f"{stage}/{name}".lower()) and f"{stage}/{name}".lower() not in _named:
            found = id_in(os.path.join(base, name, "overview.md"))
            if found not in ("", UNREAD) and found not in known:
                claims.setdefault(found, []).append((stage, name))
if SENT_CVS:
    versions = os.path.join(out, "_cv-versions")
    os.makedirs(versions, exist_ok=True)
    # The record of the earlier CVs as sent: copy only what is missing, never overwrite.
    for name in os.listdir(SENT_CVS):
        if name.endswith(".pdf") and not os.path.exists(os.path.join(versions, name)):
            src = next((os.path.join(d, name) for d in SENT_BEFORE if os.path.isfile(os.path.join(d, name))),
                       os.path.join(SENT_CVS, name))
            copy_in(src, os.path.join(versions, name))
# 0.88.0: where a folder move ended (MOVED, the move's done marker) no stage folder of the sent stages is made: each
# job has its fixed folder, and the ones the person removed after the move stay gone (a job left in a stage folder
# makes its own). not-applied/ stays, for its README.md (the jobs not applied yet). Nothing here deletes a folder.
for stage in STAGES if not MOVED else ():
    os.makedirs(os.path.join(out, stage), exist_ok=True)
pending_dir = os.path.join(out, "not-applied")
os.makedirs(pending_dir, exist_ok=True)
before = set(os.listdir(pending_dir))

def named_pairs():
    """Every (company, job) of the store; a company row with no name reads as "", as the records' view reads it
    (0.81.0: such a row ended the build in a KeyError); a job row with no id has no folder (0.81.1: a KeyError;
    records.py check names it)."""
    for company, job in ST.pairs("all"):
        if not job.get("id"):
            continue
        if not isinstance(company.get("name"), str):
            company["name"] = ""
        yield company, job


# One fixed folder a job (0.87.0): FIXED, each such job's folder name under APPLICATIONS_DIR, built there at every
# stage (never placed, moved or renamed: out of settle, claims and the stale pass). A row's valid "folder" key gives it,
# always on the new layout. Only where a folder move ended (MOVED) a job with none gets one, when today's rules find no
# folder of it: the index's one-part entry or a folder at the root of its id whose overview.md names it (a build whose
# key write was refused), else a new one, av.fixed_name; its key is written at the end of the build (NEW_KEYS).
FIXED, NEW_KEYS, FIXED_LINES = {}, {}, []
_ROOTED = []  # av.root_folders(out): the root's folders of each id (the find-again rule), listed once at first need


def rooted(jid):
    """The folders at APPLICATIONS_DIR's root that are this job's own (av.root_folders), sorted."""
    if not _ROOTED:
        _ROOTED.append(av.root_folders(out))
    return _ROOTED[0].get(jid, [])


if ST.layout == "new":
    _limit = av.folder_limit(out)
    for _company, _job in named_pairs():
        _jid = _job["id"]
        if _jid in FIXED or _jid in NEW_KEYS or not any(REC.label(_company, _job)):
            continue  # one id on two rows: the first row's; a job with no folder (ended before it was sent)
        _key = _job.get("folder")
        if av.valid_folder(_jid, _key):
            # Its key's folder gone and one of its id at the root under another name (the person renamed it): built
            # there, the key unchanged, never a second folder (move_folders.py lists the job as blocked).
            _other = [n for n in rooted(_jid) if n != _key] if not os.path.isdir(os.path.join(out, _key)) else []
            FIXED[_jid] = _other[0] if _other else _key
            if _other:
                FIXED_LINES.append(f"{_jid}: its folder is at the root under another name: built there; "
                                   "move_folders.py lists it")
            continue
        if not MOVED:
            continue  # no move ended here: a new job gets a stage folder, as before 0.87.0
        _entry = str(((kept_jobs or {}).get(_jid) or {}).get("folder", ""))
        _again = _entry if av.valid_folder(_jid, _entry) and os.path.isdir(os.path.join(out, _entry)) else \
            (rooted(_jid) or [""])[0]
        if not _again and (_jid in known or claims.get(_jid)):
            continue  # a stage folder today's rules find: it stays there until a move run
        if not _again:
            if _limit < len(_jid) + 12:
                FIXED_LINES.append(f"{_jid}: no fixed folder: APPLICATIONS_DIR's path leaves {_limit} characters for "
                                   "its name: built in its stage folder")
                continue
            _merged, _full_job = full(_company, _job)
            _again = av.fixed_name(_jid, _merged["name"], av.title_for(_full_job), _limit)
            _named = id_in(os.path.join(out, _again, "overview.md"))
            if _named == UNREAD:  # whose it is cannot be told now (a Drive file not on disk, a lock): kept, no key yet
                FIXED[_jid] = _again
                FIXED_LINES.append(f"{_again}: its overview.md cannot be read: {_jid} is built there; its key is "
                                   "written by a later build")
                continue
            if _named not in ("", _jid):
                FIXED_LINES.append(f"{_again}: is there and is not {_jid}'s folder: {_jid} built in its stage folder")
                continue
        FIXED[_jid] = NEW_KEYS[_jid] = _again
    # A stage folder of a job that has its fixed one (not-applied or sent: a folder put back from a backup, an older
    # build's): left as it is, one line a job.
    for _jid in sorted(j for j in FIXED if claims.get(j) or j in known):
        FIXED_LINES.append(f"{_jid}: a stage folder is left beside its fixed folder: move_folders.py merges it")
    if FIXED and not MOVED:
        FIXED_LINES.append(f"folder keys: {len(FIXED)} jobs have their own folder, but the folder move's done marker "
                           f"is gone ({recordlib.shown(env, av.move_marker(env, 'done'))}): a new job gets a stage "
                           "folder until move_folders.py --apply writes it again")


folders = {}  # job id -> (stage, folder), for links between applications that share one process
for company, job in named_pairs():
    if job.get("status") == "submitted":
        company, job = full(company, job)
        # An application that shares another's process ("same_as") is in that one's stage unless it has its own.
        folders.setdefault(job["id"], (REC.stage(job["id"]),  # one id on two rows: the first row's name
                                       safe(f"{applied(job)} {company['name']} - {job.get('title') or ''}", FULL)))


def with_id(name, jid):
    return f"{safe(name, max(0, 70 - len(jid) - 3))} ({jid})"


def unique(names):
    """{job id: folder name} from the full names: a name over 70 characters is cut and always gets its id at the end,
    so a cut never makes two jobs' names one, now or in a later run (0.51.0); of two equal names (case aside, as
    Windows and Drive read them), the first by id keeps it and the other gets its id (0.46.7; seen 21 Nov: four roles
    at one employer in one folder). Example: "2026-11-21 Acme Holding ... - Engin (I1121b07)"."""
    names = {jid: name if len(name) <= 70 else with_id(name, jid) for jid, name in names.items()}
    first = {}
    for jid in sorted(names):
        first.setdefault(names[jid].lower(), jid)
    return {jid: name if first[name.lower()] == jid else with_id(name, jid) for jid, name in names.items()}


def indexed_folder(job_id, stages):
    """The folder the last build's index names for this job, when it is under one of these stage folders and there."""
    entry = known.get(job_id) or {}
    return av.folder_of(out, known, job_id) if str(entry.get("folder", "")).split("/")[0] in stages else ""


def forms(full, jid):
    """The names unique() can give a row of this full name, lower case: the name itself (70 characters or fewer)
    and the name with the id."""
    return {n.lower() for n in ([full] if len(full) <= 70 else []) + [with_id(full, jid)]}


def claimed(jid, full, stages, first=""):
    """The folder of a job the index does not place, from the folders whose overview.md names it (claims), in these
    stages, the row's own stage first: the one of the row's name (or its id-suffixed form); else the only one; with
    two or more and none of that name, none: one line names them and nothing of them moves. cheat_sheet.job_folder
    holds the same rule. Example: "H1: 2 folders name it: approved/A, approved/B: left as they are"."""
    mine = sorted((c for c in claims.get(jid, []) if c[0] in stages), key=lambda c: c[0] != first)
    named = [c for c in mine if c[1].lower() in forms(full, jid)]
    if named or len(mine) == 1:
        return (named or mine)[0]
    if mine:
        print(f"{jid}: {len(mine)} folders name it: {', '.join(f'{s}/{n}' for s, n in mine)}: left as they are")
    return None


def settle(full_names, stages, first=None):
    """{job id: folder name}: unique()'s names, with two rules over them (0.81.0). A job keeps the folder the index
    names for it while that folder is there, is its own and its name is one unique() can give its row (with or
    without the id, case aside): no folder is renamed because another job of that name came or went. A name whose
    folder another job holds (by the index, else by its overview.md) is never written into: this job gets its id.
    A job the index does not place takes the folder claimed() finds (first: {job id: the row's stage}).
    Example: of "Acme - Engineer" (L10) and "Acme - Engineer (L12)", L10 sent: L12 keeps its folder."""
    for jid, full in full_names.items():
        if jid not in known:
            found = claimed(jid, full, stages, (first or {}).get(jid, ""))
            if found:
                known[jid] = {"folder": f"{found[0]}/{found[1]}"}
    # One listing per stage folder, and an overview.md opened only for a folder the index does not name: a job left
    # alone stays unopened.
    owner = {}  # "<stage>/<name>", lower case -> the job the last build put there
    for jid, entry in known.items():
        owner.setdefault(str(entry.get("folder", "")).lower(), jid)
    present = {}
    for stage in stages:
        base = os.path.join(out, stage) if stage else out
        present[stage] = {n.lower() for n in (os.listdir(base) if os.path.isdir(base) else [])
                          if os.path.isdir(os.path.join(base, n))}

    def held(name, jid, elsewhere):
        """True when a folder of this name is another's. One the index names for nobody counts as another's too when
        the job's own folder (the index's) is elsewhere: that folder moves to the job's id-suffixed name, and no job
        gets two folders (a hand-made "Acme - Lead" beside the job's indexed "Acme - Tester")."""
        for stage in stages:
            if name.lower() in present[stage]:
                who = owner.get(f"{stage}/{name}".lower())
                if who != jid and (who is not None or elsewhere or not own(os.path.join(out, stage, name), jid)):
                    return True
        return False

    names, done = unique(full_names), {}
    for jid, full in full_names.items():
        entry = known.get(jid) or {}
        stage, _, name = str(entry.get("folder", "")).partition("/")
        if stage in stages and name.lower() in present[stage]:
            if name.lower() == names[jid].lower() or (
                    name.lower() in forms(full, jid) and own(os.path.join(out, stage, name), jid)):
                done[jid] = name
    for jid in sorted(full_names):
        if jid not in done:
            name = names[jid]
            stage, _, mine = str((known.get(jid) or {}).get("folder", "")).partition("/")
            elsewhere = stage in stages and mine.lower() in present[stage] and mine.lower() != name.lower()
            if held(name, jid, elsewhere) or name.lower() in {n.lower() for n in done.values()}:
                name = with_id(full_names[jid], jid)
            done[jid] = name
    return done


def title_of(company, job):
    """The title the folder names: the job's, else its prepared one (the main loop's own rule, on the merged row)."""
    company, job = full(company, job)
    return company, job.get("title") or REC.prep_of(job).get("title") or ""


sent_names = settle({jid: name for jid, (_, name) in folders.items() if jid not in FIXED}, ("",) + STAGES,
                    {jid: stage for jid, (stage, _) in folders.items() if jid not in FIXED})
# A fixed folder is ("", its name): a link to it is "<name>" from APPLICATIONS_DIR.
folders = {jid: ("", FIXED[jid]) if jid in FIXED else (stage, sent_names[jid]) for jid, (stage, _) in folders.items()}
# The not-applied folders, named the same way: the jobs the loop below keeps (open, the employer not ruled out).
open_names = {}
for company, job in named_pairs():
    # One id on two rows: the first row's name; a fixed folder is no not-applied one.
    if REC.label(company, job)[1] and job["id"] not in open_names and job["id"] not in FIXED:
        merged, title = title_of(company, job)
        open_names[job["id"]] = safe(f"{merged['name']} - {title}", FULL)
pending_names = settle(open_names, ("not-applied",))


def code_print():
    """The sha256 of the code that writes the folders' text: a release that changes it builds every folder once."""
    here = os.path.dirname(os.path.abspath(__file__))
    digest = hashlib.sha256()
    for name in ("build_app_folders.py", "appview.py", "trackerlib.py"):
        with open(os.path.join(here, name), "rb") as f:
            digest.update(f.read())
    return digest.hexdigest()


def printed_prefix():
    """The CV prefix the settings print holds: an older form (jsenv.file_prefixes), the oldest first, while a CV file of
    that form is there, so a name with an inner capital or a sharp s builds no folder again for the new form alone;
    else the new one."""
    for older in reversed(REC.cv_prefixes[1:]):
        for folder in (LIVE_CVS, SENT_CVS):
            try:
                if any(n.startswith(older) for n in os.listdir(folder)):
                    return older
            except OSError:
                pass
    return CV_PREFIX


# What every folder is made of besides its own records: a change here builds every folder again.
SETTINGS_PRINT = [FORMAT, code_print(), FIRST_NAME, printed_prefix(), LIVE_LINK, bool(SENT_CVS), NEW_CV_MARK,
                  [[p.pattern, r] for p, r in REC.redact], [[p.pattern, n] for p, n in REC.cv_said]]

rows = {s: [] for s in STAGES}
open_rows, upcoming = [], []
built_jobs = {}  # the new index's jobs: id -> (folder under out, the fingerprint's records part, the listing)
written = unchanged = 0
# An owner of a shared process first: a job that names it (same_as) links the owner's folder where it now is.
OWNERS = {e.get("same_as") for e in pipeline.values() if isinstance(e, dict) and isinstance(e.get("same_as"), str)}
for company, job in sorted(named_pairs(), key=lambda pair: pair[1].get("id") not in OWNERS):
    faults_at = len(FAULTS)
    sent, label = REC.label(company, job)
    if not (sent or label) or job["id"] in built_jobs:  # one id on two rows: the first row's folder only
        continue
    verdict = ST.verdict(company) or job.get("verdict")  # 0.85.0: the records' on a merged folder
    company, job = full(company, job)
    prep = REC.prep_of(job)
    info = REC.info(job["id"])
    title = job.get("title") or prep.get("title") or ""
    date = applied(job) if sent else ""
    fixed = job["id"] in FIXED  # its one folder at the root, whatever its stage (0.87.0)
    up = "../" if fixed else "../../"  # from the job's folder to APPLICATIONS_DIR
    if fixed:
        stage, folder = REC.stage(job["id"]) if sent else "not-applied", FIXED[job["id"]]
        path = os.path.join(out, folder)
    elif sent:
        stage, folder = folders[job["id"]]
        path = os.path.join(out, stage, folder)
    else:
        stage, folder = "not-applied", pending_names.get(job["id"]) or safe(f"{company['name']} - {title}")
        path = os.path.join(pending_dir, folder)
    rel = folder if fixed else f"{stage}/{folder}"

    # cv=none in the record: no CV went out (0.80.0), so none is linked or copied in.
    no_cv = str(job.get("cv") or "").strip().lower() == "none"
    cv = "" if no_cv else cv_sent(job, prep)
    place = where(job, prep)
    # letter=none in the record: no letter went out (a form without a letter field), so a prepared one is neither
    # listed nor copied in. Without that word, a sent job keeps the prepared letter as before: most older records
    # name no letter although one was sent.
    no_letter = str(job.get("letter") or "").strip().lower() == "none"
    letter_src = "" if no_letter else resolve(job.get("letter") or prep.get("letter_pdf") or "")
    # A job with steps of its own keeps them in its own folder, same_as or not; only one with none links the owner's.
    entry = pipeline.get(job["id"]) if isinstance(pipeline.get(job["id"]), dict) else {}
    own_steps = entry.get("steps") if isinstance(entry.get("steps"), list) and entry.get("steps") else []
    shared = None if own_steps or not isinstance(info.get("same_as"), str) else info.get("same_as")  # a list: none
    s_folder = folders[shared][1] if stage == "approved" and shared and shared in folders else ""
    steps_here = list(enumerate(own_steps, 1)) if own_steps and stage == "approved" else REC.steps(stage, info)
    actual = {}  # step number -> its folder's name, when a rename to the step's new name failed
    made_of = [SETTINGS_PRINT, rel, verdict, bare(company), bare(job), pipeline.get(job["id"]), info,
               [s_folder, list(folders[shared])] if s_folder else "",
               environment_section(company["name"]),
               [stat_of(p) for p in (letter_src, resolve(job.get("cv") or ""), os.path.join(LIVE_CVS, cv) if cv else "")
                if p]]
    kept = (kept_jobs or {}).get(job["id"]) or {}
    listed = av.listing(path)
    if kept.get("folder") == rel and os.path.isdir(path) and kept.get("fingerprint") == av.fingerprint(made_of, listed):
        unchanged += 1
    else:
        written += 1
        if fixed:
            os.makedirs(path, exist_ok=True)  # made once (again when it is gone), never moved or renamed
        elif sent:
            path = place_folder(folder, os.path.join(out, stage),
                                old_names(job, f"{date} {company['name']} - ", job.get("title") or ""), job["id"])
        else:
            if not os.path.isdir(path):
                # The job's own folder of an earlier name moves: the one the index names (a title or employer
                # changed), else one of a title track.py role replaced.
                indexed = indexed_folder(job["id"], ("not-applied",))
                if indexed and unread(indexed, path):
                    path = indexed
                else:
                    old = indexed if indexed and own(indexed, job["id"]) else next(
                        (os.path.join(pending_dir, n) for n in old_names(job, f"{company['name']} - ", title)
                         if os.path.isdir(os.path.join(pending_dir, n))
                         and id_in(os.path.join(pending_dir, n, "overview.md")) == job["id"]), "")
                    if old and not moved(old, path):
                        path = old
            os.makedirs(path, exist_ok=True)
        if not fixed and os.path.normcase(path) != os.path.normcase(os.path.join(out, stage, folder)):  # a move failed
            # The links (README, a shared process's, the stale pass's) name the folder where it is.
            folder = os.path.basename(path)
            rel = os.path.relpath(path, out).replace(os.sep, "/")
            if sent:
                folders[job["id"]] = (rel.rsplit("/", 1)[0] if "/" in rel else "", folder)
        letter = os.path.basename(letter_src) if letter_src else ""
        if letter:
            dest = os.path.join(path, letter)
            # A sent letter is copied once (the folder keeps what was sent); an unsent one follows its latest build.
            if os.path.isfile(letter_src) and not (sent and os.path.exists(dest)):
                copy_in(letter_src, dest)
            if not os.path.isfile(dest):
                letter = ""
        has_jd = os.path.isfile(os.path.join(path, "job-description.md"))

        # Hiring steps: one folder each, with feedback.md seeded once and never overwritten.
        steps_md = ""
        if s_folder:
            steps_md = (f"\n## Hiring steps\n\nThis application shares one process with "
                        f"[{s_folder}](<{up}{'/'.join(x for x in folders[shared] if x)}/overview.md>); its steps, "
                        "prep and feedback are kept there.\n")
        else:
            lines = []
            for n, step in steps_here:
                sf = step_folder(n, step)
                if not os.path.isdir(os.path.join(path, sf)):
                    # One folder per step number: a step whose date or name changed keeps its prep and feedback.
                    same = [d for d in os.listdir(path)
                            if d.startswith(f"{n:02d} ") and os.path.isdir(os.path.join(path, d))]
                    if len(same) == 1 and not moved(os.path.join(path, same[0]), os.path.join(path, sf)):
                        sf = actual[n] = same[0]
                os.makedirs(os.path.join(path, sf), exist_ok=True)
                fb = os.path.join(path, sf, "feedback.md")
                when = f"{step.get('date', '')} {step.get('time', '')}".strip()
                if not os.path.isfile(fb):
                    write(fb, FEEDBACK.format(step=step.get("name", "Step"), company=company["name"], when=when,
                                              who=f"{FIRST_NAME}'s" if FIRST_NAME else "the person's",
                                              with_=step.get("with", ""), how=step.get("how", "")))
                have = [f for f in ("prep.md", "prep.pdf", "cheat-sheet.md", "cheat-sheet.pdf", "keywords.md",
                                    "cheat-sheet-wide.html", "feedback.md")
                        if os.path.isfile(os.path.join(path, sf, f))]
                links = [f'[{f.replace(".md", "")}](<{sf}/{f}>)' for f in have]
                # The step's own page (meeting, test, booking) and the email that set it.
                links += [f"[{label}](<{step[key]}>)" for key, label in (("link", "step link"), ("mail", "email"))
                          if step.get(key)]
                lines.append(REC.step_line(n, step, " · ".join(links)))
            steps_md = "\n## Hiring steps\n\n" + "\n".join(lines) + "\n" if lines else ""

        write(os.path.join(path, "overview.md"),
              REC.head(company, job, prep, stage, label,
                       cv_link(cv, sent, job, path, up) if cv else "none sent" if no_cv else "",
                       f"[{letter}](<{letter}>)" if letter
                       else "none sent (the form had no letter field)" if no_letter else "none sent or not kept")
              + steps_md
              + (f"\n## What happened\n\n{clean(note_of(job))}\n\n" if sent else
                 f"\n## What blocks it\n\n{clean(note_of(job) or 'Not prepared yet.')}\n\n")
              + fit_section(job, prep)
              + earlier_notes(job)
              + "Files here: [company](<company.md>)"
              + (" · [job description](<job-description.md>)" if has_jd else "") + "\n")

        notes = []
        # Ties may sit under "ties" (screen-and-prepare.js) or an older "ties_for_<name>" key: show them all.
        ties = [t for k in company if k.startswith("ties") for t in company.get(k) or []]
        for items, heading in ((company.get("hits") or [], "Screening findings"), (ties, "Ties worth knowing"),
                               (company.get("not_counted") or [], "Checked, not counted")):
            if items:
                notes.append(f"## {heading}\n")
                for item in items:
                    if isinstance(item, dict):
                        src = f" ({item['source_url']})" if item.get("source_url") else ""
                        notes.append(f"- {clean(item.get('finding') or item)}{src}")
                    else:
                        notes.append(f"- {clean(item)}")
                notes.append("")
        write(os.path.join(path, "company.md"),
              f"# Company: {clean(company['name'])}\n\n" + line("Screening verdict", verdict)
              + "\n" + ("\n".join(notes) if notes else "No screening notes were recorded for this company.\n")
              + environment_section(company["name"]))
        # The folder as its files were written: a file moved in later (the stale move below) builds it once more.
        listed = av.listing(path)
    # A file not written or a step folder not renamed: the stored fingerprint cannot match; the next build tries again.
    marks = ([["not renamed", sorted(actual.items())]] if actual else []) + (
        [["not written", len(FAULTS) - faults_at]] if len(FAULTS) > faults_at else [])
    built_jobs[job["id"]] = (rel, made_of + marks, listed)
    # The coming steps for README.md's Next steps: from the records alone, for a job left alone too; the link names
    # the step folder that is there.
    for n, step in steps_here if not s_folder else []:
        sf = actual.get(n) or step_folder(n, step)
        # A step that is done, cancelled or not held is no next step, whatever its date.
        if not step_closed(step) and (step.get("due") or step.get("date", "")) >= today:
            how = step.get("how", "") + (f" **Reminder: {info['reminder']}**" if info.get("reminder") else "")
            upcoming.append((step.get("due") or step.get("date", ""),
                             "deadline" if step.get("due") else step.get("time", ""), company["name"],
                             step.get("name", "Step"), step.get("with", ""), how, f"{rel}/{sf}"))

    short = "none" if no_cv else next((cv[len(p):] for p in REC.cv_prefixes if cv.startswith(p)), cv) \
        .replace(".pdf", "") or "-"
    if sent:
        rows[stage].append((date, company["name"], title, place, short, info, rel))
    else:
        # A note's leading "<day> <month> ...: " is dropped from the table, where the date adds nothing.
        blocker = re.sub(r"^\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[^:]*: ", "",
                         clean(note_of(job) or "Not prepared yet."))
        # A fixed folder is linked from not-applied/ by "../<name>" (no not-applied folder has that name).
        open_rows.append((label, company["name"], title, place,
                          blocker[:140] + ("…" if len(blocker) > 140 else ""), "../" + folder if fixed else folder))

# A not-applied folder whose job was sent or dropped since the last run. Nothing the person or Claude wrote is ever
# deleted: when the job was sent, such files (job-description.md, notes.md, ...) move into its new folder (never over
# a file there); the folder itself is removed only when nothing is left in it but files this script wrote (its .md
# files and copies of CVs and letters, whose sources stay in their own folders). Anything else keeps the folder, and
# the run says so.
GENERATED = {"overview.md", "role.md", "company.md", "prep.md"}
# The two the build wrote before 0.69.0: one of these names is generated only with the heading the build gave it,
# else a session's own file. Example: a prep.md that starts "# Notes for the call" keeps its folder.
OLD_GENERATED = {"role.md": "# Role: ", "prep.md": "# Prep: "}


def first_line(path):
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.readline()
    except OSError:
        return ""
SOURCES = [env.path("LETTERS_DIR") if env.get("LETTERS_DIR") else "", LIVE_CVS, SENT_CVS,
           os.path.join(out, "_cv-versions")] + SENT_BEFORE


TWINS = {}  # file name -> its paths in SOURCES, indexed once, at the first has_twin


def has_twin(path):
    """True when a byte-identical copy of this file exists in a folder the copies come from (letters, CVs)."""
    if not TWINS:
        for base in SOURCES:
            for here, _, names in os.walk(base) if base and os.path.isdir(base) else []:
                for n in names:
                    TWINS.setdefault(n, []).append(os.path.join(here, n))
        TWINS.setdefault("", [])  # indexed, even when the sources are empty
    name, size = os.path.basename(path), os.path.getsize(path)
    return any(os.path.getsize(twin) == size and filecmp.cmp(path, twin, shallow=False)
               for twin in TWINS.get(name, []))


# Files a synced drive or the file manager writes into any folder (seen: Google Drive's desktop.ini kept a stale
# folder): never the person's own.
SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}


def regenerable(folder, name):
    path = os.path.join(folder, name)
    if os.path.isdir(path):
        return False
    if name in GENERATED or name.lower() in SYSTEM_FILES:
        return name not in OLD_GENERATED or first_line(path).startswith(OLD_GENERATED[name])
    # A CV or letter copy goes only when its source still holds the very same file.
    return bool(re.fullmatch("(?:" + "|".join(re.escape(p[:-len("-CV-")]) for p in REC.cv_prefixes)
                             + r")-(CV|Cover-Letter)-.+\.pdf", name)) \
        and has_twin(path)


removed_stale, kept_stale = 0, []
live = {os.path.normcase(r[5]) for r in open_rows}  # case aside: Windows and Drive read "Acme - engineer" as it
for gone in sorted(n for n in before if os.path.normcase(n) not in live):
    stale = os.path.join(pending_dir, gone)
    if not os.path.isdir(stale):
        continue
    try:
        named = id_in(os.path.join(stale, "overview.md"))
        if named == UNREAD:  # whose it is cannot be told: nothing in it is moved or removed
            kept_stale.append(f"{gone} (its overview.md cannot be read)")
            continue
        if named in FIXED:  # 0.87.0: another folder of a job that has its fixed one: left as it is (named above)
            continue
        if not named:  # no overview.md names a job: a folder the person or a session made, never this script's
            kept_stale.append(f"{gone} (no job id in it)")
            continue
        sent_to = folders.get(named)
        not_moved = []
        if sent_to:
            dest = os.path.join(out, sent_to[0], sent_to[1])
            for name in os.listdir(stale):
                if not regenerable(stale, name) and os.path.isdir(dest) and not os.path.exists(os.path.join(dest, name)):
                    # A rename, never a copy: a file open in a viewer stays where it is, once, and the next build
                    # tries again (shutil.move copied it and left the source: two copies, the folder kept for good).
                    try:
                        os.rename(os.path.join(stale, name), os.path.join(dest, name))
                    except OSError as exc:
                        not_moved.append(f"{name} not moved: {exc.strerror or exc}")
        left = os.listdir(stale)
        if not all(regenerable(stale, name) for name in left):
            kept_stale.append(gone + (f" ({'; '.join(not_moved)})" if not_moved else ""))
            continue
        with open(os.path.join(stale, "overview.md"), encoding="utf-8-sig", errors="replace") as f:
            overview = f.read()
        for name in sorted(left, key=lambda n: n == "overview.md"):  # last: it names the job for the next try
            os.chmod(os.path.join(stale, name), stat.S_IWRITE)  # a read-only desktop.ini refuses os.remove
            os.remove(os.path.join(stale, name))
        try:
            os.rmdir(stale)
        except OSError:  # its job's line goes back, so the next build finishes the removal
            write(os.path.join(stale, "overview.md"), overview)
            raise
        removed_stale += 1
    except OSError as exc:  # a synced drive may refuse for a moment: keep what is there and go on
        kept_stale.append(f"{gone} ({exc.strerror or exc})")
open_rows.sort(key=lambda r: (OPEN_ORDER.index(r[0]), r[1].lower()))
write(os.path.join(pending_dir, "README.md"),
      "# Not applied yet\n\n"
      f"{len(open_rows)} jobs prepared or found but not sent. Each folder has the same files as an application "
      "(overview with what blocks it and the fit check, company, cover letter if one was written). When one is "
      "sent, its folder moves to pending on the next daily run."
      + (" A job with its own folder (`../<id> <company> - <role>/`) keeps it: it stays where it is when the job is "
         "sent." if FIXED else "") + "\n\n"
      "| Blocked by | Company | Role | Where | What is missing | Folder |\n|---|---|---|---|---|---|\n"
      + "\n".join(f"| {r[0]} | {cell(r[1])} | {cell(r[2])} | {cell(r[3]) or '-'} | {r[4].replace('|', '/')} | "
                  f"[open](<{r[5]}/overview.md>) |" for r in open_rows) + "\n")

for stage in STAGES:
    rows[stage].sort(key=lambda r: (r[0], r[1]), reverse=True)
upcoming.sort()
total = sum(len(v) for v in rows.values())
sent_dates = [r[0] for v in rows.values() for r in v if r[0] != "undated"]


def table(stage, extra):
    head = f"| Applied | Company | Role | Where | CV | {extra} | Folder |\n|---|---|---|---|---|---|---|\n"
    body = []
    for r in rows[stage]:
        info = r[5]
        rej = info.get("rejected") if isinstance(info.get("rejected"), dict) else {}
        when_why = (f"{info.get('date') or rej.get('date') or '?'}: "
                    f"{clean(info.get('reason') or rej.get('reason') or '')[:80]}")
        col = {"approved": ", ".join(s.get("name", "Step") for s in info.get("steps") or []) or "see shared process",
               "rejected": when_why, "closed": when_why,
               "declined": f"{info.get('why') if info.get('why') in DECLINED_WHY else 'other'}, {when_why}",
               "pending": "-", "no-answer": "-"}[stage]
        body.append(f"| {r[0]} | {cell(r[1])} | {cell(r[2])} | {cell(r[3]) or '-'} | {r[4]} | {col.replace('|', '/')} | "
                    f"[open](<{r[6]}/overview.md>) |")
    return head + "\n".join(body) + "\n"


sent_span = f" between {min(sent_dates)} and {max(sent_dates)}" if sent_dates else ""
write(os.path.join(out, "README.md"),
      "# Job applications\n\n"
      f"{total} applications sent{sent_span}: "
      f"**{len(rows['approved'])} moving forward**, {len(rows['pending'])} waiting for a reply, "
      f"{len(rows['no-answer'])} with no answer for 2 weeks, "
      f"{len(rows['rejected'])} rejected, {len(rows['closed'])} closed (the position closed: not a rejection), "
      f"{len(rows['declined'])} declined by {FIRST_NAME or 'you'}. "
      f"{len(open_rows)} more are [not applied yet](<not-applied/README.md>). "
      f"Updated {today} from the job-search tracker.\n\n"
      + ("Folders: one a job at every stage, `<id> <company> - <role>/` (one subfolder per hiring step with "
         "`prep.md`, `cheat-sheet.md` and `feedback.md`), `not-applied/` (the list of the jobs not applied yet)"
         if MOVED else
         "Folders: `approved/` (one subfolder per hiring step with `prep.md`, `cheat-sheet.md` and `feedback.md`), "
         "`pending/`, `no-answer/`, `rejected/`, `closed/`, `declined/`, `not-applied/`")
      + (", and `_cv-versions/` (the CVs as sent)" if SENT_CVS else "") + ". Each application holds "
      "`overview.md` (with the fit check), `company.md`, the cover letter and, where fetched, `job-description.md`. "
      "Keep your own notes in `notes.md`: reruns never overwrite it or anything inside a step folder."
      + (" One folder a job: a job with its own folder (`<id> <company> - <role>/`, beside the stage folders) keeps "
         "it at every stage: it stays where it is, and the tables below link it." if FIXED and not MOVED else "")
      + "\n\n"
      "## Next steps\n\n"
      + ("\n".join(f"- **{u[0]} {u[1]}** {clean(u[2])}: {u[3]}, {clean(u[4])}. {clean(u[5])} "
                   f"[step folder](<{u[6]}/>)" for u in upcoming) or "None scheduled.") + "\n\n"
      f"## Moving forward ({len(rows['approved'])})\n\n" + table("approved", "Steps") + "\n"
      f"## Waiting for a reply ({len(rows['pending'])})\n\n" + table("pending", "Note") + "\n"
      f"## No answer for 2 weeks ({len(rows['no-answer'])})\n\n" + table("no-answer", "Note") + "\n"
      f"## Rejected ({len(rows['rejected'])})\n\n" + table("rejected", "When and why") + "\n"
      f"## Closed ({len(rows['closed'])})\n\n" + table("closed", "When and why") + "\n"
      f"## Declined ({len(rows['declined'])})\n\n" + table("declined", "Why and when"))
# The index last, whole: each job's folder and the fingerprint of what made its files, the folder listed as they
# were written. Written only when a job's entry changed.
jobs_index = {jid: {"folder": rel, "fingerprint": av.fingerprint(made_of, listed)}
              for jid, (rel, made_of, listed) in built_jobs.items()}
if jobs_index != kept_jobs:
    try:
        av.write_index(out, jobs_index, datetime.datetime.now().replace(microsecond=0).isoformat())
    except OSError as exc:  # Windows refuses the replace while a reader holds index.json
        print(f"{av.INDEX}: not written ({type(exc).__name__}): the next build writes it")
# The keys of the fixed folders this build made or found again (0.87.0), one write at the end, on the records as this
# build read them (its start's base): another session's write since is STALE, and the next build finds the folders
# again (the index's one-part entry, else the folder of the id at the root) and writes them.
KEYS_EXIT = 0  # a refused key write: the build's exit code after its own lines (3 STALE: run it again; else 1)
if NEW_KEYS:
    try:
        jobstore.set_folders(env, NEW_KEYS, "build_app_folders.py", base=ST.base())
        FIXED_LINES.append(f"folder keys: {len(NEW_KEYS)} written (each new job's own folder)")
    except SystemExit as fault:
        KEYS_EXIT = fault.code if isinstance(fault.code, int) and fault.code else 1
        why = fault.code if isinstance(fault.code, str) else "STALE: another session wrote the records" \
            if fault.code == recordlib.STALE_EXIT else f"exit {fault.code}"
        FIXED_LINES.append(f"folder keys: not written ({why}): the folders stay; the next build writes them")
print(total, "applications:", {s: len(v) for s, v in rows.items()}, "| not applied:", len(open_rows),
      "| upcoming steps:", len(upcoming))
print(f"{len(built_jobs)} applications: {written} written, {unchanged} unchanged")
if removed_stale or kept_stale:
    print(f"not-applied folders of jobs no longer open: {removed_stale} removed (only rewritable files in them)"
          + (f"; kept, as they hold other files: {'; '.join(kept_stale)}" if kept_stale else ""))
for _line in FIXED_LINES:
    print(_line)
if KEYS_EXIT:
    sys.exit(KEYS_EXIT)
