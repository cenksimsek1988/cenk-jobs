"""The person's two pages, made from the records: the dashboard and the Questions page.

dashboard.py render <folder> [--calendar <events>]   both pages as <folder>/<page>/index.html, and what to publish
dashboard.py published <folder> <page> [<page>]      the pages were published over their links: remembered
dashboard.py check                                   whether the published pages still say what the records say

--calendar: the calendar's events for the next 60 days, as Google Calendar's list_events answers (JSON), or one line
an event: id<TAB>title<TAB>start<TAB>color id<TAB>job id. The job-search ones are kept for the next render.

What the dashboard shows is worked out in dashboard_data.py, what the Questions page shows in questions.py.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashboard_data
import jsenv
import questions
import store

TEMPLATES = jsenv.SCRIPTS.parent / "templates"
EVENT_COLOR, EVENT_PREFIX = "3", "Job search ·"  # how the search's events look in Google Calendar (3: Grape)
LINKS = {"dashboard": "DASHBOARD_URL", "questions": "QUESTIONS_PAGE"}  # each page and the setting that holds its link


# --- the calendar ---


def events_in(answer):
    """The events of a list_events answer, however it is wrapped; None when it holds no list of them."""
    if isinstance(answer, str) and answer.lstrip()[:1] in ("[", "{"):
        answer = json.loads(answer)
    if isinstance(answer, dict):
        answer = list(answer.values())
    if not isinstance(answer, list):
        return None
    events = [part for part in answer if isinstance(part, dict) and isinstance(part.get("start"), dict)]
    if events or not answer:
        return events
    found = [events for part in answer if (events := events_in(part)) is not None]
    return max(found, key=len, default=None)  # an answer has other, empty lists too


def calendar_file(raw):
    """The events of a --calendar file, JSON or lines."""
    if raw.lstrip()[:1] in ("[", "{"):
        events = events_in(raw)
        if events is None:
            raise ValueError("it holds no list of events")
        return events
    events = []
    for n, line in enumerate(filter(str.strip, raw.splitlines()), 1):
        cells = [part.strip() for part in line.split("\t")]
        event_id, title, start, color, job_id = [*cells, "", "", "", ""][:5]
        start = start.replace(" ", "T")
        try:
            datetime.datetime.fromisoformat(start)
        except ValueError:
            raise ValueError(f"line {n} is not id<TAB>title<TAB>start<TAB>color id<TAB>job id") from None
        events.append({"id": event_id, "summary": title, "colorId": color,
                       "description": f"[job-search: {job_id}]" if job_id else "",
                       "start": {"dateTime" if "T" in start else "date": start}})  # fmt: skip
    return events


def job_events(rec, events):
    """The job search's events, with only what the page shows: the person's colour or title prefix, a "[job-search:
    <id>]" tag, or an event a hiring step names."""
    named = {str(s["event"]): i for i, j in rec.all.items() for s in j.get("steps") or [] if s.get("event")}
    out = []
    for event in events:
        tag = re.search(r"\[job-search:[^\]]*\]", event.get("description") or "")
        tag = tag[0] if tag else ""
        if not tag and event.get("id") in named:
            tag = f"[job-search: {named[event['id']]}]"
        ours = event.get("colorId") == EVENT_COLOR or event.get("summary", "").startswith(EVENT_PREFIX)
        if not tag and not ours:
            continue
        entries = (event.get("conferenceData") or {}).get("entryPoints") or []
        video = next((p.get("uri") for p in entries if p.get("entryPointType") == "video"), "")
        keys = ("id", "summary", "colorId", "start", "end", "location", "hangoutLink", "htmlLink")
        kept = {**{k: event.get(k) for k in keys}, "description": tag, "conferenceUrl": video}
        out.append({k: v for k, v in kept.items() if v})
    return sorted(out, key=lambda event: (moment(event["start"]), str(event.get("id"))))


def moment(when):
    """An event's start or end: a time with its zone, or a day."""
    return when.get("dateTime") or when.get("date") or ""


def calendar(rec, given=None):
    """The events the page shows: the given ones, kept for the next time, else the kept ones."""
    file = store.path(rec.env, "dashboard-calendar")
    if given is None:
        return (store.read_json(file) or {"events": []})["events"]
    events = job_events(rec, given)
    store.write_file(file, store.to_text({"events": events}))
    return events


def event_row(event):
    """An event as the page has it. A call's place is its link: the page says "Video call" then."""
    place, call = event.get("location", ""), event.get("conferenceUrl") or event.get("hangoutLink") or ""
    if re.fullmatch(r"https?://\S+", place.strip()):
        place, call = "", call or place.strip()
    tag = re.match(r"\[job-search: ([^\s\]]+)", event.get("description", ""))
    return {
        "id": event.get("id", ""),
        "title": event.get("summary", "").removeprefix(EVENT_PREFIX).strip(),
        "start": moment(event["start"]),
        "end": moment(event.get("end", {})),
        "where": place or ("Video call" if call else ""),
        "link": call or event.get("htmlLink", ""),
        "job": tag[1] if tag else "",
    }


# --- the pages ---


def html_of(page, data):
    """A page with its data inside. Every "<" of the data is escaped, so no text of a posting can end its block."""
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")
    template = (TEMPLATES / page / "index.html").read_text(encoding="utf-8")
    return template.replace("{{DATA}}", text)


def digest(page, data):
    """A page's fingerprint, whatever the hour it is made at."""
    if page == "dashboard":
        data = {**data, "meta": {**data["meta"], "generated": ""}}
    return hashlib.sha256(html_of(page, data).encode("utf-8")).hexdigest()


def both(env, now, given=None):
    """{page: its data}; the questions are brought up to date first."""
    with store.edit(env) as rec:
        questions.refresh(rec)
        events = [event_row(event) for event in calendar(rec, given)]
        return {"dashboard": dashboard_data.of(rec, now, events), "questions": questions.page(rec)}


def on_the_page(env):
    """{page: the fingerprint of what is published}."""
    return (store.read_json(store.path(env, "pages")) or {"pages": {}})["pages"]


def behind(env):
    """The published pages that no longer say what the records say."""
    made, held = both(env, datetime.datetime.now()), on_the_page(env)
    return [page for page, data in made.items() if env.get(LINKS[page]) and held.get(page) != digest(page, data)]


def render(env, folder, now, given):
    made, held, marks = both(env, now, given), on_the_page(env), {}
    for page, data in made.items():
        path = os.path.abspath(os.path.join(folder, page, "index.html"))
        store.write_file(path, html_of(page, data))
        marks[page] = digest(page, data)
        link = env.get(LINKS[page])
        if link and held.get(page) == marks[page]:
            print(f"unchanged: {page}")
        else:
            where = f"over {link}" if link else f"a new page; its link goes in {LINKS[page]}"
            print(f"publish: {page} -> {where}: {path}")
    store.write_file(os.path.join(folder, "pages.json"), store.to_text(marks))
    board, n_open = made["dashboard"], made["questions"]["status"]["open"]
    counts = {"application": len(board["applications"]), "step": len(board["steps"]), "event": len(board["events"]),
              "open question": n_open}  # fmt: skip
    print(", ".join(dashboard_data.plural(n, word) for word, n in counts.items()))


def published(env, folder, pages):
    marks = store.read_json(os.path.join(folder, "pages.json"))
    if marks is None:
        sys.exit(f"{folder} holds no pages: dashboard.py render {folder}")
    held = {**on_the_page(env), **{page: marks[page] for page in pages}}
    store.write_file(store.path(env, "pages"), store.to_text({"pages": held}))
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
    p.add_argument("pages", nargs="+", choices=LINKS)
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
