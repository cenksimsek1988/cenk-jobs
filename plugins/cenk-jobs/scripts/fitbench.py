"""The fit check's bench, token-free (0.111.0): the fits graded by a scorer and measured against the stored grades
and against what came of the applications (hiring.py: live and archived jobs, the steps of PIPELINE and of the step
folders), with the targets (high and normal acceptance rates, no accepted job below normal). It reads only, writes
nothing and calls no model.

python -I fitbench.py run [--scorer replay|stored|fitscore] [--settings <fit settings file>] [--folds 1-4|0|all]
    The jobs in the folds asked (a job's fold: the first 8 hex digits of its id's sha1, mod 5; fold 0 is held out:
    read once a release; default 1-4), graded by the scorer. replay: the jobs whose stored fit names its gaps (a fit
    check from 0.46.0 on), choices.regraded on the stored requirements and gaps under the fit settings (a copy's with
    --settings), every grade kept: a change of weights, soft kinds or bands judged with no token. stored: the fit
    check's own grade, the stored one or, for a job with none, the last of regrades.jsonl (evaluate.py ungraded's
    sample, graded on the person's yes). fitscore (0.113.0): every job with a kept ad text, graded or not, through
    prefilter.py first (a job it stops is a skip, never parsed), then fitparse.py and fitscore.py, no token; the
    stored grade, where there is one, is the one compared. Then, counts only:
    the outlier rules' counts (OUTLIERS: fixed before any number was read; a job they take out is out of every
    outcome measure); the stored grade again on N of M with Krippendorff's ordinal alpha (high > normal > long-shot >
    weak > skip), and per stored grade the scorer's; per scorer grade its jobs, answered (accepted + rejected),
    accepted, no answer and the rate; the trend over the grades (Cochran-Armitage), with no answer counted as
    rejected after it; the guard: the accepted jobs the scorer grades below normal, and the stored grades' count; the
    score's AUC, accepted against rejected (Hanley and McNeil's 95% interval); the targets, each with its count and
    95% interval (Wilson; a ratio's by Katz), met or missed, and met beyond chance only when the interval clears it;
    the depth (how far each answered application went) against the grade, Kendall's tau-b with a permutation p; the
    targets again with O5 off when O5 took a job out; fitscore: the filter's line (sieve). No-answer jobs are left
    out of the rates. fitscore, 0.119.0: the score is fitscore.score (a held row of unknown years matched by its
    level); a job fitscore grades unknown (no must row named) has its own row, out of alpha, the trend, the AUC, the
    targets and the depth; the gate's line, after the filter's: the parsed jobs FITSCORE_GATE=on would skip, outliers
    in. Example: gate: accepted in skip 0 of 27, jobs skipped 140 of 900. After the AUC: fitscore's own AUC on the
    jobs the filter passed (a stopped job has no score), and the filter's stops by outcome, graded skip unparsed.
    Example: fitscore alone (jobs the filter passed): AUC 0.62 (95% 0.40-0.84), accepted 8, rejected 120; filter
    stops graded skip: accepted 17, rejected 70.
    0.124.0, then the score's spread on those jobs: how many, the distinct scores, the count per band (100, 80-99,
    65-79, 50-64, under 50) and the share of accepted x rejected pairs tied (a tie counts a half in the AUC, so many
    ties pull it to 0.50). Example: fitscore spread: 128 scores, 14 distinct; 100: 60, 80-99: 40, 65-79: 20, 50-64:
    6, under 50: 2; accepted x rejected pairs tied 41 of 960 (4%)
    Withdrawn (the person's no before any step) and closed jobs are in no rate.
    Example: fitbench replay, folds 1-4: 300 jobs with a stored fit; answered 40 (accepted 6), withdrawn 2, closed 3,
    no answer 30, waiting 5; target high: 3 accepted of 10 answered, 30% (95% 11-60%), 20% wanted: met, not beyond
    chance
python -I fitbench.py parse [--folds 1-4|0|all]
    fitparse.py against the fit check's stored requirement rows (0.112.0), the jobs in the folds whose stored fit
    lists them and whose ad text is kept (fetch_jd.kept_text): a stored row is found when one parsed row holds MATCH
    of its words or more (the most). Counts only: the stored rows found (recall) and the parsed rows that find one
    (precision); the jobs with every row found; of the rows found, the place the same, per stored place; of the found
    must_years rows, the years the same; the stored rows naming no term or domain of the lexicon (data/skills.json).
    Example: found 180 of 240 (75%) stored rows; parsed rows that find one 170 of 260 (65%)
python -I fitbench.py levels [--folds 1-4|0|all]
    fitscore.py's level of each requirement row against the fit check's stored level (0.124.0): the jobs in the folds
    whose stored fit lists its rows with a level and whose ad text is kept; each stored row is found in the parsed rows
    as parse finds it (the title's row by place), then judged by fitscore.Held. Counts only: the rows found and
    judged; the table stored level x fitscore level (none: a row naming no term, domain or spoken language); the
    same, of the judged, with Cohen's kappa; the rows the fit check holds (hands_on or adjacent) and fitscore calls
    absent, by term (the lexicon's names, the B fix's list); the rows fitscore calls adjacent by a family alone (no
    term held) and the fit check absent (the A fix's); the rows the fit check holds that name no lexicon term.
    Example: levels, folds 1-4: 120 jobs; rows stored 900, found 700, judged 560; same 400 of 560 (71%), kappa 0.48
python -I fitbench.py filter [--folds all|1-4|0] [--split <YYYY-MM-DD>]
    The filter (prefilter.py) on every recorded job, live and archived, graded or not (0.114.0: a change of the title
    rules, the title stop included, is measured on all of them; the groups that went on, accepted above all, must not
    fall): per outcome group (hiring.py; "not sent" for the rest) the jobs, those stopped without the title stop,
    those stopped with it, and the title stop's own; then the stops by kind, and the title stop on accepted jobs
    against none wanted; the accepted jobs' stops by kind; with --split, the accepted jobs found before the date and
    on or after it apart (a scope change), by the job's found date: trackerlib.found_day. A job with no kept ad text
    is judged on its location and title alone. Default folds: all.
    0.118.0: each job's place by the search scope in force on its found date (trackerlib.found_day: the row's date,
    else found.date, else its earliest history or steps date, else its sent date), the found dates by source (and
    the detail files not readable, whose jobs count by their row alone); periods with a fault are read as none, in
    one line (trackerlib.periods_note); for the accepted jobs, the place unclear stops by place_verdict's branch, the
    employer stops by what excludes the employer (a check's category, the person's decision, a held exclusion; never
    its name) and those dated after the job was sent, counts only.
    Example: accepted | 8 | 0 | 1 | 1; title stop on accepted: 1 of 8 stopped, none wanted: missed; accepted found
    before 2026-11-01: 5; stopped without the title stop 2 (place 2), with it 3 (place 2, title 1); found date from:
    row 120, found 30, history 10, sent 6, none 2 (detail files not readable: 1); accepted place unclear by: no place
    named 5, remote without region 4; accepted employer stop by: defence 2; employer check dated after the job was
    sent: 1
Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import datetime
import hashlib
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import careerlib  # noqa: E402
import choices  # noqa: E402
import cli  # noqa: E402
import evaluate  # noqa: E402
import fetch_jd  # noqa: E402
import fitparse  # noqa: E402
import fitscore  # noqa: E402
import hiring  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import prefilter  # noqa: E402
import searchterms as stt  # noqa: E402
import trackerlib as tl  # noqa: E402

ORDER = ("high", "normal", "long-shot", "weak", "skip")  # best first; alpha's ranks are evaluate.RANKS
GOOD = ("high", "normal")
LEVEL = {g: len(ORDER) - 1 - i for i, g in enumerate(ORDER)}  # high 4 ... skip 0, for tau-b
UNKNOWN = "unknown"  # fitscore's grade for an ad whose must rows the lexicon names none of (0.119.0): no rank
SCORERS = ("replay", "stored", "fitscore")
FOLDS = 5
# The targets (18 Dec 2026): the acceptance rate of high at least 20%, of normal at least 10%, high at least
# 1.5 times normal; no accepted job graded below normal.
TARGETS = {"high": 0.20, "normal": 0.10, "ratio": 1.5}
# The outlier rules, fixed 18 Dec 2026 before any number on a person's records was read (never a job picked by
# hand; never by its grade, score or stored fit), applied in this order:
# O1 closed: the role closed or was filled (track.py outcome closed), with no step: no answer about fit.
# O2 auto-reject: rejected with no step at most AUTO_DAYS after it was sent: no person read it.
# O3 rejected not for fit: rejected with no step, the reason naming a place, eligibility, a permit, a visa,
#    relocation or pay (NOT_FIT).
# O4 another role: a sent job whose real role is recorded (track.py role): its posting's fit is in its history,
#    so it is never a row; counted on its own.
# O5 accepted though a clear mismatch: accepted, its title naming only main languages or platforms the record
#    shows no work use of (choices.other_language on the title alone; off without work_languages).
OUTLIERS = ("O1 closed", "O2 auto-reject", "O3 rejected not for fit", "O4 another role",
            "O5 accepted though a clear mismatch")
AUTO_DAYS = 1
NOT_FIT = re.compile(r"\b(?:locat\w*|relocat\w*|countr\w*|based in|on ?site|hybrid|time ?zones?|eligib\w*|permits?|"
                     r"visas?|sponsor\w*|right to work|citizen\w*|residen\w*|salary|salaries|pay|compensation|"
                     r"budget)\b")
PERMUTATIONS = 2000
MATCH = 0.6  # parse: the share of a stored row's words a parsed row holds to find it
PLACES = ("must_years", "must", "nice")  # the requirement places parse compares (the title's row is the title)
LEVELS = ("hands_on", "adjacent", "absent")  # a requirement's level, the fit check's and fitscore's
BANDS = ((100, "100"), (80, "80-99"), (65, "65-79"), (50, "50-64"), (0, "under 50"))  # spread's bands


def fold(job_id):
    """A job's fold, 0 to 4, by its id alone, so a new job never moves another. Example: fold("J1") -> 1."""
    return int(hashlib.sha1(str(job_id).encode("utf-8")).hexdigest()[:8], 16) % FOLDS


def folds_of(spec):
    """The folds a --folds value names: "1-4", "0", "2", "all". Example: "1-4" -> {1, 2, 3, 4}."""
    if spec == "all":
        return set(range(FOLDS))
    m = re.fullmatch(r"([0-4])(?:-([0-4]))?", spec)
    if not m or (m.group(2) and int(m.group(2)) < int(m.group(1))):
        sys.exit(f"--folds takes 1-4, 0, all or a fold 0 to 4, not {spec}")
    return set(range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1))


def replay(prep, settings):
    """A stored fit graded again under the settings, every grade kept (tune.py's way): ORDER's grade, or None for a
    fit that is unread (no posting text was read: nothing to compare)."""
    return fitscore.grade(prep, settings)  # one grading call for the bench and fitscore.py show


def day(value):
    try:
        return datetime.date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def outlier(job, entry, came, settings):
    """The first outlier rule (OUTLIERS) a sent job meets, "" for none. came: its hiring.py label (a rejected or closed
    job has no step). Example: rejected the day after it was sent -> "O2 auto-reject"."""
    entry = entry or {}
    if came == "closed":
        return OUTLIERS[0]
    if came == "rejected":
        sent, said = day(job.get("applied")), day(entry.get("date"))
        if sent and said and 0 <= (said - sent).days <= AUTO_DAYS:
            return OUTLIERS[1]
        if NOT_FIT.search(jsenv.plain(entry.get("reason") or "")):
            return OUTLIERS[2]
    if came == "accepted" and choices.other_language({"title": job.get("title") or ""}, settings):
        return OUTLIERS[4]
    return ""


def another_role(job):
    """True for a job whose real role is recorded (track.py role: its history row holds the posting's title)."""
    return any(isinstance(h, dict) and "posting_title" in h for h in job.get("history") or [])


def auc(pos, neg):
    """(AUC, low, high) of scores, pos against neg (Mann-Whitney, a tie a half), the 95% interval by Hanley and McNeil
    (1982), clipped to 0-1; None when either side is empty. Example: auc([3, 2], [1, 2]) -> 0.875."""
    if not pos or not neg:
        return None
    a = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg) / (len(pos) * len(neg))
    q1, q2 = a / (2 - a), 2 * a * a / (1 + a)
    se = math.sqrt(max(0.0, a * (1 - a) + (len(pos) - 1) * (q1 - a * a) + (len(neg) - 1) * (q2 - a * a))
                   / (len(pos) * len(neg)))
    return a, max(0.0, a - 1.96 * se), min(1.0, a + 1.96 * se)


def wilson(k, n):
    """The 95% interval of a rate k of n (Wilson's score interval), None for n 0. Example: wilson(3, 10) -> (0.108,
    0.603)."""
    if not n:
        return None
    z, p = 1.96, k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (
        1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def ratio(a, n1, b, n2):
    """(a/n1) / (b/n2) with its 95% interval (Katz's log method; a count of 0 takes a half on both sides), None when
    a side has no answered job or b is 0 with a 0. Example: ratio(3, 10, 2, 20) -> (3.0, 0.59, 15.2)."""
    if not n1 or not n2 or (not a and not b):
        return None
    if not a or not b:
        a, b, n1, n2 = a + 0.5, b + 0.5, n1 + 0.5, n2 + 0.5
    value = (a / n1) / (b / n2)
    se = math.sqrt(max(0.0, 1 / a - 1 / n1 + 1 / b - 1 / n2))
    return value, value * math.exp(-1.96 * se), value * math.exp(1.96 * se)


def tau_b(xs, ys):
    """Kendall's tau-b of two lists, None when either is all one value. Example: tau_b([1, 2, 3], [1, 3, 2]) ->
    0.333."""
    conc = disc = tied_x = tied_y = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            dx, dy = xs[i] - xs[j], ys[i] - ys[j]
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tied_x += 1
            elif dy == 0:
                tied_y += 1
            elif dx * dy > 0:
                conc += 1
            else:
                disc += 1
    scale = math.sqrt((conc + disc + tied_x) * (conc + disc + tied_y))
    return (conc - disc) / scale if scale else None


def tau_test(xs, ys):
    """(tau-b, one-sided p that a better grade goes further) by PERMUTATIONS shuffles of ys with a fixed seed, so two
    runs on the same records print the same p, in whatever order the store gives them (the pairs are sorted first);
    None when tau-b is."""
    got = tau_b(xs, ys)
    if got is None:
        return None
    xs, ys = zip(*sorted(zip(xs, ys)))
    rng, ys, hits = random.Random(20261218), list(ys), 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(ys)
        hits += (tau_b(xs, ys) or 0.0) >= got - 1e-12
    return got, (1 + hits) / (1 + PERMUTATIONS)


def run(env, scorer, settings_path, spec, today):
    settings = choices.fit_settings(env, settings_path)
    folds, st = folds_of(spec), jobstore.open(env)
    pipeline, rows, odd, roles, scanned = st.pipeline("all"), [], collections.Counter(), 0, {}
    later, bad, problem = evaluate.regrades(env) if scorer in ("stored", "fitscore") else ({}, 0, "")
    held, texts, stopped, filtered, kept, gate, alone = None, {}, {}, [], {}, [], []
    if scorer == "fitscore":  # the filter first, on every job with a kept ad text: only the jobs left are parsed
        held = fitscore.Held(env, careerlib.record(env))
        for job in st.jobs("all"):
            if isinstance(job, dict) and fold(job.get("id")) in folds:
                path = fetch_jd.kept_text(env, job.get("id"), job, st.layout, texts)
                if path:
                    kept[job.get("id")] = (job, path)
        found = prefilter.found_days(st, {i: j for i, (j, _) in kept.items()})  # 0.118.0: the scope of its day
        stopped = prefilter.stops(env, {i: j for i, (j, _) in kept.items()}, {i: p for i, (_, p) in kept.items()},
                                  days={i: day for i, (day, _) in found.items()})
    # rows: (stored grade, scorer grade, score, what came of it, depth, outlier rule)
    for job in st.jobs("all"):
        try:
            if fold(job.get("id")) not in folds:
                continue
            came = hiring.of(env, st.layout, job, pipeline, today, scanned)
            if came is not None and came.label == "other":  # a stage the records do not know
                odd["unknown stage"] += 1
                continue
            if came is not None and another_role(job):
                roles += 1
                continue
            prep = st.held_prep(job, True) or {}
            if scorer == "stored":
                was = stt.outcome(job, prep) or later.get(str(job.get("id")))
                now = was if was in ORDER else None
            elif scorer == "fitscore":  # every job with a kept ad text, graded or not; was: its stored grade or None
                if job.get("id") not in kept:
                    continue
                was = stt.outcome(job, prep) or later.get(str(job.get("id")))
                if job.get("id") in stopped:  # the filter's skip: never parsed
                    prep, now = {}, "skip"
                else:
                    text = fetch_jd.body(kept[job.get("id")][1])
                    prep = fitscore.fit(fitparse.parse(text, str(job.get("title") or "")), held)
                    now = replay(prep, settings)
                    gate.append((came.label if came else "", bool(fitscore.gate_skips(prep, settings))))
            else:
                was = stt.outcome(job, prep) if isinstance(prep.get("gaps"), list) else None
                now = replay(prep, settings) if was in ORDER else None
            if now is None:
                continue
            entry = tl.pipeline_entry(pipeline, job.get("id")) if came else {}
            label = came.label if came else ""
            rule = outlier(job, entry, label, settings) if came else ""
            score = (fitscore.score if scorer == "fitscore" else choices.score)(prep, settings) \
                if isinstance(prep.get("gaps"), list) else None
            rows.append((was, now, score, label, came.depth if came else 0, rule))
            if scorer == "fitscore" and not rule:
                filtered.append((label, stopped.get(job.get("id"), "")))
                if job.get("id") not in stopped:
                    alone.append((label, score))
        except (AttributeError, TypeError, ValueError) as fault:  # counted by its kind, never shown: a fault in
            odd[type(fault).__name__] += 1  # the code reads as a kind no record gives (fault: problem is the file's)
    report(scorer, spec, rows, odd, roles, (alone, filtered) if scorer == "fitscore" else None)
    if scorer == "fitscore":
        sieve(filtered)
        took = [skips for came, skips in gate if came == "accepted"]
        print(f"gate: accepted in skip {sum(took)} of {len(took)}, jobs skipped {sum(s for _, s in gate)} of "
              f"{len(gate)}")
    if scanned.get("unreadable"):
        print(f"step folders not readable: {scanned['unreadable']} (their steps not counted)")
    if problem:
        print(f"{evaluate.REGRADES}: not readable ({problem}): grades since left out")
    if bad:
        print(f"{evaluate.REGRADES}: {bad} unreadable lines left out")


def targets(rows, label):
    """The target lines of rows with no outlier, or with O5 off (label)."""
    per = {g: collections.Counter(r[3] for r in rows if r[1] == g) for g in GOOD}
    took = {}
    for g in GOOD:
        k, n = per[g]["accepted"], per[g]["accepted"] + per[g]["rejected"]
        took[g] = (k, n)
        if not n:
            print(f"target {g}{label}: untested (0 answered)")
            continue
        low, high = wilson(k, n)
        met = k / n >= TARGETS[g]
        print(f"target {g}{label}: {k} accepted of {n} answered, {100 * k / n:.0f}% (95% {100 * low:.0f}-"
              f"{100 * high:.0f}%), {100 * TARGETS[g]:.0f}% wanted: "
              + ("met beyond chance" if low >= TARGETS[g] else "met, not beyond chance" if met else "missed"))
    got = ratio(*took["high"], *took["normal"])
    if got is None:
        print(f"target high/normal{label}: untested")
    else:
        value, low, high = got
        print(f"target high/normal{label}: {value:.2f} (95% {low:.2f}-{high:.2f}), {TARGETS['ratio']} wanted: "
              + ("met beyond chance" if low >= TARGETS["ratio"] else "met, not beyond chance"
                 if value >= TARGETS["ratio"] else "missed"))
    accepted = [r for r in rows if r[3] == "accepted"]
    below = sum(r[1] in ORDER and r[1] not in GOOD for r in accepted)
    print(f"target guard{label}: accepted below normal {below} of {len(accepted)}, none wanted: "
          + ("met" if not below else "missed"))


def sieve(filtered):
    """The filter's line (target 3, 18 Dec 2026: it passes every accepted job): stopped of the jobs with a kept text,
    by stop; the accepted it passed, with the 95% interval; the others it stopped. filtered: (what came of it, stop
    or ""), outliers left out. Example: filter (prefilter.py): stopped 40 of 120 (place 30, title 10); accepted passed
    8 of 8 (100%, 95% 68-100%); not accepted stopped 38 of 104."""
    by = collections.Counter(stop for _, stop in filtered if stop)
    took = [stop for came, stop in filtered if came == "accepted"]
    rest = [stop for came, stop in filtered if came != "accepted"]
    passed, line = took.count(""), wilson(took.count(""), len(took))
    print(f"filter (prefilter.py): stopped {sum(by.values())} of {len(filtered)}"
          + (" (" + ", ".join(f"{k} {by[k]}" for k in prefilter.STOPS if by[k]) + ")" if by else "")
          + f"; accepted passed {passed} of {len(took)}"
          + (f" ({100 * passed / len(took):.0f}%, 95% {100 * line[0]:.0f}-{100 * line[1]:.0f}%)" if line else "")
          + f"; not accepted stopped {sum(bool(x) for x in rest)} of {len(rest)}")


GROUPS = ("accepted", "rejected", "withdrawn", "closed", "other", "no answer", "waiting", "not sent")
DAY = re.compile("[0-9]{4}-[0-9]{2}-[0-9]{2}")  # filter --split, a found date


def kinds(got, ids):
    """The stops of the given ids by kind, in prefilter.STOPS order. Example: 3 (place 2, title 1)."""
    by = collections.Counter(got[i] for i in ids if i in got)
    return f"{sum(by.values())}" + (" (" + ", ".join(f"{k} {by[k]}" for k in prefilter.STOPS if by[k]) + ")"
                                    if by else "")


def counted(counter, order=None):
    """A counter as "a 2, b 1", in order's order when given, else most first; "none" when empty."""
    keys = [k for k in order if counter[k]] if order else [k for k, _ in counter.most_common()]
    return ", ".join(f"{k} {counter[k]}" for k in keys) or "none"


def sieve_all(env, spec, today, split=None):
    """fitbench.py filter: prefilter.stops without and with its title stop on every recorded job in the folds, per
    outcome group (GROUPS), each job's place by the search scope in force on its found date (0.118.0). Example:
    accepted | 8 | 0 | 1 | 1."""
    folds, st = folds_of(spec), jobstore.open(env)
    pipeline, scanned, cache, rows, texts, groups = st.pipeline("all"), {}, {}, {}, {}, {}
    for job in st.jobs("all"):
        if not isinstance(job, dict) or not job.get("id") or fold(job.get("id")) not in folds:
            continue
        i = job.get("id")
        came = hiring.of(env, st.layout, job, pipeline, today, scanned)
        groups[i] = came.label if came else "not sent"
        rows[i], texts[i] = job, fetch_jd.kept_text(env, i, job, st.layout, cache)  # "": no file, nothing read
    print(f"fitbench filter, folds {spec}: {len(rows)} recorded jobs, {sum(bool(t) for t in texts.values())} with "
          "a kept ad text")
    unread = []
    found, unclear = prefilter.found_days(st, rows, unread), {}
    days = {i: day for i, (day, _) in found.items()}
    without = prefilter.stops(env, rows, texts, title_stop=False, days=days, details=unclear)
    stopped = prefilter.stops(env, rows, texts, days=days)
    print("found date from: " + counted(collections.Counter(source for _, source in found.values()),
                                        tl.FOUND_SOURCES)
          + (f" (detail files not readable: {len(unread)})" if unread else ""))
    print("group | jobs | stopped without the title stop | stopped with it | the title stop's own")
    for group in GROUPS:
        ids = [i for i, g in groups.items() if g == group]
        if ids:
            a, b = sum(i in without for i in ids), sum(i in stopped for i in ids)
            print(f"{group} | {len(ids)} | {a} | {b} | {sum(stopped.get(i) == 'title' for i in ids)}")
    print(f"stops without the title stop: {kinds(without, rows)}")
    print(f"stops with it: {kinds(stopped, rows)}")
    took = [i for i, g in groups.items() if g == "accepted"]
    own = sum(stopped.get(i) == "title" for i in took)
    print(f"title stop on accepted: {own} of {len(took)} stopped, none wanted: " + ("met" if not own else "missed"))
    print(f"accepted stops without the title stop: {kinds(without, took)}; with it: {kinds(stopped, took)}")
    reasons(env, {i: rows[i] for i in took}, without, unclear)
    if split:
        for name, ids in ((f"before {split}", [i for i in took if days[i] and days[i] < split]),
                          (f"on or after {split}", [i for i in took if days[i] >= split]),
                          ("with no found date", [i for i in took if not days[i]])):
            if ids or name != "with no found date":
                print(f"accepted found {name}: {len(ids)}; stopped without the title stop "
                      f"{kinds(without, ids)}, with it {kinds(stopped, ids)}")
    if scanned.get("unreadable"):
        print(f"step folders not readable: {scanned['unreadable']} (their steps not counted)")


def reasons(env, took, without, unclear):
    """The accepted jobs' stops without the title stop by what fired (0.118.0), counts only: place_verdict's unclear
    branch (collect_postings.UNCLEAR), what excludes the employer (prefilter.employer_why: a check's category, the
    person's decision, a held exclusion; never a name), and how many of those exclusions are dated after the job was
    sent. Example: accepted place unclear by: no place named 5, remote without region 4."""
    import collect_postings as cp
    print("accepted place unclear by: " + counted(collections.Counter(
        unclear.get(i, "") for i in took if without.get(i) == "place unclear"), cp.UNCLEAR))
    ids = {i: job for i, job in took.items() if without.get(i) == "employer"}
    try:
        why = prefilter.employer_why(env, ids) if ids else {}
    except SystemExit as problem:
        print(f"accepted employer stop by: not readable ({problem})")
        return
    print("accepted employer stop by: " + counted(collections.Counter(kind for kind, _ in why.values())))
    late = sum(bool(day and tl.is_day(str(ids[i].get("applied") or "")[:10]) and day > str(ids[i]["applied"])[:10])
               for i, (_, day) in why.items())
    print(f"employer check dated after the job was sent: {late}")


def report(scorer, spec, rows, odd, roles, sieved=None):
    came = collections.Counter(r[3] for r in rows)
    print(f"fitbench {scorer}, folds {spec}: {len(rows)} jobs with "
          + {"replay": "a stored fit", "stored": "a fit check's grade", "fitscore": "a kept ad text"}[scorer]
          + "; answered "
          f"{came['accepted'] + came['rejected']} (accepted {came['accepted']}), withdrawn {came['withdrawn']}, "
          f"closed {came['closed']}, no answer {came['no answer']}, waiting {came['waiting']}")
    rules = collections.Counter(r[5] for r in rows)
    rules[OUTLIERS[3]] = roles
    print("outliers (rules fixed 18 Dec 2026): " + ", ".join(f"{name} {rules[name]}" for name in OUTLIERS))
    if odd:  # before any measure: a run whose every row failed still says so
        print(f"rows of another shape: {sum(odd.values())} ("
              + ", ".join(f"{kind} {n}" for kind, n in sorted(odd.items())) + ")")
    if not rows:
        return
    paired = [r for r in rows if r[0] in ORDER and r[1] in ORDER]  # fitscore: the jobs a fit check graded
    if scorer != "stored":  # the stored scorer's grade is the stored one
        same = sum(r[0] == r[1] for r in paired)
        value = evaluate.krippendorff([[evaluate.RANKS[r[0]], evaluate.RANKS[r[1]]] for r in paired])
        print(f"the stored grade again {same} of {len(paired)}, alpha "
              + (f"{value:.3f}" if value is not None else "untested (all one grade)"))
        table = collections.Counter((r[0], r[1]) for r in paired)
        for was in ORDER:
            got = [f"{now} {table[(was, now)]}" for now in ORDER if table[(was, now)]]
            if got:
                print(f"stored {was}: " + ", ".join(got))
    kept = [r for r in rows if not r[5]]
    print("grade | jobs | answered | accepted | no answer | rate (outliers out)")
    per = {g: collections.Counter(r[3] for r in kept if r[1] == g) for g in ORDER + (UNKNOWN,)}
    for g in ORDER + (UNKNOWN,):
        if any(r[1] == g for r in kept):
            c, answered = per[g], per[g]["accepted"] + per[g]["rejected"]
            rate = f"{100 * c['accepted'] / answered:.0f}%" if answered else "-"
            print(f"{g} | {sum(r[1] == g for r in kept)} | {answered} | {c['accepted']} | {c['no answer']} | {rate}")
    parts = []
    for silent in (False, True):  # the answered alone, then no answer counted as rejected
        trend_rows = [(evaluate.SCORES[g], per[g]["accepted"] + per[g]["rejected"] + silent * per[g]["no answer"],
                       per[g]["accepted"]) for g in evaluate.SCORES]
        got, n = evaluate.trend(trend_rows), sum(n for _, n, _ in trend_rows)
        parts.append(f"z {got[0]:.2f}, p {got[1]:.2g} ({n})" if got else f"untested ({n})")
    print(f"trend over the grades: {parts[0]}; no answer as rejected: {parts[1]}")
    accepted = [r for r in kept if r[3] == "accepted"]
    lost = sum(r[1] == UNKNOWN for r in accepted)
    print(f"guard: accepted below normal {sum(r[1] in ORDER and r[1] not in GOOD for r in accepted)} of "
          f"{len(accepted)} (stored grades {sum(r[0] in ORDER and r[0] not in GOOD for r in accepted)}"
          + (f", ungraded {sum(r[0] not in ORDER for r in accepted)}" if scorer == "fitscore" else "")
          + (f"; unknown {lost}" if lost else "") + ")")
    parts = []
    for losers in (("rejected",), ("rejected", "no answer")):
        got = auc([r[2] for r in accepted if r[2] is not None],
                  [r[2] for r in kept if r[3] in losers and r[2] is not None])
        parts.append(f"{got[0]:.2f} (95% {got[1]:.2f}-{got[2]:.2f})" if got else "untested")
    print(f"AUC of the score, accepted against rejected: {parts[0]}; no answer as rejected: {parts[1]}")
    if sieved:  # 0.119.0: fitscore's own order, on the jobs the filter passed; the filter's stops, graded skip, apart
        alone, filtered = sieved
        pos = [x for came, x in alone if came == "accepted" and x is not None]
        neg = [x for came, x in alone if came == "rejected" and x is not None]
        got = auc(pos, neg)
        print("fitscore alone (jobs the filter passed): AUC "
              + (f"{got[0]:.2f} (95% {got[1]:.2f}-{got[2]:.2f})" if got else "untested")
              + f", accepted {len(pos)}, rejected {len(neg)}")
        print(f"filter stops graded skip: accepted {sum(came == 'accepted' and bool(x) for came, x in filtered)}, "
              f"rejected {sum(came == 'rejected' and bool(x) for came, x in filtered)}")
        print(spread([x for _, x in alone if x is not None], pos, neg))
    targets(kept, "")
    answered = [r for r in kept if r[3] in ("accepted", "rejected") and r[1] in ORDER]
    got = tau_test([LEVEL[r[1]] for r in answered], [r[4] for r in answered])
    print("depth against the grade: " + (f"tau-b {got[0]:.2f}, p {got[1]:.2g}" if got else "untested")
          + f" ({len(answered)} answered)")
    if rules[OUTLIERS[4]]:
        targets([r for r in rows if r[5] in ("", OUTLIERS[4])], " (O5 off)")


def words(text):
    """The words of a text, two letters or more, as jsenv.plain reads them. Example: "5+ years of Java" -> {"years",
    "of", "java"}."""
    return set(re.findall(r"\w{2,}", jsenv.plain(str(text or ""))))


def found(stored, parsed):
    """The parsed row holding the most of a stored row's words, MATCH of them or more; None for none. Example: "Java,
    5 years" in "5+ years of experience with Java" -> that row."""
    want, best, share = words(stored.get("text")), None, 0.0
    for row in parsed if want else ():
        got = len(want & words(row["text"])) / len(want)
        if got > share:
            best, share = row, got
    return best if share >= MATCH else None


def parse(env, spec):
    folds, st = folds_of(spec), jobstore.open(env)
    n, odd, scanned = collections.Counter(), collections.Counter(), {}
    for job in st.jobs("all"):
        try:  # the record's values, read and checked first: a fault past here is the parser's, and traces
            if fold(job.get("id")) not in folds:
                continue
            prep = st.held_prep(job, True) or {}
            stored = [{"text": str(r["text"]), "place": r["place"], "years": int(float(r.get("years_asked") or 0))}
                      for r in prep.get("requirements") or []
                      if isinstance(r, dict) and r.get("place") in PLACES and str(r.get("text") or "").strip()]
        except (AttributeError, TypeError, ValueError) as problem:  # counted by its kind, never shown
            odd[type(problem).__name__] += 1
            continue
        if not stored:
            continue
        path = fetch_jd.kept_text(env, job.get("id"), job, st.layout, scanned)
        if not path:
            n["no text"] += 1
            continue
        parsed = [r for r in fitparse.parse(fetch_jd.body(path), str(job.get("title") or "")) if r["place"] != "title"]
        got = [(r, found(r, parsed)) for r in stored]
        n.update({"jobs": 1, "stored": len(stored), "parsed": len(parsed),
                  "found": sum(p is not None for _, p in got), "every found": all(p is not None for _, p in got),
                  "parsed found": sum(any(found(r, [p]) for r in stored) for p in parsed),
                  "no term": sum(not fitparse.terms(r["text"]) and not fitparse.domains(r["text"]) for r in stored)})
        for r, p in got:
            if p is not None:
                n.update({r["place"]: 1, r["place"] + " same": p["place"] == r["place"],
                          "years same": r["place"] == "must_years" and r["years"] == p["years_asked"]})
    print(f"fitparse against the stored rows, folds {spec}: {n['jobs']} jobs with stored rows and a kept text (no "
          f"text {n['no text']}); rows stored {n['stored']}, parsed {n['parsed']}")
    if odd:
        print(f"rows of another shape: {sum(odd.values())} ("
              + ", ".join(f"{kind} {k}" for kind, k in sorted(odd.items())) + ")")
    if not n["jobs"]:
        return

    def share(k, of):
        return f"{k} of {of}" + (f" ({100 * k / of:.0f}%)" if of else "")
    print(f"found {share(n['found'], n['stored'])} stored rows; parsed rows that find one "
          f"{share(n['parsed found'], n['parsed'])}; jobs with every row found {share(n['every found'], n['jobs'])}")
    print("place the same, of the rows found: " + "; ".join(f"{place} {share(n[place + ' same'], n[place])}"
                                                           for place in PLACES))
    print(f"years the same, of the must_years rows found: {share(n['years same'], n['must_years'])}")
    print(f"stored rows naming no term or domain of the lexicon: {share(n['no term'], n['stored'])}")



def spread(scores, pos, neg):
    """fitscore's spread line (0.124.0): the scores, the distinct ones, the count per band, and the accepted x
    rejected pairs tied. Example: spread([100, 100, 70], [100], [100, 70]) -> "fitscore spread: 3 scores, 2 distinct;
    100: 2, 80-99: 0, 65-79: 1, 50-64: 0, under 50: 0; accepted x rejected pairs tied 1 of 2 (50%)"."""
    bands = collections.Counter(next(name for low, name in BANDS if x >= low) for x in scores)
    ties, pairs = sum(a == b for a in pos for b in neg), len(pos) * len(neg)
    return (f"fitscore spread: {len(scores)} scores, {len(set(scores))} distinct; "
            + ", ".join(f"{name}: {bands[name]}" for _, name in BANDS)
            + f"; accepted x rejected pairs tied {ties} of {pairs}" + (f" ({100 * ties / pairs:.0f}%)" if pairs else ""))


def kappa(pairs):
    """Cohen's kappa of (a, b) pairs; None when the chance agreement is 1 (one value on both sides) or no pairs.
    Example: kappa([("x", "x"), ("y", "y")]) -> 1.0."""
    if not pairs:
        return None
    n = len(pairs)
    seen = sum(a == b for a, b in pairs) / n
    left, right = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    chance = sum(left[k] * right[k] for k in left) / (n * n)
    return None if chance >= 1 else (seen - chance) / (1 - chance)


def levels(env, spec):
    folds, st = folds_of(spec), jobstore.open(env)
    held = fitscore.Held(env, careerlib.record(env))
    n, odd, scanned, table = collections.Counter(), collections.Counter(), {}, collections.Counter()
    missed, family = collections.Counter(), 0
    for job in st.jobs("all"):
        try:  # the record's values, read and checked first, as parse does
            if fold(job.get("id")) not in folds:
                continue
            prep = st.held_prep(job, True) or {}
            stored = [{"text": str(r["text"]), "place": r["place"], "level": r["level"]}
                      for r in prep.get("requirements") or []
                      if isinstance(r, dict) and r.get("place") in ("title",) + PLACES and r.get("level") in LEVELS
                      and str(r.get("text") or "").strip()]
        except (AttributeError, TypeError, ValueError) as problem:  # counted by its kind, never shown
            odd[type(problem).__name__] += 1
            continue
        if not stored:
            continue
        path = fetch_jd.kept_text(env, job.get("id"), job, st.layout, scanned)
        if not path:
            n["no text"] += 1
            continue
        parsed = fitparse.parse(fetch_jd.body(path), str(job.get("title") or ""))
        n.update({"jobs": 1, "stored": len(stored)})
        for r in stored:
            titles = [p for p in parsed if p["place"] == "title"]
            p = titles[0] if r["place"] == "title" and titles else found(r, [p for p in parsed if p["place"] != "title"])
            if p is None:
                continue
            n["found"] += 1
            got = held.level(p)
            mine = got[0] if got else "none"
            table[(r["level"], mine)] += 1
            if not fitparse.terms(r["text"]) and not fitparse.domains(r["text"]) and r["level"] != "absent":
                n["held no term"] += 1
            if r["level"] != "absent" and mine == "absent":
                missed.update(p["terms"] or ["(a domain or language)"])
            if mine == "adjacent" and r["level"] == "absent" and not any(t in held.years for t in p["terms"]):
                family += 1
    judged = [(a, b) for (a, b), k in table.items() for _ in range(k) if b != "none"]
    print(f"fitscore levels against the stored rows, folds {spec}: {n['jobs']} jobs with stored levels and a kept "
          f"text (no text {n['no text']}); rows stored {n['stored']}, found {n['found']}, judged {len(judged)}")
    if odd:
        print(f"rows of another shape: {sum(odd.values())} ("
              + ", ".join(f"{kind} {k}" for kind, k in sorted(odd.items())) + ")")
    if not n["found"]:
        return
    print("stored | " + " | ".join(LEVELS + ("none",)))
    for was in LEVELS:
        print(f"{was} | " + " | ".join(str(table[(was, now)]) for now in LEVELS + ("none",)))
    same, value = sum(a == b for a, b in judged), kappa(judged)
    print(f"the same {same} of {len(judged)}" + (f" ({100 * same / len(judged):.0f}%)" if judged else "")
          + ", kappa " + (f"{value:.2f}" if value is not None else "untested"))
    print("held by the fit check, absent by fitscore, by term: "
          + (", ".join(f"{t} {k}" for t, k in sorted(missed.items(), key=lambda x: (-x[1], x[0]))[:15]) or "none"))
    print(f"adjacent by a family alone, absent by the fit check: {family}")
    print(f"held by the fit check, naming no term or domain of the lexicon: {n['held no term']}")


def main():
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args, explicit, opts = sys.argv[1:], None, {"--scorer": "replay", "--settings": None, "--folds": None,
                                                "--split": None}
    for key in ("--env", *opts):
        while key in args:
            i = args.index(key)
            if i + 1 >= len(args):
                sys.exit(f"{key} takes a value: " + cli.usage(__doc__, __file__))
            if key == "--env":
                explicit = args[i + 1]
            else:
                opts[key] = args[i + 1]
            del args[i:i + 2]
    if args not in (["run"], ["parse"], ["filter"], ["levels"]) or args != ["run"] and (opts["--scorer"] != "replay"
                                                                         or opts["--settings"]):
        sys.exit(cli.usage(__doc__, __file__))
    if opts["--split"] and (args != ["filter"] or not DAY.fullmatch(opts["--split"])):
        sys.exit(cli.usage(__doc__, __file__))
    opts["--folds"] = opts["--folds"] or ("all" if args == ["filter"] else "1-4")
    if opts["--scorer"] not in SCORERS:
        sys.exit(f"--scorer takes {', '.join(SCORERS)}, not {opts['--scorer']}")
    if opts["--settings"] and not os.path.isfile(opts["--settings"]):
        sys.exit(f"--settings: no file {opts['--settings']}")
    folds_of(opts["--folds"])  # a wrong value ends the run before any record is read
    env = jsenv.load(explicit, __file__)
    if args == ["parse"]:
        parse(env, opts["--folds"])
    elif args == ["levels"]:
        levels(env, opts["--folds"])
    elif args == ["filter"]:
        sieve_all(env, opts["--folds"], datetime.date.today().isoformat(), opts["--split"])
    else:
        run(env, opts["--scorer"], opts["--settings"], opts["--folds"], datetime.date.today().isoformat())


if __name__ == "__main__":
    main()
