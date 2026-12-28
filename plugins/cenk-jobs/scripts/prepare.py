"""The second half of a screening: each fit made ready to send.

    page     is the job still open on the employer's own page, and what does its form ask
    form     the answers, from the career record alone
    letter   the cover letter where the form takes one, and drafts of its essays
    review   another reader holds all of it against the record

A fit carries review "due" from the fit check to the end of the last step; until then nothing sends it (views.queue).
One that lacks something the ad plainly asks stops after the fit check: it is listed, and prepared only on the person's
word (screen.py start --prepare <id>). What only the person can say goes into its needs, never into an answer."""

import datetime
import os
import re
import subprocess
import sys

import careerlib
import choices
import employers
import jobs
import jsenv
import links
import model
import paylib
import places
import profilelib
import questions
import sift
import store
import tasks
import web
from privacy import no_pay
from tasks import obj

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
# Boards that copy other employers' ads: a job they show may be closed at the employer.
COPIES = re.compile(
    r"(?i)(^|\.)(himalayas\.app|remoterocketship\.com|jobicy\.com|remotive\.com|weworkremotely\.com|remoteok\.com|"
    r"arbeitnow\.com|jobgether\.com|freelancermap\.(de|com)|linkedin\.com|indeed\.com|glassdoor\.\w+)$"
)
BROWSER_ONLY = re.compile(r"(?i)(^|\.)(linkedin\.com|dover\.com)$")  # read only in the person's own browser


def unready(run):
    """The fits still to be made ready, this run's and those an earlier run left half done."""
    out = []
    for job_id, job in run.rec.jobs.items():
        prep = job.get("prep") or {}
        due = job["status"] == "pending" and prep.get("review") == "due" and prep.get("action") == "apply"
        if due and "lacks" in prep and (not prep["lacks"] or job_id in run.state["prepare"]):
            out.append(job_id)
    return out


def fits(run):
    book = employers.of(run.rec)
    return [i for i in unready(run) if not book.excluded(run.rec.jobs[i]["employer"])]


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

QUESTION = obj(question=str, kind=("fact", "select", "free_text", "pledge", "consent"), required_=bool, options_=[str])
PAGE = obj(page=str, open=("yes", "no", "unknown"), why=str, apply_url=str, paid_plan=bool, sign_in=bool,
           letter_field=("yes", "no", "unknown"), questions=[QUESTION])  # fmt: skip


def page_plan(run):
    out = []
    for job_id in [i for i in fits(run) if "questions" not in run.rec.jobs[i]["prep"]]:
        job = run.rec.jobs[job_id]
        prep, url = job["prep"], model.apply_url(job)
        if BROWSER_ONLY.search(links.site(url)):
            prep.update(open="check in browser", questions=[], letter_field="unknown")
            continue
        copied = COPIES.search(links.site(url))
        hint = "It is a copy on a job board: find the employer's own page first.\n" if copied else ""
        prompt = tasks.fill("page", **slots(run, job_id), url=url, hint=hint)
        out.append(run.task("page", len(out) + 1, job_id, PAGE, "page", prompt, tasks.WEB))
    return out


def page_take(run, held):
    for task in run.asked:
        got, job_id = held[task.key], task.about
        job = run.rec.jobs[job_id]
        prep = job["prep"]
        if not got:
            prep.update(open="check in browser", questions=[], letter_field="unknown")
            continue
        site, link = links.site(got["page"]), got["apply_url"].strip()
        copy = bool(COPIES.search(site)) or not site
        if got["open"] == "no" and not copy:
            jobs.end(run.rec, job_id, "posting-closed", note=model.shorten(f"closed on {site}: {got['why']}", 120))
            continue
        if got["paid_plan"]:
            jobs.end(run.rec, job_id, "paid-plan", note=f"applies only through {site} (a paid plan)")
            continue
        if web.web_link(link):
            prep.update(apply_url=link, platform=links.site(link), platform_key=links.platform_key(links.site(link)))
        prep.update(open="yes" if got["open"] == "yes" and not copy else "check in browser", open_from=site,
                    questions=got["questions"], letter_field=got["letter_field"], sign_in=got["sign_in"])  # fmt: skip


# --- form ---

FORM = obj(needs=[str], answers=[obj(question=str, answer=str, key_=str, pay_=("expected", "current"), currency_=str,
                                     per_=paylib.PERIODS)])  # fmt: skip
GUARDED = re.compile(
    r"(?i)birth|\bage\b|home address|street|postal address|passport|identity (?:card|number)|social security|"
    r"tax (?:id|code)|national id|references?\b|criminal|convict|relatives?\b|health|disab|medical|pregnan"
)
FROM_PROFILE = "from the profile"


def alike(text):
    return " ".join(str(text or "").lower().split())


def answer_fault(asked, rows):
    """Why answers cannot be kept: to a question nobody asked, none of its options, or a value only the person gives."""
    by_words = {alike(q["question"]): q for q in asked}
    for row in rows:
        question = by_words.get(alike(row["question"]))
        said = row["answer"].strip()
        if not question:
            return f"no such question in the form: {row['question'][:80]!r}"
        if question.get("options") and said and alike(said) not in map(alike, question["options"]):
            return f"{said[:60]!r} is none of the options of {row['question'][:80]!r}"
        if GUARDED.search(row["question"]) and said and alike(said) != FROM_PROFILE and not question.get("options"):
            return f"{row['question'][:80]!r}: only {FROM_PROFILE!r}, or a need"
    return ""


def form_plan(run):
    out = []
    for job_id in [i for i in fits(run) if "answers" not in run.rec.jobs[i]["prep"]]:
        prep = run.rec.jobs[job_id]["prep"]
        asked = prep.get("questions") or []
        words = {"pledge": "pledge", "free_text": "essay"}  # what only the person can say
        prep["needs"] = [f"{words[q['kind']]}: {q['question']}" for q in asked if q["kind"] in words]
        prep["needs"] += [f"an account at {links.site(prep['apply_url'])} first"] if prep.get("sign_in") else []
        permissions = [{"question": q["question"], "answer": "No"} for q in asked if q["kind"] == "consent"]
        plain = asked_facts(prep)
        if not plain:
            prep["answers"] = permissions
            prep["notes"] = "" if asked else "its form was not read: it is answered while it is filled in"
            continue
        rows = "\n".join(f"- {q['question']}" + "".join(f"\n    * {o}" for o in q.get("options") or []) for q in plain)
        shown = tasks.quoted([(job_id, rows)])
        prompt = tasks.fill("form", **slots(run, job_id), facts=run.facts("form"), questions=shown)
        out.append(run.task("form", len(out) + 1, job_id, FORM, "form", prompt))
    return out


def asked_facts(prep):
    return [q for q in prep["questions"] if q["kind"] in ("fact", "select")]


def form_check(run, task, value, last):
    return "" if last else answer_fault(asked_facts(run.rec.jobs[task.about]["prep"]), value["answers"])


def form_take(run, held):
    given = careerlib.answers_given(careerlib.record(run.env))
    for task in run.asked:
        job_id, got = task.about, held[task.key]
        prep = run.rec.jobs[job_id]["prep"]
        if not got:
            continue  # it stays due: the next run asks again
        answers, needs = [], list(got["needs"])
        for row in got["answers"]:
            answer = {"question": row["question"], "answer": row["answer"].strip()}
            if row.get("pay"):
                answer["answer"] = typed_pay(run, job_id, row)
            if row.get("key") and str(given.get(row["key"])) == answer["answer"]:
                answer["key"] = row["key"]
            if answer["answer"] and (row.get("pay") or not answer_fault(asked_facts(prep), [answer])):
                answers.append(answer)
            else:
                needs.append(row["question"])
        told = " ".join(alike(x) for x in [*needs, *(a["question"] for a in answers)])
        left = [q["question"] for q in asked_facts(prep) if alike(q["question"]) not in told]
        needs += [q for q in left if "years" not in alike(q)]
        permissions = [{"question": q["question"], "answer": "No"} for q in prep["questions"] if q["kind"] == "consent"]
        prep["answers"] = answers + permissions
        prep["needs"] += [n for n in dict.fromkeys(needs) if not model.optional_consent(n)]
        ask_years(run, job_id, given)


SKILL = re.compile(r"(?i)^years:\s*([\w+#./][\w +#./-]{0,39})$")


def ask_years(run, job_id, given):
    """A question on the page for each "years: <skill>" the record does not hold."""
    for need in run.rec.jobs[job_id]["prep"]["needs"]:
        skill = SKILL.match(need)
        if not skill or len(skill[1].split()) > 4:
            continue
        word = jsenv.plain(skill[1]).replace("++", "pp").replace("#", "sharp")
        key = "years_" + re.sub(r"[^a-z0-9]+", "_", word).strip("_")
        if key not in given:
            questions.add(run.rec, "fact", f"Years of {skill[1]}?", [job_id], key=key)


IN_A = {"year": 1, "month": 12, "day": 12 * 21, "hour": 12 * 21 * 8}


def script(name, *words):
    call = [sys.executable, "-I", "-X", "utf8", os.path.join(SCRIPTS, name), *words]
    return subprocess.run(call, capture_output=True, text=True, encoding="utf-8")


def typed_pay(run, job_id, row):
    """The figure for a form's pay question, in its currency and period, rounded as forms get it (fx.py); "" when the
    records hold none, and the question stays the person's."""
    env, currency = run.env, (row.get("currency") or "").upper()
    own = paylib.figure(places.pay_for(places.pay_table(env), run.rec.jobs[job_id].get("location")))
    more = []
    if row["pay"] == "current" and setting(env, "current_salary") == "last_salary":
        last = run.career("preferences", "pay", "last_salary") or {}
        own = (
            (last["amount"], last["currency"], last["per"]) if last.get("amount") and last.get("per") in IN_A else None
        )
        more = ["--step", "100", *(["--on", last["until"]] if last.get("until") else [])]
    if not own:
        return ""
    per = row.get("per") or own[2]
    amount = round(own[0] * IN_A[own[2]] / IN_A[per], 2)
    done = script("fx.py", str(amount), own[1], currency or own[1], "--per", per, *more)
    typed = re.search(r"typed: ([\d.]+)", done.stdout)
    return typed[1] if typed else ""


# --- letter ---


def wants_letter(run, prep):
    """Whether a job gets a letter: a form with a field for one; with LETTERS=always also a form nobody could read, but
    never a LinkedIn Easy Apply."""
    setting = choices.value(run.env, "LETTERS")[0]
    unread = prep.get("letter_field") == "unknown" and not prep.get("questions") and "linkedin" not in prep["platform"]
    return setting != "never" and prep.get("letter_field") == "yes" or setting == "always" and unread


def essays(prep):
    return [n.removeprefix("essay: ") for n in prep.get("needs") or [] if n.startswith("essay: ")]


def letter_plan(run):
    out = []
    drafting = setting(run.env, "draft_answers") is True
    for job_id in [i for i in fits(run) if "answers" in run.rec.jobs[i]["prep"]]:
        prep = run.rec.jobs[job_id]["prep"]
        letter = wants_letter(run, prep) and not prep.get("letter_txt")
        asked = essays(prep) if drafting else []
        if not letter and not asked:
            continue
        gaps = [g for g in prep["gaps"] if g["kind"] != "pay_below"]
        gaps = "; ".join(f"{g['what']} (closest: {g.get('closest') or 'none'})" for g in gaps)
        rules = [tasks.fill("letter-rules")] if letter else []
        rules += [tasks.fill("draft-rules", essays=tasks.quoted([(job_id, "\n".join(asked))]))] if asked else []
        prompt = tasks.fill(
            "letter", **slots(run, job_id), facts=run.facts("review" if asked else "letter"),
            gaps=no_pay(gaps) or "nothing", ad=tasks.quoted([(job_id, sift.ad(run, job_id))]), rules="\n\n".join(rules),
            wanted=" and ".join(["the cover letter"] * letter + ["drafts of the form's essays"] * bool(asked)),
        )  # fmt: skip
        schema = obj(letter=str, drafts_=[obj(question=str, answer=str)])
        out.append(run.task("letter", len(out) + 1, job_id, schema, "letter", prompt))
    return out


def letter_fault(letter):
    count = len(letter.split())
    if not 120 <= count <= 280:
        return f"the letter has {count} words: 150 to 230"
    return "the letter holds a pay figure" if "[private]" in no_pay(letter) else ""


def letter_check(run, task, value, last):
    return "" if last or "THE LETTER" not in task.prompt else letter_fault(value["letter"])


def build_letter(run, job_id, letter):
    """The letter's text and its PDF, both named in the job. With no PDF the letter stays, and a need says so."""
    job, name = run.rec.jobs[job_id], f"{os.path.basename(os.path.dirname(run.folder))}-{job_id}"
    apply = store.folder(run.env)
    body = os.path.join(apply, "bodies", f"{name}.txt")
    store.write_file(body, letter.strip() + "\n")
    job["prep"]["letter_txt"] = body.replace(os.sep, "/")
    words = {"--env": run.env.file, "--company": job["employer"], "--role": job["title"], "--body": body,
             "--variant": job["prep"]["variant"], "--out-dir": os.path.join(apply, "letters", name)}  # fmt: skip
    done = script("make_letter_pdf.py", *(word for pair in words.items() for word in pair))
    pdf = (done.stdout.strip().splitlines() or [""])[-1]
    fault = "the letter's PDF was not built: build it (make_letter_pdf.py) before sending"
    job["prep"]["needs"] = [n for n in job["prep"]["needs"] if n != fault]
    if done.returncode:
        run.say(f"{job_id}: {fault}: {(done.stderr.strip().splitlines() or ['no word'])[-1][:160]}")
        job["prep"]["needs"].append(fault)
    job["prep"]["letter_pdf"] = "" if done.returncode else pdf.replace(os.sep, "/")


def letter_take(run, held):
    ask_first = "free_text" in choices.ask_first(run.env)
    for task in run.asked:
        got, prep = held[task.key], run.rec.jobs[task.about]["prep"]
        if not got:
            continue
        if got["letter"].strip() and "[private]" not in no_pay(got["letter"]):
            build_letter(run, task.about, got["letter"])
        for draft in got.get("drafts") or []:
            question = next((q for q in essays(prep) if alike(q) == alike(draft["question"])), "")
            if question and draft["answer"].strip():  # the person reads a draft first, unless they said not to ask
                answer = ("draft: " if ask_first else "") + draft["answer"].strip()
                prep["answers"].append({"question": question, "answer": answer})
                prep["needs"].remove(f"essay: {question}")


# --- review ---

REVIEW = obj(answers=[obj(question=str, answer=str)], letter=str, fixes=[str], ok=bool, open=[str])


def review_plan(run):
    out = []
    for job_id in [i for i in fits(run) if "answers" in run.rec.jobs[i]["prep"]]:
        prep = run.rec.jobs[job_id]["prep"]
        if wants_letter(run, prep) and not prep.get("letter_txt"):
            run.say(f"{job_id}: its letter was not written: it waits for the next run")
            continue
        letter = letter_of(run, prep)
        written = letter or any(a["answer"].startswith("draft: ") for a in prep["answers"])
        answers = "\n".join(f"- {a['question']}\n  {no_pay(a['answer'])}" for a in prep["answers"]) or "none"
        prompt = tasks.fill(
            "review", **slots(run, job_id), cv=prep["variant"], facts=run.facts("review"), answers=answers,
            letter=letter or "none", ad=tasks.quoted([(job_id, sift.ad(run, job_id))]),
            needs="; ".join(prep["needs"]) or "nothing",
        )  # fmt: skip
        out.append(run.task("review", len(out) + 1, job_id, REVIEW, "review" if written else "review-plain", prompt))
    return out


def letter_of(run, prep):
    file = prep.get("letter_txt") or ""
    file = os.path.join(run.env.home, file) if file else ""
    if not os.path.isfile(file):
        return ""
    with open(file, encoding="utf-8") as f:
        return f.read()


def review_check(run, task, value, last):
    fault = answer_fault(answered(run.rec.jobs[task.about]["prep"]), value["answers"])
    return "" if last else fault or (letter_fault(value["letter"]) if value["letter"].strip() else "")


def answered(prep):
    """The questions a review may correct, a list's options with them."""
    return [{"question": a["question"]} for a in prep["answers"]] + [q for q in prep["questions"] if q.get("options")]


def review_take(run, held):
    for task in run.asked:
        got, job_id = held[task.key], task.about
        prep = run.rec.jobs[job_id]["prep"]
        if not got:
            continue
        kept = [a for a in got["answers"] if not answer_fault(answered(prep), [a])]
        better = {alike(a["question"]): a["answer"].strip() for a in kept}
        for answer in prep["answers"]:
            new = better.get(alike(answer["question"]))
            if new and "[private]" not in new:
                draft = answer["answer"].startswith("draft: ") and not new.startswith("draft: ")
                answer.update(answer=("draft: " if draft else "") + new)
                answer.pop("key", None)
        if got["letter"].strip() and not letter_fault(got["letter"]):
            build_letter(run, job_id, got["letter"])
        if got["fixes"]:
            run.say(f"{job_id}: corrected: {'; '.join(got['fixes'])[:300]}")
        open_points = got["open"] or ([] if got["ok"] else ["the review found something wrong: read it whole"])
        prep["needs"] += [f"review: {point[:200]}" for point in open_points]
        prep.update(review="done", reviewed=datetime.date.today().isoformat())
