"""Whether the records agree with each other: a line for each thing that does not, with the command that puts it right.
Reads only (track.py check)."""

import datetime
import re

import choices
import employers
import jobstore
import links
import model
import reposts
import store

CV_DAYS = 14  # an older application whose CV nobody noted stays as it is
SHOWN = 8  # ids named on one line; the rest are counted


def named(items):
    items = list(items)
    return ", ".join(items[:SHOWN]) + (f" and {len(items) - SHOWN} more" if len(items) > SHOWN else "")


def shape(rec):
    """Jobs changed by hand into something the records do not know."""
    faults = [(i, model.fault(i, job)) for i, job in rec.all.items()]
    return [f"job {i}: {why}" for i, why in faults if why]


def sent(rec):
    since = (datetime.date.today() - datetime.timedelta(CV_DAYS)).isoformat()
    no_cv = [
        i for i, j in rec.jobs.items()
        if model.is_sent(j) and j["applied"] >= since and not (j.get("cv") or (j.get("prep") or {}).get("cv_pdf"))
    ]  # fmt: skip
    return [f"{len(no_cv)} sent with no CV named: {named(no_cv)} -> track.py set <id> submitted cv=<file>"] if no_cv else []


def waits(rec):
    """A wait nobody would see: no to-do and no open question; a sign-in with no site."""
    asked = {j for q in questions(rec).values() if q.get("status") == "open" for j in q.get("jobs") or []}
    lost = [i for i, j in rec.jobs.items() if j.get("waits_on") and not j.get("todo") and i not in asked]
    nowhere = [i for i, j in rec.jobs.items() if j["status"] == "account-needed" and not links.login_of(j)]
    out = [f"{len(lost)} wait on the person with no to-do: {named(lost)} -> track.py wait <id> ..."] if lost else []
    if nowhere:
        out.append(f"a sign-in with no site: {named(nowhere)} -> track.py wait <id> account-needed \"<what>\" login=<site>")
    return out


def questions(rec):
    return rec["questions"].get("questions") or {}


def dangling(rec):
    """Names of jobs that are not in the records."""
    known, out = rec.all, []
    for key in ("process_of", "repeat_of"):
        out += [f"{i}: its {key} names no job: {j[key]}" for i, j in rec.jobs.items() if j.get(key) and j[key] not in known]
    for qid, q in questions(rec).items():
        lost = [i for i in q.get("jobs") or [] if i not in known]
        if lost and q.get("status") == "open":
            out.append(f"question {qid} names no job of the records: {named(lost)}")
    return out


def twice(rec):
    """One employer and role applied to twice, and not said to be a repeat."""
    old = jobstore.Store(rec.env, rec)
    pairs = reposts.repeat_pairs(old.jobs("all"), old.pipeline("all"), rec["offers"].get("jobs") or {})
    return [
        f"the same employer and role twice: {first} and {job['id']} {job['company']} -> "
        f"track.py set {job['id']} submitted repeat_of={first}"
        for first, job in pairs
        if job.get("repeat_of") != first
    ]


def late(rec):
    """Hiring steps whose day has passed and nobody said how they went."""
    out = []
    for job_id, job in rec.jobs.items():
        for n, step in enumerate(job.get("steps") or [] if not job.get("outcome") else [], 1):
            day = step.get("due") or step.get("date") or ""
            if day and day < model.today() and not model.step_end(step):
                out.append(f"{job_id} step {n} \"{step['name']}\" was {day} -> track.py step {job_id} done|cancel|not-held {n}")
    return out


def excluded(rec):
    """Jobs not sent yet at an employer the person's rules exclude."""
    if not rec.env.get("EMPLOYER_CHECKS"):
        return []
    jobs = {i: j for i, j in rec.jobs.items() if model.is_open(j)}
    no = {name: employers.of(rec).excluded(name) for name in {j["employer"] for j in jobs.values()}}
    return [
        f"{i}: the person's rules exclude {j['employer']} -> track.py end {i} employer-excluded"
        for i, j in jobs.items()
        if no[j["employer"]]
    ]


def no_event(env, rec):
    """[(job id, n, step)] of the steps to come with a day and an hour and no calendar event; none when the person
    keeps the calendar (CALENDAR=self)."""
    if choices.value(env, "CALENDAR")[0] != "auto":
        return []
    return [
        (i, n, step)
        for i, job in rec.jobs.items()
        for n, step in enumerate(job.get("steps") or [] if not job.get("outcome") else [], 1)
        if (step.get("date") or "") >= model.today()
        and re.match(r"\d{1,2}:\d{2}", step.get("time") or "")
        and not (step.get("proposed") or step.get("event") or model.step_end(step))
    ]


def check(env):
    rec = store.read(env)
    return [line for part in (shape, sent, waits, dangling, twice, late, excluded) for line in part(rec)]
