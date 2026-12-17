"""Which postings are the same job offer, so that no offer is applied to twice (0.102.0).

    offers.py show <job id>                                  what the job repeats, and why: one line per earlier job
    offers.py answer <job id> same|another <earlier job id>  the person's word on a pair; it beats every comparison
    offers.py answer <job id> again <earlier job id>         the same offer, and the person applies to it again: this
                                                             job alone goes on; sent, its row gets repeat_of
    offers.py build [--apply]                                the offer id and job numbers of every job in the
                                                             records, from the saved texts; counts only, written
                                                             with --apply
    offers.py check                                          counts: what is kept to compare with, how alike the
                                                             texts of repeated jobs are; each job the offers file
                                                             joins to an earlier one, by the rule that joins them,
                                                             and the open jobs a brief refuses that way (0.106.0)

Two postings are compared by the job number, the employer, the title and its level, the team, the place and the text
of the role (Offers.compare). Four answers:
  same    one offer: the same job number (a hiring system's own id, the job's internal number, a posting page with its
          number), or the same employer, title and level with a text HI or more alike
  place   the same, in another place: one role in several places, one application
  new     another offer: under LO alike, both whole texts read, and another title, place or team, or both ads listed
          at once on one hiring system; or, with a text missing, a title that is not near (place words and a level only
          one of them names do not count; two levels do)
  unsure  everything else
A hiring system's own number beats a different title and employer name; a posting page's number or a requisition
number under another title is unsure. Alike: the share of the shorter text's word pairs the other one holds, without
the sentences the employer repeats in its other ads. An earlier job with no text is compared by the requirement lines
its fit check kept. HI and LO were set on made-up ads, not on real repeats ("offers.py check" counts those).
Where it is asked: collect_postings.py (repeat_of: only a proven same is left out), track.py sync (settle: after the
fit check), track.py brief (gate: right before sending). Doubt about a job already applied to is a question on the
Questions page (ask), never a silent send. Against a job applied to, only a rule on the pair itself proves "same"; one
offer in the offers file alone (joined through another of its jobs) is a question (0.106.0).
OFFERS (default offers.json beside TRACKER) holds, per job: offer (the id of the offer's first job), numbers, team,
first and last (the days its ad was seen listed), another, same and again (the person's word), brief (the day its
brief was written), fetched. No file, or a job missing from it, says nothing: the records themselves are compared. Add
--env <job-search.env> anywhere to pick the env file.
Example: "J9 repeats R1 (applied 2026-10-03): the same job number".
"""
import collections
import datetime
import os
import re
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade  # noqa: E402
import choices  # noqa: E402
import cli  # noqa: E402
import employerlib as el  # noqa: E402
import fetch_jd  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
import reposts  # noqa: E402
from trackerlib import (CAPS, CITIES, is_open, is_sent, job_urls, link_key, note_key, reason_code,  # noqa: E402
                        shorten)

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

SAME, PLACE, NEW, UNSURE = "same", "place", "new", "unsure"
HI, LO = 0.80, 0.60  # alike: from HI one text, under LO another one
COPY = 0.85  # another employer's name over the same text: a recruiter's copy, maybe
FULL = 40  # words: a shorter text proves nothing
ALONE = "one offer in the offers file alone, no rule on the pair itself"  # 0.106.0: asked, never refused
PAIRS = 20  # word pairs: fewer left without the repeated sentences, and the whole texts are compared
FACTS = 0.60  # two languages: the share of the technologies and figures both hold
LEVELS = {"junior": "junior", "jr": "junior", "mid": "mid", "senior": "senior", "sr": "senior", "staff": "staff",
          "principal": "principal", "lead": "lead", "head": "head", "intern": "intern", "working": "intern",
          "student": "intern", "director": "director", "manager": "manager", "i": "1", "ii": "2", "iii": "3",
          "iv": "4"}
TECH = frozenset("""java kotlin scala groovy go golang rust python ruby php c++ c# .net f# typescript javascript node.js
react angular vue svelte spring quarkus micronaut django flask rails laravel kafka rabbitmq postgresql postgres mysql
mariadb oracle mongodb cassandra dynamodb redis elasticsearch opensearch lucene solr kubernetes docker helm terraform
ansible jenkins aws azure gcp grafana prometheus datadog grpc graphql keycloak oauth saml openid hl7 fhir dash hls drm
sap abap salesforce ewm sql cobol snowflake databricks spark flink airflow hadoop android ios swift flutter
tensorflow pytorch""".split())
STOPWORDS = {"en": "you the and with our for", "it": "che con di per hai della", "de": "du mit und der die ist",
             "fr": "les des une avec pour sur", "tr": "ve bir ile için gibi", "es": "los las una con para del",
             "nl": "het een van voor je wij", "pl": "oraz dla jest się na do"}
STOPWORDS = {k: frozenset(v.split()) for k, v in STOPWORDS.items()}
COUNTRIES = frozenset("""italy italia germany deutschland france spain espana portugal austria osterreich switzerland
schweiz suisse belgium netherlands nederland luxembourg ireland united kingdom uk england scotland denmark danmark
norway norge sweden sverige finland suomi iceland poland polska czechia czech republic slovakia hungary romania
bulgaria greece croatia slovenia serbia estonia latvia lithuania malta cyprus ukraine turkey turkiye states usa us
canada india australia the""".split())  # alone, a country names no city
OPEN_PLACE = frozenset("""remote hybrid onsite anywhere worldwide global emea eu europe european union region regions
home office""".split())
# The systems whose own id is one posting (reposts.VACANCY): two such ids listed at once are two postings.
SYSTEMS = frozenset(name for name, _ in reposts.VACANCY)
# A skip that says nothing of the offer itself: its place, the limit, a title twin of before 0.102.0.
NO_BLOCK = ("location", "duplicate", "repost", "employer-limit")
# The gap kinds a fit check gives for a place: such a skip never blocks the same role elsewhere.
PLACE_GAPS = ("hard", "relocation", "pay_below")
OPTIONS = "apply:Another job, apply|again:The same job, apply again|skip:The same job, leave it out"
WORDS = ("another", "same", "again")  # the person's word on a pair
# A query key that names a posting; any other number in a link's query (a department) is no job's.
JOB_KEY = re.compile(r"(?i)(?:^|&)(?:(?:career_)?(?:job|offer|vacancy|posting|position|req|requisition|opening)[a-z_-]*"
                     r"|[a-z]*jobid|id|jid|pid|jk|ref)=[^&]*\d{5,}")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
HEADER = fetch_jd.HEADER


def plain_words(text):
    """The text's words, lower case: letters, digits, "+", "#" and an inner point. Example: "C++, .NET 8." ->
    ["c++", ".net", "8"]."""
    out = []
    for word in re.sub(r"[^\w+#.]+", " ", jsenv.low(text or "")).split():
        word = word.rstrip(".") if not word.startswith(".") else "." + word.strip(".")
        if word.strip("."):
            out.append(word)
    return out


def folded(text):
    """Lower case, accents dropped (jsenv.plain). Example: "Zürich" -> "zurich"."""
    return jsenv.plain(text or "")


def sentences(text):
    """The text's sentences and lines, each as its words in one string; none twice."""
    parts = (" ".join(plain_words(p)) for p in re.split(r"(?<=[.!?])\s+|\n+", str(text or "")))
    return list(dict.fromkeys(p for p in parts if p))


def word_pairs(parts):
    """The set of two-word sequences of the sentences."""
    out = set()
    for part in parts:
        words = part.split()
        out.update(zip(words, words[1:]))
    return out


def level(title_words):
    return frozenset(LEVELS[w] for w in title_words if w in LEVELS)


def language(words):
    """The language most of a text's short words are in, "" when none."""
    seen = collections.Counter(words)
    best = max(STOPWORDS, key=lambda k: sum(seen[w] for w in STOPWORDS[k]))
    return best if sum(seen[w] for w in STOPWORDS[best]) else ""


def facts(words):
    """The technologies and figures of a text's words."""
    return {w for w in words if w in TECH or w.isdigit()}


def cities(place):
    """(the place's city words, True when it is or may be remote, or names a country alone). Example: "Roma, Italy" ->
    ({"rome"}, False); "Remote - Italy" -> ({"italy"}, True)."""
    words = re.sub(r"[^\w]+", " ", folded(place)).split()
    loose = any(w in OPEN_PLACE for w in words) or bool(words) and all(w in COUNTRIES for w in words)
    parts = [re.sub(r"[^\w]+", " ", p).split() for p in folded(place).split(",")]
    first = next((p for p in parts if any(w not in COUNTRIES for w in p)), parts[0])  # "Italy, Rome" is Rome
    return {CITIES.get(w, w) for w in first if w not in OPEN_PLACE and not w.isdigit()}, loose


def places_differ(one, two):
    """True only for two named cities: a remote place, a missing one or a shared word is no proof of another place."""
    (a, loose_a), (b, loose_b) = cities(one), cities(two)
    return bool(a and b) and not loose_a and not loose_b and not a & b


def bare(words, *places, near=False):
    """A title's words without the postings' city names and work modes; near: without its level too, the words kept
    when nothing else is left. Example: "Backend Engineer - Milan (Hybrid)" in Milan -> {"backend", "engineer"}."""
    drop = {"remote", "hybrid", "onsite"}.union(*(cities(p)[0] for p in places))
    left = {w for w in words if CITIES.get(folded(w), folded(w)) not in drop and not (near and w in OPEN_PLACE)}
    return (frozenset(w for w in left if w not in LEVELS) if near else frozenset(left)) or frozenset(words)


def teams_differ(one, two):
    """True for two named teams with no name inside the other ("Payments", "Payments Core": no proof)."""
    a, b = set(plain_words(one)), set(plain_words(two))
    return bool(a and b) and not a <= b and not b <= a


def page_number(url):
    """A posting page that names its number, as "page:<link key>", else "": a careers page with no number is no job's
    own. Example: "https://acme.example/careers/job/1234567" -> "page:acme.example/careers/job/1234567"."""
    key = link_key(url)
    if key.startswith(("linkedin:", "indeed:")):
        return "page:" + key
    path, _, query = key.partition("?")
    folders, _, last = path.rstrip("/").rpartition("/")
    if folders.rpartition("/")[2] in ("company", "companies", "employer", "employers"):
        last = ""  # an employer's own page
    return "page:" + key if folders and re.search(r"\d{5,}", last) or JOB_KEY.search(query) else ""


def numbers_of(links):
    """The job numbers links name: a hiring system's own id, else the posting page's. Example:
    "https://boards.greenhouse.io/acme/jobs/4567890" -> {"greenhouse:4567890"}."""
    return {n for n in (reposts.vacancy_id(u) or page_number(u) for u in links if u) if n}


def board_numbers(source, job):
    """(numbers, team) a board's own answer gives for one posting, beside its link (collect_postings.parse). The
    employer's requisition number counts only within that employer, and only when it holds a digit. Example:
    Greenhouse {"internal_job_id": 12, "requisition_id": "R-7", "departments": [{"name": "Data"}]} ->
    (["greenhouse-job:12", "req:r-7"], "Data")."""
    numbers, team, req = [], "", ""
    if source == "greenhouse":
        if job.get("internal_job_id"):
            numbers.append(f"greenhouse-job:{job['internal_job_id']}")
        req = job.get("requisition_id")
        team = ", ".join(str(d.get("name")) for d in job.get("departments") or []
                         if isinstance(d, dict) and d.get("name"))
    elif source == "ashby":
        team = job.get("team") or job.get("department")
    elif source == "lever":
        kinds = job.get("categories") if isinstance(job.get("categories"), dict) else {}
        team = kinds.get("team") or kinds.get("department")
    elif source == "smartrecruiters":
        req = job.get("refNumber")
        team = job["department"].get("label") if isinstance(job.get("department"), dict) else ""
    req = " ".join(jsenv.low(req or "").split())
    if any(c.isdigit() for c in req):
        numbers.append("req:" + req[:60])
    return numbers, str(team or "").strip()[:80]


class Post:
    """One posting as it is compared: a tracker row, or one this run found."""

    def __init__(self, job_id, company, title, place="", links=(), text=None, row=None, held=None, sent=False):
        held = held if isinstance(held, dict) else {}
        self.id, self.company, self.title, self.place = str(job_id), company or "", title or "", str(place or "")
        self.row, self.sent = row or {}, sent
        self.status = self.row.get("status") or ""
        self.links = [u for u in links if u]
        self.numbers = numbers_of(self.links) | {str(n) for n in held.get("numbers") or []}
        self.team = held.get("team") or ""
        self.offer = held.get("offer") or self.id  # a job the file does not name is its own offer
        self.first, self.last = held.get("first") or "", held.get("last") or ""
        self.another, self.same, self.again = (set(held.get(k) or []) for k in WORDS)
        if self.row.get("repeat_of"):  # recorded as a deliberate second application (track.py set repeat_of=)
            self.again.add(self.row["repeat_of"])
        self.brief = held.get("brief") or ""
        self.fetched = held.get("fetched") or ""
        self.key = reposts.title_key(self.title)
        self.titles = {self.key} - {frozenset()}  # with its own title and its prepared one (Offers.whole)
        self._text = text  # None: read when it is asked for
        self._asks = None
        self.filled = False  # its prep is read (Offers.whole)
        self.parts = self.words = None

    def set_text(self, text):
        self._text = HEADER.sub("", str(text or ""))
        self.words = plain_words(self._text)
        self.parts = sentences(self._text)


class Offers:
    """The records' postings, compared with each other and with this run's."""

    def __init__(self, env, store=None):
        self.env = env
        self.data = recordlib.load_or_exit(env, "offers", {"jobs": {}})[0]
        self.held = shaped(env, self.data)
        self.store = store or jobstore.open(env)
        self.scanned = {}  # the application folders, listed once (fetch_jd.text_files)
        self.employers = el.checks_file(env).get("employers", {}) if env.get("EMPLOYER_CHECKS") else {}
        self.keys = {}  # (employer, side) -> its keys
        self.posts, self.by_employer = {}, collections.defaultdict(list)
        self.by_number = collections.defaultdict(list)
        self.repeated = {}  # employer -> {sentence: [(posting id, its title key)]}
        pipeline = {}  # PIPELINE unset or not there: the status and the date say "sent"
        if self.store.layout == "new" or env.get("PIPELINE") and os.path.exists(env.path("PIPELINE")):
            try:  # one that cannot be read stops here: a job applied to could be missed
                pipeline = self.store.pipeline("all")
            except (OSError, ValueError) as problem:
                sys.exit(recordlib.broken(env, recordlib.path(env, "pipeline"), problem))
        # The stored rows: a flat row of an unsplit tracker holds the prepared title alone.
        self.stored = {job["id"]: job for _, job in self.store.pairs("all") if job.get("id")}
        self.own_note = note_key(self.store.tracker(scope="all"))
        for row in self.store.jobs("all"):
            if row.get("id"):
                sent = bool(row.get("status") == "submitted" or row.get("applied") or row["id"] in (pipeline or {}))
                self.add(Post(row["id"], row.get("company"), row.get("title"), row.get("location"), job_urls(row),
                              row=row, held=self.held.get(row["id"]), sent=sent))

    def add(self, post):
        """Takes a posting into the index (a tracker row, or one this run found)."""
        self.posts[post.id] = post
        for key in self.employer_keys(post.company, "stored"):
            self.by_employer[key].append(post.id)
        for number in post.numbers:
            self.by_number[number].append(post.id)
        self.repeated = {}

    def listed(self, links, today):
        """The open and applied-to jobs whose ad is among links (trackerlib.link_key), seen listed today."""
        for post in self.posts.values():
            if post.row and (post.sent or is_open(post.status)) and any(link_key(u) in links for u in post.links):
                post.first, post.last = post.first or today, today

    def employer_keys(self, name, side):
        if (name, side) not in self.keys:
            self.keys[name, side] = reposts.employer_keys(self.env, name, self.employers, side) if name else set()
        return self.keys[name, side]

    def same_employer(self, one, two):
        return bool(self.employer_keys(one.company, "stored") & self.employer_keys(two.company, "lookup"))

    def at_employer(self, post):
        """The ids of the postings at the post's employer, in the records' order, itself left out."""
        ids = {i for key in self.employer_keys(post.company, "lookup") for i in self.by_employer.get(key, ())}
        return [i for i in self.posts if i in ids and i != post.id]

    def earlier(self, post):
        """The postings to compare the post with: its employer's, and any with one of its job numbers."""
        ids = dict.fromkeys(self.at_employer(post))
        ids.update(dict.fromkeys(i for n in sorted(post.numbers) for i in self.by_number.get(n, ()) if i != post.id))
        return [self.posts[i] for i in ids]

    # --- what is known of a posting -----------------------------------------------------------------------------------
    def whole(self, post):
        """The post with its prepared link's job number, its other titles and its requirement lines (read once)."""
        if not post.filled:
            post.filled = True
            prep = self.store.held_prep(post.row, True) if post.row else {}
            prep = prep if isinstance(prep, dict) else {}
            post.prep = prep
            if post.row:
                stored = self.stored.get(post.id, post.row)
                post.titles |= reposts.title_keys(dict(stored, prep=prep), self.store.full,
                                                  self.store.title if self.store.layout == "new" else None)
            if prep.get("apply_url"):
                post.numbers |= numbers_of([prep["apply_url"]])
            asks = prep.get("requirements")
            post._asks = [str(r["text"]) for r in asks if isinstance(r, dict) and r.get("text")] \
                if isinstance(asks, list) else []
        return post

    def asks(self, post):
        return self.whole(post)._asks

    def files(self, post):
        """The files that may hold the posting's text (fetch_jd.text_files): the one its fit check read, then its
        application folder's, on either layout (0.106.0: an old layout's folder was never looked in)."""
        return fetch_jd.text_files(self.env, post.id, post.row or None, self.store.layout, self.scanned)

    def kept(self, post):
        """True when the job keeps an ad text (fetch_jd.kept_text): what build counts."""
        return bool(fetch_jd.kept_text(self.env, post.id, post.row or None, self.store.layout, self.scanned))

    def read(self, post):
        """Reads the posting's text once; a file that cannot be read is no text."""
        if post.parts is None:
            text = post._text
            for file in self.files(post) if text is None else ():
                try:
                    with open(file, encoding="utf-8-sig") as fh:
                        text = fh.read()
                except (OSError, ValueError):
                    continue
                if text.strip():
                    break
            post.set_text(text)
        return post

    def full(self, post):
        return len(self.read(post).words) >= FULL

    def said_elsewhere(self, one, two):
        """The sentences the two postings' employers repeat in their other ads, each of another title than theirs:
        they say nothing of the role."""
        out = set()
        for post in (one, two):
            if post.company not in self.repeated:
                seen = collections.defaultdict(list)
                for i in self.at_employer(post) + [post.id]:
                    other = self.read(self.posts[i]) if i in self.posts else self.read(post)
                    for part in other.parts:
                        seen[part].append((other.id, other.key))
                self.repeated[post.company] = seen
            seen = self.repeated[post.company]
            out |= {part for part in post.parts
                    if any(i not in (one.id, two.id) and key not in (one.key, two.key)
                           for i, key in seen.get(part, ()))}
        return out

    def alike(self, one, two):
        """How much of the shorter text the other one holds, 0 to 1; None when a text is missing or too short."""
        if self.full(one) and self.full(two):
            drop = self.said_elsewhere(one, two)
            a, b = (word_pairs(p for p in x.parts if p not in drop) for x in (one, two))
            if min(len(a), len(b)) < PAIRS:  # only shared sentences are left: the whole texts decide
                a, b = word_pairs(one.parts), word_pairs(two.parts)
            small = min(len(a), len(b))
            return len(a & b) / small if small else None
        for text, lines in ((one, two), (two, one)):
            if self.full(text) and not self.full(lines):
                asked = word_pairs(sentences("\n".join(self.asks(lines))))
                if len(asked) >= PAIRS:  # the ad's own requirement lines, looked for in the other text
                    return len(asked & word_pairs(text.parts)) / len(asked)
        return None

    def one_text(self, one, two):
        """True when the two whole texts are HI alike with every sentence counted: the same ad for several places
        repeats itself, so the shared sentences alone prove nothing."""
        if not (self.full(one) and self.full(two)):
            return False
        a, b = word_pairs(one.parts), word_pairs(two.parts)
        return bool(a and b) and len(a & b) / min(len(a), len(b)) >= HI

    def near(self, one, two):
        """True when the titles may name one role: a title missing, or LO of the words shared without place words and
        levels, and no two different levels."""
        if not one.titles or not two.titles:
            return True
        for a, b in ((a, b) for a in one.titles for b in two.titles):
            if level(a) and level(b) and level(a) != level(b):
                continue
            a, b = bare(a, one.place, two.place, near=True), bare(b, one.place, two.place, near=True)
            if len(a & b) >= LO * max(len(a), len(b)):
                return True
        return False

    def other_language(self, one, two):
        """True when both whole texts are read, in two languages."""
        if not (self.full(one) and self.full(two)):
            return False
        a, b = language(one.words), language(two.words)
        return bool(a and b and a != b)

    # --- the comparison -----------------------------------------------------------------------------------------------
    def compare(self, old, new, stored=True):
        """(answer, why) for a new posting against an earlier one: the module doc's four answers. stored=False leaves
        the offers file's joins aside: what the rules say today (offers.py check)."""
        self.whole(old), self.whole(new)
        said = self.word_of(old, new)
        if said:
            return said
        if stored and old.offer == new.offer:
            return SAME, "one offer in the records"
        employer, title = self.same_employer(old, new), bool(
            {bare(t, old.place, new.place) for t in old.titles} & {bare(t, old.place, new.place) for t in new.titles})
        moved = places_differ(old.place, new.place)
        shared = {n for n in old.numbers & new.numbers if employer or not n.startswith("req:")}
        foreign = self.other_language(old, new)
        score = None if foreign else self.alike(old, new)
        if shared:
            if not title and all(n.startswith(("req:", "page:")) for n in shared):
                return UNSURE, "the same requisition or page number, another title"
            return (PLACE if moved else SAME), "the same job number"
        share = f"the text is {score:.0%} alike" if score is not None else ""
        if not employer and title and not (old.company and new.company):
            return UNSURE, "no employer named, the same title"
        if not employer:
            return (UNSURE, f"another employer's name, {share}") if score is not None and score >= COPY \
                and self.full(old) and self.full(new) else (NEW, "another employer")
        if foreign:
            a, b = facts(old.words), facts(new.words)
            small = min(len(a), len(b))
            if title or not moved and small < 3 or small >= 3 and len(a & b) / small >= FACTS:
                return UNSURE, "another language, the same title or technologies, or too few to tell"
            return NEW, "another language and other technologies"
        if score is None:
            return (UNSURE, "no text to compare, the same or a near title") if self.near(old, new) \
                else (NEW, "another title")
        other_team = teams_differ(old.team, new.team)
        if score >= HI and title:
            if other_team:
                return UNSURE, f"{share}, another team"
            if self.other_number(old, new):
                return UNSURE, f"{share}, another job number at the employer"
            if self.at_once(old, new) and not moved and self.two_ids(old, new):
                return UNSURE, f"{share}, both listed at once under two numbers"
            return (PLACE if moved else SAME), share
        if score >= LO:
            return UNSURE, share + ("" if title else ", another title")
        if not (self.full(old) and self.full(new)):  # requirement lines alone prove no other offer
            tongues = {language(p.words if self.full(p) else plain_words(" ".join(self.asks(p)))) for p in (old, new)}
            if self.near(old, new) or len(tongues - {""}) > 1:
                return UNSURE, f"{share}, one ad's whole text is not kept"
            return NEW, share
        if self.near(old, new) and self.one_text(old, new):
            return UNSURE, f"{share} without the sentences other ads repeat, the whole texts {HI:.0%} or more"
        if not title or moved or other_team or self.at_once(old, new) and self.two_ids(old, new):
            return NEW, share
        return UNSURE, f"{share}, the same title and place"

    def joined_by(self, old, post, members):
        """How a rule makes post one offer with old today, the offers file left aside: by the person's word, one job
        number, or a text 80% or more alike with the same title; else through another job of their offer (members:
        its jobs), else none: the file alone joins them. Example: "through another job of its offer"."""
        answer, why = self.compare(old, post, stored=False)
        if answer in (SAME, PLACE):
            return ("the person's word" if why.startswith("the person's word") else
                    "one job number" if why == "the same job number" else f"{HI:.0%} or more alike with the same title")
        if any(self.compare(p, post, stored=False)[0] in (SAME, PLACE)
               for p in members if p.id not in (old.id, post.id)):
            return "through another job of its offer"
        return "no rule joins it today"

    def word_of(self, old, new):
        """The person's own word on the pair, or on two jobs of the two offers; None without one."""
        def offer_named(other, words):
            return any(i in self.posts and self.posts[i].offer == other.offer for i in words)
        # The pair itself first: a word on it beats one on another job of the offer.
        for hit in (lambda other, words: other.id in words, offer_named):
            if hit(old, new.another) or hit(new, old.another):
                return NEW, "the person's word: another job"
            if hit(old, new.same) or hit(new, old.same):
                return SAME, "the person's word: the same job"
        return None

    def approved(self, post, old):
        """True when the person said to apply again to the offer old is of (post.again): for this job alone."""
        return any(i == old.id or i in self.posts and (self.posts[i].offer == old.offer or
                                                       self.compare(self.posts[i], old)[0] in (SAME, PLACE))
                   for i in post.again)

    @staticmethod
    def at_once(one, two):
        """True when both ads were seen listed on one day."""
        return bool(one.first and two.first) and max(one.first, two.first) <= min(one.last, two.last)

    @staticmethod
    def other_number(one, two):
        """True when the employer itself numbers the two as two jobs (its internal or requisition number)."""
        for kind in ("greenhouse-job:", "req:"):
            a, b = ({n for n in p.numbers if n.startswith(kind)} for p in (one, two))
            if a and b and not a & b:
                return True
        return False

    @staticmethod
    def two_ids(one, two):
        """True when both hold an id of one hiring system (their links name two postings there)."""
        kinds = [{n.partition(":")[0] for n in p.numbers} & SYSTEMS for p in (one, two)]
        return bool(kinds[0] & kinds[1])

    # --- the three checks ---------------------------------------------------------------------------------------------
    def repeat_of(self, post, carried=False, skip=()):
        """The search's check: why the posting is left out, "" when it goes on. Only a proven same (or the same role in
        another place) leaves it out: of a job applied to or declined; of one skipped for fit, until its requirements
        or the person's rules change; else of any other open or skipped job, unless it was skipped for its place.
        carried: a job already in the records, checked only against jobs applied to, declined or skipped for fit.
        Example: "repost of R1"; "the same job as J4, skipped for fit"."""
        for old in self.earlier(post):
            if old.id in skip or not old.row or old.status in ("closed", "excluded") and not old.sent:
                continue
            code = reason_code(old.row)
            if not old.sent and (old.status == "found" and carried or old.status != "declined" and code in NO_BLOCK):
                continue
            answer, _ = self.compare(old, post)
            if answer not in (SAME, PLACE) or self.approved(post, old):
                continue
            if old.sent or old.status == "declined":
                return f"repost of {old.id}" + (", the same role in another place" if answer == PLACE else "")
            if reposts.fit_skip(old.row, self.own_note, self.store.full):
                if not self.fit_again(old, post, answer):
                    return f"the same job as {old.id}, skipped for fit"
            elif not carried:
                return f"the same job as {old.id} (already in the tracker)"
        return ""

    def fit_again(self, old, post, answer):
        """True when an offer skipped for fit gets a new fit check: its stored fit passes the person's rules today,
        the ad asks for something else now, or the skip was about the place and this is another one."""
        prep = self.whole(old).prep
        if answer == PLACE and any(isinstance(g, dict) and g.get("kind") in PLACE_GAPS for g in prep.get("gaps") or []):
            return True
        note = str(old.row.get("note") or old.row.get("outcome") or "")
        if choices.setting_cut(note, self.env, old.row):
            return True
        # pay-band: the band only the form showed is in no stored fit, so a new grade says nothing of it.
        if reason_code(old.row) != "pay-band" and (prep.get("requirements") or prep.get("gaps")):
            if not hasattr(self, "rules"):
                self.rules = (choices.value(self.env, "APPLY_FITS")[0], choices.fit_settings(self.env),
                              *choices.per_day(self.env))
            if choices.regraded(prep, *self.rules, code=reason_code(old.row)).get("action") == "apply":
                return True
        return self.asks_changed(old, post)

    def asks_changed(self, old, new):
        """True when the new ad's requirement lines are under HI alike, or name another technology or figure; False
        when a text is missing."""
        if not self.full(new):
            return False
        before = cascade.requirement_lines(old._text) if self.full(old) else ""
        now = cascade.requirement_lines(new._text)
        if not before:
            asked = word_pairs(sentences("\n".join(self.asks(old))))
            return len(asked) >= PAIRS and len(asked & word_pairs(new.parts)) / len(asked) < HI
        a, b = word_pairs(sentences(before)), word_pairs(sentences(now))
        small = min(len(a), len(b))
        return bool(small) and (len(a & b) / small < HI or facts(plain_words(before)) != facts(plain_words(now)))

    def twin_of(self, post, kept):
        """The posting of this run (kept: ids in order) the post repeats, "" for none: one fit check, not two."""
        for old in self.earlier(post):
            if old.id in kept and self.compare(old, post)[0] in (SAME, PLACE):
                return old.id
        return ""

    def against_sent(self, post):
        """(answer, the job applied to, why): the strongest finding against every job applied to: same, then unsure,
        else (NEW, None, ""). A copy under another employer's name is looked for here only."""
        near = self.earlier(post)
        seen = {p.id for p in near}
        others = [p for p in self.posts.values() if p.sent and p.id not in seen and p.id != post.id]
        best = (NEW, None, "")
        for old in [p for p in near if p.sent] + [p for p in others if not (p.company and post.company)
                                                  or self.full(post) and self.full(p)]:
            if self.approved(post, old):
                continue
            answer, why = self.compare(old, post, stored=False)  # the file's joins: sent_offer
            if answer in (SAME, PLACE):
                return answer, old, why
            if answer == UNSURE and best[0] != UNSURE:
                best = (answer, old, why)
        return best

    def sent_offer(self, post):
        """against_sent, also through the offers file: a job applied to that the file alone makes the same offer (joined
        through another job, or held) is unsure, one question, never a refusal (0.106.0, decided 17 Dec 2026)."""
        found = self.against_sent(post)
        if found[0] != NEW:
            return found
        old = next((p for p in self.posts.values() if p.sent and p.offer == post.offer and p.id != post.id
                    and not self.word_of(p, post) and not self.approved(post, p)), None)
        return (UNSURE, old, ALONE) if old else found

    def in_hand(self, post, ids=None):
        """(answer, job, why) of another job not sent yet that may be the same offer: one whose brief is out (ids None),
        or one of ids; (NEW, None, "") for none."""
        for old in self.earlier(post):
            if old.sent or not (old.brief and is_open(old.status) if ids is None else old.id in ids):
                continue
            answer, why = self.compare(old, post)
            if answer in (SAME, PLACE) or answer == UNSURE and ids is None:
                return answer, old, why
        return NEW, None, ""

    def sent_numbers(self, post):
        """The employer's job numbers already applied to, as a page or link shows them, each with its job, for the
        applier's brief; a number this job has itself, or of an offer applied to again, is left out. Example:
        ["4567890 (R1)"]."""
        own = self.whole(post).numbers
        found = ((n, p.id) for p in self.earlier(post) if p.sent and not self.approved(post, p)
                 for n in self.whole(p).numbers - own)
        return sorted({f"{re.split('[/:]', n)[-1] if n.startswith('page:') else n.partition(':')[2]} ({i})"
                       for n, i in found if not n.startswith("greenhouse-job:")})


# --- the file ---------------------------------------------------------------------------------------------------------
def shaped(env, data):
    """The file's rows; one of another shape is one line, exit 1: read as nothing, a sent job could be missed."""
    jobs = data.get("jobs", {})
    for job_id, row in jobs.items() if isinstance(jobs, dict) else [("", None)]:
        if not isinstance(row, dict) or any(not isinstance(row.get(k, []), list) for k in ("numbers", *WORDS)) \
                or any(not isinstance(row.get(k, ""), str) for k in ("offer", "team", "first", "last", "brief")):
            what = "the row of " + job_id if job_id else "jobs"
            sys.exit(f"{recordlib.shown(env, recordlib.path(env, 'offers'))}: {what}"
                     " has another shape (templates/schemas/offers.schema.json): put it right")
    return jobs


def again_of(env, job_id):
    """The job the person said to apply again after (answer <id> again <earlier id>), "" for none or a file that
    cannot be read: it is asked while a sent application is recorded, which nothing may refuse."""
    try:
        again = shaped(env, recordlib.load(env, "offers", {})[0]).get(job_id, {}).get("again") or []
        return next((i for i in again if i and isinstance(i, str)), "")
    except (OSError, ValueError, SystemExit):
        return ""


def update(env, change):
    """change(jobs) on OFFERS' rows, read and written under its lock: two writers never lose each other's rows."""
    file = recordlib.path(env, "offers")
    with recordlib.locked(env, file):
        data, base = recordlib.load_or_exit(env, "offers", {"version": 1, "jobs": {}})
        data.setdefault("jobs", {})
        change(shaped(env, data))
        recordlib.save(env, "offers", data, base, recordlib.caller())


def note(env, rows):
    """Adds each {job id: {field: value}} to the file: numbers joined, a first day kept, every other field set."""
    def change(jobs):
        for job_id, fields in rows.items():
            row = jobs.setdefault(job_id, {})
            for key, value in fields.items():
                if key == "numbers":
                    value = sorted(set(row.get(key) or []) | set(value))
                if value and not (key == "first" and row.get("first")):
                    row[key] = value
    if rows:
        update(env, change)


def answered(env, job_id, word, old_id):
    """The person's word on a pair, kept on the newer job; the other word on the same pair goes."""
    def change(jobs):
        row, old = jobs.setdefault(job_id, {}), jobs.setdefault(old_id, {})
        for a, b in ((row, old_id), (old, job_id)):
            for key in WORDS:
                left = [i for i in a.get(key) or [] if i != b]
                a.pop(key, None)
                if left:
                    a[key] = left
        row[word] = sorted({*(row.get(word) or []), old_id})
        if word != "another":
            row["offer"] = old.setdefault("offer", old_id)
        elif row.get("offer") and row["offer"] == old.get("offer"):
            row["offer"] = job_id
        if not old:
            jobs.pop(old_id)
    update(env, change)


def ask(env, post, old, why):
    """One question on the Questions page: is this the job applied to before? The job waits on it. Returns the
    question's id, "" when it could not be asked (said in one line). The answer comes back through questions.py
    (answer: above)."""
    def said(script, *args):
        res = subprocess.run(cli.child(os.path.join(HERE, script), *args, "--env", env.file), capture_output=True,
                             text=True, encoding="utf-8", errors="replace")
        lines = (res.stdout or "").strip().splitlines()
        if res.returncode or not lines:
            print(f"not asked: {post.id}: {((res.stderr or '').strip().splitlines() or ['no output'])[-1]}")
            return ""
        return lines[0]
    day = applied_day(old)
    ending = f"is this the job you applied to{' on ' + day if day else ' before'} ({old.id})?"
    label = " · ".join(x for x in (post.company, post.title) if x)
    text = f"{shorten(label, CAPS['question'] - len(ending) - 2)}: {ending}"
    link = lambda p: next(iter(p.links), "no link")  # noqa: E731
    detail = (f"You applied to: {old.title}, {old.place or 'no place'}: {link(old)} . This one: {post.title}, "
              f"{post.place or 'no place'}: {link(post)} . Why it is asked: {why}.")
    first = said("questions.py", "add", "job", text, f"job={post.id}", "--one-job", f"same_as={old.id}",
                 f"options={OPTIONS}", f"detail={detail}")
    qid = first.partition(" -> ")[0].strip()
    held = post.row.get("waits_on") if isinstance(post.row.get("waits_on"), dict) else {}
    if qid and held.get("question") != qid:
        said("track.py", "wait", post.id, "needs-person", "is it a job applied to before? (Questions page)",
             f"question={qid}")
    return qid


def applied_day(post):
    day = str(post.row.get("applied") or "")[:10]
    return day if DAY.fullmatch(day) else ""


def named(post):
    """A job applied to, as the lines name it: "R1 (applied 2026-10-03)"."""
    day = applied_day(post)
    return f"{post.id} (applied {day})" if day else f"{post.id} (applied)"


def settle(env, ids, others=()):
    """After the fit check (track.py sync): each job of ids (in the queue's order) against the jobs applied to, then
    against the other jobs to send (others) and those before it. A missing text that could settle it
    is read once from the ad's own page. Returns ({id: (reason code, earlier id, why)} to end, {id: line} now
    waiting on a question)."""
    book, today = Offers(env), datetime.date.today().isoformat()
    jobs = [i for i in ids if i in book.posts]
    found = {i: book.sent_offer(book.posts[i]) for i in jobs}
    lacking = {p.id for i, (answer, old, _) in found.items() if answer == UNSURE for p in (book.posts[i], old)
               if not book.full(p) and not p.fetched}
    if lacking:
        res = subprocess.run(cli.child(os.path.join(HERE, "fetch_jd.py"), *sorted(lacking), "--posting", "--env",
                                       env.file), capture_output=True, text=True, encoding="utf-8", errors="replace")
        said = (res.stdout or "").splitlines()
        # Read for good: saved, closed, or left to Chrome. A page no answer came from (no network) is tried again.
        lost = {i for i in lacking for ln in said
                if ln.startswith(i + " could not read ") and " - HTTPError " not in ln}
        read = {i for i in lacking for ln in said if ln.startswith(i + " ")
                and (" saved " in ln or " CLOSED" in ln or " chrome |" in ln and i not in lost)}
        for line in said:
            if " saved " in line:
                print(line)
        if lacking - read:
            why = next((ln for ln in reversed(said) if "could not read" in ln or "FAILED" in ln),
                       ((res.stderr or "").strip().splitlines() or ["no output"])[-1])
            print(f"text not read: {', '.join(sorted(lacking - read))}: {why} (tried again at the next check)")
        note(env, {i: {"fetched": today} for i in read})
        book = Offers(env)
        found = {i: book.sent_offer(book.posts[i]) for i in jobs}
    ends, waits, kept, rows = {}, {}, set(others) - set(jobs), {}
    for i in jobs:
        post = book.posts[i]
        answer, old, why = found[i]
        if answer in (SAME, PLACE):
            ends[i] = ("repost", old.id, why)
        elif answer == UNSURE:
            qid = ask(env, post, old, why)
            waits[i] = f"the same job as {named(old)}? {why}" + (f": asked ({qid})" if qid else ": not asked")
        else:
            answer, old, why = book.in_hand(post, kept)
            if answer in (SAME, PLACE):
                ends[i] = ("duplicate", old.id, why)
            else:
                kept.add(i)
        rows[i] = {"numbers": sorted(post.numbers), "offer": old.offer if i in ends else post.offer}
    note(env, rows)
    return ends, waits


def linked(env, job_id):
    """The line for an open job whose new link shows it repeats a job applied to (track.py set apply_url=), else ""."""
    book = Offers(env)
    post = book.posts.get(job_id)
    answer, old, why = book.sent_offer(post) if post and is_open(post.status) else (NEW, None, "")
    return f"{job_id} is the same offer as {named(old)}: {why} -> track.py end {job_id} repost {old.id}" \
        if answer in (SAME, PLACE) else ""


def gate(env, ids, out=True):
    """Right before sending (track.py brief): {id: the line that refuses its brief}, {id: the employer's numbers
    already applied to}. Refused: a job applied to already; one whose offer was; one that may be the same (asked, on
    the Questions page); one that is or may be an offer whose brief is out. out: the others' briefs are out from now
    on (a brief only looked at is not)."""
    book, today = Offers(env), datetime.date.today().isoformat()
    refused, numbers = {}, {}
    for i in dict.fromkeys(ids):
        post = book.posts.get(i)
        if not post:
            continue
        # A PIPELINE entry alone (a call before applying) blocks the offer's other jobs, not the job itself.
        if is_sent(post.status) or post.row.get("applied"):
            refused[i] = f"{named(post)} already: track.py show {i}"
            continue
        answer, old, why = book.sent_offer(post)
        if answer in (SAME, PLACE):
            refused[i] = (f"{i} is the same offer as {named(old)}: {why}"
                          + (", in another place" if answer == PLACE else "")
                          + f" -> the person's yes: offers.py answer {i} again|another {old.id}")
            continue
        if answer == UNSURE:
            qid = ask(env, post, old, why)
            refused[i] = f"{i} may be the same offer as {named(old)}: {why}" + (f": asked ({qid})" if qid else "")
            continue
        answer, old, why = book.in_hand(post)
        if answer != NEW:
            refused[i] = (f"{i} {'may be' if answer == UNSURE else 'is'} the same offer as {old.id}, whose brief is "
                          f"out since {old.brief}: {why} -> first send or end {old.id}; another job: "
                          f"offers.py answer {i} another {old.id}")
            continue
        if out:
            post.brief = today
        numbers[i] = book.sent_numbers(post)
    note(env, {i: {"brief": today} for i in numbers} if out else {})
    return refused, numbers


# --- the commands -----------------------------------------------------------------------------------------------------
def found_day(post):
    """The day a job was first seen, for the order of build: the earlier of its first history row and the day it was
    sent (a row can be written after the sending); a job with none comes first."""
    days = [str(h.get("date") or "")[:10] for h in post.row.get("history") or [] if isinstance(h, dict)]
    when = post.row.get("found") if isinstance(post.row.get("found"), dict) else {}
    days = [d for d in days if DAY.fullmatch(d)] or [str(when.get("date") or post.row.get("date") or "")[:10]]
    return min(days + [d for d in (applied_day(post),) if d])


def build(env, write):
    book = Offers(env)
    order = sorted(book.posts.values(), key=lambda p: (found_day(p), p.id))
    done, rows, counts = set(), {}, collections.Counter()
    for post in order:
        own = (book.held.get(post.id) or {}).get("offer") or ""
        for old in book.earlier(post) if not own else ():
            if old.id not in done:
                continue
            answer, _ = book.compare(old, post)
            counts[answer] += 1
            if answer in (SAME, PLACE):
                own = old.offer
                break
        counts["repeat"] += bool(own and own != post.id)
        post.offer = own or post.id
        done.add(post.id)
        book.whole(post)
        counts["number"] += bool(post.numbers)
        counts["text"] += book.kept(post)
        rows[post.id] = {"offer": post.offer, "numbers": sorted(post.numbers)}
    print(f"{len(rows)} jobs, {len({r['offer'] for r in rows.values()})} offers; {counts['repeat']} jobs repeat an "
          f"earlier one; with a job number: {counts['number']}; with a saved text: {counts['text']}; pairs not sure: "
          f"{counts[UNSURE]}")
    if write:
        note(env, rows)
        print(f"written: {recordlib.shown(env, recordlib.path(env, 'offers'))}")
    else:
        print("nothing written: --apply writes it")


def band(score):
    return "no text" if score is None else "under 60%" if score < LO else "60 to 79%" if score < HI else "80% or more"


def check(env):
    book = Offers(env)
    held = sum(1 for i in book.held if i in book.posts)
    print(f"{len(book.posts)} jobs, {held} in the offers file, "
          f"{sum(1 for i in book.held if i not in book.posts)} of it no longer in the records")
    kept = collections.Counter()
    for post in (p for p in book.posts.values() if p.sent):
        kept["its text" if book.full(post) else "its requirement lines" if
             len(word_pairs(sentences("\n".join(book.asks(post))))) >= PAIRS else "a job number only" if
             book.whole(post).numbers else "nothing"] += 1
    print("applied to, what is kept to compare with: " + (", ".join(f"{k} {n}" for k, n in sorted(kept.items()))
                                                          or "no job"))
    alike, shared = collections.Counter(), collections.Counter()
    for post in book.posts.values():
        first = str(post.row.get("reason_detail") or "").split(" ")[0]
        if reason_code(post.row) in ("repost", "duplicate") and first in book.posts:
            alike[band(book.alike(book.posts[first], post))] += 1
        for old in book.earlier(post):
            if old.id < post.id and book.whole(old).numbers & book.whole(post).numbers:
                shared[band(book.alike(old, post))] += 1
    for what, seen in (("jobs the search recorded as a repeat, against the job they name", alike),
                       ("pairs with one job number", shared)):
        print(f"{what}, how alike the texts are: " + (", ".join(f"{k} {n}" for k, n in sorted(seen.items())) or "none"))
    # 0.106.0: every job the offers file joins to an earlier one falls in one group, by the rule that joins it.
    members = collections.defaultdict(list)
    for post in book.posts.values():
        members[post.offer].append(post)
    routes, refused, asked, with_sent = collections.Counter(), collections.Counter(), collections.Counter(), 0
    for post in book.posts.values():
        group = members[post.offer]
        if post.offer != post.id:
            first = book.posts.get(post.offer)
            routes[book.joined_by(first, post, group) if first else "its offer's first job not in the records"] += 1
            with_sent += any(p.sent for p in group)
        if not post.sent and is_open(post.status):
            answer, old, _ = book.sent_offer(post)
            sent = next((p for p in group if p.sent and p is not post), None)
            if answer in (SAME, PLACE):  # a rule on the pair itself (against_sent): no other job is needed
                refused[book.joined_by(old, post, ())] += 1
            elif answer == UNSURE and sent:  # joined to a job applied to by the file, with no rule on the pair
                asked[book.joined_by(sent, post, group)] += 1
    for what, seen in ((f"jobs the offers file joins to an earlier one: {sum(routes.values())}, in an offer with a job "
                        f"applied to {with_sent}; by the rule that joins each to its offer's first job", routes),
                       (f"open jobs not sent that a brief refuses as one offer with a job applied to: "
                        f"{sum(refused.values())}; by the rule", refused),
                       (f"open jobs not sent that a brief asks about instead, one offer with a job applied to in the "
                        f"offers file: {sum(asked.values())}; by the join", asked)):
        print(f"{what}: " + (", ".join(f"{k} {n}" for k, n in sorted(seen.items())) or "none"))


def show(env, job_id):
    book = Offers(env)
    post = book.posts.get(job_id)
    if not post:
        sys.exit(f"offers.py show: no job {job_id} in the records")
    lines = []
    for old in book.earlier(post):
        answer, why = book.compare(old, post)
        if answer != NEW:
            word = {SAME: "repeats", PLACE: "is the same role in another place as", UNSURE: "may repeat"}[answer]
            lines.append(f"{job_id} {word} {named(old) if old.sent else f'{old.id} ({old.status})'}: {why}")
    print("\n".join(lines) or f"{job_id} repeats no job in the records")


def main():
    args, explicit = sys.argv[1:], None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit(cli.usage(__doc__, __file__))
        explicit = args[i + 1]
        del args[i:i + 2]
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    shape = {"show": len(args) == 2, "answer": len(args) == 4 and args[2] in WORDS,
             "build": args[1:] in ([], ["--apply"]), "check": len(args) == 1}
    if not args or not shape.get(args[0]):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(explicit, __file__)
    if args[0] == "answer":
        known = {str(j.get("id")) for j in jobstore.open(env).jobs("all")}
        missing = [i for i in (args[1], args[3]) if i not in known]
        if missing or args[1] == args[3]:
            sys.exit(f"offers.py answer: no job {missing[0]} in the records" if missing else
                     "offers.py answer: the two jobs are one")
        answered(env, args[1], args[2], args[3])
        said = {"same": "the same job as", "another": "another job than", "again": "applied to again after"}[args[2]]
        print(f"{args[1]}: {said} {args[3]}, kept")
    elif args[0] == "build":
        build(env, "--apply" in args)
    elif args[0] == "check":
        check(env)
    else:
        show(env, args[1])


if __name__ == "__main__":
    main()
