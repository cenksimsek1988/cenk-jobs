"""A screening run's answers into the records: the employers it checked, the jobs it prepared, the jobs it dropped.

The workflow keeps a journal: one line an agent, with the agent's label and its answer.
    excl-quick:<employer>, excl-screen:, excl-verify:, excl-judge:   an employer check, each later one the stricter
    excl-own:<employer>                                              the person's own notes held against its findings
    prep-fit:<employer>, prep-jobs:<employer>                        the fit check, then the prepared forms
"""

import json
import re
import sys

import cascade
import choices
import employerlib as el
import jobs
import jsenv
import links
import model
import offers
import places
import questions
import runlog
import store
import vectors
import views
import web
from trackerlib import UNREAD_ASK, UNREAD_OPTIONS, as_result, graded_stamp, unread_answers

CHECKS = ("excl-judge:", "excl-verify:", "excl-screen:", "excl-quick:")  # the deciding one first


def answers(journals):
    """{label: its last answer}, in the order of the journals. A cut last line is left out; any other broken line ends
    the command before anything is written."""
    out = {}
    for journal in journals:
        try:
            with open(journal, encoding="utf-8-sig") as f:
                lines = [line for line in f if line.strip()]
        except (OSError, ValueError) as fault:
            sys.exit(f"sync: {journal} cannot be read ({type(fault).__name__}): nothing was changed")
        labels = {}
        for n, line in enumerate(lines, 1):
            try:
                row = json.loads(line)
            except ValueError:
                if n < len(lines):
                    sys.exit(f"sync: {journal}: line {n} is no JSON: nothing was changed")
                print(f"sync: {journal}: its last line is cut: left out")
                continue
            if row.get("type") == "started":
                labels[row.get("agentId")] = row.get("label", "")
            elif row.get("type") == "result":
                label, value = labels.get(row.get("agentId"), ""), as_result(row.get("result"))
                out.pop(label, None)  # an answer given again counts at its new place
                out[label] = _clean(label, value) if isinstance(value, dict) else {}
    return out


def _clean(label, value):
    """An answer without the parts nobody can use: a check that is no object, a job with no id."""
    good = {
        "checks": lambda x: isinstance(x, dict) and x.get("category"),
        "jobs": lambda x: isinstance(x, dict) and isinstance(x.get("id"), str),
    }
    value = dict(value)
    for key, ok in good.items():
        held = value.get(key) if isinstance(value.get(key), list) else []
        if key in value:
            value[key] = [x for x in held if ok(x)]
            if len(value[key]) < len(held):
                print(f"sync: {label}: {len(held) - len(value[key])} of its {key} cannot be read: left out")
    return value


def by_employer(done, *prefixes):
    """{employer: {prefix: answer}} of the answers of these kinds."""
    out = {}
    for label, value in done.items():
        prefix = next((p for p in prefixes if label.startswith(p)), "")
        if prefix:
            out.setdefault(label[len(prefix) :], {})[prefix] = value
    return out


# --- the employers ---


def judge(rec, name, got, order):
    """What a run found out about one employer, into the employer records. True when a full check was completed."""
    env, rules = rec.env, el.rules(rec.env)
    own = {c["category"]: c for c in got.get("excl-own:", {}).get("checks") or [] if c.get("own_level") in el.OWN_LEVELS}
    best = next((got[p] for p in CHECKS if p in got), None)
    if best is None:  # its findings are on record: only the second look at them ran
        known = el.lookup(env, name)
        for category, check in own.items():
            if el.second_check_due(rules, category, known.get(category) or {}):
                el.set_own(env, name, category, check["own_level"], check.get("why", ""))
        el.record(env, name, verdict=el.decide(env, name, el.lookup(env, name))[0])
        return False
    found = {}
    for prefix in reversed(CHECKS[1:3]):  # the first check, then the second; the deciding one over both
        found.update({c["category"]: c for c in got.get(prefix, {}).get("checks") or []})
    found.update({c["category"]: c for c in best.get("checks") or []})
    quick = not any(p in got for p in CHECKS[:3])
    checks = {
        c: {f: check.get(f, "") for f in ("status", "level", "fact", "source_url")} | ({"quick": True} if quick else {})
        for c, check in found.items()
        if c in rules["categories"]
    }
    for category, check in own.items():
        if category in checks and el.second_check_due(rules, category, checks[category]):
            checks[category].update(el.own_fields(rules, category, check["own_level"], check.get("why", "")))
    if checks:
        el.record(env, name, checks, verdict=el.decide(env, name, checks)[0])
    if best.get("verdict") == "exclude" and not el.excluding(env, name):
        # The check says no and names no finding that does: held, so a later run cannot weaken it. Only the person can.
        why = "; ".join(str(h.get("finding", ""))[:110] for h in best.get("hits") or [] if isinstance(h, dict))
        el.record(env, name, verdict="exclude", held={"verdict": "exclude", "date": model.today(), "from": "screen", "categories": []})  # fmt: skip
        print(f"{name}: excluded by its check: {why or 'no finding named'}")
    first, second = got.get("excl-screen:"), "excl-verify:" in got or "excl-judge:" in got
    if first is None:
        return False
    clear = {c["category"] for c in first.get("checks") or [] if c.get("status") == "clear"}
    after = max((order.index(p + name) for p in CHECKS[:2] if p in got), default=-1) > order.index("excl-screen:" + name)
    return second and after or first.get("verdict") != "exclude" and clear >= set(rules["categories"])


def employers(rec, done):
    order = list(done)
    for name, got in by_employer(done, *CHECKS, "excl-own:").items():
        if judge(rec, name, got, order):
            rec["employers"].setdefault("employers", {}).setdefault(name, {})["screened"] = model.today()
            for job_id, job in rec.jobs.items():
                gone = [t for t in job.get("todo") or [] if model.closes(t, job) == "check" and el.same(job["employer"], name)]
                if gone:
                    job["todo"] = [t for t in job["todo"] if t not in gone]
                    print(f"{job_id}: the full check of {name} is done: its to-do is out")


# --- the prepared jobs ---


def prepared(done):
    """{job id: its preparation}: the fit check's answer with the prepared form over it. A job whose form was due and
    never came, or came unreviewed, says review "due"."""
    out, order = {}, list(done)
    for name, got in by_employer(done, "prep-fit:", "prep-jobs:").items():
        fit, form = got.get("prep-fit:"), got.get("prep-jobs:")
        fits = {j["id"]: j for j in (fit or {}).get("jobs") or []}
        forms = {j["id"]: j for j in (form or {}).get("jobs") or []}
        formed = form is not None and (fit is None or order.index("prep-jobs:" + name) > order.index("prep-fit:" + name))
        for job_id in {**fits, **forms}:
            prep = {**fits.get(job_id, {}), **forms.get(job_id, {}), "company": name}
            if formed and prep.get("action") == "apply" and "review" not in prep:
                prep["review"] = "due"
            out[job_id] = prep
    return out


def with_keys(prep, names):
    """A preparation with the words of the lists beside its free ones: platform_key, cv_variant, mode_key."""
    prep = {k: v for k, v in prep.items() if k not in ("id", "company")}
    if prep.get("platform_key") not in model.PLATFORMS and ("platform" in prep or "platform_key" in prep):
        prep["platform_key"] = links.platform_key(prep.get("platform"))
    if prep.get("variant") or prep.get("cv_pdf"):
        prep["cv_variant"] = jobs.cv_name(prep.get("variant") or prep["cv_pdf"], names)
    if "setup" in prep:
        prep["mode_key"] = places.mode_key(prep["setup"])
    if web.not_kept("apply_url", prep.get("apply_url")):
        prep["apply_url"] = ""  # read off a page by an agent: only a web link is ever opened
    prep["needs"] = [n for n in prep.get("needs") or [] if not model.optional_consent(n)]
    return prep


def attach(rec, job_id, prep, rules, names):
    """One prepared job into its record, graded by the person's settings. Returns what is left to do: "" or "unread"."""
    env, job = rec.env, rec.jobs[job_id]
    prep = choices.graded(prep, *rules)
    if prep.get("grade") == "unread" and job["status"] == "found":
        if job_id not in unread_answers(env)["apply"]:
            return "unread"
        prep.update(action=prep.get("action") or "apply", grade="unread")  # the person said: prepare it unread
        print(f"prepared unread (your answer): {job_id} {job['employer']}")
    if prep.get("action") == "apply" and prep.get("review", "done") != "done":
        print(f"{job_id}: not reviewed: held for the next run")  # an unchecked answer is never sent
        if job["status"] == "found":
            job["unreviewed"] = model.today()
        return ""
    job.pop("unread", None)
    job.pop("unreviewed", None)
    old, prep = job.get("prep") or {}, with_keys(prep, names)
    if prep.get("grade"):
        job["grade"] = prep["grade"]
        same = {k: v for k, v in old.items() if k not in ("graded", "regraded")} == prep and old.get("graded")
        prep["graded"] = same or graded_stamp("fit check", model.today())
    title = prep.pop("title", "") or job["title"]
    if title != job["title"]:
        job.setdefault("title_posted", job["title"])
        job["title"] = title
    job["prep"] = prep
    last = (job.get("history") or [{}])[-1]
    if job["status"] == "to-apply" and last.get("planned") and prep.get("action") != "apply":
        jobs.change(rec, job_id, "pending", "plan undone: the fit is a skip now")
    elif job["status"] == "found":
        decide(rec, job_id, prep)
    return ""


def decide(rec, job_id, prep):
    """A found job takes the fit check's word: a fit to send, or skipped with the reason."""
    if prep.get("action") != "skip":
        jobs.change(rec, job_id, "pending", "fit: apply")
        return
    code, detail = model.fit_reason(prep.get("reason"))
    note = model.shorten("fit: " + (prep.get("reason") or "skip"), model.CAPS["note"])
    jobs.end(rec, job_id, code, detail, note)


def dropped(rec, part, done):
    """The postings the first stages dropped, skipped with their reason; the answers of those that wait are kept for the
    next run."""
    drops, waiting, titles = cascade.dropped_of(part), cascade.answers_of(part, model.today()), []
    by_title = {i for i, d in (part.get("drops") or {}).items() if d.get("stage") == "c-model"}
    n = 0
    for job_id, job in list(rec.jobs.items()):
        if job["status"] != "found" or job.get("prep"):
            continue
        if job_id in waiting:
            job["stage_answers"] = waiting[job_id]
        if job_id in drops:
            job.pop("stage_answers", None)
            job.pop("unread", None)
            decide(rec, job_id, {"action": "skip", "reason": drops[job_id]})
            titles += [job["title"]] if job_id in by_title else []
            n += 1
    if vectors.gate_on(rec.env):  # a title the reader kept or dropped is an example for the vector gate
        went = {a["id"] for label, got in done.items() if label.startswith("fit-cheap:") for a in got.get("jobs") or [] if a.get("title") == "go"}  # fmt: skip
        vectors.learn_titles(rec.env, titles, "drop", "sift")
        kept = [rec.job(i)["title"] for i in went - by_title if rec.job(i)]
        vectors.learn_titles(rec.env, kept, "open", "sift")
    if n:
        print(f"cheap fit stages: {n} job(s) skipped (a place, a title, a requirement or a gate)")


# --- what is asked after the write ---


def run_now(env):
    """The start of the open run, the day outside one: two syncs of one run read a posting once."""
    return str((runlog.open_run(runlog.rows(env)) or {}).get("time") or model.today())


def unread(env, found, seen_before):
    """Each posting nobody could read in full: a problem of the run, and after a second run in a row a question."""
    asked = unread_answers(env)["asked"]
    for job_id, job in found.items():
        label = f"{job['employer']} · {job['title']}"
        if job_id in seen_before and job_id not in asked:
            text = f"{model.shorten(label, model.CAPS['question'] - len(UNREAD_ASK) - 2)}: {UNREAD_ASK}"
            with store.edit(env) as rec:
                questions.add(rec, "job", text, [job_id], options=UNREAD_OPTIONS)
            asked.add(job_id)
        do = (
            "asked on the Questions page: prepare it unread, or skip it"
            if job_id in asked
            else f"read it in a browser and save its text (fetch_jd.py {job_id} --text <file>)"
        )
        runlog.note(env, "screen", f"not read in full: {job_id} {job['url']}", do, key=f"unread {job_id}")


YEARS = re.compile(r"(?i)^\s*years:\s*(.+?)\s*(?:\([^)]*\))?\s*$")
NO_SKILL = re.compile(  # a sentence or a list, not one skill's name
    r"(?i)[,;:()|&]|\s/\s|\b(any|not|no|all|each|every|other|others|and|or|the|is|are|in|of|with|for|named|missing|"
    r"skills?|record|form_answers|etc|e\.g)\b|\ban?\s"
)


def years_asks(env, preps):
    """A line for each "years: <skill>" a form needs and the record does not hold, ready to run."""
    import careerlib

    given, out = careerlib.answers_given(careerlib.record(env)), []
    for job_id, prep in preps.items():
        for skill in (m[1].strip() for m in map(YEARS.match, map(str, prep.get("needs") or [])) if m):
            if NO_SKILL.search(skill) or len(skill.split()) > 4 or len(skill) > 40:
                out.append(f"years not asked: {job_id}: {no_quotes(skill)[:60]!r} is no single skill: read its form")
                continue
            skill = re.sub(r"[^\w +#./-]", "", skill).strip()  # the line is run as it is printed
            slug = re.sub(r"[^a-z0-9]+", "_", jsenv.plain(skill).replace("++", "pp").replace("#", "sharp")).strip("_")
            line = f'ask: questions.py add fact "Years of {skill}?" key=years_{slug} job={job_id}'
            if slug and not str(given.get("years_" + slug) or "").strip() and line not in out:
                out.append(line)
    return out


def no_quotes(text):
    return text.replace('"', "'")


# --- the command ---


def sync(env, journals, result=""):
    """Everything one run found, written in one go; then the repeats, the questions and the queue."""
    part = {}
    if result:
        try:
            with open(result, encoding="utf-8-sig") as f:
                part = cascade.result_part(json.load(f))
        except (OSError, ValueError):
            sys.exit(f"--result: {result[:80]} is no readable JSON file")
    done, now = answers(journals), run_now(env)
    if not part and any(label.startswith(("fit-cheap:", "fit-req:")) for label in done):
        print("the first stages' drops are not recorded: run sync again with --result <the workflow's result>")
    rules = (choices.value(env, "APPLY_FITS")[0], choices.fit_settings(env), *choices.per_day(env))
    not_read, before = {}, set()
    with store.edit(env) as rec:
        employers(rec, done)
        excluded = {}
        for job_id, prep in prepared(done).items():
            job = rec.jobs.get(job_id)
            if not job or not el.same(job["employer"], prep["company"]):
                continue  # an agent named a job that is not its own
            name = job["employer"]
            if name not in excluded:
                excluded[name] = bool(env.get("EMPLOYER_CHECKS")) and el.check_view(env, name)["verdict"] == "exclude"
            if excluded[name]:
                print(f"{job_id}: {name} is excluded: its preparation is not kept")
            elif attach(rec, job_id, prep, rules, jobs.cv_names(env)):
                if job.get("unread") and job["unread"] != now:
                    before.add(job_id)
                job["unread"], not_read[job_id] = now, job
        dropped(rec, part, done)
    unread(env, not_read, before)
    settle(env, prepared(done))


def settle(env, preps):
    """The jobs of this run against those applied to: a proven repeat ends, a possible one waits on a question. Then
    what is left, as the queue lists it."""
    view = views.View(env)
    ids = [i for i in views.queue(view, set(preps))[2]]
    ends = {}
    if ids:
        ends, _ = offers.settle(env, ids, [i for i, j in view.jobs.items() if j["status"] in model.TO_SEND])
        with store.edit(env) as rec:
            for job_id, (code, old, why) in ends.items():
                jobs.end(rec, job_id, code, old, model.shorten(f"{code} of {old}: {why}", model.CAPS["note"]))
                print(f"same offer, left out: {job_id}: {code} of {old}: {why}")
    lines, held, ids = views.queue(views.View(env), set(preps))
    print("\n".join([*lines, *held, *years_asks(env, {i: preps[i] for i in ids})]))
    print(f"queue: {len(lines)} of this run (all: track.py queue)")
