"""The first half of a screening: which new postings fit. Three filters, the cheapest first, and one full check.

    free    the ad's own plain words (rules.py) and titles by their meaning (vectors.py): no model
    cheap   one call for 15 postings, on title, place and requirement lines: drops only a clear no
    fit     the whole ad against the person's card: every gap named, graded in code (grade.py)

A doubt, a failed task or an answer that shows no words of the ad keeps the posting. A link the person sent themselves
goes straight to the fit check."""

import os
import re

import documents
import employers
import fx
import grade
import jobs
import jsenv
import links
import model
import offers
import places
import questions
import read_text
import rules
import runlog
import searches
import settings
import store
import tasks
import vectors
from tasks import obj

CHEAP_BATCH, FIT_BATCH = 15, 4  # postings a task


def batches(ids, size):
    return [ids[n : n + size] for n in range(0, len(ids), size)]


# --- the ad's text ---

REQUIRES = (
    r"(?:minimum qualifications|basic qualifications|preferred qualifications|qualifications|requirements|"
    r"required skills|must[- ]haves?|what you(?:.ll)? bring|what we(?:.re| are) looking for|your profile|"
    r"who you are|about you|you have|skills (?:and|&) experience)"
)
OFFERS = re.compile(
    r"(?im)^[ \t#*>_-]*(?:nice[- ]to[- ]haves?|bonus points|benefits|perks|what we offer|we offer|our offer|"
    r"compensation|salary|pay range|about us|about the company|about the team|how to apply|why join|the process|"
    r"interview process|equal opportunity)\b"
)
LOCATION = re.compile(
    r"(?im)^[ \t#*>_-]*(?:job[ \t]+|work[ \t]+|office[ \t]+)?(?:locations?|based[ \t]+in)[ \t*_]*:[ \t*_]*"
    r"([^\n]{2,120})$"
)


def ad_text(env, job_id):
    """A posting's saved text, "" when nobody read it in full."""
    text = read_text.saved(env, job_id)
    return text if len(text) >= read_text.MIN_TEXT else ""


def requirement_lines(text, limit=1500):
    """The part of an ad that says what it requires: under its first such heading up to the next one of another kind,
    else after the first such word, else its start. Example: "Requirements:\\n- 5 years\\nBenefits\\n- a bike" is
    "- 5 years"."""
    head = re.search(rf"(?im)^[ \t#*>_-]*{REQUIRES}\b[ \t*_:-]*", text)
    if head:
        end = OFFERS.search(text, head.end())
        text = text[head.end() : end.start() if end else len(text)]
    else:
        word = re.search(rf"(?i)\b{REQUIRES}\b[ \t*_:-]*", text)
        text = text[word.end() :] if word else text
    text = re.sub(r"\n\s*\n", "\n", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit("\n", 1)[0]


def words_of(text):
    return re.sub(r"\W+", " ", jsenv.plain(text)).strip()


def quotes(line, text):
    """Whether a line is in a text, whatever its signs, spaces and capitals; "..." stands for words left out."""
    parts = [words_of(part) for part in re.split(r"\.{3}|…", line)]
    whole = f" {words_of(text)} "
    return any(parts) and all(f" {part} " in whole for part in parts if part)


# --- free ---


def to_read(run):
    """The jobs of this run nobody judged yet."""
    held = ((i, run.rec.jobs.get(i) or {}) for i in run.state["ids"])
    return [i for i, job in held if job.get("status") == "found" and not job.get("prep")]


def own_link(job):
    """Whether the person asked for this very posting: they sent its link, or said to prepare it."""
    return (job.get("found") or {}).get("by") == offers.PERSON or bool(job.get("asked_for"))


def titles_to_judge(run):
    """{job id: title} of the postings a title may end: no link of the person's own, and none whose text a reader of the
    search found fitting."""
    held = {i: run.rec.jobs[i] for i in to_read(run)}
    return {i: job["title"] for i, job in held.items()
            if not own_link(job) and not (job.get("stage_answers") or {}).get("reader_fit")}  # fmt: skip


def leave_out(run, job_id, why, by, code="fit-hard"):
    """Example of the note: "fit: a hard gap: another trade: its title names nurse (the ad's own words)"."""
    jobs.end(run.rec, job_id, code, note=model.shorten(f"fit: a hard gap: {why} ({by})", model.CAPS["note"]))


def free_rules(run):
    """Drops the excluded employers' postings and the ads whose own words say no."""
    book = employers.of(run.rec)
    for job_id in to_read(run):
        job = run.rec.jobs[job_id]
        if book.excluded(job["employer"]):
            note = model.shorten(book.exclusion_note(job["employer"]), model.CAPS["note"])
            jobs.end(run.rec, job_id, "employer-excluded", note=note)
            if own_link(job):
                run.say(f"your link stays out: {job_id} {job['employer']} {job['title'][:60]}: {note}")
        elif not own_link(job):
            why = rules.drop(run.env, job["title"], ad_text(run.env, job_id))
            if why:
                leave_out(run, job_id, why, "the ad's own words")


def title_gate(run):
    """Drops the titles nearest in meaning to titles a reader left out (vectors.py)."""
    gate = vectors.judge(run.env, run.rec)
    if not gate:
        return
    titles = titles_to_judge(run)
    near = gate.titles_out(titles.values())
    for job_id, title in titles.items():
        if title in near:
            score, like = near[title]
            if gate.note(job_id, title, score, like):
                leave_out(run, job_id, f"a title like {like[:50]}", "title gate")
    gate.close()


def free_plan(run):
    """What needs no model and no text goes before anybody reads a page."""
    before = len(to_read(run))
    free_rules(run)
    title_gate(run)
    run.count("free", before, len(to_read(run)))
    return []


# --- cheap ---

CHEAP = obj(drop=[obj(id=str, kind=("place", "title", "requirement"), quote=str, why=str)])


def evidence(run, job_id):
    """What the cheap check sees of a posting: its title, place and requirement lines."""
    job, text = run.rec.jobs[job_id], ad_text(run.env, job_id)
    where = [job.get("location"), *(found[1].strip(" *_.") for found in LOCATION.finditer(text))]
    where = "; ".join(dict.fromkeys(filter(None, where))) or "not named"
    lines = f"Requirement lines:\n{requirement_lines(text)}" if text else "(nobody could read its text)"
    return f"Title: {job['title']}\nPlace: {where}\n{lines}"


def cheap_plan(run):
    free_rules(run)  # once more: the texts read since the first time say more than the titles
    scope = places.scope(run.env)
    slots = {
        "person": run.who,
        "roles": ", ".join(searches.words(run.rec)) or "the titles below",
        "places": ", ".join(scope.office) or "any",
        "regions": ", ".join(scope.remote) or "anywhere",
        "not_places": ", ".join(scope.never) or "none",
        "spoken": ", ".join(sorted(rules.languages_held(run.env))) or "not recorded: drop none for a language",
    }
    out = []
    for n, ids in enumerate(batches(list(titles_to_judge(run)), CHEAP_BATCH), 1):
        prompt = tasks.fill("cheap", **slots, postings=tasks.quoted({i: evidence(run, i) for i in ids}))
        out.append(run.task("cheap", n, " ".join(ids), CHEAP, "cheap", prompt))
    return out


def believed(run, job_id, row):
    """Whether a drop of the cheap check holds: it shows words of this posting, and names none of the person's places,
    no programming language, no plus and nothing the ad does not require."""
    if not quotes(row["quote"], evidence(run, job_id)):
        return False
    if row["kind"] == "place":
        return not places.scope(run.env).takes(row["quote"])
    if row["kind"] == "title":
        return True
    plain = jsenv.plain(row["quote"])
    return not (rules.PLUS.search(plain) or rules.NOT.search(plain) or grade.stacks_in(row["quote"]))


def about(run):
    """The postings the step's tasks are about, those still to judge."""
    left = to_read(run)
    return [job_id for task in run.asked for job_id in task.about.split() if job_id in left]


def cheap_take(run, held):
    said = [answer["drop"] for answer in held.values() if answer]
    drops = {row["id"]: row for rows in said for row in rows}
    asked, titles = about(run), []
    for job_id in asked:
        row = drops.get(job_id)
        if row and believed(run, job_id, row):
            if row["kind"] == "title":
                titles.append(run.rec.jobs[job_id]["title"])
            code = "location" if row["kind"] == "place" else "fit-hard"
            leave_out(run, job_id, row["why"] or row["quote"], f"{row['kind']} check", code)
    if vectors.gate_on(run.env):  # a title read here is an example for the title gate
        answered = [i for task in run.asked if held[task.key] for i in task.about.split()]
        kept = [run.rec.jobs[i]["title"] for i in asked if i in answered and i not in drops]
        vectors.learn_titles(run.env, titles, "drop", "sift")
        vectors.learn_titles(run.env, kept, "open", "sift")
    if asked:
        run.count("cheap", len(asked), len(about(run)))


# --- the texts nobody read yet ---


def texts_wait(run):
    """The postings that go on with no text, written for whoever reads pages. "" when there is none, or they were asked
    for before: then the texts read since are taken, and what is still missing is a posting nobody could read."""
    where = os.path.join(run.folder, "texts")
    if os.path.isdir(where):
        read_text.take(run.env, where)
        return ""
    lacking = [i for i in to_read(run) if not ad_text(run.env, i)]
    if not lacking:
        return ""
    where = where.replace(os.sep, "/")
    rows = [f"{i}\t{model.apply_url(run.rec.jobs[i])}\t{where}/{i}.txt\n" for i in lacking]
    store.write_file(os.path.join(where, "texts.tsv"), "".join(rows))
    store.write_file(os.path.join(where, "ask.md"), tasks.fill("read-postings") + "\n")
    return (
        f"{len(lacking)} posting(s) have no saved text: read those of {where}/texts.tsv (id, address, file) as "
        f"{where}/ask.md says, then screen.py next. What cannot be read goes on as unread"
    )


UNREAD_ASK = "the posting could not be read in two runs. Prepare it unread, or skip it?"
PREPARE = "Prepare it unread"


def unread_wanted(rec):
    """The jobs the person said to prepare although nobody could read them."""
    asked = [q for q in questions.all_of(rec).values() if q["text"].endswith(UNREAD_ASK)]
    return {i for q in asked if (q.get("answer") or {}).get("answer") == PREPARE for i in q["jobs"]}


def unread(run, job_id):
    """A posting nobody could read: a problem of this run; from the second run on a question."""
    job = run.rec.jobs[job_id]
    do = "read it in a browser and save its text (read_text.py take)"
    if job.get("unread"):
        label = model.shorten(f"{job['employer']} · {job['title']}", model.CAPS["question"] - len(UNREAD_ASK) - 2)
        questions.add(run.rec, "job", f"{label}: {UNREAD_ASK}", [job_id], options=f"apply:{PREPARE}|skip:Skip it")
        do = "asked on the Questions page"
    job["unread"] = model.today()
    runlog.note(run.env, "screen", f"not read in full: {job_id} {job['url']}", do, key=f"unread {job_id}")


# --- fit ---


def fit_schema(cvs):
    kinds = tuple(kind for kind in grade.KINDS if kind != "pay_below")  # that one is worked out from the pay it states
    ask = obj(quote=str, held=("yes", "near", "no"), fact=str, kind_=kinds)
    pay = obj(top=float, currency=str, per=fx.PERIODS)
    return obj(jobs=[obj(id=str, asks=[ask], hires_in=[str], pay_=pay, setup=str, cv=cvs, closed=str, cut_=bool,
                         reason=str)])  # fmt: skip


def fit_plan(run):
    """At most MAX_NEW_PER_RUN postings: the person's own links first, then the newest. The rest wait for the next
    run."""
    free_rules(run)  # once more: some texts were read since
    prepare_unread, ready = unread_wanted(run.rec), []
    for job_id in to_read(run):
        if ad_text(run.env, job_id) or job_id in prepare_unread:
            ready.append(job_id)
        else:
            unread(run, job_id)
    ready.sort(key=lambda i: run.rec.jobs[i].get("posted") or "", reverse=True)
    ready.sort(key=lambda i: not own_link(run.rec.jobs[i]))
    limit = settings.value(run.env, "MAX_NEW_PER_RUN")
    if limit != "unlimited" and len(ready) > int(limit):
        run.say(f"{len(ready) - int(limit)} posting(s) wait for the next run (MAX_NEW_PER_RUN={limit})")
        ready = ready[: int(limit)]
    cvs = {cv["variant"]: cv["use"] for cv in documents.cvs(run.env)}
    if ready and not cvs:
        raise SystemExit("no CV version has a PDF: documents.py cv, then screen.py next")
    shown = "\n".join(f"- {name}: {use}" for name, use in cvs.items())
    out = []
    for n, ids in enumerate(batches(ready, FIT_BATCH), 1):
        ads = tasks.quoted({i: ad(run, i) for i in ids})
        prompt = tasks.fill("fit", facts=run.facts("fit"), cvs=shown, ads=ads)
        out.append(run.task("fit", n, " ".join(ids), fit_schema(tuple(cvs)), "fit", prompt))
    return out


def ad(run, job_id):
    job = run.rec.jobs[job_id]
    text = ad_text(run.env, job_id) or "(nobody could read its text: judge the title and the place alone)"
    return f"Title: {job['title']}\nEmployer: {job['employer']}\nListed as: {job.get('location') or '-'}\n\n{text}"


LEVELS = {"yes": "hands_on", "near": "adjacent", "no": "absent"}


def gap(ask, text):
    """An ask that is not held, as grade.py reads it. A hard one ends the job, so it must show words of the ad: without
    them it is a must the person lacks, and they decide."""
    kind = ask.get("kind", "missing_must_have")
    if kind == "hard" and not quotes(ask["quote"], text):
        kind = "missing_must_have"
    return {"kind": kind, "what": ask["quote"][:160], "closest": ask["fact"][:160], "held": ask["held"]}


def to_prep(run, job_id, row):
    """A fit check's answer as the job keeps it (prep): the requirements, the gaps, the CV, where to apply."""
    job, text = run.rec.jobs[job_id], ad_text(run.env, job_id)
    gaps = [gap(ask, ad(run, job_id)) for ask in row["asks"] if ask["held"] != "yes"]
    table, least = places.pay_table(run.env), rules.least_pay(run.env)
    figure = places.pay_for(table, job.get("location"))
    floor = [f"{least[0]} {least[1].upper()} a year"] if least else table.values()  # for a place with no figure
    pay = grade.pay_gap(row.get("pay"), [figure] if figure else floor)
    link = model.apply_url(job)
    return {
        "action": "apply",
        "reason": row["reason"][:300],
        "read": "full" if text else "none",
        "open": "no" if quotes(row["closed"], text) else "unknown",
        "open_from": links.site(job["url"]),
        "apply_url": link,
        "platform": links.site(link),
        "platform_key": links.platform_key(links.site(link)),
        "variant": row["cv"],
        "cv_variant": row["cv"],
        "cv_pdf": next(cv["file"] for cv in documents.cvs(run.env) if cv["variant"] == row["cv"]),
        "setup": row["setup"][:160],
        "mode_key": places.mode_key(row["setup"]),
        "salary": fx.typed_of(figure) or 0,
        "letter_field": "unknown",
        "hires_in": [country for country in row["hires_in"] if places.in_place(text, [country])],
        "must_haves": [ask["quote"][:160] for ask in row["asks"]],
        "requirements": [
            {"text": ask["quote"][:160], "place": "must", "level": LEVELS[ask["held"]], "closest": ask["fact"][:160]}
            for ask in row["asks"]
        ],
        "gaps": gaps + ([pay] if pay else []),
        "graded": {"date": model.today(), "by": "fit check"},
    }


def fit_take(run, held):
    rows = {row["id"]: row for answer in held.values() if answer for row in answer["jobs"]}
    asked = about(run)
    for job_id in asked:
        if job_id not in rows:
            continue
        if rows[job_id].get("cut") and len(rows[job_id]["asks"]) < 3 and ad_text(run.env, job_id):
            os.remove(read_text.file_of(run.env, job_id))  # the next run reads its page again
            unread(run, job_id)
            continue
        prep = to_prep(run, job_id, rows[job_id])
        wanted = job_id in run.state["prepare"]
        attach(run, job_id, grade.graded(prep, run.rec.jobs[job_id]["title"], run.rules, wanted))
    fits = nothing_twice(run, [i for i in asked if run.rec.jobs[i]["status"] == "pending"])
    if asked:
        run.count("fit", len(asked), len(fits), high=sum(run.rec.jobs[i]["grade"] == "high" for i in fits))
    if about(run):
        run.say(f"{len(about(run))} posting(s) got no fit check: they stay found for the next run")


def attach(run, job_id, prep):
    """A graded fit into its job: ended with the reason, or a fit that waits to be prepared (review "due")."""
    job = run.rec.jobs[job_id]
    job.update(prep=prep, grade=prep["grade"])
    for key in ("unread", "stage_answers"):
        job.pop(key, None)
    if prep["open"] == "no":
        jobs.end(run.rec, job_id, "posting-closed", note="its text says it is closed")
    elif prep["action"] == "skip":
        code, detail = model.fit_reason(prep["reason"])
        jobs.end(run.rec, job_id, code, detail, model.shorten(f"fit: {prep['reason']}", model.CAPS["note"]))
    else:
        prep.update(review="due", lacks=grade.lacks(prep))
        jobs.change(run.rec, job_id, "pending", "fit: apply")


def nothing_twice(run, fits):
    """The new fits without those that repeat a job applied to or another one to send: these end here."""
    others = [i for i, job in run.rec.jobs.items() if job["status"] in model.TO_SEND and i not in fits]
    repeats = offers.settle(run.rec, fits, others)
    for job_id, (code, old, why) in repeats.items():
        jobs.end(run.rec, job_id, code, old, model.shorten(f"{code} of {old}: {why}", model.CAPS["note"]))
        run.say(f"same offer, left out: {job_id}: {code} of {old}: {why}")
    return [i for i in fits if i not in repeats]
