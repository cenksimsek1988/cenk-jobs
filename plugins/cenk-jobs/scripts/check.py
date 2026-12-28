"""Whether the records agree with each other: a line for each thing that does not, with the command that puts it right.
Reads only (track.py check)."""

import datetime

import employers
import links
import model
import offers
import settings
import store

CV_DAYS = 14  # an older application whose CV nobody noted stays as it is
SHOWN = 8  # ids named on one line; the rest are counted


def named(items):
    items = list(items)
    return ", ".join(items[:SHOWN]) + (f" and {len(items) - SHOWN} more" if len(items) > SHOWN else "")


def shape(rec):
    """Jobs changed by hand into something the records do not know."""
    faults = [(i, model.fault(job)) for i, job in rec.all.items()]
    return [f"job {i}: {why}" for i, why in faults if why]


def sent(rec):
    since, no_cv = (datetime.date.today() - datetime.timedelta(CV_DAYS)).isoformat(), []
    for job_id, job in rec.jobs.items():
        cv = job.get("cv") or (job.get("prep") or {}).get("cv_pdf")
        if model.is_sent(job) and job["applied"] >= since and not cv:
            no_cv.append(job_id)
    if not no_cv:
        return []
    return [f"{len(no_cv)} sent with no CV named: {named(no_cv)} -> track.py set <id> submitted cv=<file>"]


def waits(rec):
    """A wait nobody would see: no to-do and no open question; a sign-in with no site."""
    asked = {job_id for q in questions(rec).values() if q["status"] == "open" for job_id in q["jobs"]}
    lost = [i for i, j in rec.jobs.items() if j.get("waits_on") and not j.get("todo") and i not in asked]
    nowhere = [i for i, j in rec.jobs.items() if j["status"] == "account-needed" and not links.login_of(j)]
    out = []
    if lost:
        out.append(f"{len(lost)} wait on the person with no to-do: {named(lost)} -> track.py wait <id> ...")
    if nowhere:
        call = 'track.py wait <id> account-needed "<what>" login=<site>'
        out.append(f"a sign-in with no site: {named(nowhere)} -> {call}")
    return out


def questions(rec):
    return rec["questions"].get("questions") or {}


def dangling(rec):
    """Names of jobs that are not in the records."""
    known, out = rec.all, []
    for job_id, job in rec.jobs.items():
        for key in ("process_of", "repeat_of"):
            if job.get(key) and job[key] not in known:
                out.append(f"{job_id}: its {key} names no job: {job[key]}")
    for qid, question in questions(rec).items():
        lost = [i for i in question["jobs"] if i not in known]
        if lost and question["status"] == "open":
            out.append(f"question {qid} names no job of the records: {named(lost)}")
    return out


def twice(rec):
    """One employer and role applied to twice, and not said to be a repeat."""
    return [
        f"the same employer and role twice: {first} and {again} {rec.job(again)['employer']} -> "
        f"track.py set {again} submitted repeat_of={first}"
        for first, again in offers.repeats(rec)
        if rec.job(again).get("repeat_of") != first
    ]


def steps_ahead(rec):
    """(job id, n, step) of every hiring step that has not ended, of the processes that go on."""
    for job_id, job in rec.jobs.items():
        for n, step in enumerate(job.get("steps") or [], 1):
            if not job.get("outcome") and not model.step_end(step):
                yield job_id, n, step


def late(rec):
    """Hiring steps whose day has passed and nobody said how they went."""
    out = []
    for job_id, n, step in steps_ahead(rec):
        day = step.get("due") or step.get("date")
        if day and day < model.today():
            call = f"track.py step {job_id} done|cancel|not-held {n}"
            out.append(f'{job_id} step {n} "{step["name"]}" was {day} -> {call}')
    return out


def excluded(rec):
    """Jobs not sent yet at an employer the person's rules exclude."""
    return [
        f"{i}: the person's rules exclude {j['employer']} -> track.py end {i} employer-excluded"
        for i, j in rec.jobs.items()
        if model.is_open(j) and employers.of(rec).excluded(j["employer"])
    ]


def no_event(env, rec):
    """[(job id, n, step)] of the steps to come with a day and an hour and no calendar event; none when the person
    keeps the calendar (CALENDAR=self)."""
    if settings.value(env, "CALENDAR") != "auto":
        return []
    out = []
    for job_id, n, step in steps_ahead(rec):
        to_come = step.get("date", "") >= model.today() and step.get("time")
        if to_come and not step.get("proposed") and not step.get("event"):
            out.append((job_id, n, step))
    return out


def check(env):
    rec = store.read(env)
    return [line for part in (shape, sent, waits, dangling, twice, late, excluded) for line in part(rec)]
