"""migrate_records.py: a person's application records from today's layout to the new one (design 15, section 4).

The tracker (either shape, split or not) with its details/ and PIPELINE become jobs.json, prep/<id>.json and the
archive (newlayout.convert with the added codes, then the first sweep by 0.78.0's rules, the day of the run as
today); LOGINS becomes version 2 (loginlib.to_v2; an older status banned is excluded, as logins.py sync writes it);
QUESTIONS, SESSIONS, SEARCHES and EMPLOYER_CHECKS get "version": 1 at their top (a question's status done becomes
answered) and nothing else. A company's own keys stay as they are, in jobs.json's employers part: no employer's entry
or file is written. The application folders stay where they are (a later stage).

python -I migrate_records.py --env <job-search.env> [--to <an empty folder>] [--keep]
    The dry run, safe at any time: the record files only are copied into --to (default: a new folder in the system's
    temp folder), with a job-search.env there that names them by relative paths; the new layout is made in the copy
    and compared with the old one (every job's full form, the PIPELINE form, the status counts, seven read commands
    on both copies); the report is printed (counts only); the copy is deleted, also when the run fails, unless
    --keep, which prints its path once more as the last line. The real folder is only read. --to must be empty (or
    new), and neither the main folder nor inside it.
python -I migrate_records.py --env <job-search.env> --apply --session <the coordinator's session id>
    The migration, under the coordinator's lock (sessions.py lock: taken or refreshed, and kept for the caller's
    sessions.py unlock; another coordinator's fresh lock ends it in one line). Its steps, in this order, each safe to
    repeat (the dry run first: it is step 2):
    1 jobs.json there and no migrate.pending.json: "nothing to migrate", exit 0.
    2 the dry run's conversion and compare on a copy in the system's temp folder (deleted after); the built jobs.json,
      prep/ and archive/ and the report files (report/) into migrate-<date>/ beside the tracker, each file written
      only when its bytes differ, one there that the build lacks moved aside into migrate-<date>/stale-<stamp>/. A
      blocker: the report and the blockers, exit 1; only migrate-<date>/ was written.
    3 the marker migrate.pending.json: the plugin's version, the date, the fingerprints of the tracker, PIPELINE and
      details/, the build's digests, the report's lines, the steps done.
    4 (the lock taken again first) a byte copy <name>.bak-<date> (a name taken by other bytes: -2, -3, ...) of each
      file step 5 changes, read back and compared; a .bak already holding the same bytes is used, none written over.
    5 LOGINS, QUESTIONS, SESSIONS, SEARCHES, EMPLOYER_CHECKS rewritten through recordlib (STALE: exit 3), each after
      its .bak and its schema check (a refusal: the kind and a count, one line); a file already in its new form is
      left as it is. The old layout reads each of them.
    6 the fingerprints read again: moved (a session wrote): one line, exit 1; the next run starts again at step 2.
    7 the switch (the lock taken again first, and "switching": true in the marker): migrate-<date>/prep to prep,
      migrate-<date>/archive to archive, then, the fingerprints read once more (moved: step 6's line; prep and
      archive stay for the next run's step 2), migrate-<date>/jobs.json to jobs.json (the layout changes there). A
      prep or archive there already blocks step 2 while no marker is there; one a cut run left is renamed aside as
      <name>.stale-<stamp>, with one line, and named again in the last lines.
    8 first the new layout is proved there: jobs.json a file, the store of the new layout, every live row's full form
      and the archive's index read, and (a switch this run made) jobs.json, prep and archive the build of step 2;
      else one line, nothing renamed. Then the tracker, PIPELINE and details/ renamed to <name>.bak-<date> (all three
      fingerprints checked first, then each again right before its rename; each name noted in the marker before it),
      so a reader that was missed fails on a missing file and never reads an old copy in silence.
    9 the marker renamed to migrate.done-<date>.json; last lines: the report, what step 7 moved aside, and the .bak
      names that exist.
    A run cut after any step goes on: the marker's fingerprints equal: the steps it lacks; not equal: step 2 again;
    after the switch (jobs.json there): steps 8 and 9; a cut between jobs.json's rename and the marker's save (the
    marker says switching, migrate-<date>/jobs.json is gone) counts step 7 done. A rename or a write that fails ends
    in one line (the step, the path, the error's class), never a traceback. Nothing is deleted by any step: a file is
    copied, renamed or written new (a temporary file, then a replace). Every rename to a new name is checked first:
    on Windows a rename never replaces a file; on POSIX a name that appears between the check and the rename is
    replaced, and the coordinator's lock is the guard there.

The report holds counts and key names only, never a value of the records: no note, to-do, answer, pay, title,
finding or employer name. Its files (migrate-report/ in a dry run's copy, migrate-<date>/report/ for --apply):
keys.tsv (part, key, place, count: every key the old files hold and where it goes) and ids.tsv (id, what, key: the
jobs a blocker or a compare names, by id; a row with no id by its place; a company by its place).
Blockers, each one line with its count and what clears it, stop --apply before step 3: an id on two rows; a job with
no id; a file that is no JSON; a key with no rule; a view that differs; convert's and to_v2's own refusals (an id
that is no file name, an id equal to a PIPELINE entry of no job ignoring case, two companies of one name, a prep that
is no object, a PIPELINE entry convert cannot place, a logins row version 2 cannot hold, a file step 5 would write
that its schema refuses); a prep or archive of the person's own beside the tracker; a tracker named jobs.json; a
fault of the build itself (its class and frames as <script>:<line>, never its text).
CENK_MIGRATE_STOP=<step> (a test hook, read by this script only): the run stops after that step, exit 1; inside a step:
7a after prep's rename, 7b after archive's, 7c after jobs.json's rename and before the marker's save, 8a after the
tracker's rename.
Example: `migrate_records.py --env C:/t/m1/job-search.env --to C:/t/mig-1`, then the same with --apply --session
local_ab12.

python -I migrate_records.py --env <job-search.env> --records-2 [--apply --session <the coordinator's session id>]
    0.96.0, on either layout: the live records to the strict fields the pages read, so no reader looks at words.
    Alone, the dry run: what would change, counts and job ids only, nothing written. With --apply (under the
    coordinator's lock): a .bak-<date> byte copy of each file it changes, then the changes through the records'
    scripts' own saves (STALE: exit 3, run it again); a second run changes nothing. The changes:
      a to-do of kind "info" or none: todo; a to-do whose text starts "Claude:" (trackerlib.CLAUDE_PREFIX): owner
      claude, the prefix cut; a working to-do: owner claude (0.97.0: on records already at 0.96.0 too);
      a hiring step done only by a word in its how ("phone, done 2026-11-10"; trackerlib.done_in_how): done
      <that date, else the step's date> (0.98.0: on records already at 0.96.0 too); one with neither is listed by job
      and step, left as it is (done is a date: track.py step <id> done <n> <date>);
      a hiring step with no kind: its kind from its name (trackerlib.step_kind_of); "other" (no word matched) is
      listed by job and step;
      a sent job recorded rejected whose reason says the role closed or was filled (trackerlib.CLOSED_WORDS): closed.
      A login's note changes nothing: its status alone is its state (0.97.0; seen 13 Dec 2026: "Signed in by a login
      link" set a signed-in login to needs-sign-in).
    Archived jobs are ended and stay as they are. Example: --records-2, then the same with --apply --session
    local_ab12.
"""
import collections
import contextlib
import copy
import datetime
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cli  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import loginlib  # noqa: E402
import newlayout as nl  # noqa: E402
import recordlib  # noqa: E402
import sessions  # noqa: E402
import trackerlib as tl  # noqa: E402

SCRIPT = "migrate_records.py"
MARKER = "migrate.pending.json"
STOP = "CENK_MIGRATE_STOP"
REPORT = "migrate-report"  # a dry run's report folder, in its copy
KINDS = (("TRACKER", "tracker"), ("PIPELINE", "pipeline"), ("LOGINS", "logins"), ("QUESTIONS", "questions"),
         ("SESSIONS", "sessions"), ("SEARCHES", "searches"), ("EMPLOYER_CHECKS", "employer-checks"))
KIND_KEY = {kind: key for key, kind in KINDS}
IN_PLACE = ("logins", "questions", "sessions", "searches", "employer-checks")  # step 5's files, in its order
VERSIONED = IN_PLACE[1:]
OLD = ("TRACKER", "PIPELINE", "details")  # what the new side lacks (step 8 renames them)
# The read commands the compare runs on both copies (each prints the same on both, by design 15). logins.py show is
# not among them: version 2 shows two rows of one site as one, by design (the report's logins line counts them).
COMMANDS = (("track.py", "list", "--count"), ("track.py", "list", "--open"), ("track.py", "queue"),
            ("records.py", "q", "waiting"), ("records.py", "q", "steps"), ("questions.py", "list"),
            ("sessions.py", "show"))
NOTHING = "nothing to migrate: the records are in the new layout"


def today():
    """The day of the run (YYYY-MM-DD)."""
    return datetime.date.today().isoformat()


def stamp():
    return datetime.datetime.now().strftime("%Y%m%dT%H%M%S")


def after(step):
    """The test hook: CENK_MIGRATE_STOP=<step> ends the run after that step, exit 1."""
    if os.environ.get(STOP) == str(step):
        print(f"migrate: stopped after step {step} ({STOP})")
        sys.stdout.flush()
        raise SystemExit(1)


def plugin_version():
    try:
        with open(os.path.join(HERE, "..", ".claude-plugin", "plugin.json"), encoding="utf-8-sig") as fh:
            return str(json.load(fh).get("version") or "")
    except (OSError, ValueError):
        return ""


# --- files --------------------------------------------------------------------------------------------------------
def read_bytes(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def sha(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else ""


def files_under(folder):
    """The files under a folder, relative, sorted ([] for none)."""
    out = []
    for base, dirs, names in os.walk(folder):
        dirs.sort()
        out += [os.path.relpath(os.path.join(base, n), folder).replace(os.sep, "/") for n in names]
    return sorted(out)


def tree_digest(folder):
    """One sha256 of every file's relative path and bytes under a folder; "" for a missing or empty one."""
    names = files_under(folder) if os.path.isdir(folder) else []
    if not names:
        return ""
    h = hashlib.sha256()
    for rel in names:
        h.update(rel.encode("utf-8") + b"\0" + sha(read_bytes(os.path.join(folder, rel))).encode("ascii") + b"\n")
    return h.hexdigest()


def digest_of(path):
    """A file's sha256, a folder's tree_digest, "" for neither."""
    return tree_digest(path) if os.path.isdir(path) else sha(read_bytes(path))


def free_name(path, day):
    """<path>.bak-<day>, else -2, -3, ...: the first name nothing holds."""
    base, n = f"{path}.bak-{day}", 1
    name = base
    while os.path.lexists(name):
        n += 1
        name = f"{base}-{n}"
    return name


def text_chars(path):
    raw = read_bytes(path)
    return len(raw.decode("utf-8-sig", "replace")) if raw is not None else 0  # a BOM is no character of the text


def write_json(path, data):
    """A JSON file written whole (recordlib.write_file): no lock of the records is held here, so no other writer's
    tmp file beside it is touched."""
    recordlib.write_file(path, nl.text(data))


def shown(env, path):
    return recordlib.shown(env, path)


# --- the record files and their copies ----------------------------------------------------------------------------
def sources(env):
    """[(key, absolute path, is a folder)] of the record files: the seven kinds' files (a kind whose key is required
    and unset is left out, TRACKER exits), details/ beside the tracker and the employers folder when they exist."""
    out = [("TRACKER", env.path("TRACKER"), False)]
    for key, kind in KINDS[1:]:
        try:
            out.append((key, recordlib.path(env, kind), False))
        except SystemExit:
            continue
    details = os.path.join(os.path.dirname(out[0][1]), tl.DETAILS)
    if os.path.isdir(details):
        out.append(("details", details, True))
    if env.get("EMPLOYER_CHECKS"):
        folder = el.employers_dir(env)
        if folder and os.path.isdir(folder):
            out.append(("EMPLOYERS_DIR", folder, True))
    return out


def placed(env, key, path):
    """A record file's place in a copy: its path relative to the main folder, or _outside/<key>/<name>."""
    try:
        rel = os.path.relpath(path, env.home)
    except ValueError:  # another drive
        rel = ".."
    if rel.startswith("..") or os.path.isabs(rel):
        rel = os.path.join("_outside", key.lower(), os.path.basename(path))
    return rel.replace(os.sep, "/")


def copy_records(env, dest, skip=()):
    """Byte copies of the record files into dest and dest/job-search.env naming them by relative paths (no
    JOB_SEARCH_HOME); a key of skip is named but its file not copied (the new side: the tracker stays the records
    folder's anchor). Returns the env file's path."""
    os.makedirs(dest, exist_ok=True)
    places, lines = {}, []
    for key, path, folder in sources(env):
        rel = placed(env, key, path)
        if key == "details":
            rel = "/".join([p for p in [os.path.dirname(places["TRACKER"]).replace(os.sep, "/")] if p] + [tl.DETAILS])
        places[key] = rel
        target = os.path.join(dest, *rel.split("/"))
        if key not in skip and os.path.exists(path):
            if folder:
                shutil.copytree(path, target)
            else:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(path, target)
        if key != "details":
            lines.append(f"{key}={rel}")
    env_file = os.path.join(dest, jsenv.ENV_NAME)
    recordlib.write_file(env_file, "# A copy of the record files for migrate_records.py; paths relative to this "
                                   "folder.\n" + "\n".join(lines) + "\n")
    return env_file


# --- step 5's contents ---------------------------------------------------------------------------------------------
def in_place(kind, data):
    """(the content step 5 writes, {count: n}) of one of its files' content: LOGINS at version 2 (a status banned
    first excluded); a question's status done answered; "version": 1 at the top of the four others. Content already
    so comes back as it is."""
    counts = collections.Counter()
    if not isinstance(data, dict):
        return data, counts
    if kind == "logins":
        if loginlib.version(None, data) == 2:
            return data, counts
        rows = data.get("logins")
        if isinstance(rows, list):
            fixed = []
            for row in rows:
                if isinstance(row, dict) and row.get("status") == "banned":
                    row = dict(row, status="excluded")
                    counts["banned"] += 1
                fixed.append(row)
            data = dict(data, logins=fixed)
        return loginlib.to_v2(data), counts
    new = data
    if kind == "questions" and isinstance(data.get("questions"), dict):
        questions = {}
        for qid, q in data["questions"].items():
            if isinstance(q, dict) and q.get("status") == "done":
                q = dict(q, status="answered")
                counts["done"] += 1
            questions[qid] = q
        new = dict(data, questions=questions)
    if "version" not in new:
        new = dict({"version": 1}, **new)
    return new, counts


def logins_fault(data):
    """The logins rows version 2 cannot hold (loginlib._checked_v1's rules), by row number, and an unknown version
    (["version"]); [] for none."""
    if not isinstance(data, dict):
        return ["file"]
    version = data.get("version", 1)
    if version not in (None, 1, 2) or isinstance(version, bool):
        return ["version"]
    if version == 2:
        return []
    rows = data.get("logins")
    if rows is None:
        return []
    if not isinstance(rows, list):
        return ["logins"]
    bad = []
    for n, row in enumerate(rows, 1):
        good = isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"].strip() \
            and "site" not in row and "listed" not in row \
            and all(isinstance(row[k], list) and all(isinstance(a, str) for a in row[k])
                    for k in ("aliases", "jobs") if k in row)
        if not good:
            bad.append(f"row {n}")
    return bad


# --- the build: a copy, the conversion, the first sweep and the compare -------------------------------------------
class Build:
    """What one build found: counts for the report's lines, its blockers, the report files' rows."""

    def __init__(self):
        self.counts = {}  # what the report's lines count
        self.blockers = []
        self.ids = []  # (id, what, key)
        self.keys = []  # (part, key, place, count)
        self.new_records = ""

    def block(self, n, text):
        if n:
            self.blockers.append(f"blocker: {n} {text}")


def parse_files(env):
    """{key: parsed content} of the record files there (details/: {relative path: content}); and the names of those
    that are no JSON (a details file by its folder and number: a company's file name is the company's)."""
    parsed, bad = {}, []
    for key, path, folder in sources(env):
        if key == "EMPLOYERS_DIR":
            continue  # not read by the migration
        if folder:
            found = {}
            for n, rel in enumerate(files_under(path), 1):
                if not rel.endswith(".json"):
                    continue
                try:
                    found[rel] = recordlib._parse(read_bytes(os.path.join(path, rel)))
                except ValueError:
                    bad.append(f"details/{rel}" if rel.startswith("jobs/") else f"details file {n}")
            parsed[key] = found
            continue
        raw = read_bytes(path)
        if raw is None:
            continue
        try:  # a record file of no object (a list, null) is as bad: the build's load refuses it (0.83.0)
            parsed[key] = recordlib.parse_object(raw)
        except ValueError:
            bad.append(shown(env, path))
    return parsed, bad


def precheck(b, parsed):
    """The blockers a build finds before convert: ids, rows, companies, PIPELINE entries, keys, logins."""
    tracker = parsed.get("TRACKER")
    if not isinstance(tracker, dict) or not (isinstance(tracker.get("companies"), list)
                                             or isinstance(tracker.get("jobs"), list)):
        b.block(1, "tracker that holds neither companies nor jobs as a list: put it right from its last good copy")
        return False
    shape = tl.is_company_shape(tracker)
    companies = tracker["companies"] if shape else []
    if any(not isinstance(c, dict) or not isinstance(c.get("jobs", []), list) for c in companies) or \
            any(not isinstance(j, dict) for c in companies if isinstance(c, dict) for j in c.get("jobs", []) or []) \
            or (not shape and any(not isinstance(j, dict) for j in tracker["jobs"])):
        b.block(1, "tracker with a company or a job that is no object: put it right from its last good copy")
        return False
    names = collections.Counter(c.get("name", "") for c in companies)
    twice_names = [n for n, k in names.items() if k > 1]
    for i, c in enumerate(companies, 1):
        if c.get("name", "") in twice_names:
            b.ids.append((f"company {i}", "two companies of one name", "name"))
    b.block(len(twice_names), "company name(s) on two companies: give one of each another name in the tracker")
    pipeline = parsed.get("PIPELINE") if isinstance(parsed.get("PIPELINE"), dict) else {}
    if "PIPELINE" in parsed and not isinstance(parsed["PIPELINE"], dict):
        b.block(1, "PIPELINE that is no object: put it right from its last good copy")
        return False
    rows = tl.companies(tracker)
    ids, no_id = [], 0
    for n, (_, row) in enumerate(rows, 1):
        job_id = row.get("id")
        if not isinstance(job_id, str) or not job_id:
            no_id += 1
            b.ids.append((f"row {n}", "no id", "id"))
            continue
        ids.append(job_id)
    b.block(no_id, "job(s) with no id (rows: ids.tsv): give each an id in the tracker")
    lower = collections.Counter(i.lower() for i in ids)
    twice = sorted({i for i in ids if lower[i.lower()] > 1})
    b.ids += [(i, "on two rows (ignoring case)", "id") for i in twice]
    b.block(len(twice), "job id(s) on two rows, ignoring case (ids.tsv): give one row of each another id in the "
                        "tracker")
    unsafe = sorted({i for i in ids if nl.id_fault(i)})
    b.ids += [(json.dumps(i, ensure_ascii=True), "no file name", "id") for i in unsafe]
    b.block(len(unsafe), "job id(s) that are no file name for prep/<id>.json (ids.tsv; letters, digits, '.', '_', "
                         "'-', first a letter or digit, no Windows device name): give each job another id")
    orphans = {k.lower(): k for k in pipeline if not k.startswith("_") and k not in set(ids)}
    clash = sorted({i for i in ids if i.lower() in orphans})
    b.ids += [(i, "equals a PIPELINE entry of no job ignoring case", "id") for i in clash]
    b.block(len(clash), "job id(s) equal to a PIPELINE entry of no job ignoring case (ids.tsv): give one of each "
                        "another id")
    bad_entries = []
    for key, entry in pipeline.items():
        if key.startswith("_"):
            continue
        if isinstance(entry, dict) and any(k not in nl.ENTRY_KEYS for k in entry):
            continue  # a key with no rule: keys.tsv
        try:
            nl.process_of(entry, key)
        except nl.Refused:
            bad_entries.append(key)
    b.ids += [(k, "PIPELINE entry convert cannot place", "stage, steps or same_as") for k in bad_entries]
    b.block(len(bad_entries), "PIPELINE entr(ies) convert cannot place (ids.tsv: an empty or unknown stage, steps "
                              "that are no list of steps, a same_as that is no id): put each right in PIPELINE")
    return True


def full_rows(b, st_old):
    """{id: the job's full form} of every job (a {jobs} row as the twin's form holds it); a job whose detail file
    cannot be read is a blocker."""
    out, broken = {}, []
    flat = not st_old.company_shape
    for _, row in st_old.pairs("all"):
        try:
            job = st_old.full(row)
        except (SystemExit, OSError, ValueError, TypeError, AttributeError, KeyError):
            broken.append(row.get("id"))
            continue
        out[row.get("id")] = renamed(job, flat)
        if "prep" in job and not isinstance(job["prep"], dict):
            b.ids.append((row.get("id"), "prep is no object", "prep"))
    b.ids += [(i, "detail file cannot be read", "details") for i in broken]
    b.block(len(broken), "job(s) whose detail file is missing or no JSON (ids.tsv): put each right from its last good "
                         "copy")
    nonobj = sum(1 for i, w, _ in b.ids if w == "prep is no object")
    b.block(nonobj, "job(s) whose prep is no object (ids.tsv): put each right in the tracker")
    return out


def renamed(job, flat):
    """A job of the old layout as the new form holds it: for a {jobs} row its company is the employer and its note
    the outcome, in its history rows too (newlayout.swapped)."""
    job = {k: v for k, v in job.items() if k != tl.DETAILS and not (flat and k == "company")}
    if flat:
        job = nl.swapped(job, both=True)
        if isinstance(job.get("history"), list):
            job["history"] = [nl.swapped(h, both=True) for h in job["history"]]
    return job


def stayed(data, day, kept):
    """{why: n} of the ended jobs a sweep left live (0.78.0's rules): a to-do, a hiring step to come, a part in a
    same_as pair, a prep file not in this plugin's byte form (kept), an outcome with no date."""
    rows = data.get("jobs") or {}
    pipeline = nl.form_pipeline(data)
    cutoff = (datetime.date.fromisoformat(day) - datetime.timedelta(days=nl.KEEP_DAYS)).isoformat()
    pairs = nl.paired(data)
    out = collections.Counter()
    for job_id, stored in rows.items():
        form_row = nl.to_form(job_id, stored).row
        kind, _ = nl.end_of(stored, form_row, pipeline)
        status = stored.get("status") or ""
        said = tl.ended(form_row, pipeline)[1]
        when = said if tl.ISO_DATE.fullmatch(str(said or "")) else max(nl._dates(stored), default="")
        ended = (kind and tl.is_ended(status)) or (kind in tl.ENDED_STAGE and status == "submitted"
                                                    and (not when or when < cutoff))
        if not ended:
            continue
        entry = tl.pipeline_entry(pipeline, job_id)
        coming = entry.get("stage") not in tl.ENDED_STAGE and any(
            isinstance(s, dict) and not tl.step_closed(s) for s in entry.get("steps") or [])
        why = "to-do" if stored.get("todo") else "step to come" if coming else "same_as pair" if job_id in pairs \
            else "prep file form" if job_id in kept else "outcome with no date" if not when else "other"
        out[why] += 1
    return out


def plain_copy(env, old_env, work):
    """The old side of the commands' compare: the old copy itself, or, for a split tracker, a copy whose tracker is
    the unsplit one (trackerlib.expand, its details keys dropped): a new-layout row holds the prepared grade and
    variant, as an unsplit tracker's row gives them (design 15, 4.1), where a split row gives none. Its env file."""
    tracker_path = old_env.path("TRACKER")
    tracker = recordlib.load_or_exit(old_env, "tracker")[0]
    if not any(isinstance(c, dict) and c.get(tl.DETAILS) for c in tracker.get("companies") or []) and \
            not any(isinstance(j, dict) and j.get(tl.DETAILS) for _, j in tl.companies(tracker)):
        return old_env.file
    env_file = copy_records(env, os.path.join(work, "plain"), skip=("details",))
    plain = tl.expand(copy.deepcopy(tracker), tracker_path)
    for company in plain.get("companies") or []:
        company.pop(tl.DETAILS, None)
    for _, job in tl.companies(plain):
        job.pop(tl.DETAILS, None)
    write_json(jsenv.Env(env_file).path("TRACKER"), plain)
    return env_file


def run_commands(old_env_file, new_env_file):
    """(the labels of COMMANDS whose exit, stdout or stderr differ on the two copies; those that fail on the old
    copy alone: an exit that is not 0 there, and 0 on the new one; those that fail the same way on both: not
    compared); each folder's path as <home>. 0.123.0: at most AT_ONCE commands at a time (each on both copies, so
    twice as many processes), in COMMANDS' order: all 7 at once started 14 processes, and a test pool that ran this
    script side by side multiplied them (seen 22 Dec 2026: 232 Python processes on 4 cores)."""
    differ, old_only, both = [], [], []
    for at in range(0, len(COMMANDS), AT_ONCE):
        compare_batch(COMMANDS[at:at + AT_ONCE], old_env_file, new_env_file, differ, old_only, both)
    return differ, old_only, both


AT_ONCE = 2  # commands run_commands runs at a time (0.123.0)


def compare_batch(commands, old_env_file, new_env_file, differ, old_only, both):
    """run_commands' work for a few commands, started together; the lists get their labels."""
    procs = []
    for argv in commands:
        pair = []
        for env_file in (old_env_file, new_env_file):
            child = dict(os.environ, JOB_SEARCH_ENV=env_file)
            child.pop(STOP, None)
            pair.append(subprocess.Popen(cli.child(os.path.join(HERE, argv[0]), *argv[1:], "--env", env_file),
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=child,
                                         cwd=os.path.dirname(env_file)))
        procs.append((argv, pair))
    for argv, pair in procs:
        seen = []
        for p, env_file in zip(pair, (old_env_file, new_env_file)):
            out, err = p.communicate()
            home = os.path.dirname(env_file)
            texts = []
            for raw in (out, err):
                text = raw.decode("utf-8", "replace")
                for form in (home, home.replace("/", "\\"), home.replace("\\", "/")):
                    text = text.replace(form, "<home>")
                texts.append(text.replace("\\", "/").replace("\r\n", "\n"))
            seen.append((p.returncode, *texts))
        if seen[0] == seen[1]:
            if seen[0][0]:  # the same failure on both copies: not compared
                both.append(" ".join(argv))
        else:
            (old_only if seen[0][0] and not seen[1][0] else differ).append(" ".join(argv))


def build(env, work, day, taken=()):
    """The conversion and the compare on copies in work (an empty folder): work/old (the record files as they are),
    work/new (the new layout as --apply leaves it: the tracker, PIPELINE and details/ left out), work/migrate-report.
    taken: the names the new layout needs (prep, archive) that the real records folder holds already. Returns a
    Build; b.new_records is the new copy's records folder."""
    b = Build()
    b.ids += [(name, "taken beside the tracker", "name") for name in taken]
    b.block(len(taken), "name(s) the new layout needs are taken beside the tracker (prep, archive): rename yours")
    tracker_path = env.path("TRACKER")
    if os.path.normcase(os.path.abspath(jobstore.jobs_path(env))) == os.path.normcase(os.path.abspath(tracker_path)):
        b.block(1, "tracker named jobs.json: set JOBS in job-search.env to another name beside it, or rename the "
                   "tracker")
        return b
    old_file = copy_records(env, os.path.join(work, "old"))
    new_file = copy_records(env, os.path.join(work, "new"), skip=OLD)
    old_env, new_env = jsenv.Env(old_file), jsenv.Env(new_file)
    b.new_records = jobstore.records_dir(new_env)
    parsed, bad = parse_files(old_env)
    b.ids += [(name, "no JSON", "file") for name in bad]
    b.block(len(bad), f"file(s) that are no JSON object ({', '.join(bad[:3])}{' ...' if len(bad) > 3 else ''}; "
                      "ids.tsv lists each): put each right from its last good copy")
    if bad and ("TRACKER" not in parsed or any(n == shown(old_env, old_env.path("TRACKER")) for n in bad)):
        return b
    if "TRACKER" not in parsed:
        b.block(1, "tracker file missing: nothing to migrate from")
        return b
    if not precheck(b, parsed):
        return b
    st_old = jobstore.open(old_env, layout="old", read="record")
    jobs_old = full_rows(b, st_old)
    # A file that is no JSON (PIPELINE too, 0.81.0), or a detail file that is missing, is named by its own blockers
    # (above, full_rows): the keys are then not listed (key_report reads every record file); a fault of key_report no
    # file explains is its own blocker.
    if not bad and not any(what == "detail file cannot be read" for _, what, _ in b.ids):
        try:
            b.keys = nl.key_report(st_old)
        except (SystemExit, OSError, ValueError, TypeError, AttributeError, KeyError) as problem:
            b.keys = []
            b.block(1, f"fault while the keys were listed ({type(problem).__name__} at {frames(problem)}): send the "
                       "plugin's developer this line")
    none = [k for k in b.keys if k[2] == "none"]
    b.block(len(none), "key(s) with no rule (keys.tsv, place none): move each into a job's row, or remove it")
    logins_bad = logins_fault(parsed.get("LOGINS", {}))
    b.ids += [(r, "logins row version 2 cannot hold", "id, site, listed, aliases or jobs") for r in logins_bad]
    b.block(len(logins_bad), "logins row(s) version 2 cannot hold, or an unknown version (ids.tsv: row numbers): put "
                             "each right in LOGINS")
    if b.blockers:
        return b
    # The counts of the old files.
    b.counts["read"] = len(jobs_old)
    status_old = collections.Counter(j.get("status", "") for j in jobs_old.values())
    history = [h for j in jobs_old.values() for h in (j.get("history") or []) if isinstance(h, dict) and "prep" in h]
    b.counts["history prep"] = (len(history), sum(len(json.dumps(h["prep"], ensure_ascii=False)) for h in history))
    pipeline = {k: v for k, v in (st_old.pipeline("all") or {}).items()}
    entries = {k: v for k, v in pipeline.items() if not k.startswith("_") and isinstance(v, dict)}
    steps = [s for v in entries.values() for s in (v.get("steps") or []) if isinstance(s, dict)]
    b.counts["pipeline"] = {
        "entries": len(entries), "steps": len(steps),
        "done in how": sum(1 for s in steps if tl.done_in_how(s)),
        "approved with no step": sum(1 for v in entries.values()
                                     if v.get("stage") == "approved" and not v.get("steps")),
        "steps with no stage": sum(1 for v in entries.values() if v.get("steps") and "stage" not in v),
        "of no job": sum(1 for k in entries if k not in jobs_old),
        "not carried": sum(1 for k in pipeline if k.startswith("_"))}
    tracker_raw = sum(text_chars(p) for key, p, folder in sources(old_env) if key in ("TRACKER", "PIPELINE"))
    details = os.path.join(os.path.dirname(old_env.path("TRACKER")), tl.DETAILS)
    tracker_raw += sum(text_chars(os.path.join(details, r)) for r in files_under(details)) \
        if os.path.isdir(details) else 0
    # The conversion, with the added codes, then the first sweep.
    try:
        report = nl.convert(st_old, b.new_records, codes=tl.cv_variants(env))
    except nl.Refused as problem:
        b.block(1, f"refusal of convert that no check above names (at {frames(problem)}): send the plugin's developer "
                   "this line; its text is not printed, it may hold a value")
        return b
    b.counts["codes"], added = report.get("codes") or {}, report.get("added") or {}
    st_sweep = jobstore.open(new_env, write=SCRIPT)
    swept = st_sweep.archive(day)
    data = recordlib.load(new_env, "jobs")[0]
    b.counts["stayed"] = stayed(data, day, swept.get("kept") or {})
    # Step 5's files in the new copy.
    versions, step5 = collections.Counter(), collections.Counter()
    for kind in IN_PLACE:
        if KIND_KEY[kind] not in parsed:
            versions[f"{kind} missing"] += 1
            continue
        held, base = recordlib.load(new_env, kind)
        new, counts = in_place(kind, held)
        step5.update(counts)
        if new == held:
            versions[f"{kind} as it is"] += 1
            continue
        problems = recordlib.diff(kind, held, new)[0]
        if problems:
            b.ids.append((kind, "its schema refuses the step 5 content", f"{len(problems)} fault(s)"))
            b.block(1, f"{kind} file its schema refuses at its new version ({len(problems)} fault(s); records.py check "
                       "names them): put them right first")
            continue
        recordlib.save(new_env, kind, new, base, SCRIPT)
        versions[f"{kind} written"] += 1
    b.counts["versions"], b.counts["step5"] = versions, step5
    # The compare: every job's full form, the PIPELINE form, the status counts, the ids, the commands.
    st_new = jobstore.open(new_env)
    rows_new = {r.get("id"): r for _, r in st_new.pairs("all")}
    differ = []
    for job_id, job in jobs_old.items():
        row = rows_new.get(job_id)
        if row is None:
            differ.append((job_id, "missing"))
            continue
        other = {k: v for k, v in st_new.full(row).items() if k != tl.DETAILS and k not in added.get(job_id, ())}
        differ += [(job_id, k) for k in sorted(set(job) | set(other)) if job.get(k) != other.get(k)]
    differ += [(job_id, "new") for job_id in rows_new if job_id not in jobs_old]
    pipe_old = {k: v for k, v in pipeline.items() if not k.startswith("_")}
    pipe_new = st_new.pipeline("all")
    b.counts["pipeline"]["after"] = len(pipe_new)
    differ += [(k, "pipeline") for k in sorted(set(pipe_old) | set(pipe_new)) if pipe_old.get(k) != pipe_new.get(k)]
    status_new = collections.Counter(r.get("status", "") for r in st_new.jobs("all"))
    live = list(data.get("jobs") or {})
    lines = [ln for m in nl.months(b.new_records) for ln in nl.read_month(b.new_records, m)]
    every = live + [ln["id"] for ln in lines]
    b.counts["jobs"] = {"live": len(live), "archived": len(lines),
                   "once": len(every) == len(set(every)) and set(every) == set(jobs_old)}
    b.counts["status"] = (status_old, status_new)
    if status_old != status_new:
        differ.append(("(all)", "status counts"))
    b.counts["views"] = (len(jobs_old), len(jobs_old) - len({i for i, _ in differ if i in jobs_old}))
    b.ids += [(i, "view differs", k) for i, k in differ]
    commands, old_only, both = run_commands(plain_copy(env, old_env, work), new_file)
    b.counts["commands"] = (len(COMMANDS), len(COMMANDS) - len(commands) - len(old_only) - len(both), len(old_only),
                       len(both))
    b.ids += [(c, "command prints otherwise", "output") for c in commands]
    b.ids += [(c, "command fails on the old layout alone", "exit") for c in old_only]
    b.ids += [(c, "command fails on both layouts (not compared)", "exit") for c in both]
    b.block(len({i for i, _ in differ}), "job(s) or parts whose view differs between the layouts (ids.tsv: the id and "
                                         "the key): nothing to put right in the records; send ids.tsv to the plugin's "
                                         "developer")
    b.block(len(commands), "command(s) that print otherwise on the new layout (ids.tsv): send ids.tsv to the "
                           "plugin's developer")
    if not b.counts["jobs"]["once"]:
        b.block(1, "copy where an id is not there once (live or archived): send ids.tsv to the plugin's developer")
    # The rest of the report.
    b.counts["prep"] = len(nl.prep_files(b.new_records))
    b.counts["months"] = collections.Counter(nl.month_of_file(nl.month_rel(m)) for m in nl.months(b.new_records)
                                        for _ in nl.read_month(b.new_records, m))
    named = {r.get("employer", "") for r in every_row(data, lines)}
    employers = data.get("employers") or {}
    b.counts["employers"] = (len(employers), sum(1 for name in employers if name not in named))
    b.counts["logins"] = logins_counts(parsed.get("LOGINS"), new_env, st_new)
    b.counts["other files"] = other_files(env)
    jobs_path = os.path.join(b.new_records, "jobs.json")
    part = len(nl.text(data)) - len(nl.text({k: v for k, v in data.items() if k != "employers"})) \
        if "employers" in data else 0
    b.counts["sizes"] = (tracker_raw, text_chars(jobs_path), part,
                    sum(text_chars(nl.prep_path(b.new_records, i)) for i in nl.prep_files(b.new_records)),
                    sum(text_chars(os.path.join(nl.archive_dir(b.new_records), r))
                        for r in files_under(nl.archive_dir(b.new_records))))
    return b


def other_files(env):
    """How many files and folders beside the tracker are none of the records this script reads or writes (design 15,
    section 5, question 3: none is moved or read; names never printed). A prep or archive of the person's own is
    counted here too (and is a blocker); one a cut migration left (its marker there) is not, nor a record's empty
    <file>.lock (0.81.0: recordlib's, beside each record it writes)."""
    records = new_records(env)
    mine = {os.path.normcase(os.path.abspath(p)) for _, p, _ in sources(env)}
    ours = ("jobs.json", "changes.jsonl", MARKER, tl.DETAILS)
    if os.path.lexists(os.path.join(records, MARKER)):
        ours += (nl.PREP_DIR, nl.ARCHIVE_DIR)
    try:
        names = os.listdir(records)
    except OSError:
        return 0
    return sum(1 for name in names if os.path.normcase(os.path.abspath(os.path.join(records, name))) not in mine
               and name not in ours and not name.startswith("migrate") and ".bak-" not in name
               and ".stale-" not in name and not name.endswith(".lock"))


def every_row(data, lines):
    return list((data.get("jobs") or {}).values()) + [ln["row"] for ln in lines]


def logins_counts(held, new_env, st_new):
    """(rows before, rows after, ids changed, shown by another name, banned to excluded, refs in live jobs, found)."""
    if not isinstance(held, dict) or not isinstance(held.get("logins"), list):
        return None
    content, counts = in_place("logins", held)
    before = [r for r in held["logins"] if isinstance(r, dict)]
    after_rows = content.get("logins") or []
    view = loginlib.rows_of(None, content, jobs=lambda: st_new.jobs("live"))
    stored = {r.get("id") for r in after_rows}
    changed = sum(1 for r in before if r.get("id") not in stored) if loginlib.version(None, held) != 2 else 0
    other_name = sum(1 for r in before if (loginlib.find(view, r.get("id")) or {}).get("id") != r.get("id")) \
        if loginlib.version(None, held) != 2 else 0
    refs = []
    for row in st_new.jobs("live"):
        refs += [x for x in [(row.get("waits_on") or {}).get("login") if isinstance(row.get("waits_on"), dict)
                             else None, row.get("login")] if x]
        refs += [t.get("login") for t in row.get("todo") or [] if isinstance(t, dict) and t.get("login")]
    found = sum(1 for ref in refs if loginlib.find(view, ref) is not None)
    return len(before), len(after_rows), changed, other_name, counts["banned"], len(refs), found


def known_statuses(counts):
    """The counts of the statuses of trackerlib's own list; every other one (free text: a value) summed as
    (other)."""
    out = collections.Counter()
    for status, n in counts.items():
        out[status if status in tl.STATUSES else "(other)"] += n
    return out


def report_lines(b):
    """The report's lines: counts only."""
    c, out = b.counts, []
    if "jobs" in c:
        j = c["jobs"]
        out.append(f"jobs: {c['read']} read; live {j['live']}, archived {j['archived']}; every id once: "
                   + ("yes" if j["once"] else "no"))
        old, new = (known_statuses(x) for x in c["status"])  # a status outside the plugin's list is a value
        pairs = ", ".join(f"{s} {old[s]} -> {new[s]}" for s in sorted(set(old) | set(new)))
        out.append(f"status before -> after: {pairs}" + (" (all equal)" if old == new else " (NOT EQUAL)"))
    if b.keys:
        job = [k for k in b.keys if k[0] == "job"]
        out.append(f"keys: {len(job)} job keys; {sum(1 for k in job if k[2] == 'row')} to the row, "
                   f"{sum(1 for k in job if k[2] in ('prep', 'job'))} to the prep file; "
                   f"{sum(1 for k in b.keys if k[2] == 'none')} with no rule (names: keys.tsv)")
    if "jobs" not in c:
        return out
    codes = c["codes"]
    out.append(f"codes: reason {codes.get('reason', 0)} given ({codes.get('reason other', 0)} other), "
               f"{codes.get('reason left', 0)} left to their words; platform_key {codes.get('platform_key', 0)} "
               f"({codes.get('platform_key other', 0)} other); mode_key {codes.get('mode_key', 0)} "
               f"({codes.get('mode_key unknown', 0)} unknown); cv_variant {codes.get('cv_variant', 0)} "
               f"({codes.get('cv_variant other', 0)} other)")
    months = ", ".join(f"{m} {n}" for m, n in sorted(c["months"].items())) or "none"
    out.append(f"prep files: {c['prep']}; archive lines: {months}")
    s = c["stayed"]
    out.append("stayed live (0.78.0's rules): " + ", ".join(
        f"{w} {s[w]}" for w in ("to-do", "step to come", "same_as pair", "prep file form", "outcome with no date",
                                "other")))
    p = c["pipeline"]
    out.append(f"pipeline: {p['entries']} entries -> {p['after']}; steps {p['steps']}; done by a word in how "
               f"{p['done in how']} (left in how: --records-2 moves it); approved with no step "
               f"{p['approved with no step']}; steps with no stage {p['steps with no stage']}; entries of no job "
               f"{p['of no job']} (kept as processes); not carried {p['not carried']} (in the .bak only)")
    out.append(f"employers: {c['employers'][0]} companies, {c['employers'][1]} with no job")
    lg = c["logins"]
    out.append("logins: none" if lg is None else
               f"logins: {lg[0]} rows -> {lg[1]}; ids changed {lg[2]}; shown by another name: {lg[3]}; banned -> "
               f"excluded {lg[4]}; refs in live jobs: {lg[5]}, found {lg[6]}")
    v = c["versions"]
    out.append("versions: " + ", ".join(
        f"{k} " + ("1 written" if v[f"{k} written"] else "as it is" if v[f"{k} as it is"] else "missing")
        for k in VERSIONED) + "; logins " + ("version 2 written" if v["logins written"] else
                                              "as it is" if v["logins as it is"] else "missing")
               + f"; questions done -> answered {c['step5']['done']}")
    out.append(f"history rows that hold a prep: {c['history prep'][0]} ({c['history prep'][1]} characters)")
    out.append(f"views: {c['views'][0]} jobs compared, {c['views'][1]} equal; commands: {c['commands'][0]} run on "
               f"both, {c['commands'][1]} equal"
               + (f", {c['commands'][3]} failing on both (not compared)" if c["commands"][3] else "")
               + (f", {c['commands'][2]} failing on the old layout alone" if c["commands"][2] else "")
               + (" (ids.tsv)" if c["commands"][2] or c["commands"][3] else ""))
    t = c["sizes"]
    out.append(f"sizes: tracker, details and PIPELINE {t[0]} characters -> jobs.json {t[1]} (employers part {t[2]}), "
               f"prep {t[3]}, archive {t[4]}")
    out.append(f"left as they are (design 15, section 5): {c['other files']} other files and folders beside the "
               "tracker, the application folders, the .bak files (until you say to remove them)")
    return out


def write_report(b, folder):
    """keys.tsv and ids.tsv into folder (names and ids only)."""
    keys = ["part\tkey\tplace\tcount"] + ["\t".join([nl._cell(p), nl._cell(k), pl, str(n)]) for p, k, pl, n in b.keys]
    ids = ["id\twhat\tkey"] + ["\t".join(nl._cell(x) for x in row) for row in b.ids]
    # sweep=False: no lock is held here, so no other writer's tmp file is touched (newlayout.write_raw).
    nl.write_raw(os.path.join(folder, "keys.tsv"), ("\n".join(keys) + "\n").encode("utf-8"), sweep=False)
    nl.write_raw(os.path.join(folder, "ids.tsv"), ("\n".join(ids) + "\n").encode("utf-8"), sweep=False)


def print_report(b, head):
    print(head)
    for line in report_lines(b):
        print(line)
    print(f"blockers: {len(b.blockers)}")
    for line in b.blockers:
        print(line)


def safe_build(env, work, day, taken=()):
    """build, with a fault of its own as a blocker line naming the fault's type and frames only (its text may hold a
    value)."""
    try:
        return build(env, work, day, taken)
    except SystemExit as problem:
        b = Build()
        b.block(1, f"stop inside the build (exit {problem.code if isinstance(problem.code, int) else 1}, at "
                   f"{frames(problem)}): run the dry run with --keep and read the copy, or send the plugin's developer "
                   "this line")
        return b
    except Exception as problem:  # noqa: BLE001 (its text may hold a value: the type alone)
        b = Build()
        b.block(1, f"fault inside the build ({type(problem).__name__} at {frames(problem)}): send the plugin's "
                   "developer this line")
        return b


def frames(problem):
    """Where a fault was raised, as <script name>:<line> of each frame (traceback.extract_tb): no message text, no
    value. Example: "migrate_records.py:612, newlayout.py:688"."""
    return ", ".join(f"{os.path.basename(f.filename)}:{f.lineno}" for f in traceback.extract_tb(problem.__traceback__))


# --- the dry run --------------------------------------------------------------------------------------------------
def inside(path, folder):
    path, folder = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(folder))
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def dry_run(env, to, keep):
    records = new_records(env)
    if jobstore.layout_of(env) == "new":
        print(NOTHING)
        return 0
    if to:
        to = os.path.abspath(to)
        if inside(to, env.home) or inside(to, records) or inside(to, jobstore.records_dir(env)):
            sys.exit(f"migrate: --to {to} is the main folder or inside it: name an empty folder elsewhere")
        if os.path.exists(to) and (not os.path.isdir(to) or os.listdir(to)):
            sys.exit(f"migrate: --to {to} is not an empty folder: name an empty or a new one")
        created = not os.path.exists(to)
        os.makedirs(to, exist_ok=True)
    else:
        to, created = tempfile.mkdtemp(prefix="mig-"), True
    try:
        b = safe_build(env, to, today(), taken_names(records))
        try:
            write_report(b, os.path.join(to, REPORT))
        except OSError as problem:
            print(f"migrate: the report files could not be written ({type(problem).__name__}): the lines below hold "
                  "the counts")
        print_report(b, f"migrate: dry run on a copy (records only): {to.replace(os.sep, '/')}")
        if keep:
            print(f"migrate: the copy is kept (--keep): {to.replace(os.sep, '/')}")
        return 1 if b.blockers else 0
    finally:
        if not keep:  # the copy holds the person's records: deleted, also when the run failed
            if created:
                remove_copy(to)
            else:
                try:
                    names = os.listdir(to)
                except OSError:  # the folder went meanwhile: nothing of the copy is left to remove
                    names = []
                for name in names:
                    remove_copy(os.path.join(to, name))


def remove_copy(path):
    """A copy of the records removed (a folder or a file); one line naming it when it is still there."""
    try:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.lexists(path):
            os.remove(path)
    except OSError:
        pass
    if os.path.lexists(path):
        print(f"migrate: {path.replace(os.sep, '/')} holds a copy of the records: remove it")


def new_records(env):
    """The new layout's records folder: the folder of jobs.json (JOBS when set, else beside the tracker), as
    jobstore.NewStore reads it; prep/ and archive/ go there."""
    return os.path.dirname(jobstore.jobs_path(env))


def taken_names(records):
    """The names the new layout needs (prep, archive) that the records folder holds already while no migration is
    under way (no migrate.pending.json): a blocker. With the marker there, step 7 moves a stale one aside."""
    if os.path.lexists(os.path.join(records, MARKER)):
        return []
    return [name for name in (nl.PREP_DIR, nl.ARCHIVE_DIR) if os.path.lexists(os.path.join(records, name))]


# --- --apply ------------------------------------------------------------------------------------------------------
def fingerprints(env):
    """The fingerprints step 6 and step 8 compare: the tracker's and PIPELINE's bytes, details/'s tree."""
    tracker = env.path("TRACKER")
    pipeline = recordlib.path(env, "pipeline") if env.get("PIPELINE") else ""
    return {"tracker": sha(read_bytes(tracker)), "pipeline": sha(read_bytes(pipeline)) if pipeline else "",
            "details": tree_digest(os.path.join(os.path.dirname(tracker), tl.DETAILS))}


def old_paths(env):
    tracker = env.path("TRACKER")
    return {"tracker": tracker, "pipeline": recordlib.path(env, "pipeline") if env.get("PIPELINE") else "",
            "details": os.path.join(os.path.dirname(tracker), tl.DETAILS)}


def mirror(src, dst, aside):
    """dst made to hold exactly src's files: each written (a temporary file, then a replace) only when its bytes
    differ; a file dst holds that src lacks moved into aside (same relative path). src missing: every dst file
    aside."""
    have = files_under(src) if os.path.isdir(src) else []
    for rel in have:
        raw = read_bytes(os.path.join(src, rel))
        target = os.path.join(dst, *rel.split("/"))
        if read_bytes(target) != raw:
            nl.write_raw(target, raw, sweep=False)
            if read_bytes(target) != raw:
                sys.exit(f"migrate: {target} read back differs from what was written: nothing more written")
    for rel in files_under(dst) if os.path.isdir(dst) else []:
        if rel not in have:
            target = os.path.join(aside, *rel.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.rename(os.path.join(dst, *rel.split("/")), target)


def place_build(b, dest):
    """Step 2's files into dest (migrate-<date>/): jobs.json, prep/, archive/ and report/; returns the build's
    digests."""
    aside = os.path.join(dest, f"stale-{stamp()}")
    write_report(b, os.path.join(dest, "report"))
    for name in ("prep", "archive"):
        mirror(os.path.join(b.new_records, name), os.path.join(dest, name), os.path.join(aside, name))
    raw = read_bytes(os.path.join(b.new_records, "jobs.json"))
    target = os.path.join(dest, "jobs.json")
    if read_bytes(target) != raw:
        nl.write_raw(target, raw, sweep=False)
    if read_bytes(target) != raw:
        sys.exit(f"migrate: {target} read back differs from what was written: nothing more written")
    return {name: digest_of(os.path.join(dest, name)) for name in ("jobs.json", "prep", "archive")}


def save_marker(path, marker):
    write_json(path, marker)


def ensure_bak(env, path, raw, day, marker, marker_path):
    """The .bak of a file's bytes raw: one already holding them, else a new one (the first free name), read back and
    compared before the file is touched; noted in the marker."""
    base = f"{path}.bak-{day}"
    name, n = base, 1
    while os.path.lexists(name):
        if read_bytes(name) == raw:
            return name
        n += 1
        name = f"{base}-{n}"
    tmp = name + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(raw)
    if os.path.lexists(name):  # appeared meanwhile: never written over; its tmp (this run's own copy) goes
        os.remove(tmp)
        sys.exit(f"migrate: {shown(env, name)} appeared while it was written: run the same command again")
    os.rename(tmp, name)  # Windows: a rename never replaces a file (POSIX: see the module doc)
    if read_bytes(name) != raw:
        sys.exit(f"migrate: {shown(env, name)} read back differs from {shown(env, path)}: nothing more written")
    marker.setdefault("baks", [])
    if shown(env, name) not in marker["baks"]:
        marker["baks"].append(shown(env, name))
        save_marker(marker_path, marker)
    return name


def step5_files(env):
    """[(kind, path, raw bytes, content, its step 5 content)] of the files step 5 changes."""
    out = []
    for kind in IN_PLACE:
        try:
            path = recordlib.path(env, kind)
        except SystemExit:
            continue
        raw = recordlib.read_raw(path)  # a read during another session's replace waits for it (Drive)
        if raw is None:
            continue
        try:
            data = recordlib._parse(raw)
        except ValueError:
            sys.exit(f"migrate: {shown(env, path)} is no JSON now (it was at step 2): put it right, then run again")
        if kind == "logins" and logins_fault(data):  # to_v2's own line would name a row by its id
            sys.exit(f"migrate: {shown(env, path)} holds a row version 2 cannot hold now: run the dry run, put it "
                     "right, then run again")
        new, _ = in_place(kind, data)
        if new != data:
            out.append((kind, path, raw, data, new))
    return out


STEP = {"now": "1"}  # the step under way, for the one line of a rename or a write that fails


def step(n):
    STEP["now"] = str(n)


def take_lock(env, sid):
    """The coordinator's lock taken or refreshed (sessions.lock); another coordinator's fresh lock: its one line,
    nothing more written. Taken at the start, again before step 4 and before step 7 (a slow run outlives a beat)."""
    with contextlib.redirect_stdout(io.StringIO()) as said:
        code = sessions.lock(env, sid, True)
    if code:
        sys.exit("migrate: " + said.getvalue().strip())


def read_marker(env, marker_path, layout):
    """The marker's content, None when there is none. One that is no JSON, no object, or lacks date, dir,
    fingerprints or steps (a list of whole numbers) ends in one line: on today's layout move it away to start again;
    on the new one (the switch was made) it goes to the plugin's developer."""
    if not os.path.lexists(marker_path):
        return None
    try:
        marker = recordlib._parse(read_bytes(marker_path) or b"")
    except (ValueError, OSError):
        marker = None
    if isinstance(marker, dict) and isinstance(marker.get("date"), str) and isinstance(marker.get("dir"), str) \
            and isinstance(marker.get("fingerprints"), dict) and isinstance(marker.get("steps"), list) \
            and all(isinstance(s, int) and not isinstance(s, bool) for s in marker["steps"]):
        return marker
    tail = "move it away to start again" if layout == "old" else \
        "send it to the plugin's developer; nothing was renamed"
    sys.exit(f"migrate: {shown(env, marker_path)} is not this script's marker (an object with date, dir, "
             f"fingerprints and steps): {tail}")


def safe_path(env, path):
    """A path for a line: shown(); one under the tracker's details/ folder or the employers folder as "details/ (a
    file)" or "employers/ (a file)" (such a file's name may be an employer's)."""
    for name, folder in ((tl.DETAILS, os.path.join(jobstore.records_dir(env), tl.DETAILS)),
                         ("employers", el.employers_dir(env) if env.get("EMPLOYER_CHECKS") else "")):
        if folder and inside(path, folder) and os.path.normcase(os.path.abspath(path)) != \
                os.path.normcase(os.path.abspath(folder)):
            return f"{name}/ (a file)"
    return shown(env, path)


def apply(env, sid):
    """--apply (the module doc's nine steps). A rename or a write that fails ends in one line, never a traceback."""
    try:
        return run_apply(env, sid)
    except OSError as problem:
        where = safe_path(env, problem.filename) if isinstance(problem.filename, str) else "a file"
        sys.exit(f"migrate: step {STEP['now']}: {where} could not be renamed or written ({type(problem).__name__}): "
                 "nothing is lost; close what holds it, then run the same command again")


def run_apply(env, sid):
    take_lock(env, sid)
    step(1)
    records = new_records(env)
    marker_path = os.path.join(records, MARKER)
    layout = jobstore.layout_of(env)
    marker = read_marker(env, marker_path, layout)
    if layout == "new" and marker is None:  # step 1
        print(NOTHING)
        return 0
    if marker is None and not os.path.isfile(env.path("TRACKER")):
        sys.exit(f"migrate: no tracker at {shown(env, env.path('TRACKER'))}: nothing to migrate from")
    after(1)
    steps = set(marker.get("steps") or []) if marker else set()
    if layout == "new" and 7 not in steps:  # a cut between jobs.json's rename and the marker's save
        built_jobs = os.path.join(records, marker["dir"], "jobs.json")
        if not (marker.get("switching") and not os.path.lexists(built_jobs)):
            sys.exit(f"migrate: {shown(env, jobstore.jobs_path(env))} is there, and this migration did not rename "
                     f"it in ({shown(env, built_jobs)} " + ("is still there" if os.path.lexists(built_jobs) else
                                                            "was never switched") + "): nothing was renamed")
        marker["steps"] = sorted(set(marker["steps"]) | {7})
        save_marker(marker_path, marker)
        steps.add(7)
    own_switch = False
    if 7 not in steps:
        marker = steps_2_to_6(env, sid, records, marker_path, marker, steps)
        take_lock(env, sid)
        switch(env, records, marker, marker_path)  # step 7
        own_switch = True
        after(7)
    verify_new(env, records, marker, own_switch)  # before step 8: the new layout reads
    rename_old(env, marker, marker_path)  # step 8
    after(8)
    done = finish(records, marker, marker_path)  # step 9
    for line in marker.get("report") or []:
        print(line)
    for name in marker.get("stale") or []:
        print(f"moved aside at step 7 (not this migration's build): {name}")
    baks = [n for n in marker.get("baks") or [] if os.path.lexists(os.path.join(env.home, n))]
    print(".bak files: " + (", ".join(baks) or "none"))
    print(f"migrate: done: the records are in the new layout ({shown(env, done)})")
    return 0


def steps_2_to_6(env, sid, records, marker_path, marker, steps):
    """Steps 2 to 6 on today's layout; returns the marker."""
    fp = fingerprints(env)
    dest = os.path.join(records, marker["dir"]) if marker else ""
    good = marker is not None and marker.get("fingerprints") == fp and {2, 3} <= steps \
        and all(built(dest, records, n, d) for n, d in (marker.get("build") or {}).items())
    if marker is not None and not good:
        print("migrate: the tracker, PIPELINE or details/ changed since step 2 (a session wrote), or the build "
              "changed: step 2 again")
    if good:
        print(f"migrate: going on after step {max(steps)} ({MARKER})")
    else:
        step(2)
        day = today()
        dest = os.path.join(records, f"migrate-{day}")
        work = tempfile.mkdtemp(prefix="mig-")
        try:
            b = safe_build(env, work, day, taken_names(records))
            os.makedirs(dest, exist_ok=True)
            if b.blockers:
                try:
                    write_report(b, os.path.join(dest, "report"))
                except OSError as problem:
                    print(f"migrate: the report files could not be written ({type(problem).__name__}): the lines "
                          "below hold the counts")
                print_report(b, f"migrate: step 2, the conversion and the compare on a copy: {len(b.blockers)} "
                                f"blocker(s); written: {shown(env, dest)}/ only")
                sys.exit(1)
            digests = place_build(b, dest)
            lines = report_lines(b)
        finally:
            remove_copy(work)
        if fingerprints(env) != fp:
            sys.exit("migrate: the tracker, PIPELINE or details/ changed while step 2 read them (a session "
                     "wrote): run again")
        after(2)
        step(3)
        baks, stale = ((marker or {}).get(k) or [] for k in ("baks", "stale"))
        marker = {"plugin": plugin_version(), "date": day, "dir": f"migrate-{day}", "fingerprints": fp,
                  "build": digests, "report": lines, "baks": baks, "steps": [2, 3]}
        if stale:
            marker["stale"] = stale
        save_marker(marker_path, marker)
        steps = {2, 3}
        after(3)
    day = marker["date"]
    take_lock(env, sid)
    if 4 not in steps:  # step 4: the .bak of each file step 5 changes
        step(4)
        for _, path, raw, _, _ in step5_files(env):
            ensure_bak(env, path, raw, day, marker, marker_path)
        marker["steps"] = sorted(set(marker["steps"]) | {4})
        save_marker(marker_path, marker)
        after(4)
    if 5 not in steps:  # step 5: each in place, after its .bak
        step(5)
        for kind, path, raw, data, new in step5_files(env):
            problems = recordlib.diff(kind, data, new)[0]
            if problems:  # its own REFUSED line would print a value
                sys.exit(f"migrate: step 5: {kind}: its schema refuses {len(problems)} part(s) of the new content "
                         "(the file changed since step 2): records.py check names them; put them right, then run "
                         "the same command again")
            ensure_bak(env, path, raw, day, marker, marker_path)
            recordlib.save(env, kind, new, sha(raw), SCRIPT)
        marker["steps"] = sorted(set(marker["steps"]) | {5})
        save_marker(marker_path, marker)
        after(5)
    step(6)
    if fingerprints(env) != marker["fingerprints"]:
        sys.exit("migrate: the tracker, PIPELINE or details/ changed since step 2 (a session wrote): nothing "
                 "switched; run again: it starts again at step 2")
    marker["steps"] = sorted(set(marker["steps"]) | {6})
    save_marker(marker_path, marker)
    after(6)
    return marker


def built(dest, records, name, want):
    """True when step 2's build of name (jobs.json, prep, archive) is in migrate-<date>/, or (prep, archive) was
    renamed into the records folder by a step 7 cut after it."""
    if digest_of(os.path.join(dest, name)) == want:
        return True
    return name != "jobs.json" and bool(want) and not os.path.exists(os.path.join(dest, name)) \
        and digest_of(os.path.join(records, name)) == want


def rebuild(marker, marker_path):
    """The build in migrate-<date>/ is not the marker's: the next run starts again at step 2."""
    marker["steps"] = [s for s in marker["steps"] if s < 2]
    marker.pop("switching", None)
    save_marker(marker_path, marker)


def switch(env, records, marker, marker_path):
    """Step 7: the marker notes "switching" first; prep/ and archive/ from migrate-<date>/ into the records folder
    (one there that is not the build renamed aside as <name>.stale-<stamp>, one line and a note in the marker), then
    jobs.json, which changes the layout."""
    step(7)
    if not marker.get("switching"):
        marker["switching"] = True
        save_marker(marker_path, marker)
    dest = os.path.join(records, marker["dir"])
    build = marker.get("build") or {}
    for name, hook in (("prep", "7a"), ("archive", "7b")):
        src, target, want = os.path.join(dest, name), os.path.join(records, name), build.get(name, "")
        if not (want and not os.path.exists(src) and digest_of(target) == want):  # else: renamed by a cut run
            if os.path.lexists(target):
                aside = os.path.join(records, f"{name}.stale-{stamp()}")
                os.rename(target, aside)
                marker.setdefault("stale", []).append(shown(env, aside))
                save_marker(marker_path, marker)
                print(f"migrate: step 7: {shown(env, target)} was not this migration's build: renamed aside as "
                      f"{shown(env, aside)}")
            if want:
                if digest_of(src) != want:
                    rebuild(marker, marker_path)
                    sys.exit(f"migrate: {shown(env, src)} is not the build of step 2: run again (step 2 again)")
                os.rename(src, target)
        after(hook)
    src, target = os.path.join(dest, "jobs.json"), jobstore.jobs_path(env)
    if digest_of(src) != build.get("jobs.json"):
        rebuild(marker, marker_path)
        sys.exit(f"migrate: {shown(env, src)} is not the build of step 2: run again (step 2 again)")
    if os.path.lexists(target):
        sys.exit(f"migrate: {shown(env, target)} is there already and is not this migration's: jobs.json was not "
                 "renamed")
    if fingerprints(env) != marker["fingerprints"]:  # a session wrote since step 6: prep and archive stay; the next
        # run starts again at step 2 and moves them aside as a cut run's
        sys.exit("migrate: the tracker, PIPELINE or details/ changed since step 2 (a session wrote): nothing "
                 "switched; run again: it starts again at step 2")
    os.rename(src, target)
    after("7c")
    marker["steps"] = sorted(set(marker["steps"]) | {7})
    save_marker(marker_path, marker)


def verify_new(env, records, marker, own_switch):
    """Before step 8: jobs.json is a file, the store opens as the new layout, every live row's full form reads (its
    prep file), the archive's index reads; and, when this run made the switch, jobs.json, prep/ and archive/ are the
    build of step 2. Otherwise one line, nothing renamed, exit 1."""
    step(8)
    path, why = jobstore.jobs_path(env), ""
    if not os.path.isfile(path):
        why = f"{shown(env, path)} is not there"
    else:
        try:
            st = jobstore.open(env)
            if st.layout != "new":
                why = "the store does not open as the new layout"
            else:
                for _, row in st.pairs():
                    st.full(row)
                st.archived()
        except (SystemExit, OSError, ValueError, TypeError, KeyError, AttributeError) as problem:
            why = f"it does not read ({type(problem).__name__})"
    if not why and own_switch:
        build = marker.get("build") or {}
        for name, where in (("jobs.json", path), ("prep", os.path.join(records, "prep")),
                            ("archive", os.path.join(records, "archive"))):
            if digest_of(where) != build.get(name, ""):
                why = f"{name} is not the build of step 2"
                break
    if why:
        sys.exit(f"migrate: step 8: the new layout is not there as built ({why}): nothing renamed, the old files "
                 "stay; send this line to the plugin's developer")


def rename_old(env, marker, marker_path):
    """Step 8: the tracker, PIPELINE and details/ to <name>.bak-<date>: all three checked against the marker's
    fingerprints first, then each again right before its own rename; each .bak name noted in the marker before the
    rename."""
    paths, fp = old_paths(env), marker.get("fingerprints") or {}
    moved = [k for k, p in paths.items() if p and os.path.lexists(p) and digest_of(p) != fp.get(k)]
    for key in ("tracker", "pipeline", "details"):
        if moved:
            sys.exit(f"migrate: {', '.join(shown(env, paths[k]) for k in moved)} changed after the switch (a write "
                     "that did not go through jobs.json): nothing more renamed; stop, tell the person which file, "
                     "and send this line to the plugin's developer")
        path = paths[key]
        if not path or not os.path.lexists(path):
            continue
        if digest_of(path) != fp.get(key):
            moved = [key]
            continue
        name = free_name(path, marker["date"])
        noted = marker.setdefault("baks", [])
        if shown(env, name) not in noted:
            noted.append(shown(env, name))
            save_marker(marker_path, marker)
        os.rename(path, name)
        if key == "tracker":
            after("8a")
    if moved:
        sys.exit(f"migrate: {', '.join(shown(env, paths[k]) for k in moved)} changed after the switch (a write "
                 "that did not go through jobs.json): nothing more renamed; stop, tell the person which file, and "
                 "send this line to the plugin's developer")
    marker["steps"] = sorted(set(marker["steps"]) | {8})
    save_marker(marker_path, marker)


def finish(records, marker, marker_path):
    """Step 9: the marker, with every step, renamed to migrate.done-<date>.json (the first free name)."""
    step(9)
    marker["steps"] = sorted(set(marker["steps"]) | {9})
    save_marker(marker_path, marker)
    base = os.path.join(records, f"migrate.done-{marker['date']}")
    name, n = base + ".json", 1
    while os.path.lexists(name):
        n += 1
        name = f"{base}-{n}.json"
    os.rename(marker_path, name)
    return name


def records_2_changes(env, st):
    """The --records-2 changes, made on the store's rows and a pipeline it read, nothing saved: (pipeline, jobs
    changed, steps changed, counts, steps listed as other, steps done in their how with no date). check_setup.py
    counts them."""
    pipeline = st.pipeline()
    jobs_changed, steps_changed, listed, undated = set(), set(), [], []
    counts = collections.Counter()
    for job_id in dict.fromkeys(j["id"] for j in st.jobs() if j.get("id") and j.get("todo")):
        row = st.find(job_id)[1]  # the writer's row: st.save writes what is changed on it (track.py todo's road)
        for t in row.get("todo") or []:
            if not isinstance(t, dict):
                continue
            if t.get("kind") in (None, "", "info"):
                counts["to-do kind todo"] += 1
                t["kind"] = "todo"
                jobs_changed.add(row["id"])
            hit = tl.CLAUDE_PREFIX.match(str(t.get("text") or ""))
            if hit:
                rest = t["text"][hit.end():].strip()  # a text that is the prefix alone keeps it
                if t.get("owner") != "claude":
                    counts["to-do owner claude"] += 1
                    t["owner"] = "claude"
                    jobs_changed.add(row["id"])
                elif rest:
                    counts["to-do prefix cut"] += 1
                if rest:
                    t["text"] = rest
                    jobs_changed.add(row["id"])
            elif t.get("kind") == "working" and t.get("owner") != "claude":
                # 0.97.0: Claude is on it, so it is Claude's; 0.96.0 left one with no "Claude:" to the person. A
                # second --records-2 run changes only these.
                counts["working to-do owner claude"] += 1
                t["owner"] = "claude"
                jobs_changed.add(row["id"])
    for pid, entry in pipeline.items():
        if not isinstance(entry, dict):
            continue
        for n, step in enumerate(entry.get("steps") or [], 1):
            done = tl.done_in_how(step) if isinstance(step, dict) else ""
            if done and not tl.ISO_DATE.fullmatch(done):
                undated.append(f"{pid} step {n}")  # done is a date (the schema): the person gives it
            elif done:
                # 0.98.0: the word in its how becomes its done (the date after the word, else the step's date); a
                # second --records-2 run changes only these.
                step["done"] = done
                counts["step done from how"] += 1
                steps_changed.add(pid)
            if isinstance(step, dict) and not step.get("kind"):
                step["kind"] = tl.step_kind_of(step.get("name"))
                counts["step kind"] += 1
                steps_changed.add(pid)
                if step["kind"] == "other":
                    listed.append(f"{pid} step {n}")
        older = entry.get("rejected") if isinstance(entry.get("rejected"), dict) else {}
        reason = str(entry.get("reason") or older.get("reason") or "")
        if entry.get("stage") == "rejected" and tl.CLOSED_WORDS.search(reason):
            entry["stage"] = "closed"
            counts["rejected to closed"] += 1
            steps_changed.add(pid)
    return pipeline, jobs_changed, steps_changed, counts, listed, undated


# The step --records-2 --apply leaves to the coordinator (0.98.0: printed, so references/migrate.md need not say it).
DELETE_LINE = ("delete: the Questions page's old documents questions and status (ArtifactData), once the new page is "
               "published")


def records_2(env, apply_it, sid):
    """The --records-2 step (0.96.0): the dry run, or with apply_it the changes; returns the exit code."""
    day = today()
    if apply_it:
        take_lock(env, sid)
    st = jobstore.open(env, write=SCRIPT)
    tracker_paths = st.files(("tracker",))
    pipeline, jobs_changed, steps_changed, counts, listed, undated = records_2_changes(env, st)
    print("records 2: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items()) if v) or "nothing to change"))
    if listed:
        print(f"step kind other (no word of its name matched; set it with track.py step <id> set <n> kind=...): "
              f"{', '.join(listed)}")
    if undated:
        print(f"step done in its how with no date (set it with track.py step <id> done <n> <YYYY-MM-DD>): "
              f"{', '.join(undated)}")
    if not apply_it or not any(counts.values()):
        if not apply_it and any(counts.values()):
            print("dry run: nothing written -> the same with --apply --session <the coordinator's session id>")
        return 0
    baks = []
    # The files the saves change: the tracker for a to-do, PIPELINE for a step or a stage (one file, jobs.json, on
    # the new layout); a to-do is a row's key, so no details or prep file changes.
    changed = (tracker_paths if jobs_changed else []) + (st.files(("pipeline",)) if steps_changed else [])
    for path in dict.fromkeys(changed):
        if os.path.isfile(path):
            raw, name = read_bytes(path), free_name(path, day)
            with open(name, "xb") as fh:  # a new name: never written over
                fh.write(raw)
            if read_bytes(name) != raw:
                sys.exit(f"migrate: {shown(env, name)} read back differs from {shown(env, path)}: nothing written")
            baks.append(shown(env, name))
    if jobs_changed and steps_changed and st.layout == "old":
        # One write of both files: a refused save leaves neither changed.
        st.save_with([("pipeline", pipeline, st.base("pipeline"), sorted(steps_changed))], sorted(jobs_changed))
    else:
        if jobs_changed:
            st.save(sorted(jobs_changed))
        if steps_changed:
            st.save_pipeline(pipeline, sorted(steps_changed))
    print(f"records 2: written; backups: {', '.join(baks) or 'none'}")
    print(tl.PAGES_BEHIND)
    print(DELETE_LINE)
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console: UTF-8, never "?" for a letter
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cli.helped(__doc__, __file__)
    args = sys.argv[1:]
    known = ("--env", "--to", "--keep", "--apply", "--session", "--records-2")
    values = {}
    rest = []
    i = 0
    while i < len(args):
        if args[i] in ("--env", "--to", "--session"):
            if i + 1 >= len(args):
                sys.exit(cli.usage(__doc__, __file__))
            values[args[i]] = args[i + 1]
            i += 2
            continue
        rest.append(args[i])
        i += 1
    if any(a not in known for a in rest):
        sys.exit(cli.usage(__doc__, __file__))
    if not values.get("--env"):
        sys.exit("migrate: --env <job-search.env> is needed: this script never takes JOB_SEARCH_ENV or a file found "
                 "by walking up")
    path = os.path.abspath(values["--env"])
    if os.path.isdir(path):
        path = os.path.join(path, jsenv.ENV_NAME)
    if not os.path.isfile(path):
        sys.exit(f"migrate: no {jsenv.ENV_NAME} at {path}")
    env = jsenv.Env(path)
    if "--records-2" in rest:
        if "--to" in values or "--keep" in rest or ("--apply" in rest) != bool(values.get("--session")):
            sys.exit("migrate: --records-2 alone is the dry run; --records-2 --apply --session <the coordinator's "
                     "session id> writes")
        sys.exit(records_2(env, "--apply" in rest, values.get("--session")))
    if "--apply" in rest:
        if "--to" in values or "--keep" in rest:
            sys.exit("migrate: --apply takes no --to or --keep (its copy is its own, deleted after step 2)")
        if not values.get("--session"):
            sys.exit("migrate: --apply needs --session <the coordinator's session id> (it takes the coordinator's "
                     "lock)")
        sys.exit(apply(env, values["--session"]))
    if "--session" in values:
        sys.exit(cli.usage(__doc__, __file__))
    sys.exit(dry_run(env, values.get("--to"), "--keep" in rest))


if __name__ == "__main__":
    main()
