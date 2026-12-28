"""The free look at an employer nobody checked yet: Wikidata, before any model is asked.

employer_lookup.py <name> ... [--file <search file>] [--record] [--out <file>] [--site <the employer's own site>]

One line an employer: name | verdict | why.
    exclude     its industry or its country is one the person's rules exclude
    go on       the item was found and touches no rule, or only one the rules allow
    undecided   no one item fits the name, nothing but the name says it is this employer, or the person's notes decide:
                the cheap check looks further
    known       it is in the records already
An item is the employer only when its official website is named in a posting of it (--file) or given (--site). Anything
else is a lead. --record keeps the findings and what was read, so nobody is looked up twice. About 6 seconds each:
Wikidata takes one request every 2 seconds.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employers
import jsenv
import model
import names
import store
import web

API = "https://www.wikidata.org/w/api.php?"
AGENT = {"User-Agent": "cenk-jobs (employer lookup; one request every 2 seconds)"}
CLAIMS = {"industry": "P452", "country": "P17", "origin": "P495", "parent": "P749", "owner": "P127"}
DEFENCE = re.compile(r"(?i)\b(arms|armaments?|defen[cs]e|military|weapons?|munitions?)\b")
SHARED = re.compile(  # sites many companies share: only a page of its own there names one
    r"(^|\.)(facebook|linkedin|instagram|twitter|x|youtube|github|gitlab|medium|google|wikipedia|apple|notion|linktr|"
    r"crunchbase|xing|t|vk)\.(com|org|ee|site|me)$"
)
STATES = {  # a state's other names, as Wikidata does not write them
    **dict.fromkeys(("usa", "us", "u.s.", "united states of america"), "united states"),
    **dict.fromkeys(("uk", "u.k.", "great britain", "britain"), "united kingdom"),
    **dict.fromkeys(("china", "prc", "mainland china"), "people's republic of china"),
    **dict.fromkeys(("uae", "emirates"), "united arab emirates"),
    **dict.fromkeys(("turkiye", "republic of turkey"), "turkey"),
    **{"russian federation": "russia", "holland": "netherlands", "czech republic": "czechia"},
    **{"state of israel": "israel", "kingdom of saudi arabia": "saudi arabia", "burma": "myanmar"},
}
PAUSE, PAUSES = 60, 5  # Wikidata said "slow down": wait, and that employer goes again after the others


class Throttled(Exception):
    pass


_last = [0.0]


def ask(**params):
    time.sleep(max(0.0, 2.0 - (time.monotonic() - _last[0])))
    _last[0] = time.monotonic()
    request = urllib.request.Request(API + urllib.parse.urlencode({**params, "format": "json"}), headers=AGENT)
    try:
        with web.urlopen(request, 20) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as fault:
        if fault.code == 429:
            raise Throttled("Wikidata asks to slow down") from fault
        raise


def label(item):
    return (item.get("labels", {}).get("en") or {}).get("value", "")


def plain(name):
    name = re.sub(r"\([^)]*\)", " ", re.sub(r"\.(io|com|ai|co|net|org|de|it|es|fr)$", "", jsenv.low(name).strip()))
    return max(names.keys(name)[0], key=len, default=name.strip())


def item_of(name):
    """What Wikidata says of an employer: {id, label, description, website, exact, industry, country...}; None when no
    one item fits the name."""
    base = plain(name)
    hits = ask(action="query", list="search", srsearch=f"{base} haswbstatement:P452", srlimit=5)
    ids = [hit["title"] for hit in hits.get("query", {}).get("search", [])]
    if not ids:
        return None
    items = entities(ids, "labels|descriptions|claims")
    exact = [i for i in ids if plain(label(items.get(i, {}))) == base]
    fits = exact or [i for i in ids if f"{names.words(label(items.get(i, {})))} ".startswith(base + " ")]
    if len(fits) != 1:  # two of one name decide nothing
        return None
    item = items[fits[0]]
    refs = {key: [value["id"] for value in values_of(item, claim)] for key, claim in CLAIMS.items()}
    named = entities(sorted({i for held in refs.values() for i in held})[:50], "labels")
    return {
        "id": fits[0],
        "label": label(item),
        "description": (item.get("descriptions", {}).get("en") or {}).get("value", ""),
        "website": values_of(item, "P856"),
        "exact": bool(exact),
        **{key: [label(named.get(i, {})) or i for i in held] for key, held in refs.items()},
    }


def entities(ids, props):
    """{id: item} of Wikidata items."""
    if not ids:
        return {}
    return ask(action="wbgetentities", ids="|".join(ids), props=props, languages="en")["entities"]


def values_of(item, claim):
    found = [c.get("mainsnak", {}).get("datavalue") for c in item.get("claims", {}).get(claim, [])]
    return [value["value"] for value in found if value]


def confirmed(websites, signs):
    """Whether what is known of the employer names one of the item's websites, at its host or one under it. Example:
    "https://acme.example/en" by a posting at "https://careers.acme.example/jobs/7"."""
    wanted = set()
    for website in websites:
        parts = urllib.parse.urlparse(str(website).lower())
        host, first = parts.netloc.split(":")[0].removeprefix("www."), parts.path.strip("/").split("/")[0]
        if not SHARED.search(host):
            wanted.add(host)
        elif first:
            wanted.add(f"{host}/{first}")
        else:  # the site's own company: only by its jobs pages
            wanted |= {f"jobs.{host}", f"careers.{host}"}
    return any(re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-]|\.\w)", signs.lower()) for w in wanted - {""})


def state_name(text):
    name = " ".join(jsenv.fold(str(text or "")).replace("\u2019", "'").lower().split()).removeprefix("the ")
    return STATES.get(name, name)


def judge(book, name, item, signs):
    """(verdict, why, the findings to keep) of what Wikidata said."""
    if not item:
        return "undecided", "no one Wikidata item fits the name", {}
    found = ties(book, item)  # {category: fact}
    # A word in the free description ("software for arms registries") is a lead, never a finding.
    lead = "defence" not in found and DEFENCE.search(item["description"])
    said = "; ".join(f"{category}: {fact}" for category, fact in found.items()) or "nothing that touches a rule"
    why = f"Wikidata ({item['label']}): {said}"
    if lead:
        why += f"; its description: {item['description'][:120]}"
    why = why[:300]
    if not item["exact"] or not confirmed(item["website"], signs):
        return "undecided", f"not certain it is the same employer: {why}"[:300], {}
    source = f"https://www.wikidata.org/wiki/{item['id']}"
    checks = {
        category: {"status": "flagged", "level": "direct", "source_url": source,
                   "fact": f"Wikidata ({item['label']}): {fact}"}
        for category, fact in found.items()
    }  # fmt: skip
    if any(book.rules["categories"][category]["action"] == "exclude" for category in found):
        return "exclude", why, checks
    if lead:
        return "undecided", why, checks
    if any(book.notes_key(category) for category in found):
        return "undecided", why + "; the person's notes decide", checks
    return "go on", why, checks


def ties(book, item):
    """{category: fact} of an item's industry and countries that touch the person's rules."""
    found = {}
    industry = [x for x in item["industry"] if DEFENCE.search(x)]
    if industry and "defence" in book.rules["categories"]:
        found["defence"] = "; ".join(industry)
    for category, setting in book.rules["categories"].items():
        state = state_name(setting.get("state"))
        if not state:
            continue
        facts = [f"headquartered in {s}" for s in item["country"] if state_name(s) == state]
        facts += [f"founded in {s}" for s in item["origin"] if state_name(s) == state]
        if facts:
            found[category] = "; ".join(facts)
    return found


def signs_of(company):
    """What a search file says of an employer beside its name: its postings' links and saved texts."""
    out = []
    for job in company.get("jobs") or []:
        out += [str(job.get("url") or ""), str(job.get("apply_url") or "")]
        if job.get("text_file") and os.path.isfile(job["text_file"]):
            with open(job["text_file"], encoding="utf-8-sig") as f:
                out.append(f.read())
    return "\n".join(out)


def look(book, name, signs, cache):
    """(verdict, why, checks) of one name; an item read before is judged again, with no request."""
    seen = book.judge(name)
    if seen["verdict"] == "exclude":
        return "exclude", "in the records: " + "; ".join(book.why(name))[:200], {}
    if not seen["never_checked"]:
        return "known", "in the records", {}
    if name not in cache:
        cache[name] = {"date": model.today(), "item": item_of(name)}
    return judge(book, name, cache[name]["item"], signs + "\n" + cache[name].get("site", ""))


def look_all(book, signs, cache):
    """{name: (verdict, why, findings)}, each printed as it comes. signs: {name: what is known of it}."""
    out, queue, pauses = {}, list(signs), 0
    while queue:
        name = queue.pop(0)
        try:
            out[name] = look(book, name, signs[name], cache)
        except Throttled as fault:
            pauses += 1
            if pauses <= PAUSES:
                time.sleep(PAUSE)
                queue.append(name)
                continue
            out[name] = "undecided", f"not looked up: {fault}", {}
        except (OSError, ValueError, KeyError) as fault:
            out[name] = "undecided", f"not looked up: {type(fault).__name__} {fault}"[:200], {}
        print(f"{name} | {out[name][0]} | {out[name][1]}")
    return out


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--file")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--out")
    parser.add_argument("--site", default="")
    parser.add_argument("--env")
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    companies = (store.read_json(a.file) or {}).get("companies") or [] if a.file else []
    signs = {name: a.site for name in a.names} | {c["name"]: signs_of(c) for c in companies}
    if not signs or a.site and len(signs) != 1:
        parser.error("give names or --file <search file>; --site goes with one name")
    cache_file = os.path.join(store.folder(env), "public-lookup.json")
    cache = store.read_json(cache_file) or {}
    found = look_all(employers.of(store.read(env)), signs, cache)
    if a.site and a.names[0] in cache:
        cache[a.names[0]]["site"] = a.site
    if a.record:
        with store.edit(env) as rec:
            for name, (_, _, checks) in found.items():
                if checks:
                    employers.of(rec).record(name, checks)
            store.write_file(cache_file, store.to_text(cache))
    if a.out:
        rows = {name: {"verdict": verdict, "why": why} for name, (verdict, why, _) in found.items()}
        store.write_file(a.out, store.to_text(rows))
    print(f"{len(found)} employers looked up")


if __name__ == "__main__":
    main(sys.argv[1:])
