"""Narrow reads of the records (a library): what a session needs of a job, a batch or a list, in a few lines.

track.py (show, get, list --open, queue) and records.py (show, q) print these; every function here only reads.
One call answers one question, so no session opens a record file or prints a whole row to find one field.
"""
import collections
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appview  # noqa: E402
import choices  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import loginlib  # noqa: E402
import recordlib  # noqa: E402
from trackerlib import (ENDED_STAGE, ENDED_STATUS, ISO_DATE, JOB_DETAIL_KEYS, is_sent, login_of,  # noqa: E402
                        is_to_send, open_needs, pipeline_entry, site_key, step_closed, waits_on_person)

OK_LOGIN = ("connected", "signed-in")
ORDER = {"high": 0, "normal": 1, "long-shot": 2, "weak": 3}
FIELDS = ("pipeline", "todo", "login", "folder")  # what get() works out, beside the row's own keys
LIMIT = 30  # lines a list prints before its count


def read(env, key, default):
    return read_file(env, env.path(key), default)


def read_file(env, path, default):
    """A record file's JSON, a BOM read away; default for no file; one that is there and cannot be read or is no JSON
    ends in one line, exit 1 (0.81.0: before, the default, so such a file read as one with no rows)."""
    raw = jobstore.raw_of(env, path)
    return default if raw is None else jobstore.parsed(env, path, raw)


def first_by_id(rows):
    """{id: row}, the first row of an id on two (0.81.0: the last before), as Store.job and the export take it."""
    out = {}
    for j in rows:
        out.setdefault(j["id"], j)
    return out


def cut(text, n):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


class Records:
    """The record files, each read once and never written: the tracker's rows as they stand (a split row without
    its detail), PIPELINE, the logins and the questions."""

    def __init__(self, env):
        self.env = env
        self.st = jobstore.open(env, read="lenient", missing={"tracker": {"jobs": []}})
        self.tracker = self.st.tracker()
        # The live jobs and their PIPELINE entries (0.78.0): queue, list --open, get and q waiting, steps and stale
        # open no archive file; the archived jobs' rows (jobs, by_id, pipeline) are read at their first use, and
        # counts, q outcomes and q employer take them from the index alone (archived). On the old layout both are
        # every job.
        # A row with no id (one added by hand) is passed over: records.py check names it (0.81.0: a KeyError before).
        self.live = [j for j in self.st.jobs() if j.get("id")]
        self.live_by_id = first_by_id(self.live)
        self.live_pipeline = self.st.pipeline()
        self._jobs = self._by_id = self._pipeline = None
        # Through loginlib (either version of the file); a missing file gives no rows, a broken one its line.
        self.logins = loginlib.rows_of(env, read(env, "LOGINS", {}) if env.get("LOGINS") else {}, None,
                                      self.st.jobs("live")) or []
        # The file every other reader takes: QUESTIONS, else apply/questions.json (0.81.0: none without the key).
        held = read_file(env, recordlib.path(env, "questions"), {})
        self.questions = (held.get("questions") if isinstance(held, dict) else None) or {}
        self._folders = None

    @property
    def jobs(self):
        if self._jobs is None:
            self._jobs = [j for j in self.st.jobs("all") if j.get("id")]
        return self._jobs

    @property
    def by_id(self):
        if self._by_id is None:
            self._by_id = first_by_id(self.jobs)
        return self._by_id

    @property
    def pipeline(self):
        if self._pipeline is None:
            self._pipeline = self.st.pipeline("all")
        return self._pipeline

    def archived(self):
        """The archived jobs' known() dicts (the index alone); none on the old layout."""
        return self.st.archived()

    def entry(self, job_id):
        """The job's PIPELINE entry: a live job's from the live entries, an archived one's from its line."""
        return pipeline_entry(self.live_pipeline if job_id in self.live_by_id else self.pipeline, job_id)

    def job(self, job_id):
        if job_id in self.live_by_id:
            return self.live_by_id[job_id]
        row = self.st.job(job_id)  # an archived job: its month file alone, by the index
        if row is None:
            sys.exit(f"no job {job_id} in "
                     f"{self.env.path('TRACKER') if self.st.layout == 'old' else jobstore.jobs_path(self.env)}")
        return row

    def full(self, job):
        """The row with its detail merged in (one file read for a split row)."""
        return self.st.full(job)

    def grade(self, job):
        return job.get("grade") or (job.get("prep") or {}).get("grade") or "-"

    def over(self, job):
        """True when the job is ended: before it was sent (its status), or after (its PIPELINE stage)."""
        return job.get("status") in ENDED_STATUS or self.entry(job["id"]).get("stage") in ENDED_STAGE

    def next_step(self, job_id):
        """(name, date) of the job's next open hiring step, the earliest; ("", "") when it has none."""
        steps = [s for s in self.entry(job_id).get("steps") or []
                 if isinstance(s, dict) and not step_closed(s)]
        steps.sort(key=lambda s: str(s.get("date") or s.get("due") or "9999"))
        return (str(steps[0].get("name") or ""), str(steps[0].get("date") or steps[0].get("due") or "")) \
            if steps else ("", "")

    def pipeline_text(self, job):
        """"<stage>, next <step> <date>"; the stage is "pending" for a sent job with no entry; "-" for one not sent."""
        entry = self.entry(job["id"])
        if not entry and job.get("status") != "submitted":
            return "-"
        name, date = self.next_step(job["id"])
        return (entry.get("stage") or "pending") + (f", next {name} {date}".rstrip() if name else "")

    def login(self, job):
        """(site, state) of the sign-in the job's form needs; ("", "") when it needs none or names none."""
        site = login_of(job)
        if not site:
            return "", ""
        key = site_key({"id": site})
        row = next((r for r in self.logins if r.get("id") == site), None) \
            or (loginlib.find(self.logins, site) if loginlib.version_of(self.logins) == 2 else None) \
            or next((r for r in self.logins if r.get("kind") == "site" and site_key(r) == key), None)
        return site, (row or {}).get("status") or "no row"

    def login_text(self, job):
        """"<site> <state>" of the job's sign-in; "-" when its form needs none or the logins hold no row for it."""
        site, state = self.login(job)
        return f"{site} {state}" if site and state != "no row" else "-"

    def todo_text(self, job):
        todo = [t for t in job.get("todo") or [] if isinstance(t, dict)]
        return f"{len(todo)} ({', '.join(sorted({str(t.get('kind') or 'todo') for t in todo}))})" if todo else "0"

    def open_questions(self, job_id):
        return [qid for qid, q in self.questions.items()
                if isinstance(q, dict) and q.get("status") == "open" and job_id in (q.get("jobs") or [])]

    def moving(self, script="folder", what="none given"):
        """The one line while a folder move is under way (appview.move_under_way), "" else and on the old layout."""
        return appview.move_under_way(self.env, script, what) if self.st.layout == "new" else ""

    def folder(self, job_id):
        """The job's application folder: its fixed one (its row's "folder", 0.87.0: appview.fixed) as a full path ("" when
        that folder is gone), else from the "Job id" line of its overview.md; "" when none is built, and while a folder
        move is under way (moving): its folders are about to be merged."""
        if self.moving():
            return ""
        root = self.env.path("APPLICATIONS_DIR") if self.env.get("APPLICATIONS_DIR") else ""
        row = self.live_by_id.get(job_id) or (self.st.job(job_id) if root and self.st.layout == "new" else None)
        if root and row is not None and appview.keyed(row, self.st.layout):
            # Its fixed folder, or none when it is gone: never a stage folder in its place (the build makes it).
            return appview.fixed(root, row, self.st.layout).replace("\\", "/")
        if self._folders is None:
            import fetch_jd
            self._folders = fetch_jd.folders(root) if root and os.path.isdir(root) else {}
        return str(self._folders.get(job_id, "")).replace("\\", "/")


def state(rec, limit=1500):
    """The coordinator's hand-off, from the records alone, at most `limit` characters: what waits on the person, the
    next dated steps with employers, the open sessions. A list that does not fit ends with its count and the command
    that prints all of it."""
    waiting = q(rec, "waiting")
    steps = q(rec, "steps")
    # A sessions record that is there and broken is said in the list's place (0.83.0: it read as no open session).
    fault, file = "", recordlib.path(rec.env, "sessions")
    try:
        held = recordlib.load(rec.env, "sessions", {})[0].get("sessions") or []
        if not isinstance(held, list):
            raise recordlib.NotObject(f"its sessions is {recordlib.type_name(held)}, not a list")
    except ValueError as problem:
        held, fault = [], recordlib.broken(rec.env, file, problem)
    except OSError as problem:
        held, fault = [], f"{recordlib.shown(rec.env, file)} is not readable ({problem.strerror})"
    sessions = [s for s in held if isinstance(s, dict) and s.get("state") != "done"]
    parts = [(f"Waits on the person ({len(waiting)}; records.py q waiting):",
              [(lambda c: f"- {c[0]} {c[4]}: {c[1]} ({c[2] if c[2] != '-' else c[3]})")(row.split("\t"))
               for row in waiting]),
             (f"Next steps with employers ({len(steps)}; records.py q steps):",
              [(lambda c: f"- {c[0]}{'' if c[1] == '-' else ' ' + c[1]} {c[2]} {c[3]}: {c[4]}")(row.split("\t"))
               for row in steps]),
             (f"Open sessions ({len(sessions)}; sessions.py show):",
              [f"- {s.get('name') or s.get('id')}: {s.get('state') or 'ready'}"
               + (f", {cut(s.get('waits'), 60)}" if s.get("waits") else "") for s in sessions]
              + ([f"- {fault}"] if fault else []))]
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# Job search coordinator: state from the records, {stamp}"]
    # Each list gets a share of the room; what a short list leaves goes to the longer ones.
    left = limit - len(lines[0]) - 1 - sum(len(head) + 1 for head, _ in parts) - 16 * len(parts)
    need = [sum(len(r) + 1 for r in rows) for _, rows in parts]
    room = [0] * len(parts)
    for n, i in enumerate(sorted(range(len(parts)), key=lambda i: need[i])):
        room[i] = min(need[i], left // (len(parts) - n))
        left -= room[i]
    for (head, rows), fits in zip(parts, room):
        lines.append(head)
        used = 0
        for n, row in enumerate(rows):
            if used + len(row) + 1 > fits:  # 16 characters a list are kept free for this line
                lines.append(f"- +{len(rows) - n} more")
                break
            lines.append(row)
            used += len(row) + 1
    return "\n".join(lines)


def summary(job):
    """The row without its detail (prep, history, earlier), whatever the tracker's shape."""
    return {k: v for k, v in job.items() if k not in JOB_DETAIL_KEYS}


def get(rec, job, fields):
    """One line, "field=value | field=value": a row's own key, or pipeline, todo, login, folder."""
    known = sorted(set(summary(job)) | set(FIELDS))
    unknown = [f for f in fields if f not in known]
    if unknown:
        sys.exit(f"no field {', '.join(unknown)} on {job['id']}: one of {', '.join(known)}")
    worked = {"pipeline": lambda: rec.pipeline_text(job), "todo": lambda: rec.todo_text(job),
              "login": lambda: rec.login_text(job), "folder": lambda: rec.folder(job["id"]) or "-"}

    def value(field):
        # The worked value first (0.81.0): a row's own todo list or login site is no "count and kinds" or "state";
        # folder: the row's own when it has one, unless it names the job's fixed folder (0.87.0): then its path.
        if field in worked and (field != "folder" or field not in job or (
                rec.st.layout == "new" and appview.valid_folder(job.get("id"), job.get("folder")))):
            return worked[field]()
        v = job[field]
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    line = " | ".join(f"{f}={value(f)}" for f in fields)
    if "folder" in fields and rec.moving():  # 0.87.0: a folder move under way: no folder given, one line says why
        sys.stderr.write(rec.moving("track.py", "no folder given") + "\n")
    return line


def context(rec, job_id):
    """What a session needs before it acts on a job, at most 8 lines: the row, its apply link, its hiring process,
    its to-dos, its sign-in, its open questions, its folder, its CV and letter. A line with nothing to say is left
    out."""
    row = rec.job(job_id)
    job = rec.full(row)
    prep = job.get("prep") or {}
    lines = [" | ".join((job_id, str(job.get("status") or ""), rec.grade(job), str(job.get("company") or ""),
                         cut(job.get("title") or prep.get("title"), 60)))]
    # The job's own apply link first, then the prepared one (0.81.0), as flat_jobs and the dashboard take it. A flat
    # {jobs} row's apply_url falls back to its url (flat_jobs): that one is no own link.
    own = job.get("apply_url") if job.get("apply_url") != job.get("url") else ""
    link = own or prep.get("apply_url") or job.get("url")
    if link:
        lines.append(f"apply: {link}")
    if rec.pipeline_text(job) != "-":
        lines.append("pipeline: " + rec.pipeline_text(job))
    todo = [t for t in job.get("todo") or [] if isinstance(t, dict)]
    for n, t in enumerate(todo[:2]):
        more = f" (+{len(todo) - 2} more: track.py todo {job_id} list)" if n == 1 and len(todo) > 2 else ""
        lines.append(f"todo: {t.get('kind') or 'todo'} {cut(t.get('text'), 80)}{more}")
    if rec.login_text(job) != "-":
        lines.append("login: " + rec.login_text(job))
    if rec.open_questions(job_id):
        lines.append("questions: " + ", ".join(rec.open_questions(job_id)))
    if rec.moving():  # 0.87.0: a folder move under way: no folder given, so nothing is written into one to be merged
        lines.append(rec.moving())
    elif rec.folder(job_id):
        lines.append("folder: " + rec.folder(job_id))
    cv = job.get("cv") or prep.get("cv_pdf") or ""
    variant = prep.get("variant") or os.path.basename(str(cv).replace("\\", "/")) or "-"
    letter = str(job.get("letter") or prep.get("letter_pdf") or "").strip()
    # The cv line is kept: the cut takes the line before it (0.81.0: the ninth line, always the cv one, was cut).
    return lines[:7] + [f"cv: {variant} | letter: {'yes' if letter and letter.lower() != 'none' else 'none'}"]


def open_rows(rec, employer=None):
    """The jobs that are not ended, or one employer's rows (ended ones too): [(id, status, grade, employer, title)]."""
    wanted = employer or None
    # One employer by el.same (0.81.1): a part in brackets alone never joins two ("Acme (agency)", "Beta (agency)").
    return [(j["id"], str(j.get("status") or ""), rec.grade(j), str(j.get("company") or ""), cut(j.get("title"), 50))
            for j in (rec.live if wanted is None else rec.live + rec.archived())  # 0.78.0: the index's too
            if (wanted is not None and el.same(str(j.get("company") or ""), wanted))
            or (wanted is None and not rec.over(j))]


def counts(rec):
    """Status -> rows, in the tracker's own order of statuses met."""
    return collections.Counter(str(j.get("status") or "") for j in rec.live + rec.archived())


def queue(rec):
    """(lines, held, all_weak): the fits not sent yet in the apply order's three rounds (RULES.md, "Apply order"):
    1 needs nothing from the person, 2 needs a sign-in first, 3 needs the person beyond that (an open point of its
    preparation, a code, a CAPTCHA, a decision). In a round the best grade first, then the id. Long-shots and weak
    fits beyond
    today's room (LONG_SHOTS_PER_DAY, WEAK_PER_DAY), the roles of an employer at its application limit and a to-apply
    job whose fit says no apply (0.68.0) are held."""
    env = rec.env
    today = datetime.date.today().isoformat()
    room = dict(zip(("long-shot", "weak"), choices.per_day(env)))
    for j in rec.live:
        if j.get("status") == "submitted" and j.get("applied") == today and rec.grade(j) in room:
            room[rec.grade(j)] -= 1
    reached, uncounted = {}, []
    if env.get("EMPLOYER_CHECKS"):
        try:  # the index read alone: a fault of the employer records ends the queue as before
            archived = rec.archived()
        except SystemExit as fault:
            # The archive's index cannot be read (0.78.0): an employer with a stated limit cannot be counted, so its
            # waiting jobs are held; the fault's own line once, on stderr; the other jobs go on.
            print(fault.code, file=sys.stderr)
            archived = []
            uncounted = [name for name, entry in (el.checks_file(env).get("employers") or {}).items()
                         if isinstance(entry, dict) and isinstance(entry.get("limit"), dict)
                         and isinstance(entry["limit"].get("max"), int) and entry["limit"]["max"] >= 1]
        reached = el.at_limit(env, rec.live + archived)
    batch, held = [], []
    waiting = [j for j in rec.live if is_to_send(j.get("status")) and (j.get("status") != "pending" or "prep" in j
                                                                      or j.get("details"))]
    # A day's room goes to a planned job first (to-apply, queue --plan's batch, 0.68.0), then by id: a job planned
    # and not sent keeps its place. The lines and held lines print in the order of grade and id, as before.
    shown = {j["id"]: n for n, j in enumerate(sorted(waiting, key=lambda j: (ORDER.get(rec.grade(j), 4), j["id"])))}
    for row in sorted(waiting, key=lambda j: (ORDER.get(rec.grade(j), 4), j.get("status") != "to-apply", j["id"])):
        job = rec.full(row)
        prep = job.get("prep") or {}
        grade, employer = rec.grade(job), str(job.get("company") or "")
        if job.get("status") == "pending" and prep.get("action") != "apply":
            continue
        if job.get("status") == "to-apply" and prep.get("action") not in (None, "", "apply"):
            # Planned (by hand, or by queue --plan before a later row) and its fit says no apply (0.68.0): never in
            # the batch, and held in a line, so that it is seen. Before: in the batch.
            held.append((shown[row["id"]], f"held: {job['id']} | {employer} | to-apply, its fit is no apply"))
            continue
        if any(el.same(name, employer) for name in uncounted):
            held.append((shown[row["id"]], f"held: {job['id']} | {employer} | its limit cannot be counted: the "
                         "archive's index cannot be read (records.py archive --reindex)"))
            continue
        if el.limit_hit(employer, reached):
            held.append((shown[row["id"]], f"held: {job['id']} | {employer} | {el.limit_hit(employer, reached)}"))
            continue
        if grade in room:
            if room[grade] <= 0:
                key = "LONG_SHOTS_PER_DAY" if grade == "long-shot" else "WEAK_PER_DAY"
                held.append((shown[row["id"]], f"held: {job['id']} | {employer} | {grade}: over today's {key}"))
                continue
            room[grade] -= 1
        site, state = rec.login(job)
        needs = [n for n in open_needs(prep) if str(n).strip()]
        kind = (job.get("waits_on") or {}).get("kind") if isinstance(job.get("waits_on"), dict) else ""
        # A sign-in is needed when the job waits on one, or its site's row says so; a site with no row (a form that
        # takes no account) asks for none.
        sign_in = job.get("status") == "account-needed" \
            or (bool(site) and state not in OK_LOGIN + ("no row", "excluded"))
        # Its own pair, no group: a wait on the person other than a sign-in, which the site part above names.
        if job.get("status") in ("needs-person", "needs-captcha") or needs:
            rnd = 3
        elif sign_in:
            rnd = 2
        else:
            rnd = 1
        cv = job.get("cv") or prep.get("cv_pdf") or ""
        variant = prep.get("variant") or os.path.basename(str(cv).replace("\\", "/")) or "-"
        letter = str(job.get("letter") or prep.get("letter_pdf") or "").strip()
        waits = kind or ("needs" if needs else "-")
        batch.append((rnd, ORDER.get(grade, 4), " | ".join((
            str(rnd), job["id"], grade,
            f"{site}: {'needs sign-in' if sign_in else 'signed-in'}" if site and (sign_in or state in OK_LOGIN)
            else "-",
            f"cv {variant}", f"letter {'yes' if letter and letter.lower() != 'none' else 'no'}", f"waits {waits}",
            employer, cut(job.get("title") or prep.get("title"), 40))), grade, shown[row["id"]]))
    batch.sort(key=lambda b: (b[0], b[1], b[4]))
    all_weak = bool(batch) and not any(b[3] in ("high", "normal") for b in batch)
    return [b[2] for b in batch], [h for _, h in sorted(held)], all_weak


def q(rec, name, arg=""):
    """A named list as tab-separated rows (the caller prints at most LIMIT, then the count):
    waiting   the jobs that wait on the person: id, status, kind, site, employer, title
    steps     the coming hiring steps by date: date, time, id, employer, step
    outcomes  the processes ended in the last 14 days: date, stage, id, employer, title
    employer  one employer's jobs: id, status, grade, title; then its verdict
    logins    the rows that need the person: id, kind, status, jobs, note
    stale     open jobs with no dated change for 7 days: last date, id, status, employer, title"""
    today = datetime.date.today()
    rows = []
    if name == "waiting":
        for j in rec.live:
            waits = j.get("waits_on") if isinstance(j.get("waits_on"), dict) else {}
            # A sent job that waits stays submitted (0.101.0): its waits_on says it.
            if (waits_on_person(j.get("status")) or waits and is_sent(j.get("status"))) and not rec.over(j):
                rows.append((j["id"], j.get("status"), waits.get("kind") or "-", login_of(j) or "-",
                             j.get("company"), cut(j.get("title"), 50)))
    elif name == "steps":
        # The live jobs: a job with a step to come is never archived (0.78.0).
        listed = set()  # the entries whose steps are listed: a shared process's once (0.81.0)
        for job_id in rec.live_pipeline:
            entry = pipeline_entry(rec.live_pipeline, job_id)
            if not isinstance(entry, dict) or entry.get("stage") in ENDED_STAGE or job_id not in rec.live_by_id:
                continue
            # A same_as entry's steps are its owner's: listed under the owner, or, when the owner is no live job (a
            # processes item), under the first live job that shares it.
            own = rec.live_pipeline.get(job_id)
            owner = own.get("same_as") if isinstance(own, dict) and isinstance(own.get("same_as"), str) \
                and "steps" not in own else job_id
            if (owner != job_id and owner in rec.live_by_id and owner in rec.live_pipeline) or owner in listed:
                continue
            listed.add(owner)
            for s in entry.get("steps") or []:
                # Coming only: a step whose date and due both passed is no next step (it waits on done or not_held).
                dates = [d for d in (str(s.get(k) or "")[:10] for k in ("date", "due")) if ISO_DATE.fullmatch(d)] \
                    if isinstance(s, dict) else []
                if dates and max(dates) < today.isoformat():
                    continue
                if isinstance(s, dict) and not step_closed(s):
                    rows.append((str(s.get("date") or s.get("due") or ""), str(s.get("time") or "-"), job_id,
                                 rec.live_by_id[job_id].get("company"), cut(s.get("name"), 50)))
        rows.sort(key=lambda r: (r[0] == "", r))  # a step with no date last, printed "-" (0.81.0: first before)
    elif name == "outcomes":
        since = (today - datetime.timedelta(days=14)).isoformat()
        for job_id, own in rec.live_pipeline.items():
            entry = pipeline_entry(rec.live_pipeline, job_id) if isinstance(own, dict) else {}
            date = str(entry.get("date") or "")[:10]
            if entry.get("stage") in ENDED_STAGE and date >= since and job_id in rec.live_by_id:
                rows.append((date, entry["stage"], job_id, rec.live_by_id[job_id].get("company"),
                             cut(rec.live_by_id[job_id].get("title"), 50)))
        # An archived job's ended process from the index alone (0.78.0): its entry's own stage and date, by the rule
        # above.
        rows += [(k["stage_date"], k["stage"], k["id"], k["company"], cut(k["title"], 50)) for k in rec.archived()
                 if k["stage"] in ENDED_STAGE and k["stage_date"] >= since]
        rows.sort(reverse=True)
    elif name == "employer":
        if not arg:
            sys.exit('q employer "<name>"')
        rows = [(i, s, g, t) for i, s, g, _, t in open_rows(rec, arg)]
        rows.append(("verdict", el.check_view(rec.env, arg)["verdict"] if rec.env.get("EMPLOYER_CHECKS") else "-"))
    elif name == "logins":
        for r in rec.logins:
            if r.get("status") not in OK_LOGIN + ("excluded",) and (r.get("kind") == "connector" or r.get("jobs")):
                rows.append((r.get("id"), r.get("kind") or "site", r.get("status"), len(r.get("jobs") or []),
                             cut(r.get("note"), 60)))
    elif name == "stale":
        limit = (today - datetime.timedelta(days=7)).isoformat()
        for j in rec.live:
            if rec.over(j) or j.get("status") in ("found",):
                continue
            waits = j.get("waits_on") if isinstance(j.get("waits_on"), dict) else {}
            # Dated changes of the job alone, each a YYYY-MM-DD (0.81.0): the posting's own date is none, and a date
            # in words ("3 days ago") sorted above every ISO date, so the job was never stale.
            dates = [str(j.get(k) or "")[:10] for k in ("applied", "unread")]
            dates.append(str(waits.get("since") or "")[:10])
            dates += [str(t.get("since") or "")[:10] for t in j.get("todo") or [] if isinstance(t, dict)]
            # queue --plan's row is no change of the job's own (0.68.0): a planned job not sent can still be stale.
            dates += [str(h.get("date") or "")[:10] for h in j.get("history") or [] if isinstance(h, dict)
                      and not h.get("planned")]
            last = max((d for d in dates if ISO_DATE.fullmatch(d)), default="")
            if last and last < limit:
                rows.append((last, j["id"], j.get("status"), j.get("company"), cut(j.get("title"), 50)))
        rows.sort()
    else:
        sys.exit("q waiting | steps | outcomes | employer \"<name>\" | logins | stale")
    return ["\t".join(str(x if x not in (None, "") else "-") for x in row) for row in rows]
