"""The person's settings in job-search.env: every key the plugin reads, declared once in the tables below.

    settings.py show                  each setting with its value; "(default)" where the file says nothing
    settings.py set KEY=value ...     checks each value, then writes them; the file's other lines stay as they are

Example: settings.py set LETTERS=never APPLY_FITS=high. In code: settings.value(env, "LETTERS") is "never", and
settings.words(env, "PLACES") a list. A value that is not one of its key's ends the command with a line that names it.
A new person's file is made from the same tables (init_career_folder.py); check_setup.py lists keys no table has.
"""

import argparse
import os
import re
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store  # noqa: E402

ON = "off|on"
NUMBER, NUMBER_OR_NONE, UP_TO_50 = r"\d+", r"\d+|unlimited", r"[0-4]?\d|50"
STEPS = r"((send|free_text|interview)(,(?!$)|$))*"
DAY, TIME, TEXT = r"(\d{4}-\d{2}-\d{2})?", r"([01]?\d|2[0-3]):[0-5]\d", r"(?s).*"
SAID = {  # a pattern in words, where it does not read as one
    NUMBER: "a number",
    NUMBER_OR_NONE: "a number, or unlimited",
    UP_TO_50: "a percent from 0 to 50",
    STEPS: "send, free_text and interview, with commas between, or nothing",
    DAY: "a day, YYYY-MM-DD",
    TIME: "a time, HH:MM",
}

# {group: {key: (default, what it takes, what it means)}}
GROUPS = {
    "Applying": {
        "ASK_FIRST": ("send,free_text", STEPS, "the steps that wait for the person's yes; empty: none does"),
        "APPLY_FITS": ("normal", "normal|high", "which fits are prepared: high alone, or one kind of soft gap too"),
        "LONG_SHOTS_PER_DAY": ("0", NUMBER, "how many fits with two kinds of soft gaps go on a day"),
        "LETTERS": ("asked", "asked|always|never", "a cover letter where a form has a field for it, always, or never"),
        "OPTIONAL_FIELDS": ("off", "off|fill", "fill: gender, demographics and the like come from the profile"),
        "EMAILED_CODES": ("off", ON, "on: Claude reads the code a form mails; a sign-in's code stays the person's"),
        "CALENDAR": ("auto", "auto|self", "auto: Claude books slots and makes the events; self: it only notes the day"),
        "LETTER_TITLE": ("", TEXT, "the headline under the name on a letter that names no CV version"),
        "PHOTO": ("", TEXT, "the picture on the CVs, a file; empty: none"),
    },
    "Searching": {
        "ROLE_TERMS": ("", TEXT, "the job titles searched, with commas; for a search with no terms of its own"),
        "REMOTE_REGIONS": ("", TEXT, "the regions a remote job may hire in. The career record's search scope wins"),
        "PLACES": ("", TEXT, "the cities and countries taken on site or hybrid. The career record's scope wins"),
        "NOT_PLACES": ("", TEXT, "the places ruled out, also inside a country that is taken"),
        "GMAIL_SINCE": ("", DAY, "older job mail is never read"),
        "SEARCH_DAYS": ("weekdays", r"weekdays|daily|none|(mon|tue|wed|thu|fri|sat|sun|,)+", "the days of the run"),
        "SEARCH_TIME": ("19:00", TIME, "the hour of the run"),
    },
    "Screening": {
        "FIT_MODEL": ("sonnet", "sonnet|opus|opus-max", "the model of the full fit check"),
        "WRITER_MODEL": ("opus", "opus|sonnet", "the model that writes letters and free text"),
        "MAX_NEW_PER_RUN": ("30", NUMBER_OR_NONE, "the full fit checks of one run"),
        "AD_STOPS": ("off", ON, "on: an ad that asks a language not spoken, or pays far under AD_PAY_MIN, is left out"),
        "AD_PAY_MIN": ("", TEXT, "the least gross pay a year and its currency (40000 EUR). Private: never printed"),
        "AD_CODE_STOP": ("off", ON, "on: an ad that asks only programming languages not used at work is left out"),
        "AD_TRADE_STOP": ("off", ON, "on: an ad of another trade than software is left out"),
        "VECTOR_GATE": ("off", ON, "on: a title near the ones left out before is left out (vectors.py setup first)"),
        "VECTOR_PROBE": ("5", UP_TO_50, "how many of those in a hundred are read all the same, to measure the gate"),
    },
    "The person, where the profile says it otherwise": {
        "PERSON_NAME": ("", TEXT, "the name on letters and file names; empty: the profile's person.name"),
        "NAME_ON_CV": ("", TEXT, "the name on top of a letter; empty: that name in capitals"),
        "CONTACT_LINE": ("", TEXT, "the line under it; empty: city, phone, mail and LinkedIn of the profile"),
    },
    "Where things are": {
        "JOB_SEARCH_HOME": ("", TEXT, "the main folder; empty: this file's own. Every path starts from it"),
        "CHROME": ("", TEXT, "the program that prints the PDFs; empty: Chrome where it is usually installed"),
        "DASHBOARD_URL": ("", TEXT, "the dashboard's page, written when it is first published"),
        "QUESTIONS_PAGE": ("", TEXT, "the Questions page, written when it is first published"),
        "RECORDS_HOME": ("", TEXT, "where the records live when it is not here: no command writes them here then"),
    },
}
SETTINGS = {key: row for group in GROUPS.values() for key, row in group.items()}
PRIVATE = ("AD_PAY_MIN",)

# Folders and files that a line of the file may put elsewhere. The records themselves are always in apply/ (store.py).
PATHS = {
    "MASTER_RECORD": "career-records/career.json",
    "EMPLOYER_RULES": "career-records/employer-rules.json",
    "CVS_DIR": "CVs",
    "CV_VERSIONS_DIR": "CVs/versions",
    "APPLICATIONS_DIR": "job-applications",
    "LETTERS_DIR": "apply/letters",
    "LETTER_BODIES_DIR": "apply/bodies",
    "POSTINGS_DIR": "apply/postings",
    "PAY_TABLE": "apply/pay-by-city.json",
    "FIT_SETTINGS": "apply/fit-settings.json",
    "SEARCH_RULES": "apply/search-rules.json",
    "USAGE_LOG": "apply/usage-log.jsonl",
    "VECTOR_MODEL_DIR": "",  # empty: in the user's cache folder
}


def tidy(key, value):
    """A value as it is compared: a word or number in small letters with no spaces; a text as it is."""
    return value.strip() if SETTINGS[key][1] == TEXT else "".join(value.lower().split())


def fault(key, value):
    """Why a value is none of its key's; "" when it is one."""
    takes = SETTINGS[key][1]
    if re.fullmatch(takes, value):
        return ""
    return f"{key} takes {SAID.get(takes, takes)}: got {'another text' if key in PRIVATE else repr(value)}"


def value(env, key):
    """A setting in force: the file's, else the default. An empty line is the default too, but for ASK_FIRST, where
    nothing is an answer."""
    default = SETTINGS[key][0]
    if key not in env or not env[key].strip() and key != "ASK_FIRST":
        return default
    held = tidy(key, env[key])
    if fault(key, held):
        sys.exit(f"{env.file}: {fault(key, held)} -> settings.py set {key}=<value>")
    return held


def words(env, key):
    """A setting with commas as a list. Example: ASK_FIRST=send,free_text is ["send", "free_text"]."""
    return [w.strip() for w in value(env, key).split(",") if w.strip()]


def unknown(env):
    """The keys of the person's file that nothing reads."""
    return sorted(set(env.own) - set(SETTINGS) - set(PATHS))


def write(env, pairs):
    """Each (key, value) into the file, over the key's line or at the end. Comments, order and line ends stay."""
    with open(env.file, "rb") as f:
        text = f.read().decode("utf-8")
    end = "\r\n" if "\r\n" in text else "\n"
    for key, held in pairs:
        line = f"{key}={held}"
        text, n = re.subn(rf"(?m)^[ \t]*{key}[ \t]*=[^\r\n]*", lambda m, line=line: line, text)
        if not n:
            text += ("" if not text or text.endswith("\n") else end) + line + end
    store.write_file(env.file, text)


def template():
    """A new person's job-search.env."""
    out = ["# job-search.env: the settings of one person's job search. Names and choices only, never a password.",
           "# Change a line here or with settings.py set KEY=value; settings.py show lists them all."]  # fmt: skip
    for title, group in GROUPS.items():
        out += ["", f"# --- {title} ---"]
        for key, (default, takes, meaning) in group.items():
            choice = f" ({takes})" if re.fullmatch(r"[a-z|-]+", takes) else ""
            out += [f"# {meaning}{choice}", f"{key}={default}"]
    paths = ", ".join(f"{key}={default}" for key, default in PATHS.items() if default)
    out += ["", *textwrap.wrap(f"Only when a folder is not where the plugin puts it: {paths}", 116, initial_indent="# ",
                               subsequent_indent="# ", break_long_words=False)]  # fmt: skip
    return "\n".join(out) + "\n"


def show(env):
    """each setting with its value, and what it means"""
    bad = 0
    for title, group in GROUPS.items():
        print(f"{title}:")
        for key, (default, _, meaning) in group.items():
            own = key in env and (env[key].strip() or key == "ASK_FIRST")
            held = tidy(key, env[key]) if own else default
            wrong = fault(key, held) if own else ""
            bad += bool(wrong)
            shown = "(set)" if key in PRIVATE and held else held
            print(f"  {key}={shown}{'' if own else '  (default)'}  {'NOT VALID: ' + wrong if wrong else meaning}")
    return 1 if bad else 0


def set_all(env, items):
    """write one or more settings; nothing is written when one of them is wrong"""
    pairs = []
    for item in items:
        key, sep, held = item.partition("=")
        key = key.strip().upper()
        if not sep or key not in SETTINGS:
            sys.exit(f"set takes KEY=value, the keys of settings.py show: got {item[:60]!r}")
        held = tidy(key, held)
        if fault(key, held) or "\n" in held:
            sys.exit(fault(key, held) or f"{key} takes one line")
        pairs.append((key, held))
    write(env, pairs)
    print("\n".join(f"set {key}={'(set)' if key in PRIVATE else held}" for key, held in pairs))


def main(argv):
    import jsenv  # it reads PATHS from here

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", help="the job-search.env to use")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    commands.add_parser("show", help=show.__doc__)
    commands.add_parser("set", help=set_all.__doc__).add_argument("items", nargs="+", metavar="KEY=value")
    for p in commands.choices.values():  # --env reads the same before and after the command
        p.add_argument("--env", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    env = jsenv.load(args.env, __file__)
    return show(env) if args.command == "show" else set_all(env, args.items)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
