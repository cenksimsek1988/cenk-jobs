"""What the job search costs against a Claude plan, from the static table data/plan-costs.json and this computer's
transcripts. Numbers only: it never prints message text and sends nothing.

python -I cost.py table [<plan>]
    each step's W (low-high, its source) and its share of the plan's week; a steady week against the target share
    of a Pro week. Plan: pro | max5 | max20 (max counts as max5); default PLAN, else every plan. Shares print as
    "unknown" while pro_week_w is null (no calibration week yet).
python -I cost.py calibrate [<plan>]
    W per 1% of the 7-day limit, from the status line's log (PLAN_USAGE_LOG, written by statusline.py --log) and the
    W of every transcript on this computer in between; then the plan's week and Pro's week in W. Needs a rise of 5
    points or more within one reset period.
python -I cost.py context [--log]
    the main folder's coordinator session (0.98.0: its transcript by the id sessions.py stored on its record, the
    standing sessions' on their rows; without one, or with that file gone, 0.94.1: titled as the coordinator recorded
    by id, sessions.py set <id> role=coordinator; none recorded: "Job search coordinator"; the newest): its context
    and the day it
    started, then "hand off" when its context is over COORDINATOR_CONTEXT (default 200000 tokens), else "keep";
    0.94.0: by size alone (the coordinator and the standing sessions are kept for days). Then one line per standing
    session (titled "Job search · Mail", "Job search · Search", "Job search · Apply", a state prefix aside), "over"
    or "keep" by the same limit; a role with no transcript has no line. Example: "coordinator context 340k, started
    2026-11-06: hand off", "search context 120k, started 2026-12-10: keep".
    --log: also appends {"at", "session", "context"} to context-log.jsonl beside the usage log: the context after
    each piece of a run, by the transcript's own session id.
Add --env <job-search.env> anywhere to pick the env file. Exit 0; 1 when nothing can be read.
"""
import datetime
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jsenv  # noqa: E402
from token_report import local, messages, projects_dir, weight  # noqa: E402
from variants import usage_rows  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

TABLE = os.path.join(os.path.dirname(HERE), "data", "plan-costs.json")
TITLE = "Job search coordinator"
# 0.94.0: the standing sessions' titles (the coordinate skill names them), with a state prefix or none.
STANDING = {role: re.compile(rf"^(?:(?:You|Ready|Done) \u00b7 )?Job search \u00b7 {role.title()}$")
            for role in ("mail", "search", "apply")}
MIN_RISE = 5


def load_table():
    with open(TABLE, encoding="utf-8-sig") as fh:
        return json.load(fh)


def plan_of(name, plans):
    name = "max5" if name == "max" else name
    return name if name in plans else None


def mw(w):
    return f"{w / 1e6:.1f}M" if w >= 1e6 else f"{w / 1e3:.0f}k"


def share(low, high, week):
    return f"{100 * low / week:.1f}-{100 * high / week:.1f}% of a week" if week else "share unknown"


def table(env, plan):
    t = load_table()
    plans = t["plans"]
    chosen = [plan_of(plan, plans)] if plan_of(plan, plans) else list(plans)
    pro = t.get("pro_week_w")
    print(f"Pro week: {mw(pro) + ' W' if pro else 'unknown'} ({t.get('pro_week_source', '')})")
    for p in chosen:
        week = pro * plans[p] if pro else None
        print(f"{p}:")
        for step, (low, high, source) in t["steps"].items():
            print(f"  {step:17} {mw(low)}-{mw(high)} W  {share(low, high, week)}  ({source})")
        low = sum(n * t["steps"][s][0] for s, n in t["steady_week"].items())
        high = sum(n * t["steps"][s][1] for s, n in t["steady_week"].items())
        print(f"  steady week       {mw(low)}-{mw(high)} W  {share(low, high, week)}  "
              f"({', '.join(f'{n} {s}' for s, n in t['steady_week'].items())})")
    target = t["target"] * pro if pro else None
    print(f"target: a steady week within {round(100 * t['target'])}% of a Pro week"
          + (f" ({mw(target)} W)" if target else " (unknown until calibrated)"))


def log_rows(env):
    path = env.path("PLAN_USAGE_LOG") if env.get("PLAN_USAGE_LOG") else os.path.join(env.home, "apply",
                                                                                   "plan-usage-log.jsonl")
    rows = []
    try:
        # errors="replace": a byte that is no UTF-8 spoils its line alone, which is passed over (0.83.0: a traceback)
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                    rows.append((datetime.datetime.fromisoformat(r["at"]), float(r["seven_day"]),
                                 str(r.get("resets_at", ""))))
                except (ValueError, KeyError, TypeError):
                    continue
    except OSError:
        sys.exit(f"no status line log at {path}: statusline.py install prints the setting with --log")
    return path, rows


def all_weight(start, end):
    """W of every transcript on this computer (every project, agents included) between start and end; a message
    that stands in two files (a forked session copies its history) counts once."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    total, counted = 0.0, set()
    for path in sorted(glob.glob(os.path.join(base, "projects", "**", "*.jsonl"), recursive=True)):
        try:
            if datetime.datetime.fromtimestamp(os.path.getmtime(path)) < start:
                continue
        except OSError:
            continue
        for t, m, u in messages(path, counted):
            at = local(t)
            if at is not None and start <= at <= end:
                total += weight(u, m)
    return total


def calibrate(env, plan):
    t = load_table()
    path, rows = log_rows(env)
    periods = {}
    for at, pct, reset in rows:
        periods.setdefault(reset, []).append((at, pct))
    best = None
    for reset, pts in periods.items():
        pts.sort()
        rise = pts[-1][1] - pts[0][1]
        if rise >= MIN_RISE and (best is None or rise > best[2]):
            best = (pts[0][0], pts[-1][0], rise)
    if not best:
        print(f"not enough yet: {len(rows)} rows in {path}; needs a rise of {MIN_RISE} points in one reset period")
        return
    start, end, rise = best
    w = all_weight(start, end)
    per = w / rise
    print(f"W per 1% of the week: {mw(per)} ({mw(w)} W over {rise:.0f} points, {start:%Y-%m-%d %H:%M} to "
          f"{end:%Y-%m-%d %H:%M})")
    print(f"this plan's week: {mw(100 * per)} W. A low figure: use on other devices and claude.ai counts toward the "
          "plan but is not in these transcripts.")
    p = plan_of(plan, t["plans"])
    if p:
        print(f"Pro week: {mw(100 * per / t['plans'][p])} W (from {p}, a low figure), the value for pro_week_w "
              "in data/plan-costs.json")
    else:
        print("Pro week: name the plan (cost.py calibrate pro|max5|max20)")


def coordinator_title(env):
    """0.94.1: the title of the coordinator recorded by id (sessions.py set <id> role=coordinator; sync keeps its
    title), else TITLE. A record that cannot be read gives TITLE, with one line on stderr: the cost lines never stop
    on it."""
    from recordlib import read_json
    from sessions import record_path
    path, title = "", ""
    try:
        path = record_path(env)
        data = read_json(path)
        title = (data.get("coordinator") or {}).get("title") if isinstance(data, dict) else ""
    except FileNotFoundError:
        pass  # no sessions record yet: no coordinator recorded
    except (OSError, ValueError, AttributeError) as e:
        print(f"sessions record unreadable ({os.path.basename(path) or 'sessions'}: {type(e).__name__}): the "
              f"coordinator's title falls back to {TITLE!r}", file=sys.stderr)
    return title if isinstance(title, str) and title.strip() else TITLE


def stored_transcript(env, role=None):
    """0.98.0: the transcript id sessions.py stored: the recorded coordinator's, or with role the standing session's
    row; "" for none, or a record that cannot be read (the title scan is the fallback)."""
    from recordlib import read_json
    from sessions import TRANSCRIPT, record_path
    try:
        data = read_json(record_path(env))
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    if role is None:
        row = data.get("coordinator") if isinstance(data.get("coordinator"), dict) else {}
    else:
        row = next((s for s in data.get("sessions") or [] if isinstance(s, dict) and s.get("role") == role), {})
    tid = row.get("transcript") or ""
    return tid if isinstance(tid, str) and TRANSCRIPT.fullmatch(tid) else ""


def coordinator(env, titled=None, role=None):
    """The main folder's coordinator transcript, read once, as (its path, the time of its first line, its last
    request's usage, the W of each of its requests in the file's order): 0.98.0, the file of the id sessions.py
    stored (stored_transcript; role: a standing session's row), else the newest one titled as the recorded
    coordinator (coordinator_title, 0.94.1). None when neither is found. run.py turn reads the same pass: the context
    line and a call's cost from one read. titled (0.94.0): another title test, a compiled pattern (a standing
    session's)."""
    wanted = None if titled else coordinator_title(env)
    folder = projects_dir(env)
    tid = stored_transcript(env, role if titled else None)
    own = os.path.join(folder, f"{tid}.jsonl") if tid else ""
    paths = sorted(glob.glob(os.path.join(folder, "*.jsonl")), key=os.path.getmtime, reverse=True)
    if own and os.path.isfile(own):  # first; one that cannot be read leaves the title scan
        paths = [own] + [p for p in paths if p != own]
    for path in paths:
        title, first, last, weights = "", None, None, {}
        try:
            fh = open(path, encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"custom-title"' not in line and '"assistant"' not in line and first is not None:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if first is None and d.get("timestamp"):
                    first = local(d["timestamp"])
                if d.get("type") == "custom-title":
                    title = d.get("customTitle") or title
                m = (d.get("message") or {}) if d.get("type") == "assistant" else {}
                if m.get("usage"):
                    last = m["usage"]
                    try:  # as token_report.py counts: a message with an id, its last copy, at its first one's place
                        if m.get("id"):
                            weights[m["id"]] = weight(last, m.get("model") or "")
                    except (AttributeError, TypeError):  # a usage that is no numbers: the context line needs no W
                        pass
        if path == own or (titled.match(title) if titled else title == wanted):
            return path, first, last, list(weights.values())
    return None


def verdict(env, first, last):
    """(the context of a transcript's last request in tokens, "hand off" when that context is over
    COORDINATOR_CONTEXT, else "keep"). 0.94.0: by size alone; first is kept for the callers' started line."""
    ctx = sum((last or {}).get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                 "cache_creation_input_tokens"))
    try:
        limit = int(env.get("COORDINATOR_CONTEXT") or 200000)
    except ValueError:
        print(f"COORDINATOR_CONTEXT={env.get('COORDINATOR_CONTEXT')} is not a number: using 200000",
              file=sys.stderr)
        limit = 200000
    return ctx, "hand off" if ctx > limit else "keep"


def context(env, log=False):
    found = coordinator(env)
    if found is None:
        sys.exit(f"no session titled {coordinator_title(env)!r} in {projects_dir(env)}")
    path, first, last, _ = found
    ctx, word = verdict(env, first, last)
    print(f"coordinator context {ctx // 1000}k, started {first.date() if first else 'unknown'}: {word}")
    for role, titled in STANDING.items():  # 0.94.0: the standing sessions, by the same limit
        found = coordinator(env, titled, role)
        if found is None:
            continue  # no standing session of that role on this computer: no line
        _, first_, last_, _ = found
        size, said = verdict(env, first_, last_)
        print(f"{role} context {size // 1000}k, started {first_.date() if first_ else 'unknown'}: "
              f"{'over' if said == 'hand off' else 'keep'}")
    if log:
        row = {"at": datetime.datetime.now().replace(microsecond=0).isoformat(),
               "session": os.path.basename(path)[:-6], "context": ctx}
        kept = os.path.join(os.path.dirname(usage_rows(env)[0]), "context-log.jsonl")
        try:
            with open(kept, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row) + "\n")
        except OSError as problem:  # the line above is the answer; the log is only kept beside it
            print(f"context-log: cannot append to {kept}: {problem}; context not kept", file=sys.stderr)


def main():
    sys.stdout.reconfigure(errors="replace")
    args = sys.argv[1:]
    explicit = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes a value")
        explicit = args[i + 1]
        del args[i:i + 2]
    log = "--log" in args
    args = [a for a in args if a != "--log"]
    if not args or args[0] not in ("table", "calibrate", "context") or len(args) > 2 or (log and args[0] != "context"):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(explicit, __file__)
    plan = args[1] if len(args) > 1 else (env.get("PLAN") or "")
    if args[0] == "table":
        table(env, plan)
    elif args[0] == "calibrate":
        calibrate(env, plan)
    else:
        context(env, log)


if __name__ == "__main__":
    main()
