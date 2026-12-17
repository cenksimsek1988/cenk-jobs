"""How many tokens the job search used, from this computer's Claude Code transcripts of the main folder: per run and
kind of agent, and per session, tool, script and step. Numbers and the names of tools and scripts only: it never
prints or keeps the text of a message, a call or a result, and sends nothing.

python -I token_report.py [--days 14] [--json <file>]
    one line per run in the usage log (its variant, minutes, W of the main session and of its agents, good-fit jobs
    once counted, W per good-fit job), then one line per agent kind (count, W per agent, model).
python -I token_report.py --by session [--days 3] [--title "<text>"]
    one line per session, by W, the first 20, then a total: session <first 8 of its file name> | <title or -> |
    <model> | requests <n> | start <k> | max <k> | W <M> | read <chars> | typed <chars>. requests: its assistant
    messages; start: the first one's context (input, cache read and cache write); max: the largest; read: the
    characters of its tool results; typed: the characters of its tool calls' input.
python -I token_report.py --by tool [--days 3] [--session <8 chars>] [--title "<text>"]
    tool <name> | calls <n> | read <chars> | typed <chars>, by read + typed; then, for the shell tools, script
    <name>.py | calls <n> | read <chars>: the first <name>.py in the command; "(inline python)" when it names none
    and holds python with -c or a heredoc; else "(other)". Example: "script track.py | calls 12 | read 4310".
    These are the sessions' own calls; their agents' calls follow as agent-tool <name> | calls | read | typed.
python -I token_report.py --by step [--days 3]
    per finished run a line "run <its start>", then per step row of the usage log: step <name> | <minutes> min |
    requests <n> | main <W> | agents <W>. A step runs from its "started" row, else from the row before it, to its
    own row. Example: "step search | 14 min | requests 61 | main 912k W | agents 1480k W".
python -I token_report.py --by agent [--days 7]
    agent <kind> | count <n> | W <k> each | requests <n> each | start <k> | read <chars> each | <models>.
--title and --session narrow --by session, --by tool and what --json and --compare hold of them.
A message or a call that stands in two transcripts (a forked session copies its history) is counted once: in the
file of the session that wrote it (its lines carry that session's id), else in the first file by name.
--json <file>: every number above as one JSON file, with no session title: for a person who wants to share them
with the plugin's developer. --compare <older json>: before, after and difference per tool and per agent kind.
Example: "tool Write | calls 9 -> 2 (-7) | read 180 -> 40 (-140) | typed 24000 -> 900 (-23100)".
W: one fresh input token of the largest model, weighted by cost: cache write 1.25, cache read 0.1, output 5; model
price Opus 1, Sonnet 0.6, Haiku 0.2 (a comparison scale, not a bill).
Transcripts: <CLAUDE_CONFIG_DIR, else ~/.claude>/projects/<the main folder's path with every sign other than a
letter or digit as "-">/. Agents: <session>/subagents/**/agent-*.jsonl, their kind from the agent's meta file.
Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import datetime
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jsenv  # noqa: E402
import recordlib  # noqa: E402
from variants import runs, usage_rows  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

PRICE = (("haiku", 0.2), ("sonnet", 0.6))
CONTEXT = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
SHELLS = ("Bash", "PowerShell")  # the tools whose command may name a plugin script
SCRIPT = re.compile(r"([A-Za-z0-9_]+)\.py\b")
INLINE, INLINE_C = re.compile(r"\bpython[0-9.]*\b"), re.compile(r"\s-c\s")
BY = ("session", "tool", "step", "agent")


def price(model):
    return next((p for name, p in PRICE if name in (model or "")), 1.0)


def weight(usage, model):
    u = usage
    return price(model) * ((u.get("input_tokens") or 0) + 1.25 * (u.get("cache_creation_input_tokens") or 0)
                           + 0.1 * (u.get("cache_read_input_tokens") or 0) + 5 * (u.get("output_tokens") or 0))


def context_of(usage):
    """The context a message was answered in: its input, cache read and cache write tokens."""
    return sum(usage.get(k) or 0 for k in CONTEXT)


def messages(path, counted=None):
    """[(time, model, usage)] of a transcript's assistant messages, the last copy of each message id. counted: a
    set of message ids other files already gave (a forked session copies its history): those are left out, and
    this file's are added."""
    seen = {}
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            if '"assistant"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message") or {} if d.get("type") == "assistant" else {}
            if m.get("usage") and m.get("id"):
                seen[m["id"]] = (d.get("timestamp") or "", m.get("model") or "", m["usage"])
    if counted is not None:
        seen = {i: x for i, x in seen.items() if i not in counted}
        counted.update(seen)
    return list(seen.values())


def result_chars(content):
    """The characters of a tool result: a text, or a list of blocks whose text counts."""
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(str(b.get("text") or "")) if isinstance(b, dict) else len(str(b)) for b in content)
    return 0


def script_of(command):
    """What a shell command runs, as a name: the first <name>.py in it; "(inline python)" when it names none and
    holds python with -c or a heredoc; else "(other)". Example: "python -I scripts/track.py list" -> "track.py"."""
    found = SCRIPT.search(command)
    if found:
        return found.group(1) + ".py"
    return "(inline python)" if INLINE.search(command) and ("<<" in command or INLINE_C.search(command)) else "(other)"


def scan(path, session=True):
    """One transcript as numbers: {messages: {message id: (time, model, usage)}, title, calls: {call id: (time,
    tool name, characters of its input, script)}, results: {call id: characters}, copied: (message ids, call ids)}.
    A call is a tool_use block of an assistant line, a result a tool_result block of a user line; a line of another
    type that repeats them is not counted. script: script_of() of a shell tool's command; "" for every other tool.
    copied: in a session's file, the ids on lines that carry another session's id: a forked session keeps its
    parent's lines under the parent's id (session=False for an agent's file, whose lines carry its session's id).
    No text is kept."""
    seen, calls, results, title = {}, {}, {}, ""
    stem, copied = os.path.basename(path)[:-6], (set(), set())
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            if '"assistant"' not in line and '"tool_result"' not in line and '"custom-title"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            kind = d.get("type")
            if kind == "custom-title":
                title = str(d.get("customTitle") or title)
                continue
            m = d.get("message") if isinstance(d.get("message"), dict) else {}
            blocks = [b for b in m.get("content") or [] if isinstance(b, dict)] \
                if isinstance(m.get("content"), list) else []
            at = d.get("timestamp") or ""
            copy = session and bool(d.get("sessionId")) and d["sessionId"] != stem
            if kind == "assistant":
                if m.get("usage") and m.get("id"):
                    seen[m["id"]] = (at, m.get("model") or "", m["usage"])
                    if copy:
                        copied[0].add(m["id"])
                for b in blocks:
                    if b.get("type") == "tool_use" and b.get("id"):
                        name, given = str(b.get("name") or ""), b.get("input")
                        script = ""
                        if name in SHELLS:
                            script = script_of(str(given.get("command") or "") if isinstance(given, dict) else "")
                        calls[b["id"]] = (at, name, len(json.dumps(given, ensure_ascii=False)), script)
                        if copy:
                            copied[1].add(b["id"])
            elif kind == "user":
                for b in blocks:
                    if b.get("type") == "tool_result" and b.get("tool_use_id"):
                        results[b["tool_use_id"]] = result_chars(b.get("content"))
    return {"messages": seen, "title": title, "calls": calls, "results": results, "copied": copied}


def own(scans):
    """{path: its scan, holding only what that file counts}: a message or a call that stands in several files (a
    forked session copies its history) counts once, in the file that wrote it; when that file is gone, or no line
    says who wrote it, in the first file by name that holds it."""
    ids, calls, out = set(), set(), {}
    for copies in (False, True):  # first what each file wrote itself, then the copies nobody claimed
        for path in sorted(scans):
            found = scans[path]
            row = out.setdefault(path, dict(found, messages={}, calls={}))
            for kind, done, marked in (("messages", ids, found["copied"][0]), ("calls", calls, found["copied"][1])):
                mine = {i: x for i, x in found[kind].items() if (i in marked) == copies and i not in done}
                done.update(mine)
                row[kind].update(mine)
    return out


def local(t):
    try:
        return datetime.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    except ValueError:
        return None


projects_dir = recordlib.projects_dir  # this main folder's transcripts folder (one place: recordlib)


def numbers(found, since):
    """A scanned transcript's numbers from `since` on: requests, start and max context, W, its most used model and
    its first message's, the characters read and typed, and per tool [calls, read, typed] and per script [calls,
    read]."""
    ms = sorted((x for x in found["messages"].values() if (local(x[0]) or since) >= since), key=lambda x: x[0])
    tools, scripts = {}, {}
    for call, (at, name, typed, script) in found["calls"].items():
        if (local(at) or since) < since:
            continue
        read = found["results"].get(call, 0)
        row = tools.setdefault(name, [0, 0, 0])
        row[0], row[1], row[2] = row[0] + 1, row[1] + read, row[2] + typed
        if script:
            row = scripts.setdefault(script, [0, 0])
            row[0], row[1] = row[0] + 1, row[1] + read
    models = collections.Counter(re.sub(r"^claude-", "", m) for _, m, _ in ms)
    return {"requests": len(ms), "start": context_of(ms[0][2]) if ms else 0,
            "max": max((context_of(u) for _, _, u in ms), default=0),
            "w": round(sum(weight(u, m) for _, m, u in ms)), "model": models.most_common(1)[0][0] if models else "",
            "first_model": re.sub(r"^claude-", "", ms[0][1]) if ms else "",
            "read": sum(r[1] for r in tools.values()), "typed": sum(r[2] for r in tools.values()),
            "tools": tools, "scripts": scripts}


def steps_of(rows, since, main_msgs, agent_msgs):
    """[{run, step, minutes, requests, main_w, agents_w}] for each step row of each finished run that ended in the
    window. A step's time runs from its own "started" row, else from the row before it, to its own row."""
    out = []
    for start, end, _ in runs(rows):
        s, e = local(start), local(end)
        if not s or not e or e < since:
            continue
        before, opened = s, {}
        for r in rows:
            at = local(str(r.get("time") or ""))
            if at is None or not s < at <= e or r.get("step") in (None, "run"):
                continue
            if r.get("result") == "started":
                opened[r["step"]] = at
            else:
                begin = opened.pop(r["step"], before)
                inside = lambda t: (lambda x: x is not None and begin <= x <= at)(local(t))  # noqa: E731
                out.append({"run": start[:16], "step": r["step"],
                            "minutes": round((at - begin).total_seconds() / 60),
                            "requests": sum(1 for t, _, _ in main_msgs if inside(t)),
                            "main_w": round(sum(weight(u, m) for t, m, u in main_msgs if inside(t))),
                            "agents_w": round(sum(weight(u, m) for t, m, u in agent_msgs if inside(t)))})
            before = at
    return out


def compare(older, out):
    """Before, after and difference per tool and per agent kind; a name in one file only counts 0 in the other."""
    def line(label, name, pairs):
        diff = lambda a, b: "0" if a == b else f"{b - a:+d}"  # noqa: E731
        print(f"{label} {name} | " + " | ".join(f"{what} {a} -> {b} ({diff(a, b)})" for what, a, b in pairs))
    chars = (("calls", "calls"), ("read", "read"), ("typed", "typed"))
    for key, label, fields in (("tools", "tool", chars), ("agent_tools", "agent-tool", chars),
                               ("agents", "agent", (("count", "count"), ("W each", "w_per_agent"),
                                                    ("requests each", "requests_each")))):
        ident = "kind" if key == "agents" else "name"
        was = {r.get(ident): r for r in older.get(key) or []}
        now = {r.get(ident): r for r in out[key]}
        for name in sorted(set(was) | set(now)):
            line(label, name, [(what, int((was.get(name) or {}).get(f) or 0), int((now.get(name) or {}).get(f) or 0))
                               for what, f in fields])


def main():
    args = sys.argv[1:]
    opts = {}
    for flag in ("--env", "--days", "--json", "--by", "--title", "--session", "--compare"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    days = opts.get("--days") or "14"
    if args or opts.get("--by", "session") not in BY or not (days.isdecimal() and days.isascii()):
        sys.exit(cli.usage(__doc__, __file__))
    days = int(days)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(opts.get("--env"), __file__)
    since = datetime.datetime.now() - datetime.timedelta(days=days)
    folder = projects_dir(env)
    if not os.path.isdir(folder):
        sys.exit(f"no transcripts for this main folder on this computer ({folder})")
    older = None
    if opts.get("--compare"):
        try:
            with open(opts["--compare"], encoding="utf-8-sig") as fh:
                older = json.load(fh)
        except (OSError, ValueError) as problem:
            sys.exit(f"--compare: {opts['--compare']} is not a readable --json file: {problem}")
    main_msgs, agent_msgs, kinds, sessions = [], [], collections.defaultdict(list), []
    # A file last written before the window holds no message of it: never opened (a real folder held 1.8 GB).
    fresh = lambda p: datetime.datetime.fromtimestamp(os.path.getmtime(p)) >= since  # noqa: E731
    paths = glob.glob(os.path.join(folder, "*.jsonl"))
    agents_of = {p: [a for a in glob.glob(os.path.join(p[:-6], "subagents", "**", "agent-*.jsonl"), recursive=True)
                     if fresh(a)] for p in paths}
    paths = [p for p in paths if fresh(p) or agents_of[p]]
    scans = {p: scan(p) for p in paths}
    scans.update({a: scan(a, session=False) for found in agents_of.values() for a in found})
    scans = own(scans)  # a message or a call that two files hold counts in one of them
    for path in sorted(paths):
        found = scans[path]
        main_msgs += found["messages"].values()
        row = dict(numbers(found, since), id=os.path.basename(path)[:-6][:8], title=found["title"], agent_tools={})
        sessions.append(row)
        for a in agents_of[path]:
            kind = "workflow agent" if "workflows" in a.replace("\\", "/") else "agent"
            try:
                with open(a[:-6] + ".meta.json", encoding="utf-8-sig") as fh:
                    kind = json.load(fh).get("agentType") or kind
            except (OSError, ValueError):
                pass
            agent = scans[a]
            n = numbers(agent, since)
            agent_msgs += [x for x in agent["messages"].values() if (local(x[0]) or since) >= since]
            if n["requests"]:
                kinds[kind].append(n)
            for name, (calls, read, typed) in n["tools"].items():  # its agents' calls, beside the session's own
                kept_row = row["agent_tools"].setdefault(name, [0, 0, 0])
                kept_row[0], kept_row[1], kept_row[2] = kept_row[0] + calls, kept_row[1] + read, kept_row[2] + typed
    _, rows = usage_rows(env)
    good = {r.get("run"): r.get("good_fit") for r in rows if r.get("step") == "run-result"}
    by = opts.get("--by")
    quiet = bool(by or older is not None)  # a --by part or a comparison prints only itself
    out = {"runs": [], "agents": []}
    for start, end, variant in runs(rows):
        s, e = local(start), local(end)
        if not s or not e or e < since:
            continue
        inside = lambda t: (lambda x: x is not None and s <= x <= e)(local(t))  # noqa: E731
        mw = sum(weight(u, m) for t, m, u in main_msgs if inside(t))
        aw = sum(weight(u, m) for t, m, u in agent_msgs if inside(t))
        g = good.get(start)
        row = {"start": start[:16], "variant": variant, "minutes": round((e - s).total_seconds() / 60),
               "main_w": round(mw), "agents_w": round(aw), "good_fit": g,
               "w_per_good_fit": round((mw + aw) / g) if g else None}
        out["runs"].append(row)
        if not quiet:
            print(f"run {row['start']} {variant:10} {row['minutes']:4} min  main {mw/1e6:7.2f}M  agents "
                  f"{aw/1e6:6.2f}M  good-fit {g if g is not None else '-':>3}  per good-fit "
                  + (f"{row['w_per_good_fit']/1e6:6.2f}M W" if row["w_per_good_fit"]
                     else "     - (counted 7 days after the run)" if g is None else "     - (no good fit)"))
    for kind, lst in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        n, w = len(lst), sum(x["w"] for x in lst)
        models = collections.Counter(x["first_model"] for x in lst)
        row = {"kind": kind, "count": n, "w_per_agent": round(w / n), "models": dict(models),
               "requests_each": round(sum(x["requests"] for x in lst) / n),
               "start": round(sum(x["start"] for x in lst) / n), "read_each": round(sum(x["read"] for x in lst) / n)}
        out["agents"].append(row)
        if by == "agent":
            print(f"agent {kind} | count {n} | W {w/n/1e3:.0f}k each | requests {row['requests_each']} each | start "
                  f"{row['start']/1e3:.0f}k | read {row['read_each']} each | {dict(models)}")
        elif not quiet:
            print(f"agent {kind:28} {n:4}  {w/n/1e3:9.0f}k W each  {dict(models)}")
    total_main = sum(weight(u, m) for t, m, u in main_msgs if (local(t) or since) >= since)
    total_agents = sum(weight(u, m) for t, m, u in agent_msgs)
    if not quiet:
        print(f"last {days} days: main sessions {total_main/1e6:.1f}M W, agents {total_agents/1e6:.1f}M W")
    out["totals"] = {"days": days, "main_w": round(total_main), "agents_w": round(total_agents)}

    # Per session, tool and script: the sessions with a request in the window, narrowed by --title and --session.
    kept = [x for x in sessions if x["requests"] or x["tools"] or x["agent_tools"]]
    if opts.get("--title"):
        kept = [x for x in kept if jsenv.plain(opts["--title"]) in jsenv.plain(x["title"])]
    if opts.get("--session"):
        kept = [x for x in kept if x["id"].startswith(opts["--session"][:8])]
    kept.sort(key=lambda x: -x["w"])
    out["sessions"] = [{k: x[k] for k in ("id", "model", "requests", "start", "max", "w", "read", "typed")}
                       for x in kept]
    tools, scripts, agent_tools = {}, {}, {}
    for x in kept:
        for into, part in ((tools, x["tools"]), (agent_tools, x["agent_tools"])):
            for name, (calls, read, typed) in part.items():
                row = into.setdefault(name, [0, 0, 0])
                row[0], row[1], row[2] = row[0] + calls, row[1] + read, row[2] + typed
        for name, (calls, read) in x["scripts"].items():
            row = scripts.setdefault(name, [0, 0])
            row[0], row[1] = row[0] + calls, row[1] + read
    by_size = lambda kv: (-(kv[1][1] + kv[1][2]), kv[0])  # noqa: E731
    out["tools"] = [{"name": k, "calls": v[0], "read": v[1], "typed": v[2]}
                    for k, v in sorted(tools.items(), key=by_size)]
    out["agent_tools"] = [{"name": k, "calls": v[0], "read": v[1], "typed": v[2]}
                          for k, v in sorted(agent_tools.items(), key=by_size)]
    out["scripts"] = [{"name": k, "calls": v[0], "read": v[1]}
                      for k, v in sorted(scripts.items(), key=lambda kv: (-kv[1][1], kv[0]))]
    out["steps"] = steps_of(rows, since, main_msgs, agent_msgs)
    if by == "session":
        for x in kept[:20]:
            print(f"session {x['id']} | {x['title'] or '-'} | {x['model'] or '-'} | requests {x['requests']} | start "
                  f"{x['start']/1e3:.0f}k | max {x['max']/1e3:.0f}k | W {x['w']/1e6:.2f}M | read {x['read']} | "
                  f"typed {x['typed']}")
        print(f"total | sessions {len(kept)} | requests {sum(x['requests'] for x in kept)} | W "
              f"{sum(x['w'] for x in kept)/1e6:.2f}M | read {sum(x['read'] for x in kept)} | typed "
              f"{sum(x['typed'] for x in kept)}")
    elif by == "tool":
        for r in out["tools"]:
            print(f"tool {r['name']} | calls {r['calls']} | read {r['read']} | typed {r['typed']}")
        for r in out["scripts"]:
            print(f"script {r['name']} | calls {r['calls']} | read {r['read']}")
        for r in out["agent_tools"]:
            print(f"agent-tool {r['name']} | calls {r['calls']} | read {r['read']} | typed {r['typed']}")
    elif by == "step":
        shown = ""
        for r in out["steps"]:
            if r["run"] != shown:
                shown = r["run"]
                print(f"run {shown}")
            print(f"step {r['step']} | {r['minutes']} min | requests {r['requests']} | main "
                  f"{r['main_w']/1e3:.0f}k W | agents {r['agents_w']/1e3:.0f}k W")
    if older is not None:
        compare(older, out)
    if opts.get("--json"):
        try:
            recordlib.write_file(opts["--json"], json.dumps(out, indent=1))
        except OSError as problem:
            sys.exit(f"--json: {opts['--json']} was not written ({type(problem).__name__})")


if __name__ == "__main__":
    main()
