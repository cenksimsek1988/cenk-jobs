"""Employer replies as feedback for the fit check: one line per job in FEEDBACK_LOG (default
apply/reply-feedback.jsonl), read back as clues and compared with the fit scores. Scripts only: no model.

python -I feedback.py add <job id> invitation|rejection|silence [not_fit="<what did not fit>"]
    one line for the job: the date, the outcome, the CV variant, the role type (from the title), the fit's score,
    grade and reason (from the tracker), and what did not fit (from the reply and the posting). A job's newer line
    replaces its older one. Example: feedback.py add J12 rejection not_fit="payments domain; Kotlin main language"
    (not_fit at most 120 characters, the one key: else refused, 0.68.0)
python -I feedback.py silent [--days 14] [--add]
    submitted jobs with no reply line after that many days since the application; --add writes a silence line each.
    Another word: one line naming it, nothing written (0.101.0).
python -I feedback.py clues
    writes FIT_CLUES (default apply/fit-clues.md): replies by role type and by CV variant, and the recent
    rejections' not-fit lines. The fit check reads it as clues, never as a reason to skip a job.
python -I feedback.py analyse
    replies by score band (5 points) and by grade, and proposed FIT_SETTINGS grade changes; it changes nothing.
    Proposals: a band at or above "normal" with 5+ replies and no invitation -> raise "normal" past it; a band
    under "normal" with 5+ replies and an invitation rate at least the normal band's -> lower "normal" to it.
Add --env <job-search.env> anywhere to pick the env file. Exit 1 on bad arguments or an unknown job id.
"""
import collections
import datetime
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choices  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
import hiring  # noqa: E402
from trackerlib import capped, known_pairs  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

OUTCOMES = ("invitation", "rejection", "silence")
MIN_REPLIES = 5
# Role type from the title, first match wins (the 19 Nov reply analysis' groups).
ROLE_TYPES = (
    ("head-director", r"\b(head|director|vp|vice president)\b"),
    ("staff-principal", r"\b(staff|principal|distinguished)\b"),
    ("senior-em", r"\b(senior|group|sr\.?)\s+(engineering\s+)?manager\b|\bmanager\s+(ii|2|of managers)\b"),
    ("em", r"\bmanager\b"),
    ("architect", r"\barchitect\b"),
    ("team-tech-lead", r"\blead\b"),
    ("senior-ic", r"."),
)


def role_type(title):
    for name, pattern in ROLE_TYPES:
        if re.search(pattern, str(title or ""), re.I):
            return name
    return "senior-ic"


def log_path(env):
    return env.path("FEEDBACK_LOG") if env.get("FEEDBACK_LOG") else os.path.join(env.home, "apply",
                                                                                 "reply-feedback.jsonl")


_READ = {}  # the log's fingerprint, the lines it could not read and a byte that is no UTF-8, as read_log found them


def read_log(env):
    """{job id: line}, the newest line per job. A line that is no JSON, or no job's line (no job id or no known
    outcome), is kept as it is for the next write, never dropped. A byte that is no UTF-8 is read as U+FFFD for the
    counts, and write_log then refuses (0.101.0: the rewrite kept the U+FFFD for good)."""
    out, odd = {}, []
    path = log_path(env)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        raw = None
    except OSError as e:
        sys.exit(f"{path} is not readable ({type(e).__name__})")
    try:
        (raw or b"").decode("utf-8-sig")
        bad_byte = None
    except UnicodeDecodeError as problem:
        bad_byte = problem.start
    # Lines end at "\n" only: a company name may hold U+2028 or \x1c, which json.dumps writes as they are.
    for line in (raw or b"").decode("utf-8-sig", errors="replace").split("\n"):
        line = line.removesuffix("\r")
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if isinstance(row, dict) and isinstance(row.get("job"), str) and row["job"] \
                and row.get("outcome") in OUTCOMES:
            out[row["job"]] = row
        elif line.strip():
            odd.append(line)
    _READ[path] = (recordlib._sha(raw), odd, bad_byte)  # the bytes read above: a line appended after them moves it
    return out


def write_log(env, rows):
    """The log written whole through a tmp file and one replace; refused (STALE, exit 3) when it changed since
    read_log read it: another session's line is never lost."""
    path = log_path(env)
    base, odd, bad_byte = _READ.get(path, ("", [], None))
    if bad_byte is not None:
        sys.exit(f"{recordlib.shown(env, path)}: byte {bad_byte} is no UTF-8: save the file as UTF-8, then run it "
                 "again: nothing written")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with recordlib.locked(env, path):  # one writer from the check to the replace
        if recordlib.fingerprint(path) != base:
            recordlib.stale(env, path)
        recordlib.write_file(path, "".join(line + "\n" for line in odd) + "".join(
            json.dumps(row, ensure_ascii=False) + "\n"
            for row in sorted(rows.values(), key=lambda r: (str(r.get("date") or ""), r["job"]))))


def tracker_rows(env):
    """(the store, {job id: (company, the summary row)}): no job's detail or prep file is read here."""
    st = jobstore.open(env)
    return st, {j["id"]: (c.get("name", ""), j) for c, j in st.pairs("all") if j.get("id")}


def line_of(job_id, company, job, outcome, not_fit):
    prep = job.get("prep") or {}
    return {"date": datetime.date.today().isoformat(), "job": job_id, "company": company,
            "title": job.get("title") or prep.get("title") or "", "outcome": outcome,
            "variant": prep.get("variant") or job.get("variant") or "", "role_type": role_type(job.get("title")),
            "score": prep.get("score"), "grade": prep.get("grade") or job.get("grade") or "",
            "fit_reason": prep.get("reason") or "", "not_fit": not_fit, "applied": job.get("applied") or ""}


def add(env, rest):
    if len(rest) < 2 or rest[1] not in OUTCOMES:
        sys.exit("add takes <job id> invitation|rejection|silence [not_fit=\"...\"]")
    # The one key add takes; another is refused, and a not_fit over 120 characters too (0.68.0): nothing written.
    pairs = known_pairs(rest[2:], ("not_fit",), False, "feedback.py add")
    not_fit = capped("not_fit text", next((v for k, v in pairs if k == "not_fit"), ""), False)
    st, jobs = tracker_rows(env)
    if rest[0] not in jobs:
        sys.exit(f"{rest[0]}: not in the tracker")
    rows = read_log(env)
    company, row = jobs[rest[0]]
    rows[rest[0]] = line_of(rest[0], company, st.full(row), rest[1], not_fit)  # this job's files only
    write_log(env, rows)
    print(f"feedback {rest[0]}: {rest[1]} ({rows[rest[0]]['role_type']}, {rows[rest[0]]['variant'] or 'no variant'})")


def silent(env, rest):
    days = 14
    rest = list(rest)
    if "--days" in rest:
        i = rest.index("--days")
        if i + 1 >= len(rest) or not rest[i + 1].isdigit():
            sys.exit("--days takes a number")
        days = int(rest[i + 1])
        del rest[i:i + 2]
    unknown = [a for a in rest if a != "--add"]
    if unknown:  # 0.101.0: "--day 30 --add" wrote silence lines past 14 days
        sys.exit(f"silent: unknown argument {unknown[0]}: feedback.py --help silent: nothing written")
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    rows = read_log(env)
    st, jobs = tracker_rows(env)
    pipeline, scanned, today = st.pipeline("all"), {}, datetime.date.today().isoformat()

    def replied(job):
        """A reply recorded without a line here: an outcome, or a hiring step in PIPELINE or a step folder (hiring.py,
        0.110.0; a receipt mail or the No answer stage is none)."""
        came = hiring.of(env, st.layout, job, pipeline, today, scanned)
        return came is not None and came.label not in ("no answer", "waiting")
    # The summary row says sent and when; only those jobs' files are read.
    quiet = [(i, c, st.full(j)) for i, (c, j) in jobs.items()
             if j.get("status") == "submitted" and str(j.get("applied") or "9999") <= cutoff and i not in rows
             and not replied(j)]
    for i, c, j in quiet:
        print(f"{i} | {c} | {j.get('title', '')} | applied {j.get('applied')}")
        if "--add" in rest:
            rows[i] = line_of(i, c, j, "silence", "")
    if "--add" in rest and quiet:
        write_log(env, rows)
    print(f"silent past {days} days: {len(quiet)}" + (" (silence lines written)" if "--add" in rest and quiet else ""))


def counts(rows, key):
    table = collections.defaultdict(collections.Counter)
    for r in rows:
        name = r.get(key)
        table[name if isinstance(name, str) and name else "-"][r["outcome"]] += 1
    return table


def clues(env):
    rows = list(read_log(env).values())
    path = env.path("FIT_CLUES") if env.get("FIT_CLUES") else os.path.join(env.home, "apply", "fit-clues.md")
    out = [f"# Earlier replies ({len(rows)}), as clues for the fit check, never a reason to skip", ""]
    for key, label in (("role_type", "role type"), ("variant", "CV variant")):
        out.append(f"## By {label}: invitation / rejection / silence")
        for name, c in sorted(counts(rows, key).items(), key=lambda kv: -sum(kv[1].values())):
            out.append(f"- {name}: {c['invitation']} / {c['rejection']} / {c['silence']}")
        out.append("")
    recent = [r for r in sorted(rows, key=lambda r: str(r.get("date") or ""), reverse=True)
              if r["outcome"] == "rejection" and r.get("not_fit")][:20]
    out.append("## Recent rejections: what did not fit")
    out += [f"- {r.get('role_type') or role_type(r.get('title'))}, {r.get('variant') or 'no variant'}: {r['not_fit']}"
            for r in recent] or ["- none yet"]
    recordlib.write_file(path, "\n".join(out) + "\n")  # a tmp file and one replace: a kill leaves the old file
    print(f"{path}: {len(rows)} replies, {len(recent)} not-fit lines")


def rate(c):
    n = sum(c.values())
    return c["invitation"] / n if n else 0.0


def analyse(env):
    rows = [r for r in read_log(env).values() if isinstance(r.get("score"), (int, float))
            and not isinstance(r["score"], bool) and math.isfinite(r["score"])]
    bands = choices.fit_settings(env)["grades"]
    by_band = collections.defaultdict(collections.Counter)
    for r in rows:
        by_band[int(r["score"]) // 5 * 5][r["outcome"]] += 1
    print(f"replies with a score: {len(rows)}")
    print("band    | invitation | rejection | silence")
    for b in sorted(by_band, reverse=True):
        c = by_band[b]
        print(f"{b:3}-{b + 4:<3} | {c['invitation']:10} | {c['rejection']:9} | {c['silence']:7}")
    for g, c in sorted(counts(rows, "grade").items()):
        print(f"grade {g}: {c['invitation']} / {c['rejection']} / {c['silence']}")
    normal = collections.Counter()
    for b, c in by_band.items():
        if bands["normal"] <= b < bands["high"]:
            normal.update(c)
    proposals = []
    for b in sorted(by_band):
        c, n = by_band[b], sum(by_band[b].values())
        if n < MIN_REPLIES:
            continue
        if bands["normal"] <= b < bands["high"] and not c["invitation"]:
            proposals.append(f"raise normal from {bands['normal']} to {b + 5}: {n} replies at {b}-{b + 4}, no invitation")
        if b < bands["normal"] and sum(normal.values()) and rate(c) >= rate(normal) and c["invitation"]:
            proposals.append(f"lower normal from {bands['normal']} to {b}: {b}-{b + 4} invited {rate(c):.0%}, "
                             f"the normal band {rate(normal):.0%}")
    for p in proposals or ["no change proposed (too few replies or no clear band)"]:
        print("proposal: " + p)


def main():
    for stream in (sys.stdout, sys.stderr):  # a company outside cp1252 is printed as it is, never as "?"
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes a value")
        explicit = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("add", "silent", "clues", "analyse"):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(explicit, __file__)
    cmd, rest = args[0], args[1:]
    if cmd == "add":
        add(env, rest)
    elif cmd == "silent":
        silent(env, rest)
    elif cmd == "clues":
        clues(env)
    else:
        analyse(env)


if __name__ == "__main__":
    main()
