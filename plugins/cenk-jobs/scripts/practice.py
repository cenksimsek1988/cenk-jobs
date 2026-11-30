"""Where the person's practice tasks live: one project outside the job search, never the project that is open.

python -I practice.py where [<job>]
    the practice project (PRACTICE_PROJECT) and the base package (PRACTICE_PACKAGE); with a job, also the package
    and the folder of that job's tasks, in the project's test folder, and the test command. Example:
        project: C:/dev/practice
        package: io.github.janedoe.practice.acme
        folder: C:/dev/practice/src/test/java/io/github/janedoe/practice/acme
        test: mvn -q test -Dtest=<Class>Test
    Exit 1 while the project is not set, with the question to ask the person.
python -I practice.py set project=<folder> [package=<base package>]
    keep them in job-search.env. The folder must exist (the plugin never creates the project); the package is
    lower-case names joined by dots, the person's own (example: io.github.janedoe.practice).
A job's name becomes the last part of its package: lower-case letters and digits of the name, "j" before a digit
or a Java keyword. Example: "Acme Corp" -> "acmecorp"; "1st Co" -> "j1stco"; "Final" -> "jfinal".
Add --env <job-search.env> anywhere to pick the env file. It writes no record and reads none.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choices  # noqa: E402
import jsenv  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

PACKAGE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")
TEST = "mvn -q test -Dtest=<Class>Test"
# Java's reserved words and literals: none may be a part of a package name.
KEYWORDS = frozenset(
    "abstract assert boolean break byte case catch char class const continue default do double else enum extends "
    "final finally float for goto if implements import instanceof int interface long native new package private "
    "protected public return short static strictfp super switch synchronized this throw throws transient try void "
    "volatile while true false null".split())


def segment(job):
    """A job's name as the last part of a package: "j" before a digit or a Java keyword. Example: "Acme Corp" ->
    "acmecorp"; "1st Co" -> "j1stco"; "Final" -> "jfinal"."""
    name = re.sub(r"[^a-z0-9]", "", str(job).lower())
    return ("j" + name if name[:1].isdigit() or name in KEYWORDS else name) or "job"


def main():
    if hasattr(sys.stdout, "reconfigure"):  # a caller that captures stdout gives no file stream
        sys.stdout.reconfigure(encoding="utf-8")  # a folder path is read by the caller: as it is, never a traceback
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        explicit = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("where", "set") or (args[0] == "where" and len(args) > 2):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(explicit, __file__)
    if args[0] == "set":
        pairs = dict(a.split("=", 1) for a in args[1:] if "=" in a)
        if len(pairs) != len(args) - 1 or not pairs or set(pairs) - {"project", "package"}:
            sys.exit("set project=<folder> [package=<base package>]")
        if "project" in pairs and not os.path.isdir(pairs["project"]):
            sys.exit(f"no such folder: {pairs['project']} (the person creates the practice project; the plugin never "
                     "does)")
        if "package" in pairs and (not PACKAGE.fullmatch(pairs["package"])
                                   or KEYWORDS & set(pairs["package"].split("."))):
            sys.exit(f"package is lower-case names joined by dots, none a Java keyword (example: "
                     f"io.github.janedoe.practice): got {pairs['package']!r}")
        keys = {"project": "PRACTICE_PROJECT", "package": "PRACTICE_PACKAGE"}
        if "project" in pairs:
            pairs["project"] = os.path.abspath(pairs["project"]).replace("\\", "/")
        choices.write(env, [(keys[k], v) for k, v in pairs.items()])
        for k, v in pairs.items():
            print(f"{keys[k]}={v}")
        if "project" in pairs and not os.path.isfile(os.path.join(pairs["project"], "pom.xml")):
            print("no pom.xml in it: the test command runs once the person adds one (Maven, JUnit 5)")
        return
    project = (env.get("PRACTICE_PROJECT") or "").strip()
    if not project:
        sys.exit("PRACTICE_PROJECT is not set: ask the person once for the folder of their practice project (a Maven "
                 "project with JUnit 5, outside the job search) and its base package, then: practice.py set "
                 "project=<folder> package=<base package>")
    package = (env.get("PRACTICE_PACKAGE") or "").strip()
    project = project.replace("\\", "/").rstrip("/")
    print(f"project: {project}")
    if len(args) == 1:
        print(f"package: {package or '(not set: practice.py set package=<base package>)'}")
        return
    if not package:
        sys.exit("PRACTICE_PACKAGE is not set: ask the person for the base package (example: "
                 "io.github.janedoe.practice), then: practice.py set package=<base package>")
    full = f"{package}.{segment(args[1])}"
    print(f"package: {full}")
    print(f"folder: {project}/src/test/java/{full.replace('.', '/')}")
    print(f"test: {TEST}")


if __name__ == "__main__":
    main()
