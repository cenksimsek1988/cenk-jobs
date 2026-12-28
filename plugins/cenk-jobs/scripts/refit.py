"""Fits judged again after the person changed a setting: the ones waiting to be sent (regrade), and the ones a setting
had cut and no longer cuts (reopen). Both only print what they would do until --apply."""

import grade
import jobs
import model
import names
import store
from privacy import no_pay

UNWRITTEN = "; nothing written: --apply"


def in_hand(job):
    """Why the person is already busy with a job, "" when nothing says so: then a new grade never ends it."""
    todo = next((t["text"] for t in job.get("todo") or [] if t["kind"] != "click"), "")
    return f"to-do: {todo[:60]}" if todo else "a hiring step" if job.get("steps") else ""


def graded_again(job, rules):
    prep = grade.regraded({**(job.get("prep") or {}), "title": job["title"]}, rules, job.get("reason", ""))
    return {key: value for key, value in prep.items() if key != "title"}


def regrade(env, write):
    """Each fit not sent yet, graded under today's rules: a skip now, a new grade, or unchanged."""
    rules, n = grade.rules(env), {"skipped": 0, "graded again": 0, "held": 0, "unchanged": 0}
    with store.edit(env) as rec:
        for job_id, job in list(rec.jobs.items()):
            old = job.get("prep") or {}
            if not model.applying(job) or not (old.get("requirements") or old.get("gaps")):
                continue
            new = graded_again(job, rules)
            why = no_pay(new.get("reason") or "")[:140]
            skip = new.get("action") == "skip" and (why.startswith("a hard gap") or old.get("action") != "skip")
            told = f"{job_id} | {job['employer']} | {job['title'][:60]} | "
            if new.get("grade") == "unread" or not skip and (new.get("grade") or "") == (old.get("grade") or ""):
                n["unchanged"] += 1
                continue
            if skip and in_hand(job):
                n["held"] += 1
                print(f"held: {told}{why}: the person is on it ({in_hand(job)})")
                continue
            n["skipped" if skip else "graded again"] += 1
            now = f"skipped: {why}" if skip else f"{old.get('grade') or '-'} -> {new.get('grade') or '-'}"
            print(told + now)
            if write:
                new["graded"] = {"date": model.today(), "by": "regrade"}
                job["prep"], job["grade"] = new, new.get("grade") or ""
                if skip:
                    note = model.shorten(f"fit: {why} (graded again)", model.CAPS["note"])
                    jobs.end(rec, job_id, *model.fit_reason(new.get("reason")), note)
        print("regrade: " + ", ".join(f"{v} {k}" for k, v in n.items()) + UNWRITTEN * (not write))


def reopen(env, write):
    """The fits only a setting had cut, back to found, so the next run checks them again. One whose place is outside the
    person's now, or that a hard gap would end again, stays skipped; so does one posted again under a newer id."""
    rules = grade.rules(env)
    with store.edit(env) as rec:
        cut = {i: grade.setting_cut(job, env) for i, job in rec.all.items() if job["status"] == "skipped"}
        cut = {i: key for i, key in cut.items() if key}

        def same(job, other):
            titles = names.words(job["title"]), names.words(other["title"])
            return titles[0] == titles[1] and names.same(job["employer"], other["employer"])

        held, back = [j for i, j in rec.all.items() if i not in cut and j["status"] != "closed"], 0
        for job_id in sorted(cut, key=lambda i: rec.job(i).get("posted", ""), reverse=True):
            job = rec.job(job_id)
            hard = str(graded_again(job, rules).get("reason") or "").startswith("a hard gap")
            if grade.outside(job.get("location"), rules) or hard or any(same(job, other) for other in held):
                continue
            held.append(job)
            back += 1
            print(f"{job_id} | {job['employer']} | {job['title'][:60]} | {cut[job_id]} no longer cuts it")
            if write:
                prep = rec.find(job_id).pop("prep", None)
                rec.jobs[job_id].pop("grade", None)
                rec.jobs[job_id]["reopened"] = model.today()
                jobs.change(rec, job_id, "found", f"reopened: {cut[job_id]} no longer cuts it", mark={"prep": prep})
        print(f"reopen: {back} of {len(cut)} come back" + UNWRITTEN * (not write))
