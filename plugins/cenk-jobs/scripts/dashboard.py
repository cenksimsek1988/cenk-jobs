"""The person's two pages, made from the records: the dashboard and the Questions page.

dashboard.py render <folder> [--calendar <events>]   both pages as <folder>/<page>/index.html, and what to publish
dashboard.py published <folder> <page> [<page>]      the pages were published over their links: remembered
dashboard.py check                                   whether the published pages still say what the records say

--calendar: the calendar's events for the next 60 days, as Google Calendar's list_events answers (JSON), or one line
an event: id<TAB>title<TAB>start<TAB>color id<TAB>job id. The job-search ones are kept for the next render.

The page itself decides what depends on the reader's day: what is late, urgent or tomorrow. Here every row says only what
the records say. Pay figures never go into a page.
"""

import argparse
import copy
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employerlib  # noqa: E402
import folders  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import links  # noqa: E402
import logins as sign_ins  # noqa: E402
import model  # noqa: E402
import questions  # noqa: E402
import reposts  # noqa: E402
import runlog  # noqa: E402
import store  # noqa: E402
from privacy import no_pay  # noqa: E402

TEMPLATES = jsenv.SCRIPTS.parent / "templates"
PAGES = {  # page: its template, its title, the setting that holds its link
    "dashboard": ("dashboard", "cenk-jobs · Job applications", "DASHBOARD_URL"),
    "questions": ("questions", "cenk-jobs · Questions for you", "QUESTIONS_PAGE"),
}
STAGES = {
    "approved": "Moving forward",
    "pending": "Waiting for reply",
    "no-answer": "No answer",
    "rejected": "Rejected",
    "closed": "Closed",
    "declined": "Declined",
}
HELD, NOT_SENT = "Waiting after a step", "Not sent"
IDLE_DAYS = 7  # a process with nothing ahead and no step held in these days waits for the employer
CHECK_DAYS = 3  # a sign-in checked longer ago may have ended
SIGNED_IN = ("connected", "signed-in")
TASK_ROWS = {"sign-in": "click", "sign-up": "click", "ai-interview": "task", "test": "task"}
ORDER = ("urgent", "working", "task", "click", "todo", "info", "queued")


def short(text, n=220):
    text = no_pay(re.sub(r"\s+", " ", str(text or "")).strip())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


# --- the applications and their steps ---


def steps_of(rec):
    """One row a hiring step, on the job that holds the process; also: the other jobs that share it."""
    rows, shared = [], {}
    for job_id, job in rec.all.items():
        if job.get("process_of"):
            shared.setdefault(job["process_of"], []).append(job_id)
    for job_id, job in rec.all.items():
        over = model.over(rec.all, job_id)[0]
        waits = [t for t in job.get("todo") or [] if t["kind"] == "waiting" and not over]
        for n, step in enumerate(job.get("steps") or [], 1):
            last = max(step.get("date") or "", step.get("due") or "")
            state = model.step_end(step) or (
                "ended"
                if job.get("outcome")
                else "proposed"
                if step.get("proposed") or not last
                else "upcoming"
                if last >= model.today()
                else "past"
            )
            done = step.get("done")
            rows.append(
                {
                    "key": f"{job_id}#{n}",
                    "app": job_id,
                    "n": n,
                    "step": no_pay(step["name"]),
                    "kind": step.get("kind", ""),
                    "date": step.get("date", ""),
                    "time": step.get("time", ""),
                    "due": step.get("due", ""),
                    "done": done if model.is_day(done) else "",
                    "detail": short(", ".join(filter(None, (step.get("with"), step.get("how")))), 160),
                    "state": state,
                    "link": step.get("mail", ""),
                    "awaits": "",
                    "since": "",
                    "also": shared.get(job_id, []),
                }
            )
        if waits:
            since, texts = min(t.get("since", "") for t in waits), [short(t["text"]) for t in waits]
            wait = {"awaits": "; ".join(texts), "since": since}
            held = [r for r in rows if r["app"] == job_id and r["state"] == "done"]
            if held:
                held[-1].update(wait)
            else:
                base = {"key": f"{job_id}#wait", "app": job_id, "n": 0, "kind": "", "time": "", "due": "", "done": ""}
                rows.append({**base, "step": "Waiting: " + wait["awaits"], "date": wait["since"], "detail": "",
                             "state": "waiting", "link": "", "also": [], **wait})  # fmt: skip
    return rows


def stage_of(rec, job_id, steps):
    """The page's word for where an application stands: a process with nothing ahead waits after its step."""
    stage = model.stage(rec.all, job_id)
    if stage != "approved":
        return STAGES.get(stage, STAGES["pending"])
    limit = (datetime.date.today() - datetime.timedelta(IDLE_DAYS)).isoformat()
    mine = [s for s in steps if s["app"] == job_id or job_id in s["also"]]
    ahead = any(s["state"] in ("upcoming", "proposed", "past") for s in mine)
    fresh = any(s["state"] == "done" and (s["done"] or s["date"]) >= limit for s in mine)
    return STAGES["approved"] if ahead or fresh else HELD


def status_of(rec, job_id, job, stage):
    how, day = model.over(rec.all, job_id)
    if not model.is_sent(job):
        waits = (job.get("waits_on") or {}).get("what")
        return f"not sent: {waits or job.get('note') or 'not prepared yet'}"
    outcome = model.holder(rec.all, job_id).get("outcome") or {}
    reason = ": " + outcome["reason"] if outcome.get("reason") else ""
    return {
        "Moving forward": "moving forward",
        HELD: "waiting for the employer after a step",
        "Waiting for reply": "sent, waiting for a reply",
        "No answer": f"sent, no answer for {model.NO_ANSWER_DAYS} days (last word {model.last_word(rec.all, job_id)})",
        "Declined": f"declined by you on {day} ({outcome.get('why') or 'other'}){reason}",
    }.get(stage, f"{how} on {day}{reason}")


def applications(rec, steps, view):
    old = jobstore.Store(rec.env, rec)
    again = {j["id"]: first for first, j in reposts.repeat_pairs(old.jobs("all"), old.pipeline("all"),
                                                                 rec["offers"].get("jobs") or {})}  # fmt: skip
    rows = []
    for job_id, job in rec.all.items():
        sent = model.is_sent(job)
        if not sent and not (model.is_open(job) and view(job["employer"])[0] != "exclude"):
            continue
        stage = stage_of(rec, job_id, steps) if sent else NOT_SENT
        cv = str(job.get("cv") or (job.get("prep") or {}).get("cv_pdf") or "").replace("\\", "/").split("/")[-1]
        rows.append(
            {
                "id": job_id,
                "stage": stage,
                "company": no_pay(job["employer"]),
                "role": no_pay(job["title"]),
                "applied": job.get("applied", "") if sent else "",
                "where": no_pay(", ".join(filter(None, (job.get("location"), job.get("mode"))))),
                "cv": re.sub(r"^.*?-CV-|\.pdf$", "", cv).replace("-", " "),
                "status": short(status_of(rec, job_id, job, stage), 160),
                "again": f"re-application of {again[job_id]}" if job_id in again else "",
                "ended": "yes" if stage in ("Rejected", "Closed", "Declined") else "",
                "folder": no_pay(os.path.basename(folders.folder(rec.env, job_id, job))),
                "warn": "; ".join(
                    short(f"{w['label']} ({w['level']}): {w['fact']}", 150) for w in view(job["employer"])[2][:2]
                ),
            }
        )
    stages = [STAGES["approved"], HELD, *list(STAGES.values())[1:], NOT_SENT]
    return sorted(rows, key=lambda r: (stages.index(r["stage"]), r["applied"], r["id"]))


# --- the sign-ins ---


def logins_of(rec, excluded):
    """(rows of the page, {site: the ids of the open jobs that wait for its sign-in})."""
    held, waits = sign_ins.rows_of(rec), sign_ins.waiting(rec)
    old, rows = datetime.datetime.now() - datetime.timedelta(CHECK_DAYS), []
    for row in held:
        site = row.get("kind", "site") == "site"
        if row.get("status") == "excluded" or row.get("kind") == "employer":
            continue
        if site and employerlib.excluded_site(row, excluded, ()):
            continue
        checked, status = str(row.get("checked") or "")[:16], row.get("status", "unknown")
        n = len(waits.get(row["id"], ()))
        needs = status not in SIGNED_IN and (not site or n or status == "expired")
        rows.append(
            {
                "id": row["id"],
                "name": row.get("name") or row["id"],
                "kind": row.get("kind", "site"),
                "status": status,
                "checked": checked.replace("T", " "),
                "note": short(row.get("note"), 160),
                "fix": short(row.get("fix"), 200),
                "link": row.get("link", ""),
                "jobs": n,
                "needs": "yes" if needs else "",
                "stale": "yes" if status in SIGNED_IN and checked < old.isoformat()[:16] else "",
            }
        )
    return rows, waits


# --- what to do ---


def end_of(rec, ids):
    """When the first of these postings ends, as a time with its zone; "" when none says."""
    held = [rec.jobs[i] for i in ids if model.is_open(rec.jobs.get(i) or {})]
    ends = [end[0] for job in held if (end := model.ends_at(job))]
    return min(ends).isoformat(timespec="minutes") if ends else ""


def row_of(key, kind, text, app="", **more):
    return {"key": key, "kind": kind, "text": short(text, 240), "app": app, "login": "", "due": "", "since": "",
            "link": "", **{k: v for k, v in more.items() if v}}  # fmt: skip


def actions(rec, apps, steps, logins, waits):
    """One row for each thing the person can do now, then Claude's own work."""
    rows, owned = [], set()
    known = {a["id"] for a in apps}
    page = rec.env.get("QUESTIONS_PAGE") or ""

    def link(job_id):
        job = rec.jobs.get(job_id) or {}
        return links.sign_in_link(job, links.login_of(job)) or model.apply_url(job) if job else ""

    for qid, q in questions.all_of(rec).items():
        if q["status"] != "open":
            continue
        ids = q.get("jobs") or []
        owned |= set(ids)
        task = q["kind"] == "task"
        first = next((i for i in ids if i in known), "")
        rows.append(row_of(f"q:{qid}", TASK_ROWS.get(q.get("task"), "todo") if task else "info", q["text"], first,
                           link=q.get("link") if task else page or link(first), since=q["asked"],
                           ends=end_of(rec, ids) if q.get("task") in ("sign-in", "sign-up") else ""))  # fmt: skip
    for job_id, job in rec.jobs.items():
        how, day = model.over(rec.all, job_id)
        for n, todo in enumerate(job.get("todo") or [], 1):
            if how and todo.get("since", "") < day:
                continue  # what an ended job needed before
            owned.add(job_id)
            if todo["kind"] == "waiting":
                continue
            mine = todo.get("owner") == "claude" and todo["kind"] not in ("urgent", "working")
            kind = "queued" if mine else todo["kind"]
            rows.append(row_of(f"{job_id}:{n}", kind, todo["text"], job_id, where=todo.get("where"), due=todo.get("due"),
                               link=todo.get("link") or link(job_id), since=todo.get("since"), login=todo.get("login"),
                               ends=end_of(rec, [job_id]) if model.sign_in_todo(todo) else ""))  # fmt: skip
        if job.get("waits_on") and job_id not in owned and job["status"] != "account-needed":
            owned.add(job_id)
            rows.append(row_of(f"{job_id}:wait", "todo", "Waits on you: " + job["waits_on"].get("what", ""), job_id,
                               link=link(job_id), since=job["waits_on"].get("since")))  # fmt: skip
    dated = {(r["app"], r["due"]) for r in rows if r["due"]}
    for step in steps:
        task = step["due"] or step["kind"] in model.TASKS
        due = step["due"] or step["date"]
        if step["state"] in ("upcoming", "past") and task and (step["app"], due) not in dated:
            if step["state"] == "past" and not step["due"]:
                continue
            rows.append(row_of(f"{step['key']}:do", "task", step["step"], step["app"], due=due,
                               link=step["link"] or link(step["app"])))  # fmt: skip
    words = {"needs-reconnect": "Reconnect", "blocked": "Clear the check on", "needs-sign-up": "Create an account on",
             "expired": "Sign in again to"}  # fmt: skip
    for login in logins:
        if login["needs"]:
            text = f"{words.get(login['status'], 'Sign in to')} {login['name']}"
            text += f" ({plural(login['jobs'], 'application')} on it), then tell Claude" if login["jobs"] else ""
            text += f": {login['fix']}" if login["fix"] else ""
            rows.append(row_of(f"login:{login['id']}", "click", text, login=login["id"], link=login["link"],
                               since=login["checked"][:10], ends=end_of(rec, waits.get(login["id"], ()))))  # fmt: skip
    rows += claudes_next(rec, {r["id"]: r for r in logins}, waits, owned, known)
    rows.sort(key=lambda r: (ORDER.index(r["kind"]), not r["due"], r["due"], not r["since"], r["since"], r["key"]))
    return rows


def claudes_next(rec, logins, waits, owned, known):
    """The open jobs nobody has to do anything for, one row for each reason."""
    out = []

    def add(key, ids, text):
        ids = [i for i in ids if i not in owned]
        if ids:
            shown = [i for i in ids if i in known]
            text = f"{plural(len(ids), 'application')} {text}"
            out.append(row_of(f"queued:{key}", "queued", text, *shown[:1], apps=shown))

    for site, ids in sorted(waits.items()):
        if (logins.get(site) or {}).get("status") in SIGNED_IN:
            add(f"ready:{site}", ids, f"ready to send: {logins[site]['name']} is signed in")
        elif site not in logins:
            add(f"site:{site}", ids, f"on a site with no sign-in on record ({site or 'not named'}): Claude looks it up")
    held = {i: j for i, j in rec.jobs.items() if model.is_open(j)}
    add("send", [i for i, j in held.items() if j["status"] == "to-apply"], "prepared, to send")
    add("unread", [i for i, j in held.items() if j["status"] == "found" and j.get("unread")], "not read in full yet")
    add("new", [i for i, j in held.items() if j["status"] in ("found", "pending") and not j.get("unread")],
        "found, to screen or prepare")  # fmt: skip
    return out


# --- the calendar ---


def events_in(answer):
    """The events of a list_events answer, however it is wrapped; None when it holds none."""
    if isinstance(answer, str) and answer.lstrip()[:1] in ("[", "{"):
        answer = json.loads(answer)
    if isinstance(answer, list) and (not answer or any(isinstance(e, dict) and "start" in e for e in answer)):
        return [e for e in answer if isinstance(e, dict) and isinstance(e.get("start"), dict)]
    parts = answer.values() if isinstance(answer, dict) else answer if isinstance(answer, list) else ()
    return next((found for part in parts if (found := events_in(part)) is not None), None)


def calendar_file(raw):
    """The events of a --calendar file, JSON or lines."""
    if raw.lstrip()[:1] in ("[", "{"):
        events = events_in(raw)
        if events is None:
            raise ValueError("it holds no list of events")
        return events
    events = []
    for n, line in enumerate(filter(str.strip, raw.splitlines()), 1):
        event_id, title, start, color, job_id = [*(part.strip() for part in line.split("\t")), "", "", "", ""][:5]
        start = start.replace(" ", "T")
        try:
            datetime.datetime.fromisoformat(start.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"line {n} is not id<TAB>title<TAB>start<TAB>color id<TAB>job id") from None
        tag = job_id if not job_id or "[" in job_id else f"[job-search: {job_id}]"
        events.append({"id": event_id, "summary": title, "colorId": color, "description": tag,
                       "start": {"dateTime" if "T" in start else "date": start}})  # fmt: skip
    return events


def job_events(rec, events):
    """The job search's events, with only what the page shows: the person's colour or title prefix, a "[job-search:
    <id>]" tag, or an event a hiring step names."""
    named = {str(s["event"]): i for i, j in rec.all.items() for s in j.get("steps") or [] if s.get("event")}
    color = str(rec.env.get("CALENDAR_COLOR") or "3")
    prefix = (rec.env.get("CALENDAR_PREFIX") or "Job search · ").strip()
    out = []
    for event in events:
        tag = re.search(r"\[job-search:[^\]]*\]", str(event.get("description") or ""))
        tag = tag[0] if tag else f"[job-search: {named[event.get('id')]}]" if event.get("id") in named else ""
        if tag or str(event.get("colorId") or "") == color or str(event.get("summary") or "").startswith(prefix):
            keys = ("id", "summary", "colorId", "start", "end", "location", "hangoutLink", "htmlLink")
            out.append({**{k: event[k] for k in keys if event.get(k)}, **({"description": tag} if tag else {})})
            entries = (event.get("conferenceData") or {}).get("entryPoints") or []
            video = next((p.get("uri") for p in entries if p.get("entryPointType") == "video"), "")
            if video:
                out[-1]["conferenceUrl"] = video
    return sorted(out, key=lambda e: (str(e["start"].get("dateTime") or e["start"].get("date")), str(e.get("id"))))


def calendar(rec, given=None):
    """The events the page shows: the given ones, kept for the next time, else the kept ones."""
    file = store.path(rec.env, "dashboard-calendar")
    if given is not None:
        events = job_events(rec, given)
        store.write_file(file, store.to_text({"events": events}))
        return events
    try:
        with open(file, encoding="utf-8") as f:
            return json.load(f)["events"]
    except (OSError, ValueError, KeyError):
        return []


# --- the pages ---


def run_line(env, held):
    """The last run and the next one, in one line."""
    days = (env.get("SEARCH_DAYS") or "weekdays").strip().lower()
    days = "every day" if days == "daily" else days
    after = "No run scheduled." if days == "none" else f"Next: {days} at {env.get('SEARCH_TIME') or '19:00'}."
    runs = [r for r in held if r.get("step") == "run"]
    if not runs:
        return "No run recorded yet. " + after
    last, day = runs[-1], runs[-1]["time"][:16].replace("T", " ")
    faults = len(runlog.problems(held))
    faults = f", {plural(faults, 'problem')}" if faults else ""
    if last["result"] == "started":
        state = "still running when this page was made" if runlog.open_run(held) else "no end recorded"
        return f"Last run started {day}: {state}{faults}. {after}"
    began = runs[-2]["time"][:16].replace("T", " ") if len(runs) > 1 and runs[-2]["result"] == "started" else ""
    word = "finished" if last["result"] == "ok" else last["result"]
    return f"Last run {f'{began} to {day[11:]}' if began else f'ended {day}'}: {word}{faults}. {after}"


def dashboard(rec, now, events):
    """The dashboard's data: {name: rows}."""
    env = rec.env
    rules, seen = employerlib.rules(env), {}

    def view(name):
        if name not in seen:
            seen[name] = employerlib.findings(env, name, rules)
        return seen[name]

    old = jobstore.Store(env, rec)
    excluded = employerlib.excluded_list(env, old.jobs("all"), old.pipeline("all"))
    steps = steps_of(rec)
    apps = applications(rec, steps, view)
    logins, waits = logins_of(rec, excluded)
    held = runlog.rows(env)
    mail = str((rec["searches"].get("mail") or {}).get("at") or "")[:16].replace("T", " ")
    meta = {
        "generated": now.strftime("%Y-%m-%d %H:%M"),
        "mail": mail or "not yet",
        "run": run_line(env, held),
        "questions": env.get("QUESTIONS_PAGE") or "",
        "calendar_color": str(env.get("CALENDAR_COLOR") or "3"),
        "calendar_prefix": (env.get("CALENDAR_PREFIX") or "Job search · ").strip(),
    }
    index = [{"key": f"meta:{k}", "group": "meta", "label": v} for k, v in meta.items()]
    index += [
        {"key": f"problem:{n}", "group": "problem", "n": n, "label": runlog.problem(row), "what": row["what"],
         "step": row.get("in") or "other", "do": row.get("do") or ""}
        for n, row in enumerate(runlog.problems(held), 1)
    ]  # fmt: skip
    return {
        "index": index,
        "applications": apps,
        "steps": steps,
        "actions": actions(rec, apps, steps, logins, waits),
        "logins": logins,
        "excluded": [{k: no_pay(v) for k, v in row.items() if k not in ("names", "n")} for row in excluded],
        "calendar": {"events": events},
    }


def html_of(page, data):
    """A page with its data inside. Every "<" of the data is escaped, so no text of a posting can end its block."""

    def read(name):
        return (TEMPLATES / name / "index.html").read_text(encoding="utf-8").strip()

    text = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")
    if page == "questions":
        block = f'<script type="application/json" id="ja-data">{text}</script>\n'
        return f'<!DOCTYPE html>\n<meta charset="utf-8">\n{block}{read("questions")}\n'
    parts = {"TITLE": PAGES[page][1], "DATA": text, "BODY": read("dashboard")}
    frame = (TEMPLATES / "pages" / "frame.html").read_text(encoding="utf-8")
    return re.sub(r"\{\{(TITLE|DATA|BODY)\}\}", lambda m: parts[m[1]], frame)


def digest(page, data):
    """A page's fingerprint, whatever the hour it is made at."""
    data = copy.deepcopy(data)
    if page == "dashboard":
        data["index"] = [r for r in data["index"] if r["key"] != "meta:generated"]
    return hashlib.sha256(html_of(page, data).encode("utf-8")).hexdigest()


def both(env, now, given=None):
    """{page: its data}; the questions are brought up to date first."""
    with store.edit(env) as rec:
        questions.refresh(rec)
        return {"dashboard": dashboard(rec, now, calendar(rec, given)), "questions": questions.page(rec)}


def published_file(env):
    return store.path(env, "pages")


def on_the_page(env):
    """{page: the fingerprint of what is published}."""
    try:
        with open(published_file(env), encoding="utf-8") as f:
            return json.load(f)["pages"]
    except (OSError, ValueError, KeyError):
        return {}


def behind(env):
    """The pages that no longer say what the records say."""
    made, held = both(env, datetime.datetime.now()), on_the_page(env)
    return [p for p, data in made.items() if env.get(PAGES[p][2]) and held.get(p) != digest(p, data)]


def render(env, folder, now, given):
    made, held, marks = both(env, now, given), on_the_page(env), {}
    for page, data in made.items():
        path = os.path.abspath(os.path.join(folder, page, "index.html"))
        store.write_file(path, html_of(page, data))
        marks[page] = digest(page, data)
        link = env.get(PAGES[page][2])
        if link and held.get(page) == marks[page]:
            print(f"unchanged: {page}")
        else:
            where = f"over {link}" if link else f"a new page; its link goes in {PAGES[page][2]}"
            print(f"publish: {page} -> {where}: {path}")
    store.write_file(os.path.join(folder, "pages.json"), store.to_text(marks))
    rows, asked = made["dashboard"], made["questions"]["status"]["open"]
    print(
        f"{plural(len(rows['applications']), 'application')}, {plural(len(rows['steps']), 'step')}, "
        f"{plural(len(rows['calendar']['events']), 'event')}, {plural(asked, 'open question')}"
    )


def published(env, folder, pages):
    try:
        with open(os.path.join(folder, "pages.json"), encoding="utf-8") as f:
            marks = json.load(f)
    except (OSError, ValueError):
        sys.exit(f"{folder} holds no pages: dashboard.py render {folder}")
    held = {**on_the_page(env), **{p: marks[p] for p in pages}}
    store.write_file(published_file(env), store.to_text({"pages": held}))
    print(f"on the page now: {', '.join(pages)}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    p = commands.add_parser("render")
    p.add_argument("folder")
    p.add_argument("--calendar")
    p.add_argument("--now", type=datetime.datetime.fromisoformat, default=datetime.datetime.now(), help="for tests")
    p = commands.add_parser("published")
    p.add_argument("folder")
    p.add_argument("pages", nargs="+", choices=PAGES)
    commands.add_parser("check")
    args = parser.parse_args(argv)
    env = jsenv.load(args.env, __file__)
    if args.command == "published":
        return published(env, args.folder, args.pages)
    if args.command == "check":
        late = behind(env)
        return print(f"behind the records: {', '.join(late)} -> dashboard.py render <folder>" if late else "up to date")
    given = None
    if args.calendar:
        try:
            with open(args.calendar, encoding="utf-8-sig") as f:
                given = calendar_file(f.read())
        except (OSError, ValueError) as fault:
            sys.exit(f"--calendar: {args.calendar} cannot be read ({fault})")
    render(env, args.folder, args.now, given)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
