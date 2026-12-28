"""Narrow reads of the records: what a session needs of a job, a batch or a list, in a few lines (track.py prints
them). Nothing here writes."""

import collections
import datetime
import json
import os
import sys

import employers
import folders
import grade as grading
import links
import logins
import model
import names
import store

LIMIT = 30  # lines a list prints before its count


def cut(text, n):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


class View:
    """The records with what the lists need beside them: the sign-ins, the questions, the application folders."""

    def __init__(self, env):
        self.env = env
        self.rec = store.read(env)
        self.jobs = self.rec.jobs
        self.logins = logins.rows_of(self.rec)
        self.questions = self.rec["questions"].get("questions") or {}

    def grade(self, job):
        return job.get("grade") or (job.get("prep") or {}).get("grade") or "-"

    def next_step(self, job_id):
        """(name, day) of the next step to come; ("", "") when there is none."""
        steps = [s for s in model.holder(self.rec.all, job_id).get("steps") or [] if not model.step_end(s)]
        steps.sort(key=lambda s: s.get("date") or s.get("due") or "9999")
        return (steps[0]["name"], steps[0].get("date") or steps[0].get("due") or "") if steps else ("", "")

    def stage(self, job_id):
        """Example: "approved, next Tech call 2026-12-04"; "-" for a job not sent."""
        name, day = self.next_step(job_id)
        return (model.stage(self.rec.all, job_id) or "-") + (f", next {name} {day}".rstrip() if name else "")

    def login(self, job):
        """(site, state) of the sign-in the job's form needs; ("", "") when it needs none or nothing is known of it."""
        site = links.login_of(job)
        row = logins.find(self.logins, site) if site else None
        return (site, row["status"]) if row else ("", "")

    def waits_for_us(self, job_id):
        """Not over, and not one the employer never answered."""
        return not model.over(self.rec.all, job_id)[0] and model.stage(self.rec.all, job_id) != "no-answer"

    def open_questions(self, job_id):
        return [i for i, q in self.questions.items() if q["status"] == "open" and job_id in q["jobs"]]

    def job(self, job_id):
        return self.rec.job(job_id) or sys.exit(f"no job {job_id} in the records")

    def folder(self, job_id):
        return folders.folder(self.env, job_id, self.job(job_id)).replace("\\", "/")


def cv_and_letter(job):
    """(the CV's name, whether a letter goes with it). Example: ("Backend", "yes")."""
    prep = job.get("prep") or {}
    cv = str(job.get("cv") or prep.get("cv_pdf") or "").replace("\\", "/")
    letter = job.get("letter") or prep.get("letter_pdf") or "none"
    return prep.get("variant") or os.path.basename(cv) or "-", "none" if letter == "none" else "yes"


def context(view, job_id):
    """What a session needs before it acts on a job, at most 8 lines."""
    job = view.job(job_id)
    stage, questions, (site, state) = view.stage(job_id), view.open_questions(job_id), view.login(job)
    lines = [" | ".join((job_id, job["status"], view.grade(job), job["employer"], cut(job["title"], 60)))]
    if model.apply_url(job):
        lines.append(f"apply: {model.apply_url(job)}")
    if stage != "-":
        lines.append(f"process: {stage}")
    todo = job.get("todo") or []
    lines += [f"todo: {t['kind']} {cut(t['text'], 80)}" for t in todo[:2]]
    if len(todo) > 2:
        lines[-1] += f" (+{len(todo) - 2} more: track.py todo {job_id} list)"
    if site:
        lines.append(f"login: {site} {state}")
    if questions:
        lines.append(f"questions: {', '.join(questions)}")
    if view.folder(job_id):
        lines.append(f"folder: {view.folder(job_id)}")
    cv, letter = cv_and_letter(job)
    return lines[:7] + [f"cv: {cv} | letter: {letter}"]


def get(view, job_id, fields):
    """One line, "field=value | field=value": a key of the job, or stage, todo, login, folder."""
    job, site = view.job(job_id), links.login_of(view.job(job_id))
    todo = job.get("todo") or []
    kinds = ", ".join(sorted({t["kind"] for t in todo}))
    worked = {
        "stage": view.stage(job_id),
        "todo": f"{len(todo)} ({kinds})" if todo else "0",
        "login": f"{site} {view.login(job)[1] or 'no row'}" if site else "-",
        "folder": view.folder(job_id) or "-",
    }
    unknown = [f for f in fields if f not in worked and f not in model.KEYS]
    if unknown:
        sys.exit(f"no field {', '.join(unknown)}: one of {', '.join(sorted(model.KEYS | set(worked)))}")

    def value(field):
        got = worked[field] if field in worked else job.get(field, "-")
        return got if isinstance(got, str) else json.dumps(got, ensure_ascii=False)

    return " | ".join(f"{f}={value(f)}" for f in fields)


def listed(view, status="", employer=""):
    """The jobs as lines: the open ones, one status, or one employer's."""
    if status or employer:
        jobs = {i: j for i, j in view.rec.all.items() if not status or j["status"] == status}
    else:
        jobs = {i: j for i, j in view.jobs.items() if not model.over(view.rec.all, i)[0]}
    return [
        f"{i:8} {job['status']:15} {view.grade(job):9} {cut(job['employer'], 28):28} {cut(job['title'], 50)}"
        for i, job in jobs.items()
        if not employer or names.same(job["employer"], employer)
    ]


def counts(view):
    got = collections.Counter(job["status"] for job in view.rec.all.values())
    return [f"{s:15} {got[s]}" for s in model.STATUSES if got[s]] + [f"{'total':15} {sum(got.values())}"]


# --- the queue ---


def queue(view, only=None):
    """(lines, held lines, ids to send) of the fits not sent yet. Three rounds: 1 needs nothing from the person, 2 a
    sign-in first, 3 anything else of theirs; the best grade first in each. Held: long shots and weak fits over the
    day's room, an employer at its limit, a fit nobody made ready yet, a job whose fit says no. only: of these jobs."""
    room, rows, held = _room(view), [], []
    for job_id, job in _fits(view):
        grade, why = view.grade(job), _not_ready(view, job)
        if grade in room and not why:
            why = "" if room[grade] > 0 else ROOM[grade]
            room[grade] -= 1
        if only is not None and job_id not in only:
            continue
        if why:
            held.append(f"held: {job_id} | {job['employer']} | {why}")
        else:
            rows.append((_round(view, job), _rank(grade), job_id))
    rows.sort()
    return [_queue_line(view, job_id, turn) for turn, _, job_id in rows], held, [job_id for _, _, job_id in rows]


# The grades with little room, and what holds one back when it is taken.
ROOM = {"long-shot": "long-shot: over today's LONG_SHOTS_PER_DAY", "weak": "weak: listed, never sent"}


def _room(view):
    """How many more of these grades may go out today."""
    room = {"long-shot": grading.long_shots(view.env), "weak": 0}
    for job in view.jobs.values():
        if model.is_sent(job) and job["applied"] == model.today() and view.grade(job) in room:
            room[view.grade(job)] -= 1
    return room


def _rank(grade):
    return grading.GRADES.index(grade) if grade in grading.GRADES else len(grading.GRADES)


def _fits(view):
    """[(id, job)] of the jobs to send, the best grade first, today's batch before the others of its grade."""
    fits = []
    for job_id, job in view.jobs.items():
        fit = (job.get("prep") or {}).get("action") == "apply"
        if model.applying(job) and (fit or job["status"] != "pending"):
            fits.append((job_id, job))
    return sorted(fits, key=lambda fit: (_rank(view.grade(fit[1])), fit[1]["status"] != "to-apply", fit[0]))


def _not_ready(view, job):
    """Why a fit cannot be sent now; "" when it can."""
    prep = job.get("prep") or {}
    if job["status"] == "to-apply" and prep.get("action") not in (None, "apply"):
        return "to-apply, its fit is no apply"
    full = employers.of(view.rec).full(job["employer"])
    if full or prep.get("review") != "due":
        return full
    lacks = "; ".join(cut(x, 60) for x in prep["lacks"])
    return f"not prepared, it lacks: {lacks}" if lacks else "not prepared yet"


def _needs_sign_in(view, job):
    return job["status"] == "account-needed" or view.login(job)[1] not in ("", "excluded", *logins.OK)


def _round(view, job):
    if job["status"] in ("needs-person", "needs-captcha") or model.open_needs(job.get("prep") or {}):
        return 3
    return 2 if _needs_sign_in(view, job) else 1


def _queue_line(view, job_id, turn):
    job = view.jobs[job_id]
    cv, letter = cv_and_letter(job)
    login = "-"
    if _needs_sign_in(view, job):
        login = f"{links.login_of(job)}: needs sign-in"
    elif view.login(job)[0]:
        login = f"{links.login_of(job)}: signed-in"
    needs = "needs" if model.open_needs(job.get("prep") or {}) else "-"
    waits = (job.get("waits_on") or {}).get("kind") or needs
    cells = (str(turn), job_id, view.grade(job), login, f"cv {cv}", f"letter {letter}", f"waits {waits}")
    return " | ".join((*cells, job["employer"], cut(job["title"], 40)))


# --- named lists ---


def waiting(view):
    """The jobs that wait on the person: id, status, kind, site, employer, title."""
    return [
        (i, j["status"], j["waits_on"].get("kind"), links.login_of(j), j["employer"], cut(j["title"], 50))
        for i, j in view.jobs.items()
        if j.get("waits_on") and not model.over(view.rec.all, i)[0]
    ]


def steps(view):
    """The hiring steps to come: day, time, id, employer, step."""
    rows = []
    for job_id, job in view.jobs.items():
        if job.get("outcome"):
            continue
        for step in job.get("steps") or []:
            last = max(step.get("date") or "", step.get("due") or "")
            if not model.step_end(step) and (not last or last >= model.today()):
                day = step.get("date") or step.get("due") or ""
                rows.append((day, step.get("time") or "", job_id, job["employer"], cut(step["name"], 50)))
    return sorted(rows, key=lambda row: (not row[0], row[0], row[1]))


def outcomes(view):
    """The processes that ended in the last 14 days: day, how, id, employer, title."""
    since = (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
    rows = [
        (j["outcome"]["date"], j["outcome"]["kind"], i, j["employer"], cut(j["title"], 50))
        for i, j in view.rec.all.items()
        if (j.get("outcome") or {}).get("date", "") >= since
    ]
    return sorted(rows, reverse=True)


def sign_ins(view):
    """The sign-ins that need the person: site, kind, status, jobs, note."""
    waits = logins.waiting(view.rec)
    rows = [(r, len(waits.pop(r["id"], ()))) for r in view.logins]
    return [
        (logins.name_of(r), r.get("kind") or "site", r.get("status"), n, cut(r.get("note"), 60))
        for r, n in rows
        if logins.needs_person(r, n)
    ] + [(site, "site", "no row", len(ids), "") for site, ids in waits.items()]


def stale(view):
    """The open jobs nothing happened to for 7 days: last day, id, status, employer, title."""
    limit = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    rows = []
    for job_id, job in view.jobs.items():
        days = [job.get("applied"), (job.get("waits_on") or {}).get("since")]
        days += [row["date"] for row in job.get("history") or [] if not row.get("planned")]
        days += [todo.get("since") for todo in job.get("todo") or []]
        last = max((day for day in days if model.is_day(day)), default="")
        if last and last < limit and job["status"] != "found" and view.waits_for_us(job_id):
            rows.append((last, job_id, job["status"], job["employer"], cut(job["title"], 50)))
    return sorted(rows)


LISTS = {"waiting": waiting, "steps": steps, "outcomes": outcomes, "logins": sign_ins, "stale": stale}


def table(rows):
    return ["\t".join(str(x if x not in (None, "") else "-") for x in row) for row in rows]
