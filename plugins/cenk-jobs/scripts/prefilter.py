"""The filter in front of the fit check (0.113.0): the search's own cheap stops on a job and its kept ad text, so that
only the jobs left are parsed (fitparse.py) and judged (fitscore.py). Moved here from evaluate.early_stops (0.107.0),
with the search's title stop added. A library: evaluate.py ungraded and fitbench.py run --scorer fitscore call it.
"""
import contextlib
import re
import sys

# stops' order: a job counts under the first stop it meets. title is last (0.113.0), so the earlier stops count as
# they did in 0.107.0.
STOPS = ("employer", "place", "place unclear", "other language", "language", "title")
NOTED = set()  # the periods_note lines this process printed: once each (fitbench.py filter calls stops twice)


def stops(env, rows, texts, title_stop=True, days=None, details=None):
    """{job id: stop} of the jobs a fit check would stop on before it reads the ad (0.107.0; seen 17 Dec: a sample
    whose every job was skipped for its place, so it measured no fit check), by the search's own cheap stages, in
    STOPS's order: an employer the records exclude (stage a), a place outside the person's (stage b, place_verdict,
    on the kept text too; "place unclear": neither in nor out, which a model stage reads before any fit check), a title
    naming only another language (choices.other_language), a language the kept text asks that the records do not list
    (collect_postings.language_asked_out; the one it is written in is not asked, 0.126.1), and a title the person's
    title rules or, for a software profile, the plugin's discipline rule leave out (collect_postings.title_out, 0.113.0;
    title_stop False: off; evaluate.py passes TITLE_STOP's, 0.118.0).
    days: {job id: the day it was found} (found_days, 0.118.0): a job's place is judged by the search scope in force
    that day (trackerlib.scope_in); with none, or no day, by today's; periods with a fault are read as none, and
    their periods_note line is printed once on stdout. details: a dict that takes {job id: the
    branch} of each place unclear stop (collect_postings.UNCLEAR). Example: {"J1": "no place named"}.
    Pay has no such stop: the posted pay is in the ad alone. A file a stop needs that cannot be read (the employer
    checks, the master record's search scope, the fit settings, the title rules) turns that stop off, with one line
    on stderr. rows: {id: job}; texts: {id: its kept file}. Example: {"J1": "place", "J4": "title"}."""
    import cascade
    import choices
    import collect_postings as cp
    import trackerlib as tl
    # The stages read the person's records, places and languages through collect_postings' globals, as in a search
    # run: ENV, PLACES and NOT_PLACES are set here for the rest of the process (today's scope at the end).
    cp.ENV = env
    try:
        scope, groups = tl.search_scope(env), {}
    except SystemExit as problem:
        scope, groups = {}, None
        print(f"the place stop is off: {problem}", file=sys.stderr)
    for job_id in rows if groups is not None else ():  # one group a scope period: its places are set once
        day = (days or {}).get(job_id) or None
        groups.setdefault(tl.scope_in(scope, day)["until"], [day, []])[1].append(job_id)
    note = tl.periods_note(scope) if days else ""
    if note and note not in NOTED:  # periods with a fault are read as none: said once a process, in its summary
        NOTED.add(note)
        print(note)
    with contextlib.redirect_stdout(sys.stderr):  # its one line when the employer checks cannot be read
        excluded = cp.excluded_employers([{"id": i, "company": str(job.get("company") or "")}
                                          for i, job in rows.items()])
    try:
        fit = choices.fit_settings(env)
    except SystemExit as problem:
        fit = None
        print(f"the other-language stop is off: {problem}", file=sys.stderr)
    rules, software = None, False
    try:
        if title_stop:
            rules, software = cp.title_rules(env), cascade.software_profile(env, fit)
    except SystemExit as problem:
        print(f"the title stop is off: {problem}", file=sys.stderr)
    text_of, place = {}, {}
    for job_id in rows:
        try:
            with open(texts[job_id], encoding="utf-8-sig", errors="replace") as fh:
                text_of[job_id] = fh.read()
        except OSError:
            text_of[job_id] = ""
    for day, ids in (groups or {}).values():
        regions = cp.load_places(env, day, scope)
        for job_id in ids:
            job = rows[job_id]
            post = {"id": job_id, "location": str(job.get("location") or ""), "url": str(job.get("url") or ""),
                    "found_by": str(job.get("found_by") or ""), "places": None}
            place[job_id] = cp.place_verdict(post, text_of[job_id], regions) if job_id not in excluded else ("", "")
    if any(groups or {}):  # an earlier period's places were set: today's again, as a search run reads them
        cp.load_places(env, None, scope)
    out = {}
    for job_id, job in rows.items():
        verdict, why = place.get(job_id, ("", ""))
        title = str(job.get("title") or "")
        out[job_id] = ("employer" if job_id in excluded else "place" if verdict == "out" else
                       "place unclear" if verdict == "unclear" else
                       "other language" if fit and choices.other_language({"title": title}, fit) else
                       "language" if cp.language_asked_out(text_of[job_id]) else
                       "title" if rules is not None and cp.title_out(title, rules, software) else "")
        if details is not None and out[job_id] == "place unclear":
            details[job_id] = why
    return {i: stop for i, stop in out.items() if stop}


def found_days(st, rows, unread=None):
    """{job id: (the day it was found, its source)} by trackerlib.found_day (0.118.0), a split row's history read
    from its detail file only when the row's own dates are missing ({} when that file cannot be read). st: the
    jobstore the rows came from; unread: a list that takes the id of each job whose detail file cannot be read.
    Example: {"J1": ("2026-11-10", "history")}."""
    import jobstore
    import trackerlib as tl

    def whole(job):
        try:
            return st.full(job)
        except jobstore.UNREADABLE:
            if unread is not None:
                unread.append(str(job.get("id") or ""))
            return {}
    return {i: tl.found_day(job, lambda job=job: whole(job)) for i, job in rows.items()}


DECIDED = re.compile(r"the person decided exclude on (\S+)(?: \(([^)]+)\))?")
HELD = re.compile(r"held: exclude from the \S+ of (\S+)")


def employer_why(env, rows):
    """{job id: (what excludes its employer, the day of that finding or decision)} of the given jobs whose employer
    the records exclude (0.118.0, fitbench.py filter), by employer.py check's view: a check's category key (the
    finding's checked day), "your decision" with its category (the decision's day), "held" (the held exclusion's
    day), else "the employer rules" with no day; the earliest when several. Never the employer's name. The employer
    checks that cannot be read end the caller with one line. Example: {"J1": ("defence", "2026-12-02")}."""
    import employerlib as el
    import trackerlib as tl
    rule_set, employers = el.check_inputs(env)
    labels = {str((s or {}).get("label") or c): c for c, s in rule_set["categories"].items()}
    seen, out = {}, {}
    for job_id, job in rows.items():
        name = str(job.get("company") or "")
        if name not in seen:
            view = el.check_view(env, name, rule_set, employers=employers)
            found = []
            for r in view["reasons"] if view["verdict"] == "exclude" else []:
                decided, held = DECIDED.fullmatch(r), HELD.match(r)
                if decided:
                    found.append(("your decision" + (f" ({decided.group(2)})" if decided.group(2) else ""),
                                  decided.group(1)))
                elif held:
                    found.append(("held", held.group(1)))
                elif r.startswith("exclude: "):
                    cat = labels.get(r[len("exclude: "):].split(" (")[0], "")
                    found.append((cat or "a check", str((view["checks"].get(cat) or {}).get("checked") or "")))
            found = [(kind, day[:10] if tl.is_day(day[:10]) else "") for kind, day in found]
            dated = sorted((day, kind) for kind, day in found if day)
            seen[name] = (dated[0][1], dated[0][0]) if dated else found[0] if found else ("the employer rules", "")
        out[job_id] = seen[name]
    return out
