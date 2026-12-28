"""Which postings are one job offer, so that no offer is applied to twice.

offers.py show <job id>                                   what a job repeats, and why
offers.py answer <job id> same|another <earlier job id>   the person's word on a pair; it beats every rule
offers.py answer <job id> again <earlier job id>          the same offer, and the person applies to it again

Two postings are one offer when they carry the same job number, or when one employer gives them the same title within
180 days and their places are not two different cities. Example: "Tech Lead (m/f/d)" at "Globex GmbH" repeats "Tech
Lead" at "Globex", sent a month ago; "Tech Lead" in Milan does not repeat the one in Rome.

apply/offers.json keeps per job what its record does not: the employer's numbers, the person's words (same, another,
again), and the day its brief went out to be sent.
"""

import argparse
import collections
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import employers  # noqa: E402
import jsenv  # noqa: E402
import model  # noqa: E402
import names  # noqa: E402
import places  # noqa: E402
import posting  # noqa: E402
import store  # noqa: E402

PERSON = "person"  # found_by of a link the person sent
WORDS = ("same", "another", "again")
TITLE_DAYS = 180  # a title posted again later than this may be a new opening
# An ended job that says nothing of its offer: the same role elsewhere, or posted again, goes on.
NO_BLOCK = ("location", "duplicate", "repost", "employer-limit")


def book(rec):
    """{job id: what the offers file keeps of it}."""
    return rec["offers"].setdefault("jobs", {})


def note(rec, job_id, **values):
    """Adds to a job's row; numbers join the ones there."""
    row = book(rec).setdefault(job_id, {})
    if values.get("numbers"):
        values["numbers"] = sorted({*(row.get("numbers") or []), *values["numbers"]})
    row.update({k: v for k, v in values.items() if v})


def answered(rec, job_id, word, old_id):
    """The person's word on a pair, kept on the newer job; an earlier word on the pair goes."""
    for one, two in ((job_id, old_id), (old_id, job_id)):
        row = book(rec).setdefault(one, {})
        for key in WORDS:
            left = [i for i in row.pop(key, []) if i != two]
            if left:
                row[key] = left
    row, job = book(rec)[job_id], rec.jobs.get(job_id, {})
    row[word] = sorted({*row.get(word, []), old_id})
    if word == "again":
        job["repeat_of"] = old_id
    elif job.get("repeat_of") == old_id:
        del job["repeat_of"]


def city(labels):
    """The words of the one city an office job is in; empty for a remote job, several places or none. "Rome, Italy" is
    {"rome"}, and so is "Italy, Rome"."""
    if len(labels) != 1 or places.is_remote(labels[0]):
        return set()
    parts = [set(places.NO_PLACE.sub(" ", part).split()) for part in places.english(labels[0]).split(",")]
    return next((p for p in parts if p and " ".join(sorted(p)) not in COUNTRIES), set())


COUNTRIES = {" ".join(sorted(name.split())) for name in places.COUNTRY_NAMES}


class Offers:
    """The jobs of the records and the postings this run took, by employer and by number."""

    def __init__(self, rec):
        self.rec, self.said, self.employers = rec, book(rec), employers.of(rec)
        self.found, self.by_key = {}, collections.defaultdict(dict)  # {job id: (its posting, its titles, its numbers)}
        for job_id, job in rec.all.items():
            self.take(posting.of_job(job_id, job))

    def take(self, p):
        job, prep = p.job or {}, (p.job or {}).get("prep") or {}
        titles = [t for t in (p.title, job.get("title_posted")) if t]
        links = [*p.links, prep.get("apply_url"), *(job.get("other_urls") or [])]
        numbers = {n for n in map(posting.number, links) if n} | {
            *p.numbers,
            *(self.said.get(p.id, {}).get("numbers") or []),
        }
        self.found[p.id] = (p, titles, numbers)
        for key in [("number", n) for n in numbers] + self.keys(p.employer):
            self.by_key[key][p.id] = None
        return p

    def forget(self, p):
        for key in [("number", n) for n in self.found.pop(p.id)[2]] + self.keys(p.employer):
            self.by_key[key].pop(p.id, None)

    def keys(self, employer):
        """What an employer is filed under: its names, and its entry in the records whatever name it goes by."""
        entry, how, _ = self.employers.match(employer)
        return [*names.filed(employer), *([("entry", entry)] if how in ("exact", "group") else [])]

    def near(self, p):
        """The other jobs with one of its numbers, or at its employer: what it can repeat, the newest records last."""
        keys = [("number", n) for n in self.found[p.id][2]] + self.keys(p.employer) + list(names.sought(p.employer))
        ids = {i: None for key in keys for i in self.by_key.get(key, ()) if i != p.id}
        return [self.found[i][0] for i in ids]

    def why(self, new, old):
        """Why two jobs are one offer, "" when they are not."""
        words = {
            w for a, b in ((new, old), (old, new)) for w in WORDS if b.id in (self.said.get(a.id, {}).get(w) or [])
        }
        if "another" in words:
            return ""
        if "same" in words or "again" in words:
            return "the person's word"
        employer = any(
            old.id in self.by_key.get(k, ()) for k in (*self.keys(new.employer), *names.sought(new.employer))
        )
        numbers = self.found[new.id][2] & self.found[old.id][2]
        if any(employer or not n.startswith("req:") for n in numbers):
            return "the same job number"
        since = (datetime.date.today() - datetime.timedelta(days=TITLE_DAYS)).isoformat()
        if not employer or old.job and (old.job.get("applied") or model.found_day(old.job) or since) < since:
            return ""
        labels, cities = new.labels + old.labels, (city(new.labels), city(old.labels))
        if all(cities) and not cities[0] & cities[1]:
            return ""
        mine, theirs = ({posting.title_key(t, *labels) for t in self.found[i][1]} for i in (new.id, old.id))
        return "the same employer and title" if mine & theirs else ""

    def again(self, new, old):
        """The person said to apply to this offer once more, with this job alone."""
        return old.id in (self.said.get(new.id, {}).get("again") or []) or (new.job or {}).get("repeat_of") == old.id

    def repeat(self, p, among):
        """(the earlier job, why) that a posting repeats, the first `among` accepts; (None, "") for none."""
        for old in self.near(p):
            if among(old) and not self.again(p, old):
                why = self.why(p, old)
                if why:
                    return old, why
        return None, ""


def sent(p):
    return bool(p.job) and model.is_sent(p.job)


def blocks(p):
    """Whether a job keeps its offer from being taken again: one sent, declined, skipped for its fit, or in hand."""
    if not p.job or sent(p) or model.is_open(p.job):
        return True
    return p.job["status"] not in ("closed", "excluded") and p.job.get("reason") not in NO_BLOCK


def named(p):
    return f"{p.id} (applied {p.job['applied']})" if sent(p) else p.id


def settle(rec, ids, others):
    """After the fit check, which reads the employers' own pages: {id: (reason code, earlier id, why)} of the jobs that
    repeat one that was sent, or another one to send (others, and the earlier ones of ids). A link the person sent is
    left to the gate, which names their choice."""
    held, ends, kept = Offers(rec), {}, set(others) - set(ids)
    for job_id in ids:
        p, code = held.found[job_id][0], "repost"
        if p.found_by == PERSON:
            continue
        old, why = held.repeat(p, sent)
        if not old:
            old, why = held.repeat(p, lambda o: o.id in kept)
            code = "duplicate"
        if old:
            ends[job_id] = (code, old.id, why)
        else:
            kept.add(job_id)
    return ends


def gate(rec, ids, out):
    """Right before sending: ({id: why it gets no brief}, {id: the employer's job numbers sent before}). Refused: a
    job sent already, a repeat of one, or of one whose brief is out. out: these briefs go out now, and are noted."""
    held, refused, numbers = Offers(rec), {}, {}
    for job_id in ids:
        p = held.found[job_id][0]
        if sent(p):
            refused[job_id] = f"{named(p)} already: track.py show {job_id}"
            continue
        old, why = held.repeat(p, sent)
        if old:
            refused[job_id] = f"{job_id} is the same offer as {named(old)}: {why} -> the person's yes: " \
                f"offers.py answer {job_id} again|another {old.id}"  # fmt: skip
            continue
        old, why = held.repeat(p, lambda o: model.is_open(o.job) and book(rec).get(o.id, {}).get("brief"))
        if old:
            refused[job_id] = f"{job_id} is the same offer as {old.id}, whose brief is out: {why} -> send or end " \
                f"{old.id} first; another job: offers.py answer {job_id} another {old.id}"  # fmt: skip
            continue
        numbers[job_id] = sent_numbers(held, p)
        if out:
            note(rec, job_id, brief=model.today(), numbers=held.found[job_id][2])
    return refused, numbers


def sent_numbers(held, p):
    """The employer's numbers already applied to, each with its job: a form whose page shows one is stopped.
    Example: ["4567890 (R1)"]."""
    mine = held.found[p.id][2]
    before = [o for o in held.near(p) if sent(o) and not held.again(p, o)]
    seen = {(n, o.id) for o in before for n in held.found[o.id][2] - mine if not n.startswith("greenhouse-job:")}
    return sorted(f"{re.split('[/:]', n)[-1]} ({job_id})" for n, job_id in seen)


def repeats(rec):
    """[(the first job's id, the later one's)] of the applications that are one offer, in the order they were sent."""
    held, seen, out = Offers(rec), {}, []
    jobs = sorted((p for p, _, _ in held.found.values() if sent(p)), key=lambda p: (p.job["applied"], p.id))
    for p in jobs:
        first = next((o.id for o in held.near(p) if o.id in seen and held.why(p, o)), "")
        out += [(seen[first], p.id)] if first else []
        seen[p.id] = seen.get(first, p.id)
    return out


# --- the commands ---


def show(rec, job_id):
    held = Offers(rec)
    if job_id not in held.found:
        sys.exit(f"no job {job_id} in the records")
    p = held.found[job_id][0]
    found = [(old, held.why(p, old)) for old in held.near(p)]
    lines = [
        f"{job_id} is one offer with {named(o)} ({o.job['status']}) {o.title[:60]}: {why}" for o, why in found if why
    ]
    return lines or [f"{job_id} repeats nothing"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    commands.add_parser("show").add_argument("job")
    p = commands.add_parser("answer")
    p.add_argument("job")
    p.add_argument("word", choices=WORDS)
    p.add_argument("earlier")
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command == "show":
        print("\n".join(show(store.read(env), a.job)))
        return
    with store.edit(env) as rec:
        for job_id in (a.job, a.earlier):
            if not rec.job(job_id):
                sys.exit(f"no job {job_id} in the records: nothing written")
        answered(rec, a.job, a.word, a.earlier)
    print(f"{a.job}: {'another offer than' if a.word == 'another' else 'the same offer as'} {a.earlier}"
          + (", applied to again" if a.word == "again" else ""))  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1:])
