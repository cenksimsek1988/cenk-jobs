"""One hiring step's keywords as one page for the call: large, in columns, no scrolling, the call's link on top.

cheat_sheet.py <job id> [--step N] [--columns 1|2|3] [--open]

It reads keywords.md in the step's folder and writes cheat-sheet-wide.html beside it. Without --step: the next step to
come. In keywords.md a "#" line starts a block, every other line is a keyword line, **bold** stays bold. --open shows
the page in a Chrome window of its own."""

import argparse
import html
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import documents
import folders
import jsenv
import model
import page_texts
import settings
import store


def next_step(steps):
    """The number of the next step to come, else of the last one."""
    days = [max(s.get("date") or "", s.get("due") or "") for s in steps]
    coming = [n for n, s in enumerate(steps, 1) if not model.step_end(s) and days[n - 1] >= model.today()]
    return coming[0] if coming else len(steps)


def blocks_of(text):
    """[(title, [line, ...])] of keywords.md; lines before the first heading are a block without a title."""
    blocks = [("", [])]
    for line in filter(None, map(str.strip, text.splitlines())):
        if line.startswith("#"):
            blocks.append((line.lstrip("#").strip(), []))
        else:
            blocks[-1][1].append(re.sub(r"^[-*]\s+", "", line))
    return [(title, lines) for title, lines in blocks if title or lines]


def rich(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def page_of(employer, step, blocks, columns, language):
    day = html.escape(step.get("date") or "")
    when = f'<time id="day" datetime="{day}">{day}</time> ' if day else ""  # the page writes it in its language
    when += html.escape(step.get("time") or "")
    link = str(step.get("link") or "")
    top = f"<b>{html.escape(step['name'])}</b><span>{html.escape(employer)}</span><span>{when}</span>"
    if re.match(r"https?://", link):
        top += f'<a href="{html.escape(link)}" rel="noopener noreferrer">{html.escape(link)}</a>'
    return page_texts.fill(
        "cheat-sheet",
        language,
        TITLE=html.escape(f"{employer} - {step['name']}"),
        COLUMNS=str(columns),
        TOP=top,
        BLOCKS="\n".join(block_html(title, lines) for title, lines in blocks),
    )


def block_html(title, lines):
    head = f"<h2>{rich(title)}</h2>" if title else ""
    return f'<div class="block">{head}{"".join(f"<p>{rich(line)}</p>" for line in lines)}</div>'


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("job")
    parser.add_argument("--step", type=int)
    parser.add_argument("--columns", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--env")
    args = parser.parse_args(argv)
    env = jsenv.load(args.env, __file__)
    rec = store.read(env)
    if not rec.job(args.job):
        sys.exit(f"no job {args.job} in the records")
    owner = model.process(rec.all, args.job)[0]  # the job that holds the steps of a shared process
    job = rec.job(owner)
    steps = job.get("steps") or []
    n = args.step or next_step(steps)
    if not 1 <= n <= len(steps):
        sys.exit(f"{args.job} has {len(steps)} hiring step(s)")
    base = folders.folder(env, owner, job)
    where = folders.step_folder(base, n, steps[n - 1], job["employer"]) if base else ""
    source = pathlib.Path(where, "keywords.md")
    blocks = blocks_of(source.read_text(encoding="utf-8-sig")) if where and source.is_file() else []
    if not blocks:
        sys.exit(f"no keywords.md for step {n} of {args.job}: /cenk-jobs:prepare writes it into the step's folder")
    out = source.with_name("cheat-sheet-wide.html")
    language = settings.value(env, "PAGE_LANGUAGE")
    store.write_file(str(out), page_of(job["employer"], steps[n - 1], blocks, args.columns, language))
    print(out)
    if args.open:
        chrome = documents.chrome(env)
        if not chrome:
            sys.exit("Chrome not found: set CHROME in job-search.env, or open the file by hand")
        subprocess.Popen([chrome, "--new-window", f"--app={out.resolve().as_uri()}"])


if __name__ == "__main__":
    main(sys.argv[1:])
