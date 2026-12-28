"""Narrow reads of the records: what a session needs of a job, a batch or a list, in a few lines (track.py prints
them). Nothing here writes."""

import collections
import datetime
import json
import os

import folders
import choices
import employers
import links
import logins
import model
import names
import store

ORDER = {"high": 0, "normal": 1, "long-shot": 2, "weak": 3}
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
        """(site, state) of the sign-in the job's form needs; ("", "") when it needs none."""
        site = links.login_of(job)
        if not site:
            return "", ""
        return site, (logins.find(self.logins, site) or {}).get("status") or "no row"

    def waits_for_us(self, job_id):
        """Not over, and not one the employer never answered."""
        return not model.over(self.rec.all, job_id)[0] and model.stage(self.rec.all, job_id) != "no-answer"

    def open_questions(self, job_id):
        return [i for i, q in self.questions.items() if q.get("status") == "open" and job_id in (q.get("jobs") or [])]

    def folder(self, job_id):
        return folders.folder(self.env, job_id, self.rec.job(job_id) or {}).replace("\\", "/") if self.rec.job(job_id) else ""


def cv_and_letter(job):
    prep = job.get("prep") or {}
    cv = job.get("cv") or prep.get("cv_pdf") or ""
    letter = str(job.get("letter") or prep.get("letter_pdf") or "").strip()
    name = prep.get("variant") or os.path.basename(str(cv).replace("\\", "/")) or "-"
    return name, "yes" if letter and letter.lower() != "none" else "none"


def context(view, job_id):
    """What a session needs before it acts on a job, at most 8 lines."""
    job = view.rec.job(job_id)
    if not job:
        raise SystemExit(f"no job {job_id} in the records")
    cv, letter = cv_and_letter(job)
    todo = job.get("todo") or []
    site, state = view.login(job)
    more = f" (+{len(todo) - 2} more: track.py todo {job_id} list)" if len(todo) > 2 else ""
    lines = [
        " | ".join((job_id, job["status"], view.grade(job), job["employer"], cut(job["title"], 60))),
        f"apply: {model.apply_url(job)}" if model.apply_url(job) else "",
        f"process: {view.stage(job_id)}" if view.stage(job_id) != "-" else "",
        *(f"todo: {t['kind']} {cut(t['text'], 80)}{more if n else ''}" for n, t in enumerate(todo[:2])),
        f"login: {site} {state}" if site and state != "no row" else "",
        f"questions: {', '.join(view.open_questions(job_id))}" if view.open_questions(job_id) else "",
        f"folder: {view.folder(job_id)}" if view.folder(job_id) else "",
    ]
    return [line for line in lines if line][:7] + [f"cv: {cv} | letter: {letter}"]


def get(view, job_id, fields):
    """One line, "field=value | field=value": a key of the job, or stage, todo, login, folder."""
    job = view.rec.job(job_id)
    if not job:
        raise SystemExit(f"no job {job_id} in the records")
    site, state = view.login(job)
    kinds = sorted({t["kind"] for t in job.get("todo") or []})
    worked = {
        "stage": lambda: view.stage(job_id),
        "todo": lambda: f"{len(job['todo'])} ({', '.join(kinds)})" if kinds else "0",
        "login": lambda: f"{site} {state}" if site else "-",
        "folder": lambda: view.folder(job_id) or "-",
    }
    unknown = [f for f in fields if f not in worked and f not in model.KEYS]
    if unknown:
        raise SystemExit(f"no field {', '.join(unknown)}: one of {', '.join(sorted(model.KEYS | set(worked)))}")

    def value(field):
        got = worked[field]() if field in worked else job.get(field, "-")
        return got if isinstance(got, str) else json.dumps(got, ensure_ascii=False)

    return " | ".join(f"{f}={value(f)}" for f in fields)


def listed(view, status="", employer=""):
    """The jobs as lines: the open ones, one status, or one employer's."""
    jobs = view.rec.all if status or employer else view.jobs
    rows = [
        f"{i:8} {job['status']:15} {view.grade(job):9} {cut(job['employer'], 28):28} {cut(job['title'], 50)}"
        for i, job in jobs.items()
        if (not status or job["status"] == status)
        and (not employer or names.same(job["employer"], employer))
        and (status or employer or not model.over(view.rec.all, i)[0])
    ]
    return rows


def counts(view):
    got = collections.Counter(job["status"] for job in view.rec.all.values())
    return [f"{s:15} {got[s]}" for s in model.STATUSES if got[s]] + [f"{'total':15} {sum(got.values())}"]


# --- the queue ---


def queue(view, only=None):
    """(lines, held lines, ids to send) of the fits not sent yet. Three rounds: 1 needs nothing from the person, 2 a
    sign-in first, 3 anything else of theirs; the best grade first in each. Long shots and weak fits over the day's room,
    an employer at its limit, a fit nobody made ready yet and a job whose fit says no are held. only: these jobs alone."""
    env, today = view.env, model.today()
    room = dict(zip(("long-shot", "weak"), choices.per_day(env), strict=True))
    for job in view.jobs.values():
        if model.is_sent(job) and job.get("applied") == today and view.grade(job) in room:
            room[view.grade(job)] -= 1
    waiting = [
        (i, j) for i, j in view.jobs.items() if model.applying(j) and (j["status"] != "pending" or j.get("prep"))
    ]
    waiting.sort(key=lambda w: (ORDER.get(view.grade(w[1]), 4), w[1]["status"] != "to-apply", w[0]))
    batch, held = [], []
    for job_id, job in waiting:
        prep, grade, employer = job.get("prep") or {}, view.grade(job), job["employer"]
        fits = prep.get("action") in (None, "", "apply")
        why = employers.of(view.rec).full(employer)
        if job["status"] in model.TO_SEND and prep.get("action") != "apply" and not (job["status"] == "to-apply" and fits):
            if job["status"] == "pending":
                continue
            why = "to-apply, its fit is no apply"
        if not why and prep.get("review") == "due" and "lacks" in prep:
            lacks = "; ".join(cut(x, 60) for x in prep["lacks"])
            why = f"not prepared, it lacks: {lacks}" if lacks else "not prepared yet"
        if not why and room.get(grade, 1) <= 0:
            why = f"{grade}: over today's {'LONG_SHOTS_PER_DAY' if grade == 'long-shot' else 'WEAK_PER_DAY'}"
        if not why and grade in room:
            room[grade] -= 1
        if only is not None and job_id not in only:
            continue
        if why:
            held.append(f"held: {job_id} | {employer} | {why}")
            continue
        site, state = view.login(job)
        needs = model.open_needs(prep)
        sign_in = job["status"] == "account-needed" or site and state not in (*logins.OK, "no row", "excluded")
        turn = 3 if job["status"] in ("needs-person", "needs-captcha") or needs else 2 if sign_in else 1
        cv, letter = cv_and_letter(job)
        shown = f"{site}: {'needs sign-in' if sign_in else 'signed-in'}" if site and state != "no row" or sign_in else "-"
        waits = (job.get("waits_on") or {}).get("kind") or ("needs" if needs else "-")
        cells = (str(turn), job_id, grade, shown, f"cv {cv}", f"letter {letter}", f"waits {waits}", employer)
        batch.append((turn, ORDER.get(grade, 4), job_id, " | ".join((*cells, cut(job["title"], 40)))))
    batch.sort()
    return [b[3] for b in batch], held, [b[2] for b in batch]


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
    for i, j in view.jobs.items():
        for s in j.get("steps") or [] if not j.get("outcome") else []:
            days = [d for d in (s.get("date"), s.get("due")) if d]
            if not model.step_end(s) and not (days and max(days) < model.today()):
                rows.append((s.get("date") or s.get("due"), s.get("time"), i, j["employer"], cut(s["name"], 50)))
    return sorted(rows, key=lambda r: (not r[0], r[0] or "", r[1] or ""))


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
    for i, j in view.jobs.items():
        days = [h.get("date") for h in j.get("history") or [] if not h.get("planned")]
        days += [j.get("applied"), (j.get("waits_on") or {}).get("since"), *(t.get("since") for t in j.get("todo") or [])]
        last = max((d for d in days if model.is_day(d)), default="")
        if last and last < limit and j["status"] != "found" and view.waits_for_us(i):
            rows.append((last, i, j["status"], j["employer"], cut(j["title"], 50)))
    return sorted(rows)


LISTS = {"waiting": waiting, "steps": steps, "outcomes": outcomes, "logins": sign_ins, "stale": stale}


def table(rows):
    return ["\t".join(str(x if x not in (None, "") else "-") for x in row) for row in rows]


def handoff(view):
    """The state a new session starts from: what waits on the person, the steps to come."""
    lines = [f"# Job search: state from the records, {datetime.datetime.now():%Y-%m-%d %H:%M}"]
    for head, name in (("Waits on the person", "waiting"), ("Next steps with employers", "steps")):
        rows = table(LISTS[name](view))
        lines.append(f"{head} ({len(rows)}; track.py list {name}):")
        lines += [f"- {row}" for row in rows[:10]] + ([f"- +{len(rows) - 10} more"] if len(rows) > 10 else [])
    return "\n".join(lines)
