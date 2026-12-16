"""The keyword sheet of one hiring step as a single page for the call: no scrolling, the call link on top.

python -I cheat_sheet.py <job id> [step=<n>] [spot=top|bottom|left|right|corner] [call=<monitor>] [--open]
    writes cheat-sheet-wide.html in the step's folder, from that folder's keywords.md (the keyword sheet for the
    call; cheat-sheet.md is the study sheet read before it), and prints its path.
    step=<n>: the step's number in PIPELINE (1 is the first); without it, the first step that is not done, not
    cancelled, not marked not held, and dated today or later, else the last one.
    spot=: where the page sits on its screen; it sets the columns: top or bottom half 3, left or right side 1, a
    corner (top right) 2. Given once, it is written to CHEAT_SHEET_SPOT in job-search.env (default: top).
    call=<n>: the monitor that holds the call, numbered as --monitors prints them; given once, it is written to
    CALL_MONITOR. With --open on Windows, the page opens on another monitor (the next one), placed and sized to the
    spot; with one monitor, or elsewhere, on the call's screen.
    --open: opens the page in its own Chrome app window (CHROME in job-search.env, else the usual install paths),
    with a separate Chrome profile, so the window takes its place even while Chrome runs: cenk-jobs/cheat-sheet-chrome
    in the user's cache folder of this computer (Windows %LOCALAPPDATA%, macOS ~/Library/Caches, Linux
    $XDG_CACHE_HOME or ~/.cache), never in the main folder, which may sync. An older .cheat-sheet-chrome in the main
    folder is left as it is and named in one line.
python -I cheat_sheet.py --monitors
    the monitors, one line each: number, size, position, main.
keywords.md: a heading line ("# ", "## ") starts a block; every other line is a keyword line ("- " and "* " are
dropped, **bold** stays bold). The page shrinks its own text until it fits the window and shows the size on top.
Example: cheat_sheet.py J1 spot=corner call=1 --open
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import html
import os
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import appview as av  # noqa: E402
from build_cv import chrome_of  # noqa: E402  (one lookup for the CVs, the letters and this page)
import jobstore  # noqa: E402
import jsenv  # noqa: E402
from trackerlib import pipeline_entry, step_closed  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

SPOTS = {"top": 3, "bottom": 3, "left": 1, "right": 1, "corner": 2}
STAGE_DIRS = ("approved", "pending", "no-answer", "rejected", "closed", "declined", "not-applied")
JOB_ID = re.compile(r"^- \*\*Job id:\*\* (\S+)", re.M)
BOLD = re.compile(r"\*\*(.+?)\*\*")
TEMPLATE = os.path.join(HERE, "..", "templates", "cheat-sheet", "index.html")


def plain(name):
    """A folder name as the build's safe() makes it (appview.safe), lower case, for comparing: no character a file
    name refuses."""
    return av.safe(name, 10 ** 6).lower()


def job_folder(root, job_id, row_name="", fixed="", keyed=False):
    """The job's application folder. A row with a fixed folder (0.87.0; keyed: appview.keyed of its row): that one
    (fixed: appview.fixed), or none when it is gone (never a stage folder in its place). Else the one the build's
    index names (appview.py), else, with no index or one that does not name the job, of the folders whose overview.md
    names this job id: the one whose name is the row's (row_name: "<employer> - <title>", a date before it, the id
    after it or a cut aside); else the only one; with two or more and none of that name, none, and one line names
    them. build_app_folders.claimed holds the same rule (the build is a script: it cannot be imported). An overview.md
    that cannot be read names no job here."""
    if fixed or keyed:
        return fixed
    index, problem = av.load_index(root)
    if problem:
        print(av.broken_line(problem), file=sys.stderr)
    found = av.folder_of(root, index, job_id)
    if found:
        return found
    claims = []
    for stage in STAGE_DIRS:
        base = os.path.join(root, stage)
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            overview = os.path.join(base, name, "overview.md")
            try:
                with open(overview, encoding="utf-8-sig") as f:
                    found = JOB_ID.search(f.read())
            except (OSError, ValueError):
                continue
            if found and found.group(1) == job_id:
                claims.append(os.path.join(base, name))
    want = plain(row_name)

    def stem(folder):  # "<employer> - <title>" of a folder name: no date before it, no id after it
        name = re.sub(r" \(" + re.escape(job_id) + r"\)$", "", os.path.basename(folder))
        return re.sub(r"^([0-9]{4}-[0-9]{2}-[0-9]{2}|undated) ", "", plain(name))
    named = [c for c in claims if want and stem(c) and want.startswith(stem(c))]  # a cut name is a start of it
    if named or len(claims) == 1:
        return (named or claims)[0]
    if claims:
        print(f"{job_id}: {len(claims)} folders name it: "
              f"{', '.join(os.path.relpath(c, root).replace(os.sep, '/') for c in claims)}: none is taken",
              file=sys.stderr)
    return ""


def pick_step(steps, wanted, today):
    """The step's number (1..): the one asked for, else the next one not closed (done, cancelled, not held), else
    the last."""
    if wanted:
        if not (wanted.isascii() and wanted.isdigit()) or not 1 <= int(wanted) <= len(steps):
            sys.exit(f"step is a number from 1 to {len(steps)}")
        return int(wanted)
    coming = [n for n, s in enumerate(steps, 1)
              if not step_closed(s) and max(str(s.get("date") or "")[:10],
                                                                    str(s.get("due") or "")[:10]) >= today]
    return coming[0] if coming else len(steps)


def step_dir(folder, n):
    """The step's own folder ("NN <date> <name>", as build_app_folders.py names it); of two (a build before 0.81.0
    made a second one when the step's date changed), the one that holds keywords.md."""
    prefix = f"{n:02d} "
    hits = [d for d in sorted(os.listdir(folder)) if d.startswith(prefix) and os.path.isdir(os.path.join(folder, d))]
    hits = [d for d in hits if os.path.isfile(os.path.join(folder, d, "keywords.md"))] or hits
    return os.path.join(folder, hits[0]) if hits else ""


def blocks_of(text):
    """[(title, [line, ...])] from the cheat sheet's Markdown; lines before the first heading form a block of their own."""
    blocks = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            blocks.append((line.lstrip("#").strip(), []))
            continue
        if not blocks:
            blocks.append(("", []))
        blocks[-1][1].append(re.sub(r"^[-*]\s+", "", line))
    return [(title, lines) for title, lines in blocks if title or lines]


def rich(text):
    """Escaped for the page; **bold** becomes <b>."""
    return BOLD.sub(r"<b>\1</b>", html.escape(text))


def set_env_keys(env, pairs):
    """Write KEY=value lines into job-search.env through choices.py's one writer, in one write (each line replaced, or
    added at the end; a BOM, the line endings and every other byte kept); held open: its line names cheat_sheet.py."""
    import choices
    choices.write(env, pairs, who="cheat_sheet.py")


def monitors():
    """[(x, y, width, height, main)] of each monitor's work area (without the taskbar), Windows only; else []."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                              wintypes.LPARAM)

    def each(handle, _dc, _rect, _data):
        info = Info()
        info.cbSize = ctypes.sizeof(Info)
        if ctypes.windll.user32.GetMonitorInfoW(handle, ctypes.byref(info)):
            r = info.rcWork
            out.append((r.left, r.top, r.right - r.left, r.bottom - r.top, bool(info.dwFlags & 1)))
        return 1

    user32 = ctypes.windll.user32
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(Info)]
    user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.POINTER(wintypes.RECT), proc, wintypes.LPARAM]
    user32.EnumDisplayMonitors(None, None, proc(each), 0)
    return out


def place(area, spot):
    """(x, y, width, height) of the spot inside a monitor's work area."""
    x, y, w, h = area[:4]
    return {"top": (x, y, w, h // 2), "bottom": (x, y + h // 2, w, h - h // 2), "left": (x, y, w // 2, h),
            "right": (x + w // 2, y, w - w // 2, h), "corner": (x + w // 2, y, w - w // 2, h // 2)}[spot]


def page_monitor(screens, call):
    """The monitor the page goes on: the next one after the call's (1-based); with one monitor that one; with no call
    known, the first one that is not the main monitor; with no monitor list, None."""
    if not screens:
        return None
    if len(screens) == 1 or not call:
        return screens[0] if len(screens) == 1 else next((s for s in screens if not s[4]), screens[0])
    return screens[call % len(screens)]  # call=1 of 2 -> monitor 2; call=2 of 2 -> monitor 1


def chrome_profile():
    """The folder of the page's own Chrome profile, in the user's cache folder of this computer (no sync there)."""
    if os.name == "nt":
        cache = os.environ.get("LOCALAPPDATA")
    elif sys.platform == "darwin":
        cache = os.path.expanduser("~/Library/Caches")
    else:
        cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    if not cache or not os.path.isabs(cache):
        cache = tempfile.gettempdir()
    return os.path.join(cache, "cenk-jobs", "cheat-sheet-chrome")


def main():
    for stream in (sys.stdout, sys.stderr):  # a path or a company is read by the caller as it is, never "?"
        if hasattr(stream, "reconfigure"):  # a caller that captures it gives no file stream
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args):
            sys.exit("--env takes the path of a job-search.env")
        env_arg = args[i + 1]
        del args[i:i + 2]
    if args == ["--monitors"]:
        screens = monitors()
        for n, (x, y, w, h, main) in enumerate(screens, 1):
            print(f"{n}: {w}x{h} at {x},{y}" + (" (main)" if main else ""))
        if not screens:
            print("no monitor list here (Windows only): the page opens on the current screen")
        return
    show = "--open" in args
    args = [a for a in args if a != "--open"]
    unknown = [a for a in args if a.startswith("--")]
    if unknown:
        sys.exit(f"unknown option {unknown[0]}: cheat_sheet.py --help lists them")
    if not args or "=" in args[0]:
        sys.exit(cli.usage(__doc__, __file__))
    job_id, pairs = args[0], dict(a.split("=", 1) for a in args[1:] if "=" in a)
    if set(pairs) - {"step", "spot", "call"} or len(pairs) != len(args) - 1:
        sys.exit("expected step=<n>, spot=<" + "|".join(SPOTS) + "> and call=<monitor>")
    env = jsenv.load(env_arg, __file__)
    spot = pairs.get("spot") or env.get("CHEAT_SHEET_SPOT") or "top"
    if spot not in SPOTS:
        sys.exit(f"spot is one of {', '.join(SPOTS)}: got {spot!r}")
    call = pairs.get("call") or env.get("CALL_MONITOR") or ""
    if call and not (call.isascii() and call.isdigit() and int(call) >= 1):
        sys.exit(f"call is a monitor's number (cheat_sheet.py --monitors): got {call!r}")

    st = jobstore.open(env)  # a step to come: a live job; PIPELINE unset or missing: {}
    if st.layout == "new" and av.move_under_way(env, "cheat_sheet"):  # 0.87.0: a folder move cut short
        sys.exit(av.move_under_way(env, "cheat_sheet"))
    job = st.job(job_id)  # an archived one by the index (0.78.0): it has no step to come
    if job is None:
        sys.exit(f"{job_id} is not in the tracker")
    live = st.pipeline("live")
    steps = pipeline_entry(live, job_id).get("steps") or []
    if not steps:
        sys.exit(f"{job_id} has no hiring step in PIPELINE")
    n = pick_step(steps, pairs.get("step"), datetime.date.today().isoformat())
    step = steps[n - 1]
    # A job that shares another's process (same_as) has its steps in that job's folder (build_app_folders.py), when
    # that folder holds the step's; else (the owner not approved, or with no folder) the job's own folder.
    shared = (live.get(job_id) or {}).get("same_as") if isinstance(live.get(job_id), dict) else None
    def row_name(row):
        return f"{(row or {}).get('company', '')} - {(row or {}).get('title', '')}"
    apps = env.path("APPLICATIONS_DIR")
    owner = st.job(shared) if isinstance(shared, str) and shared else None
    folder = job_folder(apps, shared, row_name(owner), av.fixed(apps, owner, st.layout), av.keyed(owner, st.layout)) \
        if isinstance(shared, str) and shared else ""
    where = step_dir(folder, n) if folder else ""
    if not where:
        folder = job_folder(apps, job_id, row_name(job), av.fixed(apps, job, st.layout), av.keyed(job, st.layout))
        where = step_dir(folder, n) if folder else ""
    source = os.path.join(where, "keywords.md") if where else ""
    if not source or not os.path.isfile(source):
        sys.exit(f"no keywords.md for step {n} of {job_id}: /cenk-jobs:prepare writes it into the step's folder, "
                 "from its cheat-sheet.md" + (f" ({where})" if where else " (build_app_folders.py creates the folder)"))
    try:
        with open(source, encoding="utf-8-sig") as f:  # a file an editor saved with a BOM
            blocks = blocks_of(f.read())
    except (OSError, ValueError) as problem:
        sys.exit(f"{source}: not readable as UTF-8 text ({type(problem).__name__})")
    if not blocks:
        sys.exit(f"{source} holds no keyword line")

    when = " ".join(x for x in (str(step.get("date") or "")[:16].replace("T", " "), str(step.get("time") or "")) if x)
    title = f"{job.get('company', '')} - {step.get('name', 'Step')}".strip(" -")
    top = [f"<b>{html.escape(step.get('name', 'Step'))}</b>", f"<span>{html.escape(job.get('company', ''))}</span>"]
    top += [f"<span>{html.escape(when)}</span>"] if when else []
    link = str(step.get("link") or "")
    if re.match(r"https?://", link):
        top.append(f'<a href="{html.escape(link, quote=True)}" rel="noopener noreferrer">{html.escape(link)}</a>')
    body = "\n".join(
        '    <div class="block">' + (f"<h2>{rich(t)}</h2>" if t else "") + "".join(f"<p>{rich(x)}</p>" for x in lines)
        + "</div>" for t, lines in blocks)
    with open(TEMPLATE, encoding="utf-8-sig") as f:
        page = f.read()
    parts = {"TITLE": html.escape(title), "COLUMNS": str(SPOTS[spot]), "TOP": "".join(top), "BLOCKS": body}
    page = re.sub(r"__(TITLE|COLUMNS|TOP|BLOCKS)__", lambda m: parts[m.group(1)], page)
    screens = monitors() if show else []
    if call and screens and int(call) > len(screens):  # before anything is saved: a refused call= is not kept
        sys.exit(f"call={call}, but there are {len(screens)} monitors (cheat_sheet.py --monitors)")
    # The keys first, in one write: one that cannot be written ends here, in one line, nothing written (0.83.0).
    keys = ([("CHEAT_SHEET_SPOT", spot)] if pairs.get("spot") and env.get("CHEAT_SHEET_SPOT") != spot else []) + \
        ([("CALL_MONITOR", call)] if pairs.get("call") and env.get("CALL_MONITOR") != call else [])
    if keys:
        set_env_keys(env, keys)
    out = os.path.join(where, "cheat-sheet-wide.html")
    import recordlib
    recordlib.write_file(out, page)  # a tmp and a replace: a page open in Chrome is never left half written
    print(out)
    print(f"step {n}: {step.get('name', 'Step')}" + (f", {when}" if when else "") + f" | spot {spot}, "
          f"{SPOTS[spot]} column{'' if SPOTS[spot] == 1 else 's'} | {len(blocks)} blocks, "
          f"{sum(len(x) for _, x in blocks)} lines | the page shows its text size on top")
    if show:
        chrome = chrome_of(env)
        if not chrome:
            sys.exit("Chrome not found: set CHROME in job-search.env, or open the file in Chrome by hand")
        screen = page_monitor(screens, int(call) if call else 0)
        cmd = [chrome, "--user-data-dir=" + chrome_profile(), "--no-first-run",
               "--app=" + pathlib.Path(out).resolve().as_uri()]
        if screen:
            x, y, w, h = place(screen, spot)
            cmd[1:1] = [f"--window-position={x},{y}", f"--window-size={w},{h}"]
        subprocess.Popen(cmd)
        print(f"opened at {spot} of the monitor at {screen[0]},{screen[1]}" if screen
              else "opened in a Chrome window: move it to the spot")
        old = os.path.join(env.home, ".cheat-sheet-chrome")
        if os.path.isdir(old):
            print(f"older Chrome profile left as it is, no longer used: {old}")


if __name__ == "__main__":
    main()
