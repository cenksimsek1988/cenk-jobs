"""The second half of a screening: each fit made ready to send.

    page     is the job still open on the employer's own page, and what does its form ask
    form     the answers, from the career record alone
    letter   the cover letter where the form takes one, and drafts of its essays
    review   another reader holds all of it against the record

A fit carries review "due" from the fit check to the end of the last step; until then nothing sends it (views.queue).
What only the person can say goes into its needs, never into an answer."""

import math
import os
import re

import career
import documents
import fx
import jobs
import jsenv
import links
import model
import places
import profilelib
import questions
import settings
import sift
import store
import stories
import tasks
import web
from privacy import no_pay
from tasks import obj

# Boards that copy other employers' ads: a job they show may be closed at the employer.
COPIES = re.compile(
    r"(?i)(^|\.)(himalayas\.app|remoterocketship\.com|jobicy\.com|remotive\.com|weworkremotely\.com|remoteok\.com|"
    r"arbeitnow\.com|jobgether\.com|freelancermap\.(de|com)|linkedin\.com|indeed\.com|glassdoor\.\w+)$"
)
OF_SKILL = ("missing_must_have", "stack", "domain", "scope", "seniority")  # the gaps a letter speaks of
BROWSER_ONLY = re.compile(r"(?i)(^|\.)(linkedin\.com|dover\.com)$")  # read only in the person's own browser


def preps(run):
    """[(job id, its prep)] of the fits to make ready. A step's key in it says the step is done: questions the page,
    answers the form."""
    return [(i, run.rec.jobs[i]["prep"]) for i in run.fits()]


def setting(env, key):
    """A cenk-jobs setting of the person's profile, None when it cannot be read."""
    try:
        return profilelib.setting(profilelib.load(env), "cenk-jobs", key)
    except profilelib.ProfileError:
        return None


def slots(run, job_id):
    job = run.rec.jobs[job_id]
    return {"person": run.who, "title": job["title"], "employer": job["employer"],
            "setup": job["prep"].get("setup") or job.get("location") or "place not named"}  # fmt: skip


# --- page ---

QUESTION = obj(question=str, kind=("fact", "select", "free_text", "pledge", "consent"), options_=[str])
PAGE = obj(page=str, open=("yes", "no", "unknown"), why=str, apply_url=str, paid_plan=bool, sign_in=bool,
           letter_field=("yes", "no", "unknown"), questions=[QUESTION])  # fmt: skip
NOT_SEEN = {"open": "check in browser", "questions": [], "letter_field": "unknown"}


def page_plan(run):
    out = []
    for job_id, prep in preps(run):
        if "questions" in prep:
            continue
        url = model.apply_url(run.rec.jobs[job_id])
        if BROWSER_ONLY.search(links.site(url)):
            prep.update(NOT_SEEN)
            continue
        hint = ""
        if COPIES.search(links.site(url)):
            hint = "It is a copy on a job board: find the employer's own page first.\n"
        prompt = tasks.fill("page", **slots(run, job_id), url=url, hint=hint)
        out.append(run.task("page", len(out) + 1, job_id, PAGE, "page", prompt, tasks.WEB))
    return out


def page_take(run, held):
    for task in run.asked:
        got, job_id = held[task.key], task.about
        prep = run.rec.jobs[job_id]["prep"]
        if not got:
            prep.update(NOT_SEEN)
            continue
        site, link = links.site(got["page"]), got["apply_url"].strip()
        own_page = bool(site) and not COPIES.search(site)
        if got["open"] == "no" and own_page:
            jobs.end(run.rec, job_id, "posting-closed", note=model.shorten(f"closed on {site}: {got['why']}", 120))
            continue
        if got["paid_plan"]:
            jobs.end(run.rec, job_id, "paid-plan", note=f"applies only through {site} (a paid plan)")
            continue
        if web.web_link(link):
            prep.update(apply_url=link, platform=links.site(link), platform_key=links.platform_key(links.site(link)))
        prep.update(open="yes" if got["open"] == "yes" and own_page else "check in browser", open_from=site,
                    questions=got["questions"], letter_field=got["letter_field"], sign_in=got["sign_in"])  # fmt: skip


# --- form ---

PAY = ("expected", "current")
FORM = obj(answers=[obj(question=str, answer=str, key_=str, years_of_=str, pay_=PAY, currency_=str, per_=fx.PERIODS)])
GUARDED = re.compile(  # what only the person gives, whatever the form offers to choose from
    r"(?i)birth|\bage\b|home address|street|postal address|passport|identity (?:card|number)|social security|"
    r"tax (?:id|code)|national id|references?\b|criminal|convict|relatives?\b|disab|medical|pregnan|"
    r"\byour health|\bhealth (?:condition|issue|problem|status)"
)
FROM_PROFILE = "from the profile"


def alike(text):
    return " ".join(text.lower().split())


def asked_of(prep, *kinds):
    return [q for q in prep["questions"] if q["kind"] in kinds]


TRANSCRIPT = re.compile(r"(?i)(?=.*\b(?:interview|call|meeting)s?\b).*\b(?:transcri\w+|note[- ]?tak\w+)")


def permissions(env, prep):
    """An optional permission is never given here, but for an interview's transcript when the person says so."""
    given = TRANSCRIPT if settings.value(env, "INTERVIEW_TRANSCRIPT") == "on" else re.compile(r"(?!)")
    asked = [q["question"] for q in asked_of(prep, "consent")]
    return [{"question": q, "answer": "Yes" if given.search(q) else "No"} for q in asked]


def form_plan(run):
    out = []
    for job_id, prep in preps(run):
        if "answers" in prep:
            continue
        prep["needs"] = [f"pledge: {q['question']}" for q in asked_of(prep, "pledge")]
        prep["needs"] += [f"essay: {q['question']}" for q in asked_of(prep, "free_text")]
        if prep.get("sign_in"):
            prep["needs"].append(f"an account at {links.site(prep['apply_url'])} first")
        asked = asked_of(prep, "fact", "select")
        if not asked:
            prep["answers"] = permissions(run.env, prep)
            continue
        rows = "\n".join("\n    * ".join([f"- {q['question']}", *q.get("options", [])]) for q in asked)
        shown = tasks.quoted({job_id: rows})
        prompt = tasks.fill("form", **slots(run, job_id), facts=run.facts("form"), questions=shown)
        out.append(run.task("form", len(out) + 1, job_id, FORM, "form", prompt))
    return out


def fine(answer, question):
    """Whether an answer may be kept: not empty, one of the question's options, and no value only the person gives."""
    if GUARDED.search(question["question"]):
        return alike(answer) == FROM_PROFILE
    options = question.get("options")
    return bool(answer) and (not options or alike(answer) in map(alike, options))


def form_take(run, held):
    given = career.answers_given(career.record(run.env))
    for task in run.asked:
        job_id, got = task.about, held[task.key]
        prep = run.rec.jobs[job_id]["prep"]
        if not got:
            continue  # it stays due: the next run asks again
        rows = {alike(row["question"]): row for row in got["answers"]}
        prep["answers"] = []
        for question in asked_of(prep, "fact", "select"):
            row = rows.get(alike(question["question"]), {"answer": ""})
            figure = typed_pay(run, job_id, row) if row.get("pay") and not question.get("options") else ""
            answer = figure or row["answer"].strip()
            if not figure and not fine(answer, question):
                prep["needs"].append(question["question"])
                if row.get("years_of", "").strip():
                    ask_years(run, job_id, row["years_of"].strip(), given)
                continue
            kept = {"question": question["question"], "answer": answer}
            if figure:
                kept["pay"] = row["pay"]
            elif row.get("key") and str(given.get(row["key"])) == answer:
                kept["key"] = row["key"]
            prep["answers"].append(kept)
        prep["answers"] += permissions(run.env, prep)


def ask_years(run, job_id, skill, given):
    """The years of a skill the record does not hold, as a question on the page: its answer serves every later form."""
    word = jsenv.plain(skill).replace("++", "pp").replace("#", "sharp")
    key = "years_" + re.sub(r"[^a-z0-9]+", "_", word).strip("_")
    if key not in given and len(skill) <= 40:
        questions.add(run.rec, "fact", f"Years of {skill}?", [job_id], key=key)


IN_A_YEAR = {"year": 1, "month": 12, "day": 12 * 21, "hour": 12 * 21 * 8}


def typed_pay(run, job_id, row):
    """The figure for a form's pay question, in its currency and period, rounded as forms get it (fx.py); "" when the
    records hold none, and the question stays the person's."""
    past = row["pay"] == "current" and setting(run.env, "current_salary") == "last_salary"
    figure, month = last_salary(run) if past else (pay_rule(run, job_id), "")
    if not figure:
        return ""
    amount, currency, per = figure
    asked, wanted = row.get("per") or per, (row.get("currency") or currency).upper()
    amount *= IN_A_YEAR[per] / IN_A_YEAR[asked]
    if wanted != currency:
        try:
            rates, _ = fx.rates("", month)
            amount *= rates[wanted] / rates[currency]
        except (SystemExit, KeyError):  # no rate to be had
            return ""
    amount = round(amount, 2)
    figure = str(math.ceil(amount / 100) * 100 if past else fx.typed(amount, wanted, asked))
    return figure if row.get("currency") or row.get("per") else f"{figure} {wanted} a {asked}"  # the form named neither


def pay_rule(run, job_id):
    return fx.figure(places.pay_for(places.pay_table(run.env), run.rec.jobs[job_id].get("location")))


def last_salary(run):
    """((amount, currency, period), the month whose rate counts) of the job that ended; (None, "") when the record has
    none. The record's value: {"amount": 4300, "currency": "EUR", "per": "month", "until": "2026-10"}."""
    last = run.preference("pay", "last_salary") or {}
    if not last.get("amount") or last.get("per") not in IN_A_YEAR:
        return None, ""
    return (last["amount"], last["currency"], last["per"]), str(last.get("until") or "")[:7]


# --- letter ---


def wants_letter(run, prep):
    """Whether a job gets a letter: a form with a field for one; with LETTERS=always also a form nobody could read, but
    never a LinkedIn Easy Apply."""
    wish = settings.value(run.env, "LETTERS")
    if wish == "always" and prep["letter_field"] == "unknown" and not prep["questions"]:
        return "linkedin" not in prep["platform"]
    return wish != "never" and prep["letter_field"] == "yes"


def essays(prep):
    return [need.removeprefix("essay: ") for need in prep["needs"] if need.startswith("essay: ")]


LETTER = obj(letter=str, drafts=[obj(question=str, answer=str)])


def record_for(run, part, job_id):
    """The part of the career record, what was learned of the skills of its gaps, and the story cards that match this
    ad."""
    gaps = [g for g in run.rec.jobs[job_id]["prep"].get("gaps") or [] if g["kind"] in OF_SKILL]
    asked = [f"{gap.get('what')} {gap.get('closest')}" for gap in gaps]
    more = "\n".join(f"- {stories.clean(run.env, fact)}" for fact in career.about(run.env, asked))
    told = stories.for_ad(run.env, sift.ad(run, job_id))
    return "\n\n".join(
        [run.facts(part), *([f"MORE OF THE RECORD\n{more}"] if more else []), *(f"STORY CARD {c}" for c in told)]
    )


def letter_plan(run):
    out, drafting = [], setting(run.env, "draft_answers") is True
    for job_id, prep in preps(run):
        if "answers" not in prep:
            continue
        letter = wants_letter(run, prep) and not letter_of(run, job_id)
        asked = essays(prep) if drafting else []
        if not letter and not asked:
            continue
        gaps = [f"{gap['what']} (closest: {gap['closest']})" for gap in prep["gaps"] if gap["kind"] != "pay_below"]
        prompt = tasks.fill(
            "letter", **slots(run, job_id), facts=record_for(run, "review" if asked else "letter", job_id),
            wanted="write it" if letter else 'none is wanted: answer ""',
            essays=tasks.quoted({job_id: "\n".join(asked)}) if asked else "none",
            gaps=no_pay("; ".join(gaps)) or "nothing", ad=tasks.quoted({job_id: sift.ad(run, job_id)}),
        )  # fmt: skip
        out.append(run.task("letter", len(out) + 1, job_id, LETTER, "letter", prompt))
    return out


def letter_take(run, held):
    ask_first = "free_text" in settings.words(run.env, "ASK_FIRST")
    for task in run.asked:
        got, prep = held[task.key], run.rec.jobs[task.about]["prep"]
        if not got:
            continue
        if got["letter"].strip():
            save_letter(run, task.about, got["letter"])
        for draft in got["drafts"]:
            question = next((q for q in essays(prep) if alike(q) == alike(draft["question"])), "")
            if question and draft["answer"].strip():  # the person reads a draft first, unless they said not to ask
                answer = ("draft: " if ask_first else "") + draft["answer"].strip()
                prep["answers"].append({"question": question, "answer": answer})
                prep["needs"].remove(f"essay: {question}")


def letter_file(run, job_id):
    return run.env.path("LETTER_BODIES_DIR", f"{job_id}.txt")


def save_letter(run, job_id, letter):
    store.write_file(letter_file(run, job_id), letter.strip() + "\n")
    run.rec.jobs[job_id]["prep"]["letter_txt"] = letter_file(run, job_id).replace(os.sep, "/")


def letter_of(run, job_id):
    """The text of a job's letter, "" when it has none."""
    file = letter_file(run, job_id)
    if not run.rec.jobs[job_id]["prep"].get("letter_txt") or not os.path.isfile(file):
        return ""
    with open(file, encoding="utf-8") as f:
        return f.read()


# --- review ---

REVIEW = obj(answers=[obj(question=str, answer=str)], letter=str, fixes=[str], open=[str])


def review_plan(run):
    out = []
    for job_id, prep in preps(run):
        if "answers" not in prep:
            continue
        letter = letter_of(run, job_id)
        if wants_letter(run, prep) and not letter:
            run.say(f"{job_id}: its letter was not written: it waits for the next run")
            continue
        written = letter or any(a["answer"].startswith("draft: ") for a in prep["answers"])
        shown = [(a["question"], "[private]" if a.get("pay") else no_pay(a["answer"])) for a in prep["answers"]]
        prompt = tasks.fill(
            "review", **slots(run, job_id), cv=prep["variant"], facts=record_for(run, "review", job_id),
            letter=letter or "none",
            answers="\n".join(f"- {question}\n  {answer}" for question, answer in shown) or "none",
            ad=tasks.quoted({job_id: sift.ad(run, job_id)}),
            needs="; ".join(prep["needs"]) or "nothing",
        )  # fmt: skip
        out.append(run.task("review", len(out) + 1, job_id, REVIEW, "review" if written else "review-plain", prompt))
    return out


def review_take(run, held):
    for task in run.asked:
        got, job_id = held[task.key], task.about
        prep = run.rec.jobs[job_id]["prep"]
        if not got:
            continue  # it stays due
        correct(prep, got["answers"])
        if len(got["letter"].split()) >= 100:  # fewer words are a remark on it, no letter
            save_letter(run, job_id, got["letter"])
        if got["fixes"]:
            run.say(f"{job_id}: corrected: {'; '.join(got['fixes'])[:300]}")
        prep["needs"] += [f"review: {point[:200]}" for point in got["open"]]
        if letter_of(run, job_id):
            print_letter(run, job_id)
        prep.update(review="done", reviewed=model.today())


def correct(prep, rows):
    """The review's corrections of the answers. A permission stays as it is, and so does a pay figure, which the review
    was not shown."""
    asked, better = {alike(q["question"]): q for q in prep["questions"]}, {alike(r["question"]): r for r in rows}
    for answer in prep["answers"]:
        words = alike(answer["question"])
        question, new = asked.get(words, answer), better.get(words, {"answer": ""})["answer"].strip()
        if answer.get("pay") or question.get("kind") == "consent" or "[private]" in new or not fine(new, question):
            continue
        if answer["answer"].startswith("draft: "):
            new = "draft: " + new.removeprefix("draft: ")
        answer["answer"] = new
        answer.pop("key", None)


def print_letter(run, job_id):
    """The letter's PDF. What is wrong with it is the person's to look at: the application waits for them."""
    job = run.rec.jobs[job_id]
    prep, body = job["prep"], letter_file(run, job_id)
    if "[private]" in no_pay(letter_of(run, job_id)):
        prep["needs"].append("the letter seems to name a pay figure: read it before it goes")
    try:
        pdf = documents.letter(run.env, job["employer"], job["title"], body, prep["variant"], job_id)
        prep["letter_pdf"] = pdf.replace(os.sep, "/")
    except SystemExit as fault:
        prep["needs"].append(f"the letter has no PDF yet ({fault}): documents.py letter makes it")
