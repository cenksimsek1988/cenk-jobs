"""The application folders: one folder a job, for the files that belong to it. Example: "J7 Acme - Backend Engineer".

    folders.folder(env, "J7", job)      its path, "" when it is not there
    folders.make(env, rec, "J7")        its path, made at the first need; its name is kept on the job
    folders.step_folder(path, 1, step)  one hiring step's own folder in it, with an empty feedback.md
"""

import os
import re
import shutil

import store

NAME = 70  # characters of a folder's name: the files inside still open on Windows
FEEDBACK = """# Feedback: {name} - {employer}

- **When:** {when}
- **With:** {who}

## How it went

## Questions they asked

## What they told me (team, product, process, timeline)

## What I would answer better next time

## Follow-ups
"""


def safe(name, limit=NAME):
    """A text as a file name: what a system refuses becomes a space. Example: "C#/.NET Lead?" is "C# .NET Lead"."""
    name = re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(name)))
    return name.strip(" .")[:limit].rstrip(" .")


def name_of(job_id, job):
    """The folder's name: the one kept on the job, else the id, the employer and the title."""
    kept = str(job.get("folder") or "")
    own = kept.startswith(job_id + " ") and not re.search(r'[/\\:]', kept)
    return kept if own else safe(f"{job_id} {job['employer']} - {job['title']}")


def root(env):
    return env.path("APPLICATIONS_DIR") if env.get("APPLICATIONS_DIR") else ""


def folder(env, job_id, job):
    path = os.path.join(root(env), name_of(job_id, job)) if root(env) else ""
    return path if path and os.path.isdir(path) else ""


def make(env, rec, job_id):
    job = rec.job(job_id)
    path = os.path.join(root(env) or os.path.join(env.home, "job-applications"), name_of(job_id, job))
    os.makedirs(path, exist_ok=True)
    job["folder"] = os.path.basename(path)
    return path


def step_folder(path, number, step, employer=""):
    """The folder of the step with this number: a step whose day or name changed keeps the one it has."""
    held = sorted(d for d in os.listdir(path) if d.startswith(f"{number:02d} "))
    name = held[0] if held else safe(f"{number:02d} {step.get('date', '')} {step['name']}", 60)
    out = os.path.join(path, name)
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(os.path.join(out, "feedback.md")):
        when = f"{step.get('date', '')} {step.get('time', '')}".strip()
        text = FEEDBACK.format(name=step["name"], employer=employer, when=when, who=step.get("with", ""))
        store.write_file(os.path.join(out, "feedback.md"), text)
    return out


def keep_sent(env, rec, job_id):
    """The CV and the letter that went out, copied once into the job's folder: a later build never changes them.
    Returns the names copied."""
    job, copied = rec.job(job_id), []
    prep = job.get("prep") or {}
    for given, place in (
        (job.get("cv") if "." in str(job.get("cv")) else prep.get("cv_pdf"), "CVS_DIR"),
        ("" if job.get("letter") == "none" else prep.get("letter_pdf") or job.get("letter"), "LETTERS_DIR"),
    ):
        name = os.path.basename(str(given or "").replace("\\", "/"))
        places = [os.path.join(env.home, str(given or ""))]
        places += [os.path.join(env.path(place), name)] if env.get(place) else []
        source = next((p for p in places if name and os.path.isfile(p)), "")
        if source:
            target = os.path.join(make(env, rec, job_id), name)
            if not os.path.exists(target):
                shutil.copyfile(source, target)
                copied.append(name)
    return copied
