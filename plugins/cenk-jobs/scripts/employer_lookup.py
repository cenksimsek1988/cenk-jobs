"""The free employer lookup: public data (Wikidata) for an employer never checked, before any model is used.

python -I employer_lookup.py <name> [<name> ...] [--file <search file>] [--record] [--out <file>] [--from <dir>]
    one line per employer: name | verdict | why | Wikidata item | seconds. Verdicts:
      exclude      a finding the person's rules exclude (example: its industry is the arms industry and they exclude
                   direct defence ties): the job stops before any token is spent
      go on        a finding that does not exclude, or the item was found with nothing that touches a rule
      undecided    no single item matches the name (none, or two with the same name), nothing but the name says that
                   the item is this employer, or a fact needs the person's own rules (example: its country is a state
                   category's state): the cheap check decides, if a posting fits
      known        the employer is in the records already: nothing is fetched
    An item counts as the employer only with a second sign (0.103.0: one of the same name was taken for it): the
    item's official website is named in a posting's link or saved text (--file), or is the site given with --site,
    which --record keeps in the cache. Without it nothing is recorded and the item is a lead in the line.
    An employer looked up before (the cache) is judged again from its saved facts without a request; one saved before
    0.103.0, with no website, is looked up once more.
    --site <address>: the employer's own site, for one name given by hand. Example: Acme --site acme.example
    --file: the employers of a search file (collect_postings.py --out). --record: write each finding with its source
    into EMPLOYER_CHECKS (employer.py record) and every lookup into the cache, EMPLOYERS_DIR/public-lookup.json, so no
    employer is looked up twice. --out: the verdicts as JSON for the workflow. --from <dir>: Wikidata's answers from
    <dir>/<name>.json ({id, label, description, facts, exact}: facts_of's answer, facts.website its sites) instead of
    the web, for tests.
Wikidata throttled one request a second (three 429s in 30 requests, 15 Nov 2026): the script waits 2 seconds between
requests and 30 seconds after a 429 and tries again; a second 429 puts the employer at the end of the queue after a
pause of 60 seconds (--wait <seconds>), at most 5 pauses a run; only then is the rest "undecided: not looked up"
(seen: one 429 left 29 of 55 employers unlooked). Any other HTTP error (403, 503) leaves that employer "undecided: not
looked up" at once, with no pause. A name holding " | " is printed with " / ". About 3 requests per employer: about 6
seconds, so about 3 minutes for a run of 30 postings; run it during the search, before the funnel.
What it reads: the item's industry (P452), country (P17), country of origin (P495), parent (P749), owner (P127) and
official website (P856).
What it finds: defence by the industry or the item's description (arms, defence, military, weapons, munitions),
a direct tie; a state category's state as the item's country (where it is headquartered) or country of origin
(where it was founded), a direct tie by the plugin's levels; a state's common names count as one (STATES: "China"
is "People's Republic of China", "USA" is "United States"). The person's settings then decide: an exclusion stops
the job here. A finding the settings do not exclude, in a category with the person's own notes (example: "Western
arms producers are excluded"), is left to the cheap check, since only a model reads the notes. Everything else
stays unknown: the lookup never writes "clear".
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import employerlib as el  # noqa: E402
import jsenv  # noqa: E402
import cli  # noqa: E402
import web  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

API = "https://www.wikidata.org/w/api.php?"
UA = {"User-Agent": "cenk-jobs-plugin/0.34 (employer lookup; one request every 2 seconds)"}
DEFENCE = re.compile(r"(?i)\b(arms|armaments?|defen[cs]e|military|weapons?|munitions?)\b")
SUFFIX = re.compile(r"\.(io|com|ai|co|net|org|de|it|es|fr)$")
last_call = [0.0]


class Throttled(Exception):
    pass


class Shared(Exception):
    """More than one Wikidata item has the employer's exact name: none of them decides (seen in the 30 Nov 2026 bug
    hunt: the first of two took an arms maker's industry for a software firm of the same name)."""


throttled_once = set()
PAUSES = 5


def ask(params):
    wait = 2.0 - (time.monotonic() - last_call[0])
    if wait > 0:
        time.sleep(wait)
    url = API + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in (1, 2):
        last_call[0] = time.monotonic()
        try:
            with web.urlopen(urllib.request.Request(url, headers=UA), 20) as r:  # http and https only (0.109.0)
                return json.load(r)
        except urllib.error.HTTPError as problem:
            if problem.code != 429:  # a refusal or a fault (403, 503): this employer is not looked up, no pause
                raise OSError(f"HTTP {problem.code}") from problem
            if attempt == 2:
                raise Throttled(f"HTTP {problem.code}") from problem
            time.sleep(30)
        except http.client.HTTPException as problem:  # a cut answer or a bad link: no OSError of its own
            raise OSError(f"{type(problem).__name__} {problem}"[:200]) from problem
    return {}


def plain(name):
    """The name as the employer check compares it: no web suffix, legal form, punctuation or part in brackets."""
    whole = re.sub(r"\([^)]*\)", " ", SUFFIX.sub("", jsenv.low(name).strip()))
    return " ".join(sorted(el.keys(whole), key=len, reverse=True)[:1]) or whole.strip()


def facts_of(name, from_dir):
    """(item id, label, description, {industry, country, origin, parent, owner: [labels]}, exact) or None when no
    item matches. exact: the item's name is the employer's name (web suffix and legal form aside); otherwise it is
    the only item whose name starts with the employer's name, and the result only informs the cheap check."""
    if from_dir:
        # Tests: <name>.throttle answers 429 to the first request for that name in a run.
        if os.path.isfile(os.path.join(from_dir, re.sub(r"[^A-Za-z0-9]+", "-", name) + ".throttle")) \
                and name not in throttled_once:
            throttled_once.add(name)
            raise Throttled("HTTP 429")
        path = os.path.join(from_dir, re.sub(r"[^A-Za-z0-9]+", "-", name) + ".json")
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8-sig") as fh:
            saved = json.load(fh)
        if not (isinstance(saved, dict) and saved.get("id") and "label" in saved):
            raise ValueError(f"{os.path.basename(path)} holds no id and label")
        return saved["id"], saved["label"], saved.get("description", ""), {"website": [], **saved.get("facts", {})}, \
            saved.get("exact", True)
    base = plain(name)
    hits = ask({"action": "query", "list": "search", "srsearch": f"{base} haswbstatement:P452", "srlimit": 5})
    ids = [h["title"] for h in hits.get("query", {}).get("search", [])]
    if not ids:
        return None
    items = ask({"action": "wbgetentities", "ids": "|".join(ids), "props": "labels|descriptions|claims",
                 "languages": "en"}).get("entities", {})
    label = lambda e: (e.get("labels", {}).get("en") or {}).get("value", "")  # noqa: E731
    exact = [i for i in ids if plain(label(items.get(i, {}))) == base]
    # Read as the base is (accents folded: "Müller" is "muller"), so a prefix match is one by the same rule
    starts = [i for i in ids if re.match(re.escape(base) + r"\b", el._words(label(items.get(i, {}))))]
    if len(exact) > 1:
        raise Shared(f"{len(exact)} items share the name")
    pick = exact or (starts if len(starts) == 1 else [])
    if not pick:
        return None
    item = items.get(pick[0])
    if not item:
        return None
    claims = item.get("claims", {})
    refs = {key: [c["mainsnak"]["datavalue"]["value"]["id"] for c in claims.get(prop, [])
                  if c.get("mainsnak", {}).get("datavalue")]
            for key, prop in (("industry", "P452"), ("country", "P17"), ("origin", "P495"), ("parent", "P749"),
                              ("owner", "P127"))}
    wanted = sorted({q for qs in refs.values() for q in qs})[:50]
    names = ask({"action": "wbgetentities", "ids": "|".join(wanted), "props": "labels", "languages": "en"}).get(
        "entities", {}) if wanted else {}
    facts = {k: [label(names.get(q, {})) or q for q in qs] for k, qs in refs.items() if qs}
    facts["website"] = [str(c["mainsnak"]["datavalue"]["value"]) for c in claims.get("P856", [])
                        if c.get("mainsnak", {}).get("datavalue")]
    return pick[0], label(item), (item.get("descriptions", {}).get("en") or {}).get("value", ""), facts, bool(exact)


# A state's common names, read as one (30 Nov 2026): a category's "China" is Wikidata's "People's Republic of China".
# Whole names only: a word inside a label is no match (a false flag is a wrong sourced finding).
STATES = {"usa": "united states", "us": "united states", "u.s.": "united states", "u.s.a.": "united states",
          "united states of america": "united states", "america": "united states",
          "china": "people's republic of china", "prc": "people's republic of china",
          "p.r.c.": "people's republic of china",
          "mainland china": "people's republic of china",
          "uae": "united arab emirates", "u.a.e.": "united arab emirates", "emirates": "united arab emirates",
          "uk": "united kingdom", "u.k.": "united kingdom", "britain": "united kingdom",
          "great britain": "united kingdom",
          "united kingdom of great britain and northern ireland": "united kingdom",
          "holland": "netherlands", "kingdom of the netherlands": "netherlands",
          "russian federation": "russia", "republic of korea": "south korea", "rok": "south korea",
          "north korea": "democratic people's republic of korea", "dprk": "democratic people's republic of korea",
          "burma": "myanmar", "ivory coast": "cote d'ivoire",
          "czech republic": "czechia", "turkiye": "turkey", "republic of turkey": "turkey",
          "republic of ireland": "ireland", "islamic republic of iran": "iran", "viet nam": "vietnam",
          "state of israel": "israel", "ksa": "saudi arabia", "kingdom of saudi arabia": "saudi arabia",
          "state of palestine": "palestine", "palestinian territories": "palestine"}


# A state setting that names no single state matches nothing: the lookup says undecided and names the setting.
AMBIGUOUS = {"korea": "South Korea or North Korea"}


def state_name(text):
    """A state's name as the state check compares it: accents folded, lowercase, a leading "the" and spare spaces
    dropped, then a common name read as one (STATES). Example: "The USA" -> "united states"."""
    name = " ".join(jsenv.fold(str(text or "")).replace("\u2019", "'").lower().split())
    name = name[4:] if name.startswith("the ") else name
    return STATES.get(name, name)


def fault(problem):
    """A file's fault in a line: its type, and a JSONDecodeError's line and column."""
    if isinstance(problem, json.JSONDecodeError):
        return f"{type(problem).__name__} at line {problem.lineno} column {problem.colno}"
    return type(problem).__name__


def signs_of(company):
    """What a search file's company says of its employer beside the name: its postings' links and saved texts."""
    out = []
    for job in company.get("jobs") or []:
        if not isinstance(job, dict):
            continue
        out += [str(job.get(k) or "") for k in ("url", "apply_url")]
        try:
            with open(str(job.get("text_file") or ""), encoding="utf-8-sig") as fh:
                out.append(fh.read())
        except (OSError, ValueError):
            pass  # no text saved: the links alone
    return "\n".join(out)


# Sites many companies share: such a "website" is its first path too. Example: facebook.com/acme, never facebook.com.
SHARED_SITE = re.compile(r"(^|\.)(facebook|linkedin|instagram|twitter|x|youtube|github|gitlab|medium|google|wikipedia|"
                         r"apple|notion|linktr|crunchbase|xing|t|vk)\.(com|org|ee|site|me)$")


def confirmed(facts, signs):
    """True when one of the item's official websites is named in signs, at its own host or one under it. Example:
    "https://www.acme.example/en" and a posting at "https://careers.acme.example/jobs/7" -> True; "acme.example.org"
    and a board link ".../acme" name another site, and none -> False. A page on a site many share (SHARED_SITE) counts
    with its first path part; such a site itself only as the given one (--site) or by its jobs pages' host
    ("jobs.apple.com"): a posting that names "apple.com/app/acme" is not Apple's."""
    names = set()
    given = re.sub(r"^(https?://)?(www\.)?|/$", "", (signs.strip().lower().splitlines() or [""])[-1].strip())
    for site in facts.get("website") or []:
        parts = urllib.parse.urlparse(str(site).lower())
        host, first = parts.netloc.split(":")[0].removeprefix("www."), parts.path.strip("/").split("/")[0]
        if SHARED_SITE.search(host) and not first:
            if given == host:
                return True
            names |= {f"{part}.{host}" for part in ("jobs", "careers")}
            continue
        names.add(f"{host}/{first}" if SHARED_SITE.search(host) else host)
    return any(re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-]|\.\w)", signs.lower()) for n in names - {""})


def judge(env, name, found, rule_set, signs=""):
    """(verdict, why, checks to record) from the facts against the person's rules; signs: what is known of the
    employer beside its name (signs_of), which must name the item's website (confirmed)."""
    if not found:
        return "undecided", "no single Wikidata item matches the name", {}
    qid, label, description, facts, exact = found
    source = f"https://www.wikidata.org/wiki/{qid}"
    checks = {}
    defence = [x for x in facts.get("industry", []) if DEFENCE.search(x)]
    # The description is free text ("software for fire arms registries"): a word in it is a lead, never a finding.
    hint = f"defence? its description: {description[:150]}" if not defence and DEFENCE.search(description) else ""
    if defence:
        checks["defence"] = {"status": "flagged", "level": "direct", "source_url": source,
                             "fact": f"Wikidata ({label}): {'; '.join(defence)[:200]}"}
    # Founded in a state or headquartered there: a direct tie to that state (the plugin's levels).
    unnamed = []
    for cat, s in rule_set["categories"].items():
        state = state_name(s.get("state"))
        if state in AMBIGUOUS:
            unnamed.append(f'category {cat}: state "{s.get("state")}" names no single state ({AMBIGUOUS[state]}): set '
                           "it in the employer rules")
            continue
        hits = [f"{how} {p}" for how, key in (("headquartered in", "country"), ("founded in", "origin"))
                for p in facts.get(key, []) if state and state_name(p) == state]
        if hits:
            checks[cat] = {"status": "flagged", "level": "direct", "source_url": source,
                           "fact": f"Wikidata ({label}): {'; '.join(hits)}"}
    if not exact or not confirmed(facts, signs):
        # Only a prefix match ("Gamma" and "Gamma Defence Systems"), or the same name and no second sign (0.103.0):
        # never a finding of its own, only a lead.
        lead = "; ".join([f"{c}: {k['fact']}" for c, k in checks.items()] + ([hint] if hint else [])) \
            or "nothing that touches a rule"
        return "undecided", f"not certain it is the same employer: Wikidata {qid} ({label}): {lead}"[:300], {}
    if not checks and hint:
        return "undecided", f"Wikidata ({label}): {hint}", checks
    if not checks and unnamed:
        return "undecided", f"Wikidata ({label}): " + "; ".join(unnamed)[:250], checks
    if not checks:
        return "go on", f"Wikidata ({label}): nothing that touches a rule", checks
    why = "; ".join([f"{c}: {k['fact']}" for c, k in checks.items()] + ([hint] if hint else []))[:300]
    if el.decide(env, name, checks, rule_set)[0] == "exclude":
        return "exclude", why, checks
    # Not excluded by the settings, but the person's own notes for that category may exclude it: a model reads them.
    if any(str(rule_set["categories"].get(c, {}).get("notes") or "").strip() for c in checks):
        return "undecided", why + " | the person's notes for the category decide", checks
    if unnamed:
        return "undecided", (why + " | " + "; ".join(unnamed))[:300], checks
    return "go on", why, checks


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:  # never looked up as an employer's name
        print(__doc__)
        return
    opts = {}
    for flag in ("--env", "--file", "--out", "--from", "--wait", "--site"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    record = "--record" in args
    names = [a for a in args if a != "--record"]
    unknown = [a for a in names if a.startswith("--")]
    if unknown:
        sys.exit(f"unknown option {unknown[0]}: employer_lookup.py --help lists them")
    if opts.get("--from") and not os.path.isdir(opts["--from"]):  # 0.83.0: read as a folder with no saved answer
        sys.exit(f"--from: {opts['--from']} is no folder")
    if opts.get("--site") and (len(names) != 1 or opts.get("--file")):
        sys.exit("--site names one employer's own site: give one name with it, and no --file")
    signs = {names[0]: opts["--site"]} if opts.get("--site") else {}
    env = jsenv.load(opts.get("--env"), __file__)
    if opts.get("--file"):
        try:
            with open(opts["--file"], encoding="utf-8-sig") as fh:
                companies = json.load(fh).get("companies", [])
        except (OSError, ValueError, AttributeError) as problem:
            sys.exit(f"--file {opts['--file']}: not a search file ({fault(problem)})")
        if not isinstance(companies, list):
            sys.exit(f"--file {opts['--file']}: not a search file (companies is no list)")
        # A row that is no object is skipped, as employer.py check --file skips it
        companies = [c for c in companies if isinstance(c, dict) and c.get("name")]
        names += [str(c["name"]) for c in companies]
        for c in companies:
            signs[str(c["name"])] = signs.get(str(c["name"]), "") + "\n" + signs_of(c)
    if not names:
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # a name printed as "?" is copied on wrongly
    cache_path = os.path.join(el.employers_dir(env), "public-lookup.json") if el.employers_dir(env) else ""
    cache = {}
    if cache_path and os.path.isfile(cache_path):
        try:
            with open(cache_path, encoding="utf-8-sig") as fh:
                cache = json.load(fh)
        except (OSError, ValueError) as problem:
            sys.exit(f"{cache_path}: not readable JSON ({fault(problem)})")
        if not isinstance(cache, dict):
            sys.exit(f"{cache_path}: not the lookup cache (a JSON object)")
    rule_set = el.rules(env)
    out, throttled, pauses = {}, "", 0
    try:
        wait = float(opts.get("--wait", 60))
    except ValueError:
        sys.exit("--wait takes seconds")
    if not 0 <= wait < float("inf"):  # time.sleep refuses a negative or endless pause, after a lookup was done
        sys.exit("--wait takes seconds")
    queue = list(dict.fromkeys(names))
    while queue:
        name = queue.pop(0)
        start = time.monotonic()
        view = el.check_view(env, name, rule_set)
        if view["verdict"] == "exclude":
            out[name] = {"verdict": "exclude", "why": "in the list: " + "; ".join(view["reasons"])[:200]}
        elif not view.get("never_checked"):
            out[name] = {"verdict": "known", "why": "in the records"}
        elif name in cache and (not cache[name].get("found") or "website" in (cache[name]["found"][3] or {})):
            # Looked up before: no request; the saved facts are judged again under today's rules and notes, so a
            # changed setting counts, and an undecided one still gets its cheap check.
            saved = cache[name]
            found = tuple(saved["found"]) if saved.get("found") else None
            said = signs.get(name, "") + ("\n" + str(saved["site"]) if saved.get("site") else "")
            verdict, why, checks = judge(env, name, found, rule_set, said)
            out[name] = {"verdict": verdict, "why": f"looked up {saved.get('date', '')}: {why}", "item": found[0] if found else ""}
            if record:
                if opts.get("--site"):
                    saved["site"] = opts["--site"]
                for cat, check in checks.items():
                    el.record(env, name, {cat: check})
        elif throttled:
            out[name] = {"verdict": "undecided", "why": f"not looked up: Wikidata {throttled}"}
        else:
            try:
                found = facts_of(name, opts.get("--from"))
            except Throttled as problem:
                if pauses < PAUSES:
                    # Wikidata asks to slow down: a pause, and this employer goes again after the others.
                    pauses += 1
                    time.sleep(wait)
                    queue.append(name)
                    continue
                throttled = str(problem)
                out[name] = {"verdict": "undecided", "why": f"not looked up: Wikidata {problem}"}
            except (OSError, ValueError) as problem:
                out[name] = {"verdict": "undecided", "why": f"not looked up: Wikidata {problem}"}
            except Shared as problem:
                out[name] = {"verdict": "undecided", "why": f"no single Wikidata item matches the name: {problem}"}
                if record:
                    cache[name] = {"date": datetime.date.today().isoformat(), "found": None, **out[name]}
            else:
                verdict, why, checks = judge(env, name, found, rule_set, signs.get(name, ""))
                out[name] = {"verdict": verdict, "why": why, "item": found[0] if found else ""}
                if record:
                    for cat, check in checks.items():
                        el.record(env, name, {cat: check})
                    cache[name] = {"date": datetime.date.today().isoformat(), "found": list(found) if found else None,
                                   **out[name], **({"site": opts["--site"]} if opts.get("--site") else {})}
        out[name]["seconds"] = round(time.monotonic() - start, 1)
        print(" | ".join(str(x).replace(" | ", " / ") for x in (name, out[name]["verdict"], out[name]["why"],
                                                                 out[name].get("item", ""), f"{out[name]['seconds']} s")))
    import recordlib
    if record and cache_path:
        recordlib.write_file(cache_path, json.dumps(cache, ensure_ascii=False, indent=1))
    if opts.get("--out"):  # a tmp and a replace: a cut run never leaves half a file the workflow reads
        recordlib.write_file(opts["--out"], json.dumps(out, ensure_ascii=False, indent=1))
    counts = {}
    for v in out.values():
        counts[v["verdict"]] = counts.get(v["verdict"], 0) + 1
    print(f"{len(out)} employers: " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))


if __name__ == "__main__":
    main()
