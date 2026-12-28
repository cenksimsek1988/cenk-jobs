"""Fits judged again after the person changed a setting: the ones waiting to be sent (regrade), and the ones a setting
had cut and no longer cuts (reopen). Both only print what they would do until --apply."""

import choices
import jobs
import model
import places
import store
from privacy import no_pay
from trackerlib import graded_stamp


def rules(env):
    return (choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env), *choices.per_day(env))


def in_hand(job):
    """Why the person is already busy with a job, "" when nothing says so: then a new grade never ends it."""
    todo = next((t["text"] for t in job.get("todo") or [] if t["kind"] != "click"), "")
    return f"to-do: {todo[:60]}" if todo else "a hiring step" if job.get("steps") else ""


def regrade(env, write):
    """Each fit not sent yet, graded under today's rules: a skip now, a new grade, or unchanged."""
    now, n = rules(env), {"skipped": 0, "graded again": 0, "held": 0, "unchanged": 0}
    with store.edit(env) as rec:
        for job_id, job in list(rec.jobs.items()):
            old = job.get("prep") or {}
            if not model.applying(job) or not (old.get("requirements") or old.get("gaps")):
                continue
            new = choices.regraded(old, *now)
            why = no_pay(new.get("reason") or "")[:140]
            skip = new.get("action") == "skip" and (why.startswith("a hard gap") or old.get("action") != "skip")
            told = f"{job_id} | {job['employer']} | {job['title'][:60]} | "
            if new.get("grade") == "unread" or not skip and (new.get("grade") or "") == (old.get("grade") or ""):
                n["unchanged"] += 1
                continue
            if skip and in_hand(job):
                n["held"] += 1
                print(f"held: {told}{why}: the person is on it ({in_hand(job)}): track.py role {job_id} \"<the real role>\"")
                continue
            n["skipped" if skip else "graded again"] += 1
            print(told + (f"skipped: {why}" if skip else f"{old.get('grade') or '-'} -> {new.get('grade') or '-'}"))
            if write:
                stamp = {"graded": graded_stamp("regrade", model.today())} if new.get("grade") else {}
                job["prep"], job["grade"] = {**new, **stamp}, new.get("grade") or ""
                if skip:
                    note = model.shorten(f"fit: {why} (graded again)", model.CAPS["note"])
                    jobs.end(rec, job_id, *model.fit_reason(new.get("reason")), note)
        print("regrade: " + ", ".join(f"{v} {k}" for k, v in n.items()) + ("" if write else "; nothing written: --apply"))


def reopen(env, write):
    """The fits only a setting had cut, back to found, so the next run checks them again. One whose place is outside
    the person's now, or that a hard gap would end again, stays skipped; so does one posted again under a newer id."""
    import collect_postings as search
    import reposts

    now, regions = rules(env), search.load_places(env)
    with store.edit(env) as rec:
        cut = {}
        for job_id, job in rec.all.items():
            row = {"id": job_id, "status": job["status"], **{k: job[k] for k in ("reason", "reason_detail") if k in job}}
            key = choices.setting_cut(job.get("note", ""), env, row) if job["status"] == "skipped" else ""
            if key and not job.get("applied"):
                cut[job_id] = key

        def same(job):
            return places.jsenv.plain(job["employer"]), reposts.title_key(job["title"])

        held = {same(j) for i, j in rec.all.items() if i not in cut and j["status"] != "closed"}
        n = 0
        for job_id in sorted(cut, key=lambda i: rec.job(i).get("posted", ""), reverse=True):
            job = rec.job(job_id)
            place = job.get("location")
            again = choices.regraded(job.get("prep") or {}, *now, code=job.get("reason", ""))
            hard = str(again.get("reason") or "").startswith("a hard gap")
            if place and not search.place_ok(place, search.PLACES, regions) or hard or same(job) in held:
                continue
            held.add(same(job))
            n += 1
            print(f"{job_id} | {job['employer']} | {job['title'][:60]} | {cut[job_id]} no longer cuts it")
            if write:
                prep = rec.find(job_id).pop("prep", None)
                rec.jobs[job_id].pop("grade", None)
                rec.jobs[job_id]["reopened"] = model.today()
                jobs.change(rec, job_id, "found", f"reopened: {cut[job_id]} no longer cuts it", mark={"prep": prep})
        print(f"reopen: {n} of {len(cut)} come back" + ("" if write else "; nothing written: --apply"))
