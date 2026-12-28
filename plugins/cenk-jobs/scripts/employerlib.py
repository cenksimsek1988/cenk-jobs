"""Employer rules, the shared blacklist and the person's own employer checks; used by employer.py, usage.py and
track.py.

Categories (templates/employer-rules.json): israel (a state category: "state": "Israel"), defence, animal_cruelty,
climate, sexism, human_rights, working_conditions, sanctions, plus the person's own filters (a category with
"custom": true in their rules; another state is one with "state").
A check is {status, level, fact, source_url, checked} as found, plus the second check's own_level, own_why,
own_checked and own_rules (the fingerprint of the notes it was judged against) when the person's rules for the
category (its notes) judged it:
  status     flagged (a crime-level finding with its source) | clear (checked, nothing found) | unknown (not checked)
  level      direct | indirect, by the plugin's levels for the category (its levels, else the general ones)
  own_level  direct | indirect | none: the level under the person's own rules; none = not counted for them. It never
             leaves the person's files (the usage report and merge copy only the fields as found).
What a flagged check does comes from the person's EMPLOYER_RULES: action for a direct tie (exclude | discuss |
allow), indirect for an indirect one (exclude | discuss | warn | allow). The default is "discuss" for both: Claude
shows the finding and the person decides (allow or exclude). The level that counts is own_level when there is one (level_of).
An employer may also hold "environment": what employee reviews say, {rating, scale, reviews, complaints, source_url,
checked}, apart from the categories: it is shown to the person and never changes a verdict. "reviews": 0 means someone
looked and found none, so nobody looks again.

Files:
  data/employer-research.json  in the plugin: published facts about employers, {employers: [{name, facts: [{topic,
                        fact, source, read}]}]}. A lead for a check (check_view's "research"), never a finding: no
                        verdict reads it.
  data/blacklist.json   a shared list of findings, {employers: [{name, aliases, checks: {category: check}}]}, for a
                        plugin that ships one; this one ships none.
  EMPLOYER_RULES        the person's settings, a copy of templates/employer-rules.json (defaults when not set).
  EMPLOYER_CHECKS       the person's own summary: {employers: {name: entry}}. Their own checks win over the shared
                        list's. A decision is a value and a date, never a quote (older entries may hold "words"; they
                        are read, never written).
  EMPLOYERS_DIR         beside EMPLOYER_CHECKS ("employers" by default): names.json, one folder per employer, and
                        shared-seen.json (fingerprints of the shared list the person last took in; shared_update).
An entry the person gave an opinion on has "opinion" (the date of the last one): a new version of the shared list
asks them before it changes it; any other entry follows the new version.

The layout, top-down (only this module knows it): names.json {names: {lookup key: entry name}, not_same: [[key, key]]}
refers to the summary; the summary entry {verdict, verdict_date, group, aliases, decisions, status: {category:
"flagged direct" | "flagged indirect" | "clear" | "unknown"}, details: {scope: "employers/<name>/<scope>.json"}} refers
to a detail file per scope: checks.json (each category's check without history), environment.json (the employee-
review finding), history.json ({category: earlier checks}). An entry with no "details" keeps everything inline
(a file not split yet, another install). A reader opens only the files of the one employer and scope it needs.
  expand_entry(env, entry, scopes)   the entry with its scopes merged back (the entry as before the split)
  split_entry(entry) / save_entries  the summary entry and its detail files; the one writer, under the summary's lock
  own_match(env, name)               (entry name, entry, how, possible): how is exact | group | possible | none

One verdict (0.85.0): on a folder employer.py one-verdict merged (jobs.json's top "one_verdict", and the summary's
own, both its date; the new layout only), a company's verdict is the records' alone: jobstore's st.verdict reads
check_view for a company of jobs.json that holds no "verdict" (one that still holds one is unmerged and keeps it).
Three kinds in an entry, told apart by key: "verdict" (decide's, a cache), "decisions" (the person's: they set
"opinion") and "held", two kinds: the exclude kind (an exclusion no check carries: {verdict: exclude, date, from:
screen | tracker, categories}; from screen: track.py sync, when an agent excludes on the master record; from tracker:
the merge or decide's settle, the part of a tracker exclude the records do not carry: may_take_out), and the discuss
kind ({verdict: discuss, ...}: an exclusion that rested on findings of its categories, the middle state); both: the
exclude kind with a "discuss" part {date, from, categories}. decide reads held after the person's whole decision: it
stands until they allow the employer as a whole, or every category it names (none named: only the whole allow); the
discuss kind turns an allow into discuss. A held sets no opinion and never leaves the folder, its own or its group's
(the usage report, merge --from-checks: shared_verdict). Example: Acme
excluded by a screen whose checks are clear: held {exclude, 2026-12-05, screen, []}; employer.py check Acme: exclude.
"""
import contextlib
import copy
import datetime
import difflib
import functools
import hashlib
import json
import math
import os
import re
import shutil
import unicodedata

import jsenv
import recordlib
from trackerlib import BOARD_NAME, PER_EMPLOYER, file_name, write_detail, write_json

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLACKLIST = os.path.join(PLUGIN, "data", "blacklist.json")
RESEARCH = os.path.join(PLUGIN, "data", "employer-research.json")
DEFAULT_RULES = os.path.join(PLUGIN, "templates", "employer-rules.json")
# The shared categories; only these go into the shared blacklist. A person's own filters add to them in their rules.
CATEGORIES = ("israel", "defence", "animal_cruelty", "climate", "sexism", "human_rights", "working_conditions",
              "sanctions")
STATUSES = ("flagged", "clear", "unknown")
LEVELS = ("direct", "indirect")
# As found, a level may also be "undecided": a detailed search could not settle direct or indirect. It excludes
# nothing and holds nothing up: the person is asked, and the search and the applications go on meanwhile.
FOUND_LEVELS = LEVELS + ("undecided",)
OWN_LEVELS = ("direct", "indirect", "none")
# A check as found; a change makes a history item. quick: true when the cheap check (excl-quick:, at most 2 searches)
# found it and no full screen of that category has run since; a full screen's check replaces it.
FOUND_FIELDS = ("status", "level", "fact", "source_url", "basis", "quick")
# What a check takes to the shared list: merge, employer.py outgoing, the usage report.
SHARED_FIELDS = FOUND_FIELDS + ("checked",)
OWN_FIELDS = ("own_level", "own_why", "own_checked", "own_rules")  # the second check's: the person's only, never shared
ENDED = ("rejected", "closed", "declined")  # PIPELINE stages after which an application no longer runs
ACTIONS = ("exclude", "discuss", "allow")
INDIRECT_ACTIONS = ("exclude", "discuss", "warn", "allow")
DECISIONS = ("exclude", "allow")
ENVIRONMENT_FIELDS = ("rating", "scale", "reviews", "complaints", "source_url", "checked")
MAX_COMPLAINTS = 6
MAX_COMPLAINT_LENGTH = 60  # a topic of a few words: the shared list never holds review text
SOURCE_URL = re.compile(r"https?://\S{1,500}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
LEGAL = re.compile(r"\b(inc|incorporated|ltd|limited|llc|plc|gmbh|ag|bv|nv|sa|spa|srl|sas|sarl|oy|oyj|ab|as|asa|"
                   r"aps|kg|co|corp|corporation|company|se|group|holding|holdings)\b")
# A board search's site name ends in its source in brackets ("Examplia (ashby)"): never part of the employer's name.
BOARD_SUFFIX = re.compile(r"\s*\((greenhouse|lever|ashby|smartrecruiters|workable|linkedin)\)\s*$", re.I)
# The same platforms by their bare name: a login row of one is nobody's own site (excluded_site).
PLATFORM = re.compile(r"(?i)greenhouse|lever|ashby|smartrecruiters|workable|linkedin")


def today():
    return datetime.date.today().isoformat()


def load_json(path, default):
    """A JSON file, else default when it does not exist. A BOM is read (a file saved by Windows PowerShell 5.1);
    a file that is no JSON, or not the default's kind (an object for a dict default), ends in one line, exit 1."""
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as problem:
        raise SystemExit(f"{path} is not readable JSON ({type(problem).__name__})")
    if isinstance(default, dict) and not isinstance(data, dict):
        raise SystemExit(f"{path} is no JSON object")
    return data


def save_json(path, data):
    recordlib.write_file(path, json.dumps(data, ensure_ascii=False, indent=1))


def _words(text):
    """A text as lookup words: accents folded (jsenv.fold: "Müller" -> "muller", never "m ller"), lower case, dots
    dropped ("N.V." -> "nv"), every run of characters that are no letter or digit one space. A sign or a superscript
    goes before the fold, which would make letters of it ("Acme" + trade mark sign -> "acmetm")."""
    text = "".join(" " if unicodedata.category(c).startswith("S")
                   or unicodedata.decomposition(c).startswith("<super>") else c for c in str(text))
    return " ".join(re.sub(r"[\W_]+", " ", jsenv.fold(text).lower().replace(".", "")).split())


def _cut(words):
    """Words without the legal forms at their end: "acme holding gmbh" -> "acme". A legal word first or inside the
    name stays: "se ranking" and "ranking ag" are two employers."""
    out = words.split()
    while out and LEGAL.fullmatch(out[-1]):
        out.pop()
    return " ".join(out)


def _name_keys(name, words):
    name = BOARD_SUFFIX.sub("", str(name or ""))
    whole = set()
    for texts in (re.split(r"[()]", name), [re.sub(r"\([^)]*\)", " ", name)]):
        k = " ".join(filter(None, (_cut(words(t)) for t in texts)))
        if len(k) < 2:
            k = " ".join(filter(None, (words(t) for t in texts)))
        if len(k) >= 2:
            whole.add(k)
    parts = {k for k in (_cut(words(p)) for p in re.findall(r"\(([^)]*)\)", name)) if len(k) >= 2} - whole
    if not whole and not parts and name.strip():
        whole.add(" ".join(jsenv.plain(name).split()))
    return frozenset(whole), frozenset(parts)


@functools.lru_cache(maxsize=8192)
def name_keys(name):
    """(whole keys, bracket keys) of an employer name, as frozensets. Whole: the name with its brackets' words
    ("acme globex") and without them ("acme"); bracket: each part in brackets ("globex"). Legal forms are cut at the
    end of the name and of each part. A whole name that would reduce below 2 characters keeps its legal form ("A Co"
    -> "a co"); a name with no key so (one letter: "X") is its own key in lower case. A job board's name in brackets
    is not a part: "Examplia (ashby)" -> "examplia". A name with a sharp s has the keys of both its spellings, "ss"
    too (0.104.0; the stored keys have one "s": jsenv.fold)."""
    out = [_name_keys(n, _words) for n in dict.fromkeys((name, re.sub("[ßẞ]", "ss", str(name or ""))))]
    return out[0] if len(out) == 1 else tuple(a | b for a, b in zip(*out))


def keys(name):
    """Every lookup key of an employer name: name_keys' whole and bracket keys ("Acme (Globex)" -> "acme globex",
    "acme", "globex"). Two names are one employer only by same(): a bracket key alone never joins them."""
    whole, parts = name_keys(name)
    return set(whole | parts)


def _one(a, b):
    """Whether two name_keys pairs are one employer: a shared key that is a whole key on at least one side. "Acme
    (Globex)" is "Globex" and "Acme"; "Acme Recruiting (agency)" is not "Beta Staffing (agency)"."""
    return bool(a[0] & (b[0] | b[1]) or a[1] & b[0])


def same(a, b):
    """Whether two employer names are one employer (see _one)."""
    return _one(name_keys(a or ""), name_keys(b or ""))


def stored_keys(name):
    """The keys a name is filed under in an index of employers: ("w", k) for each whole key, ("p", k) for each part in
    brackets. With lookup_keys, the two halves of _one as key sets: same(a, b) is exactly
    bool(stored_keys(a) & lookup_keys(b)), in either order (0.81.1). Example: an index of "Acme (Globex)" holds
    ("w", "acme globex"), ("w", "acme"), ("p", "globex")."""
    whole, parts = name_keys(name or "")
    return {("w", k) for k in whole} | {("p", k) for k in parts}


def lookup_keys(name):
    """The keys a name is looked up by in an index of stored_keys: ("w", k) and ("p", k) for each whole key, ("w", k)
    for each part in brackets. "Globex" finds "Acme (Globex)" (("p", "globex")); "Initech (Globex)" does not (its
    part is looked up only against whole keys)."""
    whole, parts = name_keys(name or "")
    return {("w", k) for k in whole} | {("p", k) for k in whole} | {("w", k) for k in parts}


def _covers(group, unit):
    """Whether a group's name_keys pair covers a name's: a key of the name equal to or starting with a group key as
    whole words, a whole key on at least one side ("Acme" covers "Acme Cloud Services")."""
    def starts(ks, ms):
        return any(m == k or m.startswith(k + " ") for k in ks for m in ms)
    return starts(group[0], unit[0] | unit[1]) or starts(group[1], unit[0])


def _legacy_keys(name, parts=False):
    """The keys as 0.80.1 and earlier made them (a non-ASCII letter dropped, a legal form cut anywhere), the whole
    name's (with parts=True each bracket part's too): only to read a names.json key written in that form."""
    name = BOARD_SUFFIX.sub("", str(name or ""))
    out = set()
    texts = [(name, True), (re.sub(r"\([^)]*\)", " ", name), True)]
    texts += [(p, False) for p in re.findall(r"\(([^)]*)\)", name)] if parts else []
    for part, whole in texts:
        plain = re.sub(r"[^a-z0-9]+", " ", part.lower().replace(".", ""))
        k = re.sub(r"\s+", " ", LEGAL.sub(" ", plain)).strip()
        if len(k) < 2 and whole:
            k = re.sub(r"\s+", " ", plain).strip()
        if len(k) >= 2:
            out.add(k)
    return out


def env_path(env, key):
    return env.path(key) if env.get(key) else ""


def rules(env):
    """The person's rules, with any missing category filled from the defaults. The levels, the state category's
    definition and each shared category's what and levels are always the plugin's: a finding is recorded as found, so
    the shared blacklist means the same for everyone; the person's own rules are their notes (the second check)."""
    default = load_json(DEFAULT_RULES, {})
    own = load_json(env_path(env, "EMPLOYER_RULES"), {})
    merged = dict(default, **{k: v for k, v in own.items() if k != "categories"})
    for key in ("levels", "state_category"):
        if key in default:
            merged[key] = default[key]
    state = merged.get("state_category") or {}
    merged["categories"] = {}
    own_cats = own.get("categories") if isinstance(own.get("categories"), dict) else {}
    for c in CATEGORIES:
        plugin = default.get("categories", {}).get(c, {})
        mine = own_cats.get(c) if isinstance(own_cats.get(c), dict) else {}  # no object: the plugin's setting
        s = {k: v for k, v in dict(plugin, **mine).items() if k not in ("what", "levels")}
        merged["categories"][c] = dict(s, **{k: plugin[k] for k in ("what", "levels") if k in plugin})
    # The person's own filters (example: gambling) and another state count like the shared categories, for them only.
    merged["categories"].update({c: dict(s) for c, s in own_cats.items() if c not in CATEGORIES and _own_category(s)})
    # A state category (israel, or one the person named) takes its what and levels from the state category.
    for s in merged["categories"].values():
        if s.get("state"):
            s.update({k: copy.deepcopy(state[k]) for k in ("what", "levels") if k in state})
    # A value the rules do not know (a typo, an older name such as "never") counts as "discuss": the person decides,
    # and nothing is applied to on a setting nobody understood.
    for s in merged["categories"].values():
        if s.get("action", "discuss") not in ACTIONS:
            s["action"] = "discuss"
        if s.get("indirect", "discuss") not in INDIRECT_ACTIONS:
            s["indirect"] = "discuss"
    return merged


def _own_category(setting):
    """Whether a category of the person's that the plugin does not know counts: "custom": true, or another state
    ("state": "<its name>")."""
    return isinstance(setting, dict) and bool(setting.get("custom") or setting.get("state"))


def left_out(env):
    """The person's categories that count for nothing, with why: [(id, why)]; employer.py rules names each."""
    own = load_json(env_path(env, "EMPLOYER_RULES"), {})
    cats = own.get("categories") if isinstance(own.get("categories"), dict) else {}
    return [(c, "no object" if not isinstance(s, dict) else 'neither "custom": true nor "state"')
            for c, s in cats.items() if c not in CATEGORIES and not _own_category(s)] + \
        [(c, "no object") for c, s in cats.items() if c in CATEGORIES and not isinstance(s, dict)]


def categories(env):
    """Every category the person's rules check: the shared ones, then their own filters."""
    return list(rules(env)["categories"])


def level_of(check):
    """The level that counts for the person: the second check's own_level when there is one, else the level as found;
    "" for none (0.101.0: a missing level is never direct)."""
    own = check.get("own_level")
    return own if own in OWN_LEVELS else (check.get("level") or "")


def as_read(check):
    """A stored check as every reader takes it: a flagged one with no level is a lead, "unknown" with its fact and
    source (0.101.0: it read as direct and could exclude an employer on a level nobody judged); any other as it is.
    The file keeps what it holds. Example: {status: flagged, fact: "makes arms"} -> {status: unknown, ...}."""
    if isinstance(check, dict) and check.get("status") == "flagged" and not check.get("level"):
        return dict(check, status="unknown")
    return check


def first_link(source):
    """The first link of a source text, whole, else "": up to the first space, a comma or semicolon after it dropped
    ("https://a.example/x, https://b.example/y" -> the first one). Commas, apostrophes and a closing bracket inside a
    link stay ("https://en.wikipedia.org/wiki/Acme_(company)")."""
    found = re.search(r"https?://\S{1,500}", str(source or ""))
    return found.group(0).rstrip(",;") if found else ""


def counts(check):
    """Whether a check is a finding that counts: flagged, with a source link and a level as found. The one test of
    record (which keeps any other flagged check as unknown), decide and excluding; a flagged check with no source
    written before 0.81.0 counts for nothing either, nor does one with no level (a lead: as_read)."""
    return isinstance(check, dict) and check.get("status") == "flagged" \
        and bool(first_link(check.get("source_url"))) and check.get("level") in FOUND_LEVELS


def act_for(setting, level):
    """What a category setting does with a tie of this level: exclude | discuss | warn | allow; "ask" for an
    undecided level, whatever the setting: a question for the person that changes no verdict."""
    if level == "undecided":
        return "ask"
    return setting.get("action", "discuss") if level == "direct" else setting.get("indirect", "discuss")


def notes_key(rule_set, cat):
    """The fingerprint of a category's notes (the person's own rules): sha256 of the text with its spaces collapsed,
    12 hex characters. A second check stores it as own_rules; another fingerprint now means the notes changed."""
    notes = " ".join(str((rule_set["categories"].get(cat) or {}).get("notes") or "").split())
    return hashlib.sha256(notes.encode("utf-8")).hexdigest()[:12]


def own_fields(rule_set, cat, own_level, why=""):
    """A second check's fields for one category: own_level, own_why, today's own_checked and own_rules."""
    return {"own_level": own_level, "own_why": why, "own_checked": today(), "own_rules": notes_key(rule_set, cat)}


def second_check_due(rule_set, cat, check):
    """Whether a finding needs the second check against the person's own rules: it is flagged, the category has notes,
    and it has no own_level yet, or one judged against other notes (own_rules is not the notes' fingerprint now)."""
    setting = rule_set["categories"].get(cat) or {}
    if check.get("status") != "flagged" or not str(setting.get("notes") or "").strip():
        return False
    if check.get("level") == "undecided" and check.get("own_level") not in OWN_LEVELS:
        return False  # nobody could settle it: the person is asked; it holds no job up
    return check.get("own_level") not in OWN_LEVELS or check.get("own_rules") != notes_key(rule_set, cat)


def employers_of(data, empty):
    """data with "employers": null read as none (0.81.1: an AttributeError in every reader). empty: [] for the
    shared list, {} for EMPLOYER_CHECKS."""
    if isinstance(data, dict) and data.get("employers", empty) is None:
        data["employers"] = empty
    return data


def blacklist():
    return employers_of(load_json(BLACKLIST, {"employers": []}), [])


def research(name):
    """The published facts the plugin holds about an employer, [] when none: leads to read again at their source."""
    found = find_entry(employers_of(_read_cached(RESEARCH) or {}, []).get("employers") or [], name)[1]
    return list((found or {}).get("facts") or [])


def checks_file(env):
    """The person's summary file as stored: {employers: {name: entry}}, entries not expanded (see expand_entry)."""
    return employers_of(load_json(env_path(env, "EMPLOYER_CHECKS"), {"employers": {}}), {})


def one_verdict(env):
    """The date employer.py one-verdict wrote at the summary's top ("one_verdict"), else "". A summary that cannot be
    read ends in its own line (SystemExit). Whether a folder is merged is said by jobs.json's own marker (jobstore's
    st.one_verdict, 0.85.0): this one must agree with it (merged_fault)."""
    path = env_path(env, "EMPLOYER_CHECKS")
    data = _read_cached(path) if path else None
    found = data.get("one_verdict") if isinstance(data, dict) else None
    return found if isinstance(found, str) else ""


def merged_fault(env, jobs_shown, mark):
    """The one line for a jobs.json that says it was merged (its top "one_verdict": mark) beside an EMPLOYER_CHECKS
    that is not set, missing, unreadable or holds no marker (put back from its backup, an older synced copy), else
    "". Its merged companies hold no tracker word: no reader may take them as unscreened."""
    path = env_path(env, "EMPLOYER_CHECKS")
    if not path:
        why, shown = "is not set in job-search.env", "EMPLOYER_CHECKS"
    else:
        shown = recordlib.shown(env, path)
        try:
            why = "" if one_verdict(env) else ("does not exist" if not os.path.isfile(path) else
                                               "holds no one_verdict (a copy from before the merge)")
        except SystemExit:
            why = "cannot be read"
    if not why:
        return ""
    return (f"{jobs_shown} says its verdicts were merged on {mark} (employer.py one-verdict), but {shown} {why}: put "
            "EMPLOYER_CHECKS back from its last good copy, or put jobs.json back from its .before-one-verdict backup "
            "and run employer.py one-verdict --apply again: nothing written")


@contextlib.contextmanager
def files_once(env, shared=None, own=None):
    """The shared list and the summary read once (or the ones given) for every reader inside: a loop of check_view
    calls reads each file once, not several times a name. Yields (shared, own)."""
    global blacklist, checks_file
    shared = blacklist() if shared is None else shared
    own = checks_file(env) if own is None else own
    saved = blacklist, checks_file
    blacklist, checks_file = (lambda: shared), (lambda e: own)
    try:
        yield shared, own
    finally:
        blacklist, checks_file = saved


_WRITES = [0]  # entry writes in this process (save_entries, save_names): a cached view of the records is dropped


def records_signature(env):
    """What a cached view of the records depends on: the summary's and names.json's modified time and size, and the
    writes of this process (0.85.0): an entry's detail file (checks.json) changes without the summary, which
    recordlib does not write again when equal, so time and size alone could serve an older verdict."""
    return _signature(env_path(env, "EMPLOYER_CHECKS")), _signature(names_path(env)), _WRITES[0]


# --- the layout: names.json, the summary, one folder per employer ------------------------------------------------------
NAMES_FILE = "names.json"
DETAIL_PATH = re.compile(r"^employers/[A-Za-z0-9._-]+/(checks|environment|history)\.json$")
SCOPES = ("checks", "environment", "history")
SIMILAR = 0.85  # two lookup keys this alike (difflib ratio) are a possible match
MAX_POSSIBLE = 5
NAMES_ABOUT = ("Lookup table of the cenk-jobs employer records (employer.py): every lookup key of every saved "
               "employer name and alias maps to its entry in EMPLOYER_CHECKS; not_same lists key pairs that are "
               "different employers, so they are never offered as a possible match again; older_form lists the keys "
               "and pairs written before 0.81.0, read in that version's form.")


def employers_dir(env):
    """EMPLOYERS_DIR, else 'employers' beside EMPLOYER_CHECKS; "" when EMPLOYER_CHECKS is not set."""
    if env.get("EMPLOYERS_DIR"):
        return env.path("EMPLOYERS_DIR")
    path = env_path(env, "EMPLOYER_CHECKS")
    return os.path.join(os.path.dirname(path), "employers") if path else ""


def _signature(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size


_FILES = {}


def _read_cached(path):
    """A JSON file read once per change (by modified time and size); None when it does not exist. Callers never change
    what it returns."""
    sig = _signature(path)
    if sig is None:
        return None
    hit = _FILES.get(path)
    if hit and hit[0] == sig:
        return hit[1]
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as problem:
        raise SystemExit(f"{path} is not readable JSON ({type(problem).__name__})")
    _FILES[path] = (sig, data)
    return data


def detail_path(env, rel, scope):
    """The absolute path of a details link. Only 'employers/<name>/<scope>.json' is accepted, so a link set by hand
    never reads or writes another file."""
    if not (isinstance(rel, str) and DETAIL_PATH.match(rel) and rel.endswith(f"/{scope}.json")
            and rel.split("/")[1] not in (".", "..")
            and not rel.split("/")[1].endswith(".")):
        raise SystemExit(f"not an employer detail file path for {scope}: {rel!r}")
    base = employers_dir(env)
    if not base:
        raise SystemExit("EMPLOYER_CHECKS is not set in job-search.env")
    return os.path.normpath(os.path.join(base, rel[len("employers/"):]))


def names_path(env):
    base = employers_dir(env)
    return os.path.join(base, NAMES_FILE) if base else ""


def load_names(env):
    """(names {key: entry name}, not_same {frozenset of two keys}) from names.json; empty when it does not exist."""
    path = names_path(env)
    data = _read_cached(path) if path else None
    if not isinstance(data, dict):
        return {}, set()
    return (dict(data.get("names") or {}),
            {frozenset(p) for p in data.get("not_same") or [] if isinstance(p, list) and len(p) == 2})


def load_older(env):
    """(keys, pairs) of names.json in the form of 0.80.1 and earlier (_legacy_keys): those its "older_form" lists; a
    file with no "older_form" (one 0.80.1 wrote) is all of that form; none when it does not exist. A read never
    rewrites the file."""
    path = names_path(env)
    data = _read_cached(path) if path else None
    if not isinstance(data, dict):
        return set(), set()
    names, pairs = load_names(env)
    held = data.get("older_form")
    if not isinstance(held, dict):
        return set(names), set(pairs)
    return ({k for k in held.get("names") or [] if isinstance(k, str)},
            {frozenset(p) for p in held.get("not_same") or [] if isinstance(p, list) and len(p) == 2})


def save_names(env, names, not_same, fresh=(), fresh_pairs=()):
    """Write names.json. Its keys and pairs in the older form stay listed under "older_form" (a file of 0.80.1: all
    it held before this save); fresh, fresh_pairs: keys and pairs written again now (alias, alias --not), in today's
    form from now on."""
    path = names_path(env)
    _WRITES[0] += 1
    older, older_pairs = load_older(env)
    keep = sorted((older - set(fresh)) & set(names))
    pairs = sorted(sorted(p) for p in (older_pairs - set(fresh_pairs)) & set(not_same))
    write_json(path, {"_about": NAMES_ABOUT, "names": dict(sorted(names.items())),
                      "not_same": sorted(sorted(p) for p in not_same),
                      "older_form": {"names": keep, "not_same": pairs}}, 1)
    _FILES.pop(path, None)


def entry_keys(name, entry):
    """Every lookup key of an entry: its name's and its aliases'."""
    return {k for n in [name] + list(entry.get("aliases") or []) for k in keys(n)}


def entry_name_keys(name, entry):
    """(whole keys, bracket keys) of an entry: its name's and its aliases' (name_keys); a key whole for one is whole."""
    pairs = [name_keys(n) for n in [name] + list(entry.get("aliases") or [])]
    whole = frozenset().union(*(w for w, _ in pairs))
    return whole, frozenset().union(*(p for _, p in pairs)) - whole


class _Index:
    """The lookup keys of the person's entries and how a name matches them. Built from names.json (when there is one)
    and the entries' own names and aliases, so a hand-added entry is found too. A key is whole or a bracket key
    (name_keys); a match needs a whole key on one side (_one). A names.json key that is neither key of its entry is
    an alias's (employer.py alias). A key or pair in the older form (load_older) is matched with that form's keys of
    the name (_legacy_keys); an older form of the entry's own key is left out (its keys today find it)."""

    def __init__(self, employers, names, not_same, older=(), older_pairs=()):
        self.employers = employers
        self.pos = {n: i for i, n in enumerate(employers)}
        self.older_pairs = set(older_pairs)
        self.not_same = set(not_same) - self.older_pairs
        own = {n: entry_name_keys(n, e) for n, e in employers.items()}
        legacy = {n: {x for m in [n] + list(e.get("aliases") or []) for x in _legacy_keys(m, True)}
                  for n, e in employers.items()}
        self.whole_to, self.part_to, self.old_alias_to = {}, {}, {}
        for k, n in names.items():
            if n not in employers:
                continue
            whole, parts = own[n]
            if k in parts:
                self.part_to.setdefault(k, n)
            elif k in whole or k not in older:
                self.whole_to.setdefault(k, n)  # an entry's key, or an alias's written in today's form
            elif k not in legacy[n]:
                self.old_alias_to.setdefault(k, n)  # an alias's key in the older form
        for n, (whole, parts) in own.items():
            for k in whole:
                self.whole_to.setdefault(k, n)
            for k in parts:
                self.part_to.setdefault(k, n)
        self.key_to = dict(self.old_alias_to, **self.part_to, **self.whole_to)
        # Who an older-form key is: for a pair written by alias --not before 0.81.0.
        self.legacy_to = dict(self.old_alias_to)
        for n, ks in legacy.items():
            for k in ks:
                self.legacy_to.setdefault(k, n)
        self.groups = [(n, own[n]) for n, e in employers.items() if e.get("group")]
        self.memo = {}

    def match(self, name):
        """(entry name, how, possible): exact (a key of the name is a key of an entry, whole on one side), group (a
        group entry covers the name), possible (see _possible; entry name None) or none."""
        if name in self.memo:
            return self.memo[name]
        pair = name_keys(name)
        wanted = pair[0] | pair[1]
        exact = {self.whole_to[k] for k in wanted if k in self.whole_to} | \
            {self.part_to[k] for k in pair[0] if k in self.part_to}
        old = _legacy_keys(name, True)
        if not exact:
            # An alias saved before 0.81.0: its key in that form, matched with the name's keys in that form.
            exact = {self.old_alias_to[k] for k in old if k in self.old_alias_to}
        if exact:
            out = (min(exact, key=self.pos.get), "exact", [])
        else:
            cover = [n for n, ks in self.groups if _covers(ks, pair)]
            if cover:
                out = (min(cover, key=self.pos.get), "group", [])
            else:
                possible = self._possible(wanted, old)
                out = (None, "possible" if possible else "none", possible)
        self.memo[name] = out
        return out

    def _possible(self, wanted, old=()):
        """Entries with a key that holds all words of a key of the name as whole words, or the other way round, or is
        at least SIMILAR alike; pairs in not_same left out (an older-form pair by the name's older-form keys, old).
        Sorted by name, at most MAX_POSSIBLE."""
        found = set()
        # A saved employer marked different (alias --not) is never offered, by any of its keys: the pairs are whole
        # names, while a name in brackets adds keys of its own. Seen: after alias --not, check still named it.
        apart = {self.key_to.get(k) for p in self.not_same if p & set(wanted) for k in p if k not in wanted}
        apart |= {self.legacy_to.get(k) for p in self.older_pairs if p & set(old) for k in p if k not in old}
        sm = difflib.SequenceMatcher(autojunk=False)
        for wk in sorted(wanted):
            ww = set(wk.split())
            sm.set_seq2(wk)
            for ck, owner in self.key_to.items():
                if owner in found or owner in apart or ck == wk or frozenset((wk, ck)) in self.not_same:
                    continue
                cw = set(ck.split())
                if ww <= cw or cw <= ww:
                    found.add(owner)
                    continue
                sm.set_seq1(ck)
                if sm.real_quick_ratio() >= SIMILAR and sm.quick_ratio() >= SIMILAR and sm.ratio() >= SIMILAR:
                    found.add(owner)
        return [{"name": n, "verdict": self.employers[n].get("verdict", "")} for n in sorted(found)[:MAX_POSSIBLE]]


_INDEX = {}


def own_index(env, employers):
    """The _Index of an employers dict, rebuilt when the dict or names.json changed."""
    sig = (_signature(names_path(env)), len(employers))
    if _INDEX.get("employers") is not employers or _INDEX.get("sig") != sig:
        names, not_same = load_names(env)
        older, older_pairs = load_older(env)
        _INDEX.update(employers=employers, sig=sig, index=_Index(employers, names, not_same, older, older_pairs))
    return _INDEX["index"]


def own_match(env, name, employers=None):
    """(entry name, summary entry, how, possible) for the person's own entries: how is exact | group | possible |
    none; the entry only for exact and group; possible: [{name, verdict}] only when how is possible."""
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    entry_name, how, possible = own_index(env, employers).match(name)
    return entry_name, employers.get(entry_name), how, possible


def find_own(env, name, employers=None):
    """(entry name, summary entry) of the person's entry that has the name (exact, else a group's), else (None, None)."""
    entry_name, entry, _, _ = own_match(env, name, employers)
    return entry_name, entry


def find_entry(entries, name):
    """The entry of a [{name, aliases}] list (the shared blacklist) or a {name: entry} dict that matches the name, else
    None. An exact match wins; then an entry marked "group": true matches every name that starts with its own (its
    units: "Acme" covers "Acme Cloud Services"). The person's own entries go through find_own."""
    wanted = name_keys(name or "")
    items = list(entries.items()) if isinstance(entries, dict) else \
        [(e.get("name", ""), e) for e in entries if isinstance(e, dict)]
    for entry_name, entry in items:
        names = [entry_name] + list(entry.get("aliases") or [])
        if any(_one(wanted, name_keys(n)) for n in names):
            return entry_name, entry
    for entry_name, entry in items:
        if entry.get("group") and covered_by(name, [entry_name] + list(entry.get("aliases") or [])):
            return entry_name, entry
    return None, None


def covered_by(name, names):
    """A group's name covers the employer's name, a part of it in brackets, or any of them that starts with it as
    whole words: "Acme" covers "Acme Cloud Services" (and "Nova" also "Nova Path", another company). A bracket part
    on both sides alone never covers (_covers)."""
    mine = name_keys(name or "")
    return any(_covers(name_keys(n), mine) for n in names)


def status_text(check):
    """A check's line in the summary's status map: 'flagged direct' | 'flagged indirect' | 'clear' | 'unknown' (a
    flagged one with no level too: as_read)."""
    status = as_read(check).get("status") if isinstance(check, dict) else None
    if status == "flagged":
        return "flagged " + str(check["level"])
    return status if status in ("clear", "unknown") else "unknown"


def split_entry(entry):
    """(summary entry, {scope: data}) of a merged entry. The summary keeps everything but the checks and the
    environment, and gets a status map; checks.json holds the checks without their history, history.json
    {category: history}, environment.json the finding. A scope with nothing to hold, or an empty value, stays inline
    in the summary, so expand_entry gives the entry back exactly."""
    summary = {k: v for k, v in entry.items() if k not in ("checks", "environment")}
    parts = {}
    checks = entry.get("checks")
    if isinstance(checks, dict) and checks:
        held, history = {}, {}
        for cat, check in checks.items():
            if isinstance(check, dict) and check.get("history"):
                check = dict(check)
                history[cat] = check.pop("history")
            held[cat] = check
        parts["checks"] = held
        if history:
            parts["history"] = history
        summary["status"] = {cat: status_text(c) for cat, c in checks.items()}
    elif "checks" in entry:
        summary["checks"] = checks
    if entry.get("environment"):
        parts["environment"] = entry["environment"]
    elif "environment" in entry:
        summary["environment"] = entry["environment"]
    return copy.deepcopy(summary), copy.deepcopy(parts)


def _scope_file(env, entry, scope):
    """The content of an entry's detail file for a scope; None when the entry links none; {} for a missing history."""
    rel = (entry.get("details") or {}).get(scope)
    if not rel:
        return None
    data = _read_cached(detail_path(env, rel, scope))
    if data is None:
        if scope == "history":
            return {}
        raise SystemExit(f"the entry links {rel}, which does not exist in {employers_dir(env)}")
    return data


def expand_entry(env, entry, scopes=("checks", "environment")):
    """A copy of a summary entry with the given scopes merged back from its detail files, opening only those files.
    An entry without "details" is returned as it is (without the checks' history unless "history" is asked for)."""
    split = bool(entry.get("details"))
    out = copy.deepcopy({k: v for k, v in entry.items() if not (split and k in ("details", "status"))})
    if not split:
        if "history" not in scopes:
            for check in (out.get("checks") or {}).values():
                if isinstance(check, dict):
                    check.pop("history", None)
        return out
    for scope in ("checks", "environment"):
        if scope in scopes:
            data = _scope_file(env, entry, scope)
            if data is not None:
                out[scope] = copy.deepcopy(data)
    if "history" in scopes:
        for cat, history in (_scope_file(env, entry, "history") or {}).items():
            if isinstance(out.get("checks", {}).get(cat), dict):
                out["checks"][cat]["history"] = copy.deepcopy(history)
    return out


def entry_checks(env, entry, facts=True, history=False):
    """The checks of a summary entry: {category: check}. facts="flagged": a category the summary says is not flagged
    comes as {status} only, and a split entry with none flagged opens no file."""
    if entry.get("details") and facts == "flagged":
        status = entry.get("status") or {}
        if not any(str(s).startswith("flagged") for s in status.values()):
            return {c: {"status": str(s).split()[0]} for c, s in status.items()}
    return (expand_entry(env, entry, ("checks", "history") if history else ("checks",)).get("checks") or {})


def entry_environment(env, entry):
    """The saved working-environment finding of a summary entry, else None; opens only environment.json."""
    return expand_entry(env, entry, ("environment",)).get("environment") or None


def merged_entries(env, scopes=("checks", "environment")):
    """[(name, merged entry)] of every entry, for a command that needs all of them (the usage report, merge). Opens the
    detail files of every entry: nothing else should."""
    out = [(n, expand_entry(env, e, scopes)) for n, e in checks_file(env).get("employers", {}).items()]
    for _, entry in out:
        if isinstance(entry.get("checks"), dict):
            entry["checks"] = {c: as_read(k) for c, k in entry["checks"].items()}
    return out


def _folder_of(entry):
    for rel in (entry.get("details") or {}).values():
        if isinstance(rel, str) and DETAIL_PATH.match(rel):
            return rel.rsplit("/", 1)[0]
    return ""


def _folders_used(employers):
    return {f.split("/", 1)[1].lower() for f in (_folder_of(e) for e in employers.values()) if f}


def split_mode(data):
    """Whether the file is split: any entry has details. New entries then get detail files too."""
    return any(isinstance(e, dict) and e.get("details") for e in data.get("employers", {}).values())


def _stage_entry(env, data, name, entry, files):
    """Put a merged entry in data["employers"][name], writing nothing. In a split file the entry is split and files
    ({path: detail, or None for a detail file to remove}) gets its detail files; otherwise it stays inline. Returns
    whether it was split."""
    employers = data["employers"]
    old = employers.get(name) or {}
    if not (old.get("details") or split_mode(data)):
        employers[name] = entry
        return False
    summary, parts = split_entry(entry)
    folder = _folder_of(old) or "employers/" + file_name(name, _folders_used(employers))
    links = {}
    for scope in SCOPES:
        rel = f"{folder}/{scope}.json"
        path = detail_path(env, rel, scope)
        if scope in parts:
            files[path] = parts[scope]
            links[scope] = rel
        elif (old.get("details") or {}).get(scope):
            files[path] = None
    if links:
        summary["details"] = links
    employers[name] = summary
    return True


def save_entries(env, data, base, entries, ids, first=None):
    """The one writer of merged entries (0.101.0): one save of EMPLOYER_CHECKS with the employer files it changes, under
    the summary's lock. Each entry ({name: merged entry}, in order) is staged into data; the base and the change are
    checked (recordlib.checked: STALE, exit 3; REFUSED, exit 1) before any file; then first() (a backup), each changed
    detail file, names.json (the split entries' keys) and the summary last. A refused save leaves every file as it
    was. Returns the summary's new fingerprint. Example: save_entries(env, data, base, {"Acme": entry}, ["Acme"])."""
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):
        files, split = {}, []
        for name, entry in entries.items():
            if _stage_entry(env, data, name, entry, files):
                split.append(name)
        plans = recordlib.checked(env, [("employer-checks", data, base, list(ids))], indent=1)
        if first:
            first()
        done = []
        _WRITES[0] += 1  # every entry write of this process: the cached views of the records are read again
        for path, detail in files.items():
            if detail is not None:
                write_detail(path, detail)
                done.append(path)
            elif os.path.exists(path):
                if not recordlib.retried_remove(path):
                    raise SystemExit(f"{path} cannot be removed: the summary is unchanged")
                done.append(path)
            _FILES.pop(path, None)
        if split:
            names, not_same = load_names(env)
            merged = dict(names)
            for name in split:
                for k in entry_keys(name, data["employers"][name]):
                    merged.setdefault(k, name)
            if merged != names or not os.path.exists(names_path(env)):
                save_names(env, merged, not_same)
                done.append(names_path(env))
        return recordlib.written(env, plans, recordlib.caller(), before=done)[0]


def plan_split(env, data):
    """(summary file content, {rel: detail}, names, stats) for the entries not split yet that have something to move
    (checks or an environment). Writes nothing."""
    employers = data.get("employers", {})
    used = _folders_used(employers)
    summaries, files, moved = {}, {}, 0
    for name, entry in employers.items():
        if entry.get("details") or not (entry.get("checks") or entry.get("environment")):
            summaries[name] = entry
            continue
        folder = "employers/" + file_name(name, used)
        summary, parts = split_entry(entry)
        summary["details"] = {scope: f"{folder}/{scope}.json" for scope in parts}
        files.update({f"{folder}/{scope}.json": part for scope, part in parts.items()})
        summaries[name] = summary
        moved += 1
    names, pairs = load_names(env)
    names = dict(names)
    collisions = 0
    for name, entry in summaries.items():
        for k in entry_keys(name, entry):
            if names.setdefault(k, name) != name:
                collisions += 1
    out = dict(data, employers=summaries)
    size = lambda d: len(json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8"))
    stats = {"entries": len(employers), "moved": moved, "files": len(files), "keys": len(names),
             "collisions": collisions, "detail_bytes": sum(size(d) for d in files.values()),
             "before_bytes": size(data), "after_bytes": size(out)}
    return out, files, names, pairs, stats


def split_proof(env, original, summaries):
    """The name of the first entry moved by this run whose merged view (read back from disk) is not the original
    entry, else None. Entries that already had details are skipped."""
    for name, entry in original.items():
        if entry.get("details"):  # split by an earlier run: this run did not move it
            continue
        if expand_entry(env, summaries[name], SCOPES) != entry:
            return name
    return None


def backup_checks(path, kind):
    """Copy a file to '<path>.before-<kind>-<today>.json' (numbered when that exists); returns the backup's path."""
    backup, n = f"{path}.before-{kind}-{today()}.json", 1
    while os.path.exists(backup):
        n += 1
        backup = f"{path}.before-{kind}-{today()}-{n}.json"
    shutil.copy2(path, backup)
    return backup


def apply_split(env, path, data, base):
    """Split the summary as plan_split plans it, under the summary's lock (0.101.0: names.json read again there): the
    base and the change checked first (STALE, REFUSED: nothing written), then a backup, the detail files, the proof
    read back from disk, and only then names.json and the summary. On a mismatch SystemExit names the entry and the
    summary is left as it was. Returns the backup. base: the summary's fingerprint as read (recordlib)."""
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):
        summaries, files, names, pairs, _ = plan_split(env, data)
        plans = recordlib.checked(env, [("employer-checks", summaries, base, ())], indent=1)
        backup = backup_checks(path, "split")
        done = []
        for rel, detail in files.items():
            done.append(detail_path(env, rel, rel.rsplit("/", 1)[1][:-5]))
            write_detail(done[-1], detail)
        _FILES.clear()
        bad = split_proof(env, data["employers"], summaries["employers"])
        if bad is not None:
            raise SystemExit(f"the merged view of {bad!r} differs from the original: the summary and names.json are "
                             f"unchanged (detail files were written beside it; the backup is {backup})")
        save_names(env, names, pairs)
        recordlib.written(env, plans, recordlib.caller(), before=done + [names_path(env)])
    return backup


def apply_repair(env, path, data, changed, base):
    """Write repair-clear's changed merged entries ({name: entry}) in one save_entries: after its checks, the summary
    backed up, and each split employer's checks.json beside itself, then the entries and the summary. base: as in
    apply_split."""
    olds = [detail_path(env, data["employers"][name]["details"]["checks"], "checks") for name in changed
            if (data["employers"][name].get("details") or {}).get("checks")]

    def backups():
        backup_checks(path, "repair")  # numbered: a second run on one day keeps the first run's copy
        for old in olds:
            backup_checks(old, "repair")
    save_entries(env, data, base, changed, list(changed), first=backups)


def _decision_lists(env, name):
    """(the decisions of the first group entry covering the name, other than its own entry; its own entry's)."""
    employers = checks_file(env).get("employers", {})
    own_name, own = find_own(env, name, employers)
    for entry_name, entry in employers.items():
        if entry_name != own_name and entry.get("group") and entry.get("decisions")                 and covered_by(name, [entry_name] + list(entry.get("aliases", []))):
            return entry["decisions"], (own or {}).get("decisions") or []
    return [], (own or {}).get("decisions") or []


def _in_force(decisions):
    whole, per = None, {}
    for d in decisions:
        if not isinstance(d, dict) or d.get("verdict") not in DECISIONS:
            continue
        if d.get("category"):
            per[d["category"]] = d
        else:
            whole, per = d, {}
    return whole, per


def decisions_in_force(env, name):
    """(employer decision or None, {category: decision}): a decision that names a category covers that category; one
    with none covers the employer, and replaces every earlier one. Example: exclude (defence), then allow (climate):
    defence is excluded, climate allowed, any other category judged by the rules. A covering group's decisions come
    first, then the unit's own: the unit's decision with no category wins (the person allows one unit), its category
    decision never allows what the group excludes."""
    group, own = _decision_lists(env, name)
    whole, per = _in_force(own)
    if whole:
        return whole, per
    whole, out = _in_force(group)
    for cat, d in per.items():
        if d["verdict"] == "allow" and ((whole or {}).get("verdict") == "exclude"
                                        or (out.get(cat) or {}).get("verdict") == "exclude"):
            continue  # the group excludes it: a unit's category allow does not lift that
        out[cat] = d
    return whole, out


def _decided(d):
    why = f" ({d['category']})" if d.get("category") else ""
    return f"the person decided {d['verdict']} on {d.get('date', '?')}{why}"


HELD_FROM = ("screen", "tracker")


# An entry's one "held" (0.85.0) holds two kinds apart: {verdict: exclude, date, from, categories} (an exclusion no
# check carries), or {verdict: discuss, date, from, categories} (the middle state: an exclusion that rested on
# findings of those categories); both: the exclude one with a "discuss" part {date, from, categories}.
HELD_VERDICTS = ("exclude", "discuss")


def _held(entry):
    """The entry's held exclusion (its exclude kind), else None."""
    found = (entry or {}).get("held")
    return found if isinstance(found, dict) and found.get("verdict") == "exclude" else None


def _floor(entry):
    """The entry's discuss kind (0.85.0): {verdict: discuss, date, from, categories}, else None."""
    found = (entry or {}).get("held")
    if not isinstance(found, dict):
        return None
    if found.get("verdict") == "discuss":
        return found
    part = found.get("discuss")
    return dict(part, verdict="discuss") if found.get("verdict") == "exclude" and isinstance(part, dict) else None


def merge_held(old, new):
    """One entry's held after new is written over old (each a held, either kind, or None): each kind widened, never
    narrowed (_widened), and never turned into the other: an exclude kind with the discuss kind as its "discuss" part;
    else the discuss kind alone. Example: exclude [climate] and discuss [defence]: {verdict: exclude, categories:
    [climate], discuss: {date, from, categories: [defence]}}."""
    exc = [h for h in (_held({"held": old}), _held({"held": new})) if h]
    disc = [h for h in (_floor({"held": old}), _floor({"held": new})) if h]
    keep = None
    if exc:
        keep = {k: v for k, v in exc[0].items() if k != "discuss"}
        for h in exc[1:]:
            keep["categories"] = _widened(keep.get("categories") or [], h.get("categories") or [])
    floor = None
    if disc:
        floor = {k: v for k, v in disc[0].items() if k in ("date", "from", "categories")}
        for h in disc[1:]:
            floor["categories"] = _widened(floor.get("categories") or [], h.get("categories") or [])
    if keep and floor:
        return dict(keep, discuss=floor)
    return keep or (dict(floor, verdict="discuss") if floor else None)


def helds_of(env, name, employers=None, part=None):
    """[(entry name, held exclusion, own)] that count for a name: its own entry's (match exact), and the
    covering group's beside it, as the person's decisions are read (_decision_lists): a unit taken out on its group's
    held stays excluded when it later gets an entry of its own. own: the name's own entry's. part: _held (the exclude
    kind, default) or _floor (the discuss kind)."""
    part = part or _held
    entry_name, entry, how, _ = own_match(env, name, employers)
    out = []
    if how == "exact" and part(entry):
        out.append((entry_name, part(entry), True))
    if how in ("exact", "group"):
        # For every exact entry, a group-marked one too: EVERY group entry that covers
        # the name (other than its own entry), not the first one: a match takes the first in the file, a held on a
        # second covering group counts too.
        for group_name, group in group_covers(env, name, employers, entry_name if how == "exact" else None):
            if part(group):
                out.append((group_name, part(group), False))
    return out


def held_of(env, name, employers=None):
    """The first held that counts for a name (helds_of, the exclude kind, else the discuss kind), else None: whether
    one is there at all."""
    found = helds_of(env, name, employers) or helds_of(env, name, employers, _floor)
    return found[0][1] if found else None


def standing_helds(env, name, employers=None, part=None):
    """helds_of's that stand, where decide reads them. The name's own held: by the decisions on the name itself only
    (its whole allow, or its category allows, never its group's). A group's held: by that group's
    decisions (its whole allow or category allows), or the name's own whole allow (the person allows the unit as a
    whole); a unit's category allow never lifts what its group holds, as with decisions. A group's
    held by the holder's OWN decision list, never by a group that covers the holder. part: _held (the exclusions,
    default) or _floor (the discuss parts, lifted alike)."""
    own_list = _own_decisions(env, name, employers)
    own_whole, own_per = _in_force(own_list)
    out = []
    for owner, found, own in helds_of(env, name, employers, part):
        whole, per = (own_whole, own_per) if own else _in_force(_own_decisions(env, owner, employers))
        if not own and own_whole and own_whole["verdict"] == "allow":
            continue
        if whole and whole["verdict"] == "allow":
            continue
        if held_stands(found, per):
            out.append((owner, found, own))
    return out


def _own_decisions(env, name, employers=None):
    """The decisions of the name's own entry (match exact), else [] (never a covering group's, which
    find_own gives for a name with no entry of its own)."""
    _, entry, how, _ = own_match(env, name, employers)
    return ((entry or {}).get("decisions") or []) if how == "exact" else []


def held_stands(found, per):
    """Whether a held exclusion stands under the person's category decisions in force (per): it does unless every
    category it names has their allow; one that names none always stands."""
    cats = found.get("categories") if isinstance(found.get("categories"), list) else []
    return not (cats and all((per.get(c) or {}).get("verdict") == "allow" for c in cats))


def held_reason(found):
    """decide's reason for a held exclusion: "held: exclude from the screen of 2026-12-05 (defence)"."""
    cats = found.get("categories") if isinstance(found.get("categories"), list) else []
    return f"held: exclude from the {found.get('from', '?')} of {found.get('date', '?')}" + (
        f" ({', '.join(map(str, cats))})" if cats else "")


def group_covers(env, name, employers=None, but=None):
    """[(entry name, summary entry)] of every group entry covering a name, in the file's order, but the entry named
    but. Example: "Yew" and "Yew Cloud", both groups, cover "Yew Cloud Labs"; own_match takes "Yew"."""
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    mine = name_keys(name or "")
    return [(n, employers[n]) for n, ks in own_index(env, employers).groups if n != but and _covers(ks, mine)]


def group_cover(env, name, employers=None, but=None):
    """(entry name, summary entry) of the first group entry covering a name, other than the entry named but, else
    (None, None)."""
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    mine = name_keys(name or "")
    found = [n for n, ks in own_index(env, employers).groups if n != but and _covers(ks, mine)]
    return (found[0], employers[found[0]]) if found else (None, None)


def joined(env, one, two, employers=None):
    """Whether two employer names are one employer or joined (0.115.0: a to-do's closes=<on>@employer): same(), else
    the one entry of the person's that both find (an alias in names.json, employer.py alias; a group's unit), else a
    group entry covering both. A job's process (PIPELINE same_as) joins its jobs too: its callers ask that first.
    Example: "Acme" and "Globex" after employer.py alias "Acme" "Globex"; "Initech" and "Initech Cloud" under the
    group "Initech"."""
    if same(one, two):
        return True
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    if not employers:
        return False
    a, b = own_match(env, one, employers), own_match(env, two, employers)
    if a[0] is not None and a[0] == b[0] and a[2] in ("exact", "group") and b[2] in ("exact", "group"):
        return True
    return bool({n for n, _ in group_covers(env, one, employers)} & {n for n, _ in group_covers(env, two, employers)})


def lookup(env, name, facts=True, history=False, employers=None):
    """Every known check for an employer: {category: dict(check, origin=shared|own)}; own results win. Opens only that
    employer's checks.json (and history.json with history=True). facts="flagged": see entry_checks. A unit with an
    entry of its own (example: "Acme Cloud" beside the group "Acme") takes the group's check for a category it has
    no result in."""
    out = {}
    _, shared = find_entry(blacklist().get("employers", []), name)
    for cat, check in ((shared or {}).get("checks") or {}).items():
        if isinstance(check, dict):  # a check that is no object is none (0.81.1)
            out[cat] = dict(as_read(check), origin="shared")
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    entry_name, own, how, _ = own_match(env, name, employers)
    mine = {c: as_read(k) for c, k in entry_checks(env, own or {}, facts, history).items() if isinstance(k, dict)}
    if how == "exact" and not (own or {}).get("group"):
        _, group = group_cover(env, name, employers, entry_name)
        for cat, check in entry_checks(env, group or {}, facts, history).items():
            if not isinstance(check, dict):
                continue
            check = as_read(check)
            if cat not in mine or (mine[cat].get("status") == "unknown" and check.get("status") != "unknown"):
                mine[cat] = check
    for cat, check in mine.items():  # a check that is no object is none (0.81.1: a ValueError in every reader)
        if cat not in out or check.get("status") != "unknown":
            out[cat] = dict(check, origin="own")
    return out


def check_inputs(env):
    """(rules, the summary's employers): what employer.py check reads once for every name, and the collector's stage
    a by the same call (0.89.0). A file that cannot be read ends in its own line (SystemExit)."""
    return rules(env), checks_file(env).get("employers", {})


def check_view(env, name, rule_set=None, full=False, employers=None):
    """What employer.py check prints for a name: {name, match, matched, verdict, reasons, never_checked, checks, unknown,
    recheck, has_environment, possible}; full adds the environment finding and each check's history. A possible match with no
    exact or group match turns an "allow" into "discuss" ("possible match: <name> (<verdict>)"): never a silent allow.
    recheck: the categories whose second check is due (second_check_due; none once the person decided); while one is
    due, an "allow" is "discuss" too."""
    rule_set = rule_set or rules(env)
    employers = checks_file(env).get("employers", {}) if employers is None else employers
    entry_name, entry, how, possible = own_match(env, name, employers)
    checks = lookup(env, name, history=full, employers=employers)
    verdict, reasons, recheck = decide_due(env, name, checks, rule_set)
    for p in possible:
        reasons.append(f"possible match: {p['name']} ({p['verdict'] or 'no verdict'})")
    if possible and verdict == "allow":
        verdict = "discuss"
    shared = find_entry(blacklist().get("employers", []), name)[1] or {}
    saved = bool((entry or {}).get("details", {}).get("environment") or (entry or {}).get("environment"))
    # Never checked: no shared entry, no finding (flagged or clear, its own or its group's), no decision of the
    # person's and no held exclusion. It goes on (only an excluded employer stops); it is checked when it answers with a
    # hiring step, and the run report counts it. 0.85.0: an entry that holds only a limit, an environment finding or
    # unknown checks is never checked too (before, "known": no lookup, no cheap check ran). A possible match is not.
    whole, per = decisions_in_force(env, name) if how != "none" else (None, {})
    never = how != "possible" and not shared and not whole and not per and not held_of(env, name, employers) \
        and not any(k.get("status") in ("flagged", "clear") for k in checks.values())
    if never:
        reasons.append("unknown, never checked: looked up in the list only; checked when it answers with a hiring step")
    out = {"name": name, "match": how, "matched": entry_name or "", "verdict": verdict, "reasons": reasons,
           "never_checked": never,
           "checks": checks,
           "unknown": [c for c in rule_set["categories"] if checks.get(c, {}).get("status", "unknown") == "unknown"],
           "recheck": recheck, "opinion": has_opinion(entry),
           "has_environment": saved or bool(shared.get("environment")), "possible": possible}
    leads = research(name)
    if leads:
        out["research"] = leads
    if full:
        out["environment"] = environment_of(env, name, own={"employers": employers})
    return out


def exclusion_note(view, rule_set):
    """The note of a job whose employer is excluded (employer.py check --record, and the collector's stage a):
    "employer excluded: " and the excluding categories' labels, or the category of the person's decision. Example:
    "employer excluded: Defence"."""
    labels = [r.split(": ", 1)[1].split(" (")[0] for r in view["reasons"] if r.startswith("exclude: ")]
    for r in view["reasons"]:
        decided = re.fullmatch(r"the person decided exclude on \S+(?: \(([^)]+)\))?", r)
        if decided and not labels:
            cat = decided.group(1) or ""
            labels = [(rule_set["categories"].get(cat) or {}).get("label") or cat or "your decision"]
        if r.startswith("held: ") and not labels:
            labels = ["when screened"]  # a held exclusion (0.85.0): no check carries it
    return "employer excluded: " + (", ".join(dict.fromkeys(labels)) or "the employer rules")


def recheck_of(env, name, checks, rule_set):
    """The categories of an employer whose second check is due; none when the person decided on the employer, and
    none in a category they decided (decisions_in_force)."""
    whole, per = decisions_in_force(env, name)
    if whole:
        return []
    return [c for c, k in checks.items() if c in rule_set["categories"] and c not in per
            and second_check_due(rule_set, c, k)]


def decide_due(env, name, checks, rule_set=None):
    """(verdict, reasons, due): decide(), and while a second check is due (due: its categories) an "allow" is
    "discuss": never an allow on a level the person's own rules have not judged yet. check_view and track.py sync use
    it; recheck_running saves only decide()'s verdict and lists the due categories apart."""
    rule_set = rule_set or rules(env)
    verdict, reasons = decide(env, name, checks, rule_set)
    due = recheck_of(env, name, checks, rule_set)
    if due:
        reasons = reasons + ["second check due: " + ", ".join(due)]
        if verdict == "allow":
            verdict = "discuss"
    return verdict, reasons, due


def pipeline_row(pipeline, job_id):
    """A job's PIPELINE row; a row marked same_as follows that row. A row that is no object is none; a same_as that is
    no text names no row (0.81.1: a list was a TypeError), as trackerlib.pipeline_entry reads it."""
    p = (pipeline or {}).get(job_id) or {}
    if not isinstance(p, dict):
        return {}
    same = p.get("same_as")
    shared = (pipeline or {}).get(same) if isinstance(same, str) and same else None
    return shared if isinstance(shared, dict) and shared else p


def set_own(env, name, cat, own_level, why=""):
    """Record the second check of one category: own_level (direct | indirect | none), own_why (the rule it meets) and
    today's date beside the finding, which stays as found. A finding only the shared list holds is copied into the
    person's own record first. Returns the check written."""
    if own_level not in OWN_LEVELS:
        raise SystemExit(f"own level must be one of {', '.join(OWN_LEVELS)}")
    found = lookup(env, name).get(cat)
    if not found or found.get("status") != "flagged":
        raise SystemExit(f"{name} has no finding in {cat}: a second check judges a finding")
    check = {k: v for k, v in found.items() if k not in ("origin", "history")}
    check.update(own_fields(rules(env), cat, own_level, why))
    record(env, name, {cat: check})
    return check


def running(jobs, pipeline):
    """{employer: [job]} of the applications sent and still running: tracker status submitted (or a PIPELINE row), and
    a PIPELINE stage that is not rejected, closed or declined (a row marked same_as follows that row)."""
    out = {}
    for job in jobs:
        p = pipeline_row(pipeline, job.get("id"))
        if (job.get("status") == "submitted" or job.get("id") in pipeline) and p.get("stage") not in ENDED:
            out.setdefault(job.get("company") or "", []).append(job)  # a job with "company": null counts under ""
    return out


def at_limit(env, jobs):
    """{employer name: (limit, sent)} for each employer whose stated application limit (employer.py limit; example:
    "at most 3 applications in 90 days") its submitted jobs reach: its other roles are left out of the funnel and
    never prepared. With a window (limit.days) only the jobs sent in the last that many days count, so the limit
    ends by itself; a sent job with no applied date counts. Without one every sent job counts, until `limit "<name>"
    0`. A job counts by any shared lookup key ("Acme" and "Acme GmbH")."""
    out = {}
    for name, entry in (checks_file(env).get("employers") or {}).items():
        limit = entry.get("limit") if isinstance(entry.get("limit"), dict) else {}
        cap, days = limit.get("max"), limit.get("days")
        if not isinstance(cap, int) or cap < 1:
            continue
        since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat() if isinstance(days, int) else ""
        mine = name_keys(name)
        sent = sum(1 for j in jobs if j.get("status") == "submitted" and _one(name_keys(j.get("company") or ""), mine)
                   and (not since or not j.get("applied") or str(j["applied"])[:10] >= since))
        if sent >= cap:
            out[name] = (cap, sent)
    return out


def limit_hit(name, reached):
    """The at_limit() line for an employer name, or "": "Acme: 3 of 3 applications sent (its limit)"."""
    hit = next((k for k in reached if same(k, name or "")), "")
    return f"{hit}: {reached[hit][1]} of {reached[hit][0]} applications sent (its limit)" if hit else ""


def recheck_running(env, jobs, pipeline, write=True):
    """Every employer with a running application, judged again under the person's current rules and records:
    [{employer, saved, now, reasons, recheck, jobs: [{id, title, stage}]}] for those that need the person or a second
    check: the verdict moved to exclude or discuss, or a second check is due. A moved verdict is saved (write), so the
    next run lists it only when it moves again; a move to allow is saved without a line. The verdict compared and
    saved is the one from the findings and levels alone (decide): the "discuss" a due second check gives (decide_due)
    is never saved, so a verdict that stays at "discuss" for a real reason after the second check is still listed."""
    rule_set = rules(env)
    employers = checks_file(env).get("employers", {})
    out = []
    for name, jobs_of in sorted(running(jobs, pipeline).items()):
        if not name:
            continue
        entry_name, entry, how, _ = own_match(env, name, employers)
        # A unit a group covers with no entry of its own: the group's verdict is the one saved for it; a moved one
        # is saved under the unit's name (the group's changes only under its own).
        saved = (entry or {}).get("verdict") or "allow"  # a sent application was allowed when it was sent
        if how != "exact":
            entry_name, entry = None, None
        checks = lookup(env, name, employers=employers)
        verdict, reasons = decide(env, name, checks, rule_set)
        recheck = recheck_of(env, name, checks, rule_set)
        if recheck:
            reasons = reasons + ["second check due: " + ", ".join(recheck)]
        if verdict != saved and write:
            record(env, entry_name or name, verdict=verdict)
            employers = checks_file(env).get("employers", {})
        if (verdict != saved and verdict in ("exclude", "discuss")) or recheck:
            out.append({"employer": name, "saved": saved, "now": verdict, "reasons": reasons, "recheck": recheck,
                        "jobs": [{"id": j.get("id", ""), "title": j.get("title", ""),
                                  "stage": pipeline_row(pipeline, j.get("id")).get("stage", "sent")} for j in jobs_of]})
    return out


# --- shared list updates: the fingerprints of the list the person last took in, and what a new version changes -------
SHARED_SEEN = "shared-seen.json"  # in EMPLOYERS_DIR: the fingerprints of the shared list the person last took in
SHARED_SEEN_ABOUT = ("The shared employer blacklist as the person last took it in (employer.py shared-update): per "
                     "employer and category the check's status and a fingerprint of its fields as found (sha256, 12 "
                     "hex). A new version is compared with it; the findings themselves stay in the plugin's list.")


def has_opinion(entry):
    """Whether the person gave an opinion on an employer: a decision (employer.py decide, or an answer on the
    Questions page) or a finding they stated themselves (employer.py record --person), which set "opinion" (its date);
    an older entry with a decision counts too."""
    return bool((entry or {}).get("opinion") or (entry or {}).get("decisions"))


def _found(check):
    """A check's fields as found (no date, no second check): what a shared-list version is compared on."""
    return {k: check[k] for k in FOUND_FIELDS if isinstance(check, dict) and check.get(k) not in (None, "")}


def fingerprint(check):
    """A shared check's fingerprint: '<status text> <sha256 of its fields as found, 12 hex>' ('flagged direct 1a2b...');
    a refreshed date alone keeps it."""
    found = json.dumps(_found(check), sort_keys=True, ensure_ascii=False)
    return f"{status_text(check)} {hashlib.sha256(found.encode('utf-8')).hexdigest()[:12]}"


def shared_fingerprints(shared):
    """What shared-seen.json keeps of a version of the shared list: {_about, employers: {name: {aliases, checks:
    {category: fingerprint}}}}."""
    return {"_about": SHARED_SEEN_ABOUT,
            "employers": {e.get("name", ""): {"aliases": list(e.get("aliases") or []),
                                               "checks": {c: fingerprint(k) for c, k in (e.get("checks") or {}).items()}}
                          for e in shared.get("employers", [])}}


def shared_changes(seen, new):
    """[(name, aliases, category, status text before ('none' when there was none), check now or None)] for every
    category check whose fingerprint differs between the kept fingerprints (seen) and a version of the shared list."""
    before = (seen or {}).get("employers") or {}
    out = []
    for e in new.get("employers", []):
        name = e.get("name", "")
        old = (before.get(name) or {}).get("checks") or {}
        for cat in sorted(set(e.get("checks") or {}) | set(old)):
            was, now = old.get(cat), (e.get("checks") or {}).get(cat)
            if was != (fingerprint(now) if now else None):
                out.append((name, list(e.get("aliases") or []), cat, _was_text(was), now))
    names = {e.get("name", "") for e in new.get("employers", [])}
    for name, old in before.items():
        if name not in names:
            out += [(name, list(old.get("aliases") or []), cat, _was_text(was), None)
                    for cat, was in (old.get("checks") or {}).items()]
    return out


def _was_text(print_):
    return print_.rsplit(" ", 1)[0] if print_ else "none"


def _check_text(check):
    return status_text(check) if check else "none"


def valid_shared(cat, check):
    """Whether a shared-list check may enter the person's records, by the rules merge applies: a shared category,
    flagged or clear; a flagged one with a known level and its source link."""
    if cat not in CATEGORIES or not isinstance(check, dict) or check.get("status") not in ("flagged", "clear"):
        return False
    return check["status"] == "clear" or (check.get("level") in LEVELS
                                          and bool(first_link(check.get("source_url"))))  # as counts() reads it


def shared_check(now):
    """A shared-list check as the person's record takes it: its fields as found, dated."""
    return dict(_found(now), checked=now.get("checked") or today())


def still_excluded(env, name, changes, rule_set):
    """True when the employer's verdict is exclude now and stays exclude with all these changes of one shared-list
    version applied together ([(category, the new check, or None: the list dropped it and their own stays)]): such
    changes cannot move it, so nothing is asked. Example: two flagged categories both cleared: allow after: asked."""
    checks = lookup(env, name, facts="flagged")
    if decide(env, name, checks, rule_set)[0] != "exclude":
        return False
    after = dict(checks, **{cat: shared_check(now) for cat, now in changes if now is not None})
    return decide(env, name, after, rule_set)[0] == "exclude"


def stated(entry, check):
    """Whether a check of the person's record is a finding they stated themselves (employer.py record --person): it
    says so (by: person), or the entry's opinion comes from no decision (an older record --person)."""
    return check.get("by") == "person" or bool(entry.get("opinion") and not entry.get("decisions"))


def shared_update(env, new=None, apply=False):
    """Take in a version of the shared list (new; default data/blacklist.json) against the fingerprints of the one the
    person last took in (EMPLOYERS_DIR/shared-seen.json, shared_fingerprints). The first time there are none: only
    they are saved. Then, per changed check of an employer in the person's records:
      no opinion of theirs: the new check replaces their own one in that category, a retraction (flagged to clear)
        too; the old one goes to the history and each updated item is one line in the run report. A check the
        shared list dropped leaves theirs as it is (dropped);
      their opinion: one ask item per employer (every changed category in it), with their setting and a question for
        the Questions page; a change their record already holds needs no question, nor one whose level is unchanged
        (0.82.0), and one that keeps an excluded employer excluded is applied as an update, never asked.
    Changes for employers not in their records, or (with no opinion of theirs) in a category they have no own check
    in, need nothing: lookup reads the shared list (shared_only). An employer with their opinion is asked about a
    change in any category. A check that fails valid_shared is left out (invalid). apply: write the
    updates (EMPLOYER_CHECKS backed up first) and the new fingerprints. Returns {first, unchanged, updated, ask,
    dropped, shared_only, invalid}."""
    path, base = env_path(env, "EMPLOYER_CHECKS"), employers_dir(env)
    if not path or not base:
        raise SystemExit("EMPLOYER_CHECKS is not set in job-search.env")
    seen_path = os.path.join(base, SHARED_SEEN)
    new = blacklist() if new is None else new
    seen, prints = load_json(seen_path, None), shared_fingerprints(new)
    out = {"first": seen is None, "unchanged": seen == prints, "updated": [], "ask": [], "dropped": 0,
           "shared_only": 0, "invalid": 0}
    if seen is None or seen == prints:
        if apply and seen is None:
            save_json(seen_path, prints)
        return out
    rule_set = rules(env)
    labels = {c: s.get("label", c) for c, s in rule_set["categories"].items()}
    employers = checks_file(env).get("employers", {})
    updates, asks, pending = {}, {}, {}  # pending: an opinion employer's changes, judged together below
    for name, aliases, cat, was, now in shared_changes(seen, new):
        if now is not None and not valid_shared(cat, now):
            out["invalid"] += 1  # never enters the records: no source, an unknown level or status, another category
            continue
        entry_name, entry = None, None
        for n in [name] + aliases:
            # Only the employer's own entry: a group entry covering a unit ("Acme" for "Acme Cloud") keeps its record.
            entry_name, entry, how, _ = own_match(env, n, employers)
            if how != "exact":
                entry_name, entry = None, None
            if entry:
                break
        if not entry:
            out["shared_only"] += 1
            continue
        item = {"employer": entry_name, "category": cat, "was": was, "now": _check_text(now),
                "fact": (now or {}).get("fact", ""), "source": (now or {}).get("source_url", "")}
        if (now or {}).get("quick"):
            item["quick"] = True  # shown as "from a quick check": one research pass, a second check is due
        own = entry_checks(env, entry).get(cat)
        if own and _found(own) == _found(now):
            continue  # their record holds this version already: nothing to update or ask
        if has_opinion(entry):
            if now is not None and was == item["now"]:
                continue  # the level is unchanged (0.82.0: "flagged direct -> flagged direct" was asked each run)
            if own and stated(entry, own):
                asks.setdefault(entry_name, (entry, []))[1].append(item)  # their own finding: never replaced unasked
                continue
            pending.setdefault(entry_name, (entry, []))[1].append((cat, item, now))
            continue
        if not own:
            out["shared_only"] += 1
            continue
        if now is None:
            out["dropped"] += 1  # the shared list says nothing now: their own check stays
            continue
        updates.setdefault(entry_name, {})[cat] = shared_check(now)
        out["updated"].append(item)
    # An employer with their opinion, judged once with all its changes (0.82.0): excluded now and still excluded
    # after every one of them, they are applied, never asked; else each is asked.
    for entry_name, (entry, changes) in pending.items():
        if still_excluded(env, entry_name, [(cat, now) for cat, _, now in changes], rule_set):
            for cat, item, now in changes:
                if now is None:
                    out["dropped"] += 1  # the shared list says nothing now: their own check stays
                    continue
                updates.setdefault(entry_name, {})[cat] = shared_check(now)
                out["updated"].append(item)
        else:
            asks.setdefault(entry_name, (entry, []))[1].extend(item for _, item, _ in changes)
    # One question per employer with their opinion, naming every changed category: the page keeps one per employer.
    for entry_name, (entry, items) in asks.items():
        last = (entry.get("decisions") or [None])[-1]
        setting = (f"{last.get('verdict')} since {last.get('date', '?')}" + (
            f" ({last['category']})" if last.get("category") else "") if last
                   else f"a finding you stated on {entry.get('opinion', '?')}")
        changes = "; ".join(f"{labels.get(i['category'], i['category'])}: {i['was']} -> {i['now']}"
                            + (" (from a quick check)" if i.get("quick") else "") for i in items)
        out["ask"].append({"employer": entry_name, "category": items[0]["category"],
                           "categories": list(dict.fromkeys(i["category"] for i in items)), "changes": items,
                           "setting": setting, "fact": items[0]["fact"], "source": items[0]["source"],
                           "question": f"Shared list update for {entry_name}: {changes}. Your setting: {setting}. "
                                       f"Allow, or exclude?"})
    if apply:
        if updates:
            backup_checks(path, "shared-update")
        for entry_name, checks in updates.items():
            record(env, entry_name, checks)
        save_json(seen_path, prints)
    return out


def whole_keys(name):
    """The keys of the whole name only, never of a part in brackets: "Acme Mobile (Examplia)" -> "acme mobile",
    "acme mobile examplia" (not "examplia", which may be another employer's name)."""
    return set(name_keys(name)[0])


def alias(env, saved, other):
    """Add another name's lookup keys to names.json for a saved entry, so that name finds it. Returns the entry name
    and the keys added. SystemExit with a message when the saved name is not an entry or a key belongs to another."""
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):  # names.json read and written as one
        employers = checks_file(env).get("employers", {})
        index = own_index(env, employers)
        name, how, _ = index.match(saved)
        if how != "exact":
            raise SystemExit(f"{saved!r} is not a saved employer name (match: {how}); alias needs the saved name")
        wanted = whole_keys(other)
        if not wanted:
            raise SystemExit(f"{other!r} has no lookup key")
        for k in sorted(wanted):
            owner = index.key_to.get(k)
            if owner and owner != name:
                raise SystemExit(f"the key {k!r} of {other!r} already points to {owner!r}, not {name!r}: nothing "
                                 "changed")
            near = [p["name"] for p in index._possible({k}) if p["name"] != name]
            if near:
                raise SystemExit(f"the key {k!r} of {other!r} is a possible match of {near[0]!r}: settle "
                                 f"{near[0]!r} first (alias or alias --not): nothing changed")
        names, not_same = load_names(env)
        added = sorted(k for k in wanted | entry_keys(name, employers[name]) if names.get(k) != name)
        save_names(env, dict(names, **{k: name for k in added}), not_same, fresh=wanted)  # today's form from now on
        return name, sorted(wanted)


def not_same(env, a, b):
    """Record that two names are different employers, so neither is offered as a possible match of the other. Returns
    the key pairs added."""
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):  # names.json read and written as one
        employers = checks_file(env).get("employers", {})
        index = own_index(env, employers)
        ka, kb = whole_keys(a), whole_keys(b)
        if not ka or not kb:
            raise SystemExit("both names need a lookup key")
        ma, mb = index.match(a), index.match(b)
        if ma[1] == mb[1] == "exact" and ma[0] == mb[0]:
            raise SystemExit(f"{a!r} and {b!r} are the same saved employer: nothing changed")
        names, pairs = load_names(env)
        asked = {frozenset((x, y)) for x in ka for y in kb if x != y}
        new = asked - pairs
        save_names(env, names, pairs | new, fresh_pairs=asked)
        return len(new)


def environment_finding(reviews, rating=None, scale=5, complaints="", source_url=""):
    """A working-environment finding from employee reviews; ValueError when it is not one. complaints: a list or a
    ';'-separated string of topics ("micromanagement; high turnover"). reviews 0: looked and found none."""
    if not str(reviews).isdigit():
        raise ValueError("reviews=<how many reviews> is required: a whole number, 0 when none were found")
    if int(reviews) == 0:
        return {"reviews": 0}
    if rating in (None, "") or not SOURCE_URL.fullmatch(str(source_url)):
        raise ValueError("a finding with reviews needs rating= and source=<url>")
    rating, scale = float(rating), float(scale)
    if not (math.isfinite(rating) and math.isfinite(scale)):  # "inf" would be written as Infinity, no JSON
        raise ValueError("rating and scale are numbers")
    if not 0 < rating <= scale:
        raise ValueError(f"rating {rating:g} is not between 0 and {scale:g}")
    topics = [t.strip() for t in (complaints.split(";") if isinstance(complaints, str) else complaints) if t.strip()]
    if len(topics) > MAX_COMPLAINTS or any(len(t) > MAX_COMPLAINT_LENGTH for t in topics):
        raise ValueError(f"complaints are at most {MAX_COMPLAINTS} topics of a few words, never review text")
    finding = {"rating": rating, "scale": scale, "reviews": int(reviews), "source_url": source_url}
    return dict(finding, complaints=topics) if topics else finding


def environment_from_report(block):
    """A usage report's environment block, held to environment_finding's limits, with its date. Raises ValueError,
    TypeError or AttributeError when it does not pass: a report is foreign text that reaches every person's Claude."""
    checked = block.get("checked")
    if not (isinstance(checked, str) and DATE.fullmatch(checked) and checked <= today()):
        raise ValueError("its date is not a date up to today")
    finding = environment_finding(block.get("reviews", ""), block.get("rating"), block.get("scale", 5),
                                  block.get("complaints") or [], block.get("source_url") or "")
    return dict(finding, checked=checked)


def replaces_environment(old, new):
    """Whether a new finding takes the place of the saved one: "no reviews found" never replaces a rating."""
    return bool(new.get("reviews")) or not (old or {}).get("reviews")


def environment_rank(finding):
    """Orders the findings for one employer: any rating beats "no reviews found", then the newer date."""
    return bool(finding.get("reviews")), finding.get("checked", "")


def environment_of(env, name, shared=None, own=None):
    """The saved working-environment finding for an employer with origin=own|shared, else None: of the person's own and
    the shared list's, a rating before "no reviews found", then the newer, their own on a tie. shared, own: those two
    files, if already read."""
    _, mine = find_own(env, name, (checks_file(env) if own is None else own).get("employers", {}))
    _, theirs = find_entry((blacklist() if shared is None else shared).get("employers", []), name)
    mine = {"environment": entry_environment(env, mine)} if mine else None  # opens only that employer's environment.json
    found = [dict(e["environment"], origin=origin) for e, origin in ((mine, "own"), (theirs, "shared"))
             if (e or {}).get("environment")]
    return max(found, key=environment_rank, default=None)


def excluding(env, name, rule_set=None):
    """What makes the person's rules exclude an employer: [{category, origin, level}], empty when they do not.
    origin: decision (their answer: exclude), shared (a finding from the shared blacklist) or own (their own check)."""
    r = rule_set or rules(env)
    whole, per = decisions_in_force(env, name)  # a decision on a category covers that category alone
    out = ([{"category": "", "origin": "decision"}] if whole and whole["verdict"] == "exclude" else []) + \
        [{"category": c, "origin": "decision"} for c, d in per.items() if d["verdict"] == "exclude"]
    if whole:  # a held standing under a whole allow (a unit's own, under its group's) excludes, as decide
        if whole["verdict"] == "allow" and standing_helds(env, name):
            out.append({"category": "", "origin": "held"})
        return out
    if standing_helds(env, name):  # 0.85.0: an exclusion no check carries (decide reads it alike); a group's too
        out.append({"category": "", "origin": "held"})
    for cat, check in lookup(env, name, facts="flagged").items():
        if not counts(check) or cat not in r["categories"] or cat in per:
            continue
        level = level_of(check)
        if level != "none" and act_for(r["categories"][cat], level) == "exclude":
            out.append({"category": cat, "origin": check.get("origin", "own"), "level": level})
    return out


def excluded_list(env, jobs, pipeline=None):
    """The person's one list of excluded employers, one row each, for the dashboard's Excluded employers: every employer
    their rules or decisions exclude, and every employer of a job the tracker excluded or the person withdrew from on
    their rules. jobs: the tracker's flat job list; pipeline: PIPELINE's {job id: entry}.
    Row: {id, employer, how (Excluded|Withdrawn), by, why, fact, source, since, jobs, n, names (every name the
    employer goes by in the records)}."""
    global blacklist, checks_file
    shared, own = blacklist(), checks_file(env)
    saved = blacklist, checks_file
    blacklist, checks_file = (lambda: shared), (lambda e: own)  # read each file once, not once per employer
    try:
        return _excluded_list(env, jobs, pipeline or {}, own.get("employers", {}))
    finally:
        blacklist, checks_file = saved


def _excluded_list(env, jobs, pipeline, employers):
    r = rules(env)
    labels = {c: s.get("label", c) for c, s in r["categories"].items()}
    rows = {}

    def row_for(name):
        entry_name, entry = find_own(env, name, employers)
        key = entry_name or name
        row = rows.setdefault(key, {"group": bool((entry or {}).get("group")), "jobs": [], "withdrawn": False,
                                    "note": "", "reason": "", "names": [key]})
        if name and name not in row["names"]:
            row["names"].append(name)
        return row

    for job in jobs:
        p = pipeline_row(pipeline, job.get("id"))
        withdrawn = p.get("stage") == "declined" and p.get("why") == "ethics"
        if job.get("status") != "excluded" and not withdrawn:
            continue
        row = row_for(job.get("company") or "")
        row["jobs"].append(job.get("title") or job.get("id") or "a job with no title")
        row["withdrawn"] = row["withdrawn"] or withdrawn
        row["note"] = row["note"] or (job.get("outcome") or "").removeprefix("employer excluded: ")
        row["reason"] = row["reason"] or (p.get("reason") or "" if withdrawn else "")
    for name in employers:
        if excluding(env, name, r):
            row_for(name)

    def group_check(name, cat):
        # A group's unit: the finding may be recorded under the group's own name ("Acme" for "Acme Cloud").
        for entry_name, entry in employers.items():
            if entry_name != name and entry.get("group") and covered_by(name, [entry_name] + list(entry.get("aliases", []))):
                found = entry_checks(env, entry).get(cat) or {}
                if found.get("fact"):
                    return found
        return {}

    out = []
    for name, row in rows.items():
        found = excluding(env, name, r)
        checks = lookup(env, name)
        flagged = [c for c, k in checks.items() if counts(k)]
        decided = [f for f in found if f["origin"] == "decision"]
        found = [f for f in found if f["origin"] != "held"]  # a held exclusion alone: "when screened" (0.85.0)
        if decided:
            # Every decision that excludes it: each one's category, the findings for one with none; since: the last.
            whole, per = decisions_in_force(env, name)
            dates = [d.get("date", "") for d in [whole] + list(per.values()) if d and d["verdict"] == "exclude"]
            wanted = [c for f in found for c in ([f["category"]] if f["category"] else flagged)]
            by, wanted, since = "your decision", list(dict.fromkeys(wanted)), max(dates, default="")
        elif found:
            by, wanted, since = "your rules", [f["category"] for f in found], ""
        else:
            by, wanted, since = "when screened", flagged, ""
        why, facts, sources = [], [], []
        for cat in wanted:
            k = checks.get(cat) if (checks.get(cat) or {}).get("fact") else group_check(name, cat) or checks.get(cat) or {}
            level = level_of(k)
            why.append(labels.get(cat, cat) + {"indirect": " (indirect)", "undecided": " (level undecided)",
                                                "none": " (not a tie by your rules)"}.get(level, ""))
            if k.get("fact"):
                facts.append(k["fact"])
            if k.get("source_url") and k["source_url"] not in sources:
                sources.append(k["source_url"])
            since = since or k.get("checked", "")
        fact = " · ".join(facts) or row["reason"] or row["note"] or "No finding recorded yet: Claude checks it at the next run."
        titles = row["jobs"]
        out.append({"id": name, "employer": name + (" and its group" if row["group"] else ""),
                    "how": "Withdrawn" if row["withdrawn"] else "Excluded", "by": by,
                    "why": "; ".join(why) or "by your rules when the job was screened", "fact": fact,
                    "source": sources[0] if sources else "", "since": since,
                    "jobs": "; ".join(titles[:5]) + (f" and {len(titles) - 5} more" if len(titles) > 5 else ""),
                    "n": len(titles), "names": row["names"]})
    # Withdrawn first (the person had applied), then by name.
    return sorted(out, key=lambda x: (x["how"] != "Withdrawn", x["employer"].lower()))


def excluded_site(site, excluded, companies=()):
    """The row of excluded_list a job site belongs to, or None. A site is an excluded employer's when its name is the
    employer's, when the part after "·" is ("Workday · Acme" is Acme's own site), or, for an employer's own site,
    when every employer of the tracker's jobs on it is excluded. A shared platform ("Greenhouse") is nobody's.
    site: a LOGINS row; excluded: excluded_list's rows; companies: the employers of the tracker's jobs on that login."""
    def hit(name):
        mine = name_keys(name or "")
        return next((x for x in excluded if any(_one(mine, name_keys(n)) for n in x["names"])), None) \
            if mine[0] or mine[1] else None
    name = site.get("name") or site.get("id") or ""
    # A job board's row is nobody's own site, even when an excluded employer has the board's name (jobs at LinkedIn
    # itself): its sign-in serves every employer's jobs on it.
    # A board search's platform ("Greenhouse") or an employer-site platform's bare name ("Workday") is nobody's too.
    # A bare platform name is read as the platform: an excluded employer named so ("Lever") has its row left as it is.
    bare = name.strip()
    if "·" not in name and (BOARD_NAME.search(name) or BOARD_NAME.search(str(site.get("id") or ""))
                            or PLATFORM.fullmatch(bare) or PER_EMPLOYER.fullmatch(bare)):
        return None
    found = hit(name) or (hit(name.split("·")[-1]) if "·" in name else None)
    if found or not companies or not PER_EMPLOYER.search(site.get("id") or name):
        return found
    hits = [hit(c) for c in companies]
    return hits[0] if all(hits) else None


def findings(env, name, rule_set=None):
    """(verdict, asks, warns) of an employer for the person: its verdict (decide), the findings their rules leave to
    them (discuss; else its middle state, middle_ask) and the ones they say warn for, each {cat, label, level, fact,
    src}: a check that counts (flagged, with its source), in a category no decision of theirs covers. One rule for the
    dashboard's rows and track.py step add's warned booking (0.88.0). Example: Acme, defence indirect, the rules'
    indirect "warn": ("allow", [], [{"cat": "defence", "label": "Defence industry", "level": "indirect", ...}])."""
    r = rule_set or rules(env)
    checks = lookup(env, name, facts="flagged")
    verdict, _ = decide(env, name, checks, r)
    asks, warns = [], []
    decided = decisions_in_force(env, name)[1]
    for cat, k in checks.items():
        s = r["categories"].get(cat)
        if not counts(k) or s is None or cat in decided:  # counts first: a check that is no object (0.81.1)
            continue
        level = level_of(k)  # the second check's own level when there is one, as questions.py reads it
        if level == "none":
            continue
        act = act_for(s, level)  # "ask" for an undecided level: neither a wait nor a warning here
        item = {"cat": cat, "label": s.get("label", cat), "level": level, "fact": k.get("fact", ""),
                "src": k.get("source_url", "")}
        (asks if act == "discuss" else warns if act == "warn" else []).append(item)
    if verdict == "discuss" and not asks:  # 0.85.0, the middle state: as questions.py asks (middle_ask)
        asks = [{"cat": a["cat"], "label": a["label"], "level": a["level"], "fact": a["fact"], "src": a["source"]}
                for a in middle_ask(env, name, r)[1]]
    return verdict, asks, warns


def decide(env, name, checks, rule_set=None, held=True):
    """(verdict, reasons) from the person's rules: exclude | discuss | allow. A 'warn' reason comes with allow, and
    so does an 'ask' reason (a finding whose level is undecided): the person is asked, nothing waits. The person's
    decisions come first (decisions_in_force): one on a category decides that category, one with none the employer;
    then each held exclusion that stands (standing_helds, 0.85.0: the name's own and its group's); the other
    categories go by the rules. held=False: as if it held none (a report that leaves the folder)."""
    r = rule_set or rules(env)
    whole, per = decisions_in_force(env, name)
    # A held that stands under the whole decision (a unit's own held under its group's whole allow)
    standing = standing_helds(env, name) if held and whole and whole["verdict"] == "allow" else []
    # 0.85.0, the middle state: the discuss kind that stands is a floor: an allow becomes discuss
    floors = [f for _, f, _ in standing_helds(env, name, part=_floor)] if held else []
    if whole and not per and not standing and not (floors and whole["verdict"] == "allow"):
        return whole["verdict"], [_decided(whole)]
    decided = ([whole] if whole else []) + list(per.values())
    verdict = "exclude" if any(d["verdict"] == "exclude" for d in decided) else "allow"
    reasons = [_decided(d) for d in decided]
    if whole:
        for _, found, _ in standing:
            verdict = "exclude"
            reasons.append(held_reason(found))
        return _floored(verdict, reasons, floors, r)
    for _, found, _ in standing_helds(env, name) if held else []:  # the name's own and its group's
        verdict = "exclude"
        reasons.append(held_reason(found))
    for cat, check in checks.items():
        if not counts(check) or cat not in r["categories"] or cat in per:
            continue
        setting = r["categories"][cat]
        label = setting.get("label", cat)
        level, found = level_of(check), check["level"]  # counts: a level as found is there
        if level == "none":
            reasons.append(f"not counted: {label}: not a tie by your rules: {check.get('own_why', '')[:160]}")
            continue
        act = act_for(setting, level)
        how = level if level == found else f"{level} by your rules, found {found}"
        reasons.append(f"{act}: {label} ({how}): {check.get('fact', '')[:160]}")
        if act == "exclude":
            verdict = "exclude"
        elif act == "discuss" and verdict != "exclude":
            verdict = "discuss"
    return _floored(verdict, reasons, floors, r)


def _floored(verdict, reasons, floors, rule_set):
    """decide's last step (0.85.0): where the rest gives allow and a discuss kind stands, discuss, with its reason
    (example: "held: was excluded for Defence (tracker, 2026-12-02); that finding no longer excludes it: allow, or
    exclude?"); an exclude or discuss is unchanged."""
    if verdict != "allow" or not floors:
        return verdict, reasons
    cats = rule_set.get("categories") or {}
    for f in floors:
        labels = ", ".join((cats.get(c) or {}).get("label", c) for c in f.get("categories") or [])
        reasons = reasons + [f"held: was excluded for {labels} ({f.get('from', '?')}, {f.get('date', '?')}); that "
                             "finding no longer excludes it: allow, or exclude?"]
    return "discuss", reasons


def record(env, name, checks=None, verdict=None, decided=False, category=None, group=False, environment=None,
           person=False, limit=None, limit_days=None, held=None):
    """Write checks (and a verdict, or with decided=True the person's decision) for an employer into EMPLOYER_CHECKS.
    held: a held ({verdict: exclude | discuss, date, from, categories}), merged into the entry's (merge_held).
    person=True: the person stated these checks themselves, so the employer has their opinion (as with a decision).
    group=True: the entry also covers every name that starts with its own (the group's units).
    environment: an environment_finding(), which replaces the saved one (reviews 0 never replaces a rating) and gets
    today's date. A check that replaces a different one keeps the old as a history item with "until". In a split file
    the checks go to the employer's checks.json, the history to history.json, the environment to environment.json and
    the status map to the summary (save_entries). With decided=True the stored verdict is decide's with the decision
    in force (0.101.0: "allow climate" under a defence exclusion keeps "exclude"). The whole read, merge and write is
    one step under the summary's lock (0.101.0): a second writer waits and reads what the first wrote, so a detail
    file is never written from an older read. Returns the merged entry."""
    path = env_path(env, "EMPLOYER_CHECKS")
    if not path:
        raise SystemExit("EMPLOYER_CHECKS is not set in job-search.env")
    with recordlib.locked(env, recordlib.path(env, "employer-checks")):
        return _record(env, name, checks, verdict, decided, category, group, environment, person, limit, limit_days,
                       held)


def _record(env, name, checks, verdict, decided, category, group, environment, person, limit, limit_days, held):
    """record's read, merge and write, under the summary's lock."""
    data, base = recordlib.load_or_exit(env, "employer-checks", {"employers": {}})
    employers_of(data, {}).setdefault("employers", {})
    found, summary, how, _ = own_match(env, name, data["employers"])
    if how != "exact":
        # What is said about a unit a group covers ("Acme Cloud" beside the group "Acme") is the unit's own entry;
        # the group's record changes only under its own name.
        found, summary = None, None
    entry = expand_entry(env, summary, SCOPES) if summary else {}
    entry.setdefault("checks", {})
    known = categories(env) if checks else []
    for cat, check in (checks or {}).items():
        if cat not in known:
            raise SystemExit(f"unknown category {cat!r}: one of {', '.join(known)}")
        check = {k: v for k, v in check.items() if k != "origin" and v not in (None, "")
                 and (k != "level" or check.get("status") == "flagged")}  # a level belongs to a finding (0.101.0)
        if check.get("status") == "flagged" and check.get("source_url"):
            check["source_url"] = first_link(check["source_url"])  # a list or a trailing space: its first link
            if not check["source_url"]:
                del check["source_url"]
        if check.get("status") == "flagged" and not counts(check):
            # A flagged check always has its source link and a level: without them it is a lead, kept as unknown
            # with its fact (and its source link when it has one), and never counts.
            check = {k: v for k, v in check.items() if k in ("fact", "source_url", "basis", "quick", "checked")}
            check["status"] = "unknown"
        check.setdefault("checked", today())
        if person:
            check["by"] = "person"  # their own finding: a shared-list update asks before it replaces it (0.82.0)
        old = entry["checks"].get(cat)
        # An "unknown" never replaces a result someone already found (flagged or clear).
        if old and check.get("status") == "unknown":
            continue
        # quick alone is no new finding: a full screen that finds the same keeps the history and the second check.
        if old and any(old.get(k) != check.get(k) for k in FOUND_FIELDS if k != "quick"):
            # A new finding: the second check of the old one does not carry over (it is due again).
            earlier = {k: v for k, v in old.items() if k != "history"}
            check["history"] = list(old.get("history") or []) + [dict(earlier, until=today())]
        elif old:
            # The same finding again: it keeps its history and its second check, unless a new one comes with it.
            if old.get("history"):
                check["history"] = old["history"]
            if "own_level" not in check:
                check.update({k: old[k] for k in OWN_FIELDS if k in old})
            if old.get("by") and "by" not in check:
                check["by"] = old["by"]  # their own finding found again by a screen stays theirs (0.82.0)
        entry["checks"][cat] = check
    if environment and replaces_environment(entry.get("environment"), environment):
        entry["environment"] = dict(environment, checked=today())
    if verdict:
        entry["verdict"] = verdict
        entry["verdict_date"] = today()
    if held:
        if held.get("from") not in HELD_FROM or held.get("verdict") not in HELD_VERDICTS:
            raise ValueError(f"a held is an exclude or discuss from {' or '.join(HELD_FROM)}: {held!r}")
        # 0.85.0: an exclusion no check carries (track.py sync on a merged folder), merged with the entry's
        # (merge_held: each kind widened, never narrowed, kept apart)
        entry["held"] = merge_held(entry.get("held") if isinstance(entry.get("held"), dict) else None, held)
    if group:
        entry["group"] = True
    if limit is not None:
        # The employer's own stated limit on applications, with its window in days when it states one (at_limit);
        # 0 removes it.
        if limit:
            entry["limit"] = dict({"max": limit, "date": today()}, **({"days": limit_days} if limit_days else {}))
        else:
            entry.pop("limit", None)
    if person:
        entry["opinion"] = today()
    if decided:
        decision = {"date": today(), "verdict": verdict}
        if category:
            decision["category"] = category
        entry.setdefault("decisions", []).append(decision)
        entry["opinion"] = today()  # a shared-list update asks before it changes anything here (shared_update)
    key = found or name
    if decided:
        rules(env)  # a rules file that cannot be read ends here, before the decision is written (a retry added it twice)
    base = save_entries(env, data, base, {key: entry}, [key])
    if decided:
        # The decision is in the records now: the cached verdict is what decide gives with it (a category allow
        # beside another category's exclusion, or a standing held under a whole allow, keeps exclude or discuss).
        now = decide(env, key, lookup(env, key))[0]
        if now != entry.get("verdict"):
            entry["verdict"] = now
            save_entries(env, data, base, {key: entry}, [key])
    return entry


# --- one verdict (0.85.0): employer.py one-verdict ---------------------------------------------------------------------
# A company's keys in jobs.json that are the tracker's verdict: a merged company holds none of them (its screen's
# evidence stays: hits, not_counted, ties, checks, origin, screened).
TRACKER_KEYS = ("verdict", "decided", "rule_reasons", "override", "verdict_found", "verdict_history")
# The tracker words whose employer track.py sync attaches in the run that writes them and queues (its OPEN_VERDICTS,
# the one place); a word neither one of these nor exclude is an older label's (verifying, incomplete,
# uncertain): its own run attaches nothing, a later run attaches it unless the records say exclude (sync's stopped).
ATTACHED_WORDS = ("clear", "allow", "discuss")
KINDS = ("equal", "held", "found again", "never checked", "one entry", "override", "differ")
LINE_ORDER = ("held", "found again", "override", "one entry", "differ")


def shared_verdict(env, name, entry):
    """The verdict a report that leaves the folder carries (the usage report, merge --from-checks): the entry's stored
    one; where a held counts for the name (its own or its group's, either kind), decide's without any (a held never
    leaves the folder)."""
    if not (entry or {}).get("held") and not held_of(env, name):
        return (entry or {}).get("verdict")
    return decide(env, name, lookup(env, name), held=False)[0]


def word_of(verdict):
    """A tracker word as the records say it: clear is allow (0.85.0); none for no word."""
    return "allow" if verdict == "clear" else (verdict or "none")


def tracker_categories(rule_set, reasons):
    """The categories a tracker exclusion rests on, from its rule_reasons' "exclude: <label> (...)" lines; [] when it
    names none, or a label the rules do not have (a renamed one: [] stands whatever is allowed, never looser)."""
    by_label = {str(s.get("label") or c): c for c, s in rule_set["categories"].items()}
    out = []
    for r in reasons if isinstance(reasons, list) else []:
        if isinstance(r, str) and r.startswith("exclude: "):
            cat = by_label.get(r[len("exclude: "):].split(" (")[0].split(": ")[0])
            if not cat:
                return []
            if cat not in out:
                out.append(cat)
    return out


def decision_cause(reasons, per):
    """The categories of a rules exclude that rests on the person's own category excludes alone: its reasons'
    "the person decided exclude on <date> (<category>)" lines, one at least, no "exclude: " or "held: " line, each
    category with their exclude in force now (per); else []. A line naming no category (a whole exclude) is not this
    case. Example: ["the person decided exclude on 2026-12-01 (climate)"] with climate still excluded: ["climate"]."""
    out = []
    for r in reasons if isinstance(reasons, list) else []:
        r = str(r)
        if r.startswith(("exclude: ", "held: ")):
            return []
        if r.startswith("the person decided exclude"):
            m = re.search(r"\(([^()]+)\)$", r)
            if not m:
                return []
            out.append(m.group(1))
    return out if out and all((per.get(c) or {}).get("verdict") == "exclude" for c in out) else []


def tracker_held(rule_set, company, origin="tracker"):
    """The held exclusion a tracker's exclude becomes: from tracker (or screen), today, its rule_reasons'
    categories."""
    if origin not in HELD_FROM:
        raise ValueError(f"a held exclusion comes from {' or '.join(HELD_FROM)}, not {origin!r}")
    return {"verdict": "exclude", "date": today(), "from": origin,
            "categories": tracker_categories(rule_set, company.get("rule_reasons"))}


# The middle state (0.85.0): an exclusion that rests on findings (the named categories the
# records exclude by now) leaves jobs.json onto a held of the discuss kind for those categories (middle_held). Once
# those findings no longer exclude it and the person decided nothing since, decide gives discuss, never allow
# (_floored); an exclude decision excludes; their whole allow, or their allow of every category it names, lifts it.
# A person's own `exclude <category>` and a later `allow <category>` cancel out (no held is written for a decision).


def middle_ask(env, name, rule_set=None):
    """Who is asked "Allow, or exclude?" for a name in the middle state, and on what (0.85.0; questions.py build and
    export_dashboard.py's fallback both read it): (asked name, [{cat, label, level: "cleared", fact, source}]), the
    first item's fact the held's reason. The name's own discuss kind first; else a group's, asked under the group's
    name (the entry that holds it), so the answer lifts it; the ask stays while one stands. (name, []) for none."""
    r = rule_set or rules(env)
    found = standing_helds(env, name, part=_floor)
    if not found:
        return name, []
    own = [f for _, f, mine in found if mine]
    holder = name if own else found[0][0]
    floors = own or [f for owner, f, _ in found if owner == holder]
    why = _floored("allow", [], floors, r)[1]
    # a category the holder's own decision in force allows is asked no more (the holder's: the one its answer lifts)
    allowed = {c for c, d in _in_force(_own_decisions(env, holder))[1].items() if d["verdict"] == "allow"}
    cats = dict.fromkeys(c for f in floors for c in f.get("categories") or [] if c not in allowed)
    return holder, [{"cat": c, "label": (r["categories"].get(c) or {}).get("label", c), "level": "cleared",
                     "fact": why[0] if not i and why else "", "source": ""} for i, c in enumerate(cats)]


def middle_held(origin, categories):
    """The discuss kind written where an exclusion rests on findings of these categories (0.85.0)."""
    return {"verdict": "discuss", "date": today(), "from": origin, "categories": list(categories)}


def _widened(old, named):
    """A held exclusion's categories widened by a new cause's, never narrowed: [] (none named: only the person's
    whole allow lifts it) stays [] and wins; else the union, old first."""
    if not old or not named:
        return []
    return list(old) + [c for c in named if c not in old]


def may_take_out(env, rule_set, name, company, origin="tracker", command=None):
    """The one rule for WHEN a company's tracker exclude may be taken out of jobs.json (the merge, track.py sync, and
    employer.py decide's settle all ask it): (out, held to write or None, why). company: its keys (rule_reasons: the
    exclude's own cause); origin: screen (sync) or tracker; command: (verdict, category) of the decide that asks,
    which the records hold already. The invariant: out only onto something that keeps the employer excluded
    without help from a finding (the middle state, (iii), aside), or by this command's own lifting decision (why):
      (i) "whole exclude": the person's whole exclude is in force; "decision": the exclude rests on the person's
           own category excludes alone, each still in force (decision_cause): nothing is held;
      (ii) "held": a held exclusion that stands now (standing_helds: the name's own or its group's) is there, kept
           and widened by this exclude's cause (_widened: never narrowed; not by a reason that is the held itself),
           or this call's cause written as one: its rule_reasons' categories, [] for none named (a screen's on the
           master record). A held that would not stand is never written: the company keeps its word;
      (iii) "open case": every named category is one the records exclude by: the discuss kind for them is written
           (the middle state: once those findings no longer exclude it, decide gives discuss);
      (iv) "lifted": this command is decide <name> allow <category>, the category is one the exclude names, and the
           person's category allows in force cover every one it names;
      and "whole decision": their whole allow is in force and this command is a whole decision. Else (their whole
    allow in force, or a cause their allows lift with no lifting command now): (False, None, ""): it keeps its word,
    listed differ. Example: Acme, a whole allow, a screen's exclude kept in jobs.json; `decide Acme exclude climate`:
    kept; `decide Acme exclude`: out (whole exclude)."""
    whole, per = decisions_in_force(env, name)
    if whole and whole["verdict"] == "exclude":
        return True, None, "whole exclude"  # (i)
    if whole:  # their whole allow: only a whole decision typed now moves it
        return (True, None, "whole decision") if command is not None and not command[1] else (False, None, "")
    reasons = company.get("rule_reasons") if isinstance(company.get("rule_reasons"), list) else []
    # A rules exclude whose only reason is a held exclusion brings no cause of its own: nothing to widen
    held_only = any(str(r).startswith("held: ") for r in reasons) and not any(
        str(r).startswith("exclude: ") for r in reasons)
    # An exclude that rests on the person's own category excludes alone, each in force now: their decisions carry it,
    # nothing is held (so their later allow of those categories cancels it out)
    if decision_cause(reasons, per):
        return True, None, "decision"
    cause = tracker_held(rule_set, company, origin)
    named = cause["categories"]
    standing = standing_helds(env, name)
    # The named categories the records' findings exclude by now (carried) go to the discuss kind (the middle
    # state, middle_held); the others are the exclude's own cause. The two kinds never mix (merge_held).
    carried = {f["category"] for f in excluding(env, name, rule_set) if f["origin"] != "held" and f["category"]}
    own_named = [c for c in named if c not in carried]
    floor = middle_held(origin, [c for c in named if c in carried]) if any(c in carried for c in named) else None
    if standing:  # (ii): a held that stands now; widened, never narrowed (the name's own entry's)
        if held_only:
            return True, None, "held"
        own = next((h for _, h, mine in standing if mine), None)
        base = own or standing[0][1]
        old = base.get("categories") or []
        cats = _widened(old, own_named) if own_named or not named else old
        held = merge_held(dict(base, categories=cats) if cats != old else None, floor)
        return True, held, "held"
    if named and not own_named:
        return True, floor, "open case"  # (iii): the middle state: every named category carried by findings
    if own_named:
        cause = dict(cause, categories=own_named)
    if held_stands(cause, per):
        # (ii): written by this call, standing (a lifted one is never written); its carried ones: discuss kind
        return True, merge_held(cause, floor), "held"
    if command is not None and command[0] == "allow" and command[1] in named \
            and all((per.get(c) or {}).get("verdict") == "allow" for c in named):
        return True, None, "lifted"  # (iv): this command's own category allow completes the lift
    return False, None, ""


def keys_stay(env, name, why, company=None, command=None):
    """The guard at the place an excluded company's tracker keys are dropped (drop_tracker_keys: the merge's apply,
    decide's settle; sync's put_verdict asks it too), after its held is recorded and before jobs.json is saved: the one
    line, else "". Strict: the name must be excluded by the person's whole exclude in force or a held exclusion (the
    exclude kind) that stands now, or the reason for out is the middle state ("open case"), the person's category
    exclude ("decision"), this command's lifting category allow or a typed whole decision; a finding alone is no
    reason, the middle state aside. No reason is taken on trust: "open case" needs every category the exclude names
    (company's rule_reasons, one at least) to be one the records exclude by now; "decision" each category exclude
    of the person's its reasons name still in force (decision_cause); "lifted" each named category allowed by the
    person and no held standing; "whole decision" a whole decision in force and typed now (command: decide's
    (verdict, category), no category); a held counts as standing only where decide reads it (standing_helds). It
    must never fire: a may_take_out that says out wrongly is caught here, and the word stays."""
    whole, per = decisions_in_force(env, name)
    standing = standing_helds(env, name)
    rule_set = rules(env)
    named = tracker_categories(rule_set, (company or {}).get("rule_reasons"))
    if why == "whole decision":
        ok = whole is not None and command is not None and not command[1]
    elif why == "lifted":
        ok = bool(named) and not standing and all((per.get(c) or {}).get("verdict") == "allow" for c in named)
    elif why == "open case":
        carried = {f["category"] for f in excluding(env, name, rule_set) if f["origin"] != "held" and f["category"]}
        ok = bool(named) and all(c in carried for c in named)
    elif why == "decision":
        ok = bool(decision_cause((company or {}).get("rule_reasons"), per))
    else:
        ok = bool(whole and whole["verdict"] == "exclude") or bool(standing)
    if ok:
        return ""
    verdict = decide(env, name, lookup(env, name))[0]
    return (f"one verdict: {name}: kept in jobs.json as exclude: the records say {verdict}, and neither the person's "
            "whole exclude nor a held exclusion carries it: employer.py one-verdict lists it")


def override_touched(company, overrides=None, excluded=None):
    """Whether an override touches a company: its keys hold override, or TRACKER_SETTINGS
    (verdict_overrides, exclude_overrides) names it. Such a company is never merged or settled: it keeps every tracker
    key and works as before the merge. A verdict_found with no override is no override: 0.84.0's sync
    restores verdict_found only under override, so a lone one is inert and the company's word is its verdict, judged
    as any other company's."""
    name = company.get("name", "")
    return "override" in company \
        or name in (overrides if isinstance(overrides, dict) else {}) \
        or name in (excluded if isinstance(excluded, dict) else {})


def drop_tracker_keys(env, company, why, touched=False, command=None):
    """The one place a company's tracker keys (TRACKER_KEYS) are removed: the merge's apply and decide's
    settle call it. It refuses, keeping every key, an override-touched company (touched, or its own keys) and, for a
    company whose word is exclude, whatever the guard (keys_stay) does not let through. command: decide's (verdict,
    category), None at the merge. Returns the one line of a refusal, else "" (the keys are out)."""
    name = company.get("name", "")
    if touched or "override" in company:
        return (f"one verdict: {name}: kept in jobs.json: an override touches it: take the override out of "
                "TRACKER_SETTINGS, run track.py sync once (it gives back the word the override covered), then "
                f"employer.py decide \"{name}\" <exclude|allow> or employer.py one-verdict")
    if company.get("verdict") == "exclude":
        line = keys_stay(env, name, why, company, command)
        if line:
            return line
    for k in TRACKER_KEYS:
        company.pop(k, None)
    return ""


def override_fault(overrides):
    """The one line for a TRACKER_SETTINGS verdict_overrides value that is no [verdict, why] pair of texts, else "".
    track.py sync and employer.py one-verdict check them through it (one rule). Example: "TRACKER_SETTINGS
    sync.verdict_overrides 'Acme': not a [verdict, why] pair: nothing was changed"."""
    for name, value in (overrides.items() if isinstance(overrides, dict) else [("", overrides)]):
        if not (isinstance(value, list) and len(value) == 2 and all(isinstance(v, str) for v in value)):
            return f"TRACKER_SETTINGS sync.verdict_overrides {name!r}: not a [verdict, why] pair: nothing was changed"
    return ""


# --- checks home (0.121.0): employer.py checks-home ---------------------------------------------------------------------
# Before 0.121.0 track.py sync wrote each screened employer's checks twice: into EMPLOYER_CHECKS (el.record, dated, with
# history) and into the company in jobs.json (no date, read by nothing). EMPLOYER_CHECKS is their one home; a folder that
# sets it gets no company checks from sync, and checks-home moves what an older sync left there.
HOME_FIELDS = tuple(f for f in FOUND_FIELDS if f != "quick")  # quick alone is no other finding (as record compares)


def as_recorded(check):
    """A company check as record would keep it, for a comparison: no empty value, no origin, a level only on a
    flagged check, no date."""
    return {k: v for k, v in check.items() if k in HOME_FIELDS and v not in (None, "")
            and (k != "level" or check.get("status") == "flagged")}


def checks_home_plan(env, companies, employers):
    """employer.py checks-home's plan for jobs.json's companies that hold checks: one row a company, {name, add:
    {category: check} (it moves: the records lack the category, or hold an unknown where the company holds a result),
    same, older (counts: the records hold it, or hold it as an earlier history item), differ: [(category, the
    company's status, the records' status)] (the records keep theirs: they are dated, the company's checks are not),
    other: [category] (no category of the person's rules now: dropped)}. A company whose name a group entry covers
    gets its own entry, as record writes one."""
    known = set(categories(env))
    rows = []
    for company in companies:
        name = company.get("name", "")
        found, summary, how, _ = own_match(env, name, employers)
        held = entry_checks(env, summary, history=True) if summary and how == "exact" else {}
        row = {"name": name, "add": {}, "same": 0, "older": 0, "differ": [], "other": []}
        for cat, check in sorted((company.get("checks") or {}).items()):
            if not isinstance(check, dict):
                continue
            if cat not in known:
                row["other"].append(cat)
                continue
            mine, theirs = as_recorded(check), held.get(cat)
            if not isinstance(theirs, dict) or (theirs.get("status") == "unknown" and mine.get("status") != "unknown"):
                # Missing there, or a result where the records found none: it moves (record keeps the unknown as an
                # earlier history item).
                row["add"][cat] = {k: v for k, v in check.items() if k != "origin"}
            elif mine == as_recorded(theirs):
                row["same"] += 1
            elif any(mine == as_recorded(h) for h in theirs.get("history") or [] if isinstance(h, dict)):
                row["older"] += 1
            else:
                row["differ"].append((cat, mine.get("status", ""), theirs.get("status", "")))
        rows.append(row)
    return rows


def checks_home_lines(rows):
    """The dry run's lines: the counts, then one line per company that moves or differs (names, categories and
    status words only). Example: "differ | Acme | climate | jobs.json unknown | records clear"."""
    add = sum(len(r["add"]) for r in rows)
    lines = [f"{len(rows)} companies with checks in jobs.json: {sum(r['same'] for r in rows)} same, "
             f"{sum(r['older'] for r in rows)} older, {add} move, {sum(len(r['differ']) for r in rows)} differ "
             f"(the records keep theirs), {sum(len(r['other']) for r in rows)} of no category now"]
    for r in rows:
        if r["add"]:
            lines.append(f"move | {r['name']} | {', '.join(sorted(r['add']))}")
        for cat, mine, theirs in r["differ"]:
            lines.append(f"differ | {r['name']} | {cat} | jobs.json {mine or '-'} | records {theirs or '-'}")
    return lines


def override_word(overrides, excluded, name):
    """The verdict a TRACKER_SETTINGS override gives a name (exclude_overrides first, as sync reads them), else None."""
    if name in excluded:
        return "exclude"
    given = overrides.get(name)
    return given[0] if isinstance(given, list) and given else None


def one_verdict_plan(env, companies, overrides=None, excluded=None, marked=False):
    """employer.py one-verdict's plan for jobs.json's companies (the form's, each with its own keys): one row a company
    (one for every company of one entry): {kind, names, words (the tracker's), records (check_view's word, "none" for
    an employer nobody checked), drop (its tracker keys go), held: {name: held exclusion to write}, decide: {} (round
    5: nothing is recorded for an override)}. Kinds: equal (one word, clear as allow), held (a tracker exclude whose
    own cause may_take_out keeps as held), found again (no tracker word, the records have one), never checked (a
    tracker word, no record: kept), one entry (two or more companies on one entry whose words differ: kept, listed),
    override (an override touches it: override_touched; or the settings name one of no company: listed, kept, nothing
    recorded), differ (else: kept, listed). why: may_take_out's reason for a dropped exclude. marked (jobs.json
    holds the marker): a company that holds no tracker word is merged already and has no row. A company with no
    tracker word and no record has no row. Nothing is written here."""
    overrides = overrides if isinstance(overrides, dict) else {}
    excluded = excluded if isinstance(excluded, dict) else {}
    rule_set = rules(env)
    own = checks_file(env)
    employers = own.get("employers", {})
    rows, views, entry_of, how_of = [], {}, {}, {}
    names = [c.get("name", "") for c in companies]
    named = [n for n in list(excluded) + list(overrides) if n not in names]  # an override of no company (yet)
    with files_once(env, own=own):
        for name in names + named:
            views[name] = check_view(env, name, rule_set, employers=employers)
            entry_of[name], _, how_of[name], _ = own_match(env, name, employers)
    groups = {}
    for c in companies:
        if "verdict" in c and entry_of[c.get("name", "")] and c.get("name", "") not in overrides \
                and c.get("name", "") not in excluded:
            groups.setdefault(entry_of[c["name"]], []).append(c)
    joined = {e: cs for e, cs in groups.items() if len(cs) > 1 and len({word_of(c["verdict"]) for c in cs}) > 1}
    done = set()
    for c in list(companies) + [{"name": n} for n in dict.fromkeys(named)]:
        name = c.get("name", "")
        view = views[name]
        records = "none" if view["never_checked"] else view["verdict"]
        holds = "verdict" in c
        # Words that say what is: no company, merged (a marked folder), no word.
        word = word_of(c.get("verdict")) if holds else "no company" if name in named else \
            "merged" if marked else "no word"
        row = {"names": [name], "words": [word], "records": records, "drop": False, "held": {}, "decide": {}}
        if holds and entry_of[name] in joined:
            if entry_of[name] in done:
                continue
            done.add(entry_of[name])
            cs = joined[entry_of[name]]
            rows.append(dict(row, kind="one entry", names=[x["name"] for x in cs],
                             words=[word_of(x["verdict"]) for x in cs]))
            continue
        if override_touched(c, overrides, excluded):
            # A company an override touches (the settings name it, or its keys hold override) is never
            # merged and nothing is recorded for it: listed, it keeps every tracker key and works as before the
            # merge; an override of no company is listed too.
            rows.append(dict(row, kind="override"))
            continue
        if marked and not holds:
            continue  # merged already: no row, no line
        if not holds or c.get("verdict") in (None, ""):
            if records != "none":
                rows.append(dict(row, kind="found again", drop=holds))
            elif holds:
                rows.append(dict(row, kind="never checked"))
            continue
        if c["verdict"] == "exclude":
            # The one rule (may_take_out): out only where the employer stays excluded for every reason the tracker's
            # exclude had; its own cause kept as held first. Else it keeps its word: differ (a whole allow too).
            out, found, why = may_take_out(env, rule_set, name, c)
            # the open case writes its discuss kind and stays an equal row (the records exclude by findings)
            rows.append(dict(row, kind="held", drop=True, held={name: found}, why=why)
                        if out and found and why != "open case" else
                        dict(row, kind="equal", drop=True, why=why, held={name: found} if found else {}) if out else
                        dict(row, kind="differ"))
            continue
        if word_of(c["verdict"]) == records:
            rows.append(dict(row, kind="equal", drop=True))
            continue
        if records == "none":
            rows.append(dict(row, kind="never checked"))  # nothing written: no entry, no report row
            continue
        rows.append(dict(row, kind="differ"))
    # One held per entry: the causes of every company of one entry widened into one, written once.
    # The row that holds it may be an equal one (a discuss kind).
    first = {}
    for r in rows:
        for n, h in list(r["held"].items()):
            key = entry_of[n] if how_of[n] == "exact" else n  # where the apply writes it
            if key not in first:
                first[key] = (r, n)
                continue
            r0, n0 = first[key]
            # each kind widened apart (a carried category is the entry's discuss kind, never its exclude)
            r0["held"][n0] = merge_held(r0["held"][n0], h)
            del r["held"][n]
    return rows


def one_verdict_lines(rows, companies, marked=False):
    """The dry run's lines: the counts, then one line per listed company (names and verdict words only). The counts
    line names the companies (marked: how many are merged), the override names of no company, and the rows, whose
    kinds add up to it. Example: "one verdict: 8 companies (4 merged); 4 rows: 0 equal, ..., 1 differ"."""
    counts = {k: 0 for k in KINDS}
    for r in rows:
        counts["override" if r["kind"].startswith("override") else r["kind"]] += len(r["names"])
    names = {c.get("name", "") for c in companies}
    alone = len({n for r in rows for n in r["names"] if n not in names})
    head = f"one verdict: {len(companies)} companies" \
        + (f" ({sum(1 for c in companies if 'verdict' not in c)} merged)" if marked else "") \
        + (f" and {alone} override name{'s' if alone != 1 else ''} with no company" if alone else "") \
        + f"; {sum(counts.values())} rows: "
    out = [head + ", ".join(f"{counts[k]} {k}" for k in KINDS)]
    for kind in LINE_ORDER:
        out += [f"{kind} | {', '.join(r['names'])} | tracker {', '.join(r['words'])} | records {r['records']}"
                for r in rows if r["kind"] == kind]
    return out


# Older trackers kept free-text screening hits; these map them to categories (for employer.py import-tracker).
CODES = {"A": ("defence", "direct"), "B": ("israel", "direct"), "U1": ("israel", "direct"), "U2": ("israel", "indirect"),
         "U3": ("israel", "indirect"), "U4": ("israel", "direct"), "U5": ("defence", "indirect")}
WORDS = [("israel", re.compile(r"(?i)israel|\bidf\b|settlement|who profits|\bbds\b|occupied|apartheid|gaza|tel aviv")),
         ("defence", re.compile(r"(?i)\barms?\b|defen[cs]e|military|weapon|munition|missile|fighter jet")),
         ("animal_cruelty", re.compile(r"(?i)animal|\bfur\b|vivisection")),
         ("climate", re.compile(r"(?i)climate|pollut|deforest|greenwash|emission|fossil")),
         ("sexism", re.compile(r"(?i)sexis|gender pay|sexual harass|sex discrim")),
         ("human_rights", re.compile(r"(?i)human rights|forced labou?r|uyghur|surveillance")),
         ("working_conditions", re.compile(r"(?i)union.bust|unpaid wage|labou?r abuse|unsafe work|sweatshop"))]
NOT_A_FLAG = re.compile(r"(?i)\b(not met|not the|borderline|possible|allegation|past|closed|eu level|sister|"
                        r"unverified|no tie|none found|not found)\b")


def classify(criterion, finding):
    """(category, level) for an older free-text hit, or (None, None) when it names no category or is not a flag."""
    head = (criterion or "").strip()
    if NOT_A_FLAG.search(head):
        return None, None
    m = re.match(r"([ABU])(\d)?(?![\w/-])", head)  # a code as a whole token: "Animal testing", "A/B" are words
    if m:
        code = m.group(1) + (m.group(2) or "") if m.group(1) == "U" else m.group(1)
        if code in CODES:
            return CODES[code]
    text = head + " " + (finding or "")
    for cat, pattern in WORDS:
        if pattern.search(text):
            indirect = re.search(r"(?i)minority|investor|other holdings|partner|customer|lender|creditor", text)
            return cat, "indirect" if indirect else "direct"
    return None, None
