"""The person's cost choices in job-search.env: one key per choice, asked at setup, changed any time by saying so.

    choices.py show                 every choice with its value, and "(default)" where the file sets none
    choices.py set KEY=value ...    checks each value and writes it into job-search.env (setup and the person's word)
    choices.py suggest pro|max5|max20|other
                                    the defaults setup proposes for that plan; never written without the person's yes
    choices.py fit                  the languages and platforms the person has worked in
    choices.py fit --set work_languages=Java,Kotlin
                                    the main programming languages (and platforms, such as Android) the person has
                                    used at work, into the fit settings file (made when missing); a role in none of
                                    them is a skip (other_language). Empty clears it

Keys (default first):
    WRITER_MODEL    opus | sonnet            letters and free text by Opus, or by the cheaper model with its review
    EMPLOYER_CHECK  cheap | free             the cheap model check where the free lookup cannot decide, or none
    APPLY           auto | list              fill and send, or only a list of fitting jobs with links
    APPLY_FITS      normal | high            auto-send high and normal fits (at most one kind of soft gap), or only
                                             high (none)
    LONG_SHOTS_PER_DAY 0 | <n>               long-shots (two kinds of soft gaps) auto-sent a day, after the high and
                                             normal ones; 0: none, they stay listed for the person
    WEAK_PER_DAY    0 | <n>                  weak fits (three or more kinds of soft gaps) auto-sent a day, after the
                                             long-shots; 0: none, listed for the person
    FIT_MODEL       sonnet | opus | opus-max the fit check's model: Sonnet, Opus at medium effort, which reads the
                                             requirements closer, or Opus at max effort
    LETTERS         asked | always | never   a letter where the form shows a cover-letter field (an optional one
                                             too), also where a file field takes one, or never; a form not read
                                             (Easy Apply) gets one only once open and showing a field; with
                                             always the funnel prepares one for another unread form of an open
                                             posting with an apply link, never for Easy Apply
    EMAILED_CODES   off | on                 on: the session reads an application's emailed code or confirmation
                                             link in Gmail (the form just submitted, its own sender, 15 minutes);
                                             sign-in and sign-up codes, CAPTCHAs and passwords stay the person's
    OPTIONAL_FIELDS off | fill               fill: salutation, gender, demographics and EEO from the profile; off:
                                             blank, or "prefer not to say" where required. Mail opt-ins stay off
    VECTOR_GATE     off | on                 on: the search leaves out titles by meaning, against what was
                                             read before (vectors.py, 0.125.0); needs vectors.py setup once a
                                             computer; without it the search runs as with off, with one line
    VECTOR_PROBE    5 | <0-50>               the percent of those that go on all the same, to measure the gate's error
    AD_STOPS        off | on                 on: an ad that asks a spoken language the records do not list, or states
                                             a pay under three quarters of AD_PAY_MIN (job-search.env's own line,
                                             private: no command shows it), goes to no model stage (rules.py)
    AD_TRADE_STOP   off | on                 on: the same for an ad of another trade than software: its title names
                                             one, or two of its must and duty lines (rules.py)
    ASK_FIRST       send,free_text           the steps that wait for the person (send, free_text, interview);
                                             empty: all alone. Without the key: free_text, and send when
                                             APPLY_MODE=review (what a folder from before 0.35.0 did)
    CALENDAR        auto | self              Claude books slots and keeps the calendar, or only records the date
    MAX_NEW_PER_RUN 30 | <n> | unlimited     postings one run's full fit check takes (0.89.0: the cheap stages see all)
    PREP_ONLY_FROM  90 | <1-100> | off       from this share of the week's plan limit on (in percent) search, screening,
                                             applying and tuning stop and interview preparation goes on (0.104.0,
                                             run.py limit); off: never
    SESSION_MODEL   sonnet | opus | haiku | (empty)   the model new sub-sessions start with; empty: sonnet
                                             (an essays round always takes the main session's model)
Essays (`show` names it): "auto" is ASK_FIRST without free_text, "ask" with it; no key of its own.
Example: `choices.py set APPLY_FITS=high LETTERS=never` writes both lines, each replacing the key's old line.
Add --env <job-search.env> anywhere to pick the env file.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jsenv  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

STEPS = ("send", "free_text", "interview")
KEYS = {
    "WRITER_MODEL": (("opus", "sonnet"), "opus"),
    "EMPLOYER_CHECK": (("cheap", "free"), "cheap"),
    "APPLY": (("auto", "list"), "auto"),
    "APPLY_FITS": (("normal", "high"), "normal"),
    "LETTERS": (("asked", "always", "never"), "asked"),
    "ASK_FIRST": (None, "send,free_text"),
    "CALENDAR": (("auto", "self"), "auto"),
    "MAX_NEW_PER_RUN": (None, "30"),
    "PREP_ONLY_FROM": (None, "90"),
    "LONG_SHOTS_PER_DAY": (None, "0"),
    "WEAK_PER_DAY": (None, "0"),
    "SESSION_MODEL": (("sonnet", "opus", "haiku", ""), "sonnet"),
    "FIT_MODEL": (("sonnet", "opus", "opus-max"), "sonnet"),
    "EMAILED_CODES": (("off", "on"), "off"),
    "OPTIONAL_FIELDS": (("off", "fill"), "off"),
    "VECTOR_GATE": (("off", "on"), "off"),
    "VECTOR_PROBE": (None, "5"),
    "AD_STOPS": (("off", "on"), "off"),
    "AD_TRADE_STOP": (("off", "on"), "off"),
}
def problem(key, value):
    """Why a value is not valid for the key, or None."""
    allowed, _ = KEYS[key]
    if allowed:
        return None if value in allowed else f"{key} is one of {', '.join(allowed)}: got {value!r}"
    if key == "ASK_FIRST":
        bad = [s for s in value.split(",") if s.strip() and s.strip() not in STEPS]
        return f"ASK_FIRST takes {', '.join(STEPS)}, comma-separated: got {', '.join(bad)}" if bad else None
    # Decimal digits only (0.89.0): isdigit() also takes a superscript such as "²", which int() refuses (a traceback).
    if key in ("LONG_SHOTS_PER_DAY", "WEAK_PER_DAY"):
        return None if value.isdecimal() else f"{key} is a number: got {value!r}"
    if key == "PREP_ONLY_FROM":
        return None if value == "off" or value.isdecimal() and 1 <= int(value) <= 100 else \
            f"PREP_ONLY_FROM is a percent from 1 to 100, or off: got {value!r}"
    if key == "VECTOR_PROBE":
        return None if value.isdecimal() and int(value) <= 50 else \
            f"VECTOR_PROBE is a percent from 0 to 50: got {value!r}"
    return None if value == "unlimited" or value.isdecimal() else \
        f"MAX_NEW_PER_RUN is a number or unlimited: got {value!r}"


def value(env, key):
    """(value, from_file): the file's value, else the default. ASK_FIRST without its key follows APPLY_MODE. A file's
    value that is not one of the key's is one line naming the file and the fix, exit 1. Example: "APPLY=list  # for
    now" -> "APPLY in <env file> is one of auto, list: got 'list#fornow': choices.py set APPLY=<value>"."""
    if key in env and (env[key] or key == "ASK_FIRST"):
        got = env[key].strip().lower().replace(" ", "")
        why = problem(key, got)
        if why:
            sys.exit(f"{key} in {env.file}{why[len(key):]}: choices.py set {key}=<value>")
        return got, True
    if key == "ASK_FIRST":  # a folder set up before 0.35.0 keeps what it did: drafts wait for approval; send alone
        return ("send,free_text" if env.get("APPLY_MODE", "").strip().lower() == "review" else "free_text"), False
    return KEYS[key][1], False


def ask_first(env):
    return [s for s in value(env, "ASK_FIRST")[0].split(",") if s in STEPS]


def set_work_languages(env, text):
    """The languages and platforms the person has worked in, into their fit settings file; its other keys stay.
    Example: "golang,java" is kept as ["Go", "Java"]."""
    import grade
    import recordlib

    names = [x.strip() for x in text.split(",") if x.strip()]
    unknown = [x for x in names if not grade.stacks_in(x)]
    if unknown:
        sys.exit(f"not known: {', '.join(unknown)}: one of {', '.join(grade.STACKS)}")
    path = env.path("FIT_SETTINGS") if env.get("FIT_SETTINGS") else os.path.join(env.home, "apply", "fit-settings.json")
    own = recordlib.read_json(path) if os.path.isfile(path) else {}
    own["work_languages"] = sorted({name for x in names for name in grade.stacks_in(x)})
    recordlib.write_file(path, json.dumps(own, ensure_ascii=False, indent=1) + "\n")
    print(f"work_languages={','.join(own['work_languages'])} in {path}")


# What offers.py, collect_postings.py and trackerlib.py still ask here of the grading, which is grade.py now.


def fit_settings(env):
    import grade

    return grade.rules(env)


def regraded(prep, _fits, rules, *_rooms, code=""):
    import grade

    return grade.regraded(prep, rules, code)


def setting_cut(note, env, row=None):
    import grade

    return grade.setting_cut({"note": note, **(row or {})}, env)


def other_language(job, rules=None):
    """A programming language alone ends no job."""
    return ""


def per_day(env):
    """(LONG_SHOTS_PER_DAY, WEAK_PER_DAY) as numbers: how many long-shots and weak fits may go a day."""
    return tuple(int(value(env, k)[0] or 0) for k in ("LONG_SHOTS_PER_DAY", "WEAK_PER_DAY"))


def write(env, pairs, who="choices.py set"):
    """Each KEY=value into the env file: every line jsenv reads as the key ("KEY=", " KEY = ") replaced by the first,
    the others removed, else appended; a CRLF line keeps its CR. Written to a tmp file, then replaced: a write cut short
    leaves the file as it was. No other byte changes: comments, order, line endings, a BOM, the last newline or its
    absence. Example: "APPLY=list" and a lower "APPLY = auto" -> one line "APPLY=auto". Another program that holds
    the file open (a reader, Drive, a scanner): the replace is tried again for about a second, then one line, exit 1,
    naming who to run again (the caller's command: cheat_sheet.py writes its keys here too)."""
    with open(env.file, "rb") as fh:  # the bytes: a BOM is seen here and written back
        raw = fh.read()
    bom = chr(0xFEFF) if raw.startswith(b"\xef\xbb\xbf") else ""
    text = raw.decode("utf-8-sig")  # the line ends as they are (newline="" before 0.88.0)
    nl = "\r\n" if "\r\n" in text else "\n"
    for key, val in pairs:
        line = f"{key}={val}"
        pattern = re.compile(rf"^[ \t]*{re.escape(key)}[ \t]*=[^\r\n]*(\r?\n|$)", re.M)
        found = list(pattern.finditer(text))
        if found:
            parts, at = [], 0
            for n, m in enumerate(found):
                parts.append(text[at:m.start()] + (line + m.group(1) if n == 0 else ""))
                at = m.end()
            text = "".join(parts) + text[at:]
        else:  # appended; the file's last newline, or its absence, stays as it was
            text = text + line + nl if not text or text.endswith("\n") else text + nl + line
    import recordlib  # its one whole-file write: a tmp of this process, the replace tried for about a second
    try:
        recordlib.write_file(env.file, bom + text)
    except OSError as problem:
        if isinstance(problem, PermissionError):
            sys.exit(f"{env.file}: held open by another program for a second: not written; run {who} again")
        sys.exit(f"{env.file}: cannot be written ({type(problem).__name__}): not written")


def main():
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        explicit = args[i + 1]
        del args[i:i + 2]
    if not args:
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # grade prints the fit check's own text
    cmd, rest = args[0], args[1:]
    env = jsenv.load(explicit, __file__)
    if cmd == "fit":
        if rest[:1] == ["--set"]:
            key, sep, val = (rest[1] if len(rest) > 1 else "").partition("=")
            if key != "work_languages" or not sep or len(rest) > 2:
                sys.exit("fit --set takes work_languages=<names, comma-separated>: the other fit settings are the "
                         "file's own keys")
            set_work_languages(env, val)
            return
        import grade

        print("work_languages=" + ",".join(sorted(grade.work_languages(env))))
        return
    if cmd == "show":
        # Every key, a value that is not one of its key's marked; such a value ends the command with exit 1.
        wrong = []
        for key in KEYS:
            got = env.get(key, "").strip().lower().replace(" ", "") if key in env else ""
            why = problem(key, got) if key in env and (env[key] or key == "ASK_FIRST") else None
            if why:
                wrong.append(key)
                print(f"{key}={got}  (not valid: {why.rsplit(': got ', 1)[0]})")
                continue
            val, own = value(env, key)
            older = key == "ASK_FIRST" and "ASK_FIRST" not in env
            print(f"{key}={val}" + ("" if own else "  (older folder: from APPLY_MODE)" if older else "  (default)"))
        # Essays are no key of their own: ASK_FIRST with free_text asks first, without it writes alone.
        if "ASK_FIRST" not in wrong:
            print(f"essays: {'ask' if 'free_text' in ask_first(env) else 'auto'}  (ASK_FIRST free_text)")
        if wrong:
            sys.exit(f"{len(wrong)} value{'s' if len(wrong) > 1 else ''} in {env.file} not valid: choices.py set "
                     f"{wrong[0]}=<value>")
    elif cmd == "set":
        pairs = []
        for item in rest:
            key, sep, val = item.partition("=")
            key, val = key.strip().upper(), val.strip().lower().replace(" ", "")
            if not sep or key not in KEYS:
                sys.exit(f"set takes KEY=value with KEY one of {', '.join(KEYS)}: got {item!r}")
            why = problem(key, val)
            if why:
                sys.exit(why)
            pairs.append((key, val))
        if not pairs:
            sys.exit("set takes at least one KEY=value")
        write(env, pairs)
        for key, val in pairs:
            print(f"set {key}={val}")
    else:
        sys.exit(cli.usage(__doc__, __file__))


if __name__ == "__main__":
    main()
