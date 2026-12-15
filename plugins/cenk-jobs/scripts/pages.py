"""The person's two pages, rendered from the records only (0.96.0): no model writes or edits their content.

python -I pages.py render <out dir> [--calendar <events file>] [--now <ISO time>] [--refresh] [--env <job-search.env>]
    writes <out dir>/dashboard/index.html and <out dir>/questions/index.html: each page's template with its data
    inlined as one JSON block (keys sorted), so the same records, calendar and time always give the same bytes. The
    dashboard's data is export_dashboard.py's seven files and the calendar snapshot; the Questions page's is
    questions.py build's questions and status (the build runs first, as before: it adds and ends questions). Then
    the export's check lines, as the export prints them, and one line a page:
      "publish: dashboard -> publish_files slug=<DASHBOARD_URL> as=index.html path=<file>": its bytes differ from the
      ones last published (the time on the page aside); "unchanged: dashboard": nothing to publish.
    A dashboard with no page of this kind yet (none recorded, or DASHBOARD_URL names another page: the Data page
    before 0.96.0) is a new page: "publish: dashboard -> a new page: publish_files with no slug, title "cenk-jobs ·
    Job applications", icon chart, as=index.html path=<file>; then DASHBOARD_URL=<its link> in job-search.env and
    pages.py published <out dir> dashboard url=<its link>; give the person the link; the old page is theirs to
    delete". Example: the first render after 0.96.0.
    A page whose declaration pages.json does not note (0.100.0: every page published before it, a new page, a
    changed CAPABILITIES) also gets "declare: <page> -> read_declaration slug=<slug>, then declare_capabilities with
    <its JSON> added to what it holds": before its publish line (a page gaining a capability is declared first), after
    it for a new page (published first), and beside "unchanged:", which then still needs pages.py published.
    --calendar: Google Calendar's list_events answer for today to 60 days ahead (export_dashboard.py reads the same
    file): its job-search events (the calendar colour, the prefix or a "[job-search: <id>]" tag) are kept beside the
    tracker as dashboard-calendar.json and shown on the Calendar tab; a render without it shows the kept ones.
    --now: the time the page is worked out for (default: now). Example: --now 2026-12-12T19:00.
    --refresh (0.99.0, the dashboard's Refresh button): the dashboard is a "publish:" line even when only its time
    differs, so the page's "Last refreshed" stamp moves; the digest still leaves the time out.
python -I pages.py published <out dir> <page> ... [url=<link>]
    records the named pages (dashboard, questions) of that render as the ones on the page, by their digest, and
    their declarations as made (0.100.0), in pages.json beside the tracker; url= (the dashboard alone): the new page's link. A page the render did not write
    is refused, nothing recorded. Example: pages.py published C:/t/out dashboard questions.
Every write of a record the pages show prints "pages behind: refresh both"; the turn then renders once and publishes
each "publish:" line (RULES/run.md, "Dashboard"). A page's content is never written by hand.
"""
import copy
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

import jobstore  # noqa: E402
import jsenv  # noqa: E402

TEMPLATES = os.path.normpath(os.path.join(HERE, "..", "templates"))
FRAME = os.path.join(TEMPLATES, "pages", "frame.html")
DASHBOARD = os.path.join(TEMPLATES, "dashboard", "index.html")
QUESTIONS = os.path.join(TEMPLATES, "questions", "index.html")
PAGES = ("dashboard", "questions")
# What each page must declare (0.100.0), the one source: the dashboard's Refresh button and the Questions page's send
# use comments; the Questions page keeps its answers in an owner-only db and reads the viewer (user). A declaration
# carries over republishes: render names it until pages.py published notes it (seen 15 Dec 2026: the dashboard's
# Refresh button published with comments undeclared).
CAPABILITIES = {
    "dashboard": {"comments": {}},
    "questions": {"db": {"rules": [{"path": "answers", "read": "owner", "write": "owner"}]}, "user": {},
                  "comments": {}},
}
TITLE = "cenk-jobs · Job applications"
QUESTIONS_TITLE = "cenk-jobs · Questions for you"
TAG = "[job-search:"


def read(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read().replace("\r\n", "\n")


def inline(data):
    """The data as one JSON text for a <script type="application/json"> block: keys sorted, and every "<" written as
    its JSON escape, so no value ends the block or opens a comment. Example: a note "</script>" stays text."""
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return text.replace("<", "\\u003c")


TOKEN = re.compile(r"\{\{(TITLE|DATA|BODY)\}\}")


def dashboard_html(data):
    """The frame with its three tokens filled in one pass: a token inside a record value or the template is text."""
    parts = {"TITLE": TITLE, "DATA": inline(data), "BODY": read(DASHBOARD).strip()}
    return TOKEN.sub(lambda m: parts[m.group(1)], read(FRAME))


def questions_html(data):
    block = f'<script type="application/json" id="ja-data">{inline(data)}</script>\n'
    return "<!DOCTYPE html>\n<meta charset=\"utf-8\">\n" + block + read(QUESTIONS).strip() + "\n"


def timeless(page, data):
    """The data without the time it was rendered at, for the digest: the same records an hour later are no change."""
    data = copy.deepcopy(data)
    if page == "dashboard":
        for row in data.get("index", []):
            if isinstance(row, dict) and row.get("key") == "meta:generated":
                row["label"] = ""
    elif isinstance(data.get("status"), dict):
        data["status"].pop("checked", None)
    return data


def digest(page, data):
    html = (dashboard_html if page == "dashboard" else questions_html)(timeless(page, data))
    return hashlib.sha256(html.encode("utf-8")).hexdigest()


def store_dir(env):
    return jobstore.records_dir(env)


def pages_path(env):
    """Beside the tracker: {"pages": {page: digest}, "declared": {page: its declaration's JSON}, "dashboard_url": link,
    "at": time} of what is published."""
    return os.path.join(store_dir(env), "pages.json")


def read_pages(env):
    """(the record, the fault's name or ""): none, or one that cannot be read, is an empty record (nothing
    published)."""
    path = pages_path(env)
    if not os.path.isfile(path):
        return {"pages": {}}, ""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or not isinstance(data.get("pages", {}), dict):
            raise TypeError("no {\"pages\": {...}} object")
        data.setdefault("pages", {})
        return data, ""
    except (OSError, ValueError, TypeError) as e:
        return {"pages": {}}, type(e).__name__


def calendar_path(env):
    return os.path.join(store_dir(env), "dashboard-calendar.json")


def job_events(env, events):
    """The job-search events of a list_events answer, with only the fields the Calendar tab reads: in the calendar
    colour, titled with the prefix, or tagged "[job-search: <id>]" (the description keeps the tag alone). Sorted by
    start, then id."""
    color = str(env.get("CALENDAR_COLOR") or "3")
    prefix = (env.get("CALENDAR_PREFIX") or "Job search · ").strip()
    out = []
    for e in events or []:
        if not isinstance(e, dict):
            continue
        desc = str(e.get("description") or "")
        tag = desc[desc.find(TAG):].split("]")[0] + "]" if TAG in desc else ""
        if str(e.get("colorId") or "") != color and not str(e.get("summary") or "").startswith(prefix) and not tag:
            continue
        keep = {k: e[k] for k in ("id", "summary", "colorId", "start", "end", "location", "hangoutLink", "htmlLink")
                if e.get(k)}
        conf = ((e.get("conferenceData") or {}).get("entryPoints") or []) if isinstance(e.get("conferenceData"), dict) else []
        video = next((p.get("uri") for p in conf if isinstance(p, dict) and p.get("entryPointType") == "video"), "")
        if video:
            keep["conferenceData"] = {"videoEntryPoint": {"uri": video}}
        if tag:
            keep["description"] = tag
        out.append(keep)
    when = lambda e: str((e.get("start") or {}).get("dateTime") or (e.get("start") or {}).get("date") or "")  # noqa: E731
    return sorted(out, key=lambda e: (when(e), str(e.get("id", ""))))


def calendar_events(env, given):
    """The calendar the page shows: the given answer's job-search events (kept for the next render), else the kept
    ones, else none. Returns (events, a line on what was used)."""
    import recordlib
    if given is not None:
        events = job_events(env, given)
        try:
            recordlib.write_file(calendar_path(env), json.dumps({"events": events}, ensure_ascii=False, indent=1))
        except OSError as e:
            return events, f"calendar: {len(events)} events shown; not kept ({type(e).__name__})"
        return events, f"calendar: {len(events)} events shown and kept"
    try:
        with open(calendar_path(env), encoding="utf-8-sig") as fh:
            kept = json.load(fh).get("events")
        if isinstance(kept, list):
            return kept, f"calendar: {len(kept)} kept events shown (no --calendar)"
    except (OSError, ValueError, AttributeError):
        pass
    return [], "calendar: none shown (no --calendar, none kept)"


def questions_data(env):
    """(the Questions page's data, the build's lines): questions.py build into a folder of its own, read back as
    {"questions": [... in the build's order, each with its id], "status": {...}}."""
    with tempfile.TemporaryDirectory() as tmp:
        res = subprocess.run(cli.child(os.path.join(HERE, "questions.py"), "build", tmp, "--env", env.file),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [ln.split(" -> ")[0] for ln in (res.stdout or "").splitlines()
                 if ln.strip() and not ln.startswith("on the page:")]
        if res.returncode:
            err = ((res.stderr or "").strip().splitlines() or ["no output"])[-1]
            raise SystemExit(f"questions.py build failed: {err}: nothing rendered")
        qs = []
        folder = os.path.join(tmp, "questions")
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name), encoding="utf-8-sig") as fh:
                qs.append(dict(json.load(fh), id=name[:-5]))
        status = {}
        if os.path.isfile(os.path.join(tmp, "status", "run.json")):
            with open(os.path.join(tmp, "status", "run.json"), encoding="utf-8-sig") as fh:
                status = json.load(fh)
    qs.sort(key=lambda q: (q.get("order", 0), q["id"]))
    return {"questions": qs, "status": status}, lines


def render(env, out_dir, now, given_calendar, refresh=False):
    import export_dashboard as ed
    events, cal_line = calendar_events(env, given_calendar)
    files, checks, summary = ed.build(env, now, given_calendar if given_calendar is not None else events, log=True)
    dash = {name[:-5]: rows for name, rows in files}
    dash["calendar"] = {"events": events}
    qdata, qlines = questions_data(env)
    if isinstance(qdata.get("status"), dict):  # the render's time, not the build's clock: the same bytes for --now
        qdata["status"]["checked"] = now.isoformat(timespec="seconds")
    record, problem = read_pages(env)
    written = {}
    for page, data, html in (("dashboard", dash, dashboard_html(dash)), ("questions", qdata, questions_html(qdata))):
        folder = os.path.join(out_dir, page)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(html)
        written[page] = digest(page, data)
    with open(os.path.join(out_dir, "pages.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"pages": written}, fh, indent=1, sort_keys=True)
    if not problem and record.get("rendered") != written:  # --check tells a render nobody published
        import recordlib
        try:
            recordlib.write_file(pages_path(env), json.dumps(dict(record, rendered=written), indent=1, sort_keys=True))
        except OSError as e:
            print(f"pages.json: the render was not noted ({type(e).__name__})")
    print(f"{summary} -> {out_dir}")
    print(cal_line)
    for line in qlines:
        print(line)
    if problem:
        print(f"check: pages.json is not readable ({problem}): both pages count as not published")
    for line in checks:
        print("check:", line)
    print(f"check: {len(checks) + bool(problem)} mismatches")
    url = env.get("DASHBOARD_URL") or ""
    declared = record.get("declared") if isinstance(record.get("declared"), dict) else {}
    for page in PAGES:
        path = os.path.abspath(os.path.join(out_dir, page, "index.html"))
        slug = url if page == "dashboard" else (env.get("QUESTIONS_PAGE") or "<QUESTIONS_PAGE>")
        declare = declared.get(page) != declaration(page)
        if page == "dashboard" and (not url or record.get("dashboard_url") != url):
            # A new page: published first, then declared (the artifact docs' order).
            print(f'publish: dashboard -> a new page: publish_files with no slug, title "{TITLE}", icon chart, '
                  f"as=index.html path={path}; then DASHBOARD_URL=<its link> in job-search.env and pages.py published "
                  f"{out_dir} dashboard url=<its link>; give the person the link; the old page is theirs to delete")
            print(declare_line(page, "<its link>"))
            continue
        if page == "questions" and not env.get("QUESTIONS_PAGE") and not record["pages"].get(page):
            # Never published (setup): the same order as a new dashboard.
            print(f'publish: questions -> a new page: publish_files with no slug, title "{QUESTIONS_TITLE}", icon '
                  f"question, as=index.html path={path}; then QUESTIONS_PAGE=<its link> in job-search.env and pages.py "
                  f"published {out_dir} questions")
            print(declare_line(page, "<its link>"))
            continue
        if declare:  # a page gaining a capability: declared before the code that uses it is published
            print(declare_line(page, slug))
        if record["pages"].get(page) != written[page] or (refresh and page == "dashboard"):
            print(f"publish: {page} -> publish_files slug={slug} as=index.html path={path}")
        else:
            print(f"unchanged: {page}" + (f" (still: pages.py published {out_dir} {page} after the declare)"
                                          if declare else ""))


def declaration(page):
    """A page's declaration as pages.json notes it: its JSON, keys sorted."""
    return json.dumps(CAPABILITIES[page], sort_keys=True)


def declare_line(page, slug):
    """The line that has the turn declare a page's capabilities: what it already holds is kept."""
    return (f"declare: {page} -> read_declaration slug={slug}, then declare_capabilities with "
            f"{declaration(page)} added to what it holds")


def published(env, out_dir, names, url):
    import recordlib
    try:
        with open(os.path.join(out_dir, "pages.json"), encoding="utf-8-sig") as fh:
            rendered = json.load(fh)["pages"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"{out_dir} holds no render ({type(e).__name__}): pages.py render first. Nothing recorded.")
    unknown = [n for n in names if n not in PAGES or n not in rendered]
    if unknown:
        sys.exit(f"not a page of that render: {', '.join(unknown)}. Nothing recorded.")
    if url and "dashboard" not in names:
        sys.exit("url= is the dashboard's link: name dashboard with it. Nothing recorded.")
    record, _ = read_pages(env)
    declared = record.get("declared") if isinstance(record.get("declared"), dict) else {}
    for n in names:
        record["pages"][n] = rendered[n]
        declared[n] = declaration(n)  # 0.100.0: the turn ran the render's declare: line before this
    record["declared"] = declared
    if url:
        record["dashboard_url"] = url
    record["at"] = datetime.datetime.now().replace(microsecond=0).isoformat()
    try:
        recordlib.write_file(pages_path(env), json.dumps(record, indent=1, sort_keys=True))
    except OSError as e:
        sys.exit(f"{pages_path(env)} was not written ({type(e).__name__}): nothing recorded")
    print(f"recorded as on the page: {' '.join(names)}")


def behind(env, files):
    """The --check line of export_dashboard.py for the dashboard: "" when the published page is this export's, else
    the line. files: the export's [(name, rows)]. With no DASHBOARD_URL: "" (check_setup.py's Dashboard line names
    it, and the render makes the page)."""
    url = env.get("DASHBOARD_URL") or ""
    if not url:
        return ""
    record, problem = read_pages(env)
    if problem:
        return f"the dashboard page is not known: pages.json is not readable ({problem}) -> pages.py render <out dir>"
    if record.get("dashboard_url") != url:
        return "the dashboard page is not a 0.96.0 page yet -> pages.py render <out dir>, publish its new page"
    data = {name[:-5]: rows for name, rows in files}
    data["calendar"] = {"events": calendar_events(env, None)[0]}
    if record["pages"].get("dashboard") != digest("dashboard", data):
        return "the dashboard page is behind the records -> pages.py render <out dir>, then publish it"
    return ""


def main():
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        env_arg = args[i + 1]
        del args[i:i + 2]
    opts = {}
    for opt in ("--calendar", "--now"):
        if opt in args:
            i = args.index(opt)
            if i + 1 >= len(args):
                sys.exit(cli.usage(__doc__, __file__))
            opts[opt] = args[i + 1]
            del args[i:i + 2]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    refresh = "--refresh" in args
    if refresh:
        args.remove("--refresh")
    if not args or args[0] not in ("render", "published") or (refresh and args[0] != "render"):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(env_arg, __file__)
    if args[0] == "render":
        if len(args) != 2:
            sys.exit(cli.usage(__doc__, __file__))
        try:
            now = datetime.datetime.fromisoformat(opts["--now"]) if "--now" in opts else datetime.datetime.now()
        except ValueError:
            sys.exit(f"--now {opts['--now']}: not an ISO time (example: 2026-12-12T19:00)")
        given = None
        if "--calendar" in opts:
            import export_dashboard as ed
            try:
                with open(opts["--calendar"], encoding="utf-8-sig") as fh:
                    given = ed.calendar_file(fh.read())
            except (OSError, ValueError) as e:
                sys.exit(f"--calendar: {opts['--calendar']} is not readable ({e})")
        render(env, args[1], now.replace(tzinfo=None, microsecond=0), given, refresh)
        return
    url = next((a[4:] for a in args[2:] if a.startswith("url=")), "")
    names = [a for a in args[2:] if not a.startswith("url=")]
    if len(args) < 3 or not names or "--calendar" in opts or "--now" in opts:
        sys.exit(cli.usage(__doc__, __file__))
    published(env, args[1], list(dict.fromkeys(names)), url)


if __name__ == "__main__":
    main()
