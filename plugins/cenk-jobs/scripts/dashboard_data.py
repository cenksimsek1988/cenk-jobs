"""What the dashboard shows, worked out of the records (a library): of(rec, now, events) -> {name: rows}.

The page itself decides what depends on the reader's day: what is late, urgent or tomorrow. A row says only what the
records say: their own texts as they are, everything else as a code or a page_texts.message, which the page puts into
the person's language. Pay figures never go into a page.
"""

import datetime
import os
import re

import employers
import folders
import links
import logins as sign_ins
import model
import offers
import questions
import runlog
import settings
from page_texts import message
from privacy import no_pay

HELD, NOT_SENT = "held", "not-sent"  # approved with nothing ahead; and what model.stage has no word for
STAGE_ORDER = ["approved", HELD, "pending", "no-answer", "rejected", "closed", "declined", NOT_SENT]
IDLE_DAYS = 7  # a process with nothing ahead and no step held in these days waits for the employer
CHECK_DAYS = 3  # a sign-in checked longer ago may have ended
TASK_KINDS = {"sign-in": "click", "sign-up": "click", "ai-interview": "task", "test": "task"}  # else "todo"
ORDER = ("urgent", "working", "task", "click", "todo", "info", "queued")  # of the kinds of things to do
RECONNECT = ("needs-reconnect", "blocked", "needs-sign-up", "expired")  # what to do has words of its own


def of(rec, now, events):
    """The dashboard's data. events: the calendar's, as rows."""
    steps = steps_of(rec)
    apps = applications(rec, steps)
    logins = logins_of(rec)
    log = runlog.rows(rec.env)
    mail = str((rec["searches"].get("mail") or {}).get("at") or "")
    return {
        "meta": {
            "generated": now.strftime("%Y-%m-%d %H:%M"),
            "mail": minute(mail),
            "run": last_run(rec.env, log),
            "unfinished": is_unfinished(log),
            "questions": rec.env.get("QUESTIONS_PAGE", ""),
        },
        "problems": [
            {"step": row.get("in", "other"), "what": row["what"], "do": row.get("do", "")}
            for row in runlog.problems(log)
        ],
        "applications": apps,
        "steps": steps,
        "actions": actions(rec, apps, steps, logins),
        "logins": logins,
        "excluded": exclusions(rec),
        "events": events,
    }


def short(text, n=220):
    text = no_pay(re.sub(r"\s+", " ", str(text or "")).strip())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def after(words, text):
    """A text that is shown behind these words, all of it hidden when they make a figure in it a pay. Example: after
    "pay", "58000 to 62000"."""
    alone = no_pay(words) + no_pay(text)  # uncut: a figure that the cut drops still counts
    seen = no_pay(f"{words}: {text}").count("[private]") > alone.count("[private]")
    return "[private]" if seen else short(text, 120)


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def minute(time):
    """Example: "2026-12-01T10:15:30" is "2026-12-01 10:15"."""
    return time[:16].replace("T", " ")


# --- the hiring steps ---


def steps_of(rec):
    """One row a hiring step, on the job that holds the process; also: the other jobs that share it."""
    shared = {}
    for job_id, job in rec.all.items():
        if job.get("process_of"):
            shared.setdefault(job["process_of"], []).append(job_id)
    rows = []
    for job_id, job in rec.all.items():
        mine = [
            _step_row(job_id, n, step, bool(job.get("outcome")), shared.get(job_id, []))
            for n, step in enumerate(job.get("steps") or [], 1)
        ]
        if not model.over(rec.all, job_id)[0]:
            _add_wait(mine, job_id, [t for t in job.get("todo") or [] if t["kind"] == "waiting"])
        rows += mine
    return rows


def _step_row(job_id, n, step, over, also):
    state = model.step_end(step).replace(" ", "-")
    if not state:
        has_day = step.get("date") or step.get("due")
        state = "ended" if over else "proposed" if step.get("proposed") or not has_day else "upcoming"
    row = {key: step.get(key, "") for key in ("kind", "date", "time", "due", "done")}
    who = ", ".join(filter(None, (step.get("with"), step.get("how"))))
    return {"key": f"{job_id}#{n}", "app": job_id, **row, "step": no_pay(step["name"]), "detail": short(who, 160),
            "state": state, "link": step.get("mail", ""), "also": also}  # fmt: skip


def _add_wait(rows, job_id, waits):
    """What is awaited of the employer goes on the last step held, else on a row of its own."""
    if not waits:
        return
    wait = {"awaits": "; ".join(short(t["text"]) for t in waits), "since": min(t["since"] for t in waits)}
    held = [row for row in rows if row["state"] == "done"]
    if held:
        held[-1].update(wait)
    else:
        name = message("step.waiting", what=wait["awaits"])
        rows.append({"key": f"{job_id}#wait", "app": job_id, "step": name, "kind": "", "date": wait["since"],
                     "due": "", "done": "", "state": "waiting", "also": [], **wait})  # fmt: skip


# --- the applications ---


def applications(rec, steps):
    first_of, rows, book = {later: first for first, later in offers.repeats(rec)}, [], employers.of(rec)
    for job_id, job in rec.all.items():
        sent = model.is_sent(job)
        if not sent and (not model.is_open(job) or book.excluded(job["employer"])):
            continue
        stage = stage_of(rec, job_id, steps) if sent else NOT_SENT
        rows.append(
            {
                "id": job_id,
                "stage": stage,
                "company": no_pay(job["employer"]),
                "role": no_pay(job["title"]),
                "applied": job["applied"] if sent else "",
                "where": no_pay(job.get("location")),
                "mode": no_pay(job.get("mode")),
                "cv": cv_of(job),
                "status": status_of(rec, job_id, job, stage),
                "again": first_of.get(job_id, ""),
                "ended": sent and bool(model.over(rec.all, job_id)[0]),
                "folder": no_pay(os.path.basename(folders.folder(rec.env, job_id, job))),
                "warn": [warning(w) for w in book.asks(job["employer"], "warn")[:2]],
            }
        )
    return sorted(rows, key=lambda row: (STAGE_ORDER.index(row["stage"]), row["applied"], row["id"]))


def warning(finding):
    label, level = no_pay(finding["label"]), message(f"level.{finding['level']}")
    return message("warning", label=label, level=level, fact=after(finding["label"], finding["fact"]))


def cv_of(job):
    """The CV's name out of its file's. Example: "CVs/Jane-Doe-CV-Backend-Lead.pdf" is "Backend Lead"."""
    file = str(job.get("cv") or (job.get("prep") or {}).get("cv_pdf") or "").replace("\\", "/").split("/")[-1]
    return re.sub(r"^.*?-CV-|\.pdf$", "", file).replace("-", " ")


def stage_of(rec, job_id, steps):
    """Where a sent application stands: a process with nothing ahead waits after its step (HELD)."""
    stage = model.stage(rec.all, job_id)
    if stage != "approved":
        return stage
    limit = (datetime.date.today() - datetime.timedelta(IDLE_DAYS)).isoformat()
    mine = [s for s in steps if s["app"] == job_id or job_id in s["also"]]
    ahead = any(s["state"] in ("upcoming", "proposed") for s in mine)
    just_held = any(s["state"] == "done" and s["done"] >= limit for s in mine)
    return stage if ahead or just_held else HELD


def status_of(rec, job_id, job, stage):
    """Where an application stands, in a sentence."""
    if stage == NOT_SENT:
        why = (job.get("waits_on") or {}).get("what") or job.get("note")
        return message("status.not-sent", why=short(why, 145)) if why else message("status.not-prepared")
    if stage == "no-answer":
        return message("status.no-answer", n=model.NO_ANSWER_DAYS, day={"day": model.last_word(rec.all, job_id)})
    if stage in ("approved", HELD, "pending"):
        return message(f"status.{stage}")
    outcome = model.holder(rec.all, job_id)["outcome"]
    how = message(f"status.{stage}", day={"day": outcome["date"]})
    why = outcome.get("why") if outcome.get("why") in model.WHY else "other"
    if stage == "declined":
        how["values"]["why"] = message(f"why.{why}")
    reason = after(why, outcome.get("reason"))
    return message("status.reason", what=how, reason=reason) if reason else how


# --- the sign-ins ---


def logins_of(rec):
    """The sign-ins the page lists; jobs: how many open jobs wait for each."""
    waits, book, rows = sign_ins.waiting(rec), employers.of(rec), []
    old = (datetime.datetime.now() - datetime.timedelta(CHECK_DAYS)).isoformat()
    for row in sign_ins.rows_of(rec):
        name, status, checked = sign_ins.name_of(row), row["status"], row["checked"]
        if status == "excluded" or sign_ins.is_site(row) and book.owns_site(name):
            continue
        jobs = len(waits.get(row["id"], ()))
        rows.append(
            {
                "id": row["id"],
                "name": name,
                "kind": row.get("kind", "site"),
                "status": status,
                "checked": minute(checked),
                "note": short(row.get("note"), 160),
                "fix": short(row.get("fix"), 200),
                "link": row.get("link", ""),
                "jobs": jobs,
                "needs": bool(sign_ins.needs_person(row, jobs)),
                "stale": status in sign_ins.OK and checked < old,
            }
        )
    return rows


# --- what to do ---


def actions(rec, apps, steps, logins):
    """One row for each thing the person can do now, then Claude's own work."""
    known = {app["id"] for app in apps}
    busy = set()  # the jobs that already have a row
    rows = _question_rows(rec, known, busy) + _todo_rows(rec, busy)
    rows += _step_rows(rec, steps, {(row["app"], row.get("due")) for row in rows})
    waits = sign_ins.waiting(rec)
    for login in logins:
        if login["needs"] and (login["jobs"] or login["kind"] != "site"):  # a site nothing waits for is no work
            rows.append(_login_row(rec, login, waits.get(login["id"], ())))
    rows += _claudes_rows(rec, {login["id"]: login for login in logins}, waits, busy, known)

    def order(row):
        due, since = row.get("due", ""), row.get("since", "")
        return ORDER.index(row["kind"]), not due, due, not since, since, row["key"]

    return sorted(rows, key=order)


def _row(key, kind, text, app="", **more):
    text = text if isinstance(text, dict) else short(text, 240)
    return {"key": key, "kind": kind, "text": text, "app": app, **{k: v for k, v in more.items() if v}}


def _link(rec, job_id):
    """Where the person goes for a job: its sign-in, else its form."""
    job = rec.jobs.get(job_id) or {}
    return links.sign_in_link(job, links.login_of(job)) or model.apply_url(job)


def _first_end(rec, ids):
    """When the first of these postings ends, as a time with its zone; "" when none says."""
    held = [rec.jobs[i] for i in ids if model.is_open(rec.jobs.get(i) or {})]
    ends = [end[0] for job in held if (end := model.ends_at(job))]
    return min(ends).isoformat(timespec="minutes") if ends else ""


def _question_rows(rec, known, busy):
    rows = []
    for qid, question in questions.all_of(rec).items():
        if question["status"] != "open":
            continue
        busy.update(question["jobs"])
        first, task = next((i for i in question["jobs"] if i in known), ""), question.get("task")
        if question["kind"] == "task":
            kind, link = TASK_KINDS.get(task, "todo"), question["link"]
        else:
            kind, link = "info", rec.env.get("QUESTIONS_PAGE") or _link(rec, first)
        ends = _first_end(rec, question["jobs"]) if task in questions.SIGN_INS else ""
        rows.append(_row(f"q:{qid}", kind, question["text"], first, link=link, since=question["asked"], ends=ends))
    return rows


def _todo_rows(rec, busy):
    """The to-dos of the jobs, and the waits that have none."""
    rows = []
    for job_id, job in rec.jobs.items():
        over, day = model.over(rec.all, job_id)
        for n, todo in enumerate(job.get("todo") or [], 1):
            if over and todo["since"] < day:
                continue  # what an ended job needed before
            busy.add(job_id)
            if todo["kind"] == "waiting":
                continue
            claudes = todo.get("owner") == "claude" and todo["kind"] not in ("urgent", "working")
            rows.append(_row(f"{job_id}:{n}", "queued" if claudes else todo["kind"], todo["text"], job_id,
                             link=todo.get("link") or _link(rec, job_id),
                             ends=_first_end(rec, [job_id]) if model.sign_in_todo(todo) else "",
                             **{key: todo.get(key) for key in ("where", "due", "since", "login")}))  # fmt: skip
        if job.get("waits_on") and job_id not in busy and job["status"] != "account-needed":
            busy.add(job_id)
            wait = job["waits_on"]
            rows.append(_row(f"{job_id}:wait", "todo", message("action.waits", what=short(wait["what"])),
                             job_id, link=_link(rec, job_id), since=wait["since"]))  # fmt: skip
    return rows


def _step_rows(rec, steps, dated):
    """The steps the person does alone by a day, unless a to-do says the same. dated: {(job, day)} of the to-dos."""
    rows = []
    for step in steps:
        day = step["due"] or step["date"]
        to_do = step["due"] or step["kind"] in model.TASKS and day >= model.today()
        if step["state"] == "upcoming" and to_do and (step["app"], day) not in dated:
            link = step["link"] or _link(rec, step["app"])
            rows.append(_row(f"{step['key']}:do", "task", step["step"], step["app"], due=day, link=link))
    return rows


def _login_row(rec, login, waiting):
    what = login["status"] if login["status"] in RECONNECT else "sign-in"
    text = message(f"action.{what}", name=no_pay(login["name"]))
    if login["jobs"]:
        text = message("action.waited-for", what=text, n=login["jobs"])
    if login["fix"]:
        text = message("action.fix", what=text, fix=login["fix"])
    return _row(f"login:{login['id']}", "click", text, login=login["id"], link=login["link"],
                since=login["checked"][:10], ends=_first_end(rec, waiting))  # fmt: skip


def _claudes_rows(rec, logins, waits, busy, known):
    """The open jobs nobody has to do anything for, one row for each reason."""
    groups = []  # (the row's key, job ids, the text's code, its values)
    for site, ids in sorted(waits.items()):
        if site not in logins:
            groups.append((f"site:{site}", ids, "no-login", {"site": no_pay(site)}))
        elif logins[site]["status"] in sign_ins.OK:
            groups.append((f"ready:{site}", ids, "signed-in", {"site": no_pay(logins[site]["name"])}))
    to_send, unread, new = [], [], []
    for job_id, job in rec.jobs.items():
        if job["status"] == "to-apply":
            to_send.append(job_id)
        elif job["status"] == "found" and job.get("unread"):
            unread.append(job_id)
        elif job["status"] in ("found", "pending"):
            new.append(job_id)
    groups += [("send", to_send, "send", {}), ("unread", unread, "unread", {}), ("new", new, "new", {})]
    rows = []
    for key, ids, code, values in groups:
        ids = [i for i in ids if i not in busy]
        shown = [i for i in ids if i in known]
        if ids:
            text = message(f"queued.{code}", n=len(ids), **values)
            rows.append(_row(f"queued:{key}", "queued", text, (*shown, "")[0], apps=shown))
    return rows


# --- the employers left out ---


def exclusions(rec):
    """One row for each employer that is excluded, or was when a job of it came up."""
    book = employers.of(rec)
    rows = {name: {"jobs": [], "left": False, "note": ""} for name in book.entries if book.excluded(name)}
    for job_id, job in rec.all.items():
        outcome = model.holder(rec.all, job_id).get("outcome") or {}
        left = outcome.get("kind") == "declined" and outcome.get("why") == "ethics"
        if job["status"] == "excluded" or left:
            name = book.match(job["employer"])[0] or job["employer"]
            row = rows.setdefault(name, {"jobs": [], "left": False, "note": ""})
            row["jobs"].append(job["title"])
            row["left"] = row["left"] or left
            said = outcome.get("reason") or job.get("note", "").removeprefix("employer excluded: ")
            row["note"] = row["note"] or said
    out = [_exclusion(book, name, **row) for name, row in rows.items()]
    return sorted(out, key=lambda row: (not row["withdrew"], row["employer"].lower()))


def _exclusion(book, name, jobs, left, note):
    """left: the person withdrew an application there; note: what the job's own record says."""
    reasons = book.exclusion(name)
    since = [d["date"] for d in reasons.by_person] or [f["checked"] for f in reasons.findings]
    since = since or [d["date"] for d in reasons.when_screened]
    facts = " · ".join(f["fact"] for f in reasons.findings if f.get("fact"))
    return {
        "employer": no_pay(name),
        "group": bool(book.entry(name).get("group")),
        "withdrew": left,
        "by": "decision" if reasons.by_person else "rules" if reasons.by_rule else "screening",
        "why": [{**row, "label": no_pay(row["label"])} for row in reasons.labels],
        "fact": no_pay(facts or note),
        "source": no_pay(next((f["source"] for f in reasons.findings if f["source"]), "")),
        "since": max(since, default=""),
        "jobs": [no_pay(job) for job in jobs],
    }


# --- the runs ---


def is_unfinished(log):
    """Whether the last run failed, was stopped or has no end."""
    last = runlog.last_run(log)
    return bool(last) and last["result"] != "ok" and not runlog.open_run(log)


def last_run(env, log):
    """How the last run went, and when the next one is. state: "" before the first, running or no-end for one that was
    started alone, else its result."""
    last, began = runlog.last_run(log), runlog.starts(log)[-1:]
    out = {"days": settings.value(env, "SEARCH_DAYS"), "time": settings.value(env, "SEARCH_TIME"), "state": ""}
    if last:
        started = last["result"] == "started"
        unended = "running" if runlog.open_run(log) else "no-end"
        out["state"] = unended if started else last["result"]
        out["began"] = minute(began[0]) if began else ""
        out["ended"] = "" if started else minute(last["time"])
    return out
