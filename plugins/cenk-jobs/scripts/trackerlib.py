"""Shared reading of the tracker, used by track.py, build_app_folders.py, logins.py and export_dashboard.py so all
name jobs, notes, dates and logins alike.

Two tracker shapes are read: {jobs: [...]} (the plugin's: one flat row per job, its note in "note") and
{companies: [{name, verdict, hits, jobs: [{..., prep: {...}}]}]} (an older, richer one: a job's note is "outcome").

flat_jobs(tracker)   every job as one flat dict, from either shape.
entries(tracker)     every job as (company name, the job's own dict), for scripts that change jobs in place;
                     note_key(tracker) names the field that holds a job's note in that shape.
companies(tracker)   every job as (company dict, job dict); in the flat shape the company dict is {"name": ...}.
needs_of(prep)       the open points only the person can answer ("needs", or an older "needs_<name>" list), as stored;
                     open_needs(prep): without the optional consents, which nobody waits for (0.103.0).
as_result(value)     a workflow journal's result: JSON text, a Python dict's text, or the path of the JSON file an
                     agent wrote (result_file(value) gives that path); read alike by track.py sync and tune.py.
waits_on_person(s)   True for statuses where the person must act: account-needed, needs-person, needs-captcha and
                     any other "needs-<word>" (an older tracker may name the person, e.g. "needs-jane").
date_in(text)        the first "<day> <month> [<year>]" in a note as YYYY-MM-DD: the year written, else the newest such
                     day not after today (notes such as "3 Nov: sent on Greenhouse" carry no year); "" when there is
                     none.
applied_on(job, note) the job's "applied" date, else the first date in its note.
login_of(job)        the id of the sign-in a job waits on: its waits_on login when set (track.py wait), else an
                     older row's own "login" field, else its platform
                     with the company for platforms where each employer has its own account (Workday,
                     SuccessFactors, Cornerstone, a company's own site), else the shared platform, else the
                     apply link's site. A job board is a login only when its own form is the way to apply
                     (LinkedIn Easy Apply, Indeed Apply); a board that forwards to the employer's site gives ""
                     until `track.py wait <id> account-needed ... login=<site>` names the site. Example: platform
                     "linkedin" -> ""; "LinkedIn Easy Apply" -> itself; "LinkedIn to company site" -> "company site
                     · <employer>".
site_key(row)        one key per site, however its login rows are named: a job board by its name ("LinkedIn Easy
                     Apply" and "linkedin" are one), any other site by its name in lower case.

A job's own to-do items are its "todo" list, kept in the summary row: [{kind, text, where, link, due, login, since,
session, owner, question, closes}]. TODO_KINDS names the kinds; "waiting" means the next move is the employer's.
closes_of(todo, job) (0.115.0) what takes a to-do out: its "closes" (CLOSES), else its kind's default; moves_of(job,
                     entry, tasks) what moved on a job, as the dashboard's to-do checks read it.
pipeline_entry(pipeline, id) a job's PIPELINE entry; one with "same_as" takes the stage, date and steps of the entry
                     it names, where it has none of its own.
ended(job, pipeline) (how, date) when a job is over, else ("", ""): by its tracker status (ENDED_STATUS; no date,
                     the row holds none) or, for a sent job, by its PIPELINE stage (ENDED_STAGE) with that date.
no_answer(job, entry, today, others) (0.86.0) True when a sent job never answered has its last word (last_word: its
                     sent day, its process's other jobs' and its receipt mail's date, the latest) more than
                     NO_ANSWER_DAYS days before today: the one rule of the PIPELINE stage no-answer (WAITING_STAGE:
                     pending and no-answer). answered(entry): a hiring step, or a stage other than empty, pending or
                     no-answer; the one rule of "the employer answered".
step_done(step)      the date a PIPELINE step was done ("yes" when no date is known), "" when it is not done: its
                     "done" field (a date, written by track.py step <id> done), else a "how" that says done (older
                     records: records.py check names each one).
step_closed(step)    (0.88.0) the word of a step's closed state: "done", "cancelled" or "not held" (a past step that
                     never took place), "" for an open step; every reader of a step's state asks it.
screened_on, screen_fresh: an employer's last full check (its tracker company's "screened") and whether it counts
                     (SCREEN_AGE_DAYS); waited_from(job): the status a wait goes back to.
The vocabularies (STATUSES, TODO_KINDS) come from templates/schemas/tracker.schema.json, where each is listed once.
is_open, is_waiting, is_to_send, is_ready, is_sent, is_ended, is_over: the status groups (schema: status_<group>).
reason_code(job)     an ended job's reason code (REASONS, 0.67.0), "" when none or unknown: then the note's words count.
fit_reason(reason)   (code, detail) of a fit skip's reason. platform_key, mode_key, cv_variant: free text to a key.
CAPS, capped, shorten (0.68.0): the caps on free text at the write; known_pairs: key=value arguments by known keys;
set_login: a login row's new state (logins.py set, track.py signed-in).

A split tracker (track.py split) keeps one summary row per job and per company; the rest sits in a detail file
named by the row's "details" key (a path relative to the tracker's folder). Only this module knows that layout:
read_detail(path, row)       the detail of a row, {} when the row has no "details" key (an unsplit tracker).
expand_row(path, row)        a job row with its detail merged back: the row as it was before the split (plus its
                             "details" key). The row itself when it has no detail. expand_company likewise.
collapse_row(path, row, full, company_shape, defer=False)
                             write a changed merged job back, in place: the detail file and the summary row. A row
                             without a "details" key keeps everything inline. defer: the detail file is staged, and
                             flush_details() writes it under the tracker's lock after the base check.
expand(tracker, path) / collapse(tracker, path, defer=False)
                             the same for every row, for a command that works on the whole tracker.
split_tracker(tracker, names)  the summary tracker and the detail files, for the rows not split yet.
A job's summary row holds what flat_jobs needs (title, apply_url, platform, needs, resolved with flat_jobs's
precedence); its detail holds prep, history and earlier. A company's detail holds ties*, hits, not_counted, checks.
"""
import ast
import functools
import copy
import datetime
import hashlib
import json
import os
import re
import sys
import urllib.parse

import jsenv
import recordlib

# Pay figures and salary or rate phrases: masked in every file other people may read (dashboard, usage report).
# A range is one match, so "EUR 70-90k" leaves no "-90k" behind (seen: a posted range in a note, 6 Nov 2026).
# Currency codes stand alone ("12 European" is not pay); TRY and the other newer codes only in capitals ("try 2
# times" is not pay); "euro" and "euros" spelled out. CAD, TL and INR also name other things ("3 CAD models", "a TL
# role"): they count only beside a figure of four digits or more, or one with k. A figure's thousands may be spaced
# ("90 000", also a no-break space) or marked with "'" ("120'000"), and end in ",-". After a pay word (pay, paid,
# offer, ask, band, range, expected, wants, comp, TC, OTE, budget, and the Italian, German, Spanish, French and
# Turkish words: _PAY_WORDS) a figure counts with k, or with four digits or more; "<n>k gross|net|base|brutto|RAL"
# counts alone; so do a range of two k figures ("90k-110k posted") and a figure an hour ("80 an hour", two digits or
# more) or a day (three or more). A count stays: "50k-100k employees", "wants 5k users", "3 a day". Seen in the hunt
# of 30 Nov 2026: "pay 90 [private]" left "90" readable; in the whole read of 15 Dec 2026: "expected 95k", "RAL
# 45.000", "60.000 brutto", "80 an hour" readable.
_SEP = r"[' \u00a0\u202f]"  # a thousands mark between groups of three digits
_CUR = (r"(?:(?<![A-Za-z])(?:EUR|USD|GBP|SEK|CHF|euros?|(?-i:TRY|PLN|NOK|DKK|CZK|HUF|AUD|JPY))(?![A-Za-z])"
        r"|€|\$|£|₺|₹|¥|zł)")
_WEAK = r"(?<![A-Za-z])(?-i:CAD|TL|INR)(?![A-Za-z])"
_NUM = r"\d[\d.,]*(?:" + _SEP + r"\d{3}(?!\d))*(?:,-)?(?:\s?[kK](?![a-z]))?"
_BIG = (r"(?:(?:\d{1,3}(?:[.,]|" + _SEP + r")\d{3}(?!\d)(?:(?:[.,]|" + _SEP + r")\d{3}(?!\d))*|\d{4,})(?:[.,]\d{1,2}(?!\d))?"
        r"(?:,-)?(?:\s?[kK](?![a-z]))?|\d[\d.,]*\s?[kK](?![a-z]))")
_TO = r"\s?(?:-|–|—|to)\s?"
_RANGE = _NUM + r"(?:" + _TO + r"(?:" + _CUR + r"\s?)?" + _NUM + r")?"
_PER = r"(?:/|per\s|an?\s)"  # "/h", "per hour", "a year", "an hour"
_UNIT = r"(?:\s?" + _PER + r"\s?(?:h|hr|hour|day|month|year|yr|annum)\b)?"
_TAIL = r"(?:\s?(?:k€|" + _CUR + r"|" + _WEAK + r"))?" + _UNIT  # a currency or unit after a pay word's figure
# A k figure followed by what it counts is no pay: "90k users", "50k-100k employees", "wants 5k users".
_COUNT = (r"(?!\s*(?:users?|people|persons?|employees?|staff|customers?|clients?|members?|followers?|subscribers?"
          r"|downloads?|installs?|requests?|rows?|records?|lines?|stars?|views?|visits?|visitors?|devices?|jobs?"
          r"|postings?|applicants?|candidates?|words?|items?|orders?|transactions?|events?|messages?|tests?)\b)")
# Pay words before a figure (case is ignored): English, then Italian, German, Spanish, French, Turkish.
_PAY_WORDS = (r"pays?|paid|offer(?:s|ed)?|ask(?:s|ed|ing)?|band|range|expect(?:s|ed|ing|ations?)?|wants?|wanted"
              r"|comp|compensation|TC|OTE|budget"
              r"|RAL|stipendio|retribuzione|Gehalt|Jahresgehalt|Lohn|salario|sueldo|salaire|rémunération"
              r"|maaş|ücret")
# The pay word is PAY's one kind of group: no_pay keeps it ("the posting pays EUR 80,000 a year" -> "the posting pays
# [private]").
_WORD = r"(\b(?:" + _PAY_WORDS + r")\b)[^.;\d]{0,20}?"
# After a figure: "85k gross", "60.000 brutto", "45k RAL".
_AFTER = r"(?:gross|net|base|brutto|netto|lordo|lordi|netti|RAL)\b"
# A figure after a pay word: one with a thousands mark ("90 000", "95.000", "120'000"), five digits or more ("asked
# 85000"), or four when k, a currency or a unit follows ("pay 4500 EUR"); never a date or a year ("asked 2026-11-20",
# "offered 2026", "offer 2026/27": the dashboard shows such notes).
_PAYBIG = (r"(?:\d{1,3}(?:(?:[.,]|" + _SEP + r")\d{3}(?!\d))+(?:[.,]\d{1,2}(?!\d))?(?:,-)?(?:\s?[kK](?![a-z]))?"
           r"|(?:\d{5,}(?:[.,]\d{1,2}(?!\d))?(?:,-)?(?:\s?[kK](?![a-z]))?"
           r"|\d{4}(?:\s?[kK](?![a-z])|(?=\s?(?:k€|" + _CUR + r"|" + _WEAK
           + r"|" + _PER + r"\s?(?:h|hr|hour|day|month|year|yr|annum)\b))))(?![-/]\d{2}(?!\d)))")
_KFIG = r"\d[\d.,]*\s?[kK](?![a-z])"  # "90k", "92.5 k"
PAY = re.compile(r"(?i)" + _CUR + r"\s?" + _RANGE + r"(?:\s?" + _CUR + r")?" + _UNIT
                 + r"|" + _RANGE + r"\s?(?:k€|" + _CUR + r")" + _UNIT
                 + r"|" + _WEAK + r"\s?" + _BIG + r"(?:" + _TO + _BIG + r")?" + _UNIT
                 + r"|" + _BIG + r"(?:" + _TO + _BIG + r")?\s?" + _WEAK + _UNIT
                 + r"|" + _RANGE + r"\s?/\s?(?:h|hr|hour|day|month|year)\b"
                 # after a pay word: "they pay 90k", "pay 90 to 100k", "base 120k", "pay is 90 000" ("90k users" stays)
                 + r"|" + _WORD.replace("|band|", "|band|base|") + r"(?:\d[\d.,]*\s?[kK]?" + _TO + r")?" + _KFIG
                 + _COUNT + _TAIL
                 + r"|" + _WORD + _PAYBIG + r"(?:" + _TO + _PAYBIG + r")?" + _TAIL
                 + r"|(?:\d[\d.,]*\s?[kK]?" + _TO + r")?(?:" + _KFIG + r"|" + _PAYBIG + r")\s?" + _AFTER
                 # a range of two k figures: "90k-110k posted"; a figure an hour or a day: "80 an hour", "650 per day"
                 + r"|(?<![\w.,])" + _KFIG + _TO + _KFIG + _COUNT + _TAIL
                 + r"|(?<![\w.,])(?:\d+" + _TO + r")?\d{2,}(?:[.,]\d{1,2})?\s?(?:an|per)\s(?:hour|hr)\b"
                 + r"|(?<![\w.,])(?:\d+" + _TO + r")?\d{3,}(?:[.,]\d{1,2})?\s?(?:a|per)\s(?:day)\b"
                 + r"|\bsalary\b[^.;]*|\brate\b[^.;]*\d[^.;]*")  # whole words: "Moderate" is not pay
PER_EMPLOYER = re.compile(r"(?i)workday|successfactors|cornerstone|taleo|icims|oracle|phenom|company site|careers site")
# Job boards: their posting only forwards to the employer's own site, where the person signs in and applies
# (seen: a LinkedIn link given as an employer's Workday sign-in, 6 Nov 2026).
JOB_BOARD = re.compile(r"(?i)^https?://([a-z0-9-]+\.)*(linkedin\.com|indeed\.com|glassdoor\.[a-z.]+|stepstone\.[a-z.]+|"
                       r"infojobs\.net|monster\.[a-z.]+)(/|$)")
BOARD_NAME = re.compile(r"(?i)linkedin|indeed|glassdoor|stepstone|infojobs|monster")
# A board's own application form: the only case where a board's sign-in blocks an application.
ON_BOARD = re.compile(r"(?i)easy apply|indeed apply")
# The note logins.py sync gives a row it makes; such a row records a wait, not a check of the sign-in.
SYNC_NOTE = "an application waits on this site's sign-in or account"


def made_by_sync(row):
    """A login row logins.py sync made: its origin, or an older row's note (before origin existed)."""
    return row.get("origin") == "sync" if row.get("origin") else (row.get("note") or "").startswith(SYNC_NOTE)
# Printed by every script that changes a record the two pages show (RULES/run.md, "Dashboard").
PAGES_BEHIND = 'pages behind: refresh both (RULES/run.md, "Dashboard")'
# The question a job unread in two runs in a row gets once (0.88.0), in place of a third wait (track.py sync asks it):
# its text after "<employer> · <title>: ", and its answers (questions.py record: skip ends the job, apply goes on, and
# the funnel then prepares it unread: workflow_args.py, track.py sync).
UNREAD_ASK = "the posting could not be read in two runs. Prepare it unread, or skip it?"
UNREAD_OPTIONS = "apply:Prepare it unread|skip:Skip it"
_UNREAD_ANSWERS = {}


def unread_answers(env):
    """The jobs of the UNREAD_ASK questions on the Questions page (QUESTIONS), read once a process: {"asked": every
    one asked, in any state; "apply": answered Prepare it unread; "skip": answered Skip it; "broken": "" or the line
    for a file that cannot be read, which counts as none asked}. Example: {"asked": {"P1"}, "apply": {"P1"}, ...}."""
    if env.file not in _UNREAD_ANSWERS:
        out = {"asked": set(), "apply": set(), "skip": set(), "broken": ""}
        try:
            held = recordlib.load(env, "questions", {"questions": {}})[0]
        except ValueError as problem:
            held, out["broken"] = {}, recordlib.broken(env, recordlib.path(env, "questions"), problem)
        held = held.get("questions") if isinstance(held, dict) else None
        for q in (held or {}).values() if isinstance(held, dict) else ():
            if not isinstance(q, dict) or not str(q.get("text") or "").endswith(UNREAD_ASK):
                continue
            jobs = {str(j) for j in q.get("jobs") or [] if isinstance(j, str)}
            out["asked"] |= jobs
            given = q.get("answer") if isinstance(q.get("answer"), dict) else {}
            if q.get("status") == "answered" and given.get("answer") in ("apply", "skip"):
                out[given["answer"]] |= jobs
        _UNREAD_ANSWERS[env.file] = out
    return _UNREAD_ANSWERS[env.file]
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
# A day is never taken out of a longer number ("2026 Nov 3" holds none); a year written after the month is read. A
# month in any case ("3 nov"), each with its own long form: "2 Jane" holds none; May with its capital only ("step 1 may
# be skipped" holds none).
DAY_MONTH = re.compile(r"(?i)(?<!\d)(\d{1,2})\s*(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|(?-i:May|MAY)|june?|july?"
                       r"|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?![a-z])"
                       r"(?:,?\s+((?:19|20)\d\d)(?!\d))?")


DETAILS = "details"
META = "_split"  # in a job's detail file: how to rebuild the row exactly (see split_job)
JOB_DETAIL_KEYS = ("prep", "history", "earlier")
COMPANY_DETAIL_EXACT = ("hits", "not_counted", "checks")  # and every key starting with "ties"


def is_company_shape(tracker):
    return "jobs" not in tracker and "companies" in tracker


def entries(tracker):
    if is_company_shape(tracker):
        return [(c.get("name", ""), j) for c in tracker["companies"] for j in c.get("jobs", [])]
    return [(j.get("company", ""), j) for j in tracker.get("jobs", [])]


def companies(tracker):
    if is_company_shape(tracker):
        return [(c, j) for c in tracker["companies"] for j in c.get("jobs", [])]
    return [({"name": j.get("company", "")}, j) for j in tracker.get("jobs", [])]


def note_key(tracker):
    # The older shape keeps a job's note in "outcome"; writing "note" there would hide it from that shape's tools.
    return "outcome" if is_company_shape(tracker) else "note"


def needs_of(prep):
    if prep.get("needs"):
        return prep["needs"]
    return next((v for k, v in prep.items() if k.startswith("needs_") and isinstance(v, list)), [])


# An optional consent a form offers (0.103.0): never ticked, so it is nobody's open point. A need that says the form
# requires it is kept, and so is one about the privacy notice or the processing of the application.
CONSENT_NEED = re.compile(r"(?i)\b(consent|agree|permission to (contact|record|keep|store|share|use)|opt[ -]?in|"
                          r"subscribe|(may|to) contact me|be contacted|keep my (data|cv|details))\b")
OPTIONAL_KIND = re.compile(r"(?i)\boptional(ly)?\b|\bnot required\b|\bnewsletter|\bjob alerts?\b|"
                           r"\bmarketing (messages?|e-?mails?|communications?|materials?|purposes|consent|calls?)\b|"
                           r"\btalent (pool|community|network|bank)\b|\b(future|other|later|similar) (job|role|"
                           r"position|opportunit|opening|vacanc|career)|"
                           r"\b(by|via|through|receive) (sms|whatsapp|text messages?)\b|"
                           r"\bcontacted\b.*\b(\d+|two|three|five|ten) (years?|months?)\b")
REQUIRED_WORD = re.compile(r"(?i)(?<!not )\b(required|mandatory|must be ticked|obligatory)\b|\bprivacy\b|"
                           r"\bprocess(ing|ed)?\b|\bcodes?\b|\b(sign|log)(ing)?[ -]?in\b|\bnumber\b")
# A need's kind ("fact: ...") that is a question or a step of the person's, whatever words it holds; a statement to
# tick has none or one of the others ("pledge: ", "consent: "). "fact: consent to ..." is a statement too.
NO_STATEMENT = re.compile(r"(?i)\s*(?!pledge|(optional )?consent|optional|tick|checkbox|statement)[a-z_-]+( [a-z_-]+)?:"
                          r"(?!\s*(optional[: ]+)?(i )?consent to\b)")


def optional_consent(need):
    """True for an open point that is only a consent the person may leave off. Example: "pledge: I consent to be
    contacted about other roles for 10 years" -> True; "pledge: I agree to the privacy notice (required)", "fact: Does
    an agreement limit your future roles?" and "essay: Why us?" -> False."""
    text = str(need)
    return bool(CONSENT_NEED.search(text) and OPTIONAL_KIND.search(text)) and not (REQUIRED_WORD.search(text)
                                                                                   or NO_STATEMENT.match(text))


def open_needs(prep):
    """needs_of without its optional consents: what a queue, a brief or a page shows as the person's open points.
    track.py sync stores a list without them; one stored before 0.103.0 stays as it is, for the split and the merge,
    which compare it whole."""
    return [n for n in needs_of(prep) if not optional_consent(n)]


def parse_value(value):
    """A journal's result: JSON text, or a Python dict's text (some workflow runs wrote that), or already a dict."""
    if not isinstance(value, str):
        return value
    for reader in (json.loads, ast.literal_eval):
        try:
            return reader(value)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):  # TypeError: "{[1]: 2}"
            continue
    return value


def result_file(value):
    """The JSON file a prep agent's reply names, or "": a whole line, quoted or not, or an absolute path after a
    word; a Git Bash path counts as its Windows one. Example: "Wrote C:/run/acme-1.json", or "/c/run/acme-1.json"."""
    if isinstance(value, str):
        for line in value.splitlines():
            line = line.strip().strip("\"'`").strip()
            # Every place a path may start, so "and/or C:/run/acme-1.json" still finds the file.
            found = [m.group(1) for m in re.finditer(r"(?=((?:[A-Za-z]:[\\/]|/).*?\.json))", line)]
            for path in (line, *found):
                for candidate in (path, re.sub(r"^/([A-Za-z])/", r"\1:/", path)):
                    if candidate.lower().endswith(".json") and os.path.isfile(candidate):
                        return candidate
    return ""


def as_result(value):
    """A journal's result as track.py sync and tune.py read it. A prep agent replies with the path of the JSON file it
    wrote instead of the JSON itself (result_file): that file's content. A file that cannot be read or is no JSON is
    no result: the reply stays a text, and track.py sync holds its jobs for the next run."""
    value = parse_value(value)
    path = result_file(value)
    if path:
        try:
            with open(path, encoding="utf-8-sig") as f:
                return json.load(f)
        except (OSError, ValueError):
            return value
    return value


def no_pay(text):
    """The text with each pay figure or phrase as "[private]"; a pay word before a figure stays."""
    masked = PAY.sub(lambda m: " ".join([g for g in m.groups() if g] + ["[private]"]), text or "")
    return re.sub(r"\s{2,}", " ", masked).strip()


# --- caps on free text (0.68.0), counted in characters at the write ----------------------------------------------
# A command that writes a plan or a wish refuses a text over its cap; one that records what already happened (an
# application sent, an outcome, a step done, a sign-in, an ending) cuts it at a word's end and writes the record.
# A text already in a record is left as it is. Example: "the note is 163 characters, the cap is 120: shorten it".
CAPS = {"note": 120, "to-do": 120, "wait": 80, "step name": 60, "outcome reason": 120, "question": 200,
        "waits text": 80, "login note": 120, "not_fit text": 120}


def shortened(text, cap):
    """(text, whole_words): the text whole when it fits cap characters, else cut at a word's end with "..." to at
    most cap characters, never after a digit or a piece of a link (a word holding "://"): such a word goes too.
    whole_words is False only when no word's end is left, so the cut is at the cap, inside a word. Example:
    shortened("pay 90 000 EUR a year", 15) -> ("pay...", True)."""
    text = str(text or "")
    if len(text) <= cap:
        return text, True
    head = text[:cap - 3]
    words = head.split(" ")
    if text[cap - 3] != " ":
        words = words[:-1]  # the last one is cut: it goes
    while words:
        last = words[-1].rstrip(" ,;:-")
        if last and not last[-1].isdigit() and "://" not in last:
            break
        words = words[:-1]
    kept = " ".join(words).rstrip(" ,;:-")
    if not kept.strip():
        return head + "...", False
    return kept + "...", True


def shorten(text, cap):
    """The text of shortened(text, cap). Example: shorten("one two three", 10) -> "one two..."."""
    return shortened(text, cap)[0]


def capped(what, text, event):
    """The text a command writes, against the cap CAPS[what]: whole when it fits; over it, refused in one line on a
    wish (exit 1, nothing written) or, on an event, cut (shorten) with one line that says so."""
    cap, text = CAPS[what], str(text or "")
    if len(text) <= cap:
        return text
    if not event:
        sys.exit(f"the {what} is {len(text)} characters, the cap is {cap}: shorten it")
    out, whole = shortened(text, cap)
    print(f"the {what} was cut to {cap} characters (it had {len(text)})"
          + ("" if whole else ", inside its one word"))
    return out


def known_pairs(pairs, known, event, command):
    """[(key, value)] of key=value arguments whose key is one of known. Another key (or no "=") is refused with the
    known ones on a wish (exit 1); on an event it is left out and named in one line, its value never echoed."""
    out = []
    for pair in pairs:
        key, eq, value = str(pair).partition("=")
        if eq and key in known:
            out.append((key, value))
            continue
        name = (key if eq else no_pay(str(pair))[:30]) + ("=" if eq else "")
        if not event:
            sys.exit(f"{command} takes {', '.join(k + '=' for k in known)}: got {name}")
        print(f"left out: {name} is no key of {command} (known: {', '.join(known)})")
    return out


def set_login(rows, login_id, status, note, extra, now):
    """A login row's new state, as logins.py set writes it (track.py signed-in too): its earlier state kept in its
    history when it changes, origin claude unless extra names another, the extra keys, then status, note and the
    time. rows: {id: row}; a new id gets a site row. Returns the row."""
    row = rows.setdefault(login_id, {"id": login_id, "name": login_id, "kind": "site", "jobs": []})
    # Keep the earlier state: the old note is often the only record of what was seen and when.
    if "status" in row and (row["status"], row.get("note", "")) != (status, note):
        row.setdefault("history", []).append({k: row[k] for k in ("checked", "status", "note", "origin")
                                              if k in row})
    row["origin"] = "claude"  # origin=person in extra when the person said it
    for key, value in extra:
        row[key] = value
    row.update(status=status, note=note, checked=now)
    return row


# The status groups, each listed once in tracker.schema.json ($defs status_<group>). A helper is membership only;
# waits_on_person also takes an older "needs-<word>" status. Example: is_ended("skipped") -> True.
STATUS_GROUPS = {g: recordlib.vocabulary("tracker", "status_" + g)
                 for g in ("open", "waiting", "to_send", "ready", "sent", "ended")}


def is_open(status):
    """Not sent and not ended: found, pending, to-apply and the waiting ones."""
    return status in STATUS_GROUPS["open"]


def is_waiting(status):
    """Waits on the person: account-needed, needs-person, needs-captcha."""
    return status in STATUS_GROUPS["waiting"]


def is_to_send(status):
    """A fit not sent yet: pending, to-apply and the waiting ones."""
    return status in STATUS_GROUPS["to_send"]


def is_ready(status):
    """Prepared: to-apply and the waiting ones."""
    return status in STATUS_GROUPS["ready"]


def is_sent(status):
    return status in STATUS_GROUPS["sent"]


def is_ended(status):
    """Over before it was sent: excluded, closed, declined, skipped, failed."""
    return status in STATUS_GROUPS["ended"]


def is_over(status):
    """Sent or ended: nothing about getting it sent is left."""
    return is_sent(status) or is_ended(status)


def waits_on_person(status):
    return is_waiting(status) or (status or "").startswith("needs-")


def waits_on_account(job):
    """Waits on a site's sign-in: account-needed, or sent with a wait of kind account (0.101.0: track.py wait leaves a
    sent job submitted). The one test of logins.py sync and remove, loginlib's view and track.py signed-in."""
    held = job.get("waits_on") if isinstance(job.get("waits_on"), dict) else {}
    return job.get("status") == "account-needed" or is_sent(job.get("status")) and held.get("kind") == "account"


# A job's to-do kinds. "waiting": the next move is the employer's (shown in Hiring steps, never in Do now). Each
# to-do names what takes it out (0.115.0, closes_of): waiting an answer, working hand, any other the job's next step
# (sent) or its sending or end (not sent). Example: track.py todo J1 add waiting "feedback" closes=answer.
TODO_KINDS = recordlib.vocabulary("tracker", "todo_kind")
TODO_OWNERS = recordlib.vocabulary("tracker", "todo_owner")  # 0.96.0: whose the to-do is; person when absent
STEP_KINDS = recordlib.vocabulary("tracker", "step_kind")  # 0.96.0: a hiring step's kind, a field
STEP_RESULTS = recordlib.vocabulary("tracker", "step_result")  # 0.104.0: what came of a held step
TASK_STEPS = ("task", "test", "ai-interview")  # the kinds that are tasks: a deadline, a Do now row when coming
# The kind track.py step add gives a step written with no kind=, and migrate_records.py --records-2 an older step: by
# whole words of its name, the first that matches. No reader looks at the name. Example: "AI interview" ->
# ai-interview, "Online assessment" -> test, "Take-home task" -> task, "Platform architecture interview" ->
# interview, "Offer call" -> offer, "Detailed CV requested" -> task (0.97.0: a request for documents is a task).
_STEP_WORDS = (("ai-interview", re.compile(r"(?i)\bai interview\b")),
               ("offer", re.compile(r"(?i)\boffers?\b")),
               ("test", re.compile(r"(?i)\b(?:tests?|assessments?|questionnaires?)\b")),
               ("task", re.compile(r"(?i)\b(?:tasks?|assignments?|forms?|challenges?|take-home|video interview)\b")),
               ("interview", re.compile(r"(?i)\binterviews?\b")),
               ("call", re.compile(r"(?i)\b(?:calls?|phone|screen(?:ing)?|chat)\b")),
               # last: a request for documents is a task, after interview and call ("Interview requested": interview)
               ("task", re.compile(r"(?i)\b(?:requests?|requested|cvs?|documents?|references)\b")))


def step_kind_of(name):
    """The kind of a step named so (see _STEP_WORDS), "other" when no word matches."""
    return next((kind for kind, words in _STEP_WORDS if words.search(str(name or ""))), "other")


# 0.96.0: a rejection's reason that says the role itself ended is "closed" (RULES/hiring-steps.md, Outcomes): track.py
# outcome refuses it as rejected, and migrate_records.py --records-2 moves an older one to closed. No reader looks at
# the words. Example: "the position has been filled".
CLOSED_WORDS = re.compile(r"(?i)\b(?:filled|no longer (?:open|available|hiring)|(?:position|role|posting|vacancy|job)"
                          r" (?:has been |was |is )?(?:closed|cancell?ed|withdrawn|put on hold|on hold|paused))\b")


# 0.96.0: a to-do text written as Claude's own ("Claude: score the fit"): refused by track.py todo add, and moved to
# owner claude by migrate_records.py --records-2. No reader looks at the words.
CLAUDE_PREFIX = re.compile(r"(?i)^\s*claude\s*:\s*")


def todo_text(todo):
    """A to-do's text without an older "Claude:" prefix (records 2 cuts it): Claude's own to-dos are found by their
    text before and after the migration. Example: "Claude: calendar event for step 2" is "calendar event for step 2"."""
    return CLAUDE_PREFIX.sub("", str(todo.get("text") or "")) if isinstance(todo, dict) else ""
ENDED_STATUS = STATUS_GROUPS["ended"]  # tracker statuses: over before it was sent
# Every tracker status the plugin knows; another one (an older "needs-<name>") is a records.py check shape line.
STATUSES = recordlib.vocabulary("tracker", "status")
ENDED_STAGE = ("rejected", "closed", "declined")  # PIPELINE stages: over after it was sent
# The PIPELINE stages of a sent job no employer answered yet (0.86.0): pending, then no-answer once its last word is
# NO_ANSWER_DAYS days old (no_answer, the one rule). One tuple: whatever moves a pending job on (a hiring step, an
# outcome) moves a no-answer one on the same way. A missing stage is pending.
WAITING_STAGE = ("pending", "no-answer")
NO_ANSWER_DAYS = 14

# --- an ended job's reason code (0.67.0), beside its note -------------------------------------------------------------
REASONS = recordlib.vocabulary("tracker", "reason")
# The status track.py end sets for each code.
REASON_STATUS = {"fit-hard": "skipped", "fit-cut-apply-fits": "skipped", "fit-cut-long-shots": "skipped",
                 "fit-skip": "skipped", "pay-band": "skipped", "duplicate": "skipped", "repost": "skipped",
                 "location": "skipped", "paid-plan": "skipped", "employer-limit": "skipped",
                 "employer-excluded": "excluded", "posting-closed": "closed", "person-declined": "declined",
                 "failed": "failed", "other": "skipped"}
DETAIL_MAX = 60
FIT_CODES = ("fit-hard", "fit-cut-apply-fits", "fit-cut-long-shots", "fit-skip")  # a skip by the fit check
OWN_CODES = ("fit-hard", "fit-cut-apply-fits", "fit-cut-long-shots")  # a skip grade() made itself
_CUT = re.compile(r"(long-shot|weak): \d+ soft gap.*\((LONG_SHOTS_PER_DAY|WEAK_PER_DAY)=0\)")


def reason_code(job):
    """The row's reason code, "" when it has none, one this plugin does not know (a newer one wrote it), or one
    whose status is not the row's (another writer changed the status and left the code): the reader then reads the
    note's words, as before 0.67.0. Example: reason repost on a found row -> ""."""
    code = job.get("reason") if isinstance(job, dict) else None
    if not (isinstance(code, str) and code in REASONS):
        return ""
    return code if REASON_STATUS[code] == job.get("status") else ""


def reason_detail(job):
    return str(job.get("reason_detail") or "") if reason_code(job) else ""


def fit_reason(reason):
    """(code, detail) of a fit skip's reason as choices.grade and the fit check write it, "fit: " or not. Example:
    "long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): Go" -> ("fit-cut-long-shots", "LONG_SHOTS_PER_DAY")."""
    text = re.sub(r"^fit:\s*", "", str(reason or "").strip())
    if text.startswith("a hard gap"):
        return "fit-hard", ""
    if text.startswith("not a high fit (APPLY_FITS=high)"):
        return "fit-cut-apply-fits", "APPLY_FITS"
    cut = _CUT.match(text)
    if cut:  # the key by the first word, as choices.setting_cut reads it: a weak fit's cut is WEAK_PER_DAY's
        return "fit-cut-long-shots", "WEAK_PER_DAY" if cut.group(1) == "weak" else "LONG_SHOTS_PER_DAY"
    return "fit-skip", ""


WEAK_FIT = re.compile(r"(?i)(fit:\s*)?weak fit\b")  # the older score grade's note (before 0.46.0): reopen --weak


def is_fit_note(note):
    """True when a skip's note is the fit check's own (0.80.0, one rule for reposts.py and the migration's reason
    code): it starts with "fit:", or fit_reason knows its words (a hard gap, a setting's cut: the run writes them with
    and without "fit: "), or it is the older score grade's "weak fit" note. Example: "a hard gap: on-site" -> True;
    "a duplicate" -> False."""
    text = str(note or "").strip()
    return text.startswith("fit:") or fit_reason(text)[0] != "fit-skip" or bool(WEAK_FIT.match(text))


def set_reason(job, code, detail=""):
    """The code and its detail on a row (or a history row); no code: both removed."""
    if code:
        job["reason"] = code
        if detail:
            job["reason_detail"] = detail
        else:
            job.pop("reason_detail", None)
    else:
        job.pop("reason", None)
        job.pop("reason_detail", None)


# --- three enums (0.67.0), each beside the free field it will replace ----------------------------------------------
PLATFORM_KEYS = recordlib.vocabulary("tracker", "platform_key")
MODES = recordlib.vocabulary("tracker", "mode_key")
# In order: the first that matches the platform's first part (login_of's split) names it.
_PLATFORM = (("linkedin-easy-apply", r"easy apply"), ("greenhouse", r"greenhouse"), ("ashby", r"\bashby"),
             ("lever", r"\blever\b"), ("workday", r"workday"), ("workable", r"\bworkable\b"),
             ("teamtailor", r"team ?tailor"), ("smartrecruiters", r"smart ?recruiters"), ("recruitee", r"recruitee"),
             ("personio", r"personio"), ("bamboohr", r"bamboo ?hr"), ("successfactors", r"success ?factors"),
             ("himalayas", r"himalayas"), ("indeed", r"\bindeed\b"), ("email", r"\be-?mail\b|@"),
             ("company-site", r"company'?s? (?:own )?(?:careers? )?(?:site|page|website)|careers? (?:site|page)|"
                              r"\bown site\b|employer'?s? (?:own )?(?:site|website)"),
             ("linkedin", r"linked ?in"))


def platform_key(text):
    """The platform key of a free platform text, "other" when none matches (never a guess). Example: "LinkedIn
    Easy Apply" -> "linkedin-easy-apply"; "LinkedIn to company site" -> "company-site"; "Acme Jobs" -> "other"."""
    text = str(text or "")
    first = re.split(r"[(;,]", text)[0].strip() or text
    return next((key for key, words in _PLATFORM if re.search("(?i)" + words, first)), "other")


def mode_key(text):
    """remote, hybrid or on-site when the text names one of them alone (hybrid with office days is hybrid), else
    unknown. Example: "Rome, hybrid" -> "hybrid"; "Remote or hybrid" -> "unknown"."""
    text = str(text or "")
    if re.search(r"(?i)\b(?:not|non|no)[- ]+(?:fully[- ]+)?(?:remote|hybrid|on[- ]?site)\b", text):
        return "unknown"  # a negation is never read as the mode it names: "Oslo, not remote", "non-remote"
    remote = re.search(r"(?i)\bremote\b|\bwork from home\b|\bwfh\b", text)
    hybrid = re.search(r"(?i)\bhybrid\b", text)
    site = re.search(r"(?i)\bon[- ]?site\b|\bin[- ]office\b|\boffice[- ]based\b|\bin person\b", text)
    if hybrid and not remote:
        return "hybrid"
    if remote and not hybrid and not site:
        return "remote"
    if site and not remote and not hybrid:
        return "on-site"
    return "unknown"


def _variant_key(text):
    """A CV variant's name, file or PDF as make_letter_pdf.py reads it. Example: "Jane-Doe-CV-Backend-Lead.pdf",
    "2 Backend Lead.json" and "backend lead" -> "backend lead"."""
    # Only a file's extension goes: "Sr. Frontend" keeps its dot (splitext cut it to "Sr").
    text = re.sub(r"(?i)\.(pdf|json|docx?|odt|rtf|txt|md|tex|html?)$", "",
                  os.path.basename(str(text or "").strip().replace("\\", "/")))
    text = text.split("-CV-", 1)[-1]
    text = re.sub(r"^\d+\s+", "", text)
    return jsenv.plain(re.sub(r"[\s_-]+", " ", text).strip())


def cv_variants(env):
    """The CV variants of CV_VERSIONS_DIR ("<n> <Variant>.json"), as career_view.py cvs names them; () when none."""
    folder = env.path("CV_VERSIONS_DIR") if env.get("CV_VERSIONS_DIR") else ""
    names = sorted(n for n in os.listdir(folder) if n.endswith(".json") and n[0].isdigit()) \
        if folder and os.path.isdir(folder) else []
    return tuple(os.path.splitext(n)[0].split(" ", 1)[1] for n in names if " " in os.path.splitext(n)[0])


def cv_variant(text, variants):
    """The variant of variants that a variant name, CV file or PDF path names, "other" when none (never a guess)."""
    key = _variant_key(text)
    return next((v for v in variants if key and _variant_key(v) == key), "other")


ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
# "done" in a step's "how" (older records) only at its start, right after ",", ";" or ":", or with a date after it:
# "phone, done 2026-11-10", "Done", "call: done". A plan's "send it when done", "must be done by Friday" is open
# (the hunt of 30 Nov 2026: a new step's how ended it the day it was added). 0.98.0: only migrate_records.py
# --records-2 and records.py check read it (done_in_how); step_done reads the step's "done" alone.
_DONE_WORD = re.compile(r"(?i)(?:^|[,;:])\s*done\b|\bdone\s+\d{4}-\d{2}-\d{2}")


def pipeline_entry(pipeline, job_id):
    """A job's PIPELINE entry, its same_as entry's keys under its own; {} for none, and for a line that is no entry
    (0.80.0: an "_about" text, a value that is no object, gave a crash)."""
    own = (pipeline or {}).get(job_id) or {}
    if not isinstance(own, dict):
        return {}
    same = own.get("same_as")
    shared = (pipeline or {}).get(same) or {} if same and isinstance(same, str) else {}  # a list named no entry
    return dict(shared, **own) if isinstance(shared, dict) and shared else own


def ended(job, pipeline=None):
    status = job.get("status") or ""
    if is_ended(status):
        return status, ""
    entry = pipeline_entry(pipeline, job.get("id"))
    if entry.get("stage") in ENDED_STAGE:
        rejected = entry.get("rejected") if isinstance(entry.get("rejected"), dict) else {}
        return entry["stage"], str(entry.get("date") or rejected.get("date") or "")[:10]
    return "", ""


def answered(entry):
    """True when the employer answered (0.86.0, the one rule of questions.py's and the export's ask about a
    discuss employer, feedback.py's silence and track.py replies): a job's PIPELINE entry holds a hiring step, or a
    stage other than empty, pending or no-answer (Moving forward, rejected, closed, declined). A receipt mail, the No
    answer stage and no entry are no answer. Example: {"stage": "no-answer", "receipt": {...}} -> False."""
    entry = entry if isinstance(entry, dict) else {}
    return bool(entry.get("steps")) or (entry.get("stage") or "pending") not in WAITING_STAGE


def last_word(job, entry, others=()):
    """The day of a sent job's last word (0.86.0): the latest of its sent day (the row's applied) and its receipt
    mail's date (its PIPELINE entry's receipt, track.py received); others: the other jobs of its process (same_as),
    whose sent days count too. "" when none is a date. Example: applied 2026-11-01, a receipt of 2026-11-10
    -> "2026-11-10"."""
    receipt = entry.get("receipt") if isinstance(entry, dict) and isinstance(entry.get("receipt"), dict) else {}
    days = [str(day or "")[:10] for day in [receipt.get("date")] + [j.get("applied") for j in (job, *others)]]
    return max((day for day in days if ISO_DATE.fullmatch(day)), default="")


def no_answer(job, entry, today, others=()):
    """True when a sent job is No answer on today (YYYY-MM-DD), the one rule every script asks (0.86.0): sent
    (submitted), never answered (answered), and its last word (last_word) more than NO_ANSWER_DAYS days before today.
    No sent day: never. entry: the job's PIPELINE entry (pipeline_entry). others (the design): the other jobs
    that share its process (same_as) share its stage, so the wait counts from the latest last word across them: the
    newest application restarts it, and no job is No answer before its own sent day is 14 days old. Example: sent
    2026-11-01, no receipt, no step: No answer from 2026-11-16; a receipt mail of 2026-11-10: from 2026-11-25; a
    second job of the process sent 2026-11-12: from 2026-11-27."""
    entry = entry if isinstance(entry, dict) else {}
    if not is_sent(job.get("status")) or answered(entry):
        return False
    word = last_word(job, entry, others)
    try:
        return bool(word) and (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(word)).days \
            > NO_ANSWER_DAYS
    except ValueError:  # a day that is no date of the calendar (2026-11-31)
        return False


# --- the posting's end (0.89.0) ---------------------------------------------------------------------------------------
# A job's "ends": the day or time its posting closes (an ISO date, or a date-time with its offset). A sign-in ask of a
# job that ends (SIGN_IN_TASKS task items, a click to-do, a sign-in wait) is first on the Questions page and in Do
# now, its line naming the end; within ENDS_URGENT of it Urgent (RULES/urgent.md); past it, the job closes
# (track.py ends --apply). Times are the computer's zone: the plugin has no zone setting.
SIGN_IN_TASKS = ("sign-in", "sign-up")
ENDS_URGENT = datetime.timedelta(hours=24)
# A click to-do that is a sign-in: its text names one. Example: "Sign in to Acme's portal", "Log in on Workday",
# "Create the account on Greenhouse"; never "Click confirm in Acme's email".
SIGN_IN_TEXT = re.compile(r"(?i)\b(?:sign(?:ing)?[ -]?(?:in|up|on)|log(?:ging)?[ -]?(?:in|on)"
                          r"|create (?:an |the |your )?account)\b")


def sign_in_todo(todo):
    """True for a to-do that is a sign-in ask: a click (or a to-do of a sign-in kind) whose text names a sign-in."""
    if not isinstance(todo, dict):
        return False
    kind = todo.get("kind") or "todo"
    return kind in SIGN_IN_TASKS or kind == "click" and bool(SIGN_IN_TEXT.search(str(todo.get("text") or "")))


def ends_at(job):
    """(the end as a time in the computer's zone, whether it names a time of day) of a job's "ends", or None: none, or
    one that is no ISO date or date-time. A date alone ends at the end of that day. Example: "2026-12-04T20:00+01:00"
    -> (20:00 that day in Rome, True); "2026-12-04" -> (23:59 local, False)."""
    raw = str((job or {}).get("ends") or "").strip()
    if not raw:
        return None
    try:
        if ISO_DATE.fullmatch(raw):
            day = datetime.date.fromisoformat(raw)
            return datetime.datetime.combine(day, datetime.time(23, 59)).astimezone(), False
        return datetime.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(), True
    except (ValueError, OverflowError):
        return None


def ends_text(end, now):
    """The end as an ask's line names it: "today 20:00", "tomorrow 09:30", "2026-12-07 20:00", a date alone without
    its time ("today"). end: ends_at's pair; now: an aware time."""
    at, timed = end
    days = (at.date() - now.astimezone().date()).days
    word = "today" if days == 0 else "tomorrow" if days == 1 else at.date().isoformat()
    return f"{word} {at:%H:%M}" if timed else word


def ends_kind(end, now):
    """"past" once the end passed, "urgent" within ENDS_URGENT of it, else "soon"."""
    left = end[0] - now
    return "past" if left.total_seconds() <= 0 else "urgent" if left <= ENDS_URGENT else "soon"


def sign_in_asks(job, tasks):
    """A job's open sign-in asks: the open task items of SIGN_IN_TASKS that name it (tasks: QUESTIONS' questions
    object), its click to-dos that are a sign-in (sign_in_todo), its sign-in wait (account-needed). Example:
    ["t-sign-in-to-acme", "to-do 2", "account-needed"]."""
    out = [qid for qid, q in (tasks or {}).items() if isinstance(q, dict) and q.get("kind") == "task"
           and q.get("status") == "open" and q.get("task") in SIGN_IN_TASKS and job.get("id") in (q.get("jobs") or [])]
    out += [f"to-do {n}" for n, t in enumerate(job.get("todo") or [], 1) if sign_in_todo(t)]
    return out + (["account-needed"] if job.get("status") == "account-needed" else [])


def process_owner(pipeline, job_id):
    """The id of the job whose PIPELINE entry holds this job's process: the job its same_as names (text), else its
    own (0.86.0). Example: J2 {"same_as": "J1"} -> "J1"."""
    own = (pipeline or {}).get(job_id)
    same = own.get("same_as") if isinstance(own, dict) else None
    return same if isinstance(same, str) and same else job_id


def process_jobs(rows, pipeline):
    """{process owner's id: the job rows of that process, the owner's own first} (0.86.0): the one way track.py
    no-answer and the overview get a process's jobs, so the move and the overview read the same last word. Example:
    J1 and J2 {"same_as": "J1"} -> {"J1": [J1, J2]}."""
    out = {}
    for job in rows:
        out.setdefault(process_owner(pipeline, job.get("id")), []).append(job)
    for owner, jobs in out.items():
        jobs.sort(key=lambda j: j.get("id") != owner)  # stable: the others keep the rows' order
    return out


def step_done(step):
    """The step's done date from its "done" (its date when "done" holds none, "yes" with neither); "" when open.
    0.98.0: a "done" in its how text is not read here (done_in_how, for --records-2)."""
    done = step.get("done")
    if done:
        found = ISO_DATE.search(str(done))
        return found.group(0) if found else str(step.get("date") or "yes")[:10]
    return ""


def done_in_how(step):
    """An open step's done date from the word in its how (_DONE_WORD: the date after it, else the step's date, else
    "yes"); "" for none. Example: {"date": "2026-11-09", "how": "phone, done 2026-11-10"}: "2026-11-10"."""
    if step.get("done"):
        return ""
    how = str(step.get("how") or "")
    said = _DONE_WORD.search(how)
    if not said:
        return ""
    found = ISO_DATE.search(how[said.end():])
    return found.group(0) if found else str(step.get("date") or "yes")[:10]


# A step's three closed states (0.88.0): done, cancelled, and not held (a past step that never took place: its date
# kept, the process open, waiting for a new date). The newest one written stands: track.py step writes one and takes
# the other two out.
STEP_STATES = (("done", "done"), ("cancelled", "cancelled"), ("not_held", "not held"))


def step_closed(step):
    """The word of a step's closed state, "" for an open one: "cancelled", "not held", else "done" (step_done: its
    done date, or an older how that says done). Every reader of a step's state asks this. Example: {"date":
    "2026-12-01", "not_held": "2026-12-02"} -> "not held"."""
    if not isinstance(step, dict):
        return ""
    if step.get("cancelled"):
        return "cancelled"
    if step.get("not_held"):
        return "not held"
    return "done" if step_done(step) else ""


# The full employer check before a first hiring step (RULES/employers.md): track.py sync writes the company's
# "screened" date when the check completed (a clean screen, or a second check after it); one at most this many days
# old counts, else the check runs again (approved 20 Nov 2026). workflow_args.py --screen and track.py step read it.
SCREEN_AGE_DAYS = 90
# Claude's own to-dos, owner claude (0.96.0: the text holds no "Claude:"; records 2 cuts it from an older one).
FULL_CHECK_TODO = "full employer check before the step"  # the Claude to-do of a first step (0.88.0)
EVENT_TODO = "calendar event for step {n}"  # a confirmed step with no event (run.py checks; step set event=)
_EVENT_TEXT = re.compile(r"calendar event for step (\d+)")  # EVENT_TODO's texts, with the step's number

# --- what takes a to-do out (0.115.0): its "closes", <on>[@employer] ------------------------------------------------
# step: a hiring step added to the job (track.py step add), or a Questions task item added for it with job=; answer:
# a step, an outcome or a receipt recorded for it (the employer moved); status: the job sent or ended (a joined
# job's: sent; an end is no move of the employer's); login:<site>:
# track.py signed-in; question:<id>: its answer (questions.py); check: the full employer check (sync); event: the
# step's calendar event recorded (step set event=); hand: todo done alone (a working to-do). The job's own moves
# count, a step or an answer on any job of its process (PIPELINE same_as) too; @employer: the same move on any job
# at its employer or one joined to it (employerlib.joined). Example: closes=step@employer. The pattern is the schema's.
CLOSES = re.compile(recordlib.schema("tracker")["$defs"]["closes"]["pattern"])
CLOSES_ON = ("step", "answer", "status")  # the moves track.py's closer and the dashboard's to-do checks read


def closes_of(todo, job):
    """A to-do's condition: its own "closes" when it is one, else its default (a row written before 0.115.0, a hand
    edit): check for FULL_CHECK_TODO, event for EVENT_TODO, question:<id> for one naming its question, login:<site>
    for a click naming its site, answer for waiting, hand for working; any other: step on a sent job, status on one
    not sent. Example: {"kind": "waiting", "text": "feedback on the take-home"} -> "answer"."""
    if not isinstance(todo, dict):
        return ""
    own = todo.get("closes")
    if isinstance(own, str) and CLOSES.fullmatch(own):
        return own
    text, kind = todo_text(todo), todo.get("kind") or "todo"
    if text == FULL_CHECK_TODO:
        return "check"
    if _EVENT_TEXT.fullmatch(text):
        return "event"
    if isinstance(todo.get("question"), str) and todo["question"].strip():
        return f"question:{todo['question'].strip()}"
    if kind == "click" and isinstance(todo.get("login"), str) and todo["login"].strip():
        return f"login:{todo['login'].strip()}"
    if kind in ("waiting", "working"):
        return {"waiting": "answer", "working": "hand"}[kind]
    return "step" if is_sent((job or {}).get("status")) else "status"


def closes_fault(value, item):
    """Why a closes= value may not go on a to-do item ({kind, text, owner, login, question} as todo add makes it),
    "" when it may (0.115.0). Each named condition is one its closer reads: check and event are the plugin's own
    to-dos, by their text; login:<site> a click naming that site; question:<id> the question it names; hand a working
    to-do. Example: closes=hand on a todo -> "closes=hand is a working to-do's: ..."."""
    if not CLOSES.fullmatch(value):
        return (f"closes is <on>[@employer] (on: {', '.join(CLOSES_ON)}), login:<site>, question:<id>, check, event "
                f"or hand: got {value[:40]!r}")
    text, kind = todo_text(item), item.get("kind") or "todo"
    if value == "hand" and kind != "working":
        return "closes=hand is a working to-do's: todo done alone takes it out"
    if value == "check" and text != FULL_CHECK_TODO:
        return f'closes=check is the to-do "{FULL_CHECK_TODO}"\'s (track.py sync takes it out)'
    if value == "event" and not _EVENT_TEXT.fullmatch(text):
        return f'closes=event is the to-do "{EVENT_TODO}"\'s (step set event= takes it out)'
    site = value[6:] if value.startswith("login:") else None
    if site is not None and (kind != "click" or item.get("login") not in (None, "", site)):
        return "closes=login:<site> is a click to-do's, its login= that site (track.py signed-in takes it out)"
    asked = value[9:] if value.startswith("question:") else None
    if asked is not None and item.get("question") not in (None, "", asked):
        return "closes=question:<id> names the question the to-do names"
    return ""


def event_step(todo):
    """The step number an EVENT_TODO names, else 0."""
    found = _EVENT_TEXT.fullmatch(todo_text(todo))
    return int(found.group(1)) if found else 0


def moves_of(job, entry, tasks=()):
    """What moved on a job, as the dashboard's to-do checks read the records (0.115.0): [(day, move, sure)], move one of
    CLOSES_ON. A hiring step: step and answer, on its "added" day (sure), else (one written before 0.115.0: when is
    not known) on its date or due day, not sure. An outcome and a receipt: answer, on their date. A Questions task item
    naming the job (tasks: their asked days): step. Sent (ended after it or not): status on its sent day; an end
    alone is no move (status@employer reads a joined job's sending). Example: a step added 2026-12-16 ->
    [("2026-12-16", "step", True), ("2026-12-16", "answer", True)]."""
    out = []
    entry = entry if isinstance(entry, dict) else {}
    for step in entry.get("steps") if isinstance(entry.get("steps"), list) else []:
        if not isinstance(step, dict):
            continue
        added = str(step.get("added") or "")[:10]
        sure = bool(ISO_DATE.fullmatch(added))
        day = added if sure else str(step.get("date") or step.get("due") or "")[:10]
        if ISO_DATE.fullmatch(day):
            out += [(day, "step", sure), (day, "answer", sure)]
    receipt = entry.get("receipt") if isinstance(entry.get("receipt"), dict) else {}
    for day in (str(entry.get("date") or "")[:10] if entry.get("stage") in ENDED_STAGE else "",
                str(receipt.get("date") or "")[:10]):
        if ISO_DATE.fullmatch(day):
            out.append((day, "answer", True))
    out += [(str(day)[:10], "step", True) for day in tasks if ISO_DATE.fullmatch(str(day)[:10])]
    status = job.get("status") if isinstance(job, dict) else ""
    day = str(job.get("applied") or "")[:10] if is_sent(status) or is_ended(status) else ""  # its sending alone
    if ISO_DATE.fullmatch(day):
        out.append((day, "status", True))
    return out


def screened_on(tracker, name):
    """The date of an employer's last full check ("screened" on its tracker company row), "" when none."""
    return next((str(c.get("screened") or "")[:10] for c in (tracker or {}).get("companies") or []
                 if isinstance(c, dict) and c.get("name") == name), "")


def screen_fresh(when, today):
    """True when a full check of that date is at most SCREEN_AGE_DAYS old on today (both YYYY-MM-DD); an unreadable
    date counts as none."""
    try:
        age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(when)).days if when else None
    except ValueError:
        return False
    return age is not None and age <= SCREEN_AGE_DAYS


def screen_need(when, today, recheck):
    """The employer check an employer needs before a first hiring step, one rule for workflow_args.py --screen,
    track.py step and employer.py recheck-running (0.95.0): "full" when its last full check is older than
    SCREEN_AGE_DAYS or has no date; "own" when that check is fresh but a second check is due (recheck: its
    categories, employerlib.recheck_of); "" when none is. Example: screened 10 days ago, defence due -> "own"."""
    if not screen_fresh(when, today):
        return "full"
    return "own" if recheck else ""


def held_titles(row):
    """{title: the day it was held} of a Remote Rocketship row's titles held for having no page in two runs in a row
    (0.88.0: searches.py no-page keeps "no_page" on the row: {title: {"runs", "run", "held"}}); one rule for
    searches.py and collect_postings.py."""
    kept = row.get("no_page") if isinstance(row.get("no_page"), dict) else {}
    return {t: str(v.get("held")) for t, v in kept.items() if isinstance(v, dict) and v.get("held")}


def waited_from(job):
    """The status a waiting job goes back to when its wait is over: the newest open or sent, not waiting status in its
    history; pending without one (track.py signed-in, questions.py record). Sent (0.101.0): a job made to wait after
    its sending, before track.py wait kept it submitted, is never queued again."""
    return next((h.get("status") for h in reversed(job.get("history") or [])
                 if isinstance(h, dict) and (is_open(h.get("status")) or is_sent(h.get("status")))
                 and not is_waiting(h.get("status"))), "pending")


def flat_jobs(tracker):
    """Every job as one flat dict; opens no detail file (a split row already holds the resolved fields)."""
    if "jobs" in tracker:
        return [dict(j, apply_url=j.get("apply_url") or j.get("url", "")) for j in tracker["jobs"]]
    out = []
    for company in tracker.get("companies", []):
        for job in company.get("jobs", []):
            if job.get(DETAILS):
                out.append(dict(job, company=job.get("company") or company.get("name", ""), title=job.get("title", ""),
                                apply_url=job.get("apply_url") or job.get("url", ""), platform=job.get("platform") or "",
                                needs=job.get("needs") or []))
                continue
            prep = job.get("prep") or {}
            out.append(dict(job, company=job.get("company") or company.get("name", ""),
                            title=prep.get("title") or job.get("title", ""),
                            apply_url=job.get("apply_url") or prep.get("apply_url") or job.get("url", ""),
                            platform=job.get("platform") or prep.get("platform") or "",
                            needs=needs_of(prep)))
    return out


def date_in(text, today=None):
    m = DAY_MONTH.search(text or "")
    if not m:
        return ""
    day, month = int(m.group(1)), MONTHS.index(m.group(2)[:3].lower()) + 1
    today = today or datetime.date.today()
    # A note tells what happened: its day is the newest one not after today (before 30 Nov 2026 the nearest, so
    # "20 May: sent" read in November was next May), or the year the note writes (19xx or 20xx); a written day after
    # today is none ("interview 15 Dec 2026" read in November).
    for year in [int(m.group(3))] if m.group(3) else range(today.year, today.year - 5, -1):
        try:
            d = datetime.date(year, month, day)
        except ValueError:
            continue
        if d <= today:
            return d.isoformat()
    return ""


def applied_on(job, note_field="note"):
    """The job's applied date, else the first date in its note; a note's day before the row's own date (the day it
    was found) is no sent date: "". Example: a row found on 2026-11-20 whose note is "interview 5 Dec", read on 30
    Nov 2026 (2025-12-05): ""."""
    own = (job.get("applied") or "")[:10]
    if own:
        return own
    found = date_in(job.get(note_field) or "")
    return "" if found and found < str(job.get("date") or "")[:10] else found


def sent_day(job, note_field="note"):
    """A sent job's day when its "applied" is missing: applied_on, else the day of its first "submitted" history row."""
    return applied_on(job, note_field) or next((str(h.get("date") or "")[:10] for h in job.get("history") or []
                                                if isinstance(h, dict) and h.get("status") == "submitted"), "")


def route_key(fragment):
    """The part of a link's fragment that names a job, for a link's key: the one rule of searches.py key_of and
    track.py link_key. A fragment that starts with "/" or "!/" is a route (a page drawn by script); it is cut at "?",
    its trailing "/" dropped, and kept as "#<route>" when something is left after its "/" or "!/"; any other fragment
    names no job: "". Examples: "/jobs/101?utm_source=a" -> "#/jobs/101"; "/" -> ""; "apply" -> ""."""
    route = fragment.split("?", 1)[0].rstrip("/")
    if not fragment.startswith(("/", "!/")) or not route.removeprefix("!").strip("/"):
        return ""
    return "#" + route


# A query key that only tracks the click (0.101.0: one list, one link_key for searches.py, track.py and tune.py).
TRACKING = re.compile(r"(?i)^(utm_\w+|trk\w*|tracking\w*|ref|refid|referrer|src|source|gh_src|mc_\w+|fbclid|gclid|lever-\w+)$")


def tracks(key, value):
    """Whether a query pair only tracks the click: a TRACKING key, but never a ref, src or source that holds a number:
    some career sites name the job so ("/vacancy?ref=4711")."""
    return bool(TRACKING.match(key)) and not (key.lower() in ("ref", "src", "source") and re.search(r"\d{3,}", value))


def link_key(url):
    """A link as one job's key however it was copied, a LinkedIn job by its number
    (/jobs/view/<number> or ?currentJobId=), an Indeed job by its jk; else the host without www, the path lower case
    without its trailing slash, the query without what only tracks the click (tracks), sorted, and a fragment that
    is a route (#/jobs/101, #!/jobs/101; trackerlib.route_key); a link no parser reads ("https://[bad/x"): its text.
    Example: "https://www.boards.example.com/acme/jobs/123/?utm_source=mail" -> "boards.example.com/acme/jobs/123"."""
    try:
        parts = urllib.parse.urlparse(str(url or "").strip())
    except ValueError:
        return str(url).strip().lower()
    host = parts.netloc.lower().removeprefix("www.")
    query = urllib.parse.parse_qs(parts.query)
    if "linkedin." in host:
        view = parts.path.partition("/view/")[2].split("/")[0] if "/view/" in parts.path else parts.path
        found = re.findall(r"\d{6,}", view) or query.get("currentJobId")
        if found:
            return "linkedin:" + found[-1]
    if "indeed." in host:
        found = query.get("jk") or query.get("vjk")
        if found:
            return "indeed:" + found[0]
    kept = sorted((k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not tracks(k, v))
    return host + parts.path.rstrip("/").lower() + ("?" + urllib.parse.urlencode(kept) if kept else "") + \
        route_key(parts.fragment)


def site_of(url):
    try:
        host = urllib.parse.urlparse(url or "").netloc.lower()
    except ValueError:  # a link no parser reads ("https://[bad/x"): no site, never a traceback
        return ""
    return host[4:] if host.startswith("www.") else host


def workday_host(*urls):
    """The Workday tenant host among the URLs or bare hosts, or "". Example: "acme.wd5.myworkdayjobs.com". A shared
    wd<N>.myworkdaysite.com host serves many employers, each under /recruiting/<tenant>: there the tenant is part of
    the site ("wd5.myworkdaysite.com/acme"), and the host alone names none (before 30 Nov 2026 it named every
    employer on it)."""
    for u in urls:
        text = str(u or "")
        word = text if "://" in text else (text.split() or [""])[-1]
        host = (site_of(text) if "://" in text else word.split("/")[0]).lower()
        # A tenant host: on myworkdayjobs.com, or a label before wd<N> on the shared domain (acme.wd5.myworkdaysite.com)
        if re.search(r"\.myworkdayjobs\.com$|^[^.]+\.wd\d+\.myworkdaysite\.com$", host):
            return host
        if re.search(r"\.myworkdaysite\.com$", host):
            parts = [p.lower() for p in (urllib.parse.urlparse(text).path if "://" in text
                                         else word.partition("/")[2]).split("/") if p]
            tenant = parts[parts.index("recruiting") + 1] if "recruiting" in parts[:-1] \
                else parts[0] if parts and "://" not in text else ""
            if tenant:
                return f"{host}/{tenant}"
    return ""


def job_urls(job):
    prep = job.get("prep") or {}
    return [u for u in (job.get("apply_url"), prep.get("apply_url"), job.get("prep_apply_url"), job.get("url")) if u]


def pay_table(env):
    """(path, {place: figure}) of PAY_TABLE (default apply/pay-by-city.json): the person's private pay figure per city
    or country, each worked out once from their pay rule (pay_for reads it). Example: {"Vienna": "75000 EUR gross a
    year"}.
    No file: {}. A file saved with a BOM is read; one that cannot be read, or holds no JSON object, is one line on
    stderr naming it, and the caller goes on without a table (0.81.1: {} in silence, or a traceback for a list)."""
    path = env.path("PAY_TABLE") if env.get("PAY_TABLE") else os.path.join(env.home, "apply", "pay-by-city.json")
    try:
        with open(path, encoding="utf-8-sig") as fh:
            table = json.load(fh)
    except FileNotFoundError:
        return path, {}
    except (OSError, ValueError) as problem:
        print(f"{recordlib.shown(env, path)}: not readable as JSON ({type(problem).__name__}): no pay table read",
              file=sys.stderr)
        return path, {}
    if not isinstance(table, dict):
        print(f"{recordlib.shown(env, path)}: no JSON object of city -> pay figure: no pay table read",
              file=sys.stderr)
        return path, {}
    return path, table


# A country's other names, folded (0.103.0): the Italian, Turkish, German, French and Spanish ones and, for most of
# Europe, its own. For a pay figure's country (country_named) and the words no title rule is learned from (place_words).
COUNTRY_NAMES = {
    "italy": "italia, italya, italien, italie", "germany": "germania, almanya, deutschland, allemagne, alemania",
    "spain": "spagna, ispanya, spanien, espagne, espana", "france": "francia, fransa, frankreich",
    "turkey": "turkiye, turchia, turkei, turquie, turquia", "austria": "avusturya, osterreich, autriche",
    "switzerland": "svizzera, isvicre, schweiz, suisse, suiza",
    "netherlands": "the netherlands, holland, olanda, hollanda, niederlande, pays-bas, paises bajos, nederland, "
                   "paesi bassi",
    "belgium": "belgio, belcika, belgien, belgique, belgica, belgie", "portugal": "portogallo, portekiz",
    "greece": "grecia, yunanistan, griechenland, grece, ellada",
    "poland": "polonia, polonya, polen, pologne, polska", "sweden": "svezia, isvec, schweden, suede, suecia, sverige",
    "norway": "norvegia, norvec, norwegen, norvege, noruega, norge",
    "denmark": "danimarca, danimarka, danemark, dinamarca, danmark",
    "finland": "finlandia, finlandiya, finnland, finlande, suomi", "ireland": "irlanda, irland, irlande",
    "united kingdom": "uk, great britain, regno unito, birlesik krallik, vereinigtes konigreich, royaume-uni, "
                      "reino unido",
    "england": "inghilterra, ingiltere, angleterre, inglaterra",
    "czechia": "czech republic, cechia, repubblica ceca, cekya, tschechien, tchequie, chequia, cesko",
    "romania": "romanya, rumanien, roumanie, rumania", "hungary": "ungheria, macaristan, ungarn, hongrie, hungria, "
                                                                  "magyarorszag",
    "bulgaria": "bulgaristan, bulgarien, bulgarie", "croatia": "croazia, hirvatistan, kroatien, croatie, croacia, "
                                                               "hrvatska",
    "luxembourg": "lussemburgo, luksemburg, luxemburg, luxemburgo", "cyprus": "cipro, kibris, zypern, chypre, chipre",
    "estonia": "estonya, estland, estonie, eesti", "latvia": "lettonia, letonya, lettland, lettonie, letonia, latvija",
    "lithuania": "lituania, litvanya, litauen, lituanie, lietuva",
    "slovakia": "slovacchia, slovakya, slowakei, slovaquie, eslovaquia, slovensko",
    "slovenia": "slovenya, slowenien, slovenie, eslovenia, slovenija", "serbia": "sirbistan, serbien, serbie, srbija",
    "ukraine": "ucraina, ukrayna, ucrania, ukraina",
    "united states": "us, usa, u.s., united states of america, stati uniti, amerika birlesik devletleri, "
                     "vereinigte staaten, etats-unis, estados unidos",
    "india": "hindistan, indien, inde", "israel": "israele, israil",
    "canada": "kanada", "russia": "rusya, russland, russie, rusia, rossiya", "brazil": "brasile, brezilya, brasilien, "
                                                                                       "bresil, brasil"}
COUNTRY_NAMES = {k: tuple(n.strip() for n in v.split(",")) for k, v in COUNTRY_NAMES.items()}
COUNTRY_RE = re.compile(r"(?<!\w)(" + "|".join(sorted((re.escape(n) for v in COUNTRY_NAMES.values() for n in v),
                                                      key=len, reverse=True)) + r")(?!\w)")
COUNTRY_OF = {n: k for k, v in COUNTRY_NAMES.items() for n in v}
# One city's other names, accents dropped, read as one.
CITIES = {"roma": "rome", "milano": "milan", "torino": "turin", "firenze": "florence", "napoli": "naples",
          "venezia": "venice", "munchen": "munich", "muenchen": "munich", "koln": "cologne", "koeln": "cologne",
          "nurnberg": "nuremberg", "wien": "vienna", "zuerich": "zurich", "praha": "prague", "lisboa": "lisbon",
          "warszawa": "warsaw", "bruxelles": "brussels", "brussel": "brussels", "geneve": "geneva",
          "kobenhavn": "copenhagen", "goteborg": "gothenburg", "bucuresti": "bucharest", "athina": "athens",
          "krakow": "cracow", "antwerpen": "antwerp", "sevilla": "seville"}
# The words of a label that names no place: "Fully remote, Europe". A general "Remote" pay figure is for these alone.
NO_PLACE = re.compile(r"\b(fully|full|completely|entirely|remote|remotely|work|working|from|home|office|in|or|and|the|"
                      r"of|only|any|anywhere|worldwide|world|wide|global|globally|within|across|based|first|friendly|"
                      r"jobs?|positions?|roles?|european|europe|union|eu|eea|emea|timezones?|time|zones?|cet|cest|"
                      r"gmt|utc|hybrid)\b|[\W\d_]+")


def country_named(text):
    """A text folded (jsenv.plain), each country and city by its English name (COUNTRY_NAMES, CITIES). Example:
    "Milano, Italia" -> "milan, italy"; "Remote - Türkiye" -> "remote - turkey"."""
    named = COUNTRY_RE.sub(lambda m: COUNTRY_OF[m.group(1)], jsenv.plain(text or ""))
    return re.sub(r"\w+", lambda m: CITIES.get(m.group(0), m.group(0)), named)


def pay_for(table, location):
    """The figure of the place the location names (whole words, case and accents aside), or "". Example: "Vienna,
    Austria"; "Zurich, Switzerland" for a table key "Zürich". 0.103.0: a city before its country, each by any of
    its names (key "Turkey", location "Remote, Türkiye"), and a general key ("Remote", "Remote Europe") only for a
    location that names no place: a job remote from one country never gets another one's figure."""
    place, best = country_named(location), None
    for name, figure in table.items():
        key = country_named(name).strip()
        found = re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", place) if key else None
        general = not NO_PLACE.sub("", key)
        if not found or general and NO_PLACE.sub("", place):
            continue
        rank = (general, key in COUNTRY_NAMES, found.start())  # "Vienna, Austria": the city, named first
        if best is None or rank < best[0]:
            best = (rank, figure)
    return best[1] if best else ""


def login_of(job):
    """One name per sign-in: "<platform> · <employer>" for an employer's own site; a Workday site is named so by its
    URL too, never by its tenant host. Example: a job on acme.wd5.myworkdayjobs.com -> "Workday · Acme"."""
    waits = job.get("waits_on") if isinstance(job.get("waits_on"), dict) else {}
    if waits.get("login") or job.get("login"):
        return waits.get("login") or job["login"]
    platform = re.split(r"[(;,]", job.get("platform") or "")[0].strip()
    company = str(job.get("company") or "").split(" (")[0].strip()  # an old row's company may be null
    if platform and PER_EMPLOYER.search(platform):
        name = "company site" if re.search(r"(?i)company site|careers site", platform) else platform
        return f"{name} · {company}"
    host = workday_host(*job_urls(job), platform)
    if host:
        return f"Workday · {company}" if company else host
    name = platform or site_of(job.get("apply_url"))
    # A board that only forwards to the employer's site never blocks the application (seen 20 Nov 2026: two jobs
    # asked for a LinkedIn sign-in while each waited on its employer's own portal).
    if BOARD_NAME.search(name) and not ON_BOARD.search(platform):
        return ""
    return name


def site_key(row):
    """One site, however its rows are named: a job board by the board's name in the row's name or id (one sign-in
    serves all its pages), any other site by its name in lower case; the link's host only for a row with no name.
    The link never decides: a row may hold a posting's link on a board. Example: "LinkedIn Easy Apply" and
    "linkedin" are one site; "Beta Co" with a LinkedIn posting's link is its own. A board's name counts only before
    a " · ", and not in a per-employer platform's name: "company site · LinkedIn" (a job at the employer LinkedIn)
    and "Workday · Monster Energy" are their employers' own sites."""
    name = str(row.get("name") or row.get("id") or "")

    def board_of(text):
        head = text.split("·")[0]
        return BOARD_NAME.search(head) if not ("·" in text and PER_EMPLOYER.search(head)) else None
    board = board_of(name)  # the id only when the row has no name: "site:workday-monster-energy" names no board
    if board:
        return board.group(0).lower()
    host = re.sub(r"^www\.", "", re.sub(r"^https?://", "", str(row.get("link") or "")).split("/")[0].lower())
    return name.strip().lower() or host


def employer_link(job, login=""):
    """Where the person signs in or applies for a job: the employer's own page, unless the login is a job board whose
    own form is the way to apply (LinkedIn Easy Apply, Indeed Apply). For an employer's own site (Workday,
    SuccessFactors, a company site) a job board's page never counts: "" when the records hold no other link, so
    Claude finds it on the posting."""
    prep = job.get("prep") or {}
    # A split row keeps the prepared link, when it differs from apply_url, as prep_apply_url.
    urls = [u for u in (job.get("apply_url"), prep.get("apply_url") or job.get("prep_apply_url"),
                        *(job.get("other_urls") or []), job.get("url")) if u]
    if not BOARD_NAME.search(login or ""):
        own = [u for u in urls if not JOB_BOARD.search(u)]
        urls = own or ([] if PER_EMPLOYER.search(login or "") else urls)
    return urls[0] if urls else ""


def load_settings(env):
    """The person's TRACKER_SETTINGS file (optional): names and overrides their older records need, kept out of the
    scripts so the scripts stay the same for everyone. {} when the key is not set."""
    if not env.get("TRACKER_SETTINGS"):
        return {}
    path = env.path("TRACKER_SETTINGS")
    try:
        with open(path, encoding="utf-8-sig") as f:  # a file saved by Notepad or PowerShell starts with a BOM
            data = json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"TRACKER_SETTINGS names {path}, which does not exist")
    except (OSError, ValueError) as problem:
        raise SystemExit(f"TRACKER_SETTINGS {path}: not readable JSON ({problem})")
    if not isinstance(data, dict):
        raise SystemExit(f"TRACKER_SETTINGS {path}: not readable JSON (a {type(data).__name__}, not an object)")
    return data


def json_indent(path, default=2):
    """The indent a JSON file already uses, so a rewrite changes only what changed."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            f.readline()
            second = f.readline()
    except OSError:
        return default
    spaces = len(second) - len(second.lstrip(" "))
    return spaces or default


# --- the split layout: summary rows in the tracker, details beside it --------------------------------------------------
def _company_detail_key(key):
    return key.startswith("ties") or key in COMPANY_DETAIL_EXACT


def _resolved(job):
    """The fields flat_jobs takes from prep, with its precedence (company shape only)."""
    prep = job.get("prep") if isinstance(job.get("prep"), dict) else {}
    return {"title": prep.get("title") or job.get("title", ""),
            "apply_url": job.get("apply_url") or prep.get("apply_url") or job.get("url", ""),
            "platform": job.get("platform") or prep.get("platform") or "",
            "needs": needs_of(prep)}


def split_job(job, rel, company_shape):
    """(summary row, detail) of a merged job. The row keeps everything but prep, history and earlier, and gets the
    resolved title, apply_url, platform and needs, so it alone answers status and links. The detail's prep drops what
    the row already says (id, title, apply_url, platform, needs). META lists what join_job restores: which prep keys
    came from the row ("same_as_row"), which resolved fields the job did not have itself ("added") and the job's own
    values where they differed from the resolved ones ("own"), so that join_job gives the job back exactly."""
    row = {k: v for k, v in job.items() if k not in JOB_DETAIL_KEYS}
    detail = {k: copy.deepcopy(job[k]) for k in JOB_DETAIL_KEYS if k in job}
    row[DETAILS] = rel
    meta = {}
    prep = detail.get("prep")
    if company_shape:
        own, added = {}, []
        for field, value in _resolved(job).items():
            if field in job:
                if job[field] != value:
                    own[field] = job[field]
                row[field] = value
            elif value not in ("", []):
                added.append(field)
                row[field] = value
        same = {}
        if isinstance(prep, dict):
            if prep.get("id") and prep["id"] == job.get("id"):
                same["id"] = "id"
            for field in ("title", "platform"):
                if prep.get(field) and prep[field] == row.get(field):
                    same[field] = field
            if prep.get("apply_url"):
                if prep["apply_url"] == row.get("apply_url"):
                    same["apply_url"] = "apply_url"
                else:
                    row["prep_apply_url"] = prep["apply_url"]
                    same["apply_url"] = "prep_apply_url"
            needs_key = "needs" if prep.get("needs") else next(
                (k for k, v in prep.items() if k.startswith("needs_") and isinstance(v, list)), "")
            if needs_key and prep[needs_key]:
                same[needs_key] = "needs"
        for key in same:
            del prep[key]
        for name, value in (("same_as_row", same), ("own", own), ("added", added)):
            if value:
                meta[name] = value
    if meta:
        detail[META] = meta
    return row, detail


def join_job(row, detail):
    """The merged job: the row with its detail put back (the inverse of split_job); keeps the "details" key."""
    job = dict(row)
    meta = detail.get(META, {})
    prep = copy.deepcopy(detail["prep"]) if "prep" in detail else None
    for key, source in meta.get("same_as_row", {}).items():
        prep[key] = copy.deepcopy(row[source])
    if "prep_apply_url" in meta.get("same_as_row", {}).values():
        job.pop("prep_apply_url", None)
    for field in meta.get("added", []):
        job.pop(field, None)
    job.update(copy.deepcopy(meta.get("own", {})))
    job.update({k: copy.deepcopy(v) for k, v in detail.items() if k not in (META, "prep")})
    if prep is not None:
        job["prep"] = prep
    return job


def split_company(company, rel):
    """(summary row, detail) of a company: ties*, hits, not_counted and checks move; its jobs stay in the row."""
    detail = {k: copy.deepcopy(v) for k, v in company.items() if _company_detail_key(k)}
    row = {k: v for k, v in company.items() if not _company_detail_key(k)}
    row[DETAILS] = rel
    return row, detail


def join_company(row, detail):
    return dict(row, **copy.deepcopy(detail))


DETAIL_PATH = re.compile(rf"^{DETAILS}/(jobs|companies)/[A-Za-z0-9._-]+\.json$")


def detail_file(tracker_path, row):
    """The absolute path of a row's detail file, "" when the row has none. Only a path split_tracker writes is
    accepted, so a "details" value set by hand never reads or writes another file."""
    rel = row.get(DETAILS)
    if not rel:
        return ""
    if not DETAIL_PATH.match(rel):
        raise SystemExit(f"not a detail file path: {rel!r}")
    return os.path.normpath(os.path.join(os.path.dirname(tracker_path), rel))


# Detail files a writer staged (collapse_row or collapse with defer=True): {case-folded path: (path, detail)}.
# read_detail reads a staged one before the disk; flush_details writes them, called under the tracker's lock after
# its base check, so a save that ends STALE or REFUSED leaves no detail file changed.
_STAGED = {}


def _put_detail(path, detail, defer):
    if defer:
        _STAGED[os.path.normcase(os.path.abspath(path))] = (path, copy.deepcopy(detail))
    else:
        write_detail(path, detail)


def flush_details():
    """Write every staged detail file (write_detail: only a changed one), then forget it. The caller holds the
    tracker's lock and has checked its base (recordlib.checked). Example: jobstore's save of the old layout. Returns
    the paths, for a fault line of the records' write that follows (recordlib.written's before)."""
    done = []
    while _STAGED:
        key = next(iter(_STAGED))
        write_detail(*_STAGED[key])
        done.append(_STAGED.pop(key)[0])
    return done


def read_detail(tracker_path, row):
    """The detail of a job or company row: {} when the row has no "details" key (unsplit tracker, flat rows); a
    staged one (not yet flushed) before the disk."""
    path = detail_file(tracker_path, row)
    if not path:
        return {}
    staged = _STAGED.get(os.path.normcase(os.path.abspath(path)))
    if staged:
        return copy.deepcopy(staged[1])
    try:
        detail = recordlib.read_json(path, tracker_path)  # waits while the tracker's lock is held (0.90.0)
    except FileNotFoundError:
        raise SystemExit(f"the row names {row[DETAILS]}, which does not exist beside {tracker_path}")
    except recordlib.Busy:
        raise SystemExit(f"the detail file {row[DETAILS]} is being written by another session: run the command again")
    except ValueError as problem:  # empty, cut, or no UTF-8 (a sync conflict copy put back)
        raise SystemExit(f"the detail file {row[DETAILS]} of {row.get('id') or row.get('name')} is no JSON object "
                         f"({problem})")
    if not isinstance(detail, dict):
        raise SystemExit(f"the detail file {row[DETAILS]} of {row.get('id') or row.get('name')} is no JSON object "
                         f"(a {type(detail).__name__})")
    return detail


def write_json(path, data, indent=2):
    """tmp plus os.replace, like every write of the tracker (recordlib.write_file: a lone surrogate is one line)."""
    recordlib.write_file(path, json.dumps(data, ensure_ascii=False, indent=indent))


def write_detail(path, detail):
    """Write a detail file only when its content changed."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            if json.load(f) == detail:
                return
    except (FileNotFoundError, ValueError):
        pass
    write_json(path, detail, 1)


def expand_row(tracker_path, row):
    return join_job(row, read_detail(tracker_path, row)) if row.get(DETAILS) else row


def expand_company(tracker_path, company):
    return join_company(company, read_detail(tracker_path, company)) if company.get(DETAILS) else company


def collapse_row(tracker_path, row, full, company_shape, defer=False):
    """Write a changed merged job back, in place: its detail file and its summary row. A row without a "details" key
    keeps everything inline (the caller changed it in place). defer: the detail file is staged for flush_details,
    not written."""
    if not row.get(DETAILS):
        return
    new_row, detail = split_job(full, row[DETAILS], company_shape)
    _put_detail(detail_file(tracker_path, row), detail, defer)
    row.clear()
    row.update(new_row)


def expand(tracker, path):
    """Every row merged with its detail, in place: the tracker as before the split, plus the "details" keys."""
    if is_company_shape(tracker):
        tracker["companies"] = [dict(expand_company(path, c), jobs=[expand_row(path, j) for j in c.get("jobs", [])])
                                for c in tracker["companies"]]
    elif "jobs" in tracker:
        tracker["jobs"] = [expand_row(path, j) for j in tracker["jobs"]]
    return tracker


def collapse(tracker, path, defer=False):
    """The summary tracker of a merged one: rows with a "details" key go back to summary rows, their detail files
    rewritten where they changed (defer: staged for flush_details). Returns a new tracker; the argument is left as
    it was."""
    shape = is_company_shape(tracker)

    def job_row(j):
        if not j.get(DETAILS):
            return j
        row, detail = split_job(j, j[DETAILS], shape)
        _put_detail(detail_file(path, j), detail, defer)
        return row
    out = {k: v for k, v in tracker.items() if k not in ("companies", "jobs")}
    if shape:
        out["companies"] = []
        for c in tracker["companies"]:
            row = dict(c, jobs=[job_row(j) for j in c.get("jobs", [])])
            if c.get(DETAILS):
                row, detail = split_company(row, c[DETAILS])
                _put_detail(detail_file(path, c), detail, defer)
            out["companies"].append(row)
    elif "jobs" in tracker:
        out["jobs"] = [job_row(j) for j in tracker["jobs"]]
    return out


WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def _file_name(text, used):
    """A file-safe name, unique ignoring case (Windows folders do not tell "A1" from "a1")."""
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-.")[:60].strip("-.") or "x"  # cut, then strip: no trailing "."
    if base.split(".")[0].upper() in WINDOWS_RESERVED:  # a folder "NUL" cannot be written on Windows
        base += "-x"
    name = base
    n = 0
    while name.lower() in used:  # the same text twice gives the same hash: count on until the name is free
        name = f"{base}-{hashlib.sha1((text + (f'#{n}' if n else '')).encode('utf-8')).hexdigest()[:6]}"
        n += 1
    used.add(name.lower())
    return name


file_name = _file_name  # the one safe-name helper; employerlib names an employer's folder with it


def split_tracker(tracker, taken=()):
    """(summary tracker, {relative path: detail}) for every row without a "details" key and with something to move.
    taken: relative paths already in use, so names stay unique."""
    shape = is_company_shape(tracker)
    used = {kind: {os.path.basename(p)[:-5].lower() for p in taken if p.startswith(f"{DETAILS}/{kind}/")}
            for kind in ("jobs", "companies")}
    files = {}

    def job_row(j):
        if j.get(DETAILS) or not any(k in j for k in JOB_DETAIL_KEYS):
            return j
        rel = f"{DETAILS}/jobs/{_file_name(str(j.get('id', 'job')), used['jobs'])}.json"
        row, detail = split_job(j, rel, shape)
        files[rel] = detail
        return row
    out = {k: v for k, v in tracker.items() if k not in ("companies", "jobs")}
    if shape:
        out["companies"] = []
        for c in tracker["companies"]:
            row = dict(c, jobs=[job_row(j) for j in c.get("jobs", [])])
            if not c.get(DETAILS) and any(_company_detail_key(k) for k in c):
                rel = f"{DETAILS}/companies/{_file_name(str(c.get('name', 'company')), used['companies'])}.json"
                row, detail = split_company(row, rel)
                files[rel] = detail
            out["companies"].append(row)
    elif "jobs" in tracker:
        out["jobs"] = [job_row(j) for j in tracker["jobs"]]
    return out, files


# Places and search terms, shared by collect_postings.py and searches.py.
SCOPE_KEYS = ("remote_regions", "any_mode_places")  # the current scope's (career_view.py scope --set)
PERIOD_KEYS = ("any_mode_places", "remote_regions", "not_places")  # an earlier period's, beside its until (0.118.0)


def search_scope(env):
    """The master record's preferences.locations.search_scope as stored; {} with none (no record, or an older record
    whose locations are a list). A record that cannot be read ends the caller with one line."""
    path = env.path("MASTER_RECORD") if env.get("MASTER_RECORD") else ""
    if not path or not os.path.isfile(path):
        return {}
    try:
        record = recordlib.read_json(path)  # a read during a write waits for it (0.90.0)
    except FileNotFoundError:
        return {}  # gone since the look above, and no write under way
    except recordlib.Busy:
        raise SystemExit(f"{path}: being written by another session: run the command again")
    except ValueError as problem:
        raise SystemExit(f"{path}: not readable JSON ({problem})")
    import careerlib  # here: careerlib reads the profile, which a tracker script may never need
    careerlib.schema_of(record)  # the scope is the same key in both shapes; another shape ends here, in one line
    prefs = record.get("preferences") if isinstance(record, dict) else None
    locations = prefs.get("locations") if isinstance(prefs, dict) else None
    # An older record keeps its locations as a list: no scope there.
    scope = locations.get("search_scope") if isinstance(locations, dict) else None
    return scope if isinstance(scope, dict) else {}


def is_day(text):
    """Whether text is a real date, YYYY-MM-DD. Example: "2026-11-31" -> False."""
    try:
        return bool(ISO_DATE.fullmatch(str(text))) and bool(datetime.date.fromisoformat(str(text)))
    except ValueError:
        return False


def scope_periods(scope):
    """(the scope's earlier periods by until, fault lines) (0.118.0). A period: {"until": the last day it was in
    force, and any of PERIOD_KEYS, each a list}; it starts the day after the period before it, and the current scope
    after the last until. A fault: a period that is no object, an until that is no date, one until twice (the periods
    overlap), a key outside PERIOD_KEYS, a value that is no list. Example: "search_scope period 2: until 2026-11-31 is
    no date -> fix: its last day in force, YYYY-MM-DD (career_view.py scope)"."""
    items = scope.get("periods", []) if isinstance(scope, dict) else []
    if not isinstance(items, list):
        return [], ["search_scope periods: not a list -> fix: a list of {until, any_mode_places, remote_regions, "
                    "not_places} (career_view.py scope)"]
    periods, faults, seen = [], [], {}
    for n, item in enumerate(items, 1):
        where = f"search_scope period {n}"
        if not isinstance(item, dict):
            faults.append(f"{where}: not an object -> fix: {{until, any_mode_places, remote_regions, not_places}}")
            continue
        until = str(item.get("until") or "")
        wrong = [k for k in item if k != "until" and (k not in PERIOD_KEYS or not isinstance(item[k], list))]
        if not is_day(until):
            faults.append(f"{where}: until {until or '(none)'} is no date -> fix: its last day in force, YYYY-MM-DD "
                          "(career_view.py scope)")
        elif until in seen:
            faults.append(f"{where}: until {until} is period {seen[until]}'s too: they overlap -> fix: one period a "
                          "last day, the other's places merged in")
        elif wrong and wrong[0] not in PERIOD_KEYS:
            faults.append(f"{where}: key {wrong[0]} is none of {', '.join(PERIOD_KEYS)} -> fix: rename it (example: "
                          "places -> any_mode_places)")
        elif wrong:
            faults.append(f"{where}: {wrong[0]} is no list -> fix: a list of names (example: [\"Rome\"])")
        else:
            seen[until] = n
            periods.append(item)
    return sorted(periods, key=lambda p: p["until"]), faults


def scope_in(scope, day=None):
    """The scope in force on day (0.118.0): {"until": its period's until, None for the current scope, and each of
    PERIOD_KEYS as a list in lower case, or None when neither the period nor the current scope holds it (then
    job-search.env's REMOTE_REGIONS, PLACES or NOT_PLACES counts)}. The first period whose until is on or after day;
    a key it lacks is the current scope's; the current scope holds no not_places. No day: the current scope, the
    periods unread (the daily search). Periods with a fault are read as none: every day gets the current scope
    (periods_note gives the caller's line). Example: period {"until": "2026-11-16", "any_mode_places": ["Rome"]}:
    day 2026-11-10 -> any_mode_places ["rome"], until 2026-11-16; day 2026-11-20 -> the current scope's."""
    scope = scope if isinstance(scope, dict) else {}

    def field(holder, key):
        values = holder.get(key)
        if not isinstance(values, list) or not values:
            return None
        return [jsenv.low(str(x).strip()) for x in values if str(x).strip()]
    current = {"until": None, **{key: field(scope, key) if key in SCOPE_KEYS else None for key in PERIOD_KEYS}}
    if not day:
        return current
    periods, faults = scope_periods(scope)
    if faults:
        return current
    period = next((p for p in periods if p["until"] >= str(day)[:10]), None)
    if period is None:
        return current
    return {"until": period["until"], **{key: field(period, key) if field(period, key) is not None else current[key]
                                         for key in PERIOD_KEYS}}


def scope_of(env, day=None):
    """(remote regions, places for any work mode) from the master record's preferences.locations.search_scope, the
    one in force on day (scope_in; no day: the current one); each is None when the scope does not hold it, and then
    REMOTE_REGIONS or PLACES from job-search.env counts."""
    got = scope_in(search_scope(env), day)
    return got["remote_regions"], got["any_mode_places"]


def periods_note(scope):
    """The one line a caller judging jobs by their found date prints when the scope's periods hold a fault, which
    scope_in then reads as none; "" when they read. Example: "scope periods not read (search_scope period 1: until
    2026-11-31 is no date): every job judged by today's scope -> fix it (career_view.py scope)"."""
    faults = scope_periods(scope)[1]
    return (f"scope periods not read ({faults[0].split(' -> fix')[0]}): every job judged by today's scope -> fix it "
            "(career_view.py scope)") if faults else ""


def local_day(value):
    """A stamp's day, YYYY-MM-DD; "" when it holds none. A stamp with an offset: its day here (astimezone).
    Example: "2026-11-16T23:30:00-05:00" -> "2026-11-17" at UTC+1; "2026-11-16" -> "2026-11-16"."""
    text = str(value or "").strip()
    if len(text) > 10 and text[10:11] in ("T", " "):
        try:
            stamp = datetime.datetime.fromisoformat(text)
        except ValueError:
            stamp = None
        if stamp is not None and stamp.tzinfo is not None:
            return stamp.astimezone().date().isoformat()
    return text[:10] if is_day(text[:10]) else ""


FOUND_SOURCES = ("row", "found", "history", "sent", "none")  # found_day's sources, in its order


def found_day(job, full=None):
    """(the day a recorded job was found, where that day came from: FOUND_SOURCES) (0.118.0): the row's date, else
    found.date, else the earliest date of its history and steps rows, else its sent date (applied); ("", "none")
    with none. full: a callable giving the job's whole row ({} when it cannot be read), called only when the row holds
    no history of its own (a split tracker's summary row). Each date by local_day: a stamp with an offset counts on
    its day here. Example: a row with no date whose history begins {"date": "2026-11-10", "status": "found"} ->
    ("2026-11-10", "history")."""
    found = job.get("found") if isinstance(job.get("found"), dict) else {}
    for value, source in ((job.get("date"), "row"), (found.get("date"), "found")):
        if local_day(value):
            return local_day(value), source
    whole = job if isinstance(job.get("history"), list) or full is None else (full() or {})
    days = [local_day(r.get("date")) for key in ("history", "steps")
            for r in (whole.get(key) if isinstance(whole.get(key), list) else []) if isinstance(r, dict)]
    days = sorted(d for d in days if d)
    if days:
        return days[0], "history"
    sent = local_day(job.get("applied"))
    return (sent, "sent") if sent else ("", "none")


def terms(text):
    return [jsenv.low(t.strip()) for t in str(text or "").split(",") if t.strip()]


@functools.lru_cache(maxsize=None)
def plugin_version():
    """This plugin's version from its plugin.json, read once; "" when it cannot be read, said once on stderr (a grade
    stamped then has no version). Example: "0.106.0"."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude-plugin", "plugin.json")
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return str(json.load(fh).get("version") or "")
    except (OSError, ValueError, AttributeError) as problem:
        print(f"plugin.json not readable ({type(problem).__name__}): no plugin version", file=sys.stderr)
        return ""


def graded_stamp(by, today):
    """What a new grade is stored with (prep "graded", 0.106.0): the day, the plugin version that graded it and how
    (fit check, regrade), so an eval groups grades by when and how they were made, never by the posting's date.
    Example: {"date": "2026-12-17", "version": "0.106.0", "by": "fit check"}."""
    return {"date": today, "version": plugin_version(), "by": by}


def place_has(place, names):
    """title_has for places (0.106.0): each side by its English names first (country_named), so a place under another
    of its names passes, in every place check (the scope, NOT_PLACES, a remote region, a row's place). Example:
    "Remote, Türkiye" holds "Turkey"; "Praha" holds "Prague"; "Czech Republic" holds "Czechia"."""
    return title_has(country_named(place), [country_named(n) for n in names])


def place_names(names):
    """Each place with its other names (COUNTRY_NAMES, CITIES), lower case, each once, for a check that compares
    words alone (the workflow's hires_in rule, through choices.place_scope; 0.106.0). Example: ["T\u00fcrkiye", "Rome"]
    -> ["t\u00fcrkiye", "turkey", "turkiye", "turchia", "turkei", "turquie", "turquia", "rome", "roma"]."""
    out = []
    for name in names:
        key = country_named(str(name)).strip()
        out += [jsenv.low(str(name)), key, *COUNTRY_NAMES.get(key, ()), *(c for c, e in CITIES.items() if e == key)]
    return list(dict.fromkeys(x for x in out if x))


def title_has(title, words):
    """A term matches whole words of the title, a phrase as a whole: "tech lead" passes "Tech Lead, Payments" and not
    "Lead Project Manager"; "lead" does not pass "Leadership Coach". Both as jsenv.plain reads them (0.103.0: a Turkish
    dotted capital I hid every Istanbul and Izmir job from the place check). Example: "zurich" passes "Zürich"."""
    title = jsenv.plain(title)
    return any(re.search(r"(?<![a-z0-9])" + re.escape(jsenv.plain(w)) + r"(?![a-z0-9])", title) for w in words)
