"""What an applier needs to fill one job's form, as one text: links, CV, letter, answers, open points. With --out a file
a job, <dir>/<id>.txt, which also holds the name and the contact a form asks for; the screen never shows those. A
birth date, an address and every other private value stay in the profile: the brief only says what waits."""

import contextlib
import os
import re
import sys

import career
import employers
import model
import offers
import profilelib
import settings
import store
from privacy import no_pay

YEARS = re.compile(r"^years_|_years$")  # an answer's key: years_kotlin, kotlin_years
TOTAL_YEARS = re.compile(r"(?i)\btotal\b\D{0,12}\d")


def refused(env, rec, wanted, out):
    """({id: why it gets no brief}, {id: the employer's job numbers applied to before}): ended, excluded, applied to
    already, or the same offer as one that is."""
    no = {}
    for job_id in wanted:
        job = rec.job(job_id)
        if not job:
            no[job_id] = f"no job {job_id} in the records"
        elif model.is_ended(job):
            no[job_id] = f"{job_id} is {job['status']}: {no_pay(job.get('note', ''))}"
        elif (job.get("prep") or {}).get("review") == "due":
            no[job_id] = f"{job_id}: nobody has reviewed its answers yet (screen.py start <folder> --prepare {job_id})"
        elif employers.of(rec).excluded(job["employer"]):
            no[job_id] = f"{job_id}: the person's rules exclude {job['employer']}"
    with store.edit(env) if out else contextlib.nullcontext(rec) as held:
        twice, numbers = offers.gate(held, [i for i in wanted if i not in no], out)
    return {**no, **twice}, numbers


def years(env):
    """The person's years as their record says them, and a line when it has no total."""
    try:
        given = career.answers_given(career.record(env))
    except (SystemExit, OSError, ValueError):
        return ["NEED: total years (the career record cannot be read)"]
    total = str(given.get("years_of_experience") or "").strip()
    keys = [k for k in sorted(given) if YEARS.search(k) and k != "years_of_experience"]
    skills = [f"{YEARS.sub('', k)} {given[k]} ({k})" for k in keys]
    lines = ["years: " + " | ".join(x for x in (total, *skills) if x)] if total or skills else []
    if not TOTAL_YEARS.search(total):
        lines.append("NEED: total years (form_answers.years_of_experience has no total)")
    return lines


def head(env, private):
    """The lines every brief starts with: the filling settings, the years and, for a file, the contact."""
    said = " ".join(f"{k}={settings.value(env, k)}" for k in ("LETTERS", "EMAILED_CODES", "OPTIONAL_FIELDS"))
    person = profilelib.person(env)
    lines = [
        f"filling: {said} first_name={person['first']}",
        f"sending: {'ask first' if 'send' in settings.words(env, 'ASK_FIRST') else 'alone'}",
        *years(env),
    ]
    if private:
        profile = profilelib.load(env)
        try:
            reach = profilelib.contact(profile)
            required = profilelib.setting(profile, "consent", "required_to_apply") is True
        except profilelib.ProfileError as fault:
            print(f"the profile's contact or consent settings cannot be read: {fault}", file=sys.stderr)
            reach, required = {"preferred": "", "values": {}}, False
        contact = {"name": person["name"], **reach["values"], "preferred": reach["preferred"]}
        lines.append("contact: " + " | ".join(f"{k}={v}" for k, v in contact.items() if v))
        lines.append(f"consent: required={'yes' if required else 'no'} optional=no")
    return lines


def text(env, job_id, job, whole, numbers=()):
    """One job's part. whole: nothing cut (a file); else a compact view for the screen."""
    prep = job.get("prep") or {}

    def cut(value, n):
        return str(value) if whole else str(value)[:n]

    cv = str(job.get("cv") or prep.get("cv_pdf") or "").replace("\\", "/")
    cv = os.path.join(env.home, cv).replace("\\", "/") if cv else "none"
    letter = str(job.get("letter") or prep.get("letter_pdf") or "").replace("\\", "/")
    pay = prep.get("salary", job.get("salary_note"))
    lines = [
        f"== {job_id} {job['employer']} | {job['title']} | {prep.get('action')} | {prep.get('platform')}",
        f"   url: {model.apply_url(job)}",
        f"   cv: {cv} | letter: {letter}",
        *([f"   letter_txt: {str(prep.get('letter_txt') or 'none').replace(chr(92), '/')}"] if whole else []),
        f"   salary (private): {pay} | setup: {cut(prep.get('setup') or job.get('setup') or '', 160)}",
    ]
    for answer in prep.get("answers") or []:
        lines.append(f"   Q: {cut(answer.get('question', ''), 95)} => {cut(answer.get('answer', ''), 150)}")
    lines += [f"   NEED: {cut(need, 230)}" for need in model.open_needs(prep)]
    if numbers:
        lines.append(f"   applied before, job numbers: {', '.join(numbers)} (the form's page or link shows one: stop)")
    return [*lines, f"   reason: {cut(prep.get('reason') or job.get('note') or '', 260)}"]


def brief(env, wanted, folder=""):
    wanted = list(dict.fromkeys(wanted))
    top = head(env, bool(folder))
    if folder:
        os.makedirs(folder, exist_ok=True)
        for job_id in wanted:  # an earlier brief goes first, so nobody fills a form by one that is refused now
            store.remove(os.path.join(folder, f"{job_id}.txt"))
    else:
        print("\n".join(top))
    rec = store.read(env)
    no, numbers = refused(env, rec, wanted, bool(folder)) if wanted else ({}, {})
    for job_id in wanted:
        if job_id in no:
            continue
        part = text(env, job_id, rec.job(job_id), bool(folder), numbers.get(job_id, ()))
        if folder:
            file = os.path.join(folder, f"{job_id}.txt")
            store.write_file(file, "\n".join(top + part) + "\n")
            print(f"{job_id} -> {file.replace(chr(92), '/')}")
        else:
            print("\n".join(line if "(private)" not in line else no_pay(line) for line in part))
    if no:
        sys.exit("\n".join(f"no brief: {why}" for why in no.values()))
