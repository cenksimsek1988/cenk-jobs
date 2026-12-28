"""The screening: from the search file to applications ready to send. Agents answer tasks; every decision is made here.

screen.py start <folder> [--search <file>] [--check "<employer>"] [--prepare <id>]
    opens a screening in an empty folder. --search: the postings of a search file (collect_postings.py --out). --check:
    the full check of an employer before its first hiring step. --prepare: a listed fit the person wants although it
    lacks something the ad asks. --check and --prepare may be given more than once.
screen.py next <folder> [--journal <file>]
    takes the answers and goes on to the next step.

Both end with exit 3 while something waits, and say what: tasks (each is <folder>/tasks/<key>.md; its answer goes to
<folder>/answers/<key>.json), or postings whose text somebody must read. With the Workflow tool: run <folder>/run.js,
then next with --journal <its journal>. Else hand each task file to an agent. A task nobody can do gets the word null as
its answer. Then the same call of next again, until exit 0: everything is in the records and the queue is printed.

The steps: free rules, cheap check, fit check, employer check, the form's page, its answers, the letter, the review.
Example: screen.py start $RUN/screen --search $RUN/search.json
--env <job-search.env> before the command names another settings file."""

import argparse
import datetime
import functools
import json
import os
import shutil
import sys
import typing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card  # noqa: E402
import careerlib  # noqa: E402
import choices  # noqa: E402
import grade  # noqa: E402
import jobs  # noqa: E402
import jsenv  # noqa: E402
import model  # noqa: E402
import offers  # noqa: E402
import prepare  # noqa: E402
import profilelib  # noqa: E402
import runlog  # noqa: E402
import sift  # noqa: E402
import store  # noqa: E402
import tasks  # noqa: E402
import vet  # noqa: E402
import views  # noqa: E402

WAITS = 3  # the exit code while something waits
MODELS = {  # step: (model, effort); the person's settings below win
    "cheap": ("sonnet", "low"),
    "fit": ("sonnet", "low"),
    "employer": ("sonnet", "low"),
    "employer-full": ("sonnet", "medium"),
    "second": ("opus", "medium"),
    "page": ("sonnet", "low"),
    "form": ("sonnet", "low"),
    "letter": ("opus", "medium"),
    "review": ("opus", "medium"),
    "review-plain": ("sonnet", "low"),
}
FIT_MODELS = {"opus": ("opus", "medium"), "opus-max": ("opus", "max")}


def model_of(env, step):
    if step == "fit":
        return FIT_MODELS.get(choices.value(env, "FIT_MODEL")[0], MODELS["fit"])
    if step in ("letter", "review") and choices.value(env, "WRITER_MODEL")[0] == "sonnet":
        return "sonnet", MODELS[step][1]
    return MODELS[step]


class Run:
    """One screening: its folder, its state (state.json, so that every call can go on where the last one ended) and the
    records while a step reads or changes them."""

    def __init__(self, env, folder, state=None):
        self.env, self.folder, self.state, self.rec = env, os.path.abspath(folder), state or {}, None

    @functools.cached_property
    def rules(self):
        return grade.rules(self.env)

    @functools.cached_property
    def who(self):
        return profilelib.person(self.env)["name"] or "the person"

    @functools.cache  # noqa: B019 (one Run a call)
    def facts(self, part):
        return card.text(self.env, part)

    def career(self, *keys):
        """A value of the career record, None when it has none. Example: career("preferences", "employer_rules")."""
        value = careerlib.record(self.env)
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        return value

    @property
    def asked(self):
        return [tasks.Task(**row) for row in self.state["tasks"] or []]

    def found(self, job_id):
        """What the search file says of a posting beside its record: place "unclear", reader_fit."""
        return self.state["found"].get(job_id) or {}

    def task(self, stage, n, about, schema, step, prompt, agent=tasks.NO_WEB):
        return tasks.Task(f"{stage}-{n}", about, prompt, schema, *model_of(self.env, step), agent)

    def say(self, line):
        print(" ".join(str(line).split()))

    def count(self, stage, came, left, **more):
        """How many postings a step took and let on: a line now, and a row for the end of the run (run.py finish)."""
        self.say(f"{stage}: {came} > {left}")
        if runlog.open_run(runlog.rows(self.env)):
            row = {"event": "funnel", "stage": stage, "in": came, "out": left, **more}
            runlog.append(self.env, row)

    def save(self):
        store.write_file(os.path.join(self.folder, "state.json"), store.to_text(self.state))


# --- the steps ---


class Stage(typing.NamedTuple):
    name: str
    plan: typing.Callable  # run -> [Task]: also decides what needs no task
    take: typing.Callable = lambda run, held: None  # run, {key: answer or None}
    check: typing.Callable = lambda run, task, value, last: ""  # what a schema cannot say of an answer
    waits: typing.Callable = lambda run: ""  # what somebody must do before the plan


def nothing_twice(run):
    """The fits that repeat a job applied to end here, before anybody prepares them; a doubt becomes a question."""
    ids = [i for i in prepare.fits(run) if "questions" not in run.rec.jobs[i]["prep"]]
    others = [i for i, job in run.rec.jobs.items() if job["status"] in model.TO_SEND and i not in ids]
    if ids:
        run.rec.save()  # offers.py reads the files
        for job_id, (code, old, why) in offers.settle(run.env, ids, others)[0].items():
            jobs.end(run.rec, job_id, code, old, model.shorten(f"{code} of {old}: {why}", model.CAPS["note"]))
            run.say(f"same offer, left out: {job_id}: {code} of {old}: {why}")
    return []


STAGES = (
    Stage("cheap", sift.cheap_plan, sift.cheap_take),
    Stage("again", sift.again_plan, sift.cheap_take, waits=sift.texts_wait),
    Stage("fit", sift.fit_plan, sift.fit_take, sift.fit_check),
    Stage("repeats", nothing_twice),
    Stage("employer", vet.employer_plan, vet.employer_take, vet.employer_check),
    Stage("second", vet.second_plan, vet.second_take),
    Stage("page", prepare.page_plan, prepare.page_take),
    Stage("form", prepare.form_plan, prepare.form_take, prepare.form_check),
    Stage("letter", prepare.letter_plan, prepare.letter_take, prepare.letter_check),
    Stage("review", prepare.review_plan, prepare.review_take, prepare.review_check),
)


def advance(run):
    """Goes on until something waits (WAITS) or all is done (0). A step is planned once, then its answers are taken
    once; the records are written before the state, and taking an answer twice changes nothing."""
    while run.state["stage"] < len(STAGES):
        stage = STAGES[run.state["stage"]]
        if run.state["tasks"] is None:
            with store.edit(run.env) as run.rec:
                asked = stage.waits(run)
                planned = [] if asked else stage.plan(run)
            if asked:
                run.save()
                print(asked)
                return WAITS
            run.state["tasks"] = [task._asdict() for task in planned]
            run.save()
            tasks.write(run.folder, planned)
        run.rec = store.read(run.env)
        held, waits = tasks.answers(run.folder, run.asked, lambda *a: stage.check(run, *a))
        if waits:
            tasks.write(run.folder, [task for task in run.asked if task.key in waits], waits)
            told(run, stage, waits)
            return WAITS
        with store.edit(run.env) as run.rec:
            stage.take(run, held)
        run.state.update(stage=run.state["stage"] + 1, tasks=None)
        run.save()
    finished(run)
    return 0


def told(run, stage, waits):
    folder = run.folder.replace(os.sep, "/")
    for key, why in waits.items():
        if why:
            print(f"{key}: refused, asked again: {' '.join(why.split())[:300]}")
    print(f"{len(waits)} task(s) of step {stage.name} wait: {', '.join(waits)}")
    print(f"each {folder}/tasks/<key>.md to an agent, or {folder}/run.js with the Workflow tool; then: "
          f"screen.py next {folder}")  # fmt: skip


def finished(run):
    """The person's facts leave the folder with the tasks; what is left is said."""
    tasks.clear(run.folder)
    shutil.rmtree(os.path.join(run.folder, "answers"), ignore_errors=True)
    run.state = {key: run.state[key] for key in ("started", "stage", "ids")}
    run.save()
    view = views.View(run.env)
    only = {
        *run.state["ids"],
        *(i for i, j in view.jobs.items() if (j.get("prep") or {}).get("reviewed") == model.today()),
    }
    lines, held, _ = views.queue(view, only)
    print("\n".join([*lines, *held, f"screening done: {len(lines)} ready of this run (all: track.py queue)"]))


# --- the commands ---


def start(env, a):
    folder = os.path.abspath(a.folder)
    if os.path.exists(os.path.join(folder, "state.json")):
        sys.exit(f"a screening is in {folder} already: screen.py next {folder}, or name another folder")
    state = {"started": datetime.datetime.now().isoformat(timespec="seconds"), "stage": 0, "tasks": None, "ids": [],
             "found": {}, "no_text": [], "check": a.check, "checked": [], "prepare": a.prepare}  # fmt: skip
    if a.search:
        with open(a.search, encoding="utf-8-sig") as f:
            search = json.load(f)
        with store.edit(env) as rec:
            added, said = jobs.add_found(rec, search, os.path.basename(a.search))
            rows = [job for company in search.get("companies") or [] for job in company.get("jobs") or []]
            state["ids"] = [job["id"] for job in rows if job.get("id") in rec.jobs]
        print("\n".join([*(line for line in said if line.startswith("left out")), f"{len(added)} new in the records"]))
        for job in rows:
            more = {"place": job.get("place"), "reader_fit": (job.get("answers") or {}).get("reader_fit")}
            state["found"][job["id"]] = {k: v for k, v in more.items() if v}
    elif not (a.check or a.prepare):
        sys.exit("start takes --search <file>, --check <employer> or --prepare <id>")
    unknown = [i for i in a.prepare if ((store.read(env).jobs.get(i) or {}).get("prep") or {}).get("review") != "due"]
    if unknown:
        sys.exit(f"no fit that waits to be prepared: {', '.join(unknown)}")
    run = Run(env, folder, state)
    run.save()
    return advance(run)


def go_on(env, a):
    file = os.path.join(os.path.abspath(a.folder), "state.json")
    if not os.path.isfile(file):
        sys.exit(f"no screening in {a.folder}: screen.py start {a.folder} --search <file>")
    with open(file, encoding="utf-8") as f:
        run = Run(env, a.folder, json.load(f))
    if run.state["stage"] >= len(STAGES):
        print("this screening is done")
        return 0
    if a.journal:
        tasks.take_journal(run.folder, run.asked, a.journal)
    return advance(run)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, act in (("start", start), ("next", go_on)):
        p = commands.add_parser(name)
        p.set_defaults(act=act)
        p.add_argument("folder")
        if name == "start":
            p.add_argument("--search")
            p.add_argument("--check", action="append", default=[])
            p.add_argument("--prepare", action="append", default=[])
        else:
            p.add_argument("--journal")
    a = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    return a.act(jsenv.load(a.env, __file__), a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
