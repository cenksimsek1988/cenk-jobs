"""The person's PDFs: a CV for each version they have, and a cover letter for a job.

    documents.py cv [--no-photo] ["2 Backend Lead" ...]      every CV version, or the ones named, printed into CVs/
    documents.py letter J7 --body <text file> [--variant "Backend Lead"] [--into <prepared-jobs.json>]

A CV version is one file, CVs/versions/"<number> <name>.json" (templates/cv-version-example.json): change it there,
never the PDF. --no-photo makes a second copy, for an employer that asks for no picture.

A letter's text file holds its paragraphs with an empty line between them, from the greeting to the sign-off, with no
name under it. The employer and the role come from the job's record, the headline from the CV version sent with it.
--into writes the letter's two paths into that job of a prepared-jobs file. The date is today's: print it on the day
it is sent. A letter that names a repository or a commit of the person's records is refused.

Both are HTML pages that Chrome prints, or the program CHROME names (cloud/print_page.py where there is no Chrome).
"""

import argparse
import base64
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs  # noqa: E402
import jsenv  # noqa: E402
import profilelib  # noqa: E402
import settings  # noqa: E402
import store  # noqa: E402
import stories  # noqa: E402

CHROME_PLACES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)
CV_NEEDS = ("name", "title", "contact", "summary", "education")
CONSENT = (
    "I authorise the processing of my personal data in accordance with Regulation (EU) 2016/679 (GDPR) "
    "for recruitment purposes."
)
CV_CSS = """
@page { size: A4; margin: 10mm 13mm 9mm 13mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 8.9pt; line-height: 1.27; color: #23272e; margin: 0; }
header { display: flex; justify-content: space-between; align-items: center; gap: 14px; margin-bottom: 4px; }
.name { font-size: 22pt; font-weight: 700; color: #0f2f4f; letter-spacing: 0.5px; line-height: 1.1; }
.title { font-size: 12pt; font-weight: 700; color: #0f2f4f; margin-top: 2px; }
.keywords { font-size: 9.6pt; color: #3d4652; margin: 3px 0 5px; }
.contact { font-size: 8.6pt; color: #3d4652; line-height: 1.38; }
.contact a { color: #3d4652; text-decoration: none; }
.photo { width: 92px; height: 92px; border-radius: 50%; object-fit: cover; border: 2px solid #1d6b81; flex: none; }
h2 { font-size: 10pt; color: #0f2f4f; text-transform: uppercase; letter-spacing: 0.6px; margin: 7px 0 3px;
     padding-bottom: 2px; border-bottom: 1.2px solid #0f2f4f; break-after: avoid; }
p { margin: 0 0 3px; }
.job { font-weight: 700; color: #0f2f4f; font-size: 10pt; }
.role { font-weight: 700; }
.group { margin-top: 4px; break-inside: avoid; }
.group-title { font-weight: 700; color: #0f2f4f; font-size: 9pt; text-transform: uppercase; letter-spacing: 0.4px; }
ul { margin: 1px 0 0 0; padding-left: 14px; }
li { margin: 0 0 1px; }
.entry { margin-top: 4px; break-inside: avoid; }
.entry b { color: #1b2430; }
.skills p { margin-bottom: 2.5px; }
.consent { font-size: 7.6pt; color: #5a626c; margin-top: 10px; }
"""
LETTER = """<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 22mm 20mm; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0b2334; font-size: 10.8pt; line-height: 1.45; }}
h1 {{ font-size: 22pt; margin: 0; letter-spacing: .5px; }}
.title {{ font-weight: 600; margin: 2px 0 2px; }}
.contact {{ font-size: 9.6pt; color: #33475b; margin-bottom: 18px; border-bottom: 2px solid #1d6b81;
  padding-bottom: 8px; }}
.meta {{ margin-bottom: 14px; }}
p {{ margin: 0 0 10px; text-align: left; }}
.sign {{ margin-top: 16px; }}
</style></head><body>
<h1>{name_on_cv}</h1>
<div class="title">{title}</div>
<div class="contact">{contact}</div>
<div class="meta">{date}<br>{employer}<br>Re: {role}</div>
{body}
<div class="sign">{name}</div>
</body></html>"""


# --- printing ---


def chrome(env):
    """The program that prints: CHROME, else Chrome on the PATH or where it is usually installed; "" for none."""
    named = env.get("CHROME")
    if named and os.path.exists(named):
        return named
    return shutil.which("google-chrome") or shutil.which("chrome") or next(filter(os.path.exists, CHROME_PLACES), "")


def print_pdf(env, page, out):
    """An HTML page as the PDF `out`: printed elsewhere, looked at, then put in its place whole."""
    program = chrome(env)
    if not program:
        sys.exit("Chrome not found: set CHROME in job-search.env")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:  # a slow Chrome still holds its profile
        source, made = os.path.join(work, "page.html"), os.path.join(work, "page.pdf")
        with open(source, "w", encoding="utf-8") as f:
            f.write(page)
        command = [program, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                   f"--user-data-dir={os.path.join(work, 'profile')}", f"--print-to-pdf={made}",
                   "file:///" + source.replace("\\", "/")]  # fmt: skip
        try:
            subprocess.run(command, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with open(made, "rb") as f:
                printed = f.read()
        except (OSError, subprocess.SubprocessError) as fault:
            sys.exit(f"{program} printed nothing ({type(fault).__name__}): {os.path.basename(out)} not written")
    if printed[:4] != b"%PDF":
        sys.exit(f"{program} printed no PDF: {os.path.basename(out)} not written")
    beside = f"{out}.{os.getpid()}.tmp"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        with open(beside, "wb") as f:
            f.write(printed)
        store._retried(lambda: os.replace(beside, out))
    except OSError:
        store.remove(beside)
        sys.exit(f"{out} is open in another program: close it there and run this again")
    print(out)


def file_words(text):
    """A text as a part of a file name any site takes. Example: "Jiří's C++ Team" is "Jiris-C-Team"."""
    return "-".join(re.findall(r"[A-Za-z0-9]+", jsenv.fold(text.replace("ß", "ss")).replace("'", "")))


def file_name(name, *more):
    """ "<First>-<Last>-..." for the person's files. A name in capitals is written small: "JANE DOE" gives Jane-Doe."""
    words = [w.capitalize() if w.isupper() else w[:1].upper() + w[1:] for w in file_words(name).split("-") if w]
    return "-".join([*(words or ["Candidate"]), *more])


# --- the CVs ---


def version_files(env):
    """The CV versions, "<number> <name>.json", in order."""
    folder = env.path("CV_VERSIONS_DIR")
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    return [os.path.join(folder, n) for n in names if re.fullmatch(r"\d+ .+\.json", n)]


def version(file):
    """A CV version's data; one that cannot be read, or lacks a part, ends the command."""
    try:
        with open(file, encoding="utf-8-sig") as f:
            data = json.load(f)
        missing = [k for k in CV_NEEDS if k not in data]
    except (OSError, ValueError, TypeError) as fault:
        sys.exit(f"{os.path.basename(file)} cannot be read ({type(fault).__name__}: {fault})")
    if missing:
        sys.exit(
            f"{os.path.basename(file)}: no {', '.join(missing)} (templates/cv-version-example.json has every part)"
        )
    return data


def variant(file):
    """Example: "2 Backend Lead.json" is "Backend Lead"."""
    return os.path.splitext(os.path.basename(file))[0].split(" ", 1)[1]


def cv_pdf(env, file, data):
    """Where a version's PDF is. Example: CVs/Jane-Doe-CV-Backend-Lead.pdf."""
    return env.path("CVS_DIR", file_name(data.get("name") or "", "CV", file_words(variant(file))) + ".pdf")


def cvs(env):
    """[{variant, file, use}] of the versions whose PDF is there; each other one is named on stderr."""
    out = []
    for file in version_files(env):
        data = version(file)
        pdf = cv_pdf(env, file, data)
        if os.path.isfile(pdf):
            use = data.get("use") or data["title"]
            out.append({"variant": variant(file), "file": pdf.replace(os.sep, "/"), "use": use})
        else:
            print(f"no PDF of {variant(file)}: documents.py cv makes it", file=sys.stderr)
    return out


def photo(env):
    """The CVs' picture as a data link; "" for none. One that is set and not there is said."""
    if not env.get("PHOTO"):
        return ""
    try:
        with open(env.path("PHOTO"), "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
    except OSError:
        print(f"no picture on the CV: PHOTO names {env['PHOTO']}, which is not there", file=sys.stderr)
        return ""


def esc(text):
    return html.escape(text or "", quote=False)


def cv_page(data, picture):
    """A CV version as an HTML page."""

    def section(title, parts):
        return [f"<h2>{title}</h2>", *parts] if parts else []

    def contact(line):
        return f'<a href="https://www.{esc(line)}/">{esc(line)}</a>' if line.startswith("linkedin.com/") else esc(line)

    def experience(job):
        yield f"<div class='job'>{esc(job['heading'])}</div>"
        yield from (f"<div class='role'>{esc(role)}</div>" for role in job.get("roles", []))
        if job.get("product"):
            yield f"<p style='margin-top:3px'>{esc(job['product'])}</p>"
        for group in job.get("groups", []):
            items = "".join(f"<li>{esc(item)}</li>" for item in group["items"])
            yield f"<div class='group'><div class='group-title'>{esc(group['title'])}</div><ul>{items}</ul></div>"

    def entry(item):
        head = f"<b>{esc(item['heading'])}</b><br>" if item.get("heading") else ""
        return f"<div class='entry'>{head}{esc(item['text'])}</div>"

    def paragraphs(key):
        return [f"<p>{esc(line)}</p>" for line in data.get(key) or []]

    title = f"{esc(data['name'])} – CV – {esc(data['title'])}"
    held = [line for job in data.get("jobs") or filter(None, [data.get("main_job")]) for line in experience(job)]
    skills = [f"<p><b>{esc(label)}:</b> {esc(text)}</p>" for label, text in data.get("skills") or []]
    return "".join([
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{title}</title>",
        f"<style>{CV_CSS}</style></head><body><header><div><div class='name'>{esc(data['name'])}</div>",
        f"<div class='title'>{esc(data['title'])}</div>",
        f"<div class='keywords'>{esc(data['keywords'])}</div>" if data.get("keywords") else "",
        "<div class='contact'>" + "<br>".join(map(contact, data["contact"])) + "</div></div>",
        f"<img class='photo' src='{picture}' alt='{esc(data['name'].title())}'>" if picture else "",
        f"</header><h2>Summary</h2><p>{esc(data['summary'])}</p>",
        "<h2>Experience</h2>", *held, *map(entry, data.get("other_jobs") or []),
        *section("Skills", skills and ["<div class='skills'>", *skills, "</div>"]),
        "<h2>Education</h2>", *paragraphs("education"),
        *section("Courses &amp; certificates", paragraphs("certificates")),
        *section("Volunteering", [entry(item) for item in data.get("volunteering") or []]),
        *section("Interests", [f"<p>{esc(data['interests'])}</p>"] if data.get("interests") else []),
        f"<div class='consent'>{esc(CONSENT)}</div></body></html>",
    ])  # fmt: skip


def cv(env, names, with_photo=True):
    """The PDF of each version, or of the ones named."""
    files = version_files(env)
    known = [variant(f) for f in files]
    wanted = [jobs.cv_name(n, known) for n in names] or known
    if not files or "other" in wanted:
        where = store.shown(env, env.path("CV_VERSIONS_DIR"))
        sys.exit(f"no such CV version: {where} holds {', '.join(known) or 'none'}")
    picture = photo(env) if with_photo else ""
    for file in files:
        if variant(file) in wanted:
            data = version(file)
            out = cv_pdf(env, file, data)
            try:
                page = cv_page(data, picture)
            except (KeyError, TypeError, AttributeError, ValueError) as fault:
                sys.exit(f"{os.path.basename(file)}: not as the page reads it ({type(fault).__name__}: {fault})")
            print_pdf(env, page, out if with_photo else out.replace(".pdf", "-no-photo.pdf"))


# --- the letter ---


def headline(env, name):
    """The title under the person's name: the one of the CV version sent with the letter, else LETTER_TITLE."""
    if not name:
        return settings.value(env, "LETTER_TITLE")
    files = {variant(f): f for f in version_files(env)}
    known = jobs.cv_name(name, list(files))
    return version(files[known])["title"] if known in files else sys.exit(f"no CV version {name!r}: {', '.join(files)}")


def paragraphs_of(env, file):
    try:
        with open(os.path.join(env.home, file), encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, ValueError) as fault:
        sys.exit(f"{file} cannot be read ({type(fault).__name__}): no letter")
    found = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    inner = stories.leaks(env, text)
    if inner:
        sys.exit(f"the letter names {', '.join(inner)}, of your own records: write what it was for instead")
    return found or sys.exit(f"{file} is empty: no letter")


def letter(env, employer, role, body, name="", folder=""):
    """The PDF of a cover letter; returns its path. One folder a job: two roles at one employer never share a file."""
    who = profilelib.person(env)
    if not who["name"]:
        sys.exit("no name for the letter: profilelib.py set person.name")
    paragraphs = "\n".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in paragraphs_of(env, body))
    words = {"name": who["name"], "name_on_cv": who["name_on_cv"], "contact": who["contact_line"],
             "title": headline(env, name), "date": datetime.date.today().strftime("%d %B %Y"),
             "employer": employer, "role": role}  # fmt: skip
    page = LETTER.format(body=paragraphs, **{k: html.escape(v) for k, v in words.items()})
    to = filter(None, (file_words(employer)[:40].strip("-"), file_words(role)[:40].strip("-")))
    out = os.path.join(env.path("LETTERS_DIR", folder), file_name(who["name"], "Cover-Letter", *to) + ".pdf")
    print_pdf(env, page, out)
    return out


def job_letter(env, job_id, body, name="", into=""):
    """A recorded job's letter: the employer and the role are never typed into a command."""
    job = store.read(env).job(job_id) or sys.exit(f"no job {job_id} in the records")
    out = letter(env, job["employer"], job["title"], body, name, job_id)
    if into:
        written_into(env, into, job_id, os.path.join(env.home, body), out)


def written_into(env, file, job_id, body, pdf):
    """The letter's paths into its job of a prepared-jobs file; another letter may be writing there too."""
    with store.lock(env):
        try:
            with open(file, encoding="utf-8-sig") as f:
                data = json.load(f)
            job = next(j for j in data["jobs"] if j.get("id") == job_id)
        except (OSError, ValueError, KeyError, TypeError, StopIteration):
            sys.exit(f"{file} holds no job {job_id}: the letter is printed, its paths are not written there")
        job.update(letter_txt=body.replace("\\", "/"), letter_pdf=pdf.replace("\\", "/"))
        store.write_file(file, store.to_text(data))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env", help="the job-search.env to use")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    p = commands.add_parser("cv")
    p.add_argument("versions", nargs="*")
    p.add_argument("--no-photo", action="store_true")
    p = commands.add_parser("letter")
    p.add_argument("job")
    p.add_argument("--body", required=True)
    p.add_argument("--variant", default="")
    p.add_argument("--into", default="")
    for p in commands.choices.values():  # --env reads the same before and after the command
        p.add_argument("--env", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command == "cv":
        cv(env, a.versions, not a.no_photo)
    else:
        job_letter(env, a.job, a.body, a.variant, a.into)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
