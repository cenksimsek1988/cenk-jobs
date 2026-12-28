"""The search without a model: reads every saved search that is due, leaves out what is certainly wrong, keeps the rest.

collect.py --out <search file>              from the web; LinkedIn only from the pages an agent saved (--linkedin)
    --linkedin <dir>                        those pages: linkedin.py plan, then save
    --pages <dir>                           the pages others read, where the shell has no network (cloud/read_pages.py)
    --searches <id,id> | <source>           only these, due or not
    --list                                  also a line a posting, taken or left out
    --dry                                   the same, and nothing is written

The steps: the due searches, their pages, the postings, the filters (filters.py), the texts. Then one write: the jobs
first, the searches' marks after, so a search counts as read only when its postings are kept. A search with a page that
was not read whole stays due. The search file holds the postings that go on, for screen.py:
{"cascade": true, "companies": [{"name", "jobs": [{"id", "title", "url", "location", "date", ...}]}]}.
"""

import argparse
import collections
import contextlib
import dataclasses
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filters
import jobs
import jsenv
import linkedin
import links
import model
import offers
import places
import posting
import read_text
import runlog
import searches
import sources
import store
import web

REFUSALS = 2  # refused calls in a row: the source is held until the person says otherwise
ANSWER_DAYS = 30  # a waiting job's answers of the model stages are asked again after this
MANY, SHARE = 50, 0.8  # a filter that takes more than this share of so many postings is looked at
DROP_DAYS = 90  # drops.jsonl keeps a posting that became no job this long
# The apply page of these is the employer's own: their posting pages are closed to a script.
APPLY_NOTE = "apply on the employer's own careers page (this site's posting pages are blocked)"


@dataclasses.dataclass
class Reading:
    """What one search answered."""

    row: dict
    postings: list
    lacks: dict  # {kind: [(page, what was not read)]}
    pages: int = 1  # that it asked for

    @property
    def missing(self):
        """None of its addresses exists: a board that is gone, or a feed that has no page for any of the titles."""
        return len(self.lacks.get("gone", [])) == self.pages

    @property
    def whole(self):
        """A title a feed has no page for is no reason to read the others again."""
        return not set(self.lacks) - {"gone"} and not self.missing


def chosen(rec, only):
    if not only:
        rows = searches.due(rec)
    elif only in sources.SOURCES:
        rows = [r for r in searches.rows(rec) if r.get("source") == only and searches.live(r)]
    else:
        rows = [r for which in only.split(",") for r in searches.find(rec, which.strip())]
    rows = [r for r in rows if searches.by_script(r) and r.get("source") in sources.SOURCES]
    return sorted(rows, key=lambda r: (sources.SOURCES.index(r["source"]), r.get("mode") == "remote"))


def oldest(row):
    """The first day a feed's posting counts from: a day before the search was read last, two weeks back at least. A
    board lists what is open, so there every day counts."""
    if row["source"] in sources.BOARDS:
        return ""
    last = searches.start(row).date() - datetime.timedelta(days=1)
    return min(last, datetime.date.today() - datetime.timedelta(days=searches.LOOK_BACK)).isoformat()


def read_searches(rec, rows, reader, chrome):
    """(readings, held sources). A source that refuses twice in a row is left alone; the others go on."""
    out, refused, count = [], collections.Counter(), collections.Counter(row["source"] for row in rows)
    for row in rows:
        source, words, asked = row["source"], searches.terms_of(rec, row), 1
        if source in count:
            print(f"reading {source}: {count.pop(source)} search(es)", file=sys.stderr, flush=True)
        if refused[source] >= REFUSALS:
            continue
        if source == "linkedin":
            answer = chrome.read(row)
            found, lacks = answer.postings, {answer.kind: [(None, answer.lack)]} if answer.lack else {}
        else:
            found, lacks = sources.read(row, words, reader, oldest(row))
            asked = len(sources.pages(row, words))
            found = [p for p in found if not p.date or p.date >= oldest(row)]
        refused[source] = refused[source] + 1 if "refused" in lacks else 0
        named = {"found_by": f"script:{source}:{row.get('board') or 'search'}", "search": str(row["id"])}
        found = [dataclasses.replace(p, **named, term=p.term or first_term(p, words)) for p in found]
        out.append(Reading(row, found, lacks, asked))
    return out, [source for source, times in refused.items() if times >= REFUSALS]


def first_term(p, words):
    return next((w for w in words if places.has_words(p.title, [w])), "")


# --- which postings go on ---


def waiting_jobs(rec):
    """The found jobs of earlier runs that no fit check has seen, as postings: they go through the filters again."""
    out = []
    for job_id, job in rec.jobs.items():
        if job["status"] != "found" or job.get("prep") or str(job.get("reopened") or "") > model.today():
            continue
        p = posting.of_job(job_id, job)
        p.unclear, p.text = job.get("mode_key") == "unknown", read_text.saved(rec.env, job_id)
        out.append(p)
    return out


def in_turn(found):
    """The postings of the sources, the newest first. The boards' come before the feeds': of one offer, the link on the
    employer's own board is kept."""
    found = [p for p in found if p.title and web.web_link(p.url)]
    fresh = sorted(posting.one_each(found), key=lambda p: p.date, reverse=True)
    return sorted(fresh, key=lambda p: sources.SOURCES.index(p.found_by.split(":")[1]))


def sift(rec, found):
    """(postings that go on, [(posting, why it is out)]). What goes on becomes a job at once, so the next posting is
    compared with it too; one out for its employer or its offer becomes an ended job, any other a drop."""
    waiting = waiting_jobs(rec)
    given = filters.Given(rec, searches.words(rec), {p.id for p in waiting})
    kept, left, taken = [], [], set(rec.all)
    for p in waiting + in_turn(found):
        p.id = p.id or posting.new_id(p.url, taken)
        given.offers.take(p)
        out = filters.leave_out(p, given)
        if not p.job and (not out or out.name in filters.ENDED):
            taken.add(p.id)
            record(rec, given, p)
        if not out:
            kept.append(p)
            if p.fit and not p.job.get("stage_answers"):
                p.job["stage_answers"] = {"date": model.today(), "reader_fit": True}
            continue
        left.append((p, out))
        if p.job:
            jobs.end(rec, p.id, out.code, out.repeats, filters.note(out))
        else:
            given.offers.forget(p)
    return kept, left


def record(rec, given, p):
    """A posting becomes a job."""
    found = {"by": p.found_by, "search": p.search, "term": p.term}
    keys = {
        "found": {k: v for k, v in found.items() if v},
        "location": place_of(p),
        "posted": p.date,
        "ends": p.ends or read_text.ends_in(p.text),
        "apply_url": p.apply_url,
        "mode_key": "unknown" if p.unclear else "",
    }
    jobs.add(rec, p.id, p.employer or "employer not named", p.title, p.url, {k: v for k, v in keys.items() if v})
    p.job = rec.jobs[p.id]
    given.seen.update({links.link_key(u): p.id for u in p.links})
    numbers = given.offers.found[p.id].numbers
    if numbers:
        offers.note(rec, p.id, numbers=numbers)


def place_of(p):
    return p.labels[0] if p.labels else ""


# --- what is written ---


def search_file(rec, kept):
    """The postings that go on, by employer, as screen.py, employer.py and employer_lookup.py read them."""
    pays, companies = places.pay_table(rec.env), collections.defaultdict(list)
    fresh = (datetime.date.today() - datetime.timedelta(days=ANSWER_DAYS)).isoformat()
    for p in kept:
        answers = p.job.get("stage_answers") or {}
        own_page = p.apply_url or ("" if "himalayas.app" in p.url else p.url)
        always = {
            "id": p.id,
            "title": p.title,
            "url": p.url,
            "location": place_of(p),
            "date": p.date,
            "found_by": p.found_by,
            "apply_url": own_page,
        }
        when_known = {
            "apply_note": "" if own_page else APPLY_NOTE,
            "found_term": p.term,
            "ends": p.job.get("ends"),
            "place": "unclear" if p.unclear else "",
            "person": p.found_by == filters.PERSON,
            "pay": places.pay_for(pays, place_of(p)),
            "answers": answers if str(answers.get("date") or "") >= fresh else None,
            **read_text.files(rec.env, p.id),
        }
        companies[p.job["employer"]].append(always | {k: v for k, v in when_known.items() if v})
    return {"cascade": True, "companies": [{"name": name, "jobs": rows} for name, rows in companies.items()]}


def mark(rec, readings, held, found_n, cloud):
    """Each search as read, or why it stays due: the lines for the ones that were not read whole."""
    lines, for_chrome = [], []
    for r in readings:
        row = searches.find(rec, str(r.row["id"]))[0]
        if r.missing:
            lines.append(searches.not_found(row))
            continue
        titles = [page.term for page, _ in r.lacks.get("gone", []) if page.term]
        if titles:
            lines.append(f"{searches.named(row)}: no page for {', '.join(titles)}: searches.py set {row['id']} query=")
        if r.whole:
            searches.was_read(row, found_n[str(row["id"])])
        elif "chrome" in r.lacks:
            for_chrome.append(str(row["id"]))
        else:
            lines.append(f"{searches.named(row)}: {not_whole(r)}; it stays due")
            if cloud and set(r.lacks) == {"copy"} and row["source"] in sources.BOARDS:
                row["copy"] = model.today()  # read_pages.py leaves it to the computer for a week
    if for_chrome:
        lines.append(f"LinkedIn searches {', '.join(for_chrome)} wait for the person's Chrome (linkedin.py plan)")
    for source in held:
        searches.holds(rec)[source] = {"cause": f"{REFUSALS} refusals in a row (HTTP 429)", "since": model.today()}
        lines.append(f"HELD {source}: it refuses to answer: tell the person; searches.py release {source} once it does")
    return lines


def not_whole(reading):
    """Example: "2 page(s) not read whole (HTTP 503, 2 times)"."""
    whys = collections.Counter(why for kind, rows in reading.lacks.items() if kind != "gone" for _, why in rows)
    said = "; ".join(f"{why}, {n} times" if n > 1 else why for why, n in whys.items())
    return (f"{whys.total()} page(s) not read whole" if reading.postings else "not read") + f" ({said})"


def keep_drops(env, left):
    """apply/drops.jsonl: the postings that became no job, a line each, for a later look at the rules."""
    file = os.path.join(store.folder(env), "drops.jsonl")
    since, rows = (datetime.date.today() - datetime.timedelta(days=DROP_DAYS)).isoformat(), {}
    if os.path.isfile(file):
        with open(file, encoding="utf-8-sig") as f:
            rows = {row["id"]: row for row in map(json.loads, f) if row["date"] >= since}
    for p, out in left:
        if p.job or out.name == "seen before":
            continue
        row = {
            "date": model.today(),
            "id": p.id,
            "title": p.title,
            "company": p.employer,
            "posted": p.date,
            "place": "; ".join(p.labels[:5]),
            "link": p.url,
            "search": p.search,
            "rule": out.name,
            "why": out.why,
        }
        rows.setdefault(p.id, row)
    store.write_file(file, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()))


def funnel(env, kept, left):
    """How many the filters let through, for the end of the run; one that leaves out nearly all is a problem."""
    n = len(kept) + len(left)
    runlog.count(env, "search", n, len(kept))
    for name, out in collections.Counter(out.name for _, out in left).items():
        if n > MANY and out > SHARE * n and name != "seen before":
            what = f"the filter '{name}' left out {out} of {n} postings"
            runlog.note(env, "search", what, "look at its lines in apply/drops.jsonl", key=f"filter {name}")


def told(p, more):
    """A posting on one line of the screen: its words come from the web."""
    cells = [p.id, p.employer[:40], p.title[:80], "; ".join(p.labels[:2])[:60], p.url[:120], more]
    return " ".join(" | ".join(cells).split())


def report(readings, kept, left, new_n):
    """The end of the run, in counts."""
    read = collections.Counter(r.row["source"] for r in readings if r.whole)
    out = collections.Counter(out.name for _, out in left)
    return [
        "searches read: " + (", ".join(f"{source} {n}" for source, n in read.items()) or "none"),
        f"left out {len(left)}: " + (", ".join(f"{n} {name}" for name, n in out.most_common()) or "none"),
        f"{len(kept)} postings go on, {new_n} of them new",
    ]


def collect(env, a):
    rec = store.read(env)
    reader = sources.Folder(a.pages) if a.pages else sources.Web()
    readings, held = read_searches(rec, chosen(rec, a.searches), reader, linkedin.Chrome(a.linkedin))
    with contextlib.nullcontext(store.read(env)) if a.dry else store.edit(env) as rec:
        before = set(rec.all)
        kept, left = sift(rec, [p for r in readings for p in r.postings])
        found_n = collections.Counter(p.search for p in kept if p.id not in before)
        lines = mark(rec, readings, held, found_n, bool(a.pages))
    if a.list:
        for p in kept:
            print(told(p, "taken"))
        for p, out in left:
            print(told(p, f"out: {out.name}: {out.why}"))
    for p, out in left:
        if p.found_by == filters.PERSON:
            print(told(p, f"your link stays out: {out.why}"))
    print("\n".join([*lines, *report(readings, kept, left, sum(found_n.values()))]))
    if a.dry:
        print("nothing written")
        return
    for p in kept + [p for p, _ in left if p.job]:
        read_text.save(env, p.id, p.employer, p.title, p.url, p.text)
    keep_drops(env, left)
    funnel(env, kept, left)
    if held:
        runlog.note(env, "search", f"held: {', '.join(held)}", "searches.py release <source> once it answers again")
    store.write_file(a.out, store.to_text(search_file(rec, kept)))
    if not a.pages:
        read_text.missing(env, a.out)
    print(f"-> {a.out}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    parser.add_argument("--out", default="")
    parser.add_argument("--linkedin", default="")
    parser.add_argument("--pages", default="")
    parser.add_argument("--searches", default="")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dry", action="store_true")
    a = parser.parse_args(argv)
    if not a.out and not a.dry:
        parser.error("--out <search file>, or --dry")
    if a.pages and not os.path.isdir(a.pages):
        parser.error(f"{a.pages} is no folder")
    collect(jsenv.load(a.env, __file__), a)


if __name__ == "__main__":
    main(sys.argv[1:])
