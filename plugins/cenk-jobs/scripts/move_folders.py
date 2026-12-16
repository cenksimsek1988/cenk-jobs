"""move_folders.py: one fixed folder a job (0.87.0). Each job's application folders in the stage folders of
APPLICATIONS_DIR become one folder there, "<id> <employer> - <title>" (appview.fixed_name), which stays where it is at
every stage; its row's "folder" key names it (appview.py). A run on a person's real folder is their own step, after a
backup and after the dry run's counts were shown to them (references/migrate.md): no skill or run applies it by
itself.

python -I move_folders.py --env <job-search.env>
    The dry run, safe at any time: it reads the records and the folders and writes only <records>/move-folders/
    (the folder of jobs.json): map.tsv, files.tsv and links.tsv, each written whole. It prints the counts and what to
    do next: ids, kinds, counts and sizes, never a folder's or a file's name (a title may hold a posted pay).
python -I move_folders.py --env <job-search.env> --cases
    The "other bytes" cases of the dry run's files.tsv (a file in both folders of a job, with other bytes), one line
    each: the id, the files.tsv line that names the file, both sizes and modified dates; files.tsv not as the folders
    are now: one line, exit 1. The person's coordinator session writes decisions.tsv from them.
python -I move_folders.py --env <job-search.env> --apply --session <the coordinator's session id>
    The move, under the coordinator's lock (sessions.py lock: taken or refreshed, and kept for the caller's
    sessions.py unlock), taken after the checks, so a fault before the first move changes no file. Checks first, in
    this order, each a fault of one line, exit 1, nothing moved: the new layout; decisions.tsv; the map made again
    equal to map.tsv and files.tsv (the jobs the journal names as under way or done left out); every target free or
    this job's; no two targets of one name (case aside); every path a file gets at most 259 characters. Then the
    lock, then the marker move.pending.json (build_app_folders.py refuses while it is
    there), then a job at a time, in id order: its files counted, a journal line "start" (with its renames and each
    file's place), the renames, then every file the plan moves checked at its place (one missing, or fewer files:
    one line, exit 1, nothing more moved; a file under the target the plan does not know, such as a desktop.ini:
    counted in one line, the job goes on), a journal line "done". A blocked job is left as it is and named at the end.
    Last, one write of the records (st.set_folders: each job moved whose row holds no valid key gets its "folder"; an
    archived one in its archive line, still archived), and the marker renamed move.done.json: from then on
    build_app_folders.py makes a new job its fixed folder at once. A second run: "nothing to move", nothing written.
--env is always given: the script never reads JOB_SEARCH_ENV. Exit codes: 0 done (also "nothing to move"); 1 a fault
of one line on stderr, or a wrong call (its usage, the plugin's cli.usage); 3 the records' write at the end refused
as STALE (another session wrote): run the same --apply again.

A job's folders: the stage subfolders whose overview.md names its id, and its fixed folder when there (its key's,
else a folder at the root of its id, which a build made). Kinds (map.tsv): move (one folder, renamed to the target);
merge (two: the first is the fixed folder, else the one the index names, else the one in the stage the records give;
the second merged into it); in place (its fixed folder alone, its key not written yet); blocked: <why>, left as it
is and named, the others move: three folders or more; a name that is a file in one folder and a folder in the other;
two names that differ only in case (one name on Windows and Drive); a target name that cannot start with the id (an
id that ends in a dot or a blank); a key whose folder is gone while a folder of the id is at the root under another
name (the script never renames a fixed folder: the person settles it). A printed reason never holds a name from
inside the person's folders (map.tsv keeps it).
The merge, file by file: the first renamed to the target; a file only in the second renamed into it at its path; a
file in both with the same bytes, or a generated one (overview.md, company.md, desktop.ini: the next build writes
it), or decided keep-first: the second's stays in the second; keep-second: the first's to _from-<its stage>/<path>
inside the target, the second's to <path>; keep-both (also with no decision): the second's into the target as
"<stem> (from <its stage>)<ext>" ("-2" before the extension when that is taken); last, what is left of the second
renamed whole to _from-<its stage>/ inside the target (an empty one removed). A step folder ("NN <date> <name>") is
one unit: never opened, merged or split. Nothing is deleted or written over; a rename onto a name that exists is a
fault line. A fixed folder at the root is "kept" in a _from- name.
Never touched: a step folder's content, _cv-versions/, README.md, index.json, the stage folders themselves, a folder
with no job id or of an id the records lack (counted), a link to an old path in the person's files (listed in
links.tsv with its file and line number, counted, never rewritten).

The files, in <records>/move-folders/ (tab-separated, a header line; decisions.tsv has none):
  map.tsv        id, kind, first, second, to, files, bytes, longest path. Example: "J7  merge  pending/2026-11-20
                 Acme - Engineer  not-applied/Acme - Engineer  J7 Acme - Engineer  14  4210  77".
  files.tsv      per merge, a unit a line: id, path, in (first | second | both), bytes (same | other | rule | -), size
                 first, size second. Example: "J7  notes.md  both  other  16  25".
  links.tsv      file, line, old path: a line of a .md .txt .json .jsonl .tsv file under JOB_SEARCH_HOME naming a
                 folder of the map (this folder and the build's README.md, index.json and overview.md files left out;
                 a file over 5 MB, or one that cannot be read, counted, not read).
  decisions.tsv  the person's coordinator session writes it: id, path, keep-first | keep-second | keep-both, reason.
                 Example: "J7  notes.md  keep-both  both edited, on different days". A line naming no case, another
                 word, no reason or a case twice: one line, exit 1, nothing moved. A case with no line: keep-both.
  journal.jsonl  the apply's lines, each in one write, synced before the next rename: {"id", "state": "start" |
                 "done", "from", "to", "files", "steps", "paths", "at"}. A run cut short goes on from it: a done job is
                 skipped, a started one runs its renames again (each one done is skipped). A line of another shape (a
                 kill cut it short, a hand edit) is passed over wherever it stands, counted in one stderr line a run.
                 "missing": a job set_folders found in no records file it writes (named once; records.py check is the
                 way on), never under way again. A decisions.tsv, map.tsv or files.tsv that is no UTF-8 text: one line
                 naming it, exit 1, nothing moved.
  move.pending.json, move.done.json  the markers ({"date", "plugin", "map": the sha256 of map.tsv}); an earlier done
                 marker is renamed move.done-<its date>.json first.
Faults, each one line on stderr: a target that is there and is not the job's; a path too long; a file held open
(PermissionError: close what holds it, then run again); a rename the disk refuses (its error's class: run again); a
file the plan moved not at its place; the records' write refused at the end (its own line, exit 3 or 1: the folders
stay moved, run again writes the keys). A run again goes on where the journal says.
The tests' two hooks, read in hooks() alone: CENK_JOBS_FOLDERS_STOP=<n> stops the apply after its n-th job (exit 1),
<n>a after the first rename of the n-th; CENK_JOBS_FOLDERS_MAX_PATH=<n> takes n as the longest path allowed.
Example: `move_folders.py --env C:/t/m1/job-search.env`, then `--cases`, then `--apply --session local_ab12`.
"""
import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import appview as av  # noqa: E402
import cli  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import newlayout as nl  # noqa: E402
import recordlib  # noqa: E402
import sessions  # noqa: E402

SCRIPT = "move_folders.py"
STAGE_DIRS = ("not-applied",) + av.STAGES
MAP, FILES, LINKS, DECISIONS, JOURNAL = "map.tsv", "files.tsv", "links.tsv", "decisions.tsv", "journal.jsonl"
MAP_HEAD = "id\tkind\tfirst\tsecond\tto\tfiles\tbytes\tlongest path"
FILES_HEAD = "id\tpath\tin\tbytes\tsize first\tsize second"
LINKS_HEAD = "file\tline\told path"
WORDS = ("keep-first", "keep-second", "keep-both")
BY_RULE = {"overview.md", "company.md", "desktop.ini", "thumbs.db", ".ds_store"}  # the next build writes them
TEXT = (".md", ".txt", ".json", ".jsonl", ".tsv")
BIG = 5 * 1024 * 1024
GENERATED_NAMES = {"overview.md", "readme.md", "index.json"}  # the build's own files under APPLICATIONS_DIR
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
STEP_FOLDER = re.compile(r"\d\d ")  # build_app_folders.step_folder: "NN <date> <name>"
NOTHING = "nothing to move: {} jobs have their folder"
FROM_NOW = "new jobs get one fixed folder each from now on (build_app_folders.py makes it and writes its key)"


class Fault(Exception):
    """A fault of the apply: its one line; the exit code. shown: the line printed for a blocked job when the line
    itself names a file inside the person's folder (that name stays in map.tsv)."""

    def __init__(self, line, code=1, shown=None):
        super().__init__(line)
        self.line, self.code, self.shown = line, code, shown or line


def hooks():
    """The tests' two hooks (the module doc): (stop, the longest path allowed)."""
    try:
        longest = int(os.environ.get("CENK_JOBS_FOLDERS_MAX_PATH") or 0)
    except ValueError:
        longest = 0
    return os.environ.get("CENK_JOBS_FOLDERS_STOP", ""), longest if longest > 0 else av.MAX_PATH


def now():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def plugin_version():
    try:
        with open(os.path.join(HERE, "..", ".claude-plugin", "plugin.json"), encoding="utf-8-sig") as fh:
            return str(json.load(fh).get("version") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def cell(value):
    """A tsv cell: a tab or a line break in a name read as a space."""
    return re.sub(r"[\t\r\n]", " ", str(value))


# --- the folders --------------------------------------------------------------------------------------------------
def files_under(folder):
    """The files under a folder, relative with "/", sorted ([] for none)."""
    out = []
    for base, dirs, names in os.walk(folder):
        dirs.sort()
        out += [os.path.relpath(os.path.join(base, n), folder).replace(os.sep, "/") for n in names]
    return sorted(out)


def counted(folder):
    """(files, bytes) under a folder."""
    names = files_under(folder) if os.path.isdir(folder) else []
    # lstat: a link counts as itself (one whose file is gone too), as os.walk lists it
    return len(names), sum(os.lstat(os.path.join(folder, *n.split("/"))).st_size for n in names)


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def units(folder):
    """{unit: path} of a job folder: each file (at any depth), and each step folder at its top as one unit."""
    out = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name)
        if os.path.isdir(path) and STEP_FOLDER.match(name):
            out[name] = path
        elif os.path.isdir(path):
            out.update({f"{name}/{rel}": os.path.join(path, *rel.split("/")) for rel in files_under(path)})
        else:
            out[name] = path
    return out


def unit_print(path, read=True):
    """(size, digest, modified) of a unit: a file's, or a step folder's over its files' names and bytes. read False (a
    job of one folder, whose table is never compared): size and date only, no byte read, digest ""."""
    if not read:
        names = files_under(path) if os.path.isdir(path) and not os.path.islink(path) else [""]
        stats = [os.lstat(os.path.join(path, *n.split("/")) if n else path) for n in names]
        return sum(s.st_size for s in stats), "", max([s.st_mtime for s in stats] + [0.0])
    if not os.path.isdir(path) or os.path.islink(path):
        st = os.lstat(path)
        return st.st_size, digest_of_file(path), st.st_mtime
    h, size, when = hashlib.sha256(), 0, 0.0
    for rel in files_under(path):
        full = os.path.join(path, *rel.split("/"))
        st = os.lstat(full)
        size, when = size + st.st_size, max(when, st.st_mtime)
        h.update(rel.encode("utf-8") + b"\0" + digest_of_file(full).encode("utf-8") + b"\n")
    return size, "dir:" + h.hexdigest(), when


def digest_of_file(path):
    """A file's sha256; a link's (a file that is gone too) of the place it names: never followed."""
    if os.path.islink(path):
        return "link:" + hashlib.sha256(os.readlink(path).encode("utf-8", "replace")).hexdigest()
    return sha_file(path)


def stage_of(rel):
    """The stage a folder's _from- name gives: its stage folder, "kept" for a fixed folder at the root."""
    return rel.split("/")[0] if "/" in rel else "kept"


def free(name, taken):
    """name, else "<stem>-2<ext>", "-3", ...: the first one not in taken (case aside)."""
    stem, ext = os.path.splitext(name)
    n, found = 1, name
    while found.lower() in taken:
        n += 1
        found = f"{stem}-{n}{ext}"
    return found


class Scan:
    """The folders as they are now, for every job of the records; the plan of each job to move. The jobs the journal
    names as under way, or done with no key yet, are left out (going on)."""

    def __init__(self, env, journal):
        self.env, self.out = env, env.path("APPLICATIONS_DIR")
        self.st = jobstore.open(env)
        self.limit = av.folder_limit(self.out)
        self.rows, self.units, self.blocked, self.other_form, self.taken = [], {}, [], [], []
        self.counts = {"with id": 0, "unknown": 0, "noid": 0, "unread": 0, "have": 0, "files": 0}
        jobs = {}
        for company, row in self.st.pairs("all"):
            if row.get("id") and row["id"] not in jobs:
                jobs[row["id"]] = (company.get("name") if isinstance(company.get("name"), str) else "", row)
        self.jobs = jobs
        # Under way: a job whose last journal line is "start"; or "done" while its row (the records hold it) has no
        # valid key yet: the end's write gives it. A done id the records lack, or whose row holds a valid key, is
        # history.
        held = {i for i, line in journal.items() if line.get("state") == "start" or (
            line.get("state") == "done" and i in jobs and not av.valid_folder(i, jobs[i][1].get("folder")))}
        self.going = sorted(held)
        index, _ = av.load_index(self.out)
        stage_folders, roots = {}, {}
        for stage in STAGE_DIRS:
            base = os.path.join(self.out, stage)
            for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
                if not os.path.isdir(os.path.join(base, name)):
                    continue
                found = av.id_in(os.path.join(base, name, "overview.md"))
                if not found:
                    self.counts["noid"] += 1
                elif found == av.UNREAD:
                    self.counts["unread"] += 1
                elif found not in jobs:
                    self.counts["unknown"] += 1
                else:
                    self.counts["with id"] += 1
                    stage_folders.setdefault(found, []).append(f"{stage}/{name}")
        roots = av.root_folders(self.out)  # the find-again rule the build takes too (one implementation)
        # A job whose key set_folders could not write (its row in no records file it writes: "missing", named once):
        # its folder is moved; records.py check is the way on, not another run.
        lacking = {i for i, line in journal.items() if line.get("state") == "missing"}
        for job_id in sorted(jobs):
            if job_id not in held and job_id not in lacking:
                self.plan(job_id, stage_folders.get(job_id, []), roots.get(job_id, []), (index or {}).get(job_id))

    def plan(self, job_id, staged, rooted, entry):
        """A job's row of the map. rooted: its own folders at the root (av.root_folders): its key's, or one a build
        made or the person renamed."""
        employer, row = self.jobs[job_id]
        key = row.get("folder")
        valid = av.valid_folder(job_id, key)
        if "folder" in row and not valid:
            self.other_form.append(job_id)
        # A folder of its id at the root under another name than its key (the person renamed it): blocked below,
        # whether a build made the key's folder again or not.
        renamed = [n for n in rooted if n != key] if valid else []
        there = renamed[0] if renamed else key if valid and os.path.isdir(os.path.join(self.out, key)) else \
            (rooted[0] if rooted else "")
        if valid and there == key and not staged:
            self.counts["have"] += 1
            return
        if not staged and not there:
            return  # no folder: the build makes one
        to = key if valid else there or av.fixed_name(job_id, employer, av.title_for(self.st.full(row)), self.limit)
        own = [there] + [n for n in rooted if n != there] if there else []
        folders = own + self.order(job_id, staged, entry, row)
        first, second = folders[0], (folders[1] if len(folders) > 1 else "")
        files = byte_sum = 0
        for rel in folders:
            n, size = counted(os.path.join(self.out, *rel.split("/")))
            files, byte_sum = files + n, byte_sum + size
        self.counts["files"] += files
        kind, why, shown = ("in place" if not staged else "merge" if second else "move"), "", ""
        if renamed:
            # The script never renames a fixed folder (the owner's point 1): the person's to settle.
            why = "its fixed folder is not under its name; a folder of its id is at the root under another name"
        elif len(folders) > 2:
            why = f"{len(folders)} folders name it"
        elif not valid and not there and self.limit < len(job_id) + 12:
            why = f"APPLICATIONS_DIR's path leaves {self.limit} characters for the folder's name"
        elif not av.valid_folder(job_id, to):
            why = "its folder's name would not start with its id (an id that ends in a dot or a blank)"
        longest = 0
        if not why:
            try:
                plan_units, _, longest, _ = self.merge_plan(job_id, first, second, to, {})
            except Fault as fault:
                why, shown = fault.line, fault.shown
            else:
                if second:
                    self.units[job_id] = plan_units
        if why:
            kind = f"blocked: {why}"
            self.blocked.append((job_id, shown or why))
        elif os.path.lexists(os.path.join(self.out, to)) and to != there:
            self.taken.append(job_id)
        self.rows.append({"id": job_id, "kind": kind, "first": first, "second": second, "to": to, "files": files,
                          "bytes": byte_sum, "longest": longest})

    def order(self, job_id, staged, entry, row):
        """The stage folders of a job, the first first: the index's, else the one in the stage the records give."""
        named = str((entry or {}).get("folder", ""))
        want = stage_dir_of(self.st, row)
        return sorted(staged, key=lambda rel: (rel != named, rel.split("/")[0] != want, rel))

    def merge_plan(self, job_id, first, second, to, decisions):
        """(units {path: [in, bytes, size first, size second, date first, date second]}, the renames [[src, dst]]
        (a third item "rest": what is left of the second) relative to APPLICATIONS_DIR, the longest path a file gets,
        each file's path inside the target at the end) of a job; decisions {path: word}. A job of one folder reads no
        file's bytes (its table is never compared). Blocked (Fault): a path that is a file in one folder and holds files
        in the other; two paths, or a path and a folder of another, that differ only in case."""
        out = self.out
        first_path = os.path.join(out, *first.split("/"))
        a = units(first_path)
        b = units(os.path.join(out, *second.split("/"))) if second else {}
        table = {}
        for path in sorted(set(a) | set(b)):
            one = unit_print(a[path], bool(second)) if path in a else None
            two = unit_print(b[path]) if path in b else None
            where = "both" if one and two else "first" if one else "second"
            same = "-" if where != "both" else "same" if one[1] == two[1] else \
                "rule" if os.path.basename(path).lower() in BY_RULE else "other"
            table[path] = [where, same, one[0] if one else "-", two[0] if two else "-",
                           one[2] if one else 0, two[2] if two else 0]
        # A path that is a file in one folder and holds files in the other cannot be merged: blocked.
        for path in table:
            parent = path.rsplit("/", 1)[0] if "/" in path else ""
            while parent:
                if parent in table:
                    raise Fault(f"{parent} is a file in one folder and a folder in the other",
                                shown="a name is a file in one folder and a folder in the other (map.tsv)")
                parent = parent.rsplit("/", 1)[0] if "/" in parent else ""
        # Two names that differ only in case are one name on Windows and on Drive: a rename onto it would stop.
        seen = {}
        for path in table:
            parts = path.split("/")
            for n in range(1, len(parts) + 1):
                exact = "/".join(parts[:n])
                other = seen.setdefault(exact.casefold(), exact)
                if other != exact:
                    raise Fault(f"two names differ only in case: {other}, {exact}",
                                shown="two names differ only in case (map.tsv)")
        steps = [[first, to]] if first != to else []
        top = {n.lower() for n in os.listdir(first_path)} if os.path.isdir(first_path) else set()
        top |= {p.split("/")[0].lower() for p in table}
        names = {p.lower() for p in table}
        final = {}  # (side, a file's path in its folder) -> its path inside the target at the end, for the measure
        asides = {}

        def files_in(path, unit):
            return [unit + "/" + rel for rel in files_under(path)] if os.path.isdir(path) else [unit]

        def aside(side, rel):
            """The _from-<stage> folder inside the target for one folder's files: one a side, free (case aside)."""
            if side not in asides:
                asides[side] = free(f"_from-{stage_of(rel)}", top)
                top.add(asides[side].lower())
            return asides[side]

        for path, full in a.items():
            for f in files_in(full, path):
                final[("a", f)] = f
        stays = []
        for path, (where, same, *_rest) in sorted(table.items()):
            if where == "first":
                continue
            if where == "second":
                steps.append([f"{second}/{path}", f"{to}/{path}"])
                names.add(path.lower())
                top.add(path.split("/")[0].lower())
                for f in files_in(b[path], path):
                    final[("b", f)] = f
                continue
            word = "keep-first" if same in ("same", "rule") else decisions.get(path, "keep-both")
            if word == "keep-first":
                stays.append(path)
            elif word == "keep-second":
                x = aside("a", first)
                steps.append([f"{to}/{path}", f"{to}/{x}/{path}"])
                steps.append([f"{second}/{path}", f"{to}/{path}"])
                for f in files_in(a[path], path):
                    final[("a", f)] = f"{x}/{f}"
                for f in files_in(b[path], path):
                    final[("b", f)] = f
            else:  # keep-both
                parent, name = path.rsplit("/", 1) if "/" in path else ("", path)
                stem, ext = (name, "") if os.path.isdir(b[path]) else os.path.splitext(name)
                new = free((parent + "/" if parent else "") + f"{stem} (from {stage_of(second)}){ext}", names)
                names.add(new.lower())
                top.add(new.split("/")[0].lower())
                steps.append([f"{second}/{path}", f"{to}/{new}"])
                for f in files_in(b[path], path):
                    final[("b", f)] = new + f[len(path):]
        if second:
            x = aside("b", second)
            steps.append([second, f"{to}/{x}", "rest"])  # what is left of the second; removed when empty
            for path in stays:
                for f in files_in(b[path], path):
                    final[("b", f)] = f"{x}/{f}"
        root = os.path.abspath(os.path.join(out, to))
        longest = max([len(os.path.join(root, *p.split("/"))) for p in final.values()] + [len(root)])
        return table, steps, longest, sorted(final.values())


def stage_dir_of(st, row):
    """The stage folder the records give a job (appview.Records.stage's rule too): a sent one's PIPELINE stage,
    pending without one; an open one not-applied; "" for one ended before it was sent."""
    from trackerlib import ENDED_STATUS, pipeline_entry
    if row.get("status") == "submitted":
        stage = pipeline_entry(st.pipeline("all"), row["id"]).get("stage")
        return stage if stage in av.STAGES else "pending"
    return "" if row.get("status") in ENDED_STATUS else "not-applied"


# --- the files of the dry run -------------------------------------------------------------------------------------
def map_text(scan):
    lines = [MAP_HEAD] + ["\t".join(cell(r[k]) for k in ("id", "kind", "first", "second", "to", "files", "bytes",
                                                         "longest")) for r in scan.rows]
    return "\n".join(lines) + "\n"


def files_text(scan):
    lines = [FILES_HEAD]
    for job_id in sorted(scan.units):
        for path, (where, same, one, two, *_dates) in sorted(scan.units[job_id].items()):
            lines.append("\t".join(cell(x) for x in (job_id, path, where, same, one, two)))
    return "\n".join(lines) + "\n"


def cases(scan):
    """[(job id, path, files.tsv line number, size first, date first, size second, date second)] of the other bytes."""
    out, n = [], 1
    for job_id in sorted(scan.units):
        for path, (where, same, one, two, d1, d2) in sorted(scan.units[job_id].items()):
            n += 1
            if same == "other":
                out.append((job_id, path, n, one, day(d1), two, day(d2)))
    return out


def day(stamp):
    return datetime.date.fromtimestamp(stamp).isoformat() if stamp else "-"


def links(env, scan):
    """(rows [(file, line, old path)], files over 5 MB, files that cannot be read (held open, not on disk)): each
    line of a text file under JOB_SEARCH_HOME that names a folder the map moves (its "<stage>/<name>", either
    separator). The files not read are counted, never named."""
    olds = sorted({r[k] for r in scan.rows for k in ("first", "second")
                   if "/" in r[k] and not r["kind"].startswith("blocked")})
    if not olds:
        return [], 0, 0
    forms = [(old, (old, old.replace("/", "\\"))) for old in olds]
    stages = tuple(f"{s}/" for s in STAGE_DIRS) + tuple(f"{s}\\" for s in STAGE_DIRS)
    out_dir, own = os.path.normcase(os.path.abspath(scan.out)), os.path.normcase(av.move_dir(env))
    rows, big, unread = [], 0, 0
    for base, dirs, names in os.walk(env.home):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS
                         and os.path.normcase(os.path.abspath(os.path.join(base, d))) != own)
        here = os.path.normcase(os.path.abspath(base))
        inside = here == out_dir or here.startswith(out_dir + os.sep)
        for name in sorted(names):
            if not name.lower().endswith(TEXT) or (inside and name.lower() in GENERATED_NAMES):
                continue
            path = os.path.join(base, name)
            try:
                if os.path.getsize(path) > BIG:
                    big += 1
                    continue
                with open(path, encoding="utf-8-sig", errors="replace") as fh:
                    found = []
                    for n, text in enumerate(fh, 1):
                        if not any(s in text for s in stages):
                            continue
                        for old, both in forms:
                            if any(f in text for f in both):
                                found.append((os.path.relpath(path, env.home).replace(os.sep, "/"), n, old))
                rows += found
            except OSError:
                unread += 1
    return rows, big, unread


def links_text(rows):
    return "\n".join([LINKS_HEAD] + ["\t".join(cell(x) for x in row) for row in rows]) + "\n"


def counts_lines(scan, link_rows, big, unread=0):
    rows = scan.rows
    kinds = {k: [r for r in rows if r["kind"] == k] for k in ("move", "merge", "in place")}
    merged = sum((1 if r["first"] else 0) + (1 if r["second"] else 0) for r in kinds["merge"])
    others = sum(1 for r in cases(scan))
    files_linked = len({f for f, _, _ in link_rows})
    lines = [f"folders: {scan.counts['with id']} with a job id; jobs: move {len(kinds['move'])}, merge "
             f"{len(kinds['merge'])} ({merged} folders), blocked {len(scan.blocked)}, in place "
             f"{len(kinds['in place'])}; unknown id {scan.counts['unknown']} (stays); no job id {scan.counts['noid']} "
             f"(stay); files {scan.counts['files']}; other bytes {others}; links to old paths {len(link_rows)} in "
             f"{files_linked} files" + (f" ({big} over 5 MB not read)" if big else "")
             + (f" ({unread} not readable)" if unread else "")]
    lines.append(f"have their folder: {scan.counts['have']} jobs" + (
        f"; unreadable overview.md: {scan.counts['unread']} folders (stay)" if scan.counts["unread"] else ""))
    if scan.blocked:
        lines.append("blocked (left as they are): " + ", ".join(f"{i} ({why})" for i, why in scan.blocked))
    if scan.taken:
        lines.append("names taken (move each away before --apply): " + ", ".join(scan.taken))
    longest, allowed = max([r["longest"] for r in rows] + [0]), hooks()[1]
    too = [r["id"] for r in rows if r["longest"] > allowed and not r["kind"].startswith("blocked")]
    if too:
        lines.append(f"paths too long (over {allowed} characters): " + ", ".join(too))
    elif rows:
        lines.append(f"longest path: {longest} characters (at most {allowed})")
    if scan.other_form:
        lines.append(f"folder values of another form: {len(scan.other_form)} ({', '.join(scan.other_form)}): the "
                     "apply keeps each in its row's history")
    if scan.going:
        lines.append(f"going on: {len(scan.going)} jobs the journal names ({', '.join(scan.going[:20])})")
    return lines


# --- the journal and the markers ----------------------------------------------------------------------------------
def journal_of(env):
    """{id: its last journal line}. A line that is no journal line (a write cut by a kill, wherever it stands; bytes
    that are no UTF-8 text) is passed over and counted on stderr: safe, as each line is synced before the rename it
    covers (a cut "start" has no rename under it; a cut "done" makes its job play its "start" again, every rename
    skipped)."""
    path = os.path.join(av.move_dir(env), JOURNAL)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return {}
    out, broken = {}, 0
    for part in raw.split(b"\n"):
        if not part.strip():
            continue
        try:
            line = json.loads(part.decode("utf-8-sig"))
            if journal_fault(line):
                raise ValueError("not a journal line")
        except ValueError:  # UnicodeDecodeError too
            broken += 1
            continue
        out[line["id"]] = line
    if broken and path not in SAID:  # once a run: the line stays in the file after the run that cut it
        SAID.add(path)
        sys.stderr.write(f"move_folders: {recordlib.shown(env, path)}: {broken} line(s) that are no journal line (cut "
                         "short by an earlier run's stop, or edited) passed over\n")
    return out


SAID = set()  # the journals whose pass-over line this run printed


def journal_fault(line):
    """True for a line of another shape than this script writes (a hand edit; a line cut short is no JSON): an object
    with a text id and a state of its own: start (from, to, files, steps), done (to), missing (to)."""
    if not isinstance(line, dict) or not isinstance(line.get("id"), str) or not isinstance(line.get("to"), str):
        return True
    if line.get("state") == "start":
        return not (isinstance(line.get("steps"), list) and all(isinstance(s, list) and len(s) >= 2
                                                                  and all(isinstance(x, str) for x in s[:2])
                                                                  for s in line["steps"])
                    and isinstance(line.get("from"), list) and isinstance(line.get("files"), int))
    return line.get("state") not in ("done", "missing")


def note(env, line):
    """One journal line, appended in one write (its bytes made first) and synced before the next rename; after a
    line a kill cut short, on a line of its own."""
    path = os.path.join(av.move_dir(env), JOURNAL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    gap = False
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            if fh.tell():
                fh.seek(-1, 2)
                gap = fh.read(1) != b"\n"
    except FileNotFoundError:
        pass
    data = (("\n" if gap else "") + json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
    try:
        done = os.write(fd, data)
        if done != len(data):  # a disk that took part of it: the next read passes over the cut line
            raise OSError(f"{done} of {len(data)} bytes written")
        os.fsync(fd)
    finally:
        os.close(fd)


def take_lock(env, sid):
    """The coordinator's lock taken or refreshed (sessions.lock); another coordinator's fresh lock: its one line."""
    with contextlib.redirect_stdout(io.StringIO()) as said:
        code = sessions.lock(env, sid, True)
    if code:
        sys.exit("move_folders: " + said.getvalue().strip())


def read_text(path, env=None):
    """A file of the move's folder as text; None when there is none; one that is no UTF-8 text (a reason saved in
    another code page): one line naming it, exit 1, nothing moved."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        return None
    except UnicodeDecodeError:
        where = recordlib.shown(env, path) if env is not None else os.path.basename(path)
        sys.exit(f"move_folders: {where} is not UTF-8 text: save it as UTF-8, then run again; nothing moved")


# --- the decisions ------------------------------------------------------------------------------------------------
def decisions_of(env, scan, journal):
    """{id: {path: word}} from decisions.tsv; a line that names no case, another word, no reason or a case twice:
    one line, exit 1. A line of a job the journal names (moved, or under way: its renames are in the journal) and no
    case of the map names is passed over: it was applied."""
    path = os.path.join(av.move_dir(env), DECISIONS)
    text = read_text(path, env)
    if text is None:
        return {}
    known = {(c[0], c[1]) for c in cases(scan)}
    mapped = {r["id"] for r in scan.rows}
    out, seen = {}, {}
    for n, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        parts = raw.split("\t")
        if parts[0] in journal and parts[0] not in mapped:
            continue
        where = f"move_folders: {DECISIONS} line {n}"
        if len(parts) < 3 or (parts[0], parts[1]) not in known:
            sys.exit(f"{where} names no case of the map: fix or remove it; nothing moved")
        if parts[2] not in WORDS:
            sys.exit(f"{where}: its word is not keep-first, keep-second or keep-both: fix it; nothing moved")
        if len(parts) < 4 or not parts[3].strip():
            sys.exit(f"{where} gives no reason: add it after a tab; nothing moved")
        if (parts[0], parts[1]) in seen:
            sys.exit(f"{where} names a case line {seen[(parts[0], parts[1])]} names too: keep one; nothing moved")
        seen[(parts[0], parts[1])] = n
        out.setdefault(parts[0], {})[parts[1]] = parts[2]
    return out


# --- the commands -------------------------------------------------------------------------------------------------
def dry_run(env):
    journal = journal_of(env)
    scan = Scan(env, journal)
    link_rows, big, unread = links(env, scan)
    folder = av.move_dir(env)
    os.makedirs(folder, exist_ok=True)
    for name, text in ((MAP, map_text(scan)), (FILES, files_text(scan)), (LINKS, links_text(link_rows))):
        recordlib.write_file(os.path.join(folder, name), text)
    for line in counts_lines(scan, link_rows, big, unread):
        print(line)
    print(f"written: {recordlib.shown(env, folder)}/ {MAP}, {FILES}, {LINKS} (names stay in the files)")
    movable = [r for r in scan.rows if not r["kind"].startswith("blocked")]
    if not movable and not scan.going:
        print(NOTHING.format(scan.counts["have"]))
    else:
        print("next: show the person these counts; --cases for the other bytes, decided in decisions.tsv; then "
              "--apply --session <id> on their yes, after a backup and with the sync paused (references/migrate.md)")
    return 0


def show_cases(env):
    scan = Scan(env, journal_of(env))
    if read_text(os.path.join(av.move_dir(env), FILES), env) != files_text(scan):
        sys.exit(f"move_folders: {FILES} is not the folders as they are now: run the dry run again")
    found = cases(scan)
    print(f"cases: {len(found)} (a file in both folders of a job, with other bytes; decisions.tsv: id, path, "
          "keep-first | keep-second | keep-both, reason; none: keep-both)")
    for n, (job_id, _, line, one, d1, two, d2) in enumerate(found, 1):
        print(f"case {n}: {job_id} {FILES} line {line}: first {one} bytes, {d1}; second {two} bytes, {d2}")
    return 0


def apply(env, sid):
    try:
        return run_apply(env, sid)
    except Fault as fault:
        sys.stderr.write(f"move_folders: {fault.line}\n")
        return fault.code


def run_apply(env, sid):
    stop, allowed = hooks()
    folder = av.move_dir(env)
    pending, done_marker = av.move_marker(env, "pending"), av.move_marker(env, "done")
    journal = journal_of(env)
    scan = Scan(env, journal)
    out = scan.out
    starts = [i for i in scan.going if journal[i].get("state") == "start"]
    keyless = [i for i in scan.going if journal[i].get("state") == "done"]
    movable = [r for r in scan.rows if not r["kind"].startswith("blocked")]
    if not movable and not starts and not keyless:
        if os.path.isfile(done_marker) and not os.path.isfile(pending):
            print(NOTHING.format(scan.counts["have"]))
            left_lines(scan)
            return 0
        first_time = not os.path.isfile(done_marker)
        take_lock(env, sid)  # before the first write; a fault before it changed nothing
        if not os.path.isfile(pending):
            recordlib.write_file(pending, nl.text(marker_data(folder)))
        finish(env, pending, done_marker)
        print(NOTHING.format(scan.counts["have"]))
        if first_time:
            print(FROM_NOW)
        left_lines(scan)
        return 0
    decisions = decisions_of(env, scan, journal)
    # The map made again equals the dry run's (the jobs the journal names left out on both sides).
    held_map, held_files = read_text(os.path.join(folder, MAP), env), read_text(os.path.join(folder, FILES), env)
    if held_map is None or held_files is None:
        raise Fault("no dry run here (map.tsv, files.tsv): run it first; nothing moved")
    going = set(scan.going)
    for now_text, then_text in ((map_text(scan), held_map), (files_text(scan), held_files)):
        now_rows = {ln for ln in now_text.splitlines()[1:] if ln.split("\t")[0] not in going}
        then_rows = {ln for ln in then_text.splitlines()[1:] if ln.split("\t")[0] not in going}
        if now_rows != then_rows:
            ids = sorted({ln.split("\t")[0] for ln in now_rows ^ then_rows})
            raise Fault(f"the folders changed since the dry run ({', '.join(ids[:5])}): run the dry run again; "
                        "nothing moved")
    for row in movable:
        if row["id"] in scan.taken:
            raise Fault(f"{row['id']}: its new folder's name is taken by a folder that is not this job's (map.tsv "
                        "names it): move it away; nothing moved")
    names = {}
    for row in movable:
        if row["to"].lower() in names:
            raise Fault(f"{row['id']}: its folder's name is {names[row['to'].lower()]}'s too (case aside): nothing "
                        "moved")
        names[row["to"].lower()] = row["id"]
    plans = [(job_id, journal[job_id]) for job_id in starts]  # (id, its journal line "start")
    for row in movable:
        if row["id"] in going:
            continue
        _, steps, longest, paths = scan.merge_plan(row["id"], row["first"], row["second"], row["to"],
                                                   decisions.get(row["id"], {}))
        if max(longest, row["longest"]) > allowed:
            raise Fault(f"{row['id']}: a path of {max(longest, row['longest'])} characters: shorten APPLICATIONS_DIR "
                        "or the title; nothing moved")
        plans.append((row["id"], {"id": row["id"], "state": "start", "from": [x for x in (row["first"],
                                                                                         row["second"]) if x],
                                  "to": row["to"], "files": row["files"], "steps": steps, "paths": paths}))
    plans.sort(key=lambda p: p[0])
    take_lock(env, sid)  # every check passed: the coordinator's lock before the first write
    if not os.path.isfile(pending):
        recordlib.write_file(pending, nl.text(marker_data(folder)))
    moved = {"move": 0, "merge": 0, "in place": 0}
    before = after = 0
    for n, (job_id, line) in enumerate(plans, 1):
        if job_id not in starts:
            line = dict(line, at=now())
            note(env, line)
        run_steps(out, job_id, line["steps"], stop == f"{n}a")
        # Every file the plan moves is at its place; a file under the target the plan does not know (a desktop.ini,
        # one the person saved meanwhile) stops nothing: it is counted.
        target = os.path.join(out, line["to"])
        count = counted(target)[0]
        paths = line.get("paths")
        missing = [p for p in paths if not os.path.lexists(os.path.join(target, *p.split("/")))] \
            if isinstance(paths, list) else []
        if missing or count < line["files"]:
            raise Fault(f"{job_id}: {line['files']} files before, {count} after ({len(missing)} not where the move put "
                        "them): stopped; nothing more moved")
        if count > line["files"]:
            print(f"{job_id}: {count - line['files']} file(s) under its folder the move did not bring: left as they are")
        note(env, {"id": job_id, "state": "done", "from": line["from"], "to": line["to"], "files": count, "at": now()})
        before, after = before + line["files"], after + count
        kind = "merge" if len(line["from"]) > 1 else "in place" if not line["steps"] else "move"
        moved[kind] += 1
        if stop == str(n):
            raise Fault(f"stopped after job {n} ({job_id}; CENK_JOBS_FOLDERS_STOP)")
    # The keys of every job done (this run's and a cut run's) whose row holds no valid key yet.
    keys = {i: line["to"] for i, line in journal_of(env).items() if line.get("state") == "done"
            and i in scan.jobs and not av.valid_folder(i, scan.jobs[i][1].get("folder"))}
    try:
        wrote = jobstore.set_folders(env, keys, SCRIPT) if keys else {}
    except SystemExit as fault:
        code = fault.code if isinstance(fault.code, int) else 1
        why = fault.code if isinstance(fault.code, str) else "STALE: another session wrote the records" \
            if code == recordlib.STALE_EXIT else f"exit {code}"
        raise Fault(f"folder keys not written ({why}): the folders stay moved; run again: it writes the keys", code)
    first_time = not os.path.isfile(done_marker)
    finish(env, pending, done_marker)
    live, archived = wrote.get("live") or [], wrote.get("archived") or []
    print(f"folders: moved {moved['move']}, merged {moved['merge']}, in place {moved['in place']}; files {before} "
          f"before, {after} after; folder keys {len(live) + len(archived)} ({len(archived)} archived)")
    if wrote.get("missing"):
        for job_id in wrote["missing"]:  # named once: no later run takes it for under way
            note(env, {"id": job_id, "state": "missing", "to": keys[job_id], "at": now()})
        print(f"folder keys not written, the records lack the job: {', '.join(wrote['missing'])}")
    if wrote.get("history"):
        print(f"folder values of another form kept in each row's history: {', '.join(wrote['history'])}")
    if first_time:
        print(FROM_NOW)
    left_lines(scan)  # last: one line a blocked job
    return 0


def left_lines(scan):
    for job_id, why in scan.blocked:
        print(f"left: {job_id} blocked: {why}")


def marker_data(folder):
    """The pending marker's content (its folder made first)."""
    os.makedirs(folder, exist_ok=True)
    raw = None
    try:
        with open(os.path.join(folder, MAP), "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        pass
    return {"date": datetime.date.today().isoformat(), "plugin": plugin_version(),
            "map": hashlib.sha256(raw).hexdigest() if raw is not None else ""}


def finish(env, pending, done_marker):
    """The pending marker renamed move.done.json; an earlier done marker renamed move.done-<its date>.json first."""
    if os.path.isfile(done_marker):
        try:
            with open(done_marker, encoding="utf-8-sig") as fh:
                when = str(json.load(fh).get("date") or "")
        except (OSError, ValueError, AttributeError):
            when = ""
        aside = free(f"move.done-{re.sub(r'[^0-9-]', '', when) or 'earlier'}.json",
                     {n.lower() for n in os.listdir(os.path.dirname(done_marker))})
        rename(done_marker, os.path.join(os.path.dirname(done_marker), aside), "the move's done marker")
    rename(pending, done_marker, "the move's pending marker")


def rename(src, dst, what):
    if os.path.lexists(dst):
        raise Fault(f"{what}: {os.path.basename(dst)} is there: nothing renamed onto it")
    try:
        os.rename(src, dst)
    except OSError as problem:
        raise Fault(f"{what} not renamed ({type(problem).__name__}): run again")


def run_steps(out, job_id, steps, stop_after_first):
    """A job's renames in order, each one done before (its source gone, its target there) skipped; a rename onto a
    name that exists, or of a source that is gone: a Fault (one line). Returns the count of renames made; the hook
    (stop_after_first) raises its Fault after the first."""
    full = [(os.path.join(out, *step[0].split("/")), os.path.join(out, *step[1].split("/")), step[0], step[1],
             len(step) > 2) for step in steps]
    done = [False] * len(full)
    later = set()  # the targets of the steps after this one that are done: a source a later step filled again
    for i in range(len(full) - 1, -1, -1):
        src, dst, _, _, rest = full[i]
        if rest and not os.path.lexists(src):
            done[i] = True  # what was left of the second: renamed, or removed when empty
        elif os.path.lexists(dst) and (not os.path.lexists(src) or os.path.normcase(src) in later):
            done[i] = True
        if done[i]:
            later.add(os.path.normcase(dst))
    made = 0
    for i, (src, dst, _, _, rest) in enumerate(full):
        if done[i]:
            continue
        if any(done[i + 1:]):
            raise Fault(f"{job_id}: its folders are not as its journal's renames left them: nothing more moved")
        if rest and os.path.isdir(src) and not os.listdir(src):
            os.rmdir(src)  # what is left of the second is nothing: an empty folder, removed (no file in it)
            continue
        if os.path.lexists(dst):
            raise Fault(f"{job_id}: the target of its rename {i + 1} is there (journal.jsonl names it): no rename "
                        "onto it; nothing more moved")
        if not os.path.lexists(src):
            raise Fault(f"{job_id}: the source of its rename {i + 1} is not there (journal.jsonl names it): nothing "
                        "more moved")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            os.rename(src, dst)
        except PermissionError:
            raise Fault(f"{job_id}: its rename {i + 1} not made (PermissionError): close what holds it, then run "
                        "again")
        except OSError as problem:
            raise Fault(f"{job_id}: its rename {i + 1} not made ({type(problem).__name__}): run again")
        made += 1
        if stop_after_first and made == 1:
            raise Fault(f"stopped after the first rename of {job_id} (CENK_JOBS_FOLDERS_STOP)")
    return made


def safe_path(env, path):
    """A path for a fault line: recordlib.shown(); one inside APPLICATIONS_DIR as "APPLICATIONS_DIR/ (a file or
    folder)": its name may hold an employer, a title or a posted pay."""
    try:
        out = env.path("APPLICATIONS_DIR")
    except (SystemExit, KeyError, TypeError, ValueError):
        out = ""
    if out:
        try:
            rel = os.path.relpath(os.path.abspath(path), os.path.abspath(out))
        except ValueError:  # another drive
            rel = ".."
        if rel != "." and not rel.startswith(".."):
            return "APPLICATIONS_DIR/ (a file or folder)"
    return recordlib.shown(env, path)


def main():
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console: UTF-8, never a fault mid-command
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cli.helped(__doc__, __file__)
    args, values, rest, i = sys.argv[1:], {}, [], 0
    while i < len(args):
        if args[i] in ("--env", "--session"):
            if i + 1 >= len(args):
                sys.exit(cli.usage(__doc__, __file__))
            values[args[i]] = args[i + 1]
            i += 2
            continue
        rest.append(args[i])
        i += 1
    if any(a not in ("--apply", "--cases") for a in rest) or ("--apply" in rest and "--cases" in rest):
        sys.exit(cli.usage(__doc__, __file__))
    if not values.get("--env"):
        sys.exit("move_folders: --env <job-search.env> is needed: this script never takes JOB_SEARCH_ENV")
    path = os.path.abspath(values["--env"])
    if os.path.isdir(path):
        path = os.path.join(path, jsenv.ENV_NAME)
    if not os.path.isfile(path):
        sys.exit(f"move_folders: no {jsenv.ENV_NAME} at {path}")
    env = jsenv.Env(path)
    if jobstore.layout_of(env) != "new":
        sys.exit("move_folders: the records are in the old layout: migrate_records.py first")
    if "--session" in values and "--apply" not in rest:
        sys.exit(cli.usage(__doc__, __file__))
    try:
        if "--apply" in rest:
            if not values.get("--session"):
                sys.exit("move_folders: --apply needs --session <the coordinator's session id> (it takes the "
                         "coordinator's lock)")
            sys.exit(apply(env, values["--session"]))
        sys.exit(show_cases(env) if "--cases" in rest else dry_run(env))
    except OSError as problem:
        where = safe_path(env, problem.filename) if isinstance(problem.filename, str) else "a file"
        sys.exit(f"move_folders: {where} could not be read or written ({type(problem).__name__}): nothing is lost; "
                 "close what holds it, then run the same command again")


if __name__ == "__main__":
    main()
