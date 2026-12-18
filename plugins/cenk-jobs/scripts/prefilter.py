"""The filter in front of the fit check (0.113.0): the search's own cheap stops on a job and its kept ad text, so that
only the jobs left are parsed (fitparse.py) and judged (fitscore.py). Moved here from evaluate.early_stops (0.107.0),
with the search's title stop added. A library: evaluate.py ungraded and fitbench.py run --scorer fitscore call it.
"""
import contextlib
import sys

# stops' order: a job counts under the first stop it meets. title is last (0.113.0), so the earlier stops count as
# they did in 0.107.0.
STOPS = ("employer", "place", "place unclear", "other language", "language", "title")


def stops(env, rows, texts, title_stop=True):
    """{job id: stop} of the jobs a fit check would stop on before it reads the ad (0.107.0; seen 17 Dec: a sample
    whose every job was skipped for its place, so it measured no fit check), by the search's own cheap stages, in
    STOPS's order: an employer the records exclude (stage a), a place outside the person's (stage b, place_verdict,
    on the kept text too; "place unclear": neither in nor out, which a model stage reads before any fit check), a title
    naming only another language (choices.other_language), a language the kept text asks, or is mostly written in
    (0.108.0), that the records do not list (collect_postings.language_asked_out), and a title the person's title
    rules or, for a software profile, the plugin's discipline rule leave out (collect_postings.title_out, 0.113.0;
    title_stop False: off, for evaluate.py's sample, which judges the title rules).
    Pay has no such stop: the posted pay is in the ad alone. A file a stop needs that cannot be read (the employer
    checks, the master record's search scope, the fit settings, the title rules) turns that stop off, with one line
    on stderr. rows: {id: job}; texts: {id: its kept file}. Example: {"J1": "place", "J4": "title"}."""
    import cascade
    import choices
    import collect_postings as cp
    # The stages read the person's records, places and languages through collect_postings' globals, as in a search
    # run: ENV, PLACES and NOT_PLACES are set here for the rest of the process.
    cp.ENV = env
    try:
        regions = cp.load_places(env)
    except SystemExit as problem:
        regions = None
        print(f"the place stop is off: {problem}", file=sys.stderr)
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
    out = {}
    for job_id, job in rows.items():
        try:
            with open(texts[job_id], encoding="utf-8-sig", errors="replace") as fh:
                text = fh.read()
        except OSError:
            text = ""
        post = {"id": job_id, "location": str(job.get("location") or ""), "url": str(job.get("url") or ""),
                "found_by": str(job.get("found_by") or ""), "places": None}
        place = cp.place_verdict(post, text, regions)[0] if job_id not in excluded and regions is not None else ""
        title = str(job.get("title") or "")
        out[job_id] = ("employer" if job_id in excluded else "place" if place == "out" else
                       "place unclear" if place == "unclear" else
                       "other language" if fit and choices.other_language({"title": title}, fit) else
                       "language" if cp.language_asked_out(text) else
                       "title" if rules is not None and cp.title_out(title, rules, software) else "")
    return {i: stop for i, stop in out.items() if stop}
