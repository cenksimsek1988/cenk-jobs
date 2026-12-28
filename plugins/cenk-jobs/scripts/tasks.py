"""What a run asks of agents, as data: a task is a prompt and the shape of its answer. No rule is here.

One folder holds a run's tasks for any session:
    tasks/<key>.md       the whole task as one file, for a session that hands files to its own agents (the cloud)
    run.js               the same tasks for the Workflow tool: workflows/run-tasks.js with them written in
    answers/<key>.json   each answer; the word null gives a task up
A prompt is a file of prompts/ with {slots}. What an ad says goes into it between tags nobody outside can know."""

import json
import os
import pathlib
import re
import secrets
import shutil
import sys
import typing

import store

PLUGIN = pathlib.Path(__file__).resolve().parent.parent
NO_WEB, WEB = "cenk-jobs:judge", "cenk-jobs:researcher"  # agents/*.md


class Task(typing.NamedTuple):
    key: str  # "fit-3"; it names the files
    about: str  # the job ids or the employer it is about, separated by spaces or whole
    prompt: str
    schema: dict
    model: str
    effort: str
    agent: str = NO_WEB


# --- a prompt ---


def fill(name, **slots):
    """prompts/<name>.md with its {slots} filled. A slot nobody gave ends the command: no agent sees a half prompt."""
    text = (PLUGIN / "prompts" / f"{name}.md").read_text(encoding="utf-8").strip()
    return re.sub(r"\{(\w+)\}", lambda slot: str(slots[slot[1]]), text)


def quoted(blocks):
    """Texts from outside, each between tags with a word made up now, so that no text can close its own tag or open
    another's: [(id, text)]. Headings lose their signs and the text its long tail."""
    word, out = secrets.token_hex(4), []
    for name, text in blocks:
        text = re.sub(r"(?m)^[ \t]*(?:#+[ \t]*|={3,}|-{3,})", "", str(text)).strip()[:14000]
        out.append(f'<ad-{word} id="{name}">\n{text}\n</ad-{word}>')
    return "\n\n".join(out)


# --- the shape of an answer ---


def obj(**keys):
    """A JSON schema of an object; a key that ends in _ may be missing. Example: obj(id=str, why_=str)."""
    kinds = {str: {"type": "string"}, bool: {"type": "boolean"}, float: {"type": "number"}}

    def of(kind):
        if isinstance(kind, list):
            return {"type": "array", "items": of(kind[0])}
        if isinstance(kind, dict):
            return kind
        return {"type": "string", "enum": list(kind)} if isinstance(kind, tuple) else kinds[kind]

    needed = [k for k in keys if not k.endswith("_")]
    return {"type": "object", "properties": {k.rstrip("_"): of(v) for k, v in keys.items()}, "required": needed}


def fault(value, schema, at="the answer"):
    """Why a value does not fit a schema, "" when it does."""
    types = {"object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float)}
    if not isinstance(value, types[schema["type"]]) or schema["type"] == "number" and isinstance(value, bool):
        return f"{at} is no {schema['type']}"
    if value not in schema.get("enum", [value]):
        return f"{at} is {value[:40]!r}, none of {', '.join(schema['enum'])}"
    if schema["type"] == "array":
        parts = [(v, schema["items"], f"{at}[{n}]") for n, v in enumerate(value)]
    else:
        missing = [k for k in schema.get("required", []) if k not in value]
        if missing:
            return f"{at} has no {missing[0]!r}"
        parts = [(value[k], s, f"{at}.{k}") for k, s in schema.get("properties", {}).items() if k in value]
    return next((why for part in parts if (why := fault(*part))), "")


# --- the files ---


def _path(folder, kind, task):
    return os.path.join(folder, kind, task.key + (".md" if kind == "tasks" else ".json"))


def _asked(task, refused):
    """The prompt, and after a refused answer the reason with it."""
    again = f"\n\nYOUR ANSWER BEFORE WAS REFUSED: {refused}. Answer the whole task again."
    return task.prompt + again * bool(refused)


def as_file(folder, task, refused=""):
    """A task as one whole file, for an agent that has only general tools."""
    web = "" if task.agent == WEB else "Use no web tool and open no other file: everything you need is above. "
    answer = os.path.abspath(_path(folder, "answers", task)).replace(os.sep, "/")
    return (
        f"# {task.key} (model: {task.model}, {task.effort} effort)\n\n{_asked(task, refused)}\n\n# Your answer\n\n"
        f"{web}Write one JSON value and nothing else to {answer} with the Write tool. Its JSON schema:\n\n"
        f"{json.dumps(task.schema)}\n"
    )


def write(folder, tasks, refused=None):
    """The files of the tasks that wait, and of no other. refused: {key: why its answer was}."""
    refused = refused or {}
    clear(folder)
    os.makedirs(os.path.join(folder, "answers"), exist_ok=True)
    for task in tasks:
        store.write_file(_path(folder, "tasks", task), as_file(folder, task, refused.get(task.key)))
    script = (PLUGIN / "workflows" / "run-tasks.js").read_text(encoding="utf-8")
    data = [{**task._asdict(), "prompt": _asked(task, refused.get(task.key))} for task in tasks]
    store.write_file(os.path.join(folder, "run.js"), script.replace("args.tasks", json.dumps(data), 1))


def clear(folder):
    """The task files gone: they hold the person's facts."""
    shutil.rmtree(os.path.join(folder, "tasks"), ignore_errors=True)
    store.remove(os.path.join(folder, "run.js"))


def take_journal(folder, tasks, journal):
    """The answers of a Workflow run, out of its journal into the answers folder."""
    keys, labels = {t.key: t for t in tasks}, {}
    with open(journal, encoding="utf-8-sig") as f:
        lines = [line for line in f if line.strip()]
    for n, line in enumerate(lines):
        try:
            row = json.loads(line)
        except ValueError:
            if n + 1 < len(lines):
                sys.exit(f"{journal}: line {n + 1} is no JSON: nothing was changed")
            continue  # the last line of a run that was cut
        if row.get("type") == "started":
            labels[row.get("agentId")] = str(row.get("label") or "").split(" ")[0]
        task = keys.get(labels.get(row.get("agentId")))
        if row.get("type") == "result" and task:
            value = row.get("result")
            value = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            store.write_file(_path(folder, "answers", task), value)


def answers(folder, tasks, check):
    """({key: its answer, None for a task that failed}, {key: why it waits}). check(task, value, last) says what the
    schema cannot: "" or the fault. A refused answer is asked again once (last: this is that answer), then the task
    failed."""
    held, waits = {}, {}
    for task in tasks:
        file = _path(folder, "answers", task)
        if not os.path.isfile(file):
            waits[task.key] = ""
            continue
        with open(file, encoding="utf-8-sig") as f:
            raw = f.read()
        last = os.path.isfile(file + ".refused")
        try:
            value = json.loads(raw)
            why = "" if value is None else fault(value, task.schema) or check(task, value, last)
        except ValueError as problem:
            value, why = None, f"it is no JSON ({problem})"
        if not why:
            held[task.key] = value
        elif last:
            print(f"{task.key}: refused twice, given up: {why}")
            held[task.key] = None
        else:
            os.replace(file, file + ".refused")
            waits[task.key] = why
    return held, waits
