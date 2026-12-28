"""Fits judged again after the person changed a setting: the ones waiting to be sent (regrade), and the ones a setting
had cut and no longer cuts (reopen). Both only print what they would do until --apply."""

import collections

import grade
import jobs
import model
import names
import settings
import store
from privacy import no_pay

UNWRITTEN = "; nothing written: --apply"


def in_hand(job):
    """Why the person is already busy with a job, "" when nothing says so: then a new grade never ends it."""
    todo = next((item["text"] for item in job.get("todo") or [] if item["kind"] != "click"), "")
    return f"to-do: {todo[:60]}" if todo else "a hiring step" if job.get("steps") else ""


def regrade(env, write):
    """Each fit not sent yet, graded under today's rules: a skip now, a new grade, or unchanged."""
    rules, count = grade.rules(env), collections.Counter()
    with store.edit(env) as rec:
        for job_id, job in list(rec.jobs.items()):
            old = job.get("prep") or {}
            checked = old.get("requirements") or old.get("gaps")
            if not model.applying(job) or old.get("action") != "apply" or not checked:
                continue
            new = grade.graded(old, job["title"], rules)
            skip, why = new["action"] == "skip", no_pay(new.get("reason"))[:140]
            told = f"{job_id} | {job['employer']} | {job['title'][:60]} | "
            if skip and in_hand(job):
                count["held"] += 1
                print(f"held: {told}{why}: the person is on it ({in_hand(job)})")
                continue
            if not skip and new["grade"] == old.get("grade"):
                count["unchanged"] += 1
                continue
            count["skipped" if skip else "graded again"] += 1
            print(told + (f"skipped: {why}" if skip else f"{old.get('grade') or '-'} -> {new['grade']}"))
            if write:
                new["graded"] = {"date": model.today(), "by": "regrade"}
                job.update(prep=new, grade=new["grade"])
                if skip:
                    note = model.shorten(f"fit: {why} (graded again)", model.CAPS["note"])
                    jobs.end(rec, job_id, *model.fit_reason(new["reason"]), note)
        words = ("skipped", "graded again", "held", "unchanged")
        print("regrade: " + ", ".join(f"{count[word]} {word}" for word in words) + UNWRITTEN * (not write))


def cut_by(job, env):
    """The setting that cut a skipped fit and no longer would, "" when none. Example: "APPLY_FITS" for a job cut as "not
    a high fit" once APPLY_FITS is normal. No setting lets a weak fit on."""
    code = model.reason(job)
    if code == "fit-cut-apply-fits" and settings.value(env, "APPLY_FITS") != "high":
        return "APPLY_FITS"
    if code == "fit-cut-long-shots" and job.get("reason_detail") != "weak" and grade.long_shots(env):
        return "LONG_SHOTS_PER_DAY"
    return ""


def one_role(job, other):
    return names.same(job["employer"], other["employer"]) and names.words(job["title"]) == names.words(other["title"])


def reopen(env, write):
    """The fits only a setting had cut, back to found, so the next run checks them again. One whose place is outside the
    person's now, or that a hard gap would end again, stays skipped; so does one posted again under a newer id."""
    rules, back = grade.rules(env), 0
    with store.edit(env) as rec:
        cut = {i: cut_by(job, env) for i, job in rec.all.items() if job["status"] == "skipped"}
        cut = {i: key for i, key in cut.items() if key}
        others = [job for i, job in rec.all.items() if i not in cut and job["status"] != "closed"]
        for job_id in sorted(cut, key=lambda i: rec.job(i).get("posted", ""), reverse=True):
            job = rec.job(job_id)
            again = grade.graded(job.get("prep") or {}, job["title"], rules)
            hard = again.get("reason", "").startswith("a hard gap")
            if hard or grade.outside(job.get("location"), rules) or any(one_role(job, other) for other in others):
                continue
            others.append(job)
            back += 1
            print(f"{job_id} | {job['employer']} | {job['title'][:60]} | {cut[job_id]} no longer cuts it")
            if write:
                job = rec.find(job_id)
                prep = job.pop("prep", None)
                job.pop("grade", None)
                job["reopened"] = model.today()
                jobs.change(rec, job_id, "found", f"reopened: {cut[job_id]} no longer cuts it", mark={"prep": prep})
        print(f"reopen: {back} of {len(cut)} come back" + UNWRITTEN * (not write))
