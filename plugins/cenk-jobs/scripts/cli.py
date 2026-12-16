"""A script's usage, from its own docstring: one command's line for a wrong call, never the whole text.

    import cli
    cli.helped(__doc__, __file__)            "--help" as the first argument prints the docstring, "--help
                                             <command>" or "<command> --help" that command's lines only, and the
                                             script ends (exit 0); any other call goes on
    sys.exit(cli.usage(__doc__, __file__))   a wrong call: that command's usage line(s), then where the rest is
    cli.child(<script>, *args)               the command of a child Python (-I -B -X utf8), in every script

A usage line of a docstring is a line that names the script, with or without "python -I" before it: what follows
the script's name up to the first run of two or more spaces is the usage, the rest of the line and the indented
lines under it its description. The command is the first word after the script's name when it is a plain word. A
line whose name (or command word), after one space at most, is followed by ",", ".", ";", ":", ")" or a "(" that opens
no argument is prose, no usage.
Example: "python -I track.py set <id> <status> "<note>" [key=value ...]             record an outcome" is the command
"set" with the usage `track.py set <id> <status> "<note>" [key=value ...]`.
A wrong call of track.py set then prints, in place of a docstring of 15,000 characters:
    usage: track.py set --file <file>
           track.py set <id> <status> "<note>" [key=value ...]
    track.py --help set: what each does; track.py --help: every command
"""
import os
import re
import sys

COMMAND = re.compile(r"[a-z][a-z0-9-]*$")
# What follows the script's name (and its command word) in prose, never in a usage: a bracket or a sentence's mark.
# Example: 'track.py sent (known: ...)"), and a stray word too.' is no usage of "sent".
# One space at most before the mark (two start a description); a bracket that opens an argument ("(--open|--all)",
# "(<id>|all)") is usage.
PROSE = re.compile(r"(?: [a-z][a-z0-9-]*)? ?(?:[),.;:]|\((?![-<\[\"]))")


def entries(doc, script):
    """[(command, usage, [the entry's lines])] for each usage line of the docstring, in its order. A usage that
    goes on in the next line (a line that starts with "[" or "<" under it) is joined."""
    name = os.path.basename(script)
    start = re.compile(r"^(\s*)(?:Usage:\s*)?(?:python3? (?:-I )?)?" + re.escape(name) + r"(?=\s|$)(.*)$")
    out, current, indent = [], None, 0
    for line in (doc or "").splitlines():
        found = start.match(line)
        if found and PROSE.match(found.group(2)):
            found = None  # wrapped prose that starts with the script's name (0.81.0: read as a second usage line)
        if found:
            rest = found.group(2).strip()
            usage = re.split(r"\s{2,}", rest)[0]
            word = usage.split(" ")[0] if usage else ""
            # A line with its description beside it is the whole usage: a "[" line under it is the description's
            # (0.83.0: searches.py import's usage took "[{location, remote, queries}]," from it).
            described = len(re.split(r"\s{2,}", rest)) > 1
            current = [word if COMMAND.match(word) else "", (name + " " + usage).strip(), [line]]
            indent = len(found.group(1))
            out.append(current)
        elif current is not None and line.strip() and len(line) - len(line.lstrip()) > indent:
            more = line.strip()
            if len(current[2]) == 1 and not described and more[:1] in "[<" and re.split(r"\s{2,}", more)[0] == more:
                current[1] += " " + more  # the usage itself goes on
            current[2].append(line)
        else:
            current = None
    return [tuple(e) for e in out]


def called(known):
    """The command this call names: its first argument that is one of the script's commands, else ""."""
    return next((a for a in sys.argv[1:] if a in known), "")


def usage(doc, script):
    """The text a wrong call ends with: the usage line(s) of the command it names, or the script's commands when it
    names none; then where the descriptions are. At most a few lines, whatever the docstring's size."""
    name, found = os.path.basename(script), entries(doc, script)
    commands = list(dict.fromkeys(c for c, _, _ in found if c))
    cmd = called(commands)
    lines = [u for c, u, _ in found if c == cmd] if cmd or not commands else []
    if lines:
        text = "usage: " + "\n       ".join(lines[:6])
        rest = f"{name} --help {cmd}: what each does; {name} --help: every command" if cmd \
            else f"{name} --help: the rest"
    else:
        text = f"usage: {name} <command> ...: " + ", ".join(commands) if commands else f"usage: {name} ..."
        rest = f"{name} --help <command>: its lines; {name} --help: every command"
    return text + "\n" + rest


def helped(doc, script):
    """Answer a call whose first argument is --help (an --env <file> before it aside) and end the script: the whole
    docstring, or with a command after it only that command's lines; "<command> --help" is that command's lines too
    (0.101.0: it ran the command, "feedback.py clues --help" wrote the clues file). Any other call returns: a note or
    a name that reads "--help" further on is data."""
    args = sys.argv[1:]
    if args[:1] == ["--env"]:
        args = args[2:]
    found = entries(doc, script)
    if args[:1] == ["--help"]:
        after = args[1:]
    elif args[1:2] == ["--help"] and args[0] in {c for c, _, _ in found if c}:
        after = args[:1]
    else:
        return
    lines = [ln for c, _, block in found if after and c == after[0] for ln in block]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(lines) if lines else (doc or "").strip())
    sys.exit(0)


def child(script, *args):
    """The command of a child Python, the one form every script starts one in: isolated (-I), no bytecode written
    beside the plugin's scripts (-B), its output UTF-8 on any code page (-X utf8; the caller reads it with
    encoding="utf-8"). Example: child(os.path.join(HERE, "track.py"), "list") ->
    [<python>, "-I", "-B", "-X", "utf8", "<scripts>/track.py", "list"]."""
    return [sys.executable, "-I", "-B", "-X", "utf8", script, *args]
