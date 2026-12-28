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

import jsenv
import links
import model
import web
from privacy import no_pay

# What a command may write on a job by hand; everything else has its own event.
FIELDS = (
    *("cv", "cv_variant", "letter", "url", "apply_url", "other_urls", "title", "company", "location", "country"),
    *("work_mode", "mode", "mode_key", "setup", "platform", "platform_key", "salary_note", "pay_posted", "grade"),
    *("repeat_of", "posted", "ends", "applied", "note", "found_by", "search", "found_term", "login"),
)
FOUND = {"found_by": "by", "search": "search", "found_term": "term"}  # kept together, as the job's "found"
TODO_KEYS = ("where", "due", "link", "login", "since", "owner", "closes", "question")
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
    folder = env.path("CV_VERSIONS_DIR")
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    return [found[1] for file in files if (found := re.fullmatch(r"\d+ (.+)\.json", file))]


def cv_name(text, names):
    """The CV version a name or a file names, "other" when none. Example: "Jane-Doe-CV-Backend-Lead.pdf"."""

    def key(name):
        name = os.path.basename(str(name or "").strip().replace("\\", "/")).split("-CV-", 1)[-1]
        name = re.sub(r"^\d+\s+", "", name)
        name = re.sub(r"(?i)\.(pdf|json|docx?|txt|md|html?)$", "", name)
        return re.sub(r"[\s_-]+", " ", jsenv.plain(name)).strip()

    return next((n for n in names if key(n) == key(text)), "other")


def _word_fault(key, value, names):
    """Why a key=value word cannot be written on a job; "" when it can. names: the person's CV versions."""
    if key not in FIELDS:
        return f"{no_pay(key)[:30]} is no key of a job (it takes {', '.join(FIELDS)})"
    allowed = {"platform_key": model.PLATFORMS, "mode_key": model.MODES, "cv_variant": (*names, "other")}.get(key)
    if allowed and value not in allowed:
        return f"{key} is one of {', '.join(allowed)}: got {value[:30]!r}"
    if key in ("url", "apply_url"):
        return web.not_kept(key, value)
    if not value:
        return ""
    if key in ("applied", "posted") and not model.is_day(value):
        return f"{key} is a day, YYYY-MM-DD: got {no_pay(value)[:30]!r}"
    if key == "applied" and value > model.today():
        return f"applied {value} is after today"
    if key == "ends" and not model.ends_value(value):
        return "ends is a day, YYYY-MM-DD, or a time with its offset"
    return ""


def fields(env, words, happened):
    """({key: value}, lines) of key=value words. A key or a value a job has no place for is refused in a plan, and left
    out with a line when it comes with something that happened."""
    out, said, names = {}, [], cv_names(env)
    for word in words:
        key, _, value = word.partition("=")
        fault = _word_fault(key, value, names)
        if fault and not happened:
            sys.exit(fault)
        if fault:
            said.append(f"left out: {fault}")
        elif key == "other_urls":
            out[key] = [u.strip() for u in value.split(",") if u.strip() and not web.not_kept(key, u.strip())]
        elif key in FOUND:
            out.setdefault("found", {})[FOUND[key]] = value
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
    known = {jsenv.plain(job["employer"]): job["employer"] for job in rec.all.values()}
    employer = known.get(jsenv.plain(employer), employer.strip())  # one spelling for one employer
    job = {"employer": employer, "title": title.strip(), "status": "found", "url": url, "note": "", **(given or {})}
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
        employer = str(company.get("name") or "").strip()
        for found in company.get("jobs") or []:
            job_id, title, url = (str(found.get(key) or "").strip() for key in ("id", "title", "url"))
            twin = job_id if rec.job(job_id) else known.get(links.link_key(url), "")
            if twin:
                other = f" (as {twin})" if twin != job_id else ""
                said.append(f"already there: {job_id} {employer} {title[:60]}{other}")
                continue
            fault = model.id_fault(job_id, rec.all) or web.not_kept("url", url)
            if not (employer and title and url):
                fault = fault or "no employer, title or link"
            if fault:
                said.append(f"left out: {job_id or title}: {fault}")
                continue
            add(rec, job_id, employer, title, url, _keys_of_found(found, url, name), f"added from {name}")
            known[links.link_key(url)] = job_id
            added.append(job_id)
    return added, said


def _keys_of_found(found, url, name):
    """What a job keeps of its row in a search file."""
    day, form = str(found.get("posted") or found.get("date") or ""), str(found.get("apply_url") or "")
    by = {"by": found.get("found_by") or f"file:{name}", "search": found.get("search"), "term": found.get("found_term")}
    keys = {
        "posted": day if model.is_day(day[:10]) else "",
        "location": str(found.get("location") or ""),
        "apply_url": "" if form == url or web.not_kept("apply_url", form) else form,
        "ends": model.ends_value(found.get("ends")),
        "found": {k: str(v) for k, v in by.items() if v},
    }
    return {k: v for k, v in keys.items() if v}


def change(rec, job_id, status, note="", given=None, reason="", detail="", mark=None):
    """A job's new status, with its note and other keys. The state before stays in its history; a job that is sent or
    over loses the to-dos about getting it sent, and a wait ends with its status. mark: more keys of the history row."""
    if status not in model.STATUSES:
        sys.exit(f"the status is one of {', '.join(model.STATUSES)}: got {status[:40]!r}")
    job, given = rec.find(job_id), dict(given or {})
    was, old_note = job["status"], job.get("note", "")
    _refuse_unsent(job_id, was, status)
    settled = status == model.SENT or status in model.ENDED
    note, said = capped("note", note or given.pop("note", ""), settled)
    same_reason = not reason or (reason, detail) == (job.get("reason"), job.get("reason_detail", ""))
    same_keys = all(job.get(k) == v for k, v in given.items())
    if status == was and note in ("", old_note) and same_reason and same_keys and not mark:
        return [*said, f"{job_id}: nothing new"]
    job.update(given)
    if given.get("cv") == "none":
        job.pop("cv_variant", None)
    job["status"], job["note"] = status, note or old_note
    if status == model.SENT:
        job["applied"] = job.get("applied") or model.today()
    if status != was or note or reason:
        _forget_reason(job)
        job.update({k: v for k, v in (("reason", reason), ("reason_detail", detail)) if v})
    dropped = waited = None
    if status != was:
        waited = job.pop("waits_on", None)
        dropped = job.pop("todo", None) if settled else None
    _history(job, note, reason=reason, reason_detail=detail, todo_dropped=dropped, waits_on=waited, **(mark or {}))
    return [*said, _told(job_id, job), *_dropped_line(dropped)]


def _refuse_unsent(job_id, was, status):
    """What was sent stays sent: its end is an outcome, its wait a wait."""
    if was == model.SENT and status in model.ENDED:
        sys.exit(f"{job_id} was sent: say what the employer or the person said: track.py outcome {job_id} "
                 "rejected|closed|declined <date>: nothing written")  # fmt: skip
    if was == model.SENT and status in model.OPEN:
        sys.exit(f"{job_id} was sent and stays so: a wait is track.py wait {job_id} ...: nothing written")


def _forget_reason(job):
    job.pop("reason", None)
    job.pop("reason_detail", None)


def _dropped_line(todo):
    return [f"dropped {len(todo)} to-do(s): " + "; ".join(t["text"] for t in todo)] if todo else []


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
    names_a_version = given.get("cv") and "." not in os.path.basename(given["cv"])
    if names_a_version and cv_name(prepared, [given.get("cv_variant", "")]) != "other":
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
    job, today, for_account = rec.find(job_id), model.today(), status == "account-needed"
    what, _ = capped("wait", what, False)
    login = login or (links.login_of(job) if for_account else "")
    if for_account and not login:
        sys.exit(f'which site wants the account? Say login="Workday · {job["employer"]}" or the like')
    if job["status"] != model.SENT:
        job["status"], job["note"] = status, what
        _forget_reason(job)
        before = (job.get("history") or [{}])[-1]
        if (before.get("status"), before.get("note")) != (status, what):
            _history(job, what)
    waits = {"kind": model.WAITING[status], "since": today, "what": what, "login": login, "question": question}
    job["waits_on"] = {k: v for k, v in waits.items() if v}
    item = {
        "kind": "click" if for_account else "todo",
        "text": what,
        "since": today,
        "owner": "person",
        "link": link or links.sign_in_link(job, login) or model.apply_url(job),
        "login": login if for_account else "",
        "question": question,
    }
    others = [t for t in job.get("todo") or [] if t["text"] != what]
    job["todo"] = [*others, {k: v for k, v in item.items() if v}]
    return [_told(job_id, job, f"{job['status']}, waits on the person" if job["status"] == model.SENT else status)]


def _wait_over(job, note, done=()):
    """A wait that ended, with the to-do that says it and the other ones done: a sent job stays sent, any other goes
    back to where it came from."""
    waited = job.pop("waits_on")
    done = [t for t in job.get("todo") or [] if t in done or t["text"] == waited.get("what")]
    _drop(job, done)
    if job["status"] != model.SENT:
        job["status"], job["note"] = model.waited_from(job), note
    _history(job, note, waits_on=waited, todo_dropped=done)
    return done


def _met(rec, note, meets, frees):
    """The person did what some jobs waited for: ([ids of the jobs that go on], how many to-dos are done). meets(word)
    tells whether a to-do that closes by this word is done, frees(job, wait) whether a wait is over."""
    note, freed, n = model.shorten(note, model.CAPS["note"]), [], 0
    for job_id, job in list(rec.jobs.items()):
        done = [t for t in job.get("todo") or [] if meets(model.closes(t, job))]
        if job.get("waits_on") and frees(job, job["waits_on"]):
            done = _wait_over(job, note, done)
            freed.append(job_id)
        elif done:
            _drop(job, done)
            _history(job, note, todo_dropped=done)
        n += len(done)
    return freed, n


def answered(rec, question):
    """The person answered a question: the ids of the jobs that go on."""
    return _met(rec, f"answered: {question}", lambda word: word == f"question:{question}",
                lambda job, wait: wait.get("question") == question)[0]  # fmt: skip


def signed_in(rec, login, same_site):
    """The person signed in to a site. same_site(name) tells whether a sign-in's name is this one."""
    freed, n = _met(rec, f"signed in to {login}",
                    lambda word: word.startswith("login:") and same_site(word.removeprefix("login:")),
                    lambda job, wait: wait.get("kind") == "account" and same_site(links.login_of(job)))  # fmt: skip
    ids = ": " + ", ".join(freed) if freed else ""
    return [f"signed in to {login}: {len(freed)} job(s) go on{ids}, {n} to-do(s) done"]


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
    if not text:
        sys.exit("a to-do needs its text")
    for key, allowed in (("where", ("pc", "phone")), ("owner", model.OWNERS)):
        if more.get(key) and more[key] not in allowed:
            sys.exit(f"{key} is one of {', '.join(allowed)}: got {more[key][:40]!r}")
    if any(more.get(k) and not model.is_day(more[k]) for k in ("due", "since")):
        sys.exit("due and since are days, YYYY-MM-DD")
    if more.get("closes") and not model.CLOSES.fullmatch(more["closes"]):
        sys.exit("closes: step, answer, status, login:<site>, question:<id>, check, event or hand")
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
    said = [f"{job_id}: {len(gone)} to-do(s) done" + "".join(f"; {t['text']}" for t in gone)]
    waited_for = (job.get("waits_on") or {}).get("what")
    if waited_for and any(t["text"] == waited_for for t in gone):
        _wait_over(job, "the wait is over", gone)
        said.append(f"the wait is over: {job_id} {job['status']}")
    else:
        _drop(job, gone)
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
    """{key: value} of a step's key=value words, each checked. emptied: a key with no value is one to take out."""
    allowed = {"proposed": ("yes", "no"), "kind": model.STEP_KINDS, "result": model.STEP_RESULTS}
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
        if value and key in allowed and value not in allowed[key]:
            sys.exit(f"{key} is one of {', '.join(allowed[key])}: got {value!r}")
        if key == "name":
            value, _ = capped("step name", value, False)
        out[key] = value == "yes" if key == "proposed" else value
    return out


def _is_whole(step):
    """Whether a step has its name, and its day or a word on why it has none."""
    return bool(step.get("name")) and bool(step.get("date") or step.get("due") or step.get("proposed"))


def _results(job, event):
    """What an event says about the steps held before it: a next one means they were passed; a rejection means the last
    one was not; any outcome ends the waiting for a result nobody told."""
    held = [s for s in job.get("steps") or [] if model.step_end(s) == "done"]
    if not held:
        return
    for step in held:
        if step.get("result") == "waiting":
            del step["result"]
            if event == "next":
                step["result"] = "passed"
    if event == "next" and held[-1].get("result") != "failed":
        held[-1]["result"] = "passed"
    if event == "rejected" and not held[-1].get("result"):
        held[-1]["result"] = "failed"


def step_add(rec, job_id, pairs):
    """A next hiring step: with a day, a day it is due by, or proposed=yes while the employer has set none."""
    owner, job = _process(rec, job_id)
    step = {k: v for k, v in _step_keys(pairs).items() if v}
    if not _is_whole(step) or step.get("result"):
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
    for key in model.STEP_ENDS:
        step.pop(key, None)
    step[how] = day
    if how == "done":
        step.setdefault("result", "waiting")
        if job.get("outcome"):
            _results(job, job["outcome"]["kind"])
    else:
        step.pop("result", None)
    return [f"{owner} step {n} {step['name']}: {model.STEP_ENDS[how]} {day}", *_event_done(owner, job, n)]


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
    if not _is_whole(new):
        sys.exit(f"{owner} step {n}: a step keeps its name and a day (or due=, or proposed=yes): nothing written")
    if new.get("result") and model.step_end(new) != "done":
        sys.exit(f"{owner} step {n}: a result is for a step that was held: step {job_id} done {n} first")
    step.clear()
    step.update(new)
    said = [f"{owner} step {n} {step['name']}: {', '.join(pairs)}"]
    return said + (_event_done(owner, job, n) if step.get("event") else [])


def _event_done(job_id, job, n):
    """The to-do to put this step into the calendar is done."""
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
    return [*said, *_dropped_line(left), *moved(rec, owner, "answer")]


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
    now, said, asked = datetime.datetime.now().astimezone(), [], set()
    for question in questions.values():
        if question.get("status") == "open" and question.get("task") in ("sign-in", "sign-up"):
            asked.update(question.get("jobs") or [])
    for job_id, job in list(rec.jobs.items()):
        end_at = model.ends_at(job)
        if not model.is_open(job) or not end_at or end_at[0] > now:
            continue
        to_sign_in = any(model.sign_in_todo(t) for t in job.get("todo") or [])
        if job["status"] == "account-needed" or job_id in asked or to_sign_in:
            note = f"the posting ended {model.ends_text(end_at, now)} with its sign-in open"
            said += end(rec, job_id, "posting-closed", note=note)
    return said


KEEP_DAYS = 7  # a sent job stays among the open ones this long after its outcome


def archive(rec):
    """The jobs that are over go to the ended ones: not one with a to-do, a step to come or a shared process. A write to
    an ended job brings it back by itself (Records.find). Returns their ids."""
    shared = set()
    for job_id, job in rec.jobs.items():
        if job.get("process_of"):
            shared |= {job_id, job["process_of"]}
    limit = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    moved = []
    for job_id, job in list(rec.jobs.items()):
        how, day = model.over(rec.jobs, job_id)
        if how and not job.get("todo") and job_id not in shared and (model.is_ended(job) or day < limit):
            rec.ended[job_id] = rec.jobs.pop(job_id)
            moved.append(job_id)
    return moved
