"""The application folders as a view of the records, shared by the build and the scripts that read the folders.

build_app_folders.py writes each job's overview.md from Records below and APPLICATIONS_DIR/index.json at the end of
a build: {"version": 1, "built": <time>, "jobs": {<job id>: {"folder": <stage>/<folder>, "fingerprint": <sha256>}}}.
Example: {"J1": {"folder": "pending/2026-11-20 Acme - Engineer", "fingerprint": "9f86d0..."}}.
export_dashboard.py, cheat_sheet.py and fetch_jd.py read a job's stage and steps from the tracker and PIPELINE and
its folder from the index, never from an overview.md; with no index (a tree an older version built) cheat_sheet.py
and fetch_jd.py read the folders as before, and export_dashboard.py gives the rows with no folder (0.98.0). An index that cannot be read (half written, another shape) counts as none, and a line says so.

One fixed folder a job (0.87.0): on the new layout a row's "folder" key, the bare name of a folder directly under
APPLICATIONS_DIR ("J7 Acme - Engineer": fixed_name, the id first), is that job's folder at every stage: made once,
never renamed or moved. Valid only as valid_folder says; any other value is a row without one. The index names such a
folder by its name alone (one part). move_folders.py moves a person's stage folders into them and writes the keys; its
files are in <records>/move-folders/ (move_dir), where move.pending.json stands while a move is under way (the build
refuses then, and so do fetch_jd.py and cheat_sheet.py: move_under_way) and move.done.json once a move ended (the
build then makes a new job its fixed folder at once). A row with a valid key is built in its folder and read there
always, marker or not (keyed); when that folder is gone a reader answers "no folder", never a stage folder. No done
marker (no move ran, or move-folders/ was deleted): a new job gets a stage folder; the next move run moves it.
Example: {"J7": {"folder": "J7 Acme - Engineer", ...}}.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import profilelib  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import (applied_on, expand_company, flat_jobs, is_company_shape, is_open,  # noqa: E402
                        last_word, load_settings, note_key, pipeline_entry, process_jobs, process_owner, step_done,
                        step_closed, waits_on_person)

INDEX = "index.json"
INDEX_VERSION = 1
STAGES = ("pending", "no-answer", "approved", "rejected", "closed", "declined")  # each a folder; no-answer: 0.86.0
# Why the person declined: one of these, so the reasons can be counted.
DECLINED_WHY = ("ethics", "relocation", "pay", "other")
OPEN = {"needs-person": "waiting on you", "needs-captcha": "waiting on you (captcha)",
        "account-needed": "needs your account on the site", "to-apply": "ready to send",
        "pending": "not prepared yet", "found": "not prepared yet"}
KEEP = ("allow", "clear", "discuss")  # an employer verdict that keeps an open job's folder


def open_label(status):
    """The folder label of an open job (is_open), or of an older "needs-<word>" one; "" for any other."""
    if not (is_open(status) or waits_on_person(status)):
        return ""
    return OPEN.get(status) or "waiting on you"


def index_path(root):
    return os.path.join(root, INDEX)


def load_index(root):
    """(jobs, problem): the index's {job id: {"folder", "fingerprint"}}; (None, "") when there is none; (None, the
    reason) when it cannot be read or has another shape: then it counts as no index. Example: (None,
    "JSONDecodeError") for a file cut off halfway."""
    path = index_path(root)
    if not os.path.isfile(path):
        return None, ""
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        jobs = data.get("jobs")
    except (OSError, ValueError, AttributeError) as e:
        return None, type(e).__name__
    if data.get("version") != INDEX_VERSION or not isinstance(jobs, dict) or not all(
            isinstance(v, dict) and safe_rel(v.get("folder")) for v in jobs.values()):
        return None, f"not an index of version {INDEX_VERSION}"
    return jobs, ""


def broken_line(problem):
    """The one line a reader prints for an index it cannot read."""
    return f"the folders' {INDEX} is not readable ({problem}): the folders are read instead -> build_app_folders.py"


def safe_rel(rel):
    """True for "<stage>/<folder>" under APPLICATIONS_DIR, or a job's fixed folder "<folder>" (0.87.0): one part or
    two, no "..", not absolute."""
    parts = rel.split("/") if isinstance(rel, str) else []
    return len(parts) in (1, 2) and all(p and p not in (".", "..") and "\\" not in p and ":" not in p for p in parts)


# --- one fixed folder a job (0.87.0) -----------------------------------------------------------------------------------
UNREAD = "?"  # id_in of an overview.md that is there and cannot be read: no job's, and not free either
MOVE_DIR = "move-folders"
PENDING = "move.pending.json"
DONE = "move.done.json"
FOLDER_ROOM = 120  # characters kept for what goes inside a job's folder (a step folder and its file, a letter)
MAX_PATH = 259  # Windows: the longest path a program can open


def safe(name, limit=70):
    """A folder name of a text: each character a file name refuses (and each control character) a space, blanks
    squeezed, cut at limit, no dot or blank at either end. Example: "Globex: R&D - C#/.NET Lead?" -> "Globex R&D - C#
    .NET Lead"."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name[:limit].rstrip(" .")


def id_in(overview):
    """The job id an overview.md names; "" when there is none or it names none; UNREAD when it is there and cannot
    be read (a Drive file not on disk, a lock, another encoding)."""
    if not os.path.isfile(overview):
        return ""
    try:
        with open(overview, encoding="utf-8-sig") as f:
            m = re.search(r"^- \*\*Job id:\*\* (\S+)", f.read(), re.M)
        return m.group(1) if m else ""
    except (OSError, ValueError):
        return UNREAD


def folder_limit(root):
    """The longest fixed folder name under root: 70, less when root's own path leaves fewer than FOLDER_ROOM
    characters inside a folder of 70 under MAX_PATH. Example: a root of 100 characters: 38."""
    return min(70, MAX_PATH - len(os.path.abspath(root)) - 1 - FOLDER_ROOM)


def title_for(job):
    """The title a folder names: the job's own, else its prepared one (a row with its prep joined)."""
    return str(job.get("title") or (job.get("prep") or {}).get("title") or "")


def fixed_name(job_id, employer, title, limit=70):
    """A job's fixed folder name: "<id> <employer> - <title>" made safe and cut at limit; the id first, so a cut never
    loses it and no two jobs share a name. Example: ("J13", "Globex: R&D", "C#/.NET Lead?") -> "J13 Globex R&D - C#
    .NET Lead"."""
    return safe(f"{job_id} {employer} - {title}", limit)


def valid_folder(job_id, value):
    """True when a row's "folder" value names a fixed folder of this job: text of one part (no "/", "\\", ":", not
    "." or ".."), and it starts with the id as safe() gives it and a space. Example: ("J7", "J7 Acme - Engineer")
    True; ("J7", "pending/J7 Acme") and ("J7", "J71 Acme") False."""
    if not isinstance(value, str) or not isinstance(job_id, str) or not job_id:
        return False
    head = safe(job_id, 10 ** 6) + " "
    return (value not in (".", "..") and not any(c in value for c in "/\\:") and value == value.strip()
            and value.startswith(head) and len(value) > len(head))


def root_folders(root):
    """{job id: [folder names]} of the folders directly under root (APPLICATIONS_DIR) that are a job's own: each whose
    overview.md names an id and whose name valid_folder takes for that id (a fixed folder, under its key's name or
    the person's). The find-again rule of build_app_folders.py and move_folders.py (one implementation). Example: a
    folder "J7 Acme - Senior Engineer" whose overview.md names J7 -> {"J7": ["J7 Acme - Senior Engineer"]}."""
    out = {}
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if name in STAGES + ("not-applied",) or not os.path.isdir(os.path.join(root, name)):
            continue
        found = id_in(os.path.join(root, name, "overview.md"))
        if found not in ("", UNREAD) and valid_folder(found, name):
            out.setdefault(found, []).append(name)
    return out


def move_dir(env):
    """<records>/move-folders/: the folder move's files (the folder of jobs.json)."""
    return os.path.join(os.path.dirname(recordlib.path(env, "jobs")), MOVE_DIR)


def move_marker(env, which):
    """The path of the move's marker: which "pending" (a move under way) or "done" (a move ended)."""
    return os.path.join(move_dir(env), PENDING if which == "pending" else DONE)


def moved_home(env):
    """True when a folder move ended here (its done marker is there): the build reads every folder key and makes a new
    job its fixed folder."""
    try:
        return os.path.isfile(move_marker(env, "done"))
    except SystemExit:  # TRACKER unset: no records folder, no move
        return False


def moved(env):
    """True where a folder move ended on the new layout (jobstore.layout_of "new" and moved_home): each job has its
    fixed folder, so no stage folder is made or required but not-applied/. One rule for check_setup.py and
    init_career_folder.py. Example: jobs.json and move-folders/move.done.json there -> True."""
    import jobstore
    return jobstore.layout_of(env) == "new" and moved_home(env)


def keyed(job, layout="new"):
    """True when a row holds a valid "folder" on the new layout: its folder is that one, there or not (a reader
    never takes a stage folder for such a job; the build makes the folder again)."""
    return layout == "new" and isinstance(job, dict) and valid_folder(job.get("id"), job.get("folder"))


def fixed(root, job, layout="new"):
    """The path of a job's fixed folder when its row's "folder" is valid (valid_folder) and the folder is there under
    root; "" otherwise, and always on the old layout (a row's folder there is no fixed folder)."""
    if not keyed(job, layout):
        return ""
    path = os.path.join(root, job["folder"])
    return path if os.path.isdir(path) else ""


def move_under_way(env, script, what="nothing written"):
    """The one line of a script that writes into a job's folder, or gives its path, while a folder move is cut short
    (its pending marker there: move_folders.py --apply finishes it), "" when none is. build_app_folders.py, fetch_jd.py
    and cheat_sheet.py end on it, exit 1, nothing written; track.py get and records.py show give no folder and say it
    (what: "no folder given"). Example: "fetch_jd: a folder move is under way (apply/move-folders/move.pending.json):
    nothing written -> move_folders.py --apply"."""
    try:
        marker = move_marker(env, "pending")
    except SystemExit:  # TRACKER unset: no records folder, no move
        return ""
    if not os.path.isfile(marker):
        return ""
    return f"{script}: a folder move is under way ({recordlib.shown(env, marker)}): {what} -> move_folders.py --apply"


def folder_of(root, jobs, job_id):
    """The job's folder by the index, or "" when the index does not name it or the folder is not there."""
    entry = (jobs or {}).get(job_id)
    path = os.path.join(root, *entry["folder"].split("/")) if entry else ""
    return path if path and os.path.isdir(path) else ""


def write_index(root, jobs, built):
    """The whole index at once: a temporary file, then a replace, so a reader never sees half of it
    (recordlib.write_file: no temporary file is left behind; the caller says the index was not written)."""
    recordlib.write_file(index_path(root), json.dumps({"version": INDEX_VERSION, "built": built, "jobs": jobs},
                                                      ensure_ascii=False, indent=1, sort_keys=True))


def fingerprint(*parts):
    """The sha256 of what a job's generated files are made of, in a stable JSON form."""
    text = json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def listing(path):
    """The names in a folder and in each of its subfolders (the step folders): no file is opened."""
    out = []
    for name in sorted(os.listdir(path)) if os.path.isdir(path) else []:
        sub = os.path.join(path, name)
        out.append([name, sorted(os.listdir(sub))] if os.path.isdir(sub) else name)
    return out


def redactions(env):
    """[(regex, replacement)] from REDACT_FILE: private text replaced in every file the folders hold. A rule is a
    line "<regex> => <replacement>", the spaces around "=>" optional, as usage.py reads it (seen: "Via Roma 1=>[address]"
    masked in the usage report, kept in every overview). A file that cannot be read is one line naming its fault; so is
    a line that is neither empty, a "#" comment nor a rule (0.101.0: skipped before, and its text stayed in every
    file). Example: "REDACT_FILE line 2 has no =>: write <regex> => <replacement>. Nothing was written."."""
    found = []
    if env.get("REDACT_FILE"):
        redact_file = env.path("REDACT_FILE")
        if not os.path.isfile(redact_file):
            sys.exit(f"REDACT_FILE names {redact_file}, which does not exist. Nothing was written.")
        # utf-8-sig (0.81.0): a BOM kept on line 1 made its rule match nothing, so the text stayed in every file.
        try:
            with open(redact_file, encoding="utf-8-sig") as fh:
                lines = fh.read().splitlines()
        except (OSError, ValueError) as problem:  # ValueError: not UTF-8 (a file saved in cp1252)
            sys.exit(f"REDACT_FILE is not readable ({type(problem).__name__}). Nothing was written.")
        for n, raw in enumerate(lines, 1):
            if raw.strip() and not raw.lstrip().startswith("#"):
                pattern, arrow, replacement = raw.partition("=>")
                if not arrow or not pattern.strip():  # the line itself is private: only its number
                    sys.exit(f"REDACT_FILE line {n} has no {'text before ' if arrow else ''}=>: write <regex> => "
                             "<replacement>. Nothing was written.")
                found.append((pattern_of(pattern.strip(), f"REDACT_FILE line {n}"), replacement.strip()))
    return found


def pattern_of(text, where):
    """A person's regular expression; one that is none ends in one line naming where it is, never the text itself,
    which is private (0.81.0: a traceback before). Example: "REDACT_FILE line 3 is no regular expression (nothing to
    repeat): escape it or fix it"."""
    try:
        return re.compile(text)
    except re.error as problem:
        raise SystemExit(f"{where} is no regular expression ({problem.msg}): escape it or fix it")


class Records:
    """A job's folder as the records give it: which jobs have one, in which stage, and its overview's head and step
    lines, made without opening the folder. data: the tracker as read; pipeline: PIPELINE as read ({} without);
    store: the caller's jobstore, which gives a split row's detail (st.full)."""

    def __init__(self, env, data, pipeline, store):
        self.env, self.data, self.pipeline, self.store = env, data, pipeline or {}, store
        self.tracker = env.path("TRACKER")  # a company's detail file: expand_company, which the store has not
        self.settings = load_settings(env)
        self.note = note_key(data)
        self.company_shape = is_company_shape(data)
        self._full = {}
        self._processes = None  # trackerlib.process_jobs, made at the first no-answer overview
        who = profilelib.person(env)  # the name: the profile's person.name, unless job-search.env sets PERSON_NAME
        self.first_name = who["first"]
        # A CV file under the name's own capitals (0.83.0), or under the older form a file built before has.
        self.cv_prefixes = [p + "-CV-" for p in env.file_prefixes(who["name"])]
        self.cv_prefix = self.cv_prefixes[0]
        self.live_cvs = env.path("CVS_DIR") if env.get("CVS_DIR") else ""
        self.sent_cvs = env.path("SENT_CVS_DIR") if env.get("SENT_CVS_DIR") else ""
        self.redact = redactions(env)
        # Notes may name the CV that was sent in words; the person's own phrases first, then "<Variant> CV" for each
        # CV file.
        self.cv_said = [(pattern_of(p, f"TRACKER_SETTINGS cv_names {n}"), name)
                        for n, (p, name) in enumerate(self.settings.get("cv_names", []), 1)]
        for cv_dir in (self.live_cvs, self.sent_cvs):
            for name in sorted(os.listdir(cv_dir)) if cv_dir and os.path.isdir(cv_dir) else []:
                prefix = next((p for p in self.cv_prefixes if name.startswith(p)), None)
                if prefix and name.endswith(".pdf") and not name.endswith("-no-photo.pdf"):
                    words = re.escape(name[len(prefix):-4].replace("-", " ")) + " CV"
                    self.cv_said.append((re.compile(words), name))

    def full(self, company, job):
        """The company and the job with their details merged back (a split tracker; an unsplit one gives them as
        they are). The ids stay valid: the rows live in data for the whole run (a flat tracker's company dict is made
        per call, so it is never a key)."""
        if self.company_shape and id(company) not in self._full:
            self._full[id(company)] = expand_company(self.tracker, company)
        if id(job) not in self._full:
            self._full[id(job)] = self.store.full(job)
        return (self._full[id(company)] if self.company_shape else company), self._full[id(job)]

    def prep_of(self, job):
        """The older tracker keeps what was prepared in "prep"; a flat job row holds those fields itself."""
        return job.get("prep") or ({} if self.company_shape else job)

    def names(self, company, job):
        """(employer, title) as the overview's title line gives them, apart: "Acme - Payments" stays one employer."""
        company, job = self.full(company, job)
        return (self.clean(company.get("name", "")),
                self.clean(job.get("title") or self.prep_of(job).get("title") or ""))

    def clean(self, text):
        text = "" if text is None else str(text)
        for pattern, repl in self.redact:
            text = pattern.sub(repl, text)
        return text

    def line(self, label, value):
        value = self.clean(value).strip()
        return f"- **{label}:** {value}\n" if value and value not in ("None", "not read", "[]") else ""

    def note_of(self, job):
        return job.get(self.note) or ""

    def label(self, company, job):
        """(sent, label): whether the job has a folder, and its not-applied label; (False, "") for none. A sent job
        always has one; an open one while its employer is not ruled out ("discuss": the person decides)."""
        if job.get("status") == "submitted":
            return True, ""
        label = open_label(job.get("status", ""))
        verdict = self.store.verdict(company) or job.get("verdict")  # 0.85.0: the records' on a merged folder
        return (False, label) if label and (not verdict or verdict in KEEP) else (False, "")

    def stage(self, job_id):
        """A sent job's stage folder: its PIPELINE stage (one it shares by "same_as" too), else pending."""
        stage = pipeline_entry(self.pipeline, job_id).get("stage", "pending")
        return stage if stage in STAGES else "pending"

    def last_word(self, job, info):
        """A sent job's last word as track.py no-answer reads it (0.86.0): the latest across the sent jobs of its
        process (trackerlib.process_jobs) and the process's receipt. Example: J1 sent 2026-11-01, J2 (same_as J1) sent
        2026-11-12: "2026-11-12" for both."""
        if self._processes is None:
            self._processes = process_jobs(flat_jobs(self.data), self.pipeline)
        others = [j for j in self._processes.get(process_owner(self.pipeline, job["id"]), [])
                  if j.get("id") != job["id"] and j.get("status") == "submitted"]
        return last_word(job, info, others)

    def info(self, job_id):
        """The PIPELINE entry the folder shows; a shared one ("same_as") gives the stage, date and reason, and the
        steps stay in the application that owns them."""
        info = pipeline_entry(self.pipeline, job_id)
        shared = isinstance(info.get("same_as"), str) and info.get("same_as")  # a list names no process (0.81.1)
        return {k: v for k, v in info.items() if k != "steps"} if shared else info

    def cv_sent(self, job, prep):
        """The CV recorded on the job wins, then the one its note names (a note may say another CV was sent than the
        one prepared), then the one prepared."""
        if job.get("cv"):
            return os.path.basename(job["cv"].replace("\\", "/"))
        for pattern, name in self.cv_said:
            if pattern.search(self.note_of(job)):
                return name
        return os.path.basename((prep.get("cv_pdf") or "").replace("\\", "/"))

    def where(self, job, prep):
        """Location and mode; for older rows only the setup's first phrase, cut before any pay figure."""
        if job.get("location"):
            return ", ".join(x for x in (job["location"], job.get("mode") or job.get("work_mode"))
                             if x and x != "not read")
        setup = self.clean(prep.get("setup") or job.get("setup") or "")
        return re.split(r"[:;~]|\. | EUR| Rent| rent|\(", setup)[0].strip(" ,.")[:60]

    def head(self, company, job, prep, stage, label, cv_value, letter_value):
        """The overview's title line and fields: everything above its first section. cv_value and letter_value: the
        CV and cover letter lines' text (the build's links to the copies in the folder)."""
        sent = job.get("status") == "submitted"
        info = self.info(job["id"])
        title = job.get("title") or prep.get("title") or ""
        rejected = info.get("rejected") if isinstance(info.get("rejected"), dict) else {}
        rejected_on = info.get("date") or rejected.get("date") or "?"
        reason = info.get("reason") or rejected.get("reason")
        why = info.get("why") if info.get("why") in DECLINED_WHY else "other"
        if sent:
            status = {"pending": "sent, waiting for a reply",
                      "no-answer": "sent, no answer for 2 weeks (last word "
                                   f"{self.last_word(job, info) or 'not dated'})",
                      "approved": "moving forward - see the hiring steps",
                      "rejected": f"rejected on {rejected_on}",
                      "closed": f"closed on {rejected_on}: the position closed, was filled or put on hold (not a "
                                "rejection)",
                      "declined": f"declined by {self.first_name or 'the person'} on {rejected_on} ({why})"}[stage]
        else:
            status = f"not applied - {label}"
        line = self.line
        return (f"# {self.clean(company.get('name', ''))} - {self.clean(title)}\n\n"
                # The tracker id is the key the dashboard's files use to point at this application.
                + line("Job id", job["id"])
                + line("Applied", (applied_on(job, self.note) or "undated") if sent else "")
                + line("Status", status)
                + line("Reminder", info.get("reminder"))
                + line("Reason given", reason if stage in ("rejected", "closed") else "")
                + line("Why declined", ((f"{why}: {reason}" if reason else why) if stage == "declined" else ""))
                + line("Posting", job.get("url"))
                + line("Applied through" if sent else "Apply at",
                       f"{prep.get('platform') or job.get('method') or ''} {prep.get('apply_url') or ''}")
                + line("Where", self.where(job, prep))
                + line("CV sent" if sent else "CV prepared", cv_value)
                + line("Cover letter", letter_value))

    def steps(self, stage, info):
        """The steps the overview lists: an approved job's own, none for one that shares another's process."""
        shared = isinstance(info.get("same_as"), str) and info.get("same_as")
        return list(enumerate(info.get("steps") or [], 1)) if stage == "approved" and not shared else []

    def step_line(self, n, step, links=""):
        """One step's line in the overview's Hiring steps; links: the build's links to the step's files."""
        when = f"{step.get('date', '')} {step.get('time', '')}".strip()
        due = f", due {step['due']}" if step.get("due") else ""
        done, state = step_done(step), step_closed(step)
        closed = (f", {state}" if state in ("cancelled", "not held") else
                  f", done {done}" if done and done != "yes" else ", done" if done else "")
        return f"{n}. **{step.get('name', 'Step')}** - {when}{due}{closed}, {self.clean(step.get('with', ''))}. {links}"

    def overview(self, company, job):
        """(stage folder, the overview's lines a reader parses): the head and the step lines, from the records.
        company and job: as companies() gives them; a split row's detail is read here."""
        sent, label = self.label(company, job)
        company, job = self.full(company, job)
        prep = self.prep_of(job)
        stage = self.stage(job["id"]) if sent else "not-applied"
        cv = self.cv_sent(job, prep)
        text = self.head(company, job, prep, stage, label, f"[{cv}](<{cv}>)" if cv else "", "")
        steps = [self.step_line(n, s) for n, s in self.steps(stage, self.info(job["id"]))]
        if steps:
            text += "\n## Hiring steps\n\n" + "\n".join(steps) + "\n"
        return stage, text.splitlines()
