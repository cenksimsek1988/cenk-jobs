"""Judge the title rules on the fit results, and the fit check on what came of the applications (0.105.0),
read-only: what searches.py refine proposes and why, and what a changed rules file would do. It writes nothing and
calls no model.

python -I evaluate.py words
    each title word with a test: its jobs judged, good fits (high, normal) and p, one-sided Fisher exact against the
    rest; each learned title rule by its numbers as learned. The ones passing Benjamini-Hochberg at 5% are "clearly
    worse": refine proposes those with no good fit, and proposes taking out a learned one that no longer passes.
    Shows the totals, the number of tests and at least the 10 lowest p. Example:
        judged 400, good 80 (20.0%); tests 43 (Benjamini-Hochberg at 5%)
        sales: 23 judged, 0 good, p 0.005, clearly worse
        learned "intern": 6 judged, 0 good, untested (too few to be clearly worse)
python -I evaluate.py rules <file>
    the judged jobs whose titles today's title rules keep and the file's drop, and the reverse: how many, the good
    fits among them, and up to 20 titles a side. Example: dropped by the file 12 (good 0): Sales Engineer; ...
A word has a test when its lowest reachable p (no good fit among its jobs) is 5% or less (Tarone): a rarer word
cannot be clearly worse and does not widen the correction. Example: 80 good of 400 judged, 14 jobs reach 5%.
A fit is judged as refine judges it: a grade, or a fit skip with no gap kind or a title kind (domain, scope, stack,
seniority, missing_must_have); a skip for the place, pay or other is left out.
python -I evaluate.py grades [--month]
    the fit check against what came of the applications: per fit result (high, normal, long-shot, weak, skip, no
    grade) its jobs, those with a kept ad text, sent, then hiring.py's labels (0.110.0: live and archived jobs, the
    steps in the records and the step folders): accepted (a hiring step, a later rejection or withdrawal aside), by
    a person (a call, interview, task or offer), rejected, withdrawn (the person's no before any step), closed, no
    answer, waiting, and the rate accepted of answered (accepted or rejected); where the accepted jobs' steps came
    from; the jobs with no fit result and a hiring step (ungraded --steps-first grades them first); then the trend
    over the four grades on the answered jobs (Cochran-Armitage, one-sided: a better grade, more accepted). --month
    adds a row per month and plugin version a grade was made in (its prep's "graded", 0.106.0);
    an older grade has none: "before 0.106.0". A job's own date is its posting's, never when it was graded.
    A kept ad text: fetch_jd.kept_text (300 characters or more, in the postings or the application folder). Example:
        high | 40 | 31 | 20 | 4 | 2 | 6 | 1 | 1 | 6 | 2 | 40%
        hiring steps: accepted 4: archived 1, steps only in step folders 1 (2 folders), withdrawn after a step 0
        no grade with a hiring step: 1 (evaluate.py ungraded <n> --steps-first picks them first)
        trend over the grades: z 2.10, p 0.018 (answered 30)
python -I evaluate.py sample [<n>] [--seed <n>]
    the repeat test's jobs: <n> (10 when not given) of each grade with a kept ad text, picked at random, an
    id a line in a shuffled order, no grade shown; a grade with fewer gives all it has. --seed picks the same
    again. Example: sample 37: high 10 of 52, normal 10 of 88, long-shot 7 of 7, weak 10 of 19
python -I evaluate.py ungraded [<n> [--steps-first]] [--seed <n>]
    the jobs no fit check judged: how many, how many with a kept text, how many today's title rules drop, by rule;
    with <n>, n of those with a kept text for a fit check, an id a line in a shuffled order, no rule shown, never one
    a fit check stops on before it reads the ad (0.107.0: an excluded employer, a place outside the person's or
    unclear, a title naming only another language, a language the text asks or is mostly written in, 0.108.0, that
    the records lack), counted by stop; --steps-first (0.110.0) takes the ones with a hiring step (hiring.py) first,
    and names how many had one, how many a stop left out and how many have no kept text;
    a title rule's drop stays in: the sample judges the title rules. Then what the fit checks in regrades.jsonl gave
    them: graded, good, and good among those today's title rules drop.
    Example: ungraded 900, with a kept text 120, dropped by today's title rules 300 (no 280, team lead 20); left out,
    as a fit check stops on them before the ad: 70 (place 60, language 10); sample 5 of 50; graded since 5, good 1
    (20%); dropped by today's title rules 2, good 0
python -I evaluate.py alpha [<file>]
    the repeat test's agreement, from regrades.jsonl beside the tracker or <file>: per method and model, the jobs
    graded twice or more and Krippendorff's alpha, ordinal (high > normal > long-shot > weak > skip): 0.800 or
    more reliable, 0.667 to 0.800 tentative, below 0.667 the fit check is fixed first. A line, written by the
    repeat test on the person's yes: {"id": "J1", "grade": "high", "method": "fit check", "model": "sonnet",
    "date": "2026-12-17", "run": 1}. Example: fit check, sonnet: 40 jobs, 120 gradings, alpha 0.815, reliable
Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import contextlib
import datetime
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import fetch_jd  # noqa: E402
import hiring  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import searchterms as stt  # noqa: E402

SHOWN = 10  # the lowest p shown, besides every clearly worse one
COLUMNS = ("jobs", "with text", "sent", "accepted", "by a person", "rejected", "withdrawn", "closed", "no answer",
           "waiting")
SCORES = {"high": 3, "normal": 2, "long-shot": 1, "weak": 0}  # the trend's: a better grade, a higher score
RANKS = {"skip": 0, "weak": 1, "long-shot": 2, "normal": 3, "high": 4}  # alpha's order: a skip is the lowest
REGRADES = "regrades.jsonl"  # beside the tracker; written by the repeat test only on the person's yes
STOPS = ("employer", "place", "place unclear", "other language", "language")  # early_stops' order


def words(env, today):
    try:
        raw = stt.read_rules(env)[0]
    except stt.Fault as problem:
        sys.exit(str(problem))
    st = jobstore.open(env)
    seen, total, written, _ = stt.fit_words(st.jobs("all"), lambda j: st.held_prep(j, True) or {}, today)
    ps, ok = stt.judge(raw, seen, total)
    held = {jsenv.plain(e["word"]): e for e in stt.learned(raw) if not e.get("removed") and stt.has_pattern(raw, e)}
    share = f" ({100 * total[1] / total[0]:.1f}%)" if total[0] else ""
    print(f"judged {total[0]}, good {total[1]}{share}; tests {len(ps)} (Benjamini-Hochberg at {stt.BH_Q:.0%})")
    for key, p in sorted(ps.items(), key=lambda kv: (kv[1], str(kv[0])))[:max(SHOWN, len(ok))]:
        if isinstance(key, tuple):
            name, (n, g) = f'learned "{key[1]}"', stt.learned_numbers(held[key[1]])
        else:
            name, (n, g) = written[key].most_common(1)[0][0], seen[key]
        print(f"{name}: {n} judged, {g} good, p {p:.2g}" + (", clearly worse" if key in ok else ""))
    for key, e in held.items():
        if ("learned", key) not in ps:
            n, g = stt.learned_numbers(e)
            print(f'learned "{key}": {n} judged, {g} good, untested (too few to be clearly worse)')


def rules(env, path, today):
    import collect_postings as cp
    try:
        with open(path, encoding="utf-8-sig") as fh:
            raw = json.load(fh)
        theirs = {k: stt.TitleRule(raw[k]) for k in cp.RULE_KEYS if raw.get(k) and stt.rule_text(raw[k])}
    except (OSError, ValueError, TypeError, AttributeError, re.error) as problem:
        sys.exit(f"{path}: not readable as title rules (a JSON object of regular expressions): {problem}")
    ours = cp.title_rules(env)
    st = jobstore.open(env)
    moved = {"dropped by the file": [], "kept by the file": []}
    for job, prep, fit in stt.judged_jobs(st.jobs("all"), lambda j: st.held_prep(j, True) or {}, today):
        title = str(job.get("title") or prep.get("title") or "")
        now, then = bool(cp.person_title_out(title, ours)), bool(cp.person_title_out(title, theirs))
        if now != then:
            moved["dropped by the file" if then else "kept by the file"].append((title, fit))
    for side, got in moved.items():
        print(f"{side} {len(got)} (good {sum(f for _, f in got)})"
              + (": " + "; ".join(t for t, _ in got[:20]) if got else ""))


def outcomes(env, st, today, sent=None, scanned=None):
    """Per (fit result, the month and plugin version it was graded in): the COLUMNS counts; and the rows of another
    shape, counted only. What came of a sent job is hiring.py's (0.110.0): live and archived jobs, the steps of its
    PIPELINE entry and its step folders; a stage the records do not know counts with the rows of another shape.
    sent: a list that takes (job, fit result, hiring.Came) of each sent job; scanned: hiring.folder_steps's."""
    pipeline, counts, odd = st.pipeline("all"), collections.defaultdict(collections.Counter), 0
    scanned = {} if scanned is None else scanned
    for job in st.jobs("all"):
        try:
            prep = st.held_prep(job, True) or {}
            got = stt.outcome(job, prep) or "no grade"
            stamp = prep.get("graded") if isinstance(prep.get("graded"), dict) else {}
            when = " ".join(x for x in (str(stamp.get("date") or "")[:7], str(stamp.get("version") or "")) if x)
            row = counts[(got, when or "before 0.106.0")]
            row["jobs"] += 1
            row["with text"] += bool(job.get("id") and fetch_jd.kept_text(env, str(job["id"]), job, st.layout, scanned))
            came = hiring.of(env, st.layout, job, pipeline, today, scanned)
            if came is None:
                continue
            row["sent"] += 1
            if came.label == "other":
                odd += 1
            else:
                row[came.label] += 1
            row["by a person"] += came.by_person
            if sent is not None:
                sent.append((job, got, came))
        except (AttributeError, TypeError, ValueError):  # a row of another shape: counted, never shown
            odd += 1
    return counts, odd


def trend(rows):
    """Cochran-Armitage over (score, answered, accepted): (z, one-sided p) that a better grade is accepted more often;
    None with no answered job, or every answered job alike. Two groups give z squared = Pearson's chi-square. Example:
    [(3, 3, 2), (2, 1, 0), (0, 4, 1)] -> z 0.97, p 0.17."""
    n_all, x_all = sum(n for _, n, _ in rows), sum(x for _, _, x in rows)
    if not n_all or x_all in (0, n_all):
        return None
    p = x_all / n_all
    spread = sum(n * s * s for s, n, _ in rows) - sum(n * s for s, n, _ in rows) ** 2 / n_all
    if spread <= 0:  # every answered job in one grade
        return None
    z = sum(s * (x - n * p) for s, n, x in rows) / math.sqrt(p * (1 - p) * spread)
    return z, 0.5 * math.erfc(z / math.sqrt(2))


def grades(env, today, months):
    st, sent, scanned = jobstore.open(env), [], {}
    counts, odd = outcomes(env, st, today, sent, scanned)

    def line(name, row):
        answered = row["accepted"] + row["rejected"]
        rate = f"{100 * row['accepted'] / answered:.0f}%" if answered else "-"
        return " | ".join([name] + [str(row[c]) for c in COLUMNS] + [rate])
    print(" | ".join(("grade",) + COLUMNS + ("rate",)))
    total = {}
    for grade in (*stt.GRADES, "skip", "no grade"):
        rows = sorted((month, row) for (got, month), row in counts.items() if got == grade)
        if months:
            for month, row in rows:
                print(line(f"{grade} {month}", row))
        if rows:
            total[grade] = sum((row for _, row in rows), collections.Counter())
            print(line(grade, total[grade]))
    rows = [(SCORES[g], total[g]["accepted"] + total[g]["rejected"], total[g]["accepted"])
            for g in SCORES if g in total]
    archived = {str(row.get("id")) for row in st.archived()}
    print("hiring steps: " + hiring.sources([(job, came) for job, _, came in sent], archived))
    stepped = [job for job, got, came in sent if got == "no grade" and came.label == "accepted"]
    print(f"no grade with a hiring step: {len(stepped)}" + (" (evaluate.py ungraded <n> --steps-first picks them first)"
                                                            if stepped else ""))
    if scanned.get("unreadable"):
        print(f"step folders not readable: {scanned['unreadable']} (their steps not counted)")
    got = trend(rows)
    answered = sum(n for _, n, _ in rows)
    print(f"trend over the grades: z {got[0]:.2f}, p {got[1]:.2g} (answered {answered})" if got else
          f"trend over the grades: untested (answered {answered}: none, or all alike)")
    if odd:
        print(f"rows of another shape: {odd}")


def sample(env, per, seed):
    st = jobstore.open(env)
    pool, scanned = collections.defaultdict(set), {}
    for job in st.jobs("all"):
        got = stt.outcome(job, st.held_prep(job, True) or {})
        if got in SCORES and job.get("id") and fetch_jd.kept_text(env, str(job["id"]), job, st.layout, scanned):
            pool[got].add(str(job["id"]))
    pick = random.Random(seed)
    ids = [i for g in stt.GRADES for i in pick.sample(sorted(pool[g]), min(per, len(pool[g])))]
    pick.shuffle(ids)
    print(f"sample {len(ids)}: " + ", ".join(f"{g} {min(per, len(pool[g]))} of {len(pool[g])}" for g in stt.GRADES))
    for job_id in ids:
        print(job_id)


def early_stops(env, rows, texts):
    """{job id: stop} of the jobs a fit check would stop on before it reads the ad (0.107.0; seen 17 Dec: a sample
    whose every job was skipped for its place, so it measured no fit check), by the search's own cheap stages, in
    STOPS's order: an employer the records exclude (stage a), a place outside the person's (stage b, place_verdict,
    on the kept text too; "place unclear": neither in nor out, which a model stage reads before any fit check), a title
    naming only another language (choices.other_language) and a language the kept text asks, or is mostly written in
    (0.108.0), that the records do not list (collect_postings.language_asked_out). Pay has no such stop: the posted
    pay is in the ad alone. A file a stop needs that cannot be read (the employer checks, the master record's search
    scope, the fit settings) turns that stop off, with one line on stderr. rows: {id: job}; texts: {id: its kept
    file}."""
    import choices
    import collect_postings as cp
    # The stages read the person's records, places and languages through collect_postings' globals, as in a search
    # run: ENV, PLACES and NOT_PLACES are set here for the rest of the process.
    cp.ENV = env
    try:
        regions = cp.load_places(env)
    except SystemExit as problem:
        regions = None
        print(f"the place stop is off: {problem}", file=sys.stderr)
    with contextlib.redirect_stdout(sys.stderr):  # its one line when the employer checks cannot be read
        excluded = cp.excluded_employers([{"id": i, "company": str(job.get("company") or "")}
                                          for i, job in rows.items()])
    try:
        fit = choices.fit_settings(env)
    except SystemExit as problem:
        fit = None
        print(f"the other-language stop is off: {problem}", file=sys.stderr)
    out = {}
    for job_id, job in rows.items():
        try:
            with open(texts[job_id], encoding="utf-8-sig", errors="replace") as fh:
                text = fh.read()
        except OSError:
            text = ""
        post = {"id": job_id, "location": str(job.get("location") or ""), "url": str(job.get("url") or ""),
                "found_by": str(job.get("found_by") or ""), "places": None}
        place = cp.place_verdict(post, text, regions)[0] if job_id not in excluded and regions is not None else ""
        title = str(job.get("title") or "")
        out[job_id] = ("employer" if job_id in excluded else "place" if place == "out" else
                       "place unclear" if place == "unclear" else
                       "other language" if fit and choices.other_language({"title": title}, fit) else
                       "language" if cp.language_asked_out(text) else "")
    return {i: stop for i, stop in out.items() if stop}


def ungraded(env, today, size, seed, first=False):
    import collect_postings as cp
    st = jobstore.open(env)
    jobs, ours = list(st.jobs("all")), cp.title_rules(env)
    judged = {str(job.get("id")) for job, _, _ in stt.judged_jobs(jobs, lambda j: st.held_prep(j, True) or {}, today)}
    rest, rows, scanned = {}, {}, {}  # an ungraded job's id: the title rule that drops its title today, or ""
    for job in jobs:
        job_id = str(job.get("id") or "")
        if job_id and job_id not in judged:
            rows[job_id] = job
            key, why = cp.title_rule(str(job.get("title") or (st.held_prep(job, True) or {}).get("title") or ""), ours)
            rest[job_id] = (key or "team lead") if why else ""  # title_rule's only "" key with a why: its team lead
    kept = {i: fetch_jd.kept_text(env, i, rows[i], st.layout, scanned) for i in rest}
    texts = sorted(i for i, path in kept.items() if path)
    drops = collections.Counter(rule for rule in rest.values() if rule)
    print(f"ungraded {len(rest)}, with a kept text {len(texts)}, dropped by today's title rules {sum(drops.values())}"
          + (" (" + ", ".join(f"{rule} {n}" for rule, n in drops.most_common()) + ")" if drops else ""))
    if size:
        stops = early_stops(env, {i: rows[i] for i in texts}, kept)
        pool = [i for i in texts if i not in stops]
        by_stop = collections.Counter(stops.values())
        print(f"left out, as a fit check stops on them before the ad: {len(stops)}"
              + (" (" + ", ".join(f"{s} {by_stop[s]}" for s in STOPS if by_stop[s]) + ")" if stops else ""))
        pick, ids = random.Random(seed), []
        if first:  # 0.110.0: the ungraded jobs with a hiring step first, for the fit check against outcomes
            pipeline, day = st.pipeline("all"), today.isoformat()
            stepped = [i for i in sorted(rest) if getattr(hiring.of(env, st.layout, rows[i], pipeline, day, scanned),
                                                          "label", "") == "accepted"]
            ready = [i for i in stepped if i in pool]
            ids = pick.sample(ready, min(size, len(ready)))
            print(f"with a hiring step {len(stepped)}: in the sample {len(ids)}, left out by a stop "
                  f"{sum(i in stops for i in stepped)}, with no kept text {sum(i not in texts for i in stepped)}")
        left = [i for i in pool if i not in ids]
        ids += pick.sample(left, min(size - len(ids), len(left)))
        if first:
            pick.shuffle(ids)  # the order tells nothing of which had a step
        print(f"sample {len(ids)} of {len(pool)}")
        for job_id in ids:
            print(job_id)
    every, bad, problem = regrades(env)
    if problem:
        print(f"{REGRADES}: not readable ({problem}): grades since left out")
    got = {job_id: grade for job_id, grade in every.items() if job_id in rest}  # an ungraded job's: its grade since
    if got:
        good = sum(grade in stt.GOOD for grade in got.values())
        dropped = [grade for job_id, grade in got.items() if rest[job_id]]
        print(f"graded since {len(got)}, good {good} ({100 * good / len(got):.0f}%); dropped by today's title rules "
              f"{len(dropped)}, good {sum(grade in stt.GOOD for grade in dropped)}")
    if bad:
        print(f"{REGRADES}: {bad} unreadable lines left out")


def regrades(env):
    """regrades.jsonl, beside the tracker: ({job id: its grade, the last line's}, the lines not readable, why the file
    could not be opened or ""). None yet: ({}, 0, ""): the sample's fit checks write it, on the person's yes.
    Example: two lines of J1, normal then high, and a cut one -> ({"J1": "high"}, 1, "")."""
    got, bad = {}, 0
    try:
        with open(os.path.join(jobstore.records_dir(env), REGRADES), encoding="utf-8-sig", errors="replace") as fh:
            lines = fh.read().splitlines()
    except FileNotFoundError:
        return got, 0, ""
    except OSError as problem:
        return got, 0, str(problem)
    for text in lines:
        try:
            row = json.loads(text)
            job_id, grade = str(row["id"]), row["grade"]
            if grade not in RANKS:
                raise ValueError(f"not a grade: {grade}")
        except (ValueError, KeyError, TypeError, AttributeError):
            bad += text.strip() != ""
            continue
        got[job_id] = grade
    return got, bad, ""


def krippendorff(units):
    """Krippendorff's alpha, ordinal, over units (each job's ranks, one a grading); a job graded once is left out.
    None when no job has two grades, or all grades are one value (no disagreement to expect). Checked against
    Krippendorff's reliability-data example (Computing Krippendorff's Alpha-Reliability, 2011): ordinal 0.815."""
    units = [u for u in units if len(u) > 1]
    freq = collections.Counter(v for u in units for v in u)
    ranks = sorted(freq)

    def d2(c, k):
        lo, hi = min(c, k), max(c, k)
        return (sum(freq[g] for g in ranks if lo <= g <= hi) - (freq[c] + freq[k]) / 2) ** 2
    expected = sum(freq[c] * freq[k] * d2(c, k) for c in ranks for k in ranks)
    if not expected:
        return None
    observed = sum(d2(a, b) / (len(u) - 1) for u in units for i, a in enumerate(u) for j, b in enumerate(u) if i != j)
    return 1 - (sum(freq.values()) - 1) * observed / expected


def alpha(env, path):
    path = path or os.path.join(jobstore.records_dir(env), REGRADES)
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError as problem:
        sys.exit(f"{path}: not readable ({problem}): the repeat test writes it, on the person's yes")
    runs, bad = collections.defaultdict(dict), 0
    for text in lines:
        try:
            row = json.loads(text)
            key = (str(row.get("method") or "fit check"), str(row.get("model") or ""))
            runs[key][(str(row["id"]), str(row.get("run", "")))] = RANKS[row["grade"]]  # a run again: its last line
        except (ValueError, KeyError, TypeError, AttributeError):
            bad += text.strip() != ""
    for (method, model), graded in sorted(runs.items()):
        units = collections.defaultdict(list)
        for (job_id, _), rank in graded.items():
            units[job_id].append(rank)
        paired = [u for u in units.values() if len(u) > 1]
        value, name = krippendorff(paired), method + (f", {model}" if model else "")
        if value is None:
            print(f"{name}: {len(paired)} jobs graded twice or more, untested (none, or all one grade)")
        else:
            verdict = ("reliable" if value >= 0.8 else "tentative" if value >= 0.667 else
                       "below 0.667: the fit check is fixed first")
            print(f"{name}: {len(paired)} jobs, {sum(map(len, paired))} gradings, alpha {value:.3f}, {verdict}")
    if not runs:
        print(f"{os.path.basename(path)}: no grading")
    if bad:
        print(f"{os.path.basename(path)}: {bad} unreadable lines left out")


if __name__ == "__main__":
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        explicit = args[i + 1]
        del args[i:i + 2]
    months, seed, first = "--month" in args, None, "--steps-first" in args
    args = [a for a in args if a not in ("--month", "--steps-first")]
    if "--seed" in args:
        i = args.index("--seed")
        if i + 1 >= len(args) or not re.fullmatch("[0-9]+", args[i + 1]):
            sys.exit("--seed takes a whole number: evaluate.py sample --seed 7")
        seed = int(args[i + 1])
        del args[i:i + 2]
    shapes = {"words": (1,), "rules": (2,), "grades": (1,), "sample": (1, 2), "ungraded": (1, 2), "alpha": (1, 2)}
    if not args or len(args) not in shapes.get(args[0], ()) or (months and args[0] != "grades") \
            or (seed is not None and args[0] not in ("sample", "ungraded")) \
            or (first and (args[0] != "ungraded" or len(args) != 2)):
        sys.exit(cli.usage(__doc__, __file__))
    if args[0] == "sample" and len(args) == 2 and not re.fullmatch("0*[1-9][0-9]*", args[1]):
        sys.exit("sample takes the jobs a grade, 1 or more: evaluate.py sample 10")
    if args[0] == "ungraded" and len(args) == 2 and not re.fullmatch("0*[1-9][0-9]*", args[1]):
        sys.exit("ungraded takes the jobs to sample, 1 or more: evaluate.py ungraded 5")
    env = jsenv.load(explicit, __file__)
    today = datetime.date.today()
    if args[0] == "words":
        words(env, today)
    elif args[0] == "rules":
        rules(env, args[1], today)
    elif args[0] == "grades":
        grades(env, today.isoformat(), months)
    elif args[0] == "sample":
        sample(env, int(args[1]) if len(args) == 2 else 10, seed)
    elif args[0] == "ungraded":
        ungraded(env, today, int(args[1]) if len(args) == 2 else 0, seed, first)
    else:
        alpha(env, args[1] if len(args) == 2 else None)
