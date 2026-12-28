"""The records in the form the scripts not yet moved to store.py read: a job row says company, outcome and date where
the files say employer, note and posted, and a sent job's hiring steps sit in a second table, the "pipeline". Reads
only; every write goes through store.edit and jobs.py."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402
import model  # noqa: E402
import store  # noqa: E402

UNREADABLE = (OSError, ValueError, SystemExit, AttributeError, TypeError, KeyError)


def records_dir(env):
    return store.folder(env)


def flat(job_id, job):
    """One job as one old row."""
    prep, found = job.get("prep") or {}, job.get("found") or {}
    history = [{("outcome" if k == "note" else k): v for k, v in row.items()} for row in job.get("history") or []]
    row = {k: v for k, v in job.items() if k not in ("steps", "outcome", "outcomes_before", "receipt", "accepted")}
    return {
        **row,
        "id": job_id,
        "company": job["employer"],
        "outcome": job.get("note", ""),
        "history": history,
        "date": job.get("posted", ""),
        "found_by": found.get("by", ""),
        "search": found.get("search", ""),
        "found_term": found.get("term", ""),
        "apply_url": model.apply_url(job),
        "platform": job.get("platform") or prep.get("platform") or "",
        "needs": prep.get("needs") or job.get("needs") or [],
    }


def entry(jobs, job_id):
    """A sent job's row of the old second table, None when nothing came of it yet."""
    job = jobs[job_id]
    held, stage = model.holder(jobs, job_id), model.stage(jobs, job_id)
    out = {"stage": stage} if stage not in ("", "pending") else {}
    out.update({k: v for k, v in (held.get("outcome") or {}).items() if k != "kind"})
    out.update({k: held[k] for k in ("steps", "receipt") if held.get(k)})
    if job.get("process_of"):
        out["same_as"] = job["process_of"]
    return out or None


def jobs_path(env):
    return store.path(env, "jobs")


def layout_of(env):
    return "new"


def same_name(one, two):
    return jsenv.plain(one) == jsenv.plain(two)


class Store:
    layout, note_key = "new", "outcome"

    def __init__(self, env, rec=None):
        self.env = env
        self.rec = rec or store.read(env)
        self._rows = {}

    def _held(self, scope):
        return self.rec.all if scope == "all" else self.rec.jobs

    def jobs(self, scope="live"):
        if scope not in self._rows:
            self._rows[scope] = [flat(i, job) for i, job in self._held(scope).items()]
        return self._rows[scope]

    def job(self, job_id):
        job = self.rec.job(job_id)
        return flat(job_id, job) if job else None

    def pairs(self, scope="live"):
        return [({"name": row["company"]}, row) for row in self.jobs(scope)]

    def tracker(self, scope="live"):
        """{companies: [{name, its own keys, jobs}]}: every employer, one with no job too."""
        by_name = {name: {"name": name, **own, "jobs": []} for name, own in self.employers().items()}
        for row in self.jobs(scope):
            by_name.setdefault(row["company"], {"name": row["company"], "jobs": []})["jobs"].append(row)
        return {"companies": list(by_name.values())}

    def employers(self):
        return self.rec["employers"].get("employers") or {}

    def pipeline(self, scope="live"):
        jobs = self._held(scope)
        return {i: row for i in jobs if (row := entry(jobs, i))}

    def archived(self):
        return [flat(i, job) for i, job in self.rec.ended.items()]

    def full(self, row):
        return row

    def held_prep(self, row, quiet=False):
        return row.get("prep") or {}

    def title(self, row):
        return row.get("title_posted") or row.get("title") or ""

    def one_verdict(self):
        return True

    def verdict(self, company):
        """What the employer records say of an employer, None when nobody checked it."""
        import employerlib

        name = company if isinstance(company, str) else company.get("name", "")
        view = employerlib.check_view(self.env, name)
        return None if view["never_checked"] else view["verdict"]


def open(env, **_):  # noqa: A001 (the name the callers know)
    return Store(env)
