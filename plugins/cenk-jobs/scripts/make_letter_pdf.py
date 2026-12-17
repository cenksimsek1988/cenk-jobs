"""Render one tailored cover letter to PDF with headless Chrome, for upload to a job application form.

Usage: python -I make_letter_pdf.py [--env <job-search.env>] --company "Acme" --role "Engineering Manager"
           --body body.txt [--variant "<CV variant>" | --title "<headline>"] [--out-dir <folder>]
       --job-file <prepared-jobs json> --job <id> in place of --company and --role: both from that file (the
           workflow's agents use this, so no posting text is typed into a command)
       --job-file <file> --job <id> --write-back: also writes the body's path and the PDF's into that job of the
           file, as letter_txt and letter_pdf (forward slashes), so no agent changes the JSON for a letter; a second
           line says so: "letter_txt and letter_pdf written into job <id> of <file>", or "unchanged: job <id> of
           <file> already holds both paths" when a second run finds them there (the file is then not written); a
           file that is no JSON any more once the PDF is built: one line and exit 1, the paths not written
The body file holds the letter's paragraphs (UTF-8, blank line between paragraphs), from "Dear ..." to the sign-off
line, without the signature block. Prints the absolute path of the PDF it wrote.
The name, the name on top and the contact line come from the person's profile (profilelib.person: person.name, in
capitals, and "<city> · <phone> · <email> · <LinkedIn>"), unless job-search.env sets PERSON_NAME, NAME_ON_CV or
CONTACT_LINE; the output folder and Chrome from job-search.env (LETTERS_DIR, CHROME). The script is the same for every
person. A letter with no name known stops (exit 1). The date is today's: build the PDF on the day it is sent.
The headline under the name: --title, else the title of the CV version named by --variant (match the CV sent with the
letter: "Backend Lead", "2 Backend Lead.json" or "<First>-<Last>-CV-Backend-Lead.pdf"), else LETTER_TITLE.
A relative --out-dir or --body is taken from the main folder (JOB_SEARCH_HOME), like every path in job-search.env.
Chrome writes the PDF into a temporary folder first; it is then written over the target (tried again for about a
second while another program holds it open) and checked there, and the script fails (exit 1) when the target was not
rewritten, so an older file with the same name never passes as new.
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import jsenv  # noqa: E402  (jsenv.py sits next to this script)
import profilelib  # noqa: E402
from build_cv import file_words, print_pdf, put_pdf, why  # noqa: E402  (one Chrome lookup and one file-name rule with the CVs)

cli.helped(__doc__, __file__)
for _stream in (sys.stdout, sys.stderr):  # the PDF's path is read by the caller: as it is, never a traceback
    if hasattr(_stream, 'reconfigure'):  # a caller that captures it gives no file stream
        _stream.reconfigure(encoding='utf-8', errors='replace')
_ARGS = sys.argv[1:]
if '--env' in _ARGS and _ARGS.index('--env') + 1 >= len(_ARGS):
    sys.exit(cli.usage(__doc__, __file__))
ENV = jsenv.load(_ARGS[_ARGS.index('--env') + 1] if '--env' in _ARGS else None, __file__)
WHO = profilelib.person(ENV)
if not WHO['name']:
    sys.exit('no name for the letter: set person.name in the profile (profilelib.py set person.name \'"<name>"\'), '
             'or PERSON_NAME in job-search.env')
PERSON = WHO['name']


def letter_name(folder, slug):
    """'<First>-<Last>-Cover-Letter-<slug>.pdf': the name the folder already holds for this letter (a letter built
    before 0.83.0 keeps its older form, by the folder's own names), else the new form (jsenv's file_prefixes, the CV
    rule)."""
    names = [p + '-Cover-Letter-' + slug + '.pdf' for p in ENV.file_prefixes(PERSON)]
    try:
        listed = set(os.listdir(folder))
    except OSError:
        listed = set()
    return next((n for n in names if n in listed), names[0])


OUT_DIR = ENV.path('LETTERS_DIR')

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 22mm 20mm; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0b2334; font-size: 10.8pt; line-height: 1.45; }}
h1 {{ font-size: 22pt; margin: 0; letter-spacing: .5px; }}
.title {{ font-weight: 600; margin: 2px 0 2px; }}
.contact {{ font-size: 9.6pt; color: #33475b; margin-bottom: 18px; border-bottom: 2px solid #1d6b81; padding-bottom: 8px; }}
.meta {{ margin-bottom: 14px; }}
p {{ margin: 0 0 10px; text-align: left; }}
.sign {{ margin-top: 16px; }}
</style></head><body>
<h1>{name_on_cv}</h1>
<div class="title">{title}</div>
<div class="contact">{contact}</div>
<div class="meta">{date}<br>{company}<br>Re: {role}</div>
{body}
<div class="sign">{person}</div>
</body></html>"""


def from_home(path):
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(ENV.home, path))


def variant_title(variant):
    """The 'title' of the CV version whose file or variant name matches (e.g. 'Backend Lead')."""
    def key(text):
        text = os.path.splitext(os.path.basename(text))[0]
        text = text.split('-CV-', 1)[-1]                      # <First>-<Last>-CV-<Variant>.pdf
        text = re.sub(r'^\d+\s+', '', text)                   # <n> <Variant>.json
        return jsenv.plain(re.sub(r'[\s_-]+', ' ', text).strip())
    folder = ENV.path('CV_VERSIONS_DIR')
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith('.json') and name[0].isdigit() and key(name) == key(variant):
            try:
                with open(os.path.join(folder, name), encoding='utf-8-sig') as f:
                    data = json.load(f)
            except (OSError, ValueError) as problem:
                raise SystemExit(f'{name}: not readable as JSON ({why(problem)})') from None
            return data.get('title', '') if isinstance(data, dict) else ''
    raise SystemExit(f'No CV version matches --variant {variant!r} in {folder}')


def write_back(path, job_id, paths):
    """paths ({letter_txt, letter_pdf}) into the job job_id of the prepared-jobs file at path. True when the file was
    written, False when the job already holds both. The file keeps its indent (1 when it is one line) and is read
    again right before it is replaced: a change another command made meanwhile (a second letter of the same
    employer) is never lost. A file that cannot be read any more, or is no prepared-jobs JSON any more (it was one
    when the letter was built), ends the script in one line (exit 1): the PDF is written, the paths are not."""
    for _ in range(5):
        try:
            with open(path, 'rb') as f:
                raw = f.read()
            prepared = json.loads(raw.decode('utf-8-sig'))
        except (OSError, ValueError) as problem:  # UnicodeDecodeError and JSONDecodeError are ValueErrors
            raise SystemExit(f'{path}: not readable as JSON any more ({type(problem).__name__}): the PDF is '
                             'written, letter_txt and letter_pdf are not written back') from None
        jobs = prepared.get('jobs') if isinstance(prepared, dict) else None
        if not isinstance(jobs, list):
            raise SystemExit(f'{path}: not a prepared-jobs file any more: the PDF is written, letter_txt and '
                             'letter_pdf are not written back')
        job = next((j for j in jobs if isinstance(j, dict) and str(j.get('id')) == job_id), None)
        if job is None:
            raise SystemExit(f'{path}: no job {job_id!r}: nothing written back')
        if all(job.get(key) == value for key, value in paths.items()):
            return False
        job.update(paths)
        lines = raw.decode('utf-8-sig').splitlines()
        indent = (len(lines[1]) - len(lines[1].lstrip(' '))) if len(lines) > 1 else 0
        with open(path, 'rb') as f:
            moved = f.read() != raw
        if moved:
            continue
        import recordlib  # the one whole-file write: a tmp of this process, the replace tried again a moment
        recordlib.write_file(path, json.dumps(prepared, ensure_ascii=False, indent=indent or 1) + '\n')
        return True
    raise SystemExit(f'{path}: changed five times while the letter paths were written: run the command again')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--company')
    ap.add_argument('--role')
    # The company and the role from the prepared-jobs file, never typed into a command: a posting's text in a shell
    # line could run as a command ("$(...)") or lose its accents (Git Bash on Windows).
    ap.add_argument('--job-file')
    ap.add_argument('--job')
    # The letter's two paths into that job of the file (0.63.0): the writer and the reviewer no longer type them.
    ap.add_argument('--write-back', action='store_true')
    ap.add_argument('--body', required=True)
    ap.add_argument('--env', default=None)  # read above, before the page is built
    # The headline under the name; match it to the CV variant sent with the letter.
    ap.add_argument('--title', default=None)
    ap.add_argument('--variant', default=None)
    # One folder per job keeps the upload's file name clean when a company has several openings.
    ap.add_argument('--out-dir', default=OUT_DIR)
    a = ap.parse_args()
    if a.job_file or a.job:
        if not (a.job_file and a.job) or a.company or a.role:
            raise SystemExit('--job-file <prepared json> --job <id> together, without --company and --role')
        try:
            with open(from_home(a.job_file), encoding='utf-8-sig') as f:
                prepared = json.load(f)
        except (OSError, ValueError) as problem:
            raise SystemExit(f'{a.job_file}: not readable as JSON ({why(problem)}): no letter built') \
                from None
        jobs = prepared.get('jobs') if isinstance(prepared, dict) else None
        if not isinstance(jobs, list):
            raise SystemExit(f'{a.job_file}: not a prepared-jobs file')
        job = next((j for j in jobs if isinstance(j, dict) and str(j.get('id')) == a.job), None)
        if job is None or not isinstance(prepared.get('company'), str) or not prepared['company'] \
                or not isinstance(job.get('title'), str) or not job['title']:
            raise SystemExit(f'{a.job_file}: no job {a.job!r} with a title, or no company name')
        a.company, a.role = prepared['company'], job['title']
    elif a.write_back:
        raise SystemExit('--write-back goes with --job-file <prepared json> --job <id>: it writes into that file')
    elif not (a.company and a.role):
        raise SystemExit('--company and --role, or --job-file and --job')
    title = a.title if a.title is not None else (variant_title(a.variant) if a.variant else ENV.get('LETTER_TITLE', ''))
    try:
        with open(from_home(a.body), encoding='utf-8-sig') as f:
            text = f.read().strip()
    except (OSError, ValueError) as problem:
        raise SystemExit(f'{a.body}: the body is not readable as UTF-8 text ({type(problem).__name__}): no letter '
                         'built') from None
    paras = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    if not paras:
        raise SystemExit(f'{a.body}: the body file is empty: no letter built')
    body = '\n'.join('<p>' + html.escape(p).replace('\n', '<br>') + '</p>' for p in paras)
    page = PAGE.format(date=datetime.date.today().strftime('%d %B %Y'), title=html.escape(title), company=html.escape(a.company),
                       role=html.escape(a.role), body=body, name_on_cv=html.escape(WHO['name_on_cv']),
                       contact=html.escape(WHO['contact_line']), person=html.escape(PERSON))
    out_dir = from_home(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    # Accents folded to their plain letters (an umlaut-u name gives the same slug as its plain-u twin); a name that
    # loses a letter or digit with no plain form (Cyrillic, Greek) gets a short hash of itself, so two such names
    # never share a file. Punctuation and signs outside ASCII are dropped with no hash.
    slug = re.sub(r'[^A-Za-z0-9]+', '-', ' '.join(file_words(a.company))).strip('-')[:40] or 'Company'
    if any(c.isalnum() and not c.isascii() for c in jsenv.fold(a.company)):
        slug += '-' + hashlib.sha256(a.company.encode('utf-8')).hexdigest()[:8]
    out = os.path.join(out_dir, letter_name(out_dir, slug))
    # A file Chrome still holds in its temp profile never fails the letter after its PDF is written.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = os.path.join(tmp, 'letter.html')
        made = os.path.join(tmp, 'letter.pdf')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(page)
        # Chrome gets an absolute path in its own temp folder: a relative one is resolved from Chrome's working
        # folder, not ours, so the PDF could land elsewhere while an old file at the target looked fine.
        print_pdf(ENV, src, made)
        with open(made, 'rb') if os.path.isfile(made) else open(os.devnull, 'rb') as f:
            printed = f.read()
        if printed[:4] != b'%PDF':
            raise SystemExit('Chrome did not print the letter; nothing was written to ' + out)
        put_pdf(printed, out)  # a tmp and a replace, tried again while a viewer holds the PDF open
    with open(out, 'rb') as f:
        if hashlib.sha256(f.read()).digest() != hashlib.sha256(printed).digest():
            raise SystemExit('The PDF was not written to ' + out + ' (the file there is not the one just printed)')
    print(out)
    if a.write_back:
        slash = lambda p: p.replace(os.sep, '/')  # noqa: E731
        wrote = write_back(from_home(a.job_file), a.job, {'letter_txt': slash(from_home(a.body)),
                                                          'letter_pdf': slash(out)})
        name = os.path.basename(a.job_file)
        print(f'letter_txt and letter_pdf written into job {a.job} of {name}' if wrote
              else f'unchanged: job {a.job} of {name} already holds both paths')


if __name__ == '__main__':
    main()
