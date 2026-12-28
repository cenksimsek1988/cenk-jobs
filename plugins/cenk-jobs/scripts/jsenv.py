"""Read job-search.env, the one file that says where a person's job search keeps everything.

Every job-search script finds its folders and files through this module, so the scripts are generic and only the
env file holds one person's names and paths.

Format: KEY=value lines; '#' starts a comment line; values are not quoted. JOB_SEARCH_HOME is the main folder (empty:
the env file's folder; relative: from the env file's folder); every *_DIR / file value is relative to it unless it is
absolute.
Lookup order: an explicit path, then $JOB_SEARCH_ENV, then the first job-search.env found walking up from the
current folder, then walking up from the calling script's folder.

    import jsenv
    env = jsenv.load()                  # or jsenv.load("<path to job-search.env>")
    master = env.path("MASTER_RECORD")
"""
import os
import pathlib
import re
import unicodedata

ENV_NAME = "job-search.env"
SCRIPTS = pathlib.Path(__file__).resolve().parent


def _walk_up(folder):
    folder = os.path.abspath(folder)
    while True:
        candidate = os.path.join(folder, ENV_NAME)
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


def find(explicit=None, script=None):
    """The job-search.env to use (see the lookup order above)."""
    if explicit:
        path = os.path.abspath(explicit)
        return os.path.join(path, ENV_NAME) if os.path.isdir(path) else path
    if os.environ.get("JOB_SEARCH_ENV"):
        path = os.path.abspath(os.environ["JOB_SEARCH_ENV"])
        return os.path.join(path, ENV_NAME) if os.path.isdir(path) else path  # a folder, as --env takes it (0.81.0)
    found = _walk_up(os.getcwd()) or (script and _walk_up(os.path.dirname(os.path.abspath(script))))
    if not found:
        raise SystemExit(f"No {ENV_NAME} found: pass its path, set JOB_SEARCH_ENV, or run from the main folder "
                         "(create one with init_career_folder.py)")
    return found


class Env(dict):
    def __init__(self, file):
        super().__init__()
        self.file = file
        # One line for a file that is missing, a folder or no UTF-8 (0.81.0: a traceback in every script); a BOM is
        # read away, so the first key is its own name.
        try:
            with open(file, encoding="utf-8-sig") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError) as problem:
            raise SystemExit(f"{file} is not a readable {ENV_NAME} ({type(problem).__name__}): pass its path with "
                             "--env or set JOB_SEARCH_ENV")
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                self[key.strip()] = value.strip()
        # The main folder defaults to the env file's own folder, and a relative one is taken from it, never from the
        # current folder (0.101.0: JOB_SEARCH_HOME=. run from another folder put every path there); an empty or
        # relative key keeps a moved folder working.
        here = os.path.dirname(os.path.abspath(file))
        self.home = os.path.normpath(os.path.join(here, self.get("JOB_SEARCH_HOME") or "."))

    def path(self, key, *more):
        """The absolute path for a key (relative values are taken from JOB_SEARCH_HOME)."""
        value = self.get(key)
        if not value:
            raise SystemExit(f"{key} is not set in {self.file}")
        base = value if os.path.isabs(value) else os.path.join(self.home, value)
        return os.path.normpath(os.path.join(base, *more))

    def file_prefix(self, name=None):
        """'<First>-<Last>' in ASCII, for upload-safe file names: from the name given (profilelib.person), else
        PERSON_NAME, else "Candidate". A word of mixed case keeps its own capitals, its first letter made one
        (0.83.0): "Jane McDoe" gives "Jane-McDoe" (before, "Jane-Mcdoe": file_prefixes names both, for a file built
        before); a word in capitals alone is capitalize()d, as before: "JANE DOE" gives "Jane-Doe"."""
        return self.file_prefixes(name)[0]

    def file_prefixes(self, name=None):
        """[the prefix a new file takes, then each one an older file may have], once each: a reader finds a file under
        any, the new first. Older: the sharp s as one "s" (before 0.101.0), and each word capitalize()d (before
        0.83.0). Example: ["Jane-McDoe", "Jane-Mcdoe"]; ["Jane-Doe"]; "Jane Groß" gives ["Jane-Gross", "Jane-Gros"]."""
        name = str(name or self.get("PERSON_NAME") or "Candidate")
        # Only here, never in fold: the stored employer keys are made with fold, one "s". In a word of capitals "SS",
        # so it stays one: "GROß" gives "Gross".
        sharp = " ".join(re.sub("[ßẞ]", "SS" if re.sub("[ßẞ]", "", w).isupper() else "ss", w) for w in name.split())

        def words(text):
            # fold, then what is still not ASCII dropped (0.81.0: a letter outside ASCII's table stayed: "Jiri-Doe"
            # had an r with a caron).
            return fold(text).encode("ascii", "ignore").decode("ascii").split()

        def own(text):  # a word of mixed case keeps its inner capitals; one in capitals alone: JANE gives Jane
            return "-".join(w.capitalize() if w.isupper() else w[:1].upper() + w[1:] for w in words(text))
        forms = (own(sharp), own(name), "-".join(w.capitalize() for w in words(name)))
        return list(dict.fromkeys(f or "Candidate" for f in forms))


ASCII = str.maketrans("ŞşİıĞğÜüÖöÇçÀàÁáÂâÈèÉéÊêÌìÍíÎîÒòÓóÔôÙùÚúÛûÑñÄäËëÏïßÅåØøÆæŁłŃńŚśŹźŻżĆćĘęĄą",
                      "SsIiGgUuOoCcAaAaAaEeEeEeIiIiIiOoOoOoUuUuUuNnAaEeIisAaOoAaLlNnSsZzZzCcEeAa")


# Letters with no decomposition, which fold would keep and file_prefix then drop ("Đorđe" gave "Ore") (0.81.0).
ASCII.update(str.maketrans({"Đ": "D", "đ": "d", "Ð": "D", "ð": "d", "Þ": "Th", "þ": "th"}))


def fold(text):
    """A text with each accented letter as its plain one: ASCII's pairs first, then any letter that is a base letter
    plus marks; a letter with no plain form stays (0.81.0). Example: "Jiří Dvořák" -> "Jiri Dvorak"."""
    text = unicodedata.normalize("NFKD", str(text).translate(ASCII))
    return "".join(c for c in text if not unicodedata.combining(c))


def low(text):
    """A text in lower case, the Turkish dotted capital I as a plain "i" (0.103.0: str.lower() gives an i and a
    combining dot, so a Turkish "Izmir" was no "izmir"). For a text that is kept or sent to a site, its other letters
    as they are; two texts are compared by plain(). A text 0.102.0 or earlier saved with the dot reads the same."""
    return str(text).lower().replace("i" + chr(0x307), "i")


def plain(text):
    """A text as two texts are compared (0.103.0): any case, accents aside, the Turkish dotted and dotless i one
    letter. Example: "Zürich" -> "zurich"; "ISTANBUL" with or without its dot -> "istanbul"; "Straße" ->
    "strasse"."""
    text = str(text)
    return text.lower() if text.isascii() else fold(text.casefold()).casefold()


def load(explicit=None, script=None):
    return Env(find(explicit, script))
