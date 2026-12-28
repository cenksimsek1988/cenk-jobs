"""Places and work modes in texts, by any of their names, and which of them the person takes.

A place is compared by its English name: "Milano, Italia" is "milan, italy", "Remote - Türkiye" is in Turkey.
"""

import dataclasses
import json
import os
import re

import jsenv
import model
import store

# A country's names in the languages postings are written in.
COUNTRY_NAMES = {
    "italy": "italia, italya, italien, italie",
    "germany": "germania, almanya, deutschland, allemagne, alemania",
    "spain": "spagna, ispanya, spanien, espagne, espana",
    "france": "francia, fransa, frankreich",
    "turkey": "turkiye, turchia, turkei, turquie, turquia",
    "austria": "avusturya, osterreich, autriche",
    "switzerland": "svizzera, isvicre, schweiz, suisse, suiza",
    "netherlands": "the netherlands, holland, olanda, hollanda, niederlande, pays-bas, paises bajos, nederland, "
    "paesi bassi",
    "belgium": "belgio, belcika, belgien, belgique, belgica, belgie",
    "portugal": "portogallo, portekiz",
    "greece": "grecia, yunanistan, griechenland, grece, ellada",
    "poland": "polonia, polonya, polen, pologne, polska",
    "sweden": "svezia, isvec, schweden, suede, suecia, sverige",
    "norway": "norvegia, norvec, norwegen, norvege, noruega, norge",
    "denmark": "danimarca, danimarka, danemark, dinamarca, danmark",
    "finland": "finlandia, finlandiya, finnland, finlande, suomi",
    "ireland": "irlanda, irland, irlande",
    "united kingdom": "uk, great britain, regno unito, birlesik krallik, vereinigtes konigreich, royaume-uni, "
    "reino unido",
    "england": "inghilterra, ingiltere, angleterre, inglaterra",
    "czechia": "czech republic, cechia, repubblica ceca, cekya, tschechien, tchequie, chequia, cesko",
    "romania": "romanya, rumanien, roumanie, rumania",
    "hungary": "ungheria, macaristan, ungarn, hongrie, hungria, magyarorszag",
    "bulgaria": "bulgaristan, bulgarien, bulgarie",
    "croatia": "croazia, hirvatistan, kroatien, croatie, croacia, hrvatska",
    "luxembourg": "lussemburgo, luksemburg, luxemburg, luxemburgo",
    "cyprus": "cipro, kibris, zypern, chypre, chipre",
    "estonia": "estonya, estland, estonie, eesti",
    "latvia": "lettonia, letonya, lettland, lettonie, letonia, latvija",
    "lithuania": "lituania, litvanya, litauen, lituanie, lietuva",
    "slovakia": "slovacchia, slovakya, slowakei, slovaquie, eslovaquia, slovensko",
    "slovenia": "slovenya, slowenien, slovenie, eslovenia, slovenija",
    "serbia": "sirbistan, serbien, serbie, srbija",
    "ukraine": "ucraina, ukrayna, ucrania, ukraina",
    "united states": "us, usa, u.s., united states of america, stati uniti, amerika birlesik devletleri, "
    "vereinigte staaten, etats-unis, estados unidos",
    "india": "hindistan, indien, inde",
    "israel": "israele, israil",
    "canada": "kanada",
    "russia": "rusya, russland, russie, rusia, rossiya",
    "brazil": "brasile, brezilya, brasilien, bresil, brasil",
}
COUNTRY_NAMES = {k: tuple(n.strip() for n in v.split(",")) for k, v in COUNTRY_NAMES.items()}
COUNTRY_RE = re.compile(
    r"(?<!\w)("
    + "|".join(sorted((re.escape(n) for v in COUNTRY_NAMES.values() for n in v), key=len, reverse=True))
    + r")(?!\w)"
)
COUNTRY_OF = {n: k for k, v in COUNTRY_NAMES.items() for n in v}

CITIES = {
    "roma": "rome",
    "milano": "milan",
    "torino": "turin",
    "firenze": "florence",
    "napoli": "naples",
    "venezia": "venice",
    "munchen": "munich",
    "muenchen": "munich",
    "koln": "cologne",
    "koeln": "cologne",
    "nurnberg": "nuremberg",
    "wien": "vienna",
    "zuerich": "zurich",
    "praha": "prague",
    "lisboa": "lisbon",
    "warszawa": "warsaw",
    "bruxelles": "brussels",
    "brussel": "brussels",
    "geneve": "geneva",
    "kobenhavn": "copenhagen",
    "goteborg": "gothenburg",
    "bucuresti": "bucharest",
    "athina": "athens",
    "krakow": "cracow",
    "antwerpen": "antwerp",
    "sevilla": "seville",
}

# The words of a label that name no place: "Fully remote, Europe".
NO_PLACE = re.compile(
    r"\b(fully|full|completely|entirely|remote|remotely|work|working|from|home|office|in|or|and|the|"
    r"of|only|any|anywhere|worldwide|world|wide|global|globally|within|across|based|first|friendly|"
    r"jobs?|positions?|roles?|european|europe|union|eu|eea|emea|timezones?|time|zones?|cet|cest|"
    r"gmt|utc|hybrid)\b|[\W\d_]+"
)


def english(text):
    """A text in plain letters, each country and city by its English name."""
    named = COUNTRY_RE.sub(lambda m: COUNTRY_OF[m.group(1)], jsenv.plain(text or ""))
    return re.sub(r"\w+", lambda m: CITIES.get(m.group(0), m.group(0)), named)


def has_words(text, words):
    """Whether a text holds one of the words or phrases, whole. Example: "tech lead" is in "Tech Lead, Payments", not in
    "Lead Project Manager"; "lead" is not in "Leadership Coach"."""
    text = jsenv.plain(text)
    return any(re.search(r"(?<![a-z0-9])" + re.escape(jsenv.plain(w)) + r"(?![a-z0-9])", text) for w in words)


def in_place(text, places):
    return has_words(english(text), [english(p) for p in places])


def all_names(places):
    """Each place with its other names, in lower case, for a check that compares words alone."""
    out = []
    for place in places:
        key = english(place).strip()
        out += [jsenv.low(str(place)), key, *COUNTRY_NAMES.get(key, ()), *(c for c, e in CITIES.items() if e == key)]
    return list(dict.fromkeys(x for x in out if x))


def terms(text):
    """The terms of a comma-separated setting, in lower case."""
    return [jsenv.low(t.strip()) for t in str(text or "").split(",") if t.strip()]


def mode_key(text):
    """remote, hybrid or on-site when a text names exactly one of them, else unknown: "Oslo, not remote" is unknown."""
    text = str(text or "")
    if re.search(r"(?i)\b(?:not|non|no)[- ]+(?:fully[- ]+)?(?:remote|hybrid|on[- ]?site)\b", text):
        return "unknown"
    remote = re.search(r"(?i)\bremote\b|\bwork from home\b|\bwfh\b", text)
    hybrid = re.search(r"(?i)\bhybrid\b", text)
    office = re.search(r"(?i)\bon[- ]?site\b|\bin[- ]office\b|\boffice[- ]based\b|\bin person\b", text)
    if hybrid:
        return "unknown" if remote else "hybrid"
    if remote:
        return "unknown" if office else "remote"
    return "on-site" if office else "unknown"


# --- the person's scope ---

SCOPE = ("any_mode_places", "remote_regions", "not_places")


def search_scope(env):
    """preferences.locations.search_scope of the career record: the places taken in any work mode, the regions a remote
    job may hire from, and the earlier periods with other places."""
    path = os.path.join(env.home, "career-records", "career.json")
    try:
        with open(path, encoding="utf-8-sig") as f:
            record = json.load(f)
    except FileNotFoundError:
        return {}
    except ValueError as fault:
        raise SystemExit(f"{store.shown(env, path)} cannot be read ({fault})") from fault
    held = record
    for key in ("preferences", "locations", "search_scope"):
        held = held.get(key) if isinstance(held, dict) else None
    return held if isinstance(held, dict) else {}


def scope_in(scope, day=None):
    """The scope in force on a day: {each of SCOPE: a list in lower case, None when it names none, "until": the last day
    of its period, None for the current one}. A job is judged by the scope of the day it was found. A period:
    {"until": "2026-11-16", "any_mode_places": ["Rome"]}."""

    def of(holder, key):
        values = holder.get(key)
        return [jsenv.low(str(v).strip()) for v in values if str(v).strip()] if isinstance(values, list) else None

    now = {"until": None, **{key: of(scope, key) or None for key in SCOPE}, "not_places": None}
    periods = [p for p in scope.get("periods") or [] if isinstance(p, dict) and model.is_day(p.get("until"))]
    past = next((p for p in sorted(periods, key=lambda p: p["until"]) if day and p["until"] >= str(day)[:10]), None)
    return {"until": past["until"], **{key: of(past, key) or now[key] for key in SCOPE}} if past else now


# A label that names no city or country, only how far a job hires: "EMEA", "Europe; Worldwide".
REGION = re.compile(r"\b(eu|emea|europe|european union|worldwide|anywhere|global)\b")
OFFICE = re.compile(r"\b(hybrid|office|on-?site)\b")
# A bare "Remote", with a word of degree: "Fully remote", "100% remote".
BARE = re.compile(r"\b(full|fully|completely|entirely|remote|remotely|100)\b|[\W_]+")


def is_remote(label):
    """Whether a place label is a remote one, or names only regions. "Berlin (Hybrid, 2 days remote)" is an office."""
    text = english(label)
    if OFFICE.search(text):
        return False
    return "remote" in text or bool(REGION.search(text)) and not re.sub(r"\band\b|[\W_]+", "", REGION.sub("", text))


@dataclasses.dataclass
class Scope:
    """Where the person works: `office` in any work mode (none named: anywhere), `remote` the regions a remote job may
    hire from, `never` the places ruled out, also inside an accepted country."""

    office: list
    remote: list
    never: list

    def takes(self, label):
        """Example: with office Rome and remote EU, "Remote - EU" and "Rome (Hybrid)", never "Remote - US"."""
        if in_place(label, self.never):
            return False
        if is_remote(label):
            bare = not BARE.sub("", english(label))
            return bare or in_place(label, [*self.office, *self.remote, "worldwide", "anywhere", "global"])
        return not self.office or in_place(label, self.office)


def scope(env, day=None):
    """The person's scope on a day, today by default: the career record's, each part it lacks from job-search.env."""
    held = scope_in(search_scope(env), day)
    keys = zip(SCOPE, ("PLACES", "REMOTE_REGIONS", "NOT_PLACES"), strict=True)
    return Scope(*(terms(env.get(key)) if held[name] is None else held[name] for name, key in keys))


# --- the person's pay figure of a place, private ---


def pay_table(env):
    """{place: figure}: worked out once a place from the person's pay rule. Example: {"Vienna": "75000 EUR a year"}."""
    path = os.path.join(store.folder(env), "pay-by-city.json")
    try:
        with open(path, encoding="utf-8-sig") as f:
            table = json.load(f)
    except (FileNotFoundError, ValueError):
        return {}
    return table if isinstance(table, dict) else {}


def pay_for(table, location):
    """The figure for a location: its city's before its country's; a general one ("Remote") only when the location names
    no place, so a job remote from one country never gets another's. "" when there is none."""
    place, best = english(location), None
    for name, figure in table.items():
        key = english(name).strip()
        found = re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", place) if key else None
        general = not NO_PLACE.sub("", key)
        if found and not (general and NO_PLACE.sub("", place)):
            rank = (general, key in COUNTRY_NAMES, found.start())
            best = min(best or (rank, figure), (rank, figure), key=lambda b: b[0])
    return best[1] if best else ""
