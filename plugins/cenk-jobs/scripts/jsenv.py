"""Read job-search.env, the one file that says where a person's job search is and what they chose; and compare texts.

    env = jsenv.load(args.env, __file__)     # --env, else $JOB_SEARCH_ENV, else the first job-search.env going up from
                                             # the current folder, then from the script's own
    env["LETTERS"], env.path("CVS_DIR")      # a value as written; a path, from the main folder

The file holds KEY=value lines; "#" starts a comment, values have no quotes. The main folder is JOB_SEARCH_HOME, taken
from the file's own folder when it is empty or relative. settings.py names every key and checks the values.
"""

import os
import pathlib
import unicodedata

ENV_NAME = "job-search.env"
SCRIPTS = pathlib.Path(__file__).resolve().parent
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
    "SEARCH_RULES": "apply/search-rules.json",
    "USAGE_LOG": "apply/usage-log.jsonl",
    "VECTOR_MODEL_DIR": "",  # empty: in the user's cache folder
}


def _up(folder):
    """The first job-search.env from this folder up; "" when there is none."""
    folder = pathlib.Path(folder).resolve()
    return next((str(f / ENV_NAME) for f in (folder, *folder.parents) if (f / ENV_NAME).is_file()), "")


def find(explicit=None, script=None):
    """The job-search.env to use. A folder stands for the file in it."""
    named = explicit or os.environ.get("JOB_SEARCH_ENV")
    if named:
        path = os.path.abspath(named)
        return os.path.join(path, ENV_NAME) if os.path.isdir(path) else path
    found = _up(os.getcwd()) or (script and _up(os.path.dirname(os.path.abspath(script))))
    if not found:
        raise SystemExit(f"no {ENV_NAME} found: name it with --env or JOB_SEARCH_ENV, or run from the main folder "
                         "(init_career_folder.py makes one)")  # fmt: skip
    return found


class Env(dict):
    """The keys of the file, and each path the file does not name at its usual place. own: the file's keys."""

    def __init__(self, file):
        super().__init__(PATHS)
        self.file, self.own = file, []
        try:
            with open(file, encoding="utf-8-sig") as f:
                lines = [line.strip() for line in f.read().splitlines()]
        except (OSError, UnicodeDecodeError) as fault:
            raise SystemExit(f"{file} is no {ENV_NAME} that can be read ({type(fault).__name__}): name it with --env "
                             "or JOB_SEARCH_ENV") from None  # fmt: skip
        for line in lines:
            key, sep, value = (part.strip() for part in line.partition("="))
            if sep and not key.startswith("#"):
                self.own.append(key)
                if value or not self.get(key):
                    self[key] = value
        here = os.path.dirname(os.path.abspath(file))
        self.home = os.path.normpath(os.path.join(here, self.get("JOB_SEARCH_HOME") or "."))

    def path(self, key, *more):
        """The absolute path a key names, from the main folder."""
        if not self.get(key):
            raise SystemExit(f"{key} is not set in {self.file}")
        return os.path.normpath(os.path.join(self.home, self[key], *more))


def load(explicit=None, script=None):
    return Env(find(explicit, script))


# --- texts ---

_PLAIN = str.maketrans(  # letters with no plain form of their own in Unicode, and the ones it splits in another way
    "ŞşİıĞğÜüÖöÇçÀàÁáÂâÈèÉéÊêÌìÍíÎîÒòÓóÔôÙùÚúÛûÑñÄäËëÏïßÅåØøÆæŁłŃńŚśŹźŻżĆćĘęĄąĐđÐð",
    "SsIiGgUuOoCcAaAaAaEeEeEeIiIiIiOoOoOoUuUuUuNnAaEeIisAaOoAaLlNnSsZzZzCcEeAaDdDd",
)
_PLAIN.update(str.maketrans({"Þ": "Th", "þ": "th"}))


def fold(text):
    """A text with each accented letter as its plain one. Example: "Jiří Dvořák" is "Jiri Dvorak"."""
    text = unicodedata.normalize("NFKD", str(text).translate(_PLAIN))
    return "".join(c for c in text if not unicodedata.combining(c))


def low(text):
    """A text in small letters, the Turkish dotted capital I as a plain "i" (str.lower() leaves a second dot)."""
    return str(text).lower().replace("i" + chr(0x307), "i")


def plain(text):
    """A text as two texts are compared: any case, no accents, one letter i. Example: "ISTANBUL", with its dot or not,
    is "istanbul"; "Straße" is "strasse"."""
    text = str(text)
    return text.lower() if text.isascii() else fold(text.casefold()).casefold()
