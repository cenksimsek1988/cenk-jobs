"""Build the person's CV PDFs from their CV-version files.

Each "<n> <Variant>.json" in CV_VERSIONS_DIR is one CV version (all its text; see templates/cv-version-example.json).
This script turns each one into an HTML page and prints it to PDF with headless Chrome, into CVS_DIR:
"<First>-<Last>-CV-<Variant>.pdf", named after the version's "name", else the profile's person.name (PERSON_NAME
first), as career_view.py cvs looks for it. A PDF held open by another program is tried again for about a second,
then one line, exit 1. Chrome runs with its own temporary profile, so it never touches the user's browser.

Usage: python -I build_cv.py [--env <job-search.env>] [--no-photo] ["<n> <Variant>.json" ...]
      no names -> every version; --no-photo -> copies named "...-no-photo.pdf" for employers that ask for no photo.
A version needs name, title, contact, summary and education; one without, a file name with no space after the
number, or no Chrome (CHROME in job-search.env, else on PATH, else its standard install places): one line, exit 1.
Why HTML + Chrome: exact layout control, real text in the PDF for applicant-tracking systems, and the content stays in
small JSON files the person (or Claude) edits; never edit a PDF.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import jsenv  # noqa: E402  (jsenv.py sits next to this script)

# Chrome's standard install places on Windows and macOS, the last fallback: after CHROME in job-search.env (a file
# that is there) and after the PATH (chrome_of). Chrome's installer puts it on no PATH there.
CHROME_PATHS = (r"C:\Program Files\Google\Chrome\Application\chrome.exe",  # check-plugin: allow the OS's install place
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",  # check-plugin: allow the same, 32-bit
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
REQUIRED = ("name", "title", "contact", "summary", "education")

CONSENT = ("I authorise the processing of my personal data in accordance with Regulation (EU) 2016/679 (GDPR) "
           "for recruitment purposes.")

CSS = """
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


def esc(text):
    return html.escape(text or "", quote=False)


def build_html(data, photo_path, footer):
    photo = base64.b64encode(open(photo_path, "rb").read()).decode() if photo_path else None
    contact = []
    for line in data["contact"]:
        if line.startswith("linkedin.com/"):
            contact.append(f'<a href="https://www.{esc(line)}/">{esc(line)}</a>')
        else:
            contact.append(esc(line))
    out = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{esc(data['name'])} – CV – "
           f"{esc(data['title'])}</title><style>{CSS}</style></head><body>"]
    out.append("<header><div>")
    out.append(f"<div class='name'>{esc(data['name'])}</div><div class='title'>{esc(data['title'])}</div>")
    if data.get("keywords"):
        out.append(f"<div class='keywords'>{esc(data['keywords'])}</div>")
    out.append("<div class='contact'>" + "<br>".join(contact) + "</div></div>")
    out.append((f"<img class='photo' src='data:image/jpeg;base64,{photo}' alt='{esc(data['name'].title())}'>" if photo else "")
               + "</header>")
    out.append(f"<h2>Summary</h2><p>{esc(data['summary'])}</p>")

    out.append("<h2>Experience</h2>")
    jobs = data.get("jobs") or ([data["main_job"]] if data.get("main_job") else [])
    for job in jobs:
        out.append(f"<div class='job'>{esc(job['heading'])}</div>")
        for role in job.get("roles", []):
            out.append(f"<div class='role'>{esc(role)}</div>")
        if job.get("product"):
            out.append(f"<p style='margin-top:3px'>{esc(job['product'])}</p>")
        for group in job.get("groups", []):
            out.append(f"<div class='group'><div class='group-title'>{esc(group['title'])}</div><ul>")
            out.extend(f"<li>{esc(item)}</li>" for item in group["items"])
            out.append("</ul></div>")
    for item in data.get("other_jobs", []):
        head = f"<b>{esc(item['heading'])}</b><br>" if item.get("heading") else ""
        out.append(f"<div class='entry'>{head}{esc(item['text'])}</div>")

    if data.get("skills"):
        out.append("<h2>Skills</h2><div class='skills'>")
        out.extend(f"<p><b>{esc(label)}:</b> {esc(text)}</p>" for label, text in data["skills"])
        out.append("</div>")
    out.append("<h2>Education</h2>")
    out.extend(f"<p>{esc(line)}</p>" for line in data["education"])
    if data.get("certificates"):
        out.append("<h2>Courses &amp; certificates</h2>")
        out.extend(f"<p>{esc(line)}</p>" for line in data["certificates"])
    if data.get("volunteering"):
        out.append("<h2>Volunteering</h2>")
        for item in data["volunteering"]:
            out.append(f"<div class='entry'><b>{esc(item['heading'])}</b><br>{esc(item['text'])}</div>")
    if data.get("interests"):
        out.append(f"<h2>Interests</h2><p>{esc(data['interests'])}</p>")
    if footer:
        out.append(f"<div class='consent'>{esc(footer)}</div>")
    out.append("</body></html>")
    return "".join(out)


def why(fault):
    """A read fault in a few words: its name, and for a JSONDecodeError where the file breaks off."""
    if isinstance(fault, json.JSONDecodeError):
        return f"JSONDecodeError at line {fault.lineno}, column {fault.colno}"
    return type(fault).__name__


def file_words(text):
    """The words of a name for a file name, in ASCII: accents folded (jsenv.fold), any other letter dropped."""
    return [w for w in (re.sub(r"[^\x00-\x7f]", "", w) for w in jsenv.fold(text).split()) if w]


def pdf_name(json_name, person, env=None, folder=None):
    """'<First>-<Last>-CV-<Variant>.pdf' in ASCII, e.g. Jane-Doe-CV-Backend-Lead.pdf (upload-safe file names). The
    name part is env.file_prefixes's (the rule appview's CV prefixes and the letters use: one rule, never two); with
    no env, the same method on no env lines. folder (CVS_DIR): the name a PDF there already has, the new form first.
    A file name with no space after its number ends the script in one line."""
    names = pdf_names(json_name, person, env)
    # A PDF built before 0.83.0 under the older form of the name ("Jane-Mcdoe-CV-..."): found, kept and rebuilt
    # under its own name; a new one takes the new form; both there: the new one. By the folder's own names: on a
    # disk that ignores case (Windows) the two forms are one file, named as it was first made.
    listed = _listing(folder)
    return next((n for n in names if n in listed), names[0])


def version_files(folder):
    """The CV version files of CV_VERSIONS_DIR, sorted: every .json whose name starts with a digit. build_cv.py and
    career_view.py cvs list these (check_setup.py the same way); a missing folder: none; one that cannot be listed:
    one line, exit 1."""
    try:
        return sorted(n for n in os.listdir(folder) if n.endswith(".json") and n[:1].isdigit())
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as problem:
        sys.exit(f"CV_VERSIONS_DIR cannot be listed ({type(problem).__name__}): {folder}")


def cv_person(env, data, person=None):
    """The name a CV version's PDF takes: the version's own "name", else profilelib.person's (PERSON_NAME, else the
    profile's person.name); none: file_prefixes's "Candidate". `person`: that name when the caller read it once.
    build_cv.py and career_view.py cvs name the PDF the same way."""
    own = data.get("name") if isinstance(data, dict) else None
    if isinstance(own, str) and own.strip():
        return own
    if person is None:
        import profilelib
        person = profilelib.person(env)["name"]
    return person


def put_pdf(printed, out):
    """The printed PDF's bytes over out: a tmp of this process beside it, then the replace, tried again for about a
    second while another program holds out open (Windows: the PDF open in a viewer, recordlib.retried_replace); then
    one line, exit 1, the old file whole and no tmp left."""
    import recordlib
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    tmp = f"{out}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(printed)
        recordlib.retried_replace(tmp, out)
    except OSError as problem:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise SystemExit(f"{out}: not written ({problem.strerror or type(problem).__name__}): close it where it is "
                         "open (a PDF viewer) and run again") from None


def _listing(folder):
    try:
        return set(os.listdir(folder)) if folder else set()
    except OSError:
        return set()


def pdf_names(json_name, person, env=None):
    """[the new form's PDF name, the older form's when it differs] (jsenv's file_prefixes)."""
    stem = os.path.splitext(json_name)[0]
    if " " not in stem:
        raise SystemExit(f"{json_name}: a CV version is named '<n> <Variant>.json' (example: '2 Backend Lead.json')")
    variant = "-".join(file_words(stem.split(" ", 1)[1])) or stem.split(" ", 1)[1].replace(" ", "-")
    return [f"{who}-CV-{variant}.pdf" for who in (env.file_prefixes(person) if env is not None
                                                 else jsenv.Env.file_prefixes({}, person))]


def older_pdf(json_name, person, env, folder):
    """The PDF under an older form of the name (jsenv.file_prefixes: before 0.83.0, before 0.101.0) when the new form's
    PDF is there too, else "": the reader names it once (check_setup.py)."""
    names, listed = pdf_names(json_name, person, env), _listing(folder)
    return next((n for n in names[1:] if n in listed), "") if names[0] in listed else ""


def chrome_of(env):
    """Chrome's program: CHROME when that file is there, else on PATH (google-chrome, then chrome), else its standard
    install places (CHROME_PATHS); None: none. The one lookup: print_pdf here (the CVs, and the letters of
    make_letter_pdf.py, which calls print_pdf), check_setup.py and cheat_sheet.py call it."""
    chrome = env.get("CHROME")
    if chrome and os.path.exists(chrome):
        return chrome
    return shutil.which("google-chrome") or shutil.which("chrome") \
        or next((c for c in CHROME_PATHS if os.path.exists(c)), None)


def print_pdf(env, page, made):
    """Chrome prints the page to made; a missing Chrome, a failed or slow print: one line, exit 1."""
    chrome = chrome_of(env)
    if not chrome:
        raise SystemExit("Chrome not found: set CHROME in job-search.env")
    try:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                        f"--user-data-dir={os.path.join(os.path.dirname(made), 'profile')}", f"--print-to-pdf={made}",
                        "file:///" + page.replace("\\", "/")], check=True, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"Chrome ({chrome}) ended with exit {e.returncode}: no PDF") from None
    except subprocess.TimeoutExpired:
        raise SystemExit(f"Chrome ({chrome}) did not print in 120 seconds: no PDF") from None
    except OSError as e:
        raise SystemExit(f"Chrome ({chrome}) did not start: {e.strerror or e}") from None


def version(json_path):
    """The CV version's JSON object; a file that is none, or lacks a part the page needs: one line, exit 1."""
    name = os.path.basename(json_path)
    try:
        with open(json_path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise SystemExit(f"{name}: not readable as JSON ({why(e)})") from None
    if not isinstance(data, dict):
        raise SystemExit(f"{name}: not a CV version (a JSON object)")
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise SystemExit(f"{name}: no {', '.join(missing)} (templates/cv-version-example.json has every part)")
    return data


def build(env, json_path, with_photo=True):
    data = version(json_path)
    name = pdf_name(os.path.basename(json_path), cv_person(env, data), env, env.path("CVS_DIR"))
    photo = env.path("PHOTO") if with_photo and env.get("PHOTO") and os.path.exists(env.path("PHOTO")) else None
    footer = env.get("CV_FOOTER", CONSENT)
    out = env.path("CVS_DIR", name if with_photo else name.replace(".pdf", "-no-photo.pdf"))
    # The page holds the whole CV and the photo: the temp folder goes on every way out.
    with tempfile.TemporaryDirectory(prefix="cv_build_", ignore_cleanup_errors=True) as work:
        page = os.path.join(work, "cv.html")
        try:
            text = build_html(data, photo, footer)
        except (KeyError, TypeError, AttributeError, ValueError) as e:  # ValueError: a skills entry no pair
            raise SystemExit(f"{os.path.basename(json_path)}: a part is not as the page reads it "
                             f"({type(e).__name__}: {e})") from None
        with open(page, "w", encoding="utf-8") as f:
            f.write(text)
        # Chrome prints into the temp folder and the PDF is then written over the target and checked there, so an
        # older file with the same name never passes as the new one.
        made = os.path.join(work, "cv.pdf")
        print_pdf(env, page, made)
        printed = open(made, "rb").read() if os.path.isfile(made) else b""
        if printed[:4] != b"%PDF":
            raise SystemExit(f"Chrome did not print {os.path.basename(json_path)}; nothing was written to {out}")
        put_pdf(printed, out)
        if open(out, "rb").read() != printed:
            raise SystemExit(f"The PDF was not written to {out} (the file there is not the one just printed)")
    return out


if __name__ == "__main__":
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):  # the PDF's path is read by the caller: as it is, never "?"
        if hasattr(stream, "reconfigure"):  # a caller that captures it gives no file stream
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if "--env" in args and args.index("--env") + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_arg = args[args.index("--env") + 1] if "--env" in args else None
    names = [a for i, a in enumerate(args) if a not in ("--no-photo", "--env") and (i == 0 or args[i - 1] != "--env")]
    unknown = [a for a in names if a.startswith("--")]
    if unknown:
        sys.exit(f"unknown option {unknown[0]}: build_cv.py --help lists them")
    env = jsenv.load(env_arg, __file__)
    versions = env.path("CV_VERSIONS_DIR")
    if not names and not os.path.isdir(versions):  # 0.83.0: a FileNotFoundError traceback
        sys.exit(f"no CV versions: CV_VERSIONS_DIR ({versions}) is no folder: write one from "
                 "templates/cv-version-example.json")
    names = names or version_files(versions)
    for name in names:
        pdf_name(os.path.basename(name), "", env)  # every name checked before the first build
    for name in names:
        print("built", build(env, os.path.join(versions, os.path.basename(name)), "--no-photo" not in args))
