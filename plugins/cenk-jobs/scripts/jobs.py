"""What can happen to a job. Each function is one event: it changes the open records (store.edit) and returns the lines
to print, or ends the command with one line when the event cannot be.

    with store.edit(env) as rec:
        print("\\n".join(jobs.sent(rec, "J7", cv="Backend", letter="none")))

A plan with a text that is too long is refused; what already happened is cut and written, never lost.
"""

import datetime
import os
import re
import sys

import links
import model
import places
import web
from privacy import no_pay

# What a command may write on a job by hand; everything else has its own event.
FIELDS = (
    *("cv", "cv_variant", "letter", "url", "apply_url", "other_urls", "title", "company", "location", "country"),
    *("work_mode", "mode", "mode_key", "setup", "platform", "platform_key", "salary_note", "pay_posted", "grade"),
    *("repeat_of", "posted", "ends", "applied", "note", "found_by", "search", "found_term", "login"),
)
STEP_KEYS = ("name", "kind", "date", "time", "due", "with", "how", "link", "mail", "proposed", "event", "result")


def capped(what, text, happened):
    """(text, lines): the text inside its cap. Too long a plan ends the command; what happened is cut, and a line says
    so."""
    cap, text = model.CAPS[what], str(text or "").strip()
    if len(text) <= cap:
        return text, []
    if not happened:
        sys.exit(f"the {what} is {len(text)} characters, the cap is {cap}: shorten it")
    return model.shorten(text, cap), [f"the {what} was cut to {cap} characters (it had {len(text)})"]


def cv_names(env):
    """The CV versions the person has, by the files "<number> <name>.json"."""
    folder = os.path.join(env.home, "CVs", "versions")
    names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json")) if os.path.isdir(folder) else []
    return [n.split(" ", 1)[1] for n in names if n[0].isdigit() and " " in n]


def cv_name(text, names):
    """The CV version a name or a file names, "other" when none. Example: "Jane-Doe-CV-Backend-Lead.pdf"."""

    def key(name):
        name = os.path.basename(str(name or "").strip().replace("\\", "/")).split("-CV-", 1)[-1]
        name = re.sub(r"(?i)\.(pdf|json|docx?|txt|md|html?)$", "", re.sub(r"^\d+\s+", "", name))
        return re.sub(r"[\s_-]+", " ", places.jsenv.plain(name)).strip()

    return next((n for n in names if key(n) == key(text)), "other")


def fields(env, pairs, happened, command):
    """({key: value}, lines) of key=value words. A key or a value a job has no place for is refused in a plan, and left
    out with a line when it comes with something that happened."""
    out, said = {}, []

    def wrong(line):
        if not happened:
            sys.exit(line)
        said.append(f"left out: {line}")

    names = cv_names(env)
    lists = {"platform_key": model.PLATFORMS, "mode_key": model.MODES, "cv_variant": (*names, "other")}
    for pair in pairs:
        key, eq, value = str(pair).partition("=")
        if not eq or key not in FIELDS:
            wrong(f"{no_pay(key)[:30]} is no key of {command} (it takes {', '.join(FIELDS)})")
        elif key in lists and value not in lists[key]:
            wrong(f"{key} is one of {', '.join(lists[key])}: got {value[:40]!r}")
        elif key in ("applied", "posted") and value and not model.is_day(value):
            wrong(f"{key} is a day, YYYY-MM-DD: got {no_pay(value)[:30]!r}")
        elif key == "applied" and value > model.today():
            wrong(f"applied {value} is after today")
        elif key == "ends" and value and not model.ends_value(value):
            wrong("ends is a day, YYYY-MM-DD, or a time with its offset")
        elif key in ("url", "apply_url") and web.not_kept(key, value):
            wrong(web.not_kept(key, value))
        elif key == "other_urls":
            out[key] = [u.strip() for u in value.split(",") if u.strip() and not web.not_kept(key, u.strip())]
        elif key in ("found_by", "search", "found_term"):
            out.setdefault("found", {})[{"found_by": "by", "search": "search", "found_term": "term"}[key]] = value
        else:
            out[key] = model.ends_value(value) if key == "ends" else value
    if "note" in out:
        out["note"], cut = capped("note", out["note"], happened)
        said += cut
    if out.get("cv") and out["cv"] != "none":
        out.setdefault("cv_variant", cv_name(out["cv"], names))
    if out.get("platform"):
        out.setdefault("platform_key", links.platform_key(out["platform"]))
    return out, said


def _told(job_id, job, more=""):
    return f"{job_id} {job['employer']} {job['title'][:60]} -> {more or job['status']}"


def _history(job, note, **more):
    row = {"date": model.today(), "status": job["status"], "note": note}
    job.setdefault("history", []).append({**row, **{k: v for k, v in more.items() if v}})


# --- a job before it is sent ---


def add(rec, job_id, employer, title, url, given=None, note="added"):
    """A job as found."""
    fault = model.id_fault(job_id, rec.all) or web.not_kept("url", url)
    if fault:
        sys.exit(f"{fault}: not added")
    same = next(
        (j["employer"] for j in rec.all.values() if places.jsenv.plain(j["employer"]) == places.jsenv.plain(employer)),
        "",
    )
    job = {"employer": same or employer.strip(), "title": title.strip(), "status": "found", "url": url, **(given or {})}
    job.setdefault("note", "")
    rec.jobs[job_id] = job
    _history(job, job["note"] or note)
    return [f"added {job_id} {job['employer']} {job['title']}"]


def add_found(rec, search, name):
    """Every job of a search file ({companies: [{name, jobs: [...]}]}) that the records do not hold: [ids], lines."""
    known = {}
    for job_id, job in rec.all.items():
        known.setdefault(links.link_key(job.get("url")), job_id)
    added, said = [], []
    for company in search.get("companies") or []:
        for found in company.get("jobs") or []:
            employer, title, url = (
                str(v or "").strip() for v in (company.get("name"), found.get("title"), found.get("url"))
            )
            job_id = str(found.get("id") or "")
            twin = job_id if job_id in rec.jobs or job_id in rec.ended else known.get(links.link_key(url), "")
            if twin:
                said.append(
                    f"already there: {job_id} {employer} {title[:60]}" + (f" (as {twin})" if twin != job_id else "")
                )
                continue
            fault = (
                model.id_fault(job_id, rec.all)
                or web.not_kept("url", url)
                or ("" if employer and title and url else "no employer, title or link")
            )
            if fault:
                said.append(f"left out: {job_id or title}: {fault}")
                continue
            keys = {
                "date": "posted",
                "posted": "posted",
                "location": "location",
                "apply_url": "apply_url",
                "ends": "ends",
            }
            given = {keys[k]: str(found[k]) for k in keys if found.get(k)}
            given["ends"] = model.ends_value(given.get("ends"))
            if not model.is_day(given.get("posted", "")[:10]):
                given.pop("posted", None)
            if web.not_kept("apply_url", given.get("apply_url")) or given.get("apply_url") == url:
                given.pop("apply_url", None)
            found_by = {
                "by": found.get("found_by") or f"file:{name}",
                "search": found.get("search"),
                "term": found.get("found_term"),
            }
            given["found"] = {k: str(v) for k, v in found_by.items() if v}
            add(rec, job_id, employer, title, url, {k: v for k, v in given.items() if v}, f"added from {name}")
            known[links.link_key(url)] = job_id
            added.append(job_id)
    return added, said


def change(rec, job_id, status, note="", given=None, reason="", detail="", mark=None):
    """A job's new status, with its note and other keys. The state before stays in its history; a job that is sent or
    over loses the to-dos about getting it sent, and a wait ends with its status."""
    if status not in model.STATUSES:
        sys.exit(f"the status is one of {', '.join(model.STATUSES)}: got {status[:40]!r}")
    job, given = rec.find(job_id), dict(given or {})
    was, old_note = job["status"], job.get("note", "")
    if was == model.SENT and status in model.ENDED:
        sys.exit(f"{job_id} was sent: say what the employer or the person said: track.py outcome {job_id} "
                 "rejected|closed|declined <date>: nothing written")  # fmt: skip
    if was == model.SENT and status in model.OPEN:
        sys.exit(f"{job_id} was sent and stays so: a wait is track.py wait {job_id} ...: nothing written")
    note, said = capped("note", note or given.pop("note", ""), status == model.SENT or status in model.ENDED)
    if (
        status == was
        and note in ("", old_note)
        and (not reason or (reason, detail) == (job.get("reason"), job.get("reason_detail", "")))
        and all(job.get(k) == v for k, v in given.items())
        and not mark
    ):
        return [*said, f"{job_id}: nothing new"]
    job.update(given)
    if given.get("cv") == "none":
        job.pop("cv_variant", None)
    job["status"] = status
    if status == model.SENT:
        job["applied"] = job.get("applied") or model.today()
    if status != was or note or reason:
        job.pop("reason", None)
        job.pop("reason_detail", None)
        job.update({k: v for k, v in (("reason", reason), ("reason_detail", detail)) if v})
    job["note"] = note or old_note
    over = status != was and (status == model.SENT or status in model.ENDED)
    dropped = job.pop("todo", None) if over else None
    waited = job.pop("waits_on", None) if status != was or over else None
    _history(job, note, reason=reason, reason_detail=detail, todo_dropped=dropped, waits_on=waited, **(mark or {}))
    said.append(_told(job_id, job))
    if dropped:
        said.append(f"dropped {len(dropped)} to-do(s): " + "; ".join(t.get("text", "") for t in dropped))
    return said


def end(rec, job_id, reason, detail="", note=""):
    """A job that is over before it was sent, with the code that says why."""
    if reason not in model.REASONS:
        sys.exit(f"the reason is one of {', '.join(model.REASONS)}: got {no_pay(reason)[:40]!r}")
    if len(detail) > model.CAPS["detail"]:
        detail, note = "", f"{detail}; {note}" if note else detail
    note = note or reason + (f": {detail}" if detail else "")
    return change(rec, job_id, model.REASONS[reason], note, reason=reason, detail=detail)


def sent(rec, job_id, note="", given=None):
    """An application that went out."""
    given = dict(given or {})
    job, said = rec.find(job_id), []
    prepared = (job.get("prep") or {}).get("cv_pdf") or ""
    if given.get("cv") and "." not in os.path.basename(given["cv"]) and prepared:
        if cv_name(prepared, [given.get("cv_variant") or ""]) != "other":
            given["cv"] = prepared  # the file of the version that was named
    if not given.get("cv") and not job.get("cv"):
        said.append(f"{job_id}: no cv= named: say which CV went out")
    if not given.get("letter") and not job.get("letter"):
        said.append(f"{job_id}: no letter= named: say letter=<file>, or letter=none when none went out")
    return said + change(rec, job_id, model.SENT, note, given)


def role(rec, job_id, title):
    """The role the person is really in, when the posting was another one. The posting's fit goes to the history, so
    nothing judges the job by it again."""
    job, title = rec.find(job_id), " ".join(title.split())
    old = job["title"]
    _history(job, f"real role: {title}", posting_title=old, prep=job.pop("prep", None), grade=job.pop("grade", None))
    job["title"] = title
    return [f"{job_id} {job['employer']}: {old[:60]} -> {title}"]


# --- waits and to-dos ---


def wait(rec, job_id, status, what, link="", login="", question=""):
    """A job that waits on the person: what they do, where, and a to-do that says it. A sent job stays sent."""
    if status not in model.WAITING:
        sys.exit(f"a wait is one of {', '.join(model.WAITING)}: got {status[:40]!r}")
    job = rec.find(job_id)
    what, _ = capped("wait", what, False)
    login = login or (links.login_of(job) if status == "account-needed" else "")
    if status == "account-needed" and not login:
        sys.exit(f'which site wants the account? Say login="Workday · {job["employer"]}" or the like')
    link = link or links.sign_in_link(job, login) or model.apply_url(job)
    if job["status"] != model.SENT:
        job["status"], job["note"] = status, what
        job.pop("reason", None)
        job.pop("reason_detail", None)
        if (job.get("history") or [{}])[-1].get("status") != status or job["history"][-1].get("note") != what:
            _history(job, what)
    more = {"login": login, "question": question}
    job["waits_on"] = {
        "kind": model.WAITING[status],
        "since": model.today(),
        "what": what,
        **{k: v for k, v in more.items() if v},
    }
    item = {
        "kind": "click" if status == "account-needed" else "todo",
        "text": what,
        "since": model.today(),
        "owner": "person",
    }
    item.update({k: v for k, v in {"link": link, **more}.items() if v})
    if status != "account-needed":
        item.pop("login", None)
    job["todo"] = [t for t in job.get("todo") or [] if t.get("text") != what] + [item]
    return [_told(job_id, job, f"{job['status']}, waits on the person" if job["status"] == model.SENT else status)]


def _wait_over(job_id, job, note, dropped=None):
    """A wait that ended: a sent job stays sent, any other goes back to where it came from."""
    waited = job.pop("waits_on", None)
    if job["status"] != model.SENT:
        job["status"], job["note"] = model.waited_from(job), note
    _history(job, note, waits_on=waited, todo_dropped=dropped)
    return f"{job_id} {job['status']}"


def end_wait(rec, job_id, question="", note="answered"):
    """The wait for a question's answer is over, with its to-do."""
    job = rec.find(job_id)
    gone = [t for t in job.get("todo") or [] if t.get("question") == question]
    _drop(job, gone)
    if (job.get("waits_on") or {}).get("question") == question:
        return [_wait_over(job_id, job, model.shorten(note, model.CAPS["note"]), gone)]
    return []


def signed_in(rec, login, same_site):
    """The person signed in to a site: every job that waited for it goes on. same_site(name) tells whether a sign-in's
    name is this one."""
    freed, gone_n = [], 0
    for job_id, job in list(rec.jobs.items()):
        gone = [
            t for t in job.get("todo") or [] if t.get("kind") == "click" and t.get("login") and same_site(t["login"])
        ]
        waits = job.get("waits_on") or {}
        if waits.get("kind") == "account" and same_site(links.login_of(job)):
            _drop(job, gone)
            freed.append(_wait_over(job_id, job, model.shorten(f"signed in to {login}", model.CAPS["note"]), gone))
            gone_n += len(gone)
    return [
        f"signed in to {login}: {len(freed)} job(s) go on"
        + (": " + ", ".join(freed) if freed else "")
        + f", {gone_n} to-do(s) done"
    ]


def _drop(job, gone):
    left = [t for t in job.get("todo") or [] if not any(t is g for g in gone)]
    job.pop("todo", None)
    if left:
        job["todo"] = left


def todo_line(n, item):
    more = [f"{k} {item[k]}" for k in ("since", "due", "where", "login", "owner", "closes") if item.get(k)]
    return f"{n:2} {item['kind']:8} {item['text']}" + (f"  [{', '.join(more)}]" if more else "")


def todo_add(rec, job_id, kind, text, **more):
    """A to-do of the job: the person's, or Claude's with owner="claude"."""
    job = rec.find(job_id)
    if kind not in model.TODO_KINDS:
        sys.exit(f"a to-do's kind is one of {', '.join(model.TODO_KINDS)}: got {kind[:40]!r}")
    text, _ = capped("to-do", text, False)
    unknown = set(more) - {"where", "due", "link", "login", "since", "owner", "closes", "question"}
    if (
        not text
        or unknown
        or more.get("owner", "person") not in model.OWNERS
        or more.get("where", "pc") not in ("pc", "phone")
    ):
        sys.exit("a to-do needs its text, and takes where=pc|phone, due=, link=, login=, since=, question=, "
                 "owner=person|claude, closes=")  # fmt: skip
    if any(more.get(k) and not model.is_day(more[k]) for k in ("due", "since")):
        sys.exit("due and since are days, YYYY-MM-DD")
    if more.get("closes") and not model.CLOSES.fullmatch(more["closes"]):
        sys.exit(
            f"closes is step, answer, status, login:<site>, question:<id>, check, event or hand: got {more['closes'][:40]!r}"
        )
    item = {"kind": kind, "text": text, "since": model.today(), **{k: v for k, v in more.items() if v}}
    if kind == "working":
        item["owner"] = "claude"
    job["todo"] = [*(job.get("todo") or []), item]
    return [f"{job_id}: added {todo_line(len(job['todo']), item)}"]


def todo_done(rec, job_id, which):
    """To-dos that are done: a number of the list, "all", or kind=<kind>. The wait one stood for ends with it."""
    job = rec.find(job_id)
    todo = job.get("todo") or []
    key, _, value = which.partition("=")
    if which == "all":
        gone = todo
    elif which.isdigit() and 1 <= int(which) <= len(todo):
        gone = [todo[int(which) - 1]]
    elif key == "kind" and value in model.TODO_KINDS:
        gone = [t for t in todo if t.get("kind") == value]
    else:
        sys.exit(f"todo <id> done <n>|all|kind=<kind>: {job_id} has {len(todo)} to-do(s)")
    _drop(job, gone)
    said = [f"{job_id}: {len(gone)} to-do(s) done" + "".join(f"; {t['text']}" for t in gone)]
    waits = job.get("waits_on") or {}
    if waits and any(t["text"] == waits.get("what") for t in gone):
        said.append("the wait is over: " + _wait_over(job_id, job, "the wait is over", gone))
    return said


def moved(rec, job_id, *moves):
    """The to-dos of this hiring process that waited for one of these moves are done."""
    said = []
    for i in model.process(rec.jobs, job_id):
        job = rec.jobs.get(i) or {}
        gone = [t for t in job.get("todo") or [] if model.closes(t, job) in moves]
        if gone:
            _drop(job, gone)
            _history(job, "to-do met: " + ", ".join(moves), todo_dropped=gone)
            said += [f'{i}: the to-do "{t["text"]}" is met' for t in gone]
    return said


# --- after it is sent ---


def _process(rec, job_id):
    """The job that holds this one's hiring steps, for a job that was sent."""
    job = rec.find(job_id)
    if job.get("process_of"):
        job_id = job["process_of"]
        job = rec.find(job_id)
    if job["status"] != model.SENT:
        sys.exit(f"{job_id} is {job['status']}: steps, receipts and outcomes are for a job that was sent")
    return job_id, job


def _step_keys(pairs, emptied=False):
    out = {}
    for pair in pairs:
        key, eq, value = pair.partition("=")
        value = value.strip()
        if not eq or key not in STEP_KEYS or not (value or emptied):
            sys.exit(f"a step takes {', '.join(k + '=' for k in STEP_KEYS)}: got {pair[:60]!r}")
        if value and key in ("date", "due") and not model.is_day(value):
            sys.exit(f"{key} is a day, YYYY-MM-DD: got {value!r}")
        if value and key == "time" and not re.fullmatch(r"\d{1,2}:\d{2}(-\d{1,2}:\d{2})?", value):
            sys.exit(f"time is HH:MM or HH:MM-HH:MM: got {value!r}")
        for name, allowed in (("proposed", ("yes", "no")), ("kind", model.STEP_KINDS), ("result", model.STEP_RESULTS)):
            if value and key == name and value not in allowed:
                sys.exit(f"{key} is one of {', '.join(allowed)}: got {value!r}")
        if key == "name":
            value, _ = capped("step name", value, False)
        out[key] = value == "yes" if key == "proposed" else value
    return out


def _step_whole(step):
    return bool(step.get("name")) and bool(step.get("date") or step.get("due") or step.get("proposed"))


def _results(job, event):
    """What an event says about the steps held before it: a next one means they were passed; a rejection means the last
    one was not; any outcome ends the waiting for a result nobody told."""
    held = [s for s in job.get("steps") or [] if model.step_end(s) == "done"]
    for step in held:
        last, was = step is held[-1], step.get("result", "")
        new = was
        if event == "next":
            new = "passed" if was == "waiting" or last and was != "failed" else was
        elif event == "rejected" and last and was in ("", "waiting"):
            new = "failed"
        elif was == "waiting":
            new = ""
        step.pop("result", None)
        if new:
            step["result"] = new


def step_add(rec, job_id, pairs):
    """A next hiring step: with a day, a day it is due by, or proposed=yes while the employer has set none."""
    owner, job = _process(rec, job_id)
    step = {k: v for k, v in _step_keys(pairs).items() if v}
    if not _step_whole(step) or step.get("result"):
        sys.exit('step add needs name="<step>" and date=<day>, or due=<day>, or proposed=yes while no day is set')
    step.setdefault("kind", model.step_kind(step["name"]))
    step["added"] = model.today()
    said = []
    if job.get("outcome"):  # it goes on after all
        job.setdefault("outcomes_before", []).append({**job.pop("outcome"), "until": model.today()})
        said.append(f"{owner}: its process had ended; it goes on")
    _results(job, "next")
    job.setdefault("steps", []).append(step)
    when = step.get("date") or (f"due {step['due']}" if step.get("due") else "proposed, no day yet")
    said.append(f"{owner} step {len(job['steps'])}: {step['name']} ({step['kind']}), {when}")
    return said + moved(rec, owner, "step", "answer")


def _step(job_id, job, n):
    steps = job.get("steps") or []
    if not str(n).isdigit() or not 1 <= int(n) <= len(steps):
        sys.exit(f"{job_id} has {len(steps)} step(s)" + "".join(f"; {i} {s['name']}" for i, s in enumerate(steps, 1)))
    return steps[int(n) - 1]


def step_end(rec, job_id, how, n, day=""):
    """A step that was held (done), cancelled, or never took place (not_held)."""
    owner, job = _process(rec, job_id)
    step, day = _step(owner, job, n), day or model.today()
    if not model.is_day(day):
        sys.exit(f"the day is YYYY-MM-DD: got {day!r}")
    for key in (*model.STEP_ENDS, "result"):
        if key != "result" or how != "done":
            step.pop(key, None)
    step[how] = day
    if how == "done":
        step.setdefault("result", "waiting")
        if job.get("outcome"):
            _results(job, job["outcome"]["kind"])
    return [f"{owner} step {n} {step['name']}: {model.STEP_ENDS[how]} {day}", *_event_done(job_id, job, n)]


def step_answered(rec, job_id, n, by, day=""):
    """The person's answer to a step's message went out, by any channel."""
    owner, job = _process(rec, job_id)
    step, day = _step(owner, job, n), day or model.today()
    if by not in model.CHANNELS or not model.is_day(day) or day > model.today():
        sys.exit(f"step <id> answered <n> {'|'.join(model.CHANNELS)} [<day, not after today>]")
    step["answered"] = {"by": by, "date": day}
    return [f"{owner} step {n} {step['name']}: answered by {by} {day}"]


def step_set(rec, job_id, n, pairs):
    """A step's keys changed; an empty value takes a key out."""
    owner, job = _process(rec, job_id)
    step = _step(owner, job, n)
    new = dict(step)
    for key, value in _step_keys(pairs, emptied=True).items():
        new.pop(key, None)
        if value:
            new[key] = value
    if not _step_whole(new):
        sys.exit(f"{owner} step {n}: a step keeps its name and a day (or due=, or proposed=yes): nothing written")
    if new.get("result") and model.step_end(new) != "done":
        sys.exit(f"{owner} step {n}: a result is for a step that was held: step {job_id} done {n} first")
    step.clear()
    step.update(new)
    return [
        f"{owner} step {n} {step['name']}: {', '.join(pairs)}",
        *(_event_done(owner, job, n) if step.get("event") else []),
    ]


def _event_done(job_id, job, n):
    gone = [t for t in job.get("todo") or [] if t.get("text") == model.CALENDAR.format(n=n)]
    _drop(job, gone)
    return [f'{job_id}: the to-do "{t["text"]}" is done' for t in gone]


ROLE_GONE = re.compile(
    r"(?i)\b(?:filled|no longer (?:open|available|hiring)|(?:position|role|posting|vacancy|job)"
    r" (?:has been |was |is )?(?:closed|cancell?ed|withdrawn|put on hold|on hold|paused))\b"
)


def outcome(rec, job_id, kind, day, reason="", mail="", why="", category=""):
    """How a process ended: rejected, closed (the role itself ended) or declined (the person withdrew, why says it)."""
    if kind not in (*model.OUTCOMES, "withdrawn"):
        sys.exit(f"an outcome is one of {', '.join(model.OUTCOMES)}: got {kind[:40]!r}")
    if not model.is_day(day) or day > model.today():
        sys.exit(f"the outcome's day is YYYY-MM-DD and not after today: got {day!r}")
    if kind == "rejected" and ROLE_GONE.search(reason):
        sys.exit(f"{job_id}: that reason says the role ended: track.py outcome {job_id} closed {day}: nothing written")
    kind = "declined" if kind == "withdrawn" else kind
    if kind == "declined" and (why or "other") not in model.WHY or kind != "declined" and (why or category):
        sys.exit(f"why= is for declined, one of {', '.join(model.WHY)}")
    owner, job = _process(rec, job_id)
    reason, said = capped("outcome reason", reason, True)
    if job.get("outcome"):
        job.setdefault("outcomes_before", []).append({**job["outcome"], "until": model.today()})
    more = {"reason": reason, "mail": mail, "why": (why or "other") if kind == "declined" else "", "category": category}
    job["outcome"] = {"kind": kind, "date": day, **{k: v for k, v in more.items() if v}}
    _results(job, kind)
    said.append(f"{owner} -> {kind} {day}" + (f" ({reason})" if reason else ""))
    left = job.pop("todo", None)
    if left:  # about a process that is over
        _history(job, f"{kind} {day}", todo_dropped=left)
        said.append(f"dropped {len(left)} to-do(s): " + "; ".join(t["text"] for t in left))
    return said + moved(rec, owner, "answer")


def received(rec, job_id, day, mail=""):
    """The automatic receipt of an application: a word from the employer, no answer yet."""
    if not model.is_day(day) or day > model.today():
        sys.exit(f"the receipt's day is YYYY-MM-DD and not after today: got {day!r}")
    owner, job = _process(rec, job_id)
    if str((job.get("receipt") or {}).get("date") or "") >= day:
        return [f"{owner}: a receipt of {job['receipt']['date']} is there already"]
    job["receipt"] = {"date": day, **({"mail": mail} if mail else {})}
    return [f"{owner} receipt {day}", *moved(rec, owner, "answer")]


# --- housekeeping, once a run ---


def posting_ended(rec, questions):
    """Jobs whose posting ended while the person still had to sign in: closed. questions: the Questions page's items."""
    now, said = datetime.datetime.now().astimezone(), []
    asked = {
        j
        for q in questions.values()
        if q.get("status") == "open" and q.get("task") in ("sign-in", "sign-up")
        for j in q.get("jobs") or []
    }
    for job_id, job in list(rec.jobs.items()):
        end_at = model.ends_at(job)
        waits = (
            job["status"] == "account-needed"
            or job_id in asked
            or any(model.sign_in_todo(t) for t in job.get("todo") or [])
        )
        if end_at and end_at[0] <= now and waits and model.is_open(job):
            said += end(
                rec,
                job_id,
                "posting-closed",
                note=f"the posting ended {model.ends_text(end_at, now)} with its sign-in open",
            )
    return said


KEEP_DAYS = 7  # a sent job stays among the open ones this long after its outcome


def archive(rec):
    """The jobs that are over go to the ended ones: not one with a to-do, a step to come or a shared process. A write to
    an ended job brings it back by itself (Records.find)."""
    shared = {i for i, j in rec.jobs.items() if j.get("process_of")} | {
        j["process_of"] for j in rec.jobs.values() if j.get("process_of")
    }
    limit = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    moved = []
    for job_id, job in list(rec.jobs.items()):
        how, day = model.over(rec.jobs, job_id)
        if how and not job.get("todo") and job_id not in shared and (model.is_ended(job) or day < limit):
            rec.ended[job_id] = rec.jobs.pop(job_id)
            moved.append(job_id)
    return moved
