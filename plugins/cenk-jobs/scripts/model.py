"""What a job is: every word a job record may hold, and what those words mean. Nothing here reads or writes a file.

A job is one plain dict, kept under its id. Example:

    "J7": {"employer": "Acme", "title": "Backend Engineer", "url": "https://...", "status": "submitted",
           "applied": "2026-11-20", "note": "sent on Greenhouse", "history": [{"date": .., "status": .., "note": ..}],
           "steps": [{"name": "Tech call", "date": "2026-12-04", "kind": "interview"}], "todo": [...], "prep": {...}}
"""

import datetime
import re

# --- the status: where a job is until it is sent or dropped ---
TO_SEND = ("pending", "to-apply")  # a fit, prepared or not; to-apply is today's batch
WAITING = {"account-needed": "account", "needs-person": "person", "needs-captcha": "captcha"}  # waits on the person
OPEN = ("found", *TO_SEND, *WAITING)
SENT = "submitted"
ENDED = ("excluded", "closed", "declined", "skipped", "failed")  # over before it was sent
STATUSES = (*OPEN, SENT, *ENDED)

# Why an ended job ended: the code and the status it goes with.
REASONS = {
    "fit-hard": "skipped",  # it lacks something the posting insists on
    "fit-cut-apply-fits": "skipped",  # the person's setting cut it: only high fits
    "fit-cut-long-shots": "skipped",  # the person's setting cut it: no long shots, no weak fits
    "fit-skip": "skipped",
    "pay-band": "skipped",
    "duplicate": "skipped",
    "repost": "skipped",
    "location": "skipped",
    "paid-plan": "skipped",
    "employer-limit": "skipped",
    "other": "skipped",
    "employer-excluded": "excluded",
    "posting-closed": "closed",
    "person-declined": "declined",
    "failed": "failed",
}

# --- after it is sent: the hiring steps and the outcome ---
OUTCOMES = ("rejected", "closed", "declined")  # declined: the person withdrew, "why" says it
WHY = ("ethics", "relocation", "pay", "other")
STEP_KINDS = ("call", "interview", "task", "test", "ai-interview", "offer", "other")
TASKS = ("task", "test", "ai-interview")  # the person does these alone, by a day
STEP_RESULTS = ("passed", "failed", "waiting")
STEP_ENDS = {"done": "done", "cancelled": "cancelled", "not_held": "not held"}  # a step's key, and its word
CHANNELS = ("mail", "link", "form", "portal")  # how the person's answer to a step went out
NO_ANSWER_DAYS = 14
SCREEN_DAYS = 90  # a full employer check counts this long

# --- to-dos ---
TODO_KINDS = ("urgent", "working", "task", "click", "todo", "waiting")  # waiting: the next move is the employer's
OWNERS = ("person", "claude")
FULL_CHECK = "full employer check before the step"
CALENDAR = "calendar event for step {n}"
# What takes a to-do out by itself. step, answer, status: the job got a next step, any word from the employer, was sent
# or ended. login:<site>, question:<id>: that sign-in, that answer. check, event: the full check, the calendar event.
# hand: nothing but `todo done`.
CLOSES = re.compile(r"step|answer|status|check|event|hand|login:\S.*|question:\S+")

PLATFORMS = (
    *("linkedin", "linkedin-easy-apply", "greenhouse", "ashby", "lever", "workday", "workable", "teamtailor"),
    *("smartrecruiters", "recruitee", "personio", "bamboohr", "successfactors", "himalayas", "indeed", "email"),
    *("company-site", "other"),
)
MODES = ("remote", "hybrid", "on-site", "unknown")

# --- every key of a job ---
LINKS = ("url", "apply_url")
TEXTS = (
    *("employer", "title", "status", "reason", "reason_detail", "note", "grade", "applied", "posted", "ends"),
    *("company", "title_posted", "location", "country", "mode", "mode_key", "work_mode", "setup", "platform"),
    *("platform_key", "cv", "cv_variant", "variant", "letter", "pay_posted", "salary_note", "folder", "repeat_of"),
    *("process_of", "unread", "unreviewed", "reopened", "login"),
)
LISTS = ("history", "todo", "steps", "outcomes_before", "needs", "other_urls")
OBJECTS = ("found", "waits_on", "outcome", "receipt", "prep", "stage_answers", "imported")
FLAGS = ("accepted", "prep_in_drive")  # accepted: the employer went on, with no step known
KEYS = {
    *LINKS,
    *TEXTS,
    *LISTS,
    *OBJECTS,
    *FLAGS,
}

# The longest text a note may be. A plan over it is refused; what already happened is cut, never refused.
CAPS = {
    "note": 120,
    "to-do": 120,
    "wait": 80,
    "step name": 60,
    "outcome reason": 120,
    "detail": 60,
    "question": 200,
    "login note": 120,
}

DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
WINDOWS_NAMES = {"con", "prn", "aux", "nul", *(f"{n}{i}" for n in ("com", "lpt") for i in range(1, 10))}


def today():
    return datetime.date.today().isoformat()


def is_day(text):
    """Whether it is a day of the calendar. Example: "2026-02-30" is none."""
    try:
        return bool(DAY.fullmatch(str(text))) and bool(datetime.date.fromisoformat(str(text)))
    except ValueError:
        return False


def id_fault(job_id, others=()):
    """Why an id cannot be a new job's: "" when it can. It names files, so it is a safe file name on every system."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}", str(job_id)) or str(job_id).lower() in WINDOWS_NAMES:
        return f"{job_id!r} is no job id: letters, digits, - and _ only"
    twin = next((i for i in others if i.lower() == job_id.lower()), "")
    return f"{job_id} is there already" + (f" as {twin}" if twin != job_id else "") if twin else ""


def fault(job_id, job):
    """What is wrong with a job, in one line; "" when it can be written."""
    if not isinstance(job, dict):
        return "it is no object"
    unknown = sorted(set(job) - KEYS)
    if unknown:
        return f"it has no place for {', '.join(unknown)}"
    for keys, kind, word in ((TEXTS + LINKS, str, "a text"), (LISTS, list, "a list"), (OBJECTS, dict, "an object")):
        wrong = next((k for k in keys if k in job and not isinstance(job[k], kind)), "")
        if wrong:
            return f"{wrong} is not {word}"
    if not job.get("employer") or not job.get("title"):
        return "it needs its employer and title"
    if job.get("status") not in STATUSES:
        return f"its status {job.get('status')!r} is none of {', '.join(STATUSES)}"
    if job.get("reason") and REASONS.get(job["reason"]) != job["status"]:
        return f"its reason {job['reason']!r} does not go with {job['status']}"
    if job["status"] == SENT and not is_day(job.get("applied")):
        return "it is sent with no day (applied)"
    if job["status"] in WAITING and not job.get("waits_on"):
        return "it waits on the person and does not say on what (waits_on)"
    if any(not isinstance(t, dict) or t.get("kind") not in TODO_KINDS for t in job.get("todo") or []):
        return f"a to-do's kind is none of {', '.join(TODO_KINDS)}"
    if job.get("outcome") and (job["outcome"].get("kind") not in OUTCOMES or not is_day(job["outcome"].get("date"))):
        return f"its outcome needs a kind ({', '.join(OUTCOMES)}) and a day"
    return ""


# --- reading a job ---


def is_open(job):
    return job.get("status") in OPEN


def is_sent(job):
    return job.get("status") == SENT


def is_ended(job):
    return job.get("status") in ENDED


def applying(job):
    """A fit that is not sent yet: ready, or waiting on the person."""
    return job.get("status") in TO_SEND or job.get("status") in WAITING


def apply_url(job):
    return job.get("apply_url") or (job.get("prep") or {}).get("apply_url") or job.get("url") or ""


def reason(job):
    """The code of an ended job, "" when it has none or one of another status."""
    code = job.get("reason") or ""
    return code if REASONS.get(code) == job.get("status") else ""


def step_end(step):
    """How a step ended: "done", "cancelled", "not held"; "" while it is to come or waits for its day."""
    return next((word for key, word in STEP_ENDS.items() if step.get(key)), "")


def step_kind(name):
    """The kind of a step by its name. Example: "Take-home task" is a task, "Tech interview" an interview."""
    kinds = (
        ("ai-interview", r"ai interview"),
        ("offer", r"offers?"),
        ("test", r"tests?|assessments?|questionnaires?"),
        ("task", r"tasks?|assignments?|forms?|challenges?|take-home|video interview"),
        ("interview", r"interviews?"),
        ("call", r"calls?|phone|screen(?:ing)?|chat"),
        ("task", r"requests?|requested|cvs?|documents?|references"),
    )
    return next((kind for kind, words in kinds if re.search(rf"(?i)\b(?:{words})\b", str(name or ""))), "other")


def process(jobs, job_id):
    """The jobs of one hiring process, the one that holds its steps first. Two postings of one opening share it: the
    second names the first in process_of."""
    owner = (jobs.get(job_id) or {}).get("process_of") or job_id
    owner = owner if owner in jobs else job_id
    return [owner, *(i for i, job in jobs.items() if job.get("process_of") == owner and i != owner)]


def holder(jobs, job_id):
    """The job that holds this job's steps and outcome."""
    return jobs[process(jobs, job_id)[0]] if job_id in jobs else {}


def answered(job):
    """The employer said more than an automatic receipt: a step, a yes or an outcome."""
    return bool(job.get("steps") or job.get("accepted") or job.get("outcome"))


def last_word(jobs, job_id):
    """The day a process was last heard of: the newest sending or receipt of its jobs."""
    group = [jobs[i] for i in process(jobs, job_id) if i in jobs]
    days = [str(j.get("applied") or "") for j in group] + [
        str((j.get("receipt") or {}).get("date") or "") for j in group
    ]
    return max((d for d in days if is_day(d)), default="")


def stage(jobs, job_id, day=None):
    """Where a sent job stands: rejected, closed, declined, approved (steps came), no-answer or pending. Two weeks with
    no word are no answer; nothing is written for that, the days say it."""
    job = jobs.get(job_id) or {}
    held = holder(jobs, job_id)
    if held.get("outcome"):
        return held["outcome"]["kind"]
    if answered(held):
        return "approved"
    if not is_sent(job):
        return ""
    word = last_word(jobs, job_id)
    if not word:
        return "pending"
    waited = datetime.date.fromisoformat(day or today()) - datetime.date.fromisoformat(word)
    return "no-answer" if waited.days > NO_ANSWER_DAYS else "pending"


def over(jobs, job_id):
    """(how, day) of a job that is over, before or after its sending; ("", "") for one that is not."""
    job = jobs.get(job_id) or {}
    if is_ended(job):
        days = [str(h.get("date") or "") for h in job.get("history") or [] if h.get("status") == job["status"]]
        return job["status"], max((d for d in days if is_day(d)), default="")
    outcome = holder(jobs, job_id).get("outcome")
    return (outcome["kind"], outcome["date"]) if outcome else ("", "")


def screen_fresh(day):
    """Whether a full employer check of that day still counts."""
    return is_day(day) and datetime.date.today() - datetime.date.fromisoformat(day) <= datetime.timedelta(SCREEN_DAYS)


def waited_from(job):
    """The status a job goes back to when its wait is over: its newest one that was no wait."""
    came = (h.get("status") for h in reversed(job.get("history") or []))
    return next((s for s in came if s in ("found", *TO_SEND, SENT)), "pending")


def found_day(job):
    """The day a job came into the records: its history's first day, else the day it was sent, else the posting's."""
    days = sorted(
        str(h.get("date") or "")[:10] for h in job.get("history") or [] if is_day(str(h.get("date") or "")[:10])
    )
    return days[0] if days else str(job.get("applied") or job.get("posted") or "")[:10]


def closes(todo, job):
    """What takes a to-do out by itself (CLOSES): its own word, else what its kind means."""
    if CLOSES.fullmatch(str(todo.get("closes") or "")):
        return todo["closes"]
    if todo.get("text") == FULL_CHECK:
        return "check"
    if re.fullmatch(CALENDAR.format(n=r"\d+"), str(todo.get("text") or "")):
        return "event"
    if todo.get("question"):
        return f"question:{todo['question']}"
    if todo.get("kind") == "click" and todo.get("login"):
        return f"login:{todo['login']}"
    return {"waiting": "answer", "working": "hand"}.get(todo.get("kind"), "step" if is_sent(job) else "status")


# --- the posting's end ---


def ends_value(text):
    """The end of a posting as it is kept: a day, or a time with its offset; "" for anything else."""
    text = str(text or "").strip().replace("Z", "+00:00")
    if is_day(text):
        return text
    try:
        at = datetime.datetime.fromisoformat(text)
    except ValueError:
        return ""
    return at.isoformat(timespec="minutes") if at.tzinfo else at.date().isoformat()


def ends_at(job):
    """(the moment a posting ends, whether an hour is known), None when it names none. A day alone ends at its end."""
    text = ends_value(job.get("ends"))
    if not text:
        return None
    if is_day(text):
        return datetime.datetime.combine(datetime.date.fromisoformat(text), datetime.time(23, 59)).astimezone(), False
    return datetime.datetime.fromisoformat(text).astimezone(), True


def ends_text(end, now):
    """An end in words. Example: "today 20:00", "tomorrow", "2026-12-07 20:00"."""
    at, timed = end
    days = (at.date() - now.astimezone().date()).days
    word = {0: "today", 1: "tomorrow"}.get(days, at.date().isoformat())
    return f"{word} {at:%H:%M}" if timed else word


SIGN_IN = re.compile(
    r"(?i)\b(?:sign(?:ing)?[ -]?(?:in|up|on)|log(?:ging)?[ -]?(?:in|on)|create (?:an |the |your )?account)\b"
)


def sign_in_todo(todo):
    """Whether a to-do asks the person to sign in. Example: "Sign in to Acme's portal", never "Click confirm"."""
    return todo.get("kind") == "click" and bool(SIGN_IN.search(str(todo.get("text") or "")))


# --- texts ---


def shorten(text, cap):
    """A text cut at a word's end with "...", never after a number or inside a link. Example: shorten("one two three",
    10) is "one two..."."""
    text = str(text or "")
    if len(text) <= cap:
        return text
    head = text[: cap - 3]
    words = head.split(" ") if text[cap - 3] == " " else head.split(" ")[:-1]
    while words and (not words[-1].rstrip(" ,;:-") or words[-1].rstrip(" ,;:-")[-1].isdigit() or "://" in words[-1]):
        words.pop()
    return (" ".join(words).rstrip(" ,;:-") or head) + "..."


# --- a fit check's words ---

CONSENT = re.compile(
    r"(?i)\b(consent|agree|permission to (contact|record|keep|store|share|use)|opt[ -]?in|subscribe|"
    r"(may|to) contact me|be contacted|keep my (data|cv|details))\b"
)
OPTIONAL = re.compile(
    r"(?i)\boptional(ly)?\b|\bnot required\b|\bnewsletter|\bjob alerts?\b|"
    r"\bmarketing (messages?|e-?mails?|communications?|materials?|purposes|consent|calls?)\b|"
    r"\btalent (pool|community|network|bank)\b|"
    r"\b(future|other|later|similar) (job|role|position|opportunit|opening|vacanc|career)|"
    r"\b(by|via|through|receive) (sms|whatsapp|text messages?)\b|"
    r"\bcontacted\b.*\b(\d+|two|three|five|ten) (years?|months?)\b"
)
REQUIRED = re.compile(
    r"(?i)(?<!not )\b(required|mandatory|must be ticked|obligatory)\b|\bprivacy\b|\bprocess(ing|ed)?\b|\bcodes?\b|"
    r"\b(sign|log)(ing)?[ -]?in\b|\bnumber\b"
)
QUESTION = re.compile(  # "fact: ..." is a question of the person's, whatever words it holds
    r"(?i)\s*(?!pledge|(optional )?consent|optional|tick|checkbox|statement)[a-z_-]+( [a-z_-]+)?:"
    r"(?!\s*(optional[: ]+)?(i )?consent to\b)"
)


def optional_consent(need):
    """Whether an open point is only a consent the person may leave off: it stays unticked and waits for nobody.
    Example: "pledge: I consent to be contacted about other roles", never "I agree to the privacy notice (required)"."""
    text = str(need)
    if REQUIRED.search(text) or QUESTION.match(text):
        return False
    return bool(CONSENT.search(text) and OPTIONAL.search(text))


def open_needs(prep):
    """The points of a prepared job that wait on the person."""
    return [n for n in prep.get("needs") or [] if str(n).strip() and not optional_consent(n)]


def fit_reason(text):
    """(code, detail) of a fit check's skip. Example: "a hard gap: a work permit" is ("fit-hard", "")."""
    text = re.sub(r"^fit:\s*", "", str(text or "").strip())
    if text.startswith("a hard gap"):
        return "fit-hard", ""
    if text.startswith("not a high fit (APPLY_FITS=high)"):
        return "fit-cut-apply-fits", "APPLY_FITS"
    cut = re.match(r"(long-shot|weak): \d+ soft gap", text)
    return (
        ("fit-cut-long-shots", "LONG_SHOTS_PER_DAY" if cut[1] == "long-shot" else "weak") if cut else ("fit-skip", "")
    )
