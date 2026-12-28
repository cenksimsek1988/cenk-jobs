"""The employer checks of a screening: for the employers of the fits, and for one that answered (--check).

    employer   a cheap check of a fit's employer nobody checked before (EMPLOYER_CHECK=cheap), or the full check before
               a first hiring step
    second     another agent tries to prove a finding wrong, only where it would exclude the employer, or where the
               person's own notes on its category have not been held against it

What the checks mean is worked out by employers.py from the person's rules; an agent only reports what it found."""

import json

import choices
import employers
import jobs
import model
import names
import prepare
import tasks
from tasks import obj

DEPTH = {
    True: "This is the full check before a first interview: search as long as it takes to answer each category, and "
          "read the lists and registers the categories name.",
    False: "This is a quick check: at most 2 web searches, and the pages they lead to.",
}  # fmt: skip


def wanted(run):
    """{employer: whether the full check is due} of this run."""
    book, out = employers.of(run.rec), {}
    if choices.value(run.env, "EMPLOYER_CHECK")[0] == "cheap":
        fits = {run.rec.jobs[i]["employer"] for i in prepare.fits(run)}
        out = {name: False for name in sorted(fits) if book.judge(name)["never_checked"]}
    for name in run.state["check"]:
        if book.screened(name):
            run.say(f"{name}: its full check of {book.entry(name)['screened']} still counts")
        else:
            out[name] = True
    return out


def category_lines(book, category):
    """One category of the rules as an agent reads it."""
    rule = book.rules["categories"][category]
    rule = {**(book.rules.get("state_category") or {}), **rule} if rule.get("state") else rule
    levels = {**(book.rules.get("levels") or {}), **(rule.get("levels") or {})}
    rows = [f"- {category}: {rule.get('label', category)}: {rule.get('what', '')}"]
    rows += [f"  the state: {rule['state']}"] if rule.get("state") else []
    rows += [f"  lists to check: {'; '.join(rule['lists'])}"] if rule.get("lists") else []
    rows += [f"  levels: {'; '.join(f'{k} = {v}' for k, v in levels.items() if isinstance(v, str))}"] if levels else []
    rows += [f"  the person's own rule: {' '.join(str(rule['notes']).split())}"] if rule.get("notes") else []
    return "\n".join(rows)


def employer_schema(book):
    check = obj(category=tuple(book.rules["categories"]), status=employers.STATUSES, level_=employers.LEVELS, fact=str,
                source_url_=str)  # fmt: skip
    return obj(checks=[check], rule=str, notes=str)


def employer_plan(run):
    book, out = employers.of(run.rec), []
    own = run.career("preferences", "employer_rules")
    own = json.dumps(own, ensure_ascii=False, indent=1) if own else ""
    own = f"\nTHEIR OWN DATED RULES (the newer one wins):\n{own}\n" if own else ""
    for n, (name, full) in enumerate(wanted(run).items(), 1):
        known = [f"- {c}: {k['status']} {k.get('level', '')}: {k.get('fact', '')} {k.get('source_url', '')}"
                 for c, k in book.checks(name).items()]  # fmt: skip
        known += [f"- published: {json.dumps(fact, ensure_ascii=False)[:400]}" for fact in employers.research(name)]
        prompt = tasks.fill(
            "employer", employer=name, person=run.who, depth=DEPTH[full], own_rules=own,
            known="\n".join(known) or "nothing",
            categories="\n".join(category_lines(book, c) for c in book.rules["categories"]),
            trigger=book.rules.get("trigger") or "a crime-level problem a credible source states",
        )  # fmt: skip
        out.append(run.task("employer", n, name, prompt=prompt, schema=employer_schema(book),
                            step="employer-full" if full else "employer", agent=tasks.WEB))  # fmt: skip
    return out


def employer_check(run, task, value, last):
    bad = [c["category"] for c in value["checks"] if c["status"] == "flagged" and not employers.counts(c)]
    return f"a flagged check needs a level and a source_url: {', '.join(bad)}" if bad and not last else ""


def employer_take(run, held):
    book = employers.of(run.rec)
    for task in run.asked:
        got, name = held[task.key], task.about
        if not got:
            run.say(
                f"{name}: its employer check failed: {'due again' if name in run.state['check'] else 'not checked'}"
            )
            continue
        quick = name not in run.state["check"]
        book.record(name, {c["category"]: {**c, "quick": quick} for c in got["checks"]})
        if got["rule"].strip() and not book.excluded(name):  # a dated rule of theirs that no category covers
            book.decide(name, "exclude", by="screen")
            run.say(f"{name}: excluded by its check: {got['rule'][:200]}")
        run.state["checked"].append(name)


# --- the second check ---

SECOND = obj(findings=[obj(category=str, stands=bool, level=employers.OWN_LEVELS, why=str)])


def doubtful(book, name, checked):
    """The categories of an employer whose finding needs a second look."""
    seen = book.judge(name)
    ends = [f["category"] for f in seen["findings"] if f["act"] == "exclude" and checked]
    own = {c for c, k in seen["checks"].items() if k.get("own_level")}
    return list(dict.fromkeys([*seen["due"], *(c for c in ends if c not in own)]))


def second_plan(run):
    book, out = employers.of(run.rec), []
    names_ = [*run.state["checked"], *run.state["check"], *(run.rec.jobs[i]["employer"] for i in prepare.fits(run))]
    for name in dict.fromkeys(names_):
        due = doubtful(book, name, name in run.state["checked"])
        checks = book.checks(name)
        if due:
            rows = [f"{category_lines(book, c)}\n  FOUND: {checks[c].get('level')}: {checks[c].get('fact')}\n"
                    f"  source: {checks[c].get('source_url')}" for c in due]  # fmt: skip
            prompt = tasks.fill("employer-second", employer=name, person=run.who, findings="\n".join(rows), searches=2)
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
                book.second_check(name, row["category"], row["level"], row["why"])
            else:
                fact = f"a finding was refuted: {row['why']}"
                book.record(name, {row["category"]: {"status": "clear", "fact": fact}})
    for name in [n for n in run.state["check"] if n in run.state["checked"]]:
        full_check_done(run, book, name)
    for job_id in prepare.unready(run):
        job = run.rec.jobs[job_id]
        if book.excluded(job["employer"]):
            note = model.shorten(book.exclusion_note(job["employer"]), model.CAPS["note"])
            jobs.end(run.rec, job_id, "employer-excluded", note=note)
            run.say(f"excluded: {job_id} {job['employer']}: {note}")


def full_check_done(run, book, name):
    """The day of the full check, its to-do out of the employer's jobs, and what the person must hear of it."""
    book.full_check_done(name)
    for job in run.rec.jobs.values():
        if names.same(job["employer"], name) and job.get("todo"):
            job["todo"] = [t for t in job["todo"] if model.closes(t, job) != "check"]
    run.say(f"{name}: full check done: {book.judge(name)['verdict']}" + "".join(f"; {why}" for why in book.why(name)))
    if book.excluded(name):
        running = [i for owner, ids in book.running().items() if names.same(owner, name) for i in ids]
        run.say(f"{name} is excluded now: running: {', '.join(running) or 'none'}: withdraw?")
