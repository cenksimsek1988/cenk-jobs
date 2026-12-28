"""The door to the person's profile, which the plugin cenk-base keeps: name, contact, birth date, permissions.

    profilelib.py get person.name | get cenk-jobs form_facts | set person.phone "..." | list | erase <key> | home | path
    profilelib.py create [<folder>] | pin <folder> | full        cenk-base's own commands: its README says more

A value goes from here to a form, never into a chat, a file or a letter that did not ask for it. Settings of the topic
cenk-jobs are named in setting-keys/cenk-jobs.json; cenk-settings.json in the job-search folder wins over the profile.
In code: load(env) is {data, exists, error, ...}, person(env) what a letter's head needs.
"""

import importlib.util
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv

KEYS = str(jsenv.SCRIPTS.parent / "setting-keys")
MISSING = (
    "cenk-base cannot be used, so the person's profile cannot be read: install or update that plugin, then start a "
    "new session. A command outside the Bash tool lacks CENK_BASE, the folder it is in."
)


def _base():
    """cenk-base's lib/profile.py as a module; None when it is not there or too old."""
    path = os.path.join(os.environ.get("CENK_BASE", "").strip(), "lib", "profile.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("cenk_profile", path)  # Python has a module "profile" of its own
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:  # noqa: BLE001 - whatever is wrong with it, the answer is MISSING
        return None
    return module if hasattr(module, "read_setting") else None


base = _base()


class NoBase(Exception):
    """Raised as ProfileError where there is no cenk-base."""

    code = 1


ProfileError = base.ProfileError if base else NoBase
ABSENT = base.ABSENT if base else object()


def _need():
    if not base:
        raise ProfileError(MISSING)
    return base


def load(env=None):
    """{data, exists, error, path, suggested ...}, and folder: the job-search folder, whose settings come first."""
    folder = env.home if env is not None else None
    held = base.load() if base else {"exists": False, "data": {}, "error": None, "path": None, "no_base": True}
    return {**held, "folder": folder}


def missing_message(profile):
    return MISSING if profile.get("no_base") else _need().missing_message(profile)


def get(key, env=None):
    return _need().get(key)


def set_value(key, value, old=ABSENT, env=None):
    """Write one value. old: what it must hold now, else ProfileError with code 3."""
    return _need().set_value(key, value, old)


def setting(profile, topic, key):
    """A setting in force. Example: setting(load(env), "cenk-jobs", "draft_answers") is True."""
    return _need().read_setting(profile, topic, key, [KEYS], profile.get("folder"))


def form_facts(profile):
    """The guarded items (birth date, address ...) the person lets forms ask the profile for."""
    try:
        return list(setting(profile, "cenk-jobs", "form_facts"))
    except ProfileError:
        return []


def contact(profile):
    """How a form may reach the person: {"preferred": channel, "values": {channel: address}}, allowed channels only."""
    values = {c: setting(profile, "contact", c) for c in setting(profile, "contact", "allowed_channels")}
    values = {channel: str(value) for channel, value in values.items() if value}
    preferred = setting(profile, "contact", "preferred_channel")
    return {"preferred": preferred if preferred in values else "", "values": values}


def person(env):
    """{name, first, name_on_cv, contact_line} for letters and briefs: the settings of those names, else the profile."""
    own = (load(env)["data"] or {}).get("person") or {}
    name = env.get("PERSON_NAME") or str(own.get("name") or "").strip()
    return {
        "name": name,
        "first": (name.split() or [""])[0],
        "name_on_cv": env.get("NAME_ON_CV") or name.upper(),
        "contact_line": env.get("CONTACT_LINE") or _contact_line(own),
    }


def _contact_line(own):
    """Example: "Rome · +39 06 555 0100 · jane@example.com · linkedin.com/in/jane-doe". Never the home address."""
    where = own.get("location")
    city = where.get("city") if isinstance(where, dict) else str(where or "").split(",")[0].strip()
    linkedin = re.sub(r"^https?://(www\.)?", "", str((own.get("links") or {}).get("linkedin") or "")).rstrip("/")
    return " · ".join(str(x) for x in (city, own.get("phone"), own.get("email"), linkedin) if x)


def as_json(text):
    """Example: Jane Doe is "Jane Doe", and 3, true and ["a"] stay what they are."""
    if text == "-":  # the value comes on stdin
        return text
    try:
        json.loads(text)
        return text
    except ValueError:
        return json.dumps(text)


def main(argv):
    """cenk-base's commands, with this plugin's setting names and the job-search folder."""
    if not argv or "--help" in argv[:2]:
        print(__doc__.strip())
        return
    explicit = None
    if "--env" in argv:
        at = argv.index("--env")
        explicit, argv = (argv[at + 1 : at + 2] or [None])[0], argv[:at] + argv[at + 2 :]
    if argv[0] == "set" and len(argv) > 2:  # cenk-base takes JSON: a plain word or sentence is a text
        argv = [*argv[:2], as_json(argv[2]), *argv[3:]]
    try:
        folder = jsenv.load(explicit, __file__).home
    except SystemExit:
        folder = None  # before setup there is no job-search folder: the profile alone
    _need().main(argv, key_dirs=[KEYS], folder=folder)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.stdin.reconfigure(encoding="utf-8")
    try:
        main(sys.argv[1:])
    except ProfileError as fault:
        print(fault, file=sys.stderr)
        sys.exit(fault.code)
