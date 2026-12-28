"""What an agent reads of the person: one part of their career record as plain lines, one item a line.

    card.text(env, "fit")     # "skills > levels: Java: 9 years" ...

The parts are careerlib.py's (templates/career-parts.json): fit, form, letter, review. No pay figure is ever in one: the
code compares and fills in pay itself."""

import sys

import careerlib
import profilelib
from privacy import no_pay

LIMIT = {"fit": 10_000, "form": 15_000, "letter": 25_000, "review": 32_000}  # characters
FIRST = ("person", "profile", "preferences", "skills")  # what a reader must not miss


def lines(value, path=""):
    """A JSON value as lines, each with the keys that lead to it. Example: {"skills": {"Java": "9 years"}} is
    "skills > Java: 9 years"; a list of plain values is one line, and so is an object in a list."""
    if isinstance(value, dict) and path.count(" > ") < 3:
        return [line for key, inner in value.items() for line in lines(inner, f"{path} > {key}" if path else str(key))]
    if isinstance(value, list) and any(isinstance(x, (dict, list)) for x in value):
        return [line for inner in value for line in lines(_flat(inner), path)]
    return [f"{path}: {_flat(value)}"] if value not in (None, "", [], {}) else []


def _flat(value):
    if isinstance(value, dict):
        return "; ".join(f"{k} {_flat(v)}" for k, v in value.items() if v not in (None, "", [], {}))
    return ", ".join(_flat(v) for v in value) if isinstance(value, list) else " ".join(str(value).split())


def text(env, part):
    view, note = careerlib.build(careerlib.load(env), part, careerlib.record(env), profilelib.load(env))
    if note:
        print(note, file=sys.stderr)
    view.pop("_about", None)
    (view.get("preferences") or {}).pop("pay", None)
    ordered = {**{key: view[key] for key in FIRST if key in view}, **view}
    out = "\n".join(no_pay(line) for line in lines(ordered))
    if len(out) > LIMIT[part]:
        print(f"the {part} part of the career record is {len(out)} characters, {LIMIT[part]} is its size: shorten it "
              "(career-parts.json)", file=sys.stderr)  # fmt: skip
    return out
