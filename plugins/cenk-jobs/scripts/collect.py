"""The search without a model: reads every saved search that is due, leaves out what is certainly wrong, keeps the rest.

collect.py --out <search file>              from the web; LinkedIn only from the pages an agent saved (--linkedin)
    --linkedin <dir>                        those pages: linkedin.py plan, then save
    --pages <dir>                           the pages others read, where the shell has no network (cloud/read_pages.py)
    --searches <id,id> | <source>           only these, due or not
    --list                                  also a line a posting, taken or left out
    --dry                                   the same, and nothing is written

The steps: the due searches, their pages, the postings, the filters (filters.py), the texts. Then one write: the jobs
first, the searches' marks after, so a search counts as read only when its postings are kept. A search with a page that
was not read whole stays due. The search file holds the postings that go on, for workflow_args.py:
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
import cascade  # noqa: E402
import filters  # noqa: E402
import jobs  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import linkedin  # noqa: E402
import links  # noqa: E402
import model  # noqa: E402
import offers  # noqa: E402
import places  # noqa: E402
import posting  # noqa: E402
import read_text  # noqa: E402
import runlog  # noqa: E402
import searches  # noqa: E402
import sources  # noqa: E402
import store  # noqa: E402
import vectors  # noqa: E402
import web  # noqa: E402

REFUSALS = 2  # refused calls in a row: the source is held until the person says otherwise
ANSWER_DAYS = 30  # a waiting job's answers of the model stages are asked again after this
DROP_DAYS = 90  # drops.jsonl keeps a posting that became no job this long
# The apply page of these is the employer's own: their posting pages are closed to a script.
APPLY_NOTE = "apply on the employer's own careers page (this site's posting pages are blocked)"


@dataclasses.dataclass
class Reading:
    """What one search answered."""

    row: dict
    postings: list
    lacks: dict  # {kind: [(page, what was not read)]}

    @property
    def whole(self):
        return not set(self.lacks) - {"gone"} and not self.missing

    @property
    def missing(self):
        """Its one address does not exist: a board, or every title of a feed."""
        gone = len(self.lacks.get("gone", []))
        return bool(gone) and not self.postings and len(self.lacks) == 1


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
        source, words = row["source"], sources.words_of(row.get("query") or rec.env.get("ROLE_TERMS"))
        if source in count:
            print(f"reading {source}: {count.pop(source)} search(es)", file=sys.stderr, flush=True)
        if refused[source] >= REFUSALS:
            continue
        if source == "linkedin":
            answer = chrome.read(row)
            found, lacks = answer.postings, {answer.kind: [(None, answer.lack)]} if answer.lack else {}
        else:
            found, lacks = sources.read(row, words, reader, oldest(row))
            found = [p for p in found if not p.date or p.date >= oldest(row)]
        refused[source] = refused[source] + 1 if "refused" in lacks else 0
        named = {"found_by": f"script:{source}:{row.get('board') or 'search'}", "search": str(row["id"])}
        found = [dataclasses.replace(p, **named, term=p.term or first_term(p, words)) for p in found]
        out.append(Reading(row, found, lacks))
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


def sift(rec, found, judge):
    """(postings that go on, [(posting, why it is out)]). What goes on becomes a job at once, so the next posting is
    compared with it too; one out for its employer or its offer becomes an ended job, any other a drop."""
    waiting = waiting_jobs(rec)
    given = filters.Given(rec, searches.words(rec), {p.id for p in waiting}, judge)
    kept, left, taken = [], [], set(rec.all)
    found = [p for p in found if p.title and web.web_link(p.url)]
    fresh = sorted(posting.one_each(found), key=lambda p: p.date, reverse=True)
    fresh.sort(key=lambda p: sources.SOURCES.index(p.found_by.split(":")[1]))  # of one offer, the board's link is kept
    for p in waiting + fresh:
        p.id = p.id or posting.new_id(p.url, taken)
        given.offers.take(p)
        out = filters.leave_out(p, given)
        (left.append((p, out)) if out else kept.append(p))
        if not out or out.name in filters.ENDED:
            taken.add(p.id)
            record(rec, given, p, out)
        elif p.job:
            jobs.end(rec, p.id, out.code, out.detail, filters.note(out))
        else:
            given.offers.forget(p)
    return kept, left


def record(rec, given, p, out):
    if not p.job:
        keys = {
            "found": {k: v for k, v in (("by", p.found_by), ("search", p.search), ("term", p.term)) if v},
            "location": (p.labels or [""])[0], "posted": p.date, "ends": p.ends or read_text.ends_in(p.text),
            "apply_url": p.apply_url, "mode_key": "unknown" if p.unclear else "",
        }  # fmt: skip
        jobs.add(rec, p.id, p.employer or "employer not named", p.title, p.url, {k: v for k, v in keys.items() if v})
        p.job = rec.jobs[p.id]
        given.seen.update({links.link_key(u): p.id for u in p.links})
        numbers = given.offers.found[p.id][2]
        if numbers:
            offers.note(rec, p.id, numbers=numbers)
    if out:
        jobs.end(rec, p.id, out.code, out.detail, filters.note(out))
    elif p.fit:
        p.job["stage_answers"] = p.job.get("stage_answers") or {"date": model.today(), "reader_fit": True}


# --- what is written ---


def search_file(rec, kept):
    """The postings that go on, by employer, as workflow_args.py, employer.py and employer_lookup.py read them."""
    pays, companies = places.pay_table(rec.env), collections.defaultdict(list)
    fresh = (datetime.date.today() - datetime.timedelta(days=ANSWER_DAYS)).isoformat()
    for p in kept:
        location, answers = (p.labels or [""])[0], p.job.get("stage_answers") or {}
        own = p.apply_url or ("" if "himalayas.app" in p.url else p.url)
        row = {
            "id": p.id, "title": p.title, "url": p.url, "location": location, "date": p.date, "found_by": p.found_by,
            "apply_url": own, **({} if own else {"apply_note": APPLY_NOTE}), **read_text.files(rec.env, p.id),
        }  # fmt: skip
        more = {
            "found_term": p.term, "ends": p.job.get("ends"), "place": "unclear" if p.unclear else "",
            "person": p.found_by == filters.PERSON, "pay": places.pay_for(pays, location),
            "answers": answers if str(answers.get("date") or "") >= fresh else None,
        }  # fmt: skip
        companies[p.job["employer"]].append(row | {k: v for k, v in more.items() if v})
    return {"cascade": True, "companies": [{"name": name, "jobs": rows} for name, rows in companies.items()]}


def mark(rec, readings, held, found_n, cloud):
    """Each search as read, or why it stays due: one line for each that was not read whole."""
    lines, unread = [], []
    for r in readings:
        row = searches.find(rec, str(r.row["id"]))[0]
        lacks = [(kind, page, why) for kind, rows in r.lacks.items() for page, why in rows]
        titles = [page.term for kind, page, _ in lacks if kind == "gone" and page.term]
        lacks = [x for x in lacks if x[0] != "gone"]
        if titles and not r.missing:
            lines.append(f"{searches.named(row)}: no page for {', '.join(titles)}: searches.py set {row['id']} query=")
        if r.missing:
            lines.append(searches.not_found(row))
        elif r.whole:
            searches.was_read(row, found_n[str(row["id"])])
        elif "chrome" in r.lacks:
            unread.append(str(row["id"]))
        else:
            whys = collections.Counter(why for _, _, why in lacks).items()
            some = f"{len(lacks)} page(s) not read whole" if r.postings else "not read"
            whys = "; ".join(f"{why}, {n} times" if n > 1 else why for why, n in whys)
            lines.append(f"{searches.named(row)}: {some} ({whys}); it stays due")
            if cloud and set(r.lacks) == {"copy"} and row["source"] in sources.BOARDS:
                row["copy"] = model.today()  # read_pages.py leaves it to the computer for a week
    if unread:
        lines.append(f"LinkedIn searches {', '.join(unread)} wait for the person's Chrome (linkedin.py plan)")
    for source in held:
        searches.holds(rec)[source] = {"cause": f"{REFUSALS} refusals in a row (HTTP 429)", "since": model.today()}
        lines.append(f"HELD {source}: it refuses to answer: tell the person; searches.py release {source} once it does")
    return lines


def keep_drops(env, left):
    """apply/drops.jsonl: the postings that became no job, a line each, for a later look at the rules."""
    file = os.path.join(store.folder(env), "drops.jsonl")
    since, rows = (datetime.date.today() - datetime.timedelta(days=DROP_DAYS)).isoformat(), {}
    if os.path.isfile(file):
        with open(file, encoding="utf-8-sig") as f:
            rows = {row["id"]: row for row in map(json.loads, f) if row["date"] >= since}
    for p, out in left:
        if not p.job and out.name != "seen before":
            row = {"date": model.today(), "id": p.id, "title": p.title, "company": p.employer, "posted": p.date}
            row |= {
                "place": "; ".join(p.labels[:5]),
                "link": p.url,
                "search": p.search,
                "rule": out.name,
                "why": out.why,
            }
            rows.setdefault(p.id, row)
    store.write_file(file, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()))


def funnel(env, kept, left):
    """The line of the run report: how many each stage let through (a: known, employer, offer; b: place; c: title)."""
    n, rows = len(kept) + len(left), {}
    for stage in ("a", "b", "c"):
        counts, samples = cascade.tally([(out.name, p.id, p.title) for p, out in left if out.stage == stage])
        rows[stage] = cascade.stage_row(stage, n, counts, samples)
        cascade.log_stage(env, stage, n, counts, samples)
        n = rows[stage]["out"]
    return cascade.line(rows)


def told(p, more):
    """A posting on one line of the screen: its words come from the web."""
    return " ".join(
        " | ".join([p.id, p.employer[:40], p.title[:80], "; ".join(p.labels[:2])[:60], p.url[:120], more]).split()
    )


def collect(env, a):
    rec = store.read(env)
    rows = chosen(rec, a.searches)
    chrome = linkedin.Chrome(a.linkedin)
    readings, held = read_searches(rec, rows, sources.Folder(a.pages) if a.pages else sources.Web(), chrome)
    judge = vectors.judge(env, jobstore.Store(env, rec))
    with contextlib.nullcontext(store.read(env)) if a.dry else store.edit(env) as rec:
        before = set(rec.all)
        kept, left = sift(rec, [p for r in readings for p in r.postings], judge)
        found_n = collections.Counter(p.search for p in kept if p.id not in before)
        lines = mark(rec, readings, held, found_n, bool(a.pages))
    if judge:
        judge.close(write=not a.dry)
    if not a.dry:
        for p in kept + [p for p, _ in left if p.job]:
            read_text.save(env, p.id, p.employer, p.title, p.url, p.text)
        keep_drops(env, left)
        store.write_file(a.out, store.to_text(search_file(rec, kept)))
        lines.append(funnel(env, kept, left))
    if a.list:
        for p, said in [(p, "taken") for p in kept] + [(p, f"out: {out.name}: {out.why}") for p, out in left]:
            print(told(p, said))
    for p, out in left:
        if p.found_by == filters.PERSON:
            print(told(p, f"your link stays out: {out.why}"))
    read_n = collections.Counter(r.row["source"] for r in readings if r.whole)
    names = collections.Counter(out.name for _, out in left)
    lines.append("searches read: " + (", ".join(f"{source} {n}" for source, n in read_n.items()) or "none"))
    lines.append(f"left out {len(left)}: " + (", ".join(f"{n} {name}" for name, n in names.most_common()) or "none"))
    where = "nothing written" if a.dry else f"-> {a.out}"
    lines.append(f"{len(kept)} postings go on, {sum(found_n.values())} of them new {where}")
    print("\n".join(line for line in lines if line))
    if held:
        runlog.note(env, "search", f"held: {', '.join(held)}", "searches.py release <source> once it answers again")
    if not a.pages and not a.dry:
        read_text.missing(env, a.out)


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
