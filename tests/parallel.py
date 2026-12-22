"""Runs tests/run.sh's sections side by side: the same checks as `sh tests/run.sh` (0.117.0).
A part is run.sh's header (through its first safety check), the sections the DEPS rows add for it, a run of
sections in run.sh's order and run.sh's closing lines (the count line). Each part runs with sh in its own
throwaway folder, which the header makes. A section starts at a "# --- 0.NN.N" or "# 0.NNN.N" line outside a
heredoc; the lines between the header and the first such line are the first section.
Usage: python -I tests/parallel.py [--jobs N] [--keep] [--list | --each]
  --jobs N   N parts, run at once (default CENK_TEST_JOBS, else 2; 0.123.0, was 6), cut so that the longest takes the least time by SLOW's estimates
  --keep     keeps the part files, their outputs and each part's throwaway folder (its trap prints T=<folder>)
  --list     prints each part's sections and the rows it adds, runs nothing
  --each     every section a part of its own, with its DEPS rows, and no rerun: a section a row misses fails here.
             It proves no failure alone, not that every helper is there: a check "no X in the file" passes when
             the file is missing.
Prints one line as each part ends (0.123.0: a dead run shows how far it got), then every part's PASS and FAIL lines
in run.sh's order, then "<n> passed, <m> failed" and the wall time. A check
counts once, in the part that owns its section (the header's in the first part): the total is `sh run.sh`'s. A
section a part borrows by DEPS runs uncounted; a failure there is one "note:" line. A part with a failed check of
its own, a stop before its count line or a wrong exit runs once more alone: a check that passes then is "passed on
rerun". A part still running after max(3 x its estimate, 20 minutes) is stopped and fails. Ctrl-C stops every part
and removes the folders. One full run per computer (tests/runguard.py): a second one, from another session too, ends
at once with one line, exit 2. Exit 0: every check passed; 1: a check failed or a part stopped; 2: it could not start,
another run holds the lock, or it was stopped.
"""
import argparse
import concurrent.futures
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runguard  # noqa: E402  (0.123.0: the default part count and the one-run-per-computer lock)

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_SH = os.path.join(HERE, "run.sh")
START = re.compile(r"# (--- 0\.\d+\.\d+|0\.\d{3}\.\d+)")
OPENER = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
COUNT = re.compile(r"^\d+ passed, \d+ failed")
CHECK = re.compile(r"^(PASS|FAIL) (.*)$")
MARK = "@@parallel"
HERE_LINE = 'HERE=$(cd "$(dirname "$0")" && pwd)'
TRAP_LINE = "trap 'rm -rf \"$T\"' EXIT"
T_LINE = 'T=$(win "$T")'  # after it, the part prints its throwaway folder, which a stopped part leaves

# 0.74.0's helpers, which 0.77.0 to 0.87.0 call, and the posting text its read run (eq.py) reads
S74 = ["$T/s74.py", "$T/w74.py", "$T/eq.py", "s74",
       '''awk 'BEGIN { for (i = 0; i < 40; i++) printf "The posting text. " }' >"$T/jd74.txt"''']
H15 = ['mkhome "$T/h15" old', 's74 build "$T/h15"']  # 0.74.0's home h15, as it builds it

# What a section needs run before it when its part lacks it: (section, needed, why). A section is named by the start
# of its label (its header line from the version on, "0.78.0" for "# --- 0.78.0 (the plan's ..."), which must name
# one section. Needed is a section, or (section, [names]) for just those top-level definitions in it: a function,
# a variable, a file a heredoc writes ("$T/dq.py") or a line of its own. "*" is every section after the one needed.
# --each finds a missing row. Example: ("0.48.0", "0.47.0", "0.47.0's $T/r470-fit.json").
DEPS = [
    ("*", ("split: the dry run", ["day", "build", "export_dash", "$T/dq.py", "dq", "files_of", "has", "sessions",
                                  "cheat"]), "the first section's helpers, which later sections call"),
    ("0.35.1", "0.34.0", "0.34.0's home $T/cp"),
    ("0.35.1", ("split: the dry run", ['mkhome "$T/dash" flat']), "the home it goes back to at its end"),
    ("0.41.0", "0.38.0", "0.38.0's $T/ad.txt"),
    ("0.47.0", ("0.46.8", ["$T/grade468.js"]), "the workflow's grades in node"),
    ("0.48.0", "0.47.0", "0.47.0's $T/r470-fit.json"),
    ("0.77.0", ("0.49.0", ["tune"]), "tune"),
    ("0.77.0", ("0.74.0", S74), "s74, which builds its homes"),
    ("0.78.0", ("0.74.0", S74), "s74; s78.py loads s74.py and eq.py"),
    ("0.78.0", ("0.77.0", ["$T/s77.py", "s77"]), "s77; s78.py loads s77.py"),
    ("0.79.0", "0.49.0", "0.49.0's tune home $T/r490"),
    ("0.79.0", ("0.74.0", S74), "s74; s79.py loads s74.py"),
    ("0.79.0", ("0.77.0", ["$T/s77.py", "s77"]), "s77; s79.py loads s77.py"),
    ("0.79.0", ("0.78.0", ["$T/w78.py", "$T/s78.py"]), "w78.py; s79.py loads s78.py"),
    ("0.80.0", ("0.74.0", S74 + H15), "0.74.0's home $T/h15, which it copies"),
    ("0.80.0", ("0.77.0", ["$T/s77.py"]), "s78.py loads s77.py"),
    ("0.80.0", ("0.78.0", ["$T/w78.py", "$T/s78.py"]), "w78.py; s80.py loads s78.py"),
    ("0.85.0", ("0.74.0", S74), "s74; s850.py loads s74.py through s79.py"),
    ("0.85.0", ("0.77.0", ["$T/s77.py", "s77"]), "s77; s850.py loads s77.py through s79.py"),
    ("0.85.0", ("0.78.0", ["$T/w78.py", "$T/s78.py"]), "s850.py loads s78.py through s79.py"),
    ("0.85.0", ("0.79.0", ["$T/s79.py", "s79", 'mkhome "$T/h79" old', 's74 build "$T/h79"',
                           's77 fixture "$T/h79" "$T/in79"', 's79 fixture "$T/h79" "$T/in79"',
                           'cp -R "$T/h79" "$T/h79n"', 's74 twin "$T/h79" "$T/h79n" >/dev/null 2>&1']),
     "s79.py and its homes $T/h79, $T/h79n"),
    ("0.87.0", ("0.74.0", S74 + H15), "0.74.0's home $T/h15, which its fixture copies"),
    ("0.95.0", ("0.41.0", ["H38"]), "the home it goes back to at its end"),
    ("0.106.0", ("0.102.0 offers", ["OFFER_CASES", "offers"]), "offers"),
    ("0.106.0", ("0.103.0 faults", ["FAULT_CASES", "faults"]), "faults"),
    ("0.106.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.107.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.108.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.109.0", ("0.103.0 faults", ["FAULT_CASES", "faults"]), "faults"),
    ("0.110.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.111.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.112.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
    ("0.113.0", ("0.105.0 evals", ["EVAL_CASES", "evals"]), "evals"),
]

HEADER = 15  # seconds a part takes for run.sh's header
# Seconds a section took alone, 8 parts at once (18 Dec 2026, --each), where it is far more than 0.3 a line: the
# estimates that cut the parts. Example: "0.83.0": 2233, its 671 lines.
SLOW = {
    "split: the dry run": 1169, "0.34.0": 240, "0.35.1": 147, "0.38.0": 190, "0.46.0: more": 167, "0.49.0": 251,
    "0.50.0": 205, "0.50.3": 311, "0.54.0": 134, "0.55.0": 196, "0.68.0": 422, "0.77.0": 400, "0.78.0": 450,
    "0.83.0": 2233, "0.85.0": 1100,
    "0.101.0 whole read G1:": 235, "0.101.0 whole read G10": 194, "0.101.0 whole read G12": 244,
    "0.101.0 refresh": 148, "0.101.0 answers G1:": 667, "0.101.0 review": 125, "0.102.0 offers": 733,
    "0.103.0": 648, "0.104.0": 651, "0.105.0": 618, "0.115.0": 434, "0.116.0": 200,
}


def read_lines(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read().split("\n")


class Section:
    def __init__(self, n, start, end, label):
        self.n, self.start, self.end, self.label = n, start, end, label  # lines start..end-1, counted from 0


def cut(lines):
    """The header's end, the sections in order and the closing lines' start, as line indexes from 0. A run.sh
    that is not so cut stops it with one line."""
    safety = next((n for n, ln in enumerate(lines) if ln.startswith('check "safety: the env file')), None)
    if safety is None:
        sys.exit("parallel.py: run.sh has no line starting 'check \"safety: the env file'")
    head = next((n for n in range(safety, len(lines)) if lines[n].startswith("# --- ")), None)
    if head is None:
        sys.exit(f"parallel.py: run.sh line {safety + 1}: no '# --- ' line after this safety check")
    close = max((n for n, ln in enumerate(lines) if ln.startswith('use "$T/old"')), default=None)
    if close is None or close < head:
        sys.exit(f"parallel.py: run.sh has no 'use \"$T/old\"' line after line {head + 1}")
    starts, tag, opened = [head], None, 0
    for n, ln in enumerate(lines[:close]):
        if tag:
            if ln.strip() == tag:
                tag = None
            continue
        m = OPENER.search(ln)
        if m and not ln.lstrip().startswith("#"):
            tag, opened = m.group(2), n
        if n > head and START.match(ln):
            starts.append(n)
    if tag:
        sys.exit(f"parallel.py: run.sh line {opened + 1}: heredoc {tag} has no end line before line {close + 1}")
    sections = []
    for i, (a, b) in enumerate(zip(starts, starts[1:] + [close])):
        label = re.sub(r"^# (--- )?", "", lines[a]).rstrip(" -")
        sections.append(Section(i, a, b, label))
    return head, sections, close


def named(sections, key):
    found = [s for s in sections if s.label.startswith(key)]
    if len(found) != 1:
        sys.exit(f"parallel.py: {key!r} (in DEPS or SLOW) matches {len(found)} sections, not one")
    return found[0]


def definitions(lines, section, names):
    """Per name, its first line and its lines in section: name() { ... }, NAME=..., cat >"$T/file" <<'TAG' ... TAG,
    or a line equal to the name."""
    out = {}
    for name in names:
        n = section.start
        while n < section.end:
            ln = lines[n]
            if ln.startswith(name + "() {") or ln.startswith(name + "=") or ln == name or \
                    (name.startswith("$T/") and f'>"{name}"' in ln and OPENER.search(ln)):
                break
            n += 1
        else:
            sys.exit(f"parallel.py: DEPS names {name!r}, not found in {section.label!r}")
        stop, end = n, section.end - 1
        if ln.startswith(name + "() {") and not re.search(r"\}\s*(#.*)?$", ln):
            while stop < end and lines[stop] != "}":
                stop += 1
            if lines[stop] != "}":
                sys.exit(f"parallel.py: run.sh line {n + 1}: {name}() has no closing '}}' in {section.label!r}")
        elif name.startswith("$T/"):
            tag = OPENER.search(ln).group(2)
            stop += 1
            while stop < end and lines[stop].strip() != tag:
                stop += 1
            if lines[stop].strip() != tag:
                sys.exit(f"parallel.py: run.sh line {n + 1}: heredoc {tag} has no end line in {section.label!r}")
        else:
            while stop < end and lines[stop].endswith("\\"):
                stop += 1
        out[name] = (n, lines[n:stop + 1])
    return out


def needs(lines, sections):
    """Per section number: what it needs, as (section, its definitions or None for the whole section). A row for
    "*" holds for every section after the one it takes from."""
    table = {}
    for key, need, _why in DEPS:
        other = named(sections, need[0] if isinstance(need, tuple) else need)
        defs = definitions(lines, other, need[1]) if isinstance(need, tuple) else None
        for s in sections[other.n + 1:] if key == "*" else [named(sections, key)]:
            table.setdefault(s.n, []).append((other, defs))
    return table


def closures(sections, table):
    """Per section number: the sections it needs whole, theirs included."""
    out = []
    for s in sections:
        seen, todo = set(), [s.n]
        while todo:
            for other, defs in table.get(todo.pop(), []):
                if defs is None and other.n not in seen:
                    seen.add(other.n)
                    todo.append(other.n)
        out.append(seen)
    return out


def weight(section):
    """Seconds the section is thought to take alone: SLOW's, else 0.3 a line (18 Dec 2026, 8 parts at once)."""
    found = [v for k, v in SLOW.items() if section.label.startswith(k)]
    return found[0] if found else 0.3 * (section.end - section.start)


def estimate(part):
    """Seconds a part is thought to take: the header, its sections and those it adds whole."""
    return HEADER + sum(weight(s) for s in part.homes) + sum(weight(s) for s, block in part.adds if block is None)


def limit(part):
    """Seconds after which a part counts as hung and is stopped."""
    return max(3 * estimate(part), 20 * 60)


def split(lines, sections, count):
    """count contiguous runs of sections whose longest part (its sections, the sections it adds whole and the
    header) is the shortest possible. A section that needs the one before it whole never starts a run."""
    table = needs(lines, sections)
    for key in SLOW:
        named(sections, key)
    whole, w, n = closures(sections, table), [weight(s) for s in sections], len(sections)
    starts = [i == 0 or all(o.n != i - 1 or d is not None for o, d in table.get(i, [])) for i in range(n)]
    cost = [[0.0] * n for _ in range(n)]
    for i in range(n):
        adds, homes = set(), 0.0
        for j in range(i, n):
            adds |= {d for d in whole[j] if d < i}
            homes += w[j]
            cost[i][j] = HEADER + homes + sum(w[d] for d in adds)
    count = min(count, sum(starts))
    best = [[None] * (n + 1) for _ in range(count + 1)]
    best[0][0] = (0.0, None)
    for k in range(1, count + 1):
        for j in range(1, n + 1):
            for i in range(k - 1, j):
                if best[k - 1][i] is not None and starts[i]:
                    longest = max(best[k - 1][i][0], cost[i][j - 1])
                    if best[k][j] is None or longest < best[k][j][0]:
                        best[k][j] = (longest, i)
    runs, j = [], n
    for k in range(count, 0, -1):
        i = best[k][j][1]
        runs.insert(0, sections[i:j])
        j = i
    return runs


class Part:
    def __init__(self, n, homes, adds):
        self.n, self.homes, self.adds = n, homes, adds  # adds: (section, lines or None), in run.sh's order


def plan(lines, sections, runs):
    """The parts, each with what its sections need from before it: whole sections (with their own needs) and
    definitions, in run.sh's order; a section added whole drops its definitions."""
    table = needs(lines, sections)
    parts = []
    for i, homes in enumerate(runs):
        first, whole, defs = homes[0].n, set(), {}
        todo = list(homes)
        while todo:
            for other, got in table.get(todo.pop().n, []):
                if other.n >= first:
                    continue
                if got is None and other.n not in whole:
                    whole.add(other.n)
                    todo.append(other)
                elif got is not None:
                    defs.setdefault(other.n, {}).update(got)
        adds = [(sections[n], None) for n in whole] + [
            (sections[n], [ln for _, block in sorted(d.values()) for ln in block])
            for n, d in defs.items() if n not in whole]
        parts.append(Part(i, homes, sorted(adds, key=lambda a: (a[0].n, a[1] is not None))))
    return parts


def text_of(lines, head, close, part, keep):
    tests = HERE.replace("\\", "/").replace("'", "'\\''")
    header = list(lines[:head])
    if HERE_LINE not in header or TRAP_LINE not in header or T_LINE not in header:
        sys.exit("parallel.py: run.sh's HERE=, trap or T= line changed: change HERE_LINE, TRAP_LINE or T_LINE")
    header[header.index(HERE_LINE)] = f"HERE=$(cd '{tests}' && pwd)"
    if keep:
        header[header.index(TRAP_LINE)] = 'echo "T=$T"'
    header.insert(header.index(T_LINE) + 1, f'echo "{MARK} folder $T"')
    body = []
    for other, block in part.adds:
        body.append(f'echo "{MARK} needs {other.n}"')
        body.extend(lines[other.start:other.end] if block is None else block)
    for s in part.homes:
        body.append(f'echo "{MARK} home {s.n}"')
        body.extend(lines[s.start:s.end])
    body.append(f'echo "{MARK} end"')
    return "\n".join(header + body + lines[close:])


class Result:
    """A part's output: each check as [PASS or FAIL, name, where, section number, detail lines], where is header,
    needs (a borrowed section), home (its own) or end; the count line's failures; the throwaway folder."""

    def __init__(self, code, seconds, out, timeout=None):
        self.code, self.seconds, self.out, self.timeout = code, seconds, out, timeout
        try:
            with open(out, encoding="utf-8", errors="replace") as fh:
                text = fh.read().split("\n")
        except OSError:
            text = []
        self.checks, self.counted, self.failures, self.folder = [], False, 0, None
        where, n = "header", None
        for ln in text:
            if ln.startswith(MARK + " "):
                word = ln.split(" ", 2)
                if word[1] == "folder":
                    self.folder = word[2] if len(word) > 2 else None
                else:
                    where, n = word[1], (int(word[2]) if len(word) > 2 else None)
                continue
            m = CHECK.match(ln)
            if m:
                self.checks.append([m.group(1), m.group(2), where, n, []])
            elif ln.startswith("     ") and self.checks and self.checks[-1][0] == "FAIL":
                self.checks[-1][4].append(ln)
            elif where == "end" and COUNT.match(ln):
                self.counted, self.failures = True, int(ln.split()[2])

    def own(self, first):
        """The checks this part counts: its own sections', and the header's in the first part alone."""
        return [c for c in self.checks if c[2] == "home" or (c[2] == "header" and first)]

    def borrowed(self, first):
        """Failed checks it runs but does not count: in a section it borrows, or the header's after part 1."""
        return [c for c in self.checks if c[0] == "FAIL" and (c[2] == "needs" or (c[2] == "header" and not first))]

    def exit_ok(self):
        """sh's exit after the count line: 0, or 1 from run.sh's last line when a check failed."""
        return self.code == 0 or (self.code == 1 and self.failures > 0)

    def failed(self, first):
        return not self.counted or not self.exit_ok() or any(c[0] == "FAIL" for c in self.own(first))


PROCS, LOCK, STOP = set(), threading.Lock(), threading.Event()
WATCH = []  # 0.123.0: the runguard.Watchdog of this run, which stops the parts if parallel.py itself is stopped


def stop_on_signal(signum, frame):
    """0.123.0: a TERM or HUP (a session or terminal that ends) stops the run as Ctrl-C does: every part with its tree."""
    raise KeyboardInterrupt


def kill(proc):
    """Stops a part's sh and every process it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()


def run(sh, path, out, seconds):
    """Runs one part; after seconds it is stopped, its Result's timeout set. None once Ctrl-C stopped the run."""
    start = time.monotonic()
    with open(out, "w", encoding="utf-8") as fh:
        with LOCK:
            if STOP.is_set():
                return None
            proc = subprocess.Popen([sh, path], stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    start_new_session=os.name != "nt", env={**os.environ, runguard.PART_ENV: "1"})
            PROCS.add(proc)
            if WATCH:
                WATCH[0].register(proc.pid)
        timeout = None
        try:
            proc.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            timeout = seconds
            kill(proc)
        with LOCK:
            PROCS.discard(proc)
            if WATCH:
                WATCH[0].unregister(proc.pid)
    return Result(proc.returncode, time.monotonic() - start, out, timeout)


def sweep(results, keep):
    """The throwaway folders that stopped parts left: removed, or printed when kept or not removable."""
    for res in results:
        if res is not None and res.folder and os.path.isdir(res.folder):
            for _ in range(0 if keep else 5):  # a stopped process may hold a file a moment longer
                shutil.rmtree(res.folder, ignore_errors=True)
                if not os.path.isdir(res.folder):
                    break
                time.sleep(1)
            if os.path.isdir(res.folder):
                print(f"{'kept' if keep else 'left, to delete'}: {res.folder}", file=sys.stderr)


def progress(part, res, done, total, started):
    """0.123.0: one line as each part ends, so a run that dies shows how far it got (18 Dec 2026: two runs killed
    by app restarts left empty logs). Example: "part 3 of 6 done (0.83.0 .. 0.87.0): 120 passed, 0 failed, 21.4 min;
    run 38.0 min"."""
    if res is None:
        return
    own = res.own(part.n == 0)
    failed = sum(1 for c in own if c[0] == "FAIL")
    state = "" if res.counted else f", stopped before its count line ({'limit' if res.timeout else f'exit {res.code}'})"
    print(f"part {part.n + 1} of {total} done, {done} of {total} so far ({name_of(part)}): {len(own) - failed} passed, "
          f"{failed} failed{state}, {res.seconds / 60:.1f} min; run {(time.monotonic() - started) / 60:.1f} min",
          flush=True)


def name_of(part):
    a, b = part.homes[0].label, part.homes[-1].label
    short = lambda s: s.split(":")[0].split(" (")[0]  # noqa: E731
    return short(a) if part.homes[0] is part.homes[-1] else f"{short(a)} .. {short(b)}"


def main():
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(prog="parallel.py", description="Runs tests/run.sh's sections side by side.")
    ap.add_argument("--jobs", type=int, default=runguard.jobs(),
                    help=f"parts, run at once (default CENK_TEST_JOBS, else {runguard.DEFAULT_JOBS})")
    ap.add_argument("--keep", action="store_true", help="keep the part files, outputs and throwaway folders")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="print each part's sections and added rows; run nothing")
    mode.add_argument("--each", action="store_true", help="every section a part of its own, with its DEPS rows")
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error("--jobs takes a number from 1")
    lines = read_lines(RUN_SH)
    head, sections, close = cut(lines)
    parts = plan(lines, sections, [[s] for s in sections] if args.each else split(lines, sections, args.jobs))
    if args.list:
        for p in parts:
            for other, block in p.adds:
                what = "whole" if block is None else f"{len(block)} lines"
                print(f"part {p.n + 1} needs {other.start + 1}-{other.end} {other.label} ({what})")
            for s in p.homes:
                print(f"part {p.n + 1} home {s.start + 1}-{s.end} {s.label}")
        return 0
    sh = shutil.which("sh")
    if not sh:
        print("parallel.py: no sh found (Git Bash on Windows)", file=sys.stderr)
        return 2
    try:
        with runguard.full_run():
            return go(args, lines, head, close, sections, parts, sh)
    except runguard.Busy as busy:
        print(f"parallel.py: {busy}: no run started; wait for it to end", file=sys.stderr)
        return 2


def go(args, lines, head, close, sections, parts, sh):
    """The run itself, under the one-run-per-computer lock (0.123.0)."""
    folder = tempfile.mkdtemp(prefix="cenk-jobs-parallel-")
    for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop_on_signal)
    WATCH.append(runguard.Watchdog(folder))
    try:
        return go_watched(args, lines, head, close, sections, parts, sh, folder)
    finally:
        WATCH.pop().close()


def go_watched(args, lines, head, close, sections, parts, sh, folder):
    files = {}
    for p in parts:
        path = os.path.join(folder, f"part{p.n + 1:03d}.sh")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text_of(lines, head, close, p, args.keep))
        files[p.n] = path
    started = time.monotonic()
    order = sorted(parts, key=lambda p: -estimate(p))
    results, reruns = {}, {}
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs)
    try:
        futures = {pool.submit(run, sh, files[p.n], files[p.n][:-3] + ".out", limit(p)): p for p in order}
        for done, f in enumerate(concurrent.futures.as_completed(futures), 1):
            res = results[futures[f].n] = f.result()
            progress(futures[f], res, done, len(parts), started)
        pool.shutdown()
        for p in [] if args.each else parts:
            if results[p.n].failed(p.n == 0):
                reruns[p.n] = run(sh, files[p.n], files[p.n][:-3] + ".rerun.out", limit(p))
    except KeyboardInterrupt:
        STOP.set()
        with LOCK:
            running = list(PROCS)
        for proc in running:
            kill(proc)
        pool.shutdown(wait=False, cancel_futures=True)
        outs = [files[p.n][:-3] + ext for p in parts for ext in (".out", ".rerun.out")]
        sweep([Result(None, 0, out) for out in outs if os.path.exists(out)], args.keep)
        if args.keep:
            print(f"kept: {folder}", file=sys.stderr)
        else:
            shutil.rmtree(folder, ignore_errors=True)
        print("parallel.py: stopped", file=sys.stderr)
        return 2
    wall = time.monotonic() - started
    passed = failed = crashed = 0
    notes, keep = [], args.keep
    for p in parts:
        first, res = p.n == 0, reruns.get(p.n, results[p.n])
        print(f"== part {p.n + 1} of {len(parts)}: {name_of(p)} ({results[p.n].seconds:.0f} s)")
        before = {c[1] for c in results[p.n].own(first) if c[0] == "FAIL"}
        for status, name, _where, _n, detail in res.own(first):
            if status == "FAIL":
                failed += 1
                print(f"FAIL {name}")
                for ln in detail:
                    print(ln)
                crashed += any("CRASH (exit 139)" in ln for ln in detail)
            else:
                passed += 1
                print(f"PASS {name}")
                if name in before:
                    notes.append(f"passed on rerun: {name}")
        borrowed = {}
        for c in res.borrowed(first):
            borrowed.setdefault("the header" if c[2] == "header" else sections[c[3]].label, []).append(c[1])
        for where, names in borrowed.items():
            print(f"note: part {p.n + 1} runs {where} uncounted, {len(names)} failed there, first: {names[0]}")
        old = results[p.n]
        if p.n in reruns and (not old.counted or not old.exit_ok()) and res.counted and res.exit_ok():
            notes.append(f"passed on rerun: part {p.n + 1} ({name_of(p)}), its count line or exit at first")
        if not res.counted:
            failed += 1
            keep = True
            why = f"stopped at its limit, {res.timeout:.0f} s" if res.timeout else f"exit {res.code}"
            print(f"part {p.n + 1} stopped before its count line ({why}): its output is {res.out}")
        elif not res.exit_ok():
            failed += 1
            keep = True
            print(f"part {p.n + 1}: sh exited {res.code} after its count line: its output is {res.out}")
        elif res.failed(first):
            keep = True
            print(f"part {p.n + 1}'s output: {res.out}")
    sweep([r for r in list(results.values()) + list(reruns.values()) if r.timeout], args.keep)
    for ln in notes:
        print(ln)
    crashes = {0: "", 1: " (1 crash)"}.get(crashed, f" ({crashed} crashes)")
    print(f"{passed} passed, {failed} failed{crashes}")
    print(f"wall time {wall / 60:.1f} minutes ({len(parts)} parts, --jobs {args.jobs}, {len(reruns)} rerun)")
    if keep:
        if not args.keep:
            for p in parts:
                if not reruns.get(p.n, results[p.n]).failed(p.n == 0):
                    for ext in (".sh", ".out", ".rerun.out"):
                        if os.path.exists(files[p.n][:-3] + ext):
                            os.remove(files[p.n][:-3] + ext)
        print(f"kept: {folder}")
    else:
        shutil.rmtree(folder, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
