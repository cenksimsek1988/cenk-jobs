"""The first half of a screening: which new postings fit. Three filters, the cheapest first, and one full check.

    free    the ad's own plain words (rules.py) and titles by their meaning (vectors.py): no model
    cheap   one call for 15 postings, on title, place and requirement lines: drops only a clear no
    fit     the whole ad against the person's card: every gap named, graded in code (grade.py)

A doubt, a failed task or an answer that shows no words of the ad keeps the posting. A link the person sent themselves
goes straight to the fit check."""

import json
import os
import re

import choices
import employers
import grade
import jobs
import jsenv
import links
import model
import paylib
import places
import questions
import rules
import runlog
import store
import tasks
import vectors
from tasks import obj

CHEAP_BATCH, FIT_BATCH, FIT_SIZE = 15, 4, 30_000  # postings a task; characters of ads in one fit task
MIN_TEXT = 300  # a shorter text is a page's menu, no ad
PERSON = "person"  # found by the person


# --- the ad's text ---

SAVED_HEAD = re.compile(r"\A# Job description:[^\n]*\n\s*(?:- \*\*[^\n]*\n)*")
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
    """A posting's saved text (apply/postings/<id>.md) without its head, "" when nobody read it in full."""
    file = os.path.join(store.folder(env), "postings", f"{job_id}.md")
    if not os.path.isfile(file):
        return ""
    with open(file, encoding="utf-8-sig", errors="replace") as f:
        text = SAVED_HEAD.sub("", f.read()).strip()
    return text if len(text) >= MIN_TEXT else ""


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
    parts = [words_of(p) for p in re.split(r"\.{3}|…|\[\.\.\.\]", str(line)) if words_of(p)]
    whole = f" {words_of(text)} "
    return bool(parts) and all(f" {p} " in whole for p in parts)


# --- free ---


def to_read(run):
    """The jobs of this run nobody judged yet."""
    held = ((i, run.rec.jobs.get(i) or {}) for i in run.state["ids"])
    return [i for i, job in held if job.get("status") == "found" and not job.get("prep")]


def own_link(job):
    return (job.get("found") or {}).get("by") == PERSON


def out(run, job_id, code, why, by):
    """A posting left out, skipped with its reason."""
    note = model.shorten(f"fit: a hard gap: {why} ({by})", model.CAPS["note"])
    jobs.end(run.rec, job_id, code, note=note)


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
        elif not own_link(job) and (why := rules.drop(run.env, job["title"], ad_text(run.env, job_id))):
            out(run, job_id, "fit-hard", why[1], "the ad's own words")


def title_gate(run):
    """Drops the titles nearest in meaning to titles a reader left out (vectors.py)."""
    gate = vectors.judge(run.env, run.rec)
    if not gate:
        return
    held = {i: run.rec.jobs[i] for i in to_read(run) if not run.found(i).get("reader_fit")}
    titles = {i: job["title"] for i, job in held.items() if not own_link(job)}
    left_out = gate.titles_out(titles.values())
    for job_id, title in titles.items():
        if title in left_out and gate.note(job_id, "title", title, *left_out[title]):
            out(run, job_id, "fit-hard", f"a title like {left_out[title][1][:50]}", "title gate")
    gate.close()


# --- cheap ---

CHEAP = obj(drop=[obj(id=str, kind=("place", "title", "requirement"), quote=str, why=str)])


def evidence(run, job_id):
    """What the cheap check sees of a posting: its title, place and requirement lines."""
    job, text = run.rec.jobs[job_id], ad_text(run.env, job_id)
    where = [job.get("location") or "", *(m[1].strip(" *_.") for m in LOCATION.finditer(text))]
    where = "; ".join(dict.fromkeys(w for w in where if w)) or "not named"
    mark = " [place?]" if run.found(job_id).get("place") == "unclear" else ""
    lines = f"Requirement lines:\n{requirement_lines(text)}" if text else "(no text yet)"
    return f"Title: {job['title']}\nPlace{mark}: {where}\n{lines}"


def cheap_plan(run):
    """Every posting, with its requirement lines where its text is there."""
    before = len(to_read(run))
    free_rules(run)
    title_gate(run)
    run.count("free", before, len(to_read(run)))
    run.state["no_text"] = [i for i in to_read(run) if not ad_text(run.env, i)]
    return cheap_tasks(run, "cheap", to_read(run))


def again_plan(run):
    """The postings whose text was saved since: the free rules and the cheap check on their requirement lines."""
    free_rules(run)
    return cheap_tasks(run, "again", [i for i in to_read(run) if i in run.state["no_text"] and ad_text(run.env, i)])


def cheap_tasks(run, name, ids):
    ids = [i for i in ids if not own_link(run.rec.jobs[i]) and not run.rec.jobs[i].get("stage_answers")]
    wanted, banned = places.scope_in(places.search_scope(run.env)), grade.scope(run.env)[1]
    terms = places.terms(run.env.get("ROLE_TERMS"))
    for row in run.rec["searches"].get("searches") or []:
        terms += places.terms(row.get("query"))
    slots = {
        "person": run.who,
        "roles": ", ".join(dict.fromkeys(terms)) or "the titles below",
        "places": ", ".join(wanted["any_mode_places"] or places.terms(run.env.get("PLACES"))) or "any",
        "regions": ", ".join(wanted["remote_regions"] or places.terms(run.env.get("REMOTE_REGIONS"))) or "anywhere",
        "not_places": ", ".join(banned) or "none",
        "spoken": ", ".join(sorted(rules.languages_held(run.env))) or "not recorded: drop none for a language",
        "work": ", ".join(sorted(run.rules.work)) or "not recorded",
    }
    batches = [ids[n : n + CHEAP_BATCH] for n in range(0, len(ids), CHEAP_BATCH)]
    return [
        run.task(name, n, " ".join(batch), CHEAP, "cheap",
                 tasks.fill("cheap", **slots, postings=tasks.quoted([(i, evidence(run, i)) for i in batch])))
        for n, batch in enumerate(batches, 1)
    ]  # fmt: skip


def believed(run, job_id, row):
    """Whether a drop of the cheap check holds: it shows words of this posting, it was asked, and it is no programming
    language, no plus and nothing the ad does not require."""
    found, quote = run.found(job_id), row["quote"]
    if not quotes(quote, evidence(run, job_id)):
        return False
    if row["kind"] == "place":
        return found.get("place") == "unclear"
    if row["kind"] == "title":
        return not found.get("reader_fit")
    plain = jsenv.plain(quote)
    return not (rules.PLUS.search(plain) or rules.NOT.search(plain) or grade.stacks_in(quote))


def cheap_take(run, held):
    asked, dropped, titles = set(), {}, []
    for task in run.asked:
        ids = [i for i in task.about.split() if i in to_read(run)]
        rows = [r for r in (held[task.key] or {}).get("drop", []) if r["id"] in ids]
        dropped.update({r["id"]: r for r in rows if sum(x["id"] == r["id"] for x in rows) == 1})  # twice: a doubt
        asked |= set(ids) if held[task.key] else set()
    for job_id, row in dropped.items():
        if believed(run, job_id, row):
            job = run.rec.jobs[job_id]
            titles += [job["title"]] if row["kind"] == "title" else []
            why = f"{row['why'] or row['quote']}"
            out(run, job_id, "location" if row["kind"] == "place" else "fit-hard", why, f"{row['kind']} check")
    if vectors.gate_on(run.env):  # a title read here is an example for the title gate
        vectors.learn_titles(run.env, titles, "drop", "sift")
        vectors.learn_titles(run.env, [run.rec.job(i)["title"] for i in asked if i not in dropped], "open", "sift")
    if run.asked:
        run.count(run.asked[0].key.split("-")[0], sum(len(t.about.split()) for t in run.asked), len(to_read(run)))


# --- the texts nobody read yet ---


def texts_wait(run):
    """The postings that go on with no text, written for whoever reads pages; "" when there is none, or they were asked
    for already: what is still missing then is a posting nobody could read."""
    lacking = [i for i in to_read(run) if not ad_text(run.env, i)]
    if not lacking or run.state.get("texts_asked"):
        return ""
    run.state["texts_asked"] = True
    folder = os.path.dirname(run.folder)
    where = os.path.join(folder, "texts")
    rows = [f"{i}\t{model.apply_url(run.rec.jobs[i])}\t{os.path.join(where, i + '.txt')}" for i in lacking]
    store.write_file(os.path.join(folder, "texts.tsv"), "".join(row.replace(os.sep, "/") + "\n" for row in rows))
    return (
        f"{len(lacking)} posting(s) have no saved text: read those of {folder}/texts.tsv (id, address, file) and save "
        "each (fetch_jd.py), then screen.py next. What cannot be read goes on as unread"
    )


UNREAD_ASK = "the posting could not be read in two runs. Prepare it unread, or skip it?"
PREPARE = "Prepare it unread"


def unread_asked(rec, prepare=False):
    """The jobs the person was asked about because nobody could read them; prepare: those to prepare all the same."""
    asked = [q for q in questions.all_of(rec).values() if str(q.get("text") or "").endswith(UNREAD_ASK)]
    said = [q for q in asked if not prepare or (q.get("answer") or {}).get("answer") in ("apply", PREPARE)]
    return {job_id for q in said for job_id in q.get("jobs") or []}


def unread(run, job_id):
    """A posting nobody could read: a problem of this run, and after a second run in a row a question."""
    job, now = run.rec.jobs[job_id], run.state["started"]
    asked = job_id in unread_asked(run.rec)
    if job.get("unread") not in (None, now) and not asked:
        label = model.shorten(f"{job['employer']} · {job['title']}", model.CAPS["question"] - len(UNREAD_ASK) - 2)
        questions.add(run.rec, "job", f"{label}: {UNREAD_ASK}", [job_id], options=f"apply:{PREPARE}|skip:Skip it")
        asked = True
    job["unread"] = now
    do = "asked on the Questions page" if asked else f"read it in a browser and save its text (fetch_jd.py {job_id})"
    runlog.note(run.env, "screen", f"not read in full: {job_id} {job['url']}", do, key=f"unread {job_id}")


# --- fit ---


def versions(env):
    """{CV version: (its PDF, the work it is for)} of those with a PDF."""
    names, out, folder = jobs.cv_names(env), {}, os.path.join(env.home, "CVs")
    pdfs = sorted(f for f in os.listdir(folder) if f.endswith(".pdf")) if os.path.isdir(folder) else []
    for file in sorted(os.listdir(os.path.join(folder, "versions"))) if names else []:
        name = file[:-5].split(" ", 1)[-1]
        pdf = next((p for p in pdfs if jobs.cv_name(p, [name]) == name), "")
        if name in names and pdf:
            with open(os.path.join(folder, "versions", file), encoding="utf-8-sig") as f:
                data = json.load(f)
            out[name] = (f"CVs/{pdf}", data.get("use") or data.get("title") or "")
    return out


def fit_schema(names):
    ask = obj(quote=str, kind=grade.KINDS, held=("yes", "near", "no"), fact=str)
    pay = obj(top=float, currency=str, per=paylib.PERIODS)
    job = obj(id=str, asks=[ask], hires_in=[str], pay_=pay, setup=str, cv=names, closed=str, reason=str)
    return obj(jobs=[job])


def fit_plan(run):
    """At most MAX_NEW_PER_RUN postings: the person's own links first, then the newest. The rest wait for the next run
    and skip the cheap check there."""
    unread_ok, limit = unread_asked(run.rec, prepare=True), choices.value(run.env, "MAX_NEW_PER_RUN")[0]
    ready = []
    for job_id in to_read(run):
        if ad_text(run.env, job_id) or job_id in unread_ok:
            ready.append(job_id)
        else:
            unread(run, job_id)
    ready.sort(key=lambda i: run.rec.jobs[i].get("posted") or "", reverse=True)
    ready.sort(key=lambda i: not own_link(run.rec.jobs[i]))
    ready, rest = (ready, []) if limit == "unlimited" else (ready[: int(limit)], ready[int(limit) :])
    for job_id in rest:
        run.rec.jobs[job_id]["stage_answers"] = {"date": model.today()}
    if rest:
        run.say(f"{len(rest)} posting(s) wait for the next run (MAX_NEW_PER_RUN={limit})")
    cvs = versions(run.env)
    if ready and not cvs:
        raise SystemExit("no CV version has a PDF: build one with build_cv.py, then screen.py next")
    batches, size = [], FIT_SIZE + 1
    for job_id in ready:
        length = len(ad_text(run.env, job_id))
        if size + length > FIT_SIZE or len(batches[-1]) == FIT_BATCH:
            batches.append([])
            size = 0
        batches[-1].append(job_id)
        size += length
    shown = "\n".join(f"- {name}: {use}" for name, (_, use) in cvs.items())
    return [
        run.task("fit", n, " ".join(ids), fit_schema(tuple(cvs)), "fit",
                 tasks.fill("fit", facts=run.facts("fit"), cvs=shown, ads=tasks.quoted([(i, ad(run, i)) for i in ids])))
        for n, ids in enumerate(batches, 1)
    ]  # fmt: skip


def ad(run, job_id):
    job = run.rec.jobs[job_id]
    text = ad_text(run.env, job_id) or "(nobody could read its text: judge the title and the place alone)"
    return f"Title: {job['title']}\nEmployer: {job['employer']}\nListed as: {job.get('location') or '-'}\n\n{text}"


def fit_check(run, task, value, last):
    """Each ad answered once, and each gap with words of its own ad; the last time a gap without them is let go."""
    ids = [row["id"] for row in value["jobs"]]
    if sorted(ids) != sorted(task.about.split()):
        return f"it must answer {task.about} once each, it answers {' '.join(ids)[:200]}"
    for row in value["jobs"] if not last else []:
        for ask in row["asks"]:
            if ask["held"] != "yes" and not quotes(ask["quote"], ad(run, row["id"])):
                return f"{row['id']}: these words are not in its ad: {ask['quote'][:100]!r}. Copy each quote exactly"
    return ""


HELD = {"yes": "hands_on", "near": "adjacent", "no": "absent"}


def to_prep(run, job_id, row):
    """A fit check's answer as the job keeps it (prep): the requirements, the gaps the code grades, the CV, the pay."""
    job, text = run.rec.jobs[job_id], ad_text(run.env, job_id)
    asks = [a for a in row["asks"] if a["held"] == "yes" or quotes(a["quote"], ad(run, job_id))]
    gaps = [{"kind": a["kind"], "what": a["quote"][:160], "closest": a["fact"][:160], "held": a["held"]}
            for a in asks if a["held"] != "yes"]  # fmt: skip
    figure, least = places.pay_for(places.pay_table(run.env), job.get("location")), rules.least_pay(run.env)
    pay = grade.pay_gap(row.get("pay"), figure or (f"{least[0]} {least[1].upper()} a year" if least else ""))
    link = model.apply_url(job)
    return {
        "action": "apply",
        "reason": row["reason"][:300],
        "read": "full" if text else "none",
        "open": "no" if row["closed"] and quotes(row["closed"], text) else "unknown",
        "open_from": links.site(job["url"]),
        "apply_url": link,
        "platform": links.site(link),
        "platform_key": links.platform_key(links.site(link)),
        "variant": row["cv"],
        "cv_variant": row["cv"],
        "cv_pdf": versions(run.env)[row["cv"]][0],
        "setup": row["setup"][:160],
        "mode_key": places.mode_key(row["setup"]),
        "salary": paylib.typed_of(figure) or 0 if figure else 0,
        "letter_field": "unknown",
        "hires_in": [c for c in row["hires_in"] if places.in_place(text, [c])],
        "must_haves": [a["quote"][:160] for a in asks],
        "requirements": [
            {"text": a["quote"][:160], "place": "must", "level": HELD[a["held"]], "closest": a["fact"][:160]}
            for a in asks
        ],
        "gaps": gaps + ([pay] if pay else []),
        "graded": {"date": model.today(), "by": "fit check"},
    }


def fit_take(run, held):
    rows = {row["id"]: row for answer in held.values() for row in (answer or {}).get("jobs", [])}
    taken, asked = [], sum(len(task.about.split()) for task in run.asked)
    unread_ok = unread_asked(run.rec, prepare=True)
    for job_id in [i for i in to_read(run) if i in rows]:
        prep = to_prep(run, job_id, rows[job_id])
        prep = grade.graded({**prep, "title": run.rec.jobs[job_id]["title"]}, run.rules)
        if prep["grade"] == "unread" and job_id in unread_ok:  # their own word: prepare it unread
            prep.update(action="apply", reason="prepared unread, as you said")
        attach(run, job_id, prep)
        taken.append(job_id)
    fits = [i for i in taken if (run.rec.jobs.get(i) or {}).get("status") == "pending"]
    high = sum(run.rec.jobs[i]["grade"] == "high" for i in fits)
    if run.asked:
        run.count("fit", asked, len(fits), high=high)
    if asked > len(taken):
        run.say(f"{asked - len(taken)} posting(s) got no fit check: they stay found for the next run")


def attach(run, job_id, prep):
    """A graded fit into its job: ended with the reason, or a fit that waits to be prepared (review "due")."""
    job = run.rec.jobs[job_id]
    prep = {k: v for k, v in prep.items() if k != "title"}
    prep["lacks"] = grade.lacks(prep)
    job.update(prep=prep, grade=prep["grade"])
    for key in ("unread", "unreviewed", "stage_answers"):
        job.pop(key, None)
    if prep["open"] == "no":
        jobs.end(run.rec, job_id, "posting-closed", note="its text says it is closed")
    elif prep["action"] == "skip":
        code, detail = model.fit_reason(prep["reason"])
        jobs.end(run.rec, job_id, code, detail, model.shorten(f"fit: {prep['reason']}", model.CAPS["note"]))
    else:
        if choices.value(run.env, "APPLY")[0] == "auto":
            prep["review"] = "due"
        jobs.change(run.rec, job_id, "pending", "fit: apply")
