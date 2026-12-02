"""cenk-jobs' door to the person's profile. The profile and its lookup belong to the base plugin cenk-base: this file
loads its lib/profile.py by path from CENK_BASE (set by cenk-base's SessionStart hook for Bash tool commands; the
standard library has a module named profile) and adds only what cenk-jobs needs: its settings, a job-search.env
PROFILE line of an old install, and move_to_profile.py's backups.

Settings (0.88.0, cenk-base 0.3.0 or later): every read goes through cenk-base's strict get with cenk-jobs' key list
(setting-keys/cenk-jobs.json: draft_answers, form_facts) and the job-search folder named, so the folder's
cenk-settings.json wins over the profile. The topics read: cenk-jobs, contact (preferred_channel, allowed_channels, an
address for each channel) and consent (required_to_apply; consent.optional is never read: an optional box stays off).
A write of a setting says where it applies: --common (the profile, every cenk plugin) or --here (this job-search
folder only). Example: profilelib.py set settings.cenk-jobs.draft_answers true --common --yes. A cenk-base older than
0.3.0 has no key list: each read gives what cenk-jobs did before 0.88.0 (settings.cenk-jobs, then settings.common, as
they are; the profile's email and phone; the required consent ticked), and check_setup.py names the update.

Lookup (cenk-base's, first match wins): CENK_HOME; cenk/profile.json in a Google Drive "My Drive" folder; cenk/ in the
Claude config folder; then old places, read with a note to move: CENK_PROFILE (a PROFILE line in job-search.env counts
as it, when CENK_PROFILE is unset), the workbench setting profile_path, claude/profile.json in "My Drive", then in the
Claude config folder. Set and erase refuse an old place; create copies it to the cenk folder.

python -I profilelib.py [--env <job-search.env>] <command>
  the commands of cenk-base's lib/profile.py, with cenk-jobs' key list and the job-search folder passed on: home |
  path | get <topic> <key> | get <key> | list [<topic>] [--json] [--permissions] |
  set <key> <value|-> [--old <value>] [--yes] [--here|--common] | erase <key> [--yes] [--here|--common] |
  full [--off] [--yes] [--here|--common] | create [<folder>] | pin <folder> [--yes]
  Example: profilelib.py get cenk-jobs form_facts (birth_date, address; none for no item)
  After erase it also lists the backups move_to_profile.py --remove-old left, which may still hold the value.
  Also, cenk-jobs' own: coordinator: the path of cenk-base's shared coordinator rules (cenk-base 0.2.0 or later);
  exit 1 when missing.
Exit: cenk-base's (0 done, 1 refused, 2 bad arguments, 3 the file holds another value than --old says); 1 when
cenk-base is not found.
"""
import copy
import glob
import importlib.util
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsenv  # noqa: E402

PLUGIN = "cenk-jobs"
# The guarded items a form may answer from the profile only when the person lists them in the setting form_facts
# (its key list's allowed words; default none). ID numbers, passwords and card numbers: never, and no key.
FORM_FACTS = ("birth_date", "address", "references", "criminal_record", "relatives", "health")
KEYS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "setting-keys")
STRICT = ("read_setting", "settings_report")  # cenk-base 0.3.0: key lists, the strict get, the folder's layer
# The topics and keys cenk-jobs reads, as they read with a cenk-base older than 0.3.0 (no key list): the behaviour
# before 0.88.0, so nothing breaks until it is updated. The cenk-jobs topic reads its stored value as before.
CHANNELS = ("email", "phone", "teams", "whatsapp", "linkedin")
BEFORE = {("cenk-jobs", "draft_answers"): False, ("cenk-jobs", "form_facts"): [],
          ("contact", "preferred_channel"): "email", ("contact", "allowed_channels"): ["email", "phone"],
          ("consent", "required_to_apply"): True}
MISSING = ("cenk-base is not loaded (CENK_BASE is not set or has no lib/profile.py): cenk-jobs cannot read the "
           "person's profile. Either cenk-base is not installed or enabled (a plain plugin update does not install "
           "it: run `claude plugin install cenk-jobs@cenk`, or cenk-jobs@<its marketplace>, again), or this session "
           "started before it was (start a new one), or the command ran outside the Bash tool (PowerShell does not "
           "get CENK_BASE: use Git Bash).")


USED = ("ProfileError", "ABSENT", "FORBIDDEN", "same", "text_of", "cloud_note", "move_message", "missing_message",
        "locate", "load", "get", "set_value", "setting", "main")


def load_base():
    """cenk-base's lib/profile.py as a module, or None; a base that fails to load or lacks a name cenk-jobs uses adds
    the cause to MISSING, so check_setup.py still reports it."""
    global MISSING
    folder = os.environ.get("CENK_BASE", "").strip()
    path = os.path.join(folder, "lib", "profile.py") if folder else ""
    if not path or not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location("cenk_profile", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        lacking = [name for name in USED if not hasattr(module, name)]
        if lacking:
            raise ImportError(f"no {', '.join(lacking)}: update cenk-base")
    except Exception as problem:  # noqa: BLE001 - any failure means no usable base; the cause is reported
        MISSING = f"{path} cannot be used ({problem}). " + MISSING
        return None
    return module


base = load_base()

if base:
    ProfileError, ABSENT, FORBIDDEN = base.ProfileError, base.ABSENT, base.FORBIDDEN
    same, text_of, cloud_note, move_message = base.same, base.text_of, base.cloud_note, base.move_message
else:
    class ProfileError(Exception):
        def __init__(self, message, code):
            super().__init__(message)
            self.code = code
    ABSENT = object()
    FORBIDDEN = {"__proto__", "constructor", "prototype"}

    # cenk-base's names with no base: need() raises ProfileError(MISSING) (0.81.0: an AttributeError)
    def same(a, b):
        return need()

    def text_of(value):
        return need()

    def cloud_note(path):
        return need()

    def move_message(profile):
        return need()


def need():
    if not base:
        raise ProfileError(MISSING, 1)
    return base


def coordinator_rules():
    """The path of cenk-base's shared coordinator rules (references/coordinator.md, from cenk-base 0.2.0)."""
    need()
    path = os.path.join(os.environ["CENK_BASE"].strip(), "references", "coordinator.md")
    if not os.path.isfile(path):
        raise ProfileError(f"{path} is missing: cenk-jobs' coordinator needs cenk-base 0.2.0 or later. Run "
                           "`claude plugin update cenk-base@cenk` (or cenk-base@<its marketplace>), then start a "
                           "new session.", 1)
    return path


def old_profile_line(env):
    """A PROFILE line in job-search.env (before 0.36.0) is read as cenk-base's old place CENK_PROFILE: found only when
    the cenk folder holds no profile, with a note to move it."""
    if env is not None and env.get("PROFILE") and not os.environ.get("CENK_PROFILE", "").strip():
        os.environ["CENK_PROFILE"] = env.path("PROFILE")


def locate(env=None, **where):
    old_profile_line(env)
    return need().locate(**where)


def load(env=None, **where):
    """cenk-base's load: {home, path, scope, old, suggested, exists, data, error}, and folder: the job-search folder
    (env's main folder, None without env), whose cenk-settings.json the settings read first. Without cenk-base: no
    profile, and missing_message says why."""
    folder = env.home if env is not None else None
    if not base:
        return {"home": None, "path": None, "scope": None, "old": False, "suggested": None, "exists": False,
                "data": {}, "error": None, "no_base": True, "folder": folder}
    old_profile_line(env)
    return dict(base.load(**where), folder=folder)


def missing_message(profile):
    return MISSING if profile.get("no_base") else need().missing_message(profile)


def get(key, env=None, **where):
    old_profile_line(env)
    return need().get(key, **where)


def set_value(key, value, old=ABSENT, env=None, yes=False, **where):
    old_profile_line(env)
    return need().set_value(key, value, old, yes, **where)


def strict():
    """Whether the cenk-base in use has key lists and the strict get (0.3.0 or later)."""
    return bool(base) and all(hasattr(base, name) for name in STRICT)


def setting(profile, topic, key):
    """A setting's value in force: a bool, a word, a list of words, a text, or None (a text not set). profile: load()'s
    answer (its folder: the job-search folder, whose cenk-settings.json wins). cenk-base 0.3.0 or later: its strict
    get with cenk-jobs' key list (ProfileError: code 2 a key no list names, code 1 a held value the key does not
    take, a file that cannot be read). Older, or none: what cenk-jobs read before 0.88.0 (BEFORE; the cenk-jobs
    topic's stored value as it is: "yes" is true, a comma list a list). Example: setting(p, "cenk-jobs",
    "draft_answers") -> True."""
    if strict():
        return base.read_setting(profile, topic, key, [KEYS_DIR], profile.get("folder"))
    if (topic, key) not in BEFORE:
        raise ProfileError(f'No key "{key}" in the topic {topic} that cenk-jobs reads.', 2)
    value = base.setting(profile, key, None, topic) if base and topic == PLUGIN else None
    if value is None:
        return copy.deepcopy(BEFORE[(topic, key)])
    if key == "draft_answers":
        return value is True or str(value).strip().lower() in ("yes", "true")
    names = value if isinstance(value, list) else re.split(r"\s*,\s*", str(value).strip())
    return [str(n).strip() for n in names if str(n).strip() in FORM_FACTS]


def form_facts(profile):
    """The guarded items the setting form_facts lets forms answer: [] when it is unset, or when it holds a value its
    key does not take (an ID number never is one: check_setup.py names it)."""
    try:
        return list(setting(profile, PLUGIN, "form_facts"))
    except ProfileError:
        return []


def settings_report(profile):
    """cenk-base's settings_report for cenk-jobs (its key list, the job-search folder): {layers, rows, problems,
    notes}; None with a cenk-base older than 0.3.0. ProfileError for a broken key list or a file that cannot be
    read."""
    return base.settings_report(profile, [KEYS_DIR], profile.get("folder")) if strict() else None


def contact(profile):
    """How a form may reach the person, for the applier's brief: {"preferred": <channel>, "values": {channel:
    address}}, only the allowed channels (contact.allowed_channels) that hold an address (contact.<channel>: the
    folder's, else the profile's setting, else its fact person.*). The preferred channel only when it is allowed.
    Before cenk-base 0.3.0: the profile's email and phone, as before 0.88.0. ProfileError as setting's."""
    allowed = setting(profile, "contact", "allowed_channels")
    preferred = setting(profile, "contact", "preferred_channel")
    own = (profile.get("data") or {}).get("person")
    own = own if isinstance(own, dict) else {}
    values = {}
    for channel in allowed:
        value = setting(profile, "contact", channel) if strict() else own.get(channel)
        if value:
            values[channel] = str(value)
    return {"preferred": preferred if preferred in values else "", "values": values}


NAME_LINES = ("PERSON_NAME", "NAME_ON_CV", "CONTACT_LINE")


def person(env):
    """The person's name facts for letters, CV and letter file names, form briefs and usage-report redaction:
    {name, first, name_on_cv, contact_line}. A job-search.env line overrides (PERSON_NAME, NAME_ON_CV, CONTACT_LINE),
    for a person who wants another one; else the profile: person.name, that name in capitals, and the contact line
    "<city> · <phone> · <email> · <LinkedIn>" (person.location, phone, email, links.linkedin; never the home address).
    Example: "Rome · +39 06 0000 0000 · jane@example.com · linkedin.com/in/jane-doe". The profile is read only when a
    line is missing; without cenk-base its facts stay empty."""
    own = {}
    if not all(env.get(k) for k in NAME_LINES):
        data = load(env).get("data") or {}
        own = data.get("person") if isinstance(data.get("person"), dict) else {}
    name = env.get("PERSON_NAME") or str(own.get("name") or "").strip()
    return {"name": name, "first": (name.split() or [""])[0], "name_on_cv": env.get("NAME_ON_CV") or name.upper(),
            "contact_line": env.get("CONTACT_LINE") or contact_line(own)}


def identity(env):
    """(names, contact lines): every spelling of the person's name and contact, job-search.env's lines and the
    profile's facts together, for a masker. Redaction reads this, never person(): the two may differ ("Jane Doe" in
    job-search.env, "Jane A. Doe" in the profile), and a mask must cover every spelling where a letter shows one."""
    data = load(env).get("data") or {}
    own = data.get("person") if isinstance(data.get("person"), dict) else {}
    names = sorted({n for n in (env.get("PERSON_NAME"), env.get("NAME_ON_CV"), str(own.get("name") or "").strip())
                    if n})
    return names, sorted({c for c in (env.get("CONTACT_LINE"), contact_line(own)) if c})


def contact_line(own):
    """The letters' contact line from the profile's person facts (see person)."""
    where = own.get("location")
    city = where.get("city") if isinstance(where, dict) else str(where or "").split(",")[0].strip()
    links = own.get("links") if isinstance(own.get("links"), dict) else {}
    linkedin = re.sub(r"^https?://(www\.)?", "", str(links.get("linkedin") or "")).rstrip("/")
    return " · ".join(str(x) for x in (city, own.get("phone"), own.get("email"), linkedin) if x)


def move_backups(env):
    """The backups move_to_profile.py --remove-old left beside the old records: they may still hold an erased value."""
    if env is None:
        return []
    sources = [env.path("MASTER_RECORD")] if env.get("MASTER_RECORD") else []
    sources.append(env.path("PERSONAL_RECORD") if env.get("PERSONAL_RECORD")
                   else os.path.join(env.home, "career-records", "personal.json"))
    return sorted(p for s in sources for p in glob.glob(glob.escape(s) + ".before-move-*.json"))


def env_of(argv):
    """The job-search.env from --env (removed from argv), else the one jsenv finds, else None."""
    if "--env" in argv:
        i = argv.index("--env")
        if i + 1 >= len(argv):
            raise ProfileError("--env needs a path.", 2)
        explicit = argv[i + 1]
        del argv[i:i + 2]
        return jsenv.load(explicit)
    try:
        return jsenv.load(None, __file__)
    except SystemExit:
        return None


def main(argv):
    argv = list(argv)
    if argv == ["coordinator"]:  # before env_of: a broken job-search.env must not hide a missing cenk-base
        print(coordinator_rules())
        return
    env = env_of(argv)
    if argv == ["coordinator"]:
        print(coordinator_rules())
        return
    old_profile_line(env)
    if strict():  # cenk-jobs' key list and the job-search folder: a setting's write names --common or --here
        base.main(argv, key_dirs=[KEYS_DIR], folder=env.home if env is not None else None)
    else:
        need().main(argv)
    if argv[:1] == ["create"] and env is not None and env.get("PROFILE"):
        print(f"Remove the PROFILE line from {env.file} after the person's yes: cenk-jobs no longer reads it, and "
              "CENK_PROFILE above means that line.")
    backups = move_backups(env) if argv[:1] == ["erase"] else []
    if backups:
        print("These backups from move_to_profile.py may still hold the value; after the person's yes, delete them:")
        for backup in backups:
            print(f"  {backup}")


if __name__ == "__main__":
    import cli  # --help: this docstring, as every script's (0.83.0: cenk-base's usage line, exit 2)
    cli.helped(__doc__, __file__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    try:
        main(sys.argv[1:])
    except ProfileError as e:
        print(e, file=sys.stderr)
        sys.exit(e.code)
