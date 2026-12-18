"""Questions for the person: what the applications need and the records do not answer, asked once on their Questions
page (QUESTIONS_PAGE: an artifact with a small database), and each answer written into the records.

python -I questions.py add fact "<question>" key=<answer key> [job=<id>] [personal=yes] [detail="..."] [placeholder="..."]
    every add (0.68.0): a question over 200 characters, or a key add does not take (key, job, personal, detail,
    placeholder, source, employer, category, options, keep, same_as; a task's link, kind, mail), is refused, nothing written
    a fact forms ask for; key: the form-answer key it becomes (example: notice_period), or a key in the person's
    profile (person.birth_date, person.phone). personal=yes: a private fact (health, family, identity), kept only in
    the profile's private.<key>. The same key again adds the job to the same question. A master record at schema
    2: a key outside the answer keys (templates/answer-keys.json, then answer-keys.json beside the record) is
    refused, an alias names its key; --new-key adds the key to the person's answer-keys.json. A key the record
    already answers, or whose question was answered, is refused, nothing written (0.97.0; seen 13 Dec 2026: a new
    question on years_of_experience overwrote the line): a new fact takes its own key (example: years_kotlin), and
    --replace asks the answered one again (its answer kept in earlier).
python -I questions.py add job "<question>" job=<id> [job=<id> ...] [detail="..."] [options="yes:Yes,no:No"]
    writing only the person can do for one application (a motivation answer, an essay); with options, buttons
    instead of a reply box: the chosen label becomes each job's form answer, and "decline" (options
    "apply:Apply,decline:Don't apply") makes the job declined, "skip" (0.88.0: track.py sync's question on a posting
    unread in two runs, "apply:Prepare it unread|skip:Skip it") skipped; with either, "apply" puts the job under "go on
    with" and writes no form answer. A text and detail with several links and one job=
    is refused: name each posting's job (--one-job: the links all belong to that job)
    same_as=<job id> (0.102.0, offers.py asks it): is this the job applied to before? "skip": the same one, ended as
    a repost; "apply": another one, it goes on; "again": the same one, applied to again; each is kept in OFFERS
    (offers.py answer)
python -I questions.py add decision "<question>" employer="<name>" category=<category> [job=<id> ...] [detail="..."]
    [source=<url>]
    allow or exclude for an employer the build does not ask about by itself (example: one excluded through its
    owner, where the person's rule is unclear); allow clears its excluded jobs, exclude excludes the others
python -I questions.py add general "<question>" [job=<id> ...] [detail="..."] [options="a:A|b:B"]
    any other question for the person, with no answer key (example: "Which monitor holds the call?"): the answer is
    kept with a note and printed under "act on", for Claude to act on it
    options: value:label pairs separated by "|" (a label may hold a comma: "fix:Yes, I correct them|no:No"); with no
    "|", by commas. keep=yes: the build keeps a question with jobs open until it is answered, even once its jobs are
    sent; set by itself when a job was already sent or ended at add (example: withdraw from a sent application)
python -I questions.py add task "<what>" link=<url> kind=sign-in|sign-up|ai-interview|test|message|other|draft|send
    [job=<id>] [mail=<message id>] [draft=<draft id> sha=<sha>] [detail="..."]
    a task item (0.88.0): something only the person does, with its link (a sign-in or sign-up: open its tab in their
    Chrome too), shown first on the page with the link and a Done button, and in the dashboard's Do now. mail=: the
    Gmail message it came from, labelled GMAIL_WAITING_LABEL meanwhile. Their Done is recorded at once and printed
    under "finish" (the mail's GMAIL_DONE_LABEL on, GMAIL_WAITING_LABEL off); a wait put on a job with question=<its
    id> ends with it. link=, kind= and mail= are a task's only. Example: add task "Take the AI interview of Acme"
    link=https://example.com/ai/123 kind=ai-interview job=J7 -> t-take-the-ai-interview-of-acme
    0.94.0, two kinds of the Mail session (RULES/hiring-steps.md, "Mail"), each with mail=: draft, a mail with the
    coordinator, holding Mail's draft in detail= (the page shows it as "with the coordinator", no Done button; the
    dashboard leaves it out), ended with close; send, a final Gmail draft that waits for the person's yes, with
    draft=<its draft id> and sha=<questions.py sha of the draft read back>: its Done (the page's button, or answer
    <id> done for the person's own words in the chat) is printed under "send". Example: add task "Send Acme the
    slots reply" link=https://mail.google.com/mail/u/0/#drafts kind=send mail=18c2b draft=r-77 sha=3f9a0c1d2e4b
    job=J7
python -I questions.py list [--open] [task kind=<task kind> [--approved]]   (--open changes nothing: the list holds
    only open questions)
    the open questions, one line each; task kind=draft|send|...: only the open task items of that kind, each with its
    mail, and a send's draft and sha (0.94.0). Example: list task kind=draft. task kind=send --approved: the send
    tasks the person said yes to and not sent yet, "<id> | mail <id> | draft <id> | sha <hash> | yes <source>
    <date>": the only list the Mail session sends from
python -I questions.py close <id> done|read|send|sent
    0.94.0: the coordinator ends a draft task: done (its step recorded), read (nothing to do) or send (its send task
    added); the Mail session marks a send task sent once the mail went out (only one the person said yes to): one
    line with the mail's label change. Example: close t-acme-asks-for-slots read -> "mail 18c2b: cenk-jobs/Read on,
    cenk-jobs/Waiting off". Any other task, or another word: refused (the person's Done ends it)
python -I questions.py sha <file>|-
    0.94.0: the hash a send task holds: the first 12 hex digits of SHA-256 of the text (UTF-8, line ends as LF, each
    line's trailing spaces and the text's ends cut). Its text: the draft read back (get_draft) as one block, the lines
    "To:", "Cc:", "Bcc:", "Subject:" and "Attachments:" (file names, in order), a blank line, then the body, so a
    changed recipient or file changes the hash too. Mail runs it when it adds the task and again before it sends; a
    different hash: not sent
python -I questions.py build <out dir>
    the page's files: <out dir>/questions/<id>.json for each open question and each one done in the last 7 days
    (with its note), and <out dir>/status/run.json (at and summary: when an answer was last recorded, and what;
    checked: the time of this build; open: how many questions wait). First adds the
    "Allow, or exclude?" questions from the person's employer rules: an employer whose finding is "discuss" or
    undecided, asked only once it answers (a job of it that has not ended has a PIPELINE entry with a hiring step or
    a stage other than pending and No answer: a receipt mail is no answer); until then its jobs go on and nothing is
    asked. Then it ends each job question whose jobs all ended: closed, with a note saying when, if one was sent;
    dropped, with a note naming what happened, if none was (excluded, declined, skipped, closed, failed); one
    marked keep, or one the person chose to discuss, stays open (a discussed one with that note, "still needed?").
    A dropped question shows under Done for 7 days, like a closed one. 0.89.0: a sign-in or sign-up task item ends so
    too; an open one of a job whose posting ends (the job's ends) is first, the soonest end first, its text naming
    the end in the computer's zone: "Sign in to Acme's portal: posting ends today 20:00", marked urgent on the page
    within 24 hours of the end. Each build records a fingerprint of the files it writes. pages.py render runs it and
    inlines its files in the page (0.96.0): the page's store holds only the answers.
python -I questions.py build --check
    writes nothing: "the Questions page is behind the records: <n> file(s)" when a build now would write other
    files than the last build did, else "the Questions page is up to date" (export_dashboard.py --check prints it)
python -I questions.py record <answers dir>
    the page's answers, an ArtifactData list of "answers" saved there (<dir>/answers/<id>.json). A typed answer (a
    fact, or a job question without options) is not recorded: it is printed under "read first", and its question
    stays open, for Claude to read it: a plain answer is recorded with answer (spelling and grammar fixed, meaning
    unchanged), a question or remark to Claude is replied to. A button answer is recorded at once: a decision goes to
    employer.py decide (exclude: its jobs not sent yet become excluded; Seen, on a warned employer's booking that
    track.py step add asked: closed, nothing decided), a fact into the master record's form_answers
    or the profile, a job answer into that job's prepared answers. Each handled question gets a note saying what
    happened (example: "Allowed: Acme is cleared by your decision; 1 job goes on.") and stays on the page as done.
    Prints the jobs that can go on and the answers to delete on the page. "discuss" (the middle button on every
    allow-or-exclude and yes-or-no question) records nothing: the question stays open with a note, and is printed
    under "discuss", for Claude to bring up with the person in the chat. A general question's answer, and a keep
    question's button answer, is kept with a note and printed under "act on"; a task's Done is recorded at once, and
    one with a mail printed under "finish" (its labels to change). After record, run build and write the
    page in the same turn: until then the page shows the recorded questions as open. It prints only the lists that
    hold something; with none, one line: "no answers". An answer (a decision's discuss too) ends the wait its question
    put on a job (track.py wait ... question=<id>, 0.88.0), in the same save: the to-do out, the job back to the
    status it waited from, its id under "go on with" (excluded: not); the waits are found by the question's id on the
    jobs, a question with no job= too. Example: one button answer prints its "recorded" line, "go on
    with: J7", "delete these answers ...: job-j7-relocate", the "next" line and "pages behind".
python -I questions.py answer <id> "<answer>"|--file <text file> [typed="<their words>"] [replace=yes]
    record one answer the person gave in the chat (example: after discussing it), the same way as record; --file:
    the answer from a UTF-8 file (a long text, such as an essay written with /cenk-jobs:write);
    typed=: a page answer Claude read and corrected (spelling, grammar): the record keeps their words and the page
    as its source. replace=yes: the profile holds another value and the person, shown both, chose this one.
    A profile answer is never written over another value (it is printed under "ask the person", the question stays
    open), nor without a profile (printed under "no profile"; the person chooses where it goes first).
    A master record at schema 2: a fact's answer is answers.<key>, {value, as_of, source} (long instead of value
    over 80 characters); the entry it replaces goes to career-history.jsonl and typed= to career-log.jsonl ({at,
    key, typed}, appended), both beside the record, never into it. Example: answer fact-notice-period "2 months".
    An answer is never refused for its key: one asked before the vocabulary existed is stored under its question's
    key, and career_view.py check counts that key as outside the vocabulary.
python -I questions.py note <id> "<text>"
    a new note on a question, to show how far its job got (example: "Submitted on 8 Nov; confirmation in Gmail.")
Files: QUESTIONS (default apply/questions.json), MASTER_RECORD, TRACKER, PIPELINE, and the person's profile
(profilelib.py). Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import profilelib as pl  # noqa: E402
import recordlib  # noqa: E402
import careerlib  # noqa: E402
from trackerlib import ENDED_STAGE, flat_jobs  # noqa: E402
from trackerlib import answered as employer_answered  # noqa: E402  (this script's answered() records an answer)
from trackerlib import capped, is_ended, is_over, known_pairs, shorten, CAPS  # noqa: E402
from trackerlib import PAGES_BEHIND, pipeline_entry  # noqa: E402
from trackerlib import is_waiting, note_key, sent_day, waited_from  # noqa: E402  (0.88.0: an answer ends the wait it names)
from trackerlib import SIGN_IN_TASKS, ends_at, ends_kind, ends_text  # noqa: E402  (0.89.0: the posting's end)
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")  # "Łódź" whole on a cp1252 console

KINDS = ("fact", "job", "decision", "general", "task")
# A task item's kinds (0.88.0): what the person does with its link. The Questions page lists them first, as their
# task list; the dashboard's Do now shows each as its own row kind (TASK_ROW in export_dashboard.py).
TASK_KINDS = recordlib.vocabulary("questions", "task")  # sign-in, sign-up, ai-interview, test, message, other
TASK_KEYS = ("link", "kind", "mail", "draft", "sha")  # add's keys only a task takes
MAIL_TASKS = ("draft", "send")  # 0.94.0: the Mail session's task kinds; a draft task is the coordinator's
CLOSE = ("done", "read", "send")  # how the coordinator ends a draft task (close)
SENT = "sent"  # how the Mail session closes a send task it sent (close), after the person's yes
DONE = "done"  # a task's one answer: the page's Done button
SEEN = {"value": "seen", "label": "Seen"}  # a warned employer's booking (track.py step add): its answer besides Exclude
# Question statuses shown under Done. "done" is an older word for answered (seen in a record, 17 Nov): read as answered
# at load and never written (0.67.0). A dropped question (nobody needs it any more) shows there too, with its note,
# so it never leaves the page unsaid.
HANDLED = ("answered", "closed")
SHOWN_DONE = HANDLED + ("dropped",)
KEEP_DONE_DAYS = 7  # a handled question stays on the page this long, with its note
args = sys.argv[1:]
env_args = []
if "--env" in args:
    i = args.index("--env")
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_args = args[i:i + 2]
    del args[i:i + 2]
env = jsenv.load(env_args[1] if env_args else None, __file__)
today = datetime.date.today().isoformat()
# UTC, in the page's own format (Date.toISOString), so the page can compare it with an answer's time.
now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def path_of(key, default):
    return env.path(key) if env.get(key) else os.path.join(env.home, default)


QUESTIONS = path_of("QUESTIONS", "apply/questions.json")
# The Gmail labels a task item's mail gets (RULES/hiring-steps.md, "Mail"): Waiting while the task is open, Done once
# the person pressed Done (0.88.0).
DONE_LABEL = env.get("GMAIL_DONE_LABEL") or "cenk-jobs/Done"
WAITING_LABEL = env.get("GMAIL_WAITING_LABEL") or "cenk-jobs/Waiting"
READ_LABEL = env.get("GMAIL_READ_LABEL") or "cenk-jobs/Read"  # 0.94.0: read, nothing to do
PROFILE_SECTIONS = ("person.", "private.")  # a fact key starting with one of these is a key in the profile


def profile_key(q):
    """The profile key a fact's answer goes to, or None for the master record's form_answers."""
    if q["key"].startswith(PROFILE_SECTIONS):
        return q["key"]
    return f"private.{q['key']}" if q.get("personal") else None


YES = ("yes", "true", "1")
CAREER_LOG = "career-log.jsonl"  # beside the master record: the person's typing at schema 2, appended, never read


def master_at_2():
    """The master record when it is at schema 2, else None: no record, one that cannot be read, or schema 1 (add
    reads nothing of it then, as before 0.65.0). Another schema ends the script in one line."""
    try:
        held = recordlib.load(env, "career", {})[0]
    except (ValueError, SystemExit):
        return None
    return held if isinstance(held, dict) and careerlib.schema_of(held) == 2 else None


def record_answers(key):
    """True when the master record holds an answer for key (any schema; a profile key or no record: False)."""
    try:
        return key in careerlib.answers_given(careerlib.record(env))
    except (SystemExit, OSError, ValueError):
        return False


def vocabulary_check(held, key, new_key):
    """add fact on a record at schema 2: a key outside the answer keys is refused, an alias named by its key; with
    --new-key, returns a function that writes the person's answer-keys.json with it and returns the file's path,
    called by save_questions under the lock of QUESTIONS after its base check, so a refused save adds no key."""
    try:
        keys = careerlib.answer_keys(env)
    except careerlib.PartsError as fault:
        sys.exit(str(fault))
    if key not in keys:
        alias = careerlib.alias_of(keys, key)
        if alias:
            sys.exit(f"key={key} is another name for {alias}: add the fact with key={alias}")
        if not new_key:
            sys.exit(f"key={key} is no answer key (templates/answer-keys.json, or answer-keys.json beside the master "
                     "record): pick one, or --new-key adds it")
    if key in keys:
        return None

    own = os.path.join(os.path.dirname(env.path("MASTER_RECORD")), careerlib.KEYS_OWN)
    held_keys = load(own, None) or {"_about": "The person's own answer keys (questions.py add fact --new-key), read "
                                              "after templates/answer-keys.json.", "version": 1, "keys": {}}
    held_keys.setdefault("keys", {})[key] = {"type": "text", "unit": None, "aliases": []}  # a dict: answer_keys
    text = json.dumps(held_keys, ensure_ascii=False, indent=1) + "\n"

    def add_key():
        recordlib.write_file(own, text)
        return own
    return add_key


def append_lines(path, lines):
    """Lines appended to a JSONL file beside the master record; a file that cannot be written is said, once."""
    try:
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            for line in lines:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError as problem:
        print(f"{os.path.basename(path)}: cannot append to {path}: {problem}", file=sys.stderr)


def load(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError) as problem:
        sys.exit(f"{path} is not readable JSON ({type(problem).__name__}): nothing written")


def save_questions(first=None):
    """QUESTIONS through recordlib: refused (STALE, exit 3) when another command changed it since it was read.
    first: a function that writes another file and returns its path (add fact --new-key's answer key), called under
    the lock of QUESTIONS once its base and change are checked, so a refused save writes neither."""
    global QBASE
    if first is None:
        QBASE = recordlib.save(env, "questions", data, QBASE, "questions.py")
        return
    with recordlib.locked(env, recordlib.path(env, "questions")):
        plans = recordlib.checked(env, [("questions", data, QBASE, ())])
        before = [first()]
        QBASE = recordlib.written(env, plans, "questions.py", before)[0]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "q"


def seen_ask(q):
    """A warned booking's question (track.py warned_booking: options Seen and Exclude), never build's "Allow <employer>,
    or exclude?": each has its own id (seen-<employer>, ask-<employer>), so neither takes the other's text or
    options."""
    return SEEN in (q.get("options") or [])


def free_id(base, whole, same):
    """base, or base-<6 hex of whole> when the question at base is another one (same(q) false), whatever its status,
    or when that hashed id holds this one already: the id never depends on the other question's status. Example: two
    job questions that share their first 30 slug characters, or "Müller" and "Möller" (ask-m-ller)."""
    hashed = f"{base}-{hashlib.sha256(str(whole).encode('utf-8')).hexdigest()[:6]}"
    held = qs.get(base)
    if isinstance(qs.get(hashed), dict) and same(qs[hashed]) or isinstance(held, dict) and not same(held):
        return hashed
    return base


ADD_KEYS = ("key", "job", "personal", "detail", "placeholder", "source", "employer", "category", "options", "keep",
            "same_as", *TASK_KEYS)


def pairs(items):
    out = {}
    for item in items:
        if "=" not in item:
            sys.exit(f"expected key=value, got {item!r}")
        k, v = item.split("=", 1)
        out[k] = v
    return out


def raw_jobs(tracker):
    """The tracker's own job dicts (flat_jobs gives copies), in both tracker shapes."""
    if "jobs" in tracker:
        return {j["id"]: j for j in tracker["jobs"] if isinstance(j, dict) and j.get("id")}
    return {j["id"]: j for c in tracker.get("companies", []) for j in c.get("jobs", []) if isinstance(j, dict)
            and j.get("id")}


def jobs_of(tracker):
    """flat_jobs of the tracker, a row with no id left out (0.81.1: a KeyError; records.py check names such a row)."""
    return [j for j in flat_jobs(tracker) if j.get("id")]


def labels(tracker):
    """{job id: "Company · title"}; flat_jobs gives each job its company in both tracker shapes."""
    return {j["id"]: f"{j.get('company') or ''} · {j.get('title') or ''}"[:80] for j in jobs_of(tracker)}


def job_label(names, job_id):
    return names.get(job_id, job_id)


def asks(tracker, pipeline):
    """{company: {cat, label, level, fact, source, more, jobs}} for each employer the person's rules leave to them, once
    it has answered (trackerlib.answered: a hiring step or Moving forward; a receipt mail or the No answer stage is
    none) and a job of it has not ended. Before that, nothing is asked: the application goes on, and no time goes into
    an employer that never answers."""
    import employerlib as el
    rule_set = el.rules(env)
    out, memo = {}, {}
    for job in jobs_of(tracker):
        company = job.get("company") or ""  # "company": null counts under ""
        entry = pipeline_entry(pipeline, job["id"]) if job["id"] in pipeline else {}
        if not employer_answered(entry) or entry.get("stage") in ENDED_STAGE or is_ended(job.get("status")):
            continue
        if company not in memo:
            memo[company] = ask_of(el, rule_set, company)
        asked, found = memo[company]
        if not found:
            continue
        if asked not in out:
            out[asked] = dict(found[0], more=found[1:], jobs=[job["id"]])
            continue
        # One ask per employer asked: a unit's middle state joins its group's own ask (0.85.0), each category and
        # each job once.
        a = out[asked]
        have = {a["cat"]} | {m["cat"] for m in a["more"]}
        a["more"] += [f for f in found if f["cat"] not in have]
        if job["id"] not in a["jobs"]:
            a["jobs"].append(job["id"])
    return out


def ask_of(el, rule_set, company):
    """(the employer asked, [{cat, label, level, fact, source}]) for one company of a job in process: its findings
    the person's rules leave to them, else its middle state (el.middle_ask); [] when nothing is asked."""
    checks = el.lookup(env, company, facts="flagged")
    verdict, reasons = el.decide(env, company, checks, rule_set)
    # "ask": a finding whose level nobody could settle. The verdict stays, so its jobs go on while this waits.
    if verdict != "discuss" and not (verdict == "allow" and any(r.startswith("ask: ") for r in reasons)):
        return company, []
    found = []
    decided = el.decisions_in_force(env, company)[1]  # a category the person decided is never asked again
    for cat, k in checks.items():
        s = rule_set["categories"].get(cat)
        if not el.counts(k) or s is None or cat in decided:
            continue
        level = el.level_of(k)  # the second check's own level when there is one
        if level != "none" and el.act_for(s, level) in ("discuss", "ask"):
            found.append({"cat": cat, "label": s.get("label", cat), "level": level, "fact": k.get("fact", ""),
                          "source": k.get("source_url", "")})
    # 0.85.0, the middle state: discuss because the findings that excluded it were cleared; asked under the entry
    # that holds it, the answer deciding each category it was excluded for (el.middle_ask); beside the company's own
    # findings when it holds it itself
    asked, middle = el.middle_ask(env, company, rule_set)
    if not found:
        return asked, middle
    return company, found + ([m for m in middle if m["cat"] not in {f["cat"] for f in found}]
                             if asked == company else [])


def ended_jobs(tracker, pipeline):
    """({job id: applied date} of the jobs sent, set of the jobs sent or ended): is_over or a PIPELINE row."""
    flat = jobs_of(tracker)
    sent = {j["id"]: j.get("applied") or "" for j in flat if j.get("status") == "submitted" or j["id"] in pipeline}
    return sent, set(sent) | {j["id"] for j in flat if is_over(j.get("status"))}


def ended_text(job_ids, tracker, pipeline, names):
    """What happened to a question's jobs, for its note. Example: "Acme · Engineer was skipped"."""
    flat = {j["id"]: j for j in jobs_of(tracker)}
    parts = []
    for j in job_ids:
        entry = pipeline_entry(pipeline, j) if j in pipeline else {}
        how = entry.get("stage") if entry.get("stage") in ENDED_STAGE else (flat.get(j) or {}).get("status") or "ended"
        parts.append(f"{job_label(names, j)} was {how}")
    return "; ".join(parts)


def doc_digest(doc):
    """A short fingerprint of one page file: the same records give the same fingerprint at any minute."""
    return hashlib.sha256(json.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def parse_options(text):
    """[{value, label}] from "a:A|b:B", or from "a:A,b:B" when there is no "|" (a label with a comma needs "|")."""
    out = []
    for o in (o.strip() for o in text.split("|" if "|" in text else ",")):
        if o:
            value, _, label = o.partition(":")
            out.append({"value": value, "label": label or value})  # "yes" alone: its own label
    return out


def asked_again(qid, fresh):
    """The question qid as fresh, open again. One answered before keeps that answer and its date in earlier, newest
    last (0.83.0: an answered record was replaced whole, its answer lost); the page shows the newest under the new
    question. A question with no answer kept (one recorded before 0.83.0, a fact the profile keeps, a personal one)
    adds none: a note is no answer. The answer stays in the questions record and on the person's own Questions page,
    nowhere else. Example: earlier [{"answer": "allow", "date": "2026-11-20"}]."""
    old = qs.get(qid) or {}
    given = old.get("answer")
    answer = given.get("answer") if isinstance(given, dict) else given
    earlier = [e for e in old.get("earlier") or [] if isinstance(e, dict)]
    if old.get("status") == "answered" and answer not in (None, ""):  # a note is no answer: none kept (0.83.0)
        earlier.append({"answer": str(answer), "date": old.get("answered", "")})
    if earlier:
        fresh["earlier"] = earlier
    qs[qid] = fresh
    return fresh


def answered(given, entry):
    """The job's prepared answer to write: entry, or the answer it holds to that question already when that is entry
    but for its date (0.84.0): the same answer recorded again keeps its first date, so a write cut short and run again
    on another day gives the prep file's own content. Example: {"question": "Can you travel?", "answer": "Yes",
    "date": "2026-11-30", "source": "Questions page"} stays as it is when "Yes" comes again on 2026-12-01."""
    def but_date(a):
        return {k: v for k, v in a.items() if k != "date"} if isinstance(a, dict) else a
    held = next((a for a in given if isinstance(a, dict) and a.get("question") == entry["question"]), None)
    return held if held is not None and but_date(held) == but_date(entry) else entry


def page_doc(q, jobs):
    last = (q.get("earlier") or [None])[-1]
    doc = {"kind": q["kind"], "text": q["text"], "detail": q.get("detail", ""), "source": q.get("source", ""),
           "earlier": f"{last.get('answer', '')}, {last.get('date', '')}".strip(", ") if isinstance(last, dict) else "",
           "employer": q.get("employer", ""), "role": q.get("role", ""),
           "jobs": [job_label(jobs, j) for j in q.get("jobs", [])][:8], "personal": bool(q.get("personal")),
           "category": q.get("category_label", ""), "placeholder": q.get("placeholder", ""),
           "open": q["status"] == "open", "done": q["status"] in SHOWN_DONE, "note": q.get("note", ""),
           "noted_at": q.get("noted_at", ""), "order": q.get("order", 0), "options": q.get("options", []),
           "task": q.get("task", ""), "link": q.get("link", ""),  # a task item's kind and its page (0.88.0)
           "urgent": True if q.get("urgent") else None}  # 0.89.0: a sign-in ask within 24 hours of its posting's end
    return {k: v for k, v in doc.items() if v not in ("", [], None) or k in ("open", "personal", "done")}


def recent(q):
    """A question done or dropped within KEEP_DONE_DAYS: it stays on the page with its note."""
    if q["status"] not in SHOWN_DONE or not q.get("noted_at"):
        return False
    try:
        noted = datetime.datetime.fromisoformat(str(q["noted_at"]).replace("Z", "+00:00"))
    except ValueError:
        return False  # a time nobody can read is not recent
    if noted.tzinfo is None:
        return False  # a date with no time zone ("2026-11-20"), written by hand: not one of this script's
    return datetime.datetime.now(datetime.timezone.utc) - noted < datetime.timedelta(days=KEEP_DONE_DAYS)


def run(script, *argv):
    # -X utf8: a child under -I writes the console's code page otherwise (cp1252), which UTF-8 cannot read.
    cmd = cli.child(os.path.join(HERE, script), *argv, *env_args)
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode == recordlib.STALE_EXIT:  # another command wrote the file meanwhile: once more, on the new one
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.stdout is None:
        raise RuntimeError(f"{script} {' '.join(argv)} failed: its output could not be read")
    if res.returncode:
        raise RuntimeError(f"{script} {' '.join(argv)} failed: {(res.stderr or '').strip() or res.stdout.strip()}")
    return res.stdout.strip()




def draft_sha(text):
    """sha's hash: the draft's text with LF line ends, each line's trailing spaces and the text's ends cut."""
    # A Windows pipe in text mode can double the CR ("\r\r\n"): every CR run before a LF is one line end.
    body = "\n".join(line.rstrip() for line in re.sub(r"\r+\n", "\n", text).replace("\r", "\n").split("\n")).strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


if args[:1] == ["sha"]:
    if len(args) != 2:
        sys.exit(cli.usage(__doc__, __file__))
    try:
        if args[1] == "-":
            raw = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            with open(args[1], encoding="utf-8-sig") as fh:
                raw = fh.read()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"sha: cannot read {args[1]} as UTF-8 text: {type(e).__name__}")
    print(draft_sha(raw))
    sys.exit(0)
if not args or args[0] not in ("add", "list", "build", "record", "answer", "note", "close"):
    sys.exit(cli.usage(__doc__, __file__))
ST = jobstore.open(env, missing={"tracker": {}})  # the reads of add and build; each file read once, at first use
data, QBASE = recordlib.load_or_exit(env, "questions", {
    "_about": "Questions for the person, asked once on their Questions page (questions.py). status: open, answered "
              "(written into the records), closed (its jobs were sent first) or dropped.",
    "questions": {}})
qs = data.get("questions") if isinstance(data, dict) else None
if not isinstance(qs, dict):
    sys.exit(f"{QUESTIONS}: no \"questions\" object: nothing read")
for qid_, q in qs.items():  # a question a session wrote by hand: each field the commands read, named when missing
    if not isinstance(q, dict):
        sys.exit(f"{QUESTIONS}: question {qid_} is no object: nothing read")
    for field in ("status", "kind", "asked", "text"):
        if not isinstance(q.get(field), str) or not q[field]:
            sys.exit(f"{QUESTIONS}: question {qid_} has no {field}: nothing read")
    if "jobs" in q and not (isinstance(q["jobs"], list) and all(isinstance(j, str) for j in q["jobs"])):
        sys.exit(f"{QUESTIONS}: question {qid_}'s jobs is no list of job ids: nothing read")
for q in qs.values():  # "done" is read as answered; a save writes answered (0.67.0)
    if q.get("status") == "done":
        q["status"] = "answered"

if args[0] == "add":
    if len(args) < 3 or args[1] not in KINDS:
        sys.exit(cli.usage(__doc__, __file__))
    # A question is a wish: over 200 characters, or a key add does not read, is refused, nothing written (0.68.0).
    kind, text = args[1], capped("question", args[2], False)
    one_job, new_key, replace = ("--one-job" in args[3:], "--new-key" in args[3:], "--replace" in args[3:])
    rest = [a for a in args[3:] if a not in ("--one-job", "--new-key", "--replace")]
    known_pairs(rest, ADD_KEYS, False, "questions.py add")
    job_ids = [a.split("=", 1)[1] for a in rest if a.startswith("job=")]
    opts = pairs(a for a in rest if not a.startswith("job="))
    if job_ids:
        opts["job"] = job_ids[0]
    # A question about several postings names each one's job, or it goes when that one job ends (seen 20 Nov 2026:
    # a question on five postings, recorded with one job, was dropped when that job was skipped).
    links = {u.rstrip("/.,;:") for u in re.findall(r"https?://[^\s\"'<>)]+", f"{text} {opts.get('detail', '')}")}
    if len(job_ids) == 1 and len(links) > 1 and not one_job:
        sys.exit(f"{len(links)} links and one job: name every job, job=<id> per posting (--one-job: the links all "
                 "belong to that one job)")
    if kind == "fact" and not opts.get("key"):
        sys.exit("a fact needs key=<answer key>")
    if kind == "fact" and not profile_key({"key": opts["key"], "personal": opts.get("personal") in YES}):
        held = master_at_2()
        add_key = vocabulary_check(held, opts["key"], new_key) if held is not None else None
    else:
        add_key = None
    if kind == "job" and not opts.get("job"):
        sys.exit("a job question needs job=<id>")
    if kind != "task" and any(k in opts for k in TASK_KEYS):
        sys.exit("link=, kind=, mail=, draft= and sha= are a task's: questions.py add task \"<what>\" link=<url> "
                 "kind=<kind>")
    if kind == "task" and opts.get("kind") in MAIL_TASKS and not opts.get("mail"):
        sys.exit(f"a {opts['kind']} task needs mail=<the Gmail message id>")
    if kind == "task" and (opts.get("kind") == "send") != bool(opts.get("draft") and opts.get("sha")):
        sys.exit("draft= and sha= go together, on a send task only: kind=send draft=<draft id> sha=<questions.py sha>")
    if opts.get("sha") and not re.fullmatch(r"[0-9a-f]{12}", opts["sha"]):
        sys.exit("sha is the 12 hex digits questions.py sha prints")
    if kind == "task" and (not re.match(r"https?://\S+$", opts.get("link", "")) or opts.get("kind") not in TASK_KINDS):
        sys.exit(f"a task needs link=<its http(s) page> and kind= one of {', '.join(TASK_KINDS)}")
    if kind == "decision" and not (opts.get("employer") and opts.get("category")):
        sys.exit("a decision needs employer=<name> and category=<category>")
    cats = [c.strip() for c in opts.get("category", "").split(",") if c.strip()] if kind == "decision" else []
    if kind == "decision":
        import employerlib as el
        for c in cats or [""]:
            if c not in el.categories(env):
                sys.exit(f"category must be one of {', '.join(el.categories(env))} (several: category=a,b)")
        opts["category"] = cats[0]
    is_seen = kind == "decision" and seen_ask({"options": parse_options(opts.get("options") or "")})
    qid = {"fact": lambda: f"fact-{slug(opts['key'])}",
           "job": lambda: f"job-{slug(opts['job'])}-{slug(text)[:30].rstrip('-')}",
           "decision": lambda: f"{'seen' if is_seen else 'ask'}-{slug(opts['employer'])}",
           "general": lambda: f"q-{slug(text)[:40].rstrip('-')}",
           "task": lambda: f"t-{slug(text)[:40].rstrip('-')}"}[kind]()
    # The same id for another open question (two texts of one start, two employers of one slug): its own id.
    if kind == "decision":
        qid = free_id(qid, opts["employer"], lambda o: o.get("employer") == opts["employer"] and seen_ask(o) == is_seen)
    elif kind in ("job", "general", "task"):
        qid = free_id(qid, text, lambda o: o.get("text") == text)
    q = qs.get(qid)
    if kind == "fact" and not replace and (q and q.get("status") == "answered" or record_answers(opts["key"])):
        sys.exit(f"key={opts['key']} is answered already: a new fact takes its own key (example: years_kotlin, "
                 "with --new-key), or --replace asks this one again: nothing written")
    had = list(q.get("jobs", [])) if q and q["status"] == "open" else []  # 0.115.0: a task's new jobs meet a step
    if q and q["status"] == "open":
        q["jobs"] = q.get("jobs", []) + [j for j in job_ids if j not in q.get("jobs", [])]
    else:
        q = asked_again(qid, {"kind": kind, "text": text, "status": "open", "asked": today, "jobs": list(job_ids)})
        for k in ("key", "detail", "placeholder", "source", "employer", "category"):
            if opts.get(k):
                q[k] = opts[k]
        if kind == "decision":
            import employerlib as el
            q["category_label"] = el.rules(env)["categories"].get(opts["category"], {}).get("label", opts["category"])
            if len(cats) > 1:
                q["categories"] = cats  # the answer decides each (record)
            q["manual"] = True  # asked by hand: the build keeps it until it is answered
        if opts.get("options"):
            q["options"] = parse_options(opts["options"])
        if kind == "job" and opts.get("same_as"):
            q["same_as"] = opts["same_as"]
        if kind == "task":  # its link, its kind (q["task"]) and the mail it came from
            q.update(link=opts["link"], task=opts["kind"], **{k: opts[k] for k in ("mail", "draft", "sha")
                                                               if opts.get(k)})
        if kind == "job":
            j = next((x for x in ST.jobs("all") if x.get("id") == opts["job"]), {})
            q.update(employer=j.get("company", ""), role=j.get("title", ""))
        if opts.get("personal") in YES:
            q["personal"] = True
    # A question about a job already sent or ended (example: withdraw from a sent application) is never closed by the
    # build for being moot: it stays open until the person answers it.
    pipeline = ST.pipeline("all")  # the archived jobs too (0.78.0)
    if opts.get("keep") in ("yes", "true", "1") or \
            set(q.get("jobs", [])) & ended_jobs(ST.tracker(scope="all"), pipeline)[1]:
        q["keep"] = True
    save_questions(add_key)  # the new answer key, if any, under the same lock after the base check
    if add_key:
        print(f"answer key {opts['key']} added")
    print(qid, "->", ", ".join(q.get("jobs", [])) or "no job")
    # 0.115.0: a task item added for a job is a step of it: the to-dos it meets go (track.py todo <id> met step).
    for job_id in [j for j in q.get("jobs", []) if j not in had] if kind == "task" else []:
        try:
            said = run("track.py", "todo", job_id, "met", "step")
        except RuntimeError as fault:
            said = f"{job_id}: its to-dos not checked ({fault}) -> track.py todo {job_id} met step"
        for line in said.splitlines():  # the to-dos taken out, or the fault; not "no to-do met", not the pages line
            if ": the to-do " in line or "not checked" in line:
                print(line)
    print(PAGES_BEHIND)

elif args[0] == "list":
    approved = "--approved" in args[1:]
    rest = [a for a in args[1:] if a not in ("--open", "--approved")]
    only = ""
    if rest:  # 0.94.0: list task kind=<task kind>
        if len(rest) != 2 or rest[0] != "task" or not rest[1].startswith("kind=") or rest[1][5:] not in TASK_KINDS:
            sys.exit(f"questions.py list task kind=<{'|'.join(TASK_KINDS)}>")
        only = rest[1][5:]
    if approved and only != "send":
        sys.exit("--approved lists send tasks: questions.py list task kind=send --approved")
    if approved:  # the person's yes, kept on the task until Mail marks it sent (close <id> sent)
        for qid, q in qs.items():
            yes = q.get("yes") or {}
            if q["kind"] == "task" and q.get("task") == "send" and q["status"] == "answered" and yes \
                    and not q.get("sent"):
                print(f"{qid} | mail {q.get('mail', '?')} | draft {q.get('draft', '?')} | sha {q.get('sha', '?')} | "
                      f"yes {yes.get('source', '?')} {yes.get('date', '?')}")
        sys.exit(0)
    for qid, q in qs.items():
        if q["status"] != "open" or (only and (q["kind"] != "task" or q.get("task") != only)):
            continue
        more = "".join(f" {k} {q[k]}" for k in ("mail", "draft", "sha") if only and q.get(k))
        print(f"{qid:44} {q['kind']:8} {q['text'][:70]}  [{', '.join(q.get('jobs', []))}]{more}")

elif args[0] == "close":
    if len(args) != 3 or args[2] not in CLOSE + (SENT,):
        sys.exit(cli.usage(__doc__, __file__))
    q = qs.get(args[1])
    if not q:
        sys.exit(f"no question {args[1]!r}")
    if q["kind"] == "task" and q.get("task") == "send" and args[2] == SENT:
        if not q.get("yes") or q["status"] != "answered" or q.get("sent"):
            sys.exit(f"{args[1]}: no yes of the person waiting to be sent (list task kind=send --approved)")
        q.update(sent=today, noted_at=now, note=f"Sent on {today}, after your yes.")
        save_questions()
        print(f"{args[1]} -> sent; mail {q.get('mail', '?')}: {DONE_LABEL} on, {WAITING_LABEL} off")
        print(PAGES_BEHIND)
        sys.exit(0)
    if q["kind"] != "task" or q.get("task") != "draft" or args[2] == SENT:
        sys.exit(f"{args[1]} is no draft task: the person's Done ends it (record, or answer <id> done); a send task "
                 "takes only sent")
    if q["status"] != "open":
        sys.exit(f"{args[1]} is {q['status']} already")
    note = {"done": "Done by Claude: its step is recorded.", "read": "Read by Claude: nothing to do.",
            "send": "Its final text waits for your yes as a send task."}[args[2]]
    q.update(status="answered", answered=today, noted_at=now, note=note,
             answer={"answer": args[2], "date": today, "source": "coordinator"})
    save_questions()
    label = {"done": f"{DONE_LABEL} on, {WAITING_LABEL} off", "read": f"{READ_LABEL} on, {WAITING_LABEL} off",
             "send": f"{WAITING_LABEL} stays (its send task)"}[args[2]]
    print(f"{args[1]} -> closed ({args[2]}); mail {q.get('mail', '?')}: {label}")
    print(PAGES_BEHIND)

elif args[0] == "note":
    if len(args) < 3 or args[1] not in qs:
        sys.exit(cli.usage(__doc__, __file__) if len(args) < 3 else f"no question {args[1]!r}")
    qs[args[1]].update(note=args[2], noted_at=now)
    save_questions()
    print(args[1], "-> note set")
    print(PAGES_BEHIND)

elif args[0] == "build":
    if len(args) < 2:
        sys.exit(cli.usage(__doc__, __file__))
    check = args[1] == "--check"
    out_dir = None if check else args[1]
    if len(args) != 2:
        sys.exit(cli.usage(__doc__, __file__))
    tracker = ST.tracker(scope="all")  # a question's ended job keeps its label, archived too (0.78.0)
    pipeline = ST.pipeline("all")
    jobs = labels(tracker)
    asked = asks(tracker, pipeline)
    for company, a in asked.items():
        # Two employers of one slug ("Müller", "Möller"): each its own question, never one pooling both's jobs.
        # A warned booking's open Seen question of the same employer keeps its own (seen_ask).
        qid = free_id(f"ask-{slug(company)}", company, lambda o: o.get("employer") == company and not seen_ask(o))
        more = "".join(f" Also: {m['label']} ({m['level']}): {m['fact']}" for m in a["more"])
        q = qs.get(qid)
        if not q or q["status"] != "open":
            q = asked_again(qid, {"kind": "decision", "status": "open", "asked": today})
        q.update(text=f"Allow {company}, or exclude?", employer=company, category=a["cat"],
                 categories=[a["cat"]] + [m["cat"] for m in a["more"]], category_label=a["label"],
                 detail=f"{a['label']} ({a['level']}): {a['fact']}{more}"
                        + (" The level could not be settled; your applications there go on meanwhile."
                           if a["level"] == "undecided" else ""),
                 source=a["source"], jobs=sorted(set(q.get("jobs", [])) | set(a["jobs"])))
    # A decision nobody needs any more (decided elsewhere, or its jobs went): dropped, with the date and a note.
    for qid, q in qs.items():
        if q["kind"] == "decision" and q["status"] == "open" and not q.get("manual") and q.get("employer") not in asked:
            q.update(status="dropped", dropped=today, noted_at=now,
                     note="Dropped: no application waits on this decision now.")
    # A job question whose jobs all ended (the asks() rule: is_over or a PIPELINE row), so nobody answers it for
    # nothing: closed with a note when one was sent, else dropped with a note. One the person chose to discuss stays
    # open, with what happened to its jobs: only the person drops it.
    # 0.89.0: a sign-in or sign-up task item too (its job closed when its posting ended: track.py ends).
    sent, ended = ended_jobs(tracker, pipeline)
    for qid, q in qs.items():
        if (q["kind"] == "job" or q["kind"] == "task" and q.get("task") in SIGN_IN_TASKS) and q["status"] == "open" \
                and not q.get("keep") and q.get("jobs") and all(j in ended for j in q["jobs"]):
            if any(j in sent for j in q["jobs"]):
                when = max(sent.get(j, "") for j in q["jobs"]) or today
                q.update(status="closed", closed=today, noted_at=now,
                         note=f"Closed: the application was sent on {when}; nothing to answer now.")
            elif q.get("discuss"):
                note = f"{ended_text(q['jobs'], tracker, pipeline, jobs)}: still needed?"
                if q.get("note") != note:
                    q.update(note=note, noted_at=now)
            else:
                q.update(status="dropped", dropped=today, noted_at=now,
                         note=f"Dropped: {ended_text(q['jobs'], tracker, pipeline, jobs)}; nothing to answer now.")
    # The page's files: one per open question and per one done or dropped in the last KEEP_DONE_DAYS. An open sign-in
    # or sign-up task of a job whose posting ends (0.89.0, trackerlib.ends_at) first, the soonest end first, its text
    # naming the end: "Sign in to Acme's portal: posting ends today 20:00".
    clock = datetime.datetime.now().astimezone()
    ending, flat = {}, {j["id"]: j for j in jobs_of(tracker)}
    for qid, q in qs.items():
        if q["status"] != "open" or q["kind"] != "task" or q.get("task") not in SIGN_IN_TASKS:
            continue
        ends = [ends_at(flat[j]) for j in q.get("jobs") or [] if j in flat and j not in ended]
        if any(e is not None for e in ends):
            ending[qid] = min(e for e in ends if e is not None)
    docs, open_ids = {}, []
    for n, (qid, q) in enumerate(sorted(((k, v) for k, v in qs.items() if v["status"] == "open" or recent(v)),
                                        key=lambda kv: (kv[0] not in ending, ending[kv[0]][0] if kv[0] in ending
                                                        else clock, kv[1].get("category_label", ""), kv[1]["asked"],
                                                        kv[0]))):
        shown = dict(q, order=n)
        if qid in ending:
            state = ends_kind(ending[qid], clock)
            shown["text"] = f"{q['text']}: posting {'ended' if state == 'past' else 'ends'} " \
                            f"{ends_text(ending[qid], clock)}"
            shown["urgent"] = state == "urgent"  # the page's Urgent chip (RULES/urgent.md)
        docs[qid] = page_doc(shown, jobs)
        if q["status"] == "open":
            open_ids.append(qid)
    # at: when an answer was last recorded (the page's Send button counts the answers saved after it). open: how many
    # questions wait. The dashboard's link too, so the page links back to it. recorded_at: the last answer really
    # recorded, from the questions themselves when the record has none (a round that only read a Discuss, or a record
    # from before 0.42.0). Seen: an 18 Nov answer shown as none. "to discuss" is counted now, never copied from the
    # last record (seen 20 Nov 2026: "2 to discuss" with none left).
    handled = dict(data.get("handled") or {"at": "", "summary": ""})
    handled["recorded_at"] = handled.get("recorded_at") or max(
        (q.get("noted_at", "") for q in qs.values() if q["status"] == "answered"), default="")
    recorded = re.match(r"\d+ recorded", handled.get("summary") or "")
    if recorded:
        talks = sum(1 for x in qs.values() if x["status"] == "open" and x.get("discuss"))
        handled["summary"] = recorded.group(0) + (f", {talks} to discuss" if talks else "")
    # 0.94.0: a draft task is the coordinator's: not counted as waiting on the person.
    theirs = [i for i in open_ids if not (qs[i]["kind"] == "task" and qs[i].get("task") == "draft")]
    status_doc = dict(handled, open=len(theirs), dashboard=env.get("DASHBOARD_URL") or "")
    # What this build puts on the page, so --check can tell when the records moved on without a build.
    digests = {qid: doc_digest(doc) for qid, doc in docs.items()}
    digests["status/run.json"] = doc_digest(status_doc)
    if check:
        before = (data.get("page") or {}).get("docs")
        if before is None:
            print("the Questions page has no build record -> pages.py render <out dir>, then publish it")
        else:
            behind = sorted(k for k in set(before) | set(digests) if before.get(k) != digests.get(k))
            print(f"the Questions page is behind the records: {len(behind)} file(s) -> pages.py render <out dir>, "
                  "then publish it" if behind else "the Questions page is up to date")
        sys.exit(0)
    # The page's files first, then the build record: a file that cannot be written leaves the record as it was, so
    # build --check still says the page is behind.
    try:
        for qid, doc in docs.items():
            recordlib.write_file(os.path.join(out_dir, "questions", qid + ".json"),
                                 json.dumps(doc, ensure_ascii=False, indent=1))
        # checked: this build, so a page nobody answered for two runs still says when Claude last looked.
        recordlib.write_file(os.path.join(out_dir, "status", "run.json"),
                             json.dumps(dict(status_doc, checked=now), ensure_ascii=False, indent=1))
    except OSError as fault:
        sys.exit(f"build: the page's files not written in {out_dir} ({fault.strerror or fault}): "
                 f"{QUESTIONS} not changed")
    data["page"] = {"built": now, "docs": digests}
    save_questions()
    shown = list(docs)
    print(f"{len(open_ids)} open and {len(shown) - len(open_ids)} done questions -> {os.path.join(out_dir, 'questions')}")
    print("on the page:", " ".join(shown))

else:  # record, answer
    if len(args) < (3 if args[0] == "answer" else 2):
        sys.exit(cli.usage(__doc__, __file__))
    typed, replace = "", False
    if args[0] == "answer":
        text, more = args[2], args[3:]
        if text == "--file":
            # A long text (an essay written with the person) comes in a UTF-8 file: a console mangles it in argv.
            if not more:
                sys.exit("answer <id> --file <UTF-8 text file>")
            try:  # utf-8-sig: a file saved by Windows PowerShell 5.1 starts with a BOM, no part of the answer
                with open(more[0], encoding="utf-8-sig") as fh:
                    text = fh.read().strip()
            except (OSError, UnicodeDecodeError) as e:
                sys.exit(f"answer: cannot read {more[0]} as UTF-8 text: {type(e).__name__}")
            more = more[1:]
        # typed="<their words>": a page answer Claude read and corrected keeps its source and the person's wording.
        typed = next((a.split("=", 1)[1] for a in more if a.startswith("typed=")), "")
        replace = "replace=yes" in more
        given = [(args[1], text, "Questions page, read by Claude" if typed else "chat")]
    else:
        # A round where nobody answered may save no answers folder: "no answers", as before; a folder that is not
        # there at all is a wrong path.
        if not os.path.isdir(args[1]):
            sys.exit(f"record: no folder {args[1]}: the page's answers are saved as <dir>/answers/*.json")
        given = []
        for f in sorted(glob.glob(os.path.join(args[1], "answers", "*.json"))):
            try:  # one answer to every fault of a file (no JSON, not UTF-8, another shape, held open): named, left out
                with open(f, "rb") as fh:
                    saved = json.loads(fh.read().decode("utf-8-sig"))
            except (OSError, ValueError):
                saved = None
            if not isinstance(saved, dict):  # 0.83.0: read as no answer in silence, or the round ended at it
                print(f"{os.path.basename(f)}: no answer file (a JSON object with answer): left out")
                continue
            given.append((os.path.basename(f)[:-5], saved.get("answer", ""), "Questions page"))
    # The tracker this run writes, through its own store: opened again after a script rewrote the file (call()).
    TST = jobstore.open(env, write="questions.py")
    # Every job, the archived ones too (0.78.0): an ended job reads as ended; a put on one takes it back.
    tracker = TST.tracker(scope="all")
    jobs = raw_jobs(tracker)
    master, MBASE = recordlib.load_or_exit(env, "career", {})
    at_2 = careerlib.schema_of(master) == 2  # another schema ends here, before anything is written
    if at_2:
        careerlib.answer_entries(master)  # a broken stored answer ends here too, before any write (profile too)
    beside = os.path.dirname(env.path("MASTER_RECORD"))
    later = {"career-history.jsonl": [], CAREER_LOG: []}  # appended once the record holding them is written
    changed = {"tracker": False, "master": False}
    go_on, delete, discuss, read_first, ask_person, no_profile, act_on, finish = [], [], [], [], [], [], [], []
    send = []  # 0.94.0: the send tasks the person said yes to: Mail sends each draft
    recorded = []  # this round's recorded ids; delete also lists answers of questions handled earlier
    names = labels(tracker)

    def titles(ids):
        return ", ".join(names.get(j, j) for j in ids) or "no job waiting"

    def flush():
        """Write what this run changed so far: before a script rewrites the tracker, before stopping, at the end.
        The tracker, QUESTIONS and the master record go together as one write (the store's save_with, 0.84.0): every
        base and check before the first file."""
        global QBASE, MBASE
        others = [("questions", data, QBASE, ())] + ([("career", master, MBASE, ())] if changed["master"] else [])
        bases = TST.save_with(others) if changed["tracker"] else recordlib.save_many(env, others, "questions.py")
        QBASE = bases[0]
        MBASE = bases[-1] if changed["master"] else MBASE
        changed.update(tracker=False, master=False)
        for name, lines in later.items():
            if lines:
                append_lines(os.path.join(beside, name), lines)
                lines.clear()

    def to_profile(key, value, private):
        """Writes one answer into the profile by compare-and-set: (True, "") when it is there now, else (False, why):
        "different", or why there is no readable profile. A private answer with the same answer counts as there."""
        try:
            current = pl.get(key, env)
            if private and isinstance(current, dict) and current.get("answer") == value["answer"]:
                return True, ""
            pl.set_value(key, value, current if replace else pl.ABSENT, env)
            return True, ""
        except pl.ProfileError as e:
            return False, ("different" if e.code == 3 else str(e))

    def end_waits(qid):
        """The waits this question's answer ends (0.88.0): every job's to-dos that name it (track.py wait ...
        question=<id>) taken out, and a wait on it (waits_on.question) over: the job back to the status it waited from
        (trackerlib.waited_from), a job in no waiting status (sent: 0.101.0) keeping its own, both kept in a history
        row, as track.py signed-in ends a sign-in's wait. Written with
        the answer, in the same save. The waits are found by the question's id on the jobs, never by its jobs list: a
        question added with no job=, or a task item's Done, ends a wait on it too. Returns the jobs freed. Example: J7
        needs-person "go on, or exclude?" -> pending, its to-do gone; J8, sent: still submitted, its to-do gone."""
        freed = []
        for job_id, row in list(jobs.items()):
            gone = [t for t in row.get("todo") or [] if isinstance(t, dict) and t.get("question") == qid]
            held = row.get("waits_on") if isinstance(row.get("waits_on"), dict) else {}
            waits = held.get("question") == qid  # whatever the status: a sent job waits and stays submitted
            if not gone and not waits:
                continue
            job = TST.full(row)
            left = [t for t in job.get("todo") or [] if not (isinstance(t, dict) and t.get("question") == qid)]
            if left:
                job["todo"] = left
            else:
                job.pop("todo", None)
            change = {"date": today, "status": job.get("status", ""),
                      note_key(tracker): f"answered on the Questions page: {qid}"}  # the older shape's: outcome
            if waits:
                if is_waiting(job.get("status")):
                    change["status"] = job["status"] = waited_from(job)
                    if job["status"] == "submitted" and not job.get("applied") and sent_day(job, note_key(tracker)):
                        job["applied"] = sent_day(job, note_key(tracker))  # a sent job needs its day (recordlib.rules)
                else:  # never under "go on with", the jobs still to send
                    print(f"{job_id}: still {job.get('status')}, its wait on {qid} is over")
                change["waits_on"] = job.pop("waits_on")
            if gone:
                change["todo_dropped"] = gone
            job.setdefault("history", []).append(change)
            TST.put(row, job)
            changed["tracker"] = True
            freed.append(job_id)
        return freed

    def call(script, *argv):
        """Run employer.py, track.py or offers.py, which write records of their own: flush first, then read the tracker back."""
        global tracker, jobs, TST
        flush()
        try:
            out = run(script, *argv)
        except RuntimeError as e:
            sys.exit(f"{e}. The answers before it are recorded; this one and the rest stay open.")
        TST = jobstore.open(env, write="questions.py")
        tracker = TST.tracker(scope="all")
        jobs = raw_jobs(tracker)
        return out

    for qid, answer, source in given:
        q = qs.get(qid)
        answer = str(answer).strip()
        if not q or q["status"] != "open" or not answer:
            print(f"{qid}: skipped ({'no such open question' if not q or q['status'] != 'open' else 'empty answer'})")
            if q and q["status"] != "open":
                delete.append(qid)
            continue
        if answer == "discuss":
            q.setdefault("discuss", today)
            if not q.get("note", "").startswith("You chose Discuss"):
                q.update(note="You chose Discuss: Claude brings it up with you in your main session.", noted_at=now)
            discuss.append(f"{qid} ({q.get('employer') or ', '.join(q.get('jobs', []))}: {q['text']})")
            if q["kind"] == "decision":  # a discuss is an answer of an allow-or-exclude ask: its jobs go on meanwhile
                go_on += end_waits(qid)
            continue
        # Typed text is what the page shows as a reply box: no buttons (index.html), never a decision.
        if source == "Questions page" and q["kind"] not in ("decision", "task") and not q.get("options"):
            # Typed text: Claude reads it first. A plain answer is recorded with answer, its spelling and grammar
            # fixed; a question or remark to Claude ("did we already send this?") gets a reply, nothing recorded.
            read_first.append(("[private] " if q.get("personal") else "") + f"{qid} | {q['text']} | {answer}")
            continue
        entry = {"answer": answer, "date": today, "source": source}
        keep_wait = False  # an allow that another category still overrides: the job does not go on, its wait stays
        if args[0] == "answer" and typed and typed != answer:
            entry["typed"] = typed
        if q["kind"] == "decision" and answer == "seen" and SEEN in (q.get("options") or []):
            # A warned employer's booking (0.88.0, track.py step add): the person saw the warning; nothing is decided,
            # its applications go on. Exclude takes the decision road below.
            note = f"Seen: {q.get('employer', '')}'s warning; nothing decided, its applications go on."
        elif q["kind"] == "decision":
            if answer not in ("allow", "exclude"):
                print(f"{qid}: skipped (a decision is allow, exclude, or seen where it offers it)")
                continue
            # The answer covers every category the question named (its detail lists them), each a decision.
            for cat in q.get("categories") or [q["category"]]:
                print(call("employer.py", "decide", q["employer"], answer, cat))
            # A decision covers its category: another category of the employer may still exclude it.
            import employerlib as el
            # a held exclusion (0.85.0) stays too: "when screened"
            still = [f["category"] or ("" if f["origin"] != "held" else "held")
                     for f in el.excluding(env, q["employer"])] if answer == "allow" else []
            keep_wait = bool(still)
            waiting = [j for j in q.get("jobs", []) if not is_over((jobs.get(j) or {}).get("status")) or
                       (answer == "allow" and not still and (jobs.get(j) or {}).get("status") == "excluded")]
            labels_ = el.rules(env)["categories"] if still else {}
            note = (f"Allowed for {q.get('category_label') or q['category']}; {q['employer']} stays excluded by "
                    + ", ".join("when screened" if c == "held" else (labels_.get(c) or {}).get("label", c)
                                or "your decision" for c in still) + "."
                    if still else
                    f"Allowed: {q['employer']} is cleared by your decision; going on: {titles(waiting)}."
                    if answer == "allow" else
                    f"Excluded: {q['employer']} is on your Excluded employers list now; "
                    + (f"not sent and excluded: {titles(waiting)}." if waiting else "its jobs were excluded already."))
            for job_id in q.get("jobs", []):
                status = (jobs.get(job_id) or {}).get("status")
                if answer == "exclude" and not is_over(status):
                    call("track.py", "end", job_id, "employer-excluded", q.get("category", "")[:60],
                         shorten(f"employer excluded: your decision ({source}, {q.get('category_label', '')}), "
                                 f"{today}", CAPS["note"]))
                elif answer == "allow" and not still:
                    if status == "excluded":
                        call("track.py", "set", job_id, "pending",
                             shorten(f"employer cleared: your decision ({source}, {q.get('category_label', '')}), "
                                     f"{today}", CAPS["note"]))
                    go_on.append(job_id)
        elif q["kind"] == "task":
            # The person's Done (0.88.0): recorded at once; Claude's side is printed under "finish" (the mail's
            # labels), and a wait on it ends below (end_waits), its to-do out.
            if answer != DONE:
                print(f"{qid}: skipped (a task's answer is done)")
                continue
            if q.get("task") == "draft":  # 0.94.0: the coordinator's, never the person's Done
                print(f"{qid}: skipped (a draft task is the coordinator's: questions.py close)")
                continue
            if q.get("task") == "send":
                send.append(f"{qid} | {q['text']} | mail {q.get('mail', '?')} | draft {q.get('draft', '?')} | sha "
                            f"{q.get('sha', '?')}" + (f" | {', '.join(q['jobs'])}" if q.get("jobs") else ""))
                q["yes"] = dict(entry)  # kept until Mail marks it sent: list task kind=send --approved
                note = f"Done on {today}: your yes. Claude sends the draft as it stands."
            elif q.get("mail"):
                finish.append(f"{qid} | {q['text']} | mail {q['mail']}: {DONE_LABEL} on, {WAITING_LABEL} off"
                              + (f" | {', '.join(q['jobs'])}" if q.get("jobs") else ""))
            if q.get("task") != "send":
                note = f"Done on {today}." + (" Claude labels its mail done." if q.get("mail") else "")
        elif q["kind"] == "general" or (q.get("keep") and q.get("options")):
            # Not a form field: Claude acts on it (example: drafts the withdrawal mail after "Withdraw").
            if q.get("options") and answer not in [o["value"] for o in q["options"]]:
                print(f"{qid}: skipped (not one of the options)")
                continue
            label = next((o["label"] for o in q.get("options", []) if o["value"] == answer), answer)
            q["answer"] = dict(entry, answer=label)
            act_on.append(f"{qid} | {q['text']} | {label}" + (f" | {', '.join(q['jobs'])}" if q.get("jobs") else ""))
            note = f"Your answer: \"{label[:80]}\". Claude acts on it and notes here what it did."
        elif q["kind"] == "fact" and profile_key(q):
            # The person's own facts live only in their profile (profilelib.py), never written over another value.
            key = profile_key(q)
            private = key.startswith("private.")
            value = (dict({k: v for k, v in entry.items() if k != "typed"}, words=typed or answer, question=q["text"])
                     if private else answer)
            ok, why = to_profile(key, value, private)
            if not ok:
                if why == "different":
                    ask_person.append(f"{qid} ({key}): the profile holds another value; show the person both "
                                      f"(profilelib.py get {key}) and record their choice with answer ... replace=yes")
                    q.update(note="Your profile already holds another answer: Claude asks you which one is right.",
                             noted_at=now)
                else:
                    no_profile.append(f"{qid} ({key}): {why}")
                continue
            go_on += q.get("jobs", [])
            note = ("Kept in your profile, private; used only in a form field that asks for it." if private
                    else f"Saved in your profile ({key}); forms take it from there. Waiting on it: "
                         f"{titles(q.get('jobs', []))}.")
        elif q["kind"] == "fact" and at_2:
            # Schema 2: answers.<key> as {value or long, as_of, source}; the replaced entry goes to
            # career-history.jsonl, the person's own typing to career-log.jsonl, neither into the record.
            old = careerlib.put_answer(master, q["key"], answer, source)
            stamp = datetime.datetime.now().replace(microsecond=0).isoformat()
            if old is not None:
                later["career-history.jsonl"].append({"at": stamp, "key": f"answers.{q['key']}", "old": old})
            if "typed" in entry:
                later[CAREER_LOG].append({"at": stamp, "key": q["key"], "typed": entry["typed"]})
            changed["master"] = True
            go_on += q.get("jobs", [])
            note = (f"Saved in your records: \"{answer[:80]}\". Forms take it from there; waiting on it: "
                    f"{titles(q.get('jobs', []))}.")
        elif q["kind"] == "fact":
            store = master.setdefault("form_answers", {})
            old = store.get(q["key"])
            if old:
                entry["history"] = (old.get("history", []) if isinstance(old, dict) else []) + \
                    [{k: v for k, v in (old if isinstance(old, dict) else {"answer": old}).items() if k != "history"}]
            store[q["key"]] = dict(entry, question=q["text"])
            changed["master"] = True
            go_on += q.get("jobs", [])
            note = (f"Saved in your records: \"{answer[:80]}\". Forms take it from there; waiting on it: "
                    f"{titles(q.get('jobs', []))}.")
        elif q.get("options"):
            if answer not in [o["value"] for o in q["options"]]:
                print(f"{qid}: skipped (not one of the options)")
                continue
            label = next(o["label"] for o in q["options"] if o["value"] == answer)
            note = ("Not applying: the job is marked declined." if answer == "decline"
                    else "Not applying: the job is marked skipped." if answer == "skip"
                    else f"{label}: the application goes on; Claude prepares and sends it, and notes here how far it got.")
            # A Yes/No field's choice is the form's answer too, kept with each job's prepared answers; an
            # apply-or-decline (or apply-or-skip, 0.88.0) question is a decision about the job, not a form field.
            if not any(o["value"] in ("decline", "skip") for o in q["options"]):
                for row in [jobs[j] for j in q.get("jobs", []) if j in jobs]:
                    job = TST.full(row)  # a split row: the detail with the prep is merged in
                    given = job.setdefault("prep", {}).setdefault("answers", [])
                    given[:] = [a for a in given if a.get("question") != q["text"]] \
                        + [answered(given, dict(entry, answer=label, question=q["text"]))]
                    TST.put(row, job)  # the base checked before a split row's detail file is written
                    changed["tracker"] = True
            if q.get("same_as"):  # 0.102.0: the person's word on the pair, before the job ends or goes on
                for job_id in q.get("jobs", []):
                    call("offers.py", "answer", job_id, {"skip": "same", "again": "again"}.get(answer, "another"), q["same_as"])
            for job_id in q.get("jobs", []):
                if answer == "decline" and not is_over((jobs.get(job_id) or {}).get("status")):
                    call("track.py", "end", job_id, "person-declined", "",
                         shorten(f"your answer ({source}): {q['text']} - no, {today}", CAPS["note"]))
                elif answer == "skip" and not is_over((jobs.get(job_id) or {}).get("status")):
                    call("track.py", "end", job_id, *(("repost", q["same_as"]) if q.get("same_as") else ("other", "")),
                         shorten(f"your answer ({source}): {'the same job' if q.get('same_as') else 'skip it'}, {today}",
                                 CAPS["note"]))
                elif answer not in ("decline", "skip"):
                    go_on.append(job_id)
        else:
            # The answer goes into each job of the question (one job= per posting), as an options answer does.
            held = [j for j in q.get("jobs", []) if j in jobs]
            if not held:
                print(f"{qid}: skipped (job not in the tracker)")
                continue
            for job_id in held:
                row = jobs[job_id]
                job = TST.full(row)  # a split row: the detail with the prep is merged in
                answers = job.setdefault("prep", {}).setdefault("answers", [])
                answers[:] = [a for a in answers if a.get("question") != q["text"]] \
                    + [answered(answers, dict(entry, question=q["text"]))]
                TST.put(row, job)  # the base checked before a split row's detail file is written
            changed["tracker"] = True
            go_on += held
            note = "Saved with the application's answers; Claude puts it into the form."
        # The answer stays on the question (a general one's already holds its label), so asking it again keeps it.
        # A fact the profile keeps is never copied here: its note stands for it.
        if not (q["kind"] == "general" or (q.get("keep") and q.get("options")) or q.get("personal")
                or (q["kind"] == "fact" and profile_key(q))):
            q["answer"] = {k: v for k, v in entry.items() if k != "typed"}
        # 0.88.0: the wait this question put on a job ends with its answer, same save; an allow that another category
        # still overrides frees nothing (the employer stays excluded): the wait and its to-do stay.
        freed = [] if keep_wait else end_waits(qid)
        if not (q["kind"] == "decision" and answer == "exclude"):
            go_on += freed
        q.update(status="answered", answered=today, note=note, noted_at=now)
        delete.append(qid)
        recorded.append(qid)
        print(f"{qid}: recorded - {note}")
    handled = len(recorded)
    if handled or discuss:
        # Every open question waiting on a talk, not only this run's.
        talks = sum(1 for x in qs.values() if x["status"] == "open" and x.get("discuss"))
        # at: the Send button's mark (a Discuss read moves it too); recorded_at: only a round that recorded answers.
        before = data.get("handled") or {}
        data["handled"] = {"at": now, "recorded_at": now if handled else before.get("recorded_at", ""),
                           "summary": f"{handled} recorded" + (f", {talks} to discuss" if talks else "")}
    flush()
    # Only jobs still to send: one this round excluded (an "exclude" answer) does not go on.
    go_on = sorted({j for j in go_on if not is_over((jobs.get(j) or {}).get("status"))})
    lists = (("go on with:", " ".join(go_on)),
             ("delete these answers on the page (their questions stay as done; then run build):", " ".join(delete)),
             ("discuss with the person:", "; ".join(discuss)),
             ("act on (do what the answer says, then questions.py note):", "; ".join(act_on)),
             (f"finish (the person did these: label each mail {DONE_LABEL}, take {WAITING_LABEL} off; label_message "
              "and unlabel_message):", "; ".join(finish)),
             ("send (the person's yes: message the Mail session; it sends only what list task kind=send --approved "
              "lists, by its draft id, when questions.py sha gives the same hash, then close <id> sent; another hash: "
              "not sent, a new send task):", "; ".join(send)),
             ("ask the person (not recorded; the answer stays on the page):", "; ".join(ask_person)),
             ("no profile (not recorded; ask the person where it goes, then profilelib.py create <folder>):",
              "; ".join(no_profile)))
    # record prints only the lists that hold something (a run with no answer: one line); answer prints each one.
    quiet = args[0] == "record"
    if quiet and not read_first and not any(text for _, text in lists):
        print("no answers")
    else:
        for head, text in lists:
            if text or not quiet:
                print(head, text or "none")
        if read_first or not quiet:
            print("read first (record each plain answer with answer, spelling and grammar fixed; reply to a question):")
            print("\n".join(read_first) or "none")
        print("next, in this turn: pages.py render <out dir> and publish it; until then the page shows these "
              "questions as open")
        print(PAGES_BEHIND)
