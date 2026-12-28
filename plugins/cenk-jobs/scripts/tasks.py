"""What a run asks of agents, as data: a task is a prompt and the shape of its answer. No rule is here.

One folder holds a run's tasks for any session:
    tasks/<key>.md       the whole task as one file, for a session that hands files to its own agents (the cloud)
    run.js               the same tasks for the Workflow tool: workflows/run-tasks.js with them written in
    answers/<key>.json   each answer; the word null gives a task up
A prompt is a file of prompts/ with {slots}. What an ad says goes into it between tags nobody outside can know."""

import contextlib
import json
import os
import pathlib
import re
import secrets
import shutil
import typing

import store

PLUGIN = pathlib.Path(__file__).resolve().parent.parent
NO_WEB, WEB = "cenk-jobs:judge", "cenk-jobs:researcher"  # agents/*.md
LONGEST = 14_000  # characters of one text from outside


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
    """Texts from outside, {id: text}, each between tags with a word made up now, so that no text can close its own tag
    or open another's. Headings lose their signs, and a very long text its end."""
    word, out = secrets.token_hex(4), []
    for name, text in blocks.items():
        text = re.sub(r"(?m)^[ \t]*(?:#+[ \t]*|={3,}|-{3,})", "", text).strip()[:LONGEST]
        out.append(f'<ad-{word} id="{name}">\n{text}\n</ad-{word}>')
    return "\n\n".join(out)


# --- the shape of an answer ---


KINDS = {str: {"type": "string"}, bool: {"type": "boolean"}, float: {"type": "number"}}


def obj(**keys):
    """The JSON schema of an object, from a kind for each key: str, bool, float, a tuple of the words it may be, a list
    of one kind, or another obj. A key that ends in _ may be missing.
    Example: obj(id=str, held=("yes", "no"), quotes=[str], why_=str)."""
    properties = {key.removesuffix("_"): _schema(kind) for key, kind in keys.items()}
    return {"type": "object", "properties": properties, "required": [key for key in keys if not key.endswith("_")]}


def _schema(kind):
    if isinstance(kind, dict):
        return kind
    if isinstance(kind, list):
        return {"type": "array", "items": _schema(kind[0])}
    if isinstance(kind, tuple):
        return {"type": "string", "enum": list(kind)}
    return KINDS[kind]


TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float)}


def fault(value, schema, at="the answer"):
    """Why a value does not fit a schema of obj(), "" when it does."""
    kind = schema["type"]
    if not isinstance(value, TYPES[kind]) or kind == "number" and isinstance(value, bool):
        return f"{at} is no {kind}"
    if value not in schema.get("enum", [value]):
        return f"{at} is {value[:40]!r}, none of {', '.join(schema['enum'])}"
    parts = []
    if kind == "array":
        parts = [(item, schema["items"], f"{at}[{n}]") for n, item in enumerate(value)]
    if kind == "object":
        missing = [key for key in schema["required"] if key not in value]
        if missing:
            return f"{at} has no {missing[0]!r}"
        parts = [(value[key], part, f"{at}.{key}") for key, part in schema["properties"].items() if key in value]
    return next(filter(None, (fault(*part) for part in parts)), "")


# --- the files ---


def _path(folder, kind, task):
    return os.path.join(folder, kind, task.key + (".md" if kind == "tasks" else ".json"))


def as_file(folder, task):
    """A task as one whole file, for an agent that has only general tools."""
    web = "" if task.agent == WEB else "Use no web tool and open no other file: everything you need is above. "
    answer = os.path.abspath(_path(folder, "answers", task)).replace(os.sep, "/")
    return (
        f"# {task.key} (model: {task.model}, {task.effort} effort)\n\n{task.prompt}\n\n# Your answer\n\n"
        f"{web}Write one JSON value and nothing else to {answer} with the Write tool. Its JSON schema:\n\n"
        f"{json.dumps(task.schema)}\n"
    )


def write(folder, tasks):
    """The files of the tasks that wait, and of no other."""
    clear(folder)
    os.makedirs(os.path.join(folder, "answers"), exist_ok=True)
    for task in tasks:
        store.write_file(_path(folder, "tasks", task), as_file(folder, task))
    script = (PLUGIN / "workflows" / "run-tasks.js").read_text(encoding="utf-8")
    data = json.dumps([task._asdict() for task in tasks])
    store.write_file(os.path.join(folder, "run.js"), script.replace("args.tasks", data, 1))


def clear(folder):
    """The task files gone: they hold the person's facts."""
    shutil.rmtree(os.path.join(folder, "tasks"), ignore_errors=True)
    store.remove(os.path.join(folder, "run.js"))


def take_journal(folder, tasks, journal):
    """The answers of a Workflow run, out of its journal into the answers folder. A task's agent is the one whose label
    starts with the task's key."""
    by_key, by_agent = {task.key: task for task in tasks}, {}
    for row in _rows(journal):
        agent = row.get("agentId")
        if row.get("type") == "started":
            by_agent[agent] = by_key.get(str(row.get("label")).split(" ")[0])
        elif row.get("type") == "result" and by_agent.get(agent):
            store.write_file(_path(folder, "answers", by_agent[agent]), json.dumps(row.get("result")))


def _rows(journal):
    """The journal's lines; one that a stop cut short is passed over."""
    with open(journal, encoding="utf-8-sig") as f:
        for line in f:
            with contextlib.suppress(ValueError):
                yield json.loads(line)


def answers(folder, tasks):
    """({key: its answer}, [the tasks nobody answered yet]). An answer in another shape than asked is None, as the word
    null is: what it was about waits for the next run."""
    held, waiting = {}, []
    for task in tasks:
        file = _path(folder, "answers", task)
        if not os.path.isfile(file):
            waiting.append(task)
            continue
        with open(file, encoding="utf-8-sig") as f:
            text = f.read()
        try:
            value = json.loads(text)
            why = "" if value is None else fault(value, task.schema)
        except ValueError as problem:
            value, why = None, f"it is no JSON ({problem})"
        if why:
            print(f"{task.key}: its answer cannot be used: {why}")
        held[task.key] = None if why else value
    return held, waiting
