"""The employer checks of a screening: for the employers of the fits, and for one that answered (--check).

    employer   a cheap check of a fit's employer nobody checked before, or the full check before a first hiring step
    second     another agent tries to prove a finding wrong, only where it would exclude the employer, or where the
               person's own notes on its category have not been held against it

What the checks mean is worked out by employers.py from the person's rules; an agent only reports what it found."""

import json

import employers
import jobs
import model
import names
import tasks
from tasks import obj

QUICK = (
    "This is a quick check, two web searches in all: one for who they are and their ties, one for their name with "
    "court, fine or abuse. Page through no list: the full check before a first interview reads them. What the two "
    'searches do not show is "unknown".'
)
FULL = (
    "This is the full check before a first interview: search as long as it takes to answer each category, and read the "
    "lists and registers the categories name."
)


def category_lines(book, category):
    """One category of the rules as an agent reads it."""
    rule = book.rules["categories"][category]
    if rule.get("state"):
        rule = {**book.rules["state_category"], **rule}
    levels = {**book.rules["levels"], **rule.get("levels", {})}
    out = [f"- {category}: {rule.get('label', category)}: {rule.get('what', '')}"]
    if rule.get("state"):
        out.append(f"  the state: {rule['state']}")
    if rule.get("lists"):
        out.append(f"  lists to check: {'; '.join(rule['lists'])}")
    out.append(f"  levels: {'; '.join(f'{level} = {meaning}' for level, meaning in levels.items())}")
    if rule.get("notes"):
        out.append(f"  the person's own rule: {rule['notes']}")
    return "\n".join(out)


# --- the first check ---


def to_check(run):
    """{employer: whether its full check is due} of this run."""
    book = employers.of(run.rec)
    out = {run.rec.jobs[i]["employer"]: False for i in run.fits()}
    out = {name: False for name in sorted(out) if book.judge(name)["never_checked"]}
    for name in run.state["check"]:
        if book.screened(name):
            run.say(f"{name}: its full check of {book.entry(name)['screened']} still counts")
        else:
            out[name] = True
    return out


def known_of(book, name):
    """What the records and the plugin's published facts say of an employer already, as leads."""
    out = [
        f"- {category}: {held['status']} {held.get('level', '')}: {held.get('fact', '')} {held.get('source_url', '')}"
        for category, held in book.checks(name).items()
    ]
    out += [f"- published: {json.dumps(fact, ensure_ascii=False)[:400]}" for fact in employers.research(name)]
    return "\n".join(out) or "nothing"


def employer_plan(run):
    book, out = employers.of(run.rec), []
    check = obj(category=tuple(book.rules["categories"]), status=employers.STATUSES, level_=employers.LEVELS, fact=str,
                source_url_=str)  # fmt: skip
    own = run.preference("employer_rules")
    slots = {
        "person": run.who,
        "categories": "\n".join(category_lines(book, category) for category in book.rules["categories"]),
        "trigger": book.rules["trigger"],
        "own_rules": json.dumps(own, ensure_ascii=False, indent=1) if own else "none",
    }
    for n, (name, full) in enumerate(to_check(run).items(), 1):
        depth, step = (FULL, "employer-full") if full else (QUICK, "employer")
        prompt = tasks.fill("employer", employer=name, depth=depth, known=known_of(book, name), **slots)
        out.append(run.task("employer", n, name, obj(checks=[check], rule=str), step, prompt, tasks.WEB))
    return out


def employer_take(run, held):
    book = employers.of(run.rec)
    for task in run.asked:
        name, got = task.about, held[task.key]
        full = name in run.state["check"]
        if not got:
            run.say(f"{name}: its employer check failed: {'due again' if full else 'its fits wait for the next run'}")
            run.state["unchecked"].append(name)
            continue
        book.record(name, {check["category"]: {**check, "quick": not full} for check in got["checks"]})
        if got["rule"].strip() and not book.excluded(name):  # a dated rule of theirs that no category covers
            book.decide(name, "exclude", by="screen")
            run.say(f"{name}: excluded by its check: {got['rule'][:200]}")
        run.state["checked"].append(name)


# --- the second check ---

SECOND = obj(findings=[obj(category=str, stands=bool, level=employers.OWN_LEVELS, excluded_=bool, why=str)])


def doubtful(run, book, name):
    """The categories of an employer whose finding needs a second look: one its rules' notes speak of, and one of this
    run's own that would exclude it."""
    seen = book.judge(name)
    out = list(seen["due"])
    if name in run.state["checked"]:
        out += [
            found["category"]
            for found in seen["findings"]
            if found["act"] == "exclude" and not seen["checks"][found["category"]].get("own_level")
        ]
    return list(dict.fromkeys(out))


def second_plan(run):
    book, out = employers.of(run.rec), []
    asked = [*run.state["checked"], *run.state["check"], *(run.rec.jobs[i]["employer"] for i in run.fits())]
    for name in dict.fromkeys(asked):
        findings, checks = [], book.checks(name)
        for category in doubtful(run, book, name):
            check = checks[category]
            findings.append(f"{category_lines(book, category)}\n  FOUND: {check.get('level')}: {check.get('fact')}\n"
                            f"  source: {check.get('source_url')}")  # fmt: skip
        if findings:
            prompt = tasks.fill("employer-second", employer=name, person=run.who, findings="\n".join(findings))
            out.append(run.task("second", len(out) + 1, name, SECOND, "second", prompt, tasks.WEB))
    return out


def second_take(run, held):
    """A finding that stands takes the level it has by the person's rules; one that does not is no finding any more. A
    check that failed leaves the finding as it was: never an allow by mistake."""
    book = employers.of(run.rec)
    for task in run.asked:
        name = task.about
        for row in (held[task.key] or {}).get("findings", []):
            if book.checks(name).get(row["category"], {}).get("status") != "flagged":
                continue
            if row["stands"]:
                book.second_check(name, row["category"], row["level"], row["why"], bool(row.get("excluded")))
            else:
                fact = f"a finding was refuted: {row['why']}"
                book.record(name, {row["category"]: {"status": "clear", "fact": fact}})
    for name in run.state["check"]:
        if name in run.state["checked"]:
            full_check_done(run, book, name)
    for job_id in run.unready():
        name = run.rec.jobs[job_id]["employer"]
        if book.excluded(name):
            note = model.shorten(book.exclusion_note(name), model.CAPS["note"])
            jobs.end(run.rec, job_id, "employer-excluded", note=note)
            run.say(f"excluded: {job_id} {name}: {note}")


def full_check_done(run, book, name):
    """The day of the full check, its to-do out of the employer's jobs, and what the person must hear of it."""
    book.full_check_done(name)
    for job in run.rec.jobs.values():
        if names.same(job["employer"], name) and job.get("todo"):
            job["todo"] = [item for item in job["todo"] if model.closes(item, job) != "check"]
    run.say("; ".join([f"{name}: full check done: {book.judge(name)['verdict']}", *book.why(name)]))
    if book.excluded(name):
        running = [i for owner, ids in book.running().items() if names.same(owner, name) for i in ids]
        run.say(f"{name} is excluded now: running: {', '.join(running) or 'none'}: withdraw?")
