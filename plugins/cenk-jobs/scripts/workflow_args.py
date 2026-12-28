"""The args of workflows/screen-and-prepare.js, built by script: small enough to pass in the Workflow call.

    workflow_args.py --search <outDir>/search.json [--lookup <file>] [--tag <tag>] [--screen "<employer>" ...]
    workflow_args.py --screen "<employer>" [--screen "<employer>" ...] --out <dir>
        the full employer check before a first hiring step (RULES/employers.md): each named employer gets screen; one
        with no new posting in the run is screen_only (no fit check). An employer track.py sync has marked screened
        prints "screened on <date>: <name>" and is left out while that date is at most SCREEN_AGE_DAYS (90) old,
        unless its second check is due (trackerlib.screen_need, the rule employer.py recheck-running reads; 0.95.0):
        then "screened on <date>: <name>: second check due: <categories>" and only that check runs (known, own); an
        excluded one is listed as left out. An employer with new postings in the run gets the full check too, never
        only a due second check, whatever its postings' fit and also on a list run (hiring_step), except a fresh
        screen with a second check due: its new postings' fit, then only that check. Either check runs also when the
        model stages choose none of its postings (0.101.0).
        writes <outDir>/args.json and prints its size and one line per employer left out. Beside it: rules.json (the
        person's employer rules, read by the agents), and the record parts screen.json, facts.json, fit.json,
        form.json, letter.json, review.json (career_view.py's parts; each is an arg: screenRecord ... reviewRecord),
        and jobs/<employer>.json, one per employer with a unique name, which its entry names
        (jobs_file) and its fit check reads. A job with a pay figure (pay, from PAY_TABLE) gets pay_typed beside
        it in that file: the figure rounded by paylib.py in its own currency and period, the salary the form step
        types (example: pay "73200 EUR gross a year", pay_typed 75000); a figure paylib.figure does not read gets
        none, and one line counts those jobs, with no figure. An entry also names each posting's saved text
        (text_files: {job id: file}; none on a list run), which the writer reads for a letter, and each posting's
        saved form (questions_files: {job id: file}, from the jobs' questions_file; none on a list run), which the
        fit prompt's second version names beside the texts. A job the person answered "Prepare it unread" for (its
        posting could not be read in two runs, 0.88.0) has prepare_unread in its jobs file and its id in unreadOk,
        and the grade lets it on unread. No readable profile: the parts are
        written without the person's facts and stderr says so once, as career_view.py facts does. A part's file
        that cannot be written: one line and exit 1. Example: "form.json: cannot be written (PermissionError)". A
        run that prepares applications (not --list, not screens alone) with no CV version built (career_view.py cvs
        lists none): one line, exit 1, no args.json.
        --lookup: employer_lookup.py --out's file: "exclude" leaves the employer out, "undecided"
        passes it with quick and its lookup line.
        A collector's search file (cascade: true, 0.89.0) also gives cascade (each posting's id, title, date,
        location lines, unclear place and requirement lines, or person; the person's places, the roles sought, the
        short fit record) and fitLimit (MAX_NEW_PER_RUN; none when unlimited): the workflow's model stages and the
        full check's limit. A list run gets neither.
    workflow_args.py --search <file> --list [--fit-model sonnet|opus|opus-max] [--script <run.js>]
        --list: a list run (APPLY=list: the fit check only; no letters, no drafts, each step's own model); a job the
        tracker holds, found while an earlier search scope period was in force, carries that day's places as its
        scope, in its jobs file and in the args' scopes (0.118.0); --fit-model:
        the fit check's model for this run; --script: also the run script, the workflow's own text with these args
        written in and a counts-only return, for the Workflow tool's scriptPath (0.49.0, tune-search: the args of
        hundreds of employers are too long to type into the call, and a workflow script reads no file).
    workflow_args.py --search <file> [--lookup <file>] --script <run.js>
        the daily search's run (0.64.0): --script without --list, with the lookup's verdicts, as above; the
        Workflow tool runs <run.js> by scriptPath. args.json is written as before, for a call that passes it.
        With FITSCORE_GATE=on (0.119.2) and the model stages, a posting fitscore.py puts in skip, every must row
        named, gets gate (gate()): the workflow leaves it out of the fit step and track.py sync --result records it
        skipped; one line: "left out by the fitscore gate (FITSCORE_GATE=on): 3 of 40 new postings".

Per employer of the search file it runs employer.py check's view: "exclude" leaves it out; a second check due passes
it with screen, known and own (those categories); its verdict goes with it. The rest comes from the scripts the
coordinator ran by hand before: choices.py workflow, variants.py order and models, career_view.py cvs, the setting
draft_answers. The full rules go to the agents as a file; the args keep only what the script itself decides with
(each category's label, action, indirect, custom flag and notes). Example: 102 employers make about 8 KB, where the
args with the rules and every known check inline made 45 KB.
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choices  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import paylib  # noqa: E402
from trackerlib import screen_need, screened_on, unread_answers  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

KEEP = ("label", "action", "indirect", "custom", "notes")
PARTS = ("screen", "facts", "fit", "form", "letter", "review")  # career_view.py's parts, each an args key <part>Record


def with_typed(job, unread):
    """The job with pay_typed right after its pay: the pay figure rounded by paylib in its own currency and period
    (0.63.0). A figure paylib.figure does not read gets none, and its job's id joins unread; a pay_typed the search
    file brought is never kept. Example: {"pay": "73200 EUR gross a year"} gets "pay_typed": 75000."""
    if not isinstance(job, dict) or not ("pay" in job or "pay_typed" in job):
        return job
    typed = paylib.typed_of(job.get("pay")) if job.get("pay") else None
    if job.get("pay") and typed is None:
        unread.append(str(job.get("id", "")))
    out = {}
    for key, value in job.items():
        if key != "pay_typed":
            out[key] = value
        if key == "pay" and typed is not None:
            out["pay_typed"] = typed
    return out


def jobs_files(out_dir, found, unread=None):
    """One file per employer of the search file, <outDir>/jobs/<name>.json, each name unique whatever the case (a
    clash adds -2, -3): {employer: path}. Each fit check reads only its own employer's postings; each job with a
    pay figure holds its pay_typed (with_typed; unread takes the ids of the jobs whose figure was not read).
    Example: "Acme (Parent) GmbH" -> jobs/Acme-Parent-GmbH.json."""
    unread = [] if unread is None else unread
    folder = os.path.join(out_dir, "jobs")
    FOLDERS.append(folder)  # made by write_pending, a run with no employer too (as before 0.83.0)
    taken, out = set(), {}
    for c in found:
        base = re.sub(r"[^A-Za-z0-9]+", "-", c.get("name", "")).strip("-") or "employer"
        name, n = base, 1
        while name.lower() in taken:
            n += 1
            name = f"{base}-{n}"
        taken.add(name.lower())
        path = os.path.join(folder, name + ".json")
        jobs = c.get("jobs", [])
        jobs = [with_typed(j, unread) for j in jobs] if isinstance(jobs, list) else jobs
        PENDING[path] = (json.dumps({"name": c.get("name", ""), "jobs": jobs}, ensure_ascii=False, indent=1), "\n")
        out[c.get("name", "")] = path.replace(os.sep, "/")
    return out


def dated_scopes(env, found, st):
    """{job id: its places} of a list run's jobs that the tracker holds and that were found while an earlier search
    scope period was in force (0.118.0: an old job's fit check, such as the repeat test's, judges its places as they
    were then): the found date by trackerlib.found_day on the tracker's row (a posting's own date is the board's, not
    the found date), the places by choices.place_scope of that day; each such job gets them as its scope in its jobs
    file too. A posting the tracker does not hold, or one found under the current scope, gets none; a daily run gives
    none. Periods with a fault are read as none: one line on stdout (trackerlib.periods_note), and the run goes on.
    st: the open jobstore. Example: {"J7": {"places": ["rome", "roma"], "regions": ["eu"], "not_places": []}}."""
    import trackerlib as tl
    scope = tl.search_scope(env)
    periods, faults = tl.scope_periods(scope)
    if faults:
        print(tl.periods_note(scope))
    if not periods or faults:
        return {}
    rows = {str(job.get("id")): (job, True) for job in st.jobs() if isinstance(job, dict) and job.get("id")}
    rows.update({str(job.get("id")): (job, False) for job in st.archived() if str(job.get("id")) not in rows})

    def whole(job):
        try:
            return st.full(job)
        except jobstore.UNREADABLE:
            return {}
    out = {}
    for c in found:
        for j in c.get("jobs") if isinstance(c.get("jobs"), list) else []:
            got = rows.get(str(j.get("id") or "")) if isinstance(j, dict) else None
            if got is None:
                continue  # a posting the tracker does not hold: today's scope
            row, live = got
            day = tl.found_day(row, (lambda row=row: whole(row)) if live else None)[0]
            if day and tl.scope_in(scope, day)["until"]:
                j["scope"] = out[str(j["id"])] = choices.place_scope(env, day, scope)
    return out


PENDING = {}  # path -> (text, line end): the files a run writes, once every check that can stop it has passed (0.83.0)
FOLDERS = []  # the folders a run makes even with no file in them (jobs/)


def write_one(path, text):
    """One file written whole (recordlib.write_file: a temporary file, then a replace); a fault is one line naming
    the file only (its folder is the person's), exit 1. Example: "args.json: cannot be written (PermissionError)"."""
    import recordlib
    try:
        recordlib.write_file(path, text, os.path.basename(path))
    except OSError as problem:
        sys.exit(f"{os.path.basename(path)}: cannot be written ({type(problem).__name__})")


def write_pending():
    for folder in FOLDERS:
        os.makedirs(folder, exist_ok=True)
    for path, (text, newline) in PENDING.items():
        write_one(path, text.replace("\n", newline))


def run(env, script, *more):
    """The called script's output; what it says on stderr is passed on (example: career_view.py cvs's "no PDF for 2
    Backend Lead.json: ... left out"). The child prints UTF-8 (-X utf8) whatever the code page; no output read is a
    failed call."""
    res = subprocess.run(cli.child(os.path.join(HERE, script), *more, "--env", env.file),
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode or res.stdout is None:
        sys.exit(f"{script} {' '.join(more[:1])} failed: {(res.stderr or 'no output read').strip()[-300:]}")
    if (res.stderr or "").strip():
        print(res.stderr.strip(), file=sys.stderr)
    return res.stdout


def read_json(path, what):
    """A JSON object from a file a script or a person saved (a BOM read too); anything else is one line, exit 1."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as problem:
        sys.exit(f"{what} {path}: not readable as JSON ({type(problem).__name__})")
    if not isinstance(data, dict):
        sys.exit(f"{what} {path}: not a JSON object")
    return data


def draft_answers(env):
    try:
        import profilelib as pl
        # The strict get (0.88.0): true or false, a stored "yes" read as true (before: only the text "yes" counted,
        # so a stored true turned drafts off)
        return pl.setting(pl.load(env), "cenk-jobs", "draft_answers") is True
    except Exception as problem:  # noqa: BLE001 - no readable profile or setting: drafts off, said on stderr
        print(f"draft_answers not read ({problem}): drafts off for this run", file=sys.stderr)
        return False


def current_salary(env):
    """0.99.0 (Cenk, 15 Dec 2026: the latest figure before the role ended is the most recent one an employer can
    have): what a form's current-salary field gets, by the setting current_salary. None: pay_rule (the pay rule's
    figure, as before), also when the setting cannot be read (said on stderr). The record's
    preferences.pay.last_salary {amount, currency, per, gross, until}: last_salary. "missing": last_salary with no such
    figure, so the field goes into needs; until (YYYY-MM) when the record holds one: fx.py --on takes that month's
    rate. Example: {"amount": 5000, "currency": "EUR", "per": "month", "gross": true, "until": "2026-09"}."""
    try:
        import profilelib as pl
        if pl.setting(pl.load(env), "cenk-jobs", "current_salary") != "last_salary":
            return None
    except Exception as problem:  # noqa: BLE001 - no readable profile or setting: the pay rule, said on stderr
        print(f"current_salary not read ({problem}): the pay rule's figure for this run", file=sys.stderr)
        return None
    import careerlib
    try:
        last = ((careerlib.record(env).get("preferences") or {}).get("pay") or {}).get("last_salary")
    except Exception as problem:  # noqa: BLE001 - a record that cannot be read: no figure, said on stderr
        print(f"current_salary: the master record not read ({type(problem).__name__}): the field goes into needs",
              file=sys.stderr)
        last = None
    amount = last.get("amount") if isinstance(last, dict) else None
    if not (isinstance(amount, (int, float)) and not isinstance(amount, bool) and amount > 0
            and re.fullmatch(r"[A-Z]{3}", str(last.get("currency") or "")) and last.get("per") in paylib.PERIODS):
        return "missing"
    until = str(last.get("until") or "")
    return {k: last[k] for k in ("amount", "currency", "per", "gross") if k in last} | (
        {"until": until} if re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", until) else {})


def cascade_args(env, found, passed, fit):
    """The model stages' args (0.89.0, A.cascade): each posting of an employer the run passes (not screen_only) as
    {id, company, title, date, location (its label and its text's location lines), place "unclear" (the collector's
    stage b could not tell), requirements (cascade.requirement_lines of its saved text), answers (the search file's:
    the stages' answers of a run it waited in)}, a link the person sent as
    {id, company, title, date, person: true} alone; the person's places and remote regions (collect_postings.py's,
    one rule), the roles sought in one line (ROLE_TERMS and the saved searches' terms, at most 12), the short fit
    record (cascade.fit_short) and whether the profile is a software one (the discipline rule)."""
    import cascade
    import collect_postings as cp
    from trackerlib import terms
    names = {e["name"] for e in passed if not e.get("screen_only")}
    postings = []
    for c in found:
        if c.get("name") not in names:
            continue
        for j in c.get("jobs") if isinstance(c.get("jobs"), list) else []:
            if not isinstance(j, dict) or not j.get("id"):
                continue
            item = {"id": str(j["id"]), "company": c["name"], "title": str(j.get("title") or "")[:160],
                    "date": str(j.get("date") or "")}
            if j.get("person") is True:
                postings.append(dict(item, person=True))
                continue
            text = ""
            if j.get("text_file") and os.path.isfile(j["text_file"]):
                try:
                    with open(j["text_file"], encoding="utf-8-sig") as fh:
                        text = fh.read()
                except (OSError, ValueError):
                    text = ""
            item["location"] = [x for x in dict.fromkeys([str(j.get("location") or "")]
                                                         + cascade.location_lines(text)) if x][:5]
            if j.get("place") == "unclear":
                item["place"] = "unclear"
            item["requirements"] = cascade.requirement_lines(text) if text else ""
            if isinstance(j.get("answers"), dict):  # the stages' answers of a run it waited in: not asked again
                item["answers"] = j["answers"]
            postings.append(item)
    cp.ENV = env
    regions = cp.load_places(env)
    roles = list(dict.fromkeys(terms(env.get("ROLE_TERMS")) + [w for r in cp.saved_rows(env)
                                                                for w in terms(r.get("query"))]))[:12]
    work = fit.get("work_languages") or []
    return {"postings": postings, "places": list(cp.PLACES), "regions": list(regions),
            "roles": ", ".join(roles) + (f"; work languages: {', '.join(work)}" if work else ""),
            "fitShort": cascade.fit_short(env, fit), "software": cascade.software_profile(env, fit)}


def gate(env, st, postings):
    """The fitscore gate in the search's fit step (0.119.2, FITSCORE_GATE=on): each posting of the model stages (a
    link the person sent left out) whose kept ad text (fetch_jd.kept_text) fitscore.gated puts in skip, every must row
    named, gets gate: the skip's reason and its gaps, at most GATE_CHARS. The workflow leaves it out of every model
    stage and the full check, and returns it among its drops; track.py sync --result records it skipped. A posting
    with no kept text, or graded unknown, stays; so does one whose check fails, with one stderr line: "R4: kept, not
    gated (ValueError)". An id listed twice (two employers' copies) is judged once, by its first copy, and each copy
    marked. Returns the run report's line. Example: {"id": "P3", ..., "gate": "the title asks Senior Go Engineer,
    absent from the record; stack: backend, go"}."""
    import fetch_jd
    import fitscore
    from trackerlib import shorten
    rows, scanned, judged = {str(j.get("id")): j for j in st.jobs("all") if j.get("id")}, {}, {}
    for p in postings:
        if not p.get("person"):
            judged.setdefault(p["id"], p)

    def judge(part):
        preps = {}
        texts = {i: fetch_jd.kept_text(env, i, rows.get(i), st.layout, scanned) for i in part}
        return fitscore.gated(env, part, texts, preps), preps
    try:
        gated, preps = judge(judged)
    except Exception:  # noqa: BLE001 - a fault on one posting: each judged alone, the faulty one kept, named
        gated, preps = {}, {}
        for job_id, p in judged.items():
            try:
                one, its = judge({job_id: p})
            except Exception as problem:  # noqa: BLE001 - it goes to the fit step, as with the gate off
                print(f"{job_id}: kept, not gated ({type(problem).__name__})", file=sys.stderr)
                continue
            gated.update(one)
            preps.update(its)
    marks = {}
    for job_id, why in gated.items():
        said = re.sub(r"^fitscore gate: (a hard gap: )?", "", why)
        gaps = [f"{g.get('kind')}: {g.get('what')}" for g in preps[job_id].get("gaps") or [] if isinstance(g, dict)]
        marks[job_id] = shorten("; ".join(dict.fromkeys([said] + gaps)), GATE_CHARS)
    marked = [p for p in postings if p["id"] in marks and not p.get("person")]
    for p in marked:
        p["gate"] = marks[p["id"]]
    return f"left out by the fitscore gate (FITSCORE_GATE=on): {len(marked)} of {len(postings)} new postings"


def ad_stops(env, st, postings):
    """The ad stops (adstops.py, one of its SWITCHES on, 0.126.0), after the fitscore gate: each posting not
    marked yet (a link the person sent and one that waits with its answers left out) whose kept text meets a rule
    gets gate, the why, and gate_by "ad stop"; the workflow and the sync treat it as the fitscore gate's. Returns the
    run report's line. Example: {"id": "P3", ..., "gate": "the pay it states is far under yours", "gate_by": "ad
    stop"}; "left out by the ad stops: 4 of 40 new postings (3 language, 1 pay)"."""
    import adstops
    import collect_postings as cp
    import fetch_jd
    from trackerlib import shorten
    cp.ENV, fit = env, choices.fit_settings(env)
    rows, scanned, marks, seen = {str(j.get("id")): j for j in st.jobs("all") if j.get("id")}, {}, {}, set()
    for p in postings:
        if p.get("person") or p.get("gate") or p.get("answers") or p["id"] in seen:
            continue
        seen.add(p["id"])
        try:
            path = fetch_jd.kept_text(env, p["id"], rows.get(p["id"]), st.layout, scanned)
            got = adstops.stop(env, fit, fetch_jd.body(path), p["title"]) if path else None
        except Exception as problem:  # noqa: BLE001 - it goes to the fit step, as with the stops off
            print(f"{p['id']}: kept, not stopped ({type(problem).__name__})", file=sys.stderr)
            continue
        if got:
            marks[p["id"]] = got
    marked = [p for p in postings if p["id"] in marks and not p.get("person")]
    for p in marked:
        p.update(gate=shorten(marks[p["id"]][1], GATE_CHARS), gate_by="ad stop")
    rules = [marks[p["id"]][0] for p in marked]
    each = ", ".join(f"{rules.count(r)} {r}" for r in dict.fromkeys(sorted(rules)))
    return f"left out by the ad stops: {len(marked)} of {len(postings)} new postings" + (f" ({each})" if each else "")


def vector_gate(env, st, postings):
    """The vector gate on the ads (vectors.py, VECTOR_GATE=on, 0.125.0), after the fitscore gate: each posting not
    marked yet (a link the person sent and one that waits with its answers left out) whose kept text's requirement
    lines are nearest to lines the person lacked gets gate, the worst line, and gate_by "vector gate"; the workflow
    and the sync treat it as the fitscore gate's. A probed one goes on. Returns the run report's line, "" when the
    part is off. Example: {"id": "P3", ..., "gate": "lines like ones you lack: Production Terraform", "gate_by":
    "vector gate"}."""
    import vectors
    judge = vectors.judge(env, st, "ads")
    if judge is None:
        return ""
    import fetch_jd
    from trackerlib import shorten
    rows, scanned, marks, seen = {str(j.get("id")): j for j in st.jobs("all") if j.get("id")}, {}, {}, set()
    for p in postings:
        if p.get("person") or p.get("gate") or p.get("answers") or p["id"] in seen:
            continue
        seen.add(p["id"])
        try:
            path = fetch_jd.kept_text(env, p["id"], rows.get(p["id"]), st.layout, scanned)
            got = judge.ad_out(fetch_jd.body(path), p["title"]) if path else None
        except Exception as problem:  # noqa: BLE001 - it goes to the fit step, as with the gate off
            print(f"{p['id']}: kept, not gated ({type(problem).__name__})", file=sys.stderr)
            continue
        if got and judge.note(p["id"], "ad", p["title"], got[0], got[1][0][1]):
            marks[p["id"]] = shorten("lines like ones you lack: " + got[1][0][1], GATE_CHARS)
    judge.close()
    marked = [p for p in postings if p["id"] in marks and not p.get("person")]
    for p in marked:
        p.update(gate=marks[p["id"]], gate_by="vector gate")
    return f"left out by the vector gate (VECTOR_GATE=on): {len(marked)} of {len(postings)} new postings"


GATE_CHARS = 87  # a gate's why: with track.py sync's "fit: a hard gap: " and " (fitscore gate)", a note's 120


def main():
    args = sys.argv[1:]
    opts, screens = {}, []
    while "--screen" in args:
        i = args.index("--screen")
        if i + 1 >= len(args):
            sys.exit("--screen takes an employer's name")
        screens.append(args[i + 1])
        del args[i:i + 2]
    for flag in ("--env", "--search", "--lookup", "--tag", "--out", "--fit-model", "--script"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    listed = "--list" in args
    if listed:
        args.remove("--list")
    if opts.get("--fit-model") and opts["--fit-model"] not in choices.KEYS["FIT_MODEL"][0]:
        sys.exit(f"--fit-model is one of {', '.join(choices.KEYS['FIT_MODEL'][0])}: got {opts['--fit-model']!r}")
    if args or not (opts.get("--search") or (screens and opts.get("--out"))):
        sys.exit(cli.usage(__doc__, __file__))
    if hasattr(sys.stdout, "reconfigure"):  # an employer's name may hold a letter the console's code page lacks
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(opts.get("--env"), __file__)
    slash = lambda p: p.replace(os.sep, "/")  # noqa: E731
    unread_ok = []  # the jobs the person asked to prepare unread (0.88.0)
    if opts.get("--search"):
        search = os.path.abspath(opts["--search"])
        out_dir = os.path.dirname(search)
        doc = read_json(search, "--search")
        found = doc.get("companies") or []
        cascading = doc.get("cascade") is True  # a collector's file of 0.89.0: the model stages run
        if not isinstance(found, list) or not all(isinstance(c, dict) for c in found):
            sys.exit(f"--search {search}: its companies are not a list of objects")
        # A posting's text saved after the search file was written (0.88.0: fetch_jd.py --missing, or the session with
        # --posting --text from the reader's hand-back) is its text_file, as one the collector saved is. A job the
        # person answered "Prepare it unread" for (trackerlib.unread_answers) is marked prepare_unread and named in
        # unreadOk: the fit check takes it from its title and card, and the grade lets it on unread.
        import fetch_jd
        answers = unread_answers(env)
        if answers["broken"]:
            print(f"{answers['broken']}: no answer to \"Prepare it unread\" read", file=sys.stderr)
        for c in found:
            for j in c.get("jobs") if isinstance(c.get("jobs"), list) else []:
                if isinstance(j, dict) and j.get("id") and not j.get("text_file") \
                        and os.path.isfile(fetch_jd.posting_file(env, j["id"])):
                    j["text_file"] = slash(fetch_jd.posting_file(env, j["id"]))
                if isinstance(j, dict) and str(j.get("id") or "") in answers["apply"]:
                    j["prepare_unread"] = True
                    unread_ok.append(str(j["id"]))
    else:
        search, out_dir, found, cascading = "", os.path.abspath(opts["--out"]), [], False
        os.makedirs(out_dir, exist_ok=True)
    lookup = {}
    if opts.get("--lookup"):
        lookup = read_json(opts["--lookup"], "--lookup")

    # The records first: one that cannot be read ends here, before a file is written (0.83.0: rules.json and the
    # record parts were written, then the tracker's line ended the call).
    st = jobstore.open(env)
    # 0.85.0: a merged jobs.json beside an EMPLOYER_CHECKS without its marker (its held exclusions gone): one line
    st.one_verdict()
    # (employer, title) of each job sent; an employer's own picked by el.same (0.81.1: a part in brackets alone,
    # "(agency)", joined two employers' titles).
    applied = []
    for company, job in st.pairs():
        if job.get("status") == "submitted" or job.get("applied"):
            applied.append((job.get("company") or company.get("name", ""), str(job.get("title") or "")))
    for job in st.archived():  # the archived jobs from the index alone (0.78.0); none on the old layout
        if job.get("status") == "submitted" or job.get("applied"):
            applied.append((job.get("company") or "", str(job.get("title") or "")))
    employers = el.checks_file(env).get("employers", {}) if env.get("EMPLOYER_CHECKS") else {}

    rule_set = el.rules(env)
    rules_file = os.path.join(out_dir, "rules.json")
    compact = {"categories": {c: {k: v for k, v in (s or {}).items() if k in KEEP and v not in ("", None, False)}
                              for c, s in rule_set.get("categories", {}).items()}}
    # The record parts, one file each, as career_view.py <part> --out writes them: the record and the profile are
    # read once for the six. facts stays for a session that holds the workflow call of before 0.61.0. Each is built
    # before the first file is written.
    import careerlib
    import profilelib as pl
    parts, notes, part_texts = {}, {}, {}
    try:
        defined = careerlib.load(env)
        record, profile = careerlib.record(env), pl.load(env)
        for scope in PARTS:
            parts[scope] = os.path.join(out_dir, scope + ".json")
            view, notes[scope] = careerlib.build(defined, scope, record, profile)
            part_texts[scope] = careerlib.text_of(view)
    except careerlib.PartsError as fault:
        sys.exit(f"career_view.py parts failed: {fault}")
    PENDING[rules_file] = (json.dumps(rule_set, ensure_ascii=False, indent=1), "\n")
    # as career_view.py --out writes them: the platform's line ends
    PENDING.update({parts[scope]: (part_texts[scope], os.linesep) for scope in PARTS})
    # No readable profile: said once, in the words career_view.py facts prints; the parts are written without it.
    note = notes.get("facts") or next((n for n in notes.values() if n), "")
    if note:
        print(note, file=sys.stderr)
    try:
        cvs = json.loads(run(env, "career_view.py", "cvs") or "[]")
    except ValueError:
        sys.exit("career_view.py cvs: its output is no JSON list")

    no_typed = []
    scopes = dated_scopes(env, found, st) if listed else {}  # 0.118.0: before the jobs files, which carry it
    files = jobs_files(out_dir, found, no_typed)
    passed, known, left = [], {}, []
    for c in found:
        name = c.get("name", "")
        view = el.check_view(env, name, rule_set, employers=employers)
        free = lookup.get(name) if isinstance(lookup.get(name), dict) else {}
        if view["verdict"] == "exclude" or free.get("verdict") == "exclude":
            left.append(f"{name} | exclude | " + "; ".join(view["reasons"] or [free.get("why", "")])[:200])
            continue
        entry = {"name": name, "jobs_file": files[name]}
        # Each posting's saved text, by job id: the writer reads it for a letter in place of fetching the posting.
        texts = {str(j["id"]): j["text_file"] for j in c.get("jobs") or []
                 if isinstance(j, dict) and j.get("id") and j.get("text_file")}
        if texts and not listed:
            entry["text_files"] = texts
        # Each posting's saved form, by job id (0.62.0): the fit prompt's second version names it to read at once.
        forms = {str(j["id"]): j["questions_file"] for j in c.get("jobs") or []
                 if isinstance(j, dict) and j.get("id") and j.get("questions_file")}
        if forms and not listed:
            entry["questions_files"] = forms
        if view["verdict"] and not view["never_checked"]:
            entry["verdict"] = view["verdict"]
        if view.get("research"):  # published facts: a lead for whichever check runs
            known[name] = {"research": view["research"]}
        if view["recheck"]:
            entry.update(screen=True, known=True, own=view["recheck"])
            known[name] = {k: view[k] for k in ("checks", "research") if view.get(k)}
        if free.get("verdict") == "undecided":
            entry.update(quick=True, lookup=str(free.get("why", ""))[:240])
        titles = sorted({t for company, t in applied if t and el.same(name, company)})  # a job with no title: none
        if titles:
            entry["applied_jobs"] = titles[:10]
        passed.append(entry)

    # The full check before a first hiring step (--screen): once per employer, by the date track.py sync keeps.
    held = st.tracker()
    for name in screens:
        when = screened_on(held, name)
        view = el.check_view(env, name, rule_set, employers=employers)
        # 0.95.0: one rule with employer.py recheck-running and track.py step: a screen 90 days old or less still
        # gets its due second check ("own"), never only "screened on" (an unreadable date: the full check again).
        need = screen_need(when, datetime.date.today().isoformat(), view["recheck"])
        if not need:
            print(f"screened on {when}: {name}")
            continue
        if view["verdict"] == "exclude":
            left.append(f"{name} | exclude | " + "; ".join(view["reasons"])[:200])
            continue
        entry = next((e for e in passed if e["name"] == name), None)
        if need == "own":
            print(f"screened on {when}: {name}: second check due: " + ", ".join(view["recheck"]))
            if entry:  # its new postings' fit first; then only the second check, on the findings known
                entry.update(screen=True, known=True, own=view["recheck"], hiring_step=True)
            else:
                entry = {"name": name, "screen": True, "screen_only": True, "known": True, "own": view["recheck"]}
                passed.append(entry)
            known[name] = {k: view[k] for k in ("checks", "research") if view.get(k)}
            continue
        if entry:
            # Its new postings are fit-checked first, then the full check runs: without "known", a due second check
            # ("own") runs after the screen instead of in its place. hiring_step: the screen runs whatever the
            # postings' fit and on a list run, as for a screen-only entry; nothing is prepared without a fit.
            entry.update(screen=True, hiring_step=True)
            entry.pop("known", None)
            continue
        # No new posting: only the screen runs (screen_only), with what the records already hold as its starting point.
        entry = {"name": name, "screen": True, "screen_only": True}
        if view["verdict"] and not view["never_checked"]:
            entry["verdict"] = view["verdict"]
        if view["checks"] or view.get("research"):
            known[name] = {k: view[k] for k in ("checks", "research") if view.get(k)}
        passed.append(entry)

    # A run that prepares applications needs a CV version built (0.81.1: it started with "cvs": [], and the fit prompt
    # listed none); a list run and a run of screens alone prepare nothing.
    if not cvs and not listed and any(not e.get("screen_only") for e in passed):
        sys.exit("no CV version is built (career_view.py cvs lists none): build one with build_cv.py, then run this "
                 "again; args.json not written")
    vector_gating, vector_line = False, ""  # 0.125.0: the vector gate on the ads
    stopping, stop_line = False, ""  # 0.126.0: the ad stops
    gating, gate_line = False, ""  # 0.119.2: the fitscore gate on a daily run with the model stages; a bad value
    # ends the run here, before a file is written
    if cascading and not listed:
        import fitscore
        gating = fitscore.gate_on(env)
        import vectors
        vector_gating = vectors.gate_on(env) and choices.value(env, "VECTOR_PROBE") is not None  # a bad value ends it
        import adstops
        stopping = [adstops.on(env, key) for key in adstops.SWITCHES]  # each read: a bad value ends it
        if stopping[0]:
            adstops.least_pay(env)
        stopping = any(stopping)
        try:  # the master record as the gate reads it (fitscore.Held): a fault ends the run before a file is written
            if gating:
                fitscore.Held(env, record)
        except Exception as problem:  # noqa: BLE001 - one line, as the record parts' fault above
            sys.exit(f"the master record: not read for the fitscore gate ({type(problem).__name__}): fix it, or "
                     "run with FITSCORE_GATE=off; args.json not written")
    write_pending()  # every check above passed: rules.json, the record parts and the jobs files
    tag = opts.get("--tag") or datetime.datetime.now().strftime("r%m%d%H%M")
    result = {
        "person": pl.person(env)["name"],
        "masterRecord": slash(env.path("MASTER_RECORD")), "envFile": slash(os.path.abspath(env.file)),
        "scripts": slash(HERE), "python": slash(sys.executable),  # the workflow's PY: -I -B -X utf8 (cli.child)
        "searchFile": slash(search), "outDir": slash(out_dir),
        "bodiesDir": slash(env.path("LETTER_BODIES_DIR")), "lettersDir": slash(env.path("LETTERS_DIR")), "tag": tag,
        **{scope + "Record": slash(parts[scope]) for scope in PARTS},
        "rulesFile": slash(rules_file), "employerRules": compact, "known": known,
        "cvs": cvs, "order": (run(env, "variants.py", "order").split() or ["employer-first"])[0],
        "models": json.loads(run(env, "variants.py", "models") or "{}"),
        "draftAnswers": draft_answers(env), "currentSalary": current_salary(env), **choices.workflow_args(env),
        "companies": passed,
    }
    clues = env.path("FIT_CLUES") if env.get("FIT_CLUES") else os.path.join(env.home, "apply", "fit-clues.md")
    if os.path.isfile(clues):
        result["fitClues"] = slash(clues)  # feedback.py clues: earlier replies, read by the fit check
    if unread_ok:
        result["unreadOk"] = unread_ok  # the person answered "Prepare it unread": the grade lets these on
    if cascading and not listed:
        # 0.89.0: the model stages (b-model, c-model, d) before the full check, which takes at most MAX_NEW_PER_RUN.
        result["cascade"] = cascade_args(env, found, passed, result["fit"])
        gate_line = gate(env, st, result["cascade"]["postings"]) if gating else ""
        stop_line = ad_stops(env, st, result["cascade"]["postings"]) if stopping else ""
        vector_line = vector_gate(env, st, result["cascade"]["postings"]) if vector_gating else ""
        limit = choices.value(env, "MAX_NEW_PER_RUN")[0]  # a number of decimal digits, or unlimited (choices.problem)
        if limit != "unlimited":
            result["fitLimit"] = int(limit)
    if listed:
        result.update(apply="list", letters="never", draftAnswers=False, models={})
    if scopes:
        result["scopes"] = scopes  # the workflow's hires_in rule takes a job's own by its id
    if opts.get("--fit-model"):
        result["fitModel"] = opts["--fit-model"]
    path = os.path.join(out_dir, "args.json")
    write_one(path, json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    for line in left:
        print("left out: " + line)
    if no_typed:
        # The count and the reason only: a pay figure is private and is in no printed line.
        print(f"pay_typed not set for {len(no_typed)} job{'s' if len(no_typed) != 1 else ''}: the pay figure is "
              "not one amount, one currency and one period; the form step rounds it with fx.py")
    for line in (gate_line, stop_line, vector_line):
        if line:
            print(line)
    print(f"{slash(path)}: {os.path.getsize(path)} bytes, {len(passed)} employers, {len(left)} left out")
    if opts.get("--script"):
        with open(os.path.join(HERE, "..", "workflows", "screen-and-prepare.js"), encoding="utf-8-sig") as fh:
            funnel = fh.read()
        marker = "\nconst A = args\n"
        if marker not in funnel:
            sys.exit("workflows/screen-and-prepare.js has no line 'const A = args': no run script written")
        text = funnel.replace(marker, "\nconst A = " + json.dumps(dict(result, countsOnly=True), ensure_ascii=True)
                              + "\n", 1)
        write_one(opts["--script"], text)
        print(f"{slash(os.path.abspath(opts['--script']))}: the run script, {len(text)} characters, args written in")


if __name__ == "__main__":
    main()
