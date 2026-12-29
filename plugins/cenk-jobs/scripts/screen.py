"""The screening: from the search file to applications ready to send. Agents answer tasks; every decision is made here.

screen.py start <folder> [--search <file>] [--check "<employer>"] [--prepare <id>]
    opens a screening in an empty folder. --search: the postings of a search file (collect.py --out). --check:
    the full check of an employer before its first hiring step. --prepare: a job of the records the person asks for: a
    listed fit that lacks something, one only just added, or one a check had left out. --check and --prepare may be
    given more than once.
screen.py next <folder> [--journal <file>]
    takes the answers and goes on to the next step.

Both end with exit 3 while something waits, and say what: tasks (each is <folder>/tasks/<key>.md; its answer goes to
<folder>/answers/<key>.json), or postings whose text somebody must read. With the Workflow tool: run <folder>/run.js,
then next with --journal <its journal>. Else hand each task file to an agent. A task nobody can do gets the word null as
its answer. Then the same call of next again, until exit 0: everything is in the records and the queue is printed.

The steps: free rules, the texts nobody saved yet, cheap check, fit check, employer check, the form's page, its
answers, the letter, the review.
What a failed task was about is never lost: it waits for the next run.
Example: screen.py start $RUN/screen --search $RUN/search.json
--env <job-search.env> before the command names another settings file."""

import argparse
import functools
import json
import os
import shutil
import sys
import typing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import career
import employers
import grade
import jobs
import jsenv
import model
import prepare
import profilelib
import runlog
import settings
import sift
import store
import tasks
import vet
import views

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
        return FIT_MODELS.get(settings.value(env, "FIT_MODEL"), MODELS["fit"])
    if step in ("letter", "review") and settings.value(env, "WRITER_MODEL") == "sonnet":
        return "sonnet", MODELS[step][1]
    return MODELS[step]


class Run:
    """One screening: its folder, its state (state.json, so that every call goes on where the last one ended) and the
    records while a step reads or changes them. The state:
        stage    the number of the step it is at
        tasks    that step's tasks, null before it is planned
        ids      the postings of the search file
        check    the employers to check in full, as asked; checked: every employer checked in this run; unchecked: those
                 whose check failed
        prepare  the jobs the person asked for"""

    def __init__(self, env, folder, state):
        self.env, self.folder, self.state, self.rec = env, os.path.abspath(folder), state, None

    @functools.cached_property
    def rules(self):
        return grade.rules(self.env)

    @functools.cached_property
    def who(self):
        return profilelib.person(self.env)["name"] or "the person"

    @functools.cache  # noqa: B019 (one Run a call)
    def facts(self, part):
        return career.part(self.env, part)

    def preference(self, *keys):
        """A value of the career record's preferences, None when it has none. Example: preference("pay", "rule")."""
        value = career.record(self.env).get("preferences")
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        return value

    @property
    def asked(self):
        """The tasks of the step it is at."""
        return [tasks.Task(**row) for row in self.state["tasks"] or []]

    def unready(self):
        """The fits still to be made ready, this run's and those an earlier run left half done. One that lacks something
        the ad plainly asks is only listed, until the person asks for it (--prepare)."""
        out = []
        for job_id, job in self.rec.jobs.items():
            prep = job.get("prep") or {}
            wanted = not prep.get("lacks") or job_id in self.state["prepare"]
            if job["status"] == "pending" and prep.get("review") == "due" and wanted:
                out.append(job_id)
        return out

    def fits(self):
        """The unready fits whose employer the person's rules allow, as far as anybody could find out."""
        book = employers.of(self.rec)
        names = {i: self.rec.jobs[i]["employer"] for i in self.unready()}
        return [i for i, name in names.items() if not book.excluded(name) and name not in self.state["unchecked"]]

    def task(self, stage, n, about, schema, step, prompt, agent=tasks.NO_WEB):
        return tasks.Task(f"{stage}-{n}", about, prompt, schema, *model_of(self.env, step), agent)

    def say(self, line):
        print(" ".join(str(line).split()))

    def count(self, stage, came, left, **more):
        """How many postings a step took and let on: a line now, and a row for the end of the run (run.py finish)."""
        self.say(f"{stage}: {came} > {left}")
        runlog.count(self.env, stage, came, left, **more)

    def save(self):
        store.write_file(os.path.join(self.folder, "state.json"), store.to_text(self.state))


# --- the steps ---


class Stage(typing.NamedTuple):
    name: str
    plan: typing.Callable  # run -> [Task]; it also decides what needs no task
    take: typing.Callable = lambda run, held: None  # run, {task key: answer, or None for a task that failed}
    waits: typing.Callable = lambda run: ""  # what somebody must do before the plan


STAGES = (
    Stage("free", sift.free_plan),
    Stage("cheap", sift.cheap_plan, sift.cheap_take, sift.texts_wait),
    Stage("fit", sift.fit_plan, sift.fit_take),
    Stage("employer", vet.employer_plan, vet.employer_take),
    Stage("second", vet.second_plan, vet.second_take),
    Stage("page", prepare.page_plan, prepare.page_take),
    Stage("form", prepare.form_plan, prepare.form_take),
    Stage("letter", prepare.letter_plan, prepare.letter_take),
    Stage("review", prepare.review_plan, prepare.review_take),
)


def advance(run):
    """Goes on until something waits (WAITS) or all is done (0). A step is planned once, then its answers are taken
    once; the records are written before the state, and taking an answer twice changes nothing."""
    while run.state["stage"] < len(STAGES):
        stage = STAGES[run.state["stage"]]
        if run.state["tasks"] is None:
            with store.edit(run.env) as run.rec:
                first = stage.waits(run)
                planned = [] if first else stage.plan(run)
            if first:
                run.save()
                print(first)
                return WAITS
            run.state["tasks"] = [task._asdict() for task in planned]
            run.save()
        held, waiting = tasks.answers(run.folder, run.asked)
        if waiting:
            tasks.write(run.folder, waiting)
            told(run, stage, waiting)
            return WAITS
        with store.edit(run.env) as run.rec:
            stage.take(run, held)
        run.state.update(stage=run.state["stage"] + 1, tasks=None)
        run.save()
    finished(run)
    return 0


def told(run, stage, waiting):
    folder = run.folder.replace(os.sep, "/")
    print(f"{len(waiting)} task(s) of step {stage.name} wait: {', '.join(task.key for task in waiting)}")
    print(f"each {folder}/tasks/<key>.md to an agent, or {folder}/run.js with the Workflow tool; then: "
          f"screen.py next {folder}")  # fmt: skip


def finished(run):
    """The person's facts leave the folder with the tasks and the answers; the queue of this run is printed."""
    tasks.clear(run.folder)
    shutil.rmtree(os.path.join(run.folder, "answers"), ignore_errors=True)
    run.save()
    view = views.View(run.env)
    reviewed = [i for i, job in view.jobs.items() if (job.get("prep") or {}).get("reviewed") == model.today()]
    lines, held, _ = views.queue(view, {*run.state["ids"], *reviewed})
    print("\n".join([*lines, *held, f"screening done: {len(lines)} ready of this run (all: track.py queue)"]))


# --- the commands ---


def start(env, a):
    folder = os.path.abspath(a.folder)
    if os.path.exists(os.path.join(folder, "state.json")):
        sys.exit(f"a screening is in {folder} already: screen.py next {folder}, or name another folder")
    if not (a.search or a.check or a.prepare):
        sys.exit("start takes --search <file>, --check <employer> or --prepare <id>")
    state = {"stage": 0, "tasks": None, "ids": [], "check": a.check, "checked": [],
             "unchecked": [], "prepare": a.prepare}  # fmt: skip
    if a.search:
        state.update(found(env, a.search))
    state["ids"] += [i for i in asked_for(env, a.prepare) if i not in state["ids"]]
    return advance(Run(env, folder, state))


def asked_for(env, ids):
    """The jobs the person asked for that need a fit check first, back to found: one only added, or one left out."""
    out = []
    with store.edit(env) as rec:
        for job_id in dict.fromkeys(ids):
            job = rec.find(job_id)
            prep = job.get("prep") or {}
            if job["status"] == "pending" and prep.get("review") == "due":
                continue  # a listed fit: only its preparation is due
            if job["status"] == model.SENT or job["status"] == "pending" and prep.get("review") == "done":
                sys.exit(f"{job_id} is {'sent' if job['status'] == model.SENT else 'prepared'} already")
            job.pop("prep", None)
            job.pop("grade", None)
            job["asked_for"] = True
            jobs.change(rec, job_id, "found", "the person asked for it", mark={"prep": prep} if prep else None)
            out.append(job_id)
    return out


def found(env, file):
    """The postings of a search file, the new ones added to the records: the state's ids."""
    with open(file, encoding="utf-8-sig") as f:
        search = json.load(f)
    with store.edit(env) as rec:
        added, said = jobs.add_found(rec, search, os.path.basename(file))
        rows = [row for company in search["companies"] for row in company["jobs"] if row["id"] in rec.jobs]
    print("\n".join([*(line for line in said if line.startswith("left out")), f"{len(added)} new in the records"]))
    return {"ids": [row["id"] for row in rows]}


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
    p = commands.add_parser("start")
    p.set_defaults(act=start)
    p.add_argument("folder")
    p.add_argument("--search")
    p.add_argument("--check", action="append", default=[])
    p.add_argument("--prepare", action="append", default=[])
    p = commands.add_parser("next")
    p.set_defaults(act=go_on)
    p.add_argument("folder")
    p.add_argument("--journal")
    a = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    return a.act(jsenv.load(a.env, __file__), a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
