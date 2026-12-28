"""The text of the postings, saved while they are open: apply/postings/<job id>.md, once each.

read_text.py get <job id> ... [--force]   from each job's own link; --force: over a saved one
read_text.py missing <search file>        every posting of a run's search file that has none
read_text.py take <folder>                the texts an agent read, <folder>/<job id>.txt; one that begins "CLOSED:"
                                          ends the job, "UNREAD:" leaves it; a last line "Apply: <address>" is kept
                                          as the way to apply

A page no script can read (LinkedIn, Himalayas, BambooHR, Zoho, Dover, or one that gave no text) is a line
"chrome | <job id> | <link> | <file>": an agent reads it in the person's Chrome and writes the file, then `take` its
folder. A Greenhouse posting's form is saved beside its text, <job id>.questions.json, for the fit check.
"""

import argparse
import html
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs
import jsenv
import links
import model
import sources
import store
import web
from sources import MIN_TEXT

CHROME_ONLY = (
    "linkedin.com",
    "himalayas.app",
    "bamboohr.com",
    "zohorecruit.com",
    "zohorecruit.eu",
    "zohorecruit.in",
    "dover.com",
)
HEADER = re.compile(r"\A# Job description:[^\n]*\n\s*(?:- \*\*[^\n]*\n)*")
CLOSED = re.compile(
    r"(?i)\b(?:no longer (?:available|accepting|open|active|online)|(?:job|position|posting|page) (?:was )?not found"
    r"|(?:position|job|vacancy|role|posting) (?:has been|is|was) (?:filled|closed|removed)"
    r"|(?:this|the) (?:job|position|posting|vacancy|role) (?:is|has) (?:closed|expired)"
    r"|(?:posting|job|vacancy) (?:has )?expired)\b"
)
# The same words in an open posting: "reviewed until the position is filled", "no longer accepting CVs from agencies".
CONDITION = re.compile(r"(?i)\b(?:until|once|if|when|whenever|after|unless|in case|as soon as)\b[^.!?\n]*$")
EXCEPT = re.compile(r"(?i)\s*(?:applications|candidates|cvs|resumes)?\s*(?:from|via|by|through)\b")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
ENDS = re.compile(
    r"(?i)\b(?:apply\s+(?:by|before)|closing\s+date|closes?\s+on|deadline|applications?\s+close[sd]?(?:\s+on)?)\b"
    r"[^\n\d]{0,30}?"
    rf"(?:(\d{{4}}-\d\d-\d\d)|(\d\d?)(?:st|nd|rd|th)?\s+({'|'.join(MONTHS)})[a-z]*\.?,?\s+(\d{{4}})"
    rf"|({'|'.join(MONTHS)})[a-z]*\.?\s+(\d\d?)(?:st|nd|rd|th)?,?\s+(\d{{4}}))"
)


class Gone(ValueError):
    """The posting is closed: its page says so, or leads elsewhere."""


# --- the files ---


def file_of(env, job_id):
    return env.path("POSTINGS_DIR", f"{job_id}.md")


def form_of(env, job_id):
    return env.path("POSTINGS_DIR", f"{job_id}.questions.json")


def saved(env, job_id):
    """The text kept of a posting, without its head lines; "" for none."""
    try:
        with open(file_of(env, job_id), encoding="utf-8-sig", errors="replace") as f:
            return HEADER.sub("", f.read()).strip()
    except FileNotFoundError:
        return ""


def save(env, job_id, employer, title, link, text, over=False):
    """Never over a text that is there: the page may have closed since."""
    if len(text) < MIN_TEXT or saved(env, job_id) and not over:
        return False
    head = f"# Job description: {employer} - {title}\n\n- **Source:** {link}\n- **Fetched:** {model.today()}\n\n"
    store.write_file(file_of(env, job_id), head + re.sub(r"\n{3,}", "\n\n", text).strip() + "\n")
    return True


def ends_in(text):
    """The day a text gives for the end of the applications, "" for none. Example: "Closing date: 15 December 2026"."""
    found = ENDS.search(text)
    if not found:
        return ""
    iso, day, month, year, month2, day2, year2 = found.groups()
    number = MONTHS.index((month or month2).lower()) + 1 if not iso else 0
    return model.ends_value(iso or f"{year or year2}-{number:02}-{int(day or day2):02}")


# --- one page ---


def by_script(link):
    host = links.site(link)
    return web.web_link(link) and not any(host == h or host.endswith("." + h) for h in CHROME_ONLY)


def fetch(link):
    """(text, end day, form) of a posting's page: from the board's public API, else the page's own data for search
    engines, else its words. Gone when it is closed."""
    host, path = links.site(link), [part for part in urllib.parse.urlsplit(link).path.split("/") if part]
    try:
        answer = from_board(host, path)
    except OSError as fault:
        if getattr(fault, "code", 0) == 404 and "workable" not in host:
            closed("the board answers 404")
        raise
    return answer or from_page(link)


def from_board(host, path):
    """What a board's API says of one posting; None for a link that is no posting of a board read here. Example: the
    path ["acme", "jobs", "12345"] of boards.greenhouse.io."""
    eu = ".eu" if ".eu." in host else ""
    if "greenhouse.io" in host and "jobs" in path[1:-1]:
        at = path.index("jobs", 1)
        board, number = path[at - 1], path[at + 1]
        job = web.json_at(f"https://boards-api{eu}.greenhouse.io/v1/boards/{board}/jobs/{number}?questions=true")
        return sources.greenhouse(job, "").text, "", form(job)
    if "workable.com" in host and "j" in path[1:-1]:
        job = web.json_at(f"https://apply.workable.com/api/v3/accounts/{path[0]}/jobs/{path[path.index('j') + 1]}")
        return sources.text_of(job.get("description"), job.get("requirements"), job.get("benefits")), "", None
    if len(path) < 2:
        return None
    if "lever.co" in host:
        job = web.json_at(f"https://api{eu}.lever.co/v0/postings/{path[0]}/{path[1]}")
        return sources.lever(job, "").text, "", None
    if "ashbyhq.com" in host:  # it has no address for one posting
        listed = web.json_at(sources.ADDRESS["ashby"].format(board=path[0]))["jobs"]
        job = next((j for j in listed if j["id"] == path[1]), None)
        return (sources.ashby(job, "").text if job else closed("not on the board")), "", None
    if "smartrecruiters.com" in host:
        number = path[1].split("-")[0]
        job = web.json_at(f"https://api.smartrecruiters.com/v1/companies/{path[0]}/postings/{number}")
        return sources.smartrecruiters(job, "").text, "", None
    return None


def from_page(link):
    page, landed = web.get(link)
    data = web.job_posting(page)
    text = sources.text_of(html.unescape(str(data.get("description") or "")))
    if not text:
        text = web.to_text(page)
        if moved(link, landed):
            closed(f"it leads to {landed[:80]}")
        said = closed_words(text)
        if said:
            closed(f'its page says "{said}"')
    return text, model.ends_value(data.get("validThrough")), None


def closed(why):
    raise Gone(why)


def moved(link, landed):
    """Whether a link ends on another page of its site: no number of it, else not its last part, is in the address."""
    if landed == link or links.site(link) != links.site(landed):
        return False
    key = urllib.parse.unquote(links.link_key(link))
    marks = re.findall(r"\d{3,}", key.partition("/")[2]) or [key.rstrip("/").rpartition("/")[2]]
    return not any(m in urllib.parse.unquote(landed).lower() for m in marks)


def closed_words(text):
    """The words by which a page says its posting is over, on a short page or at the head of a long one."""
    text = text if len(text) <= 3000 else text[:1500]
    for said in CLOSED.finditer(text):
        if not CONDITION.search(text[max(0, said.start() - 120) : said.start()]) and not EXCEPT.match(text, said.end()):
            return said[0]
    return ""


def form(data):
    """A Greenhouse posting's questions as the fit check answers them: {"open", "letter_field", "questions": [{question,
    kind: fact|free_text|select, options}]}; None for no question. A cover letter field is no question."""
    letter, asked = "no", []
    for item in data.get("questions") or []:
        fields = [f for f in item.get("fields") or [] if f.get("type") != "input_hidden"]
        label = " ".join(str(item.get("label") or "").split())
        if fields and is_letter(label, fields):
            letter = "yes"
        elif fields and label:
            asked.append(question(label, fields))
    return {"open": "yes", "letter_field": letter, "questions": asked} if asked else None


def is_letter(label, fields):
    if str(fields[0].get("name")).startswith("cover_letter"):
        return True
    takes_text = any(f.get("type") in ("input_file", "textarea") for f in fields)
    return takes_text and bool(re.search(r"(?i)\bcover[ -]?letter\b", label))


def question(label, fields):
    first = fields[0]
    options = []
    if first.get("type") in ("multi_value_single_select", "multi_value_multi_select"):
        kind, options = "select", [str(v["label"]) for v in first.get("values") or [] if v.get("label")]
    else:
        kind = "free_text" if first.get("type") == "textarea" else "fact"
    if any(f.get("type") == "input_file" for f in fields) and not str(first.get("name")).startswith("resume"):
        label += " (file upload)"
    return {"question": label, "kind": kind, "options": options}


# --- the commands ---


def read(env, job_id, job, over=False):
    """One job's text by script: "saved", "closed: <why>", or "" when only a person's Chrome can read it. The
    employer's own page is tried before the one it was found on."""
    prep = job.get("prep") or {}
    for link in dict.fromkeys(filter(by_script, (job.get("apply_url"), prep.get("apply_url"), job.get("url")))):
        try:
            text, ends, asked = fetch(link)
        except Gone as fault:
            return f"closed: {fault}"
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as fault:
            print(f"{job_id}: {link[:80]} not read ({web.why(fault)})")
            continue
        if asked:
            store.write_file(form_of(env, job_id), store.to_text(asked))
        if save(env, job_id, job["employer"], job["title"], link, text, over):
            job["ends"] = job.get("ends") or ends or ends_in(text)
            return "saved"
    return ""


def chrome_line(job_id, job, folder):
    link = next((u for u in (job.get("url"), job.get("apply_url")) if u and web.web_link(u)), "no link")
    return f"chrome | {job_id} | {link} | {os.path.join(folder, job_id + '.txt').replace(os.sep, '/')}"


def get(env, ids, over, folder):
    """Reads the jobs' texts and records what the pages say. folder: where an agent puts the ones left to Chrome."""
    said, chrome = {}, []
    held = store.read(env)  # the pages take minutes: the records are opened to write only afterwards
    for job_id in ids:
        job = dict(held.job(job_id) or sys.exit(f"no job {job_id} in the records"))
        if saved(env, job_id) and not over:
            continue
        said[job_id] = (read(env, job_id, job, over), job.get("ends"))
        if not said[job_id][0]:
            chrome.append(chrome_line(job_id, job, folder))
    with store.edit(env) as rec:
        for job_id, (what, ends) in said.items():
            if what.startswith("closed"):
                print(over_now(rec, job_id, what))
            elif ends and job_id in rec.jobs:
                rec.jobs[job_id]["ends"] = ends
    print("\n".join(chrome + [f"texts: {sum(w == 'saved' for w, _ in said.values())} saved, {len(chrome)} for Chrome"]))


def over_now(rec, job_id, why):
    """A posting that is closed ends its job, unless it is sent or over already."""
    if job_id in rec.jobs and model.is_open(rec.jobs[job_id]):
        return "\n".join(jobs.end(rec, job_id, "posting-closed", "", model.shorten(why, model.CAPS["note"])))
    return f"{job_id}: {why[:160]}"


def missing(env, file):
    with open(file, encoding="utf-8-sig") as f:
        found = json.load(f)
    rows = [job for company in found["companies"] for job in company["jobs"]]
    folder = os.path.join(os.path.dirname(os.path.abspath(file)), "texts")
    get(env, [row["id"] for row in rows], False, folder)
    for row in rows:
        row.update(files(env, row["id"]))
    store.write_file(file, store.to_text(found))


def files(env, job_id):
    """The keys of a search file that name a posting's saved text and form."""
    held = {"text_file": file_of(env, job_id), "questions_file": form_of(env, job_id)}
    return {k: v.replace(os.sep, "/") for k, v in held.items() if os.path.isfile(v)}


def take(env, folder):
    count = {"saved": 0, "closed": 0, "unread": 0}
    with store.edit(env) as rec:
        for name in sorted(n for n in os.listdir(folder) if n.endswith(".txt")):
            job_id, job = name[:-4], rec.job(name[:-4])
            with open(os.path.join(folder, name), encoding="utf-8-sig") as f:
                text = f.read().strip()
            if not job:
                print(f"{job_id[:40]}: no such job: left out")
            elif text.startswith("CLOSED:"):
                print(over_now(rec, job_id, "closed: " + " ".join(text[7:].split())))
                count["closed"] += 1
            elif text.startswith("UNREAD:") or len(text) < MIN_TEXT or text.startswith(("{", "[")):
                print(f"unread: {job_id} {' '.join(text.split())[:100]}")
                count["unread"] += 1
            else:
                if job_id in rec.jobs:
                    learned(job, text)
                link = job.get("apply_url") or job["url"]
                count["saved"] += save(env, job_id, job["employer"], job["title"], link, text)
    print("texts: " + ", ".join(f"{n} {k}" for k, n in count.items()))


def learned(job, text):
    """What an agent's text says of an open job besides the ad: the way to apply, and the last day."""
    own = re.search(r"(?m)^Apply: (https?://\S+)\s*$", text)
    if own and links.site(own[1]) != links.site(job["url"]):
        job["apply_url"] = own[1]
    if not job.get("ends") and ends_in(text):
        job["ends"] = ends_in(text)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    p = commands.add_parser("get")
    p.add_argument("ids", nargs="+", metavar="job")
    p.add_argument("--force", action="store_true")
    commands.add_parser("missing").add_argument("file")
    commands.add_parser("take").add_argument("folder")
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command == "get":
        get(env, a.ids, a.force, os.path.join(store.folder(env), "texts"))
    elif a.command == "missing":
        missing(env, a.file)
    else:
        take(env, a.folder)


if __name__ == "__main__":
    main(sys.argv[1:])
