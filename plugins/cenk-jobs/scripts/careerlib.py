"""The old name of career.py, for the scripts not yet moved to it; it goes with the last of them.

build gives a part as {key: value}, with the pay rules where the old workflow compares pay itself; "facts" is the
review part now."""

import sys

import career
import profilelib
from career import answers_given, record  # noqa: F401


class PartsError(Exception):
    """Never raised any more: the parts are the plugin's own."""


def schema_of(data):
    if (data.get("meta") or {}).get("schema", 1) != 1:
        sys.exit("the career record is not in the shape this plugin reads")


def load(env):
    return env


def build(env, name, data, profile):
    view = career.view(env, "review" if name == "facts" else name, data, profile)
    if "form_answers" in view:
        view["form_answers"] = answers_given(data)
    if name not in ("screen", "letter"):
        pay = (data.get("preferences") or {}).get("pay") or {}
        open_ = {k: {**v, "private": False} if isinstance(v, dict) else v for k, v in pay.items() if k != "private"}
        view["preferences"] = {**view.get("preferences", {}), "pay": career.settled(open_)}
    return view, "" if profile["exists"] else profilelib.missing_message(profile)


def text_of(view):
    return "\n".join(line for key, value in view.items() for line in career.lines(key, value)) + "\n"
