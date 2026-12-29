"""Questions for the person: what the applications need and the records do not answer. Each is asked once on the
Questions page, and its answer goes where it belongs: the career record, the profile, the job, the employer.

questions.py add fact "<question>" key=<answer key> [job=<id> ...] [personal=yes] [detail=] [placeholder=] [--replace]
    a fact forms ask for. personal=yes: health, family, identity; kept only in the profile. A key that is answered is
    refused: --replace asks it again.
questions.py add job "<question>" job=<id> [job=<id> ...] [options="yes:Yes|no:No"] [detail=]
    one form's own question. The option "skip" skips the job, "decline" declines it, "apply" lets it go on.
questions.py add decision "<question>" employer=<name> category=<category>[,<category>] [job=<id> ...]
    [detail=] [source=]   allow or exclude an employer
questions.py add general "<question>" [job=<id> ...] [options="a:A|b:B"] [detail=]
    anything else: Claude acts on the answer
questions.py add task "<what>" link=<url> kind=sign-in|sign-up|ai-interview|test|message|other [job=<id>]
    [mail=<id>]   something only the person does, with its link and a Done button
questions.py list
questions.py record <folder>                      the page's answers, saved as <folder>/answers/<id>.json
questions.py answer <id> "<answer>"|--file <file> [--typed "<their own words>"] [--replace]
    an answer given in the chat, or typed on the page and read by Claude (--typed keeps their words)
questions.py note <id> "<text>"                   what became of an answer, shown on the page

A button on the page is recorded at once. Typed text is printed under "read first": Claude reads it, then records it
with answer. --env <job-search.env> names another settings file.
"""

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import career
import employers
import jobs as events
import jsenv
import model
import offers
import page_texts
import profilelib
import store

KINDS = ("fact", "job", "decision", "general", "task")
TASKS = ("sign-in", "sign-up", "ai-interview", "test", "message", "other")
SIGN_INS = ("sign-in", "sign-up")
KEYS = ("key", "job", "personal", "detail", "placeholder", "source", "employer", "category", "options", "keep",
        "same_as", "link", "kind", "mail")  # fmt: skip
YES = ("yes", "true", "1")
SHOWN_DAYS = 7  # a question that is done stays on the page this long, with its note


def now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def all_of(rec):
    return rec["questions"].setdefault("questions", {})


def label(rec, job_id):
    job = rec.job(job_id)
    return f"{job['employer']} · {job['title']}"[:80] if job else job_id


def titles(rec, ids):
    return ", ".join(label(rec, i) for i in ids) or "no job waits"


def settled(rec, job_id):
    """Whether a job was sent or is over, before or after its sending."""
    job = rec.job(job_id)
    return bool(job) and (model.is_sent(job) or bool(model.over(rec.all, job_id)[0]))


def close(question, status, note):
    question.update({"status": status, status: model.today(), "note": note, "noted_at": now()})


# --- asking ---


def options_of(text):
    """The buttons of "a:A|b:B" (or "a:A,b:B" with no "|"): [{value, label}]."""
    parts = [o.strip().partition(":") for o in text.split("|" if "|" in text else ",") if o.strip()]
    return [{"value": value, "label": said or value} for value, _, said in parts]


def _id(questions, kind, text, jobs, more):
    """The question's id, from its words; two questions of one id: the second gets a few hex digits more."""
    if kind == "fact":
        field, words, base, size = "key", more["key"], f"fact-{more['key']}", 60
    elif kind == "decision":
        field, words, base, size = "employer", more["employer"], f"ask-{more['employer']}", 60
    else:
        prefix = {"job": f"job-{(*jobs, '')[0]}", "general": "q", "task": "t"}[kind]
        field, words, base, size = "text", text, f"{prefix}-{text}", 42
    short = re.sub(r"[^a-z0-9]+", "-", base.lower())[:size].strip("-")
    longer = f"{short}-{hashlib.sha256(words.encode()).hexdigest()[:6]}"
    taken = short in questions and questions[short].get(field) != words
    return longer if longer in questions or taken else short


def _fault(rec, kind, text, jobs, more):
    """Why a question cannot be asked like this; "" when it can."""
    if kind == "fact" and not more.get("key"):
        return "a fact needs key=<answer key>"
    if kind == "job" and not jobs:
        return "a job question needs job=<id>"
    if kind == "decision":
        known = employers.of(rec).rules["categories"]
        if not more.get("employer") or not all(c in known for c in _split(more.get("category", ""))):
            return f"a decision needs employer=<name> and category= of {', '.join(known)}"
    if kind == "task":
        if not re.match(r"https?://\S+$", more.get("link", "")) or more.get("kind") not in TASKS:
            return f"a task needs link=<its page> and kind= one of {', '.join(TASKS)}"
        return ""
    links = {u.rstrip("/.,;:") for u in re.findall(r"https?://[^\s\"'<>)]+", f"{text} {more.get('detail', '')}")}
    if len(links) > 1 and len(jobs) == 1 and not more.get("same_as"):
        return f"{len(links)} links and one job: name every job, job=<id> each, or leave the other links out"
    return ""


def _split(categories):
    return [c.strip() for c in categories.split(",")]


def add(rec, kind, text, jobs=(), replace=False, /, **more):
    """Ask one question: (its id, the lines to print). The same question again only adds its jobs."""
    questions, text = all_of(rec), events.capped("question", text, False)[0]
    more = {k: v for k, v in more.items() if v}
    fault = _fault(rec, kind, text, jobs, more)
    if fault:
        sys.exit(fault)
    qid = _id(questions, kind, text, jobs, more)
    before = questions.get(qid) or {}
    if kind == "fact" and not replace and (before.get("status") == "answered" or more["key"] in given(rec.env)):
        sys.exit(f"{more['key']} is answered already: --replace asks it again, a new fact takes a key of its own")
    if before.get("status") == "open":
        question, new = before, [j for j in jobs if j not in before["jobs"]]
        question["jobs"] += new
    else:
        question, new = _new_question(rec, kind, text, jobs, more), list(jobs)
        if before.get("status") == "answered" and before.get("answer"):  # asked again: the old answer stays readable
            last = {"answer": before["answer"]["answer"], "date": before["answered"]}
            question["earlier"] = [*before.get("earlier", []), last]
        elif before.get("earlier"):
            question["earlier"] = before["earlier"]
        questions[qid] = question
    # about a job already sent or ended (withdraw it?): it waits for its answer, whatever becomes of the job
    if more.get("keep") in YES or any(settled(rec, j) for j in question["jobs"]):
        question["keep"] = True
    said = [f"{qid} -> {', '.join(question['jobs']) or 'no job'}"]
    if kind == "task":
        for job_id in new:
            said += events.moved(rec, job_id, "step")
    return qid, said


def _new_question(rec, kind, text, jobs, more):
    question = {"kind": kind, "text": text, "status": "open", "asked": model.today(), "jobs": list(jobs)}
    kept = ("key", "detail", "placeholder", "source", "employer", "same_as", "link", "mail")
    question.update({k: more[k] for k in kept if k in more})
    if kind == "task":
        question["task"] = more["kind"]
    if kind == "decision":
        categories = _split(more["category"])
        rule = employers.of(rec).rules["categories"][categories[0]]
        question.update(category=categories[0], categories=categories, manual=True,
                        category_label=rule.get("label", categories[0]))  # fmt: skip
    if more.get("options"):
        question["options"] = options_of(more["options"])
    job = rec.job(jobs[0]) if kind == "job" else None
    if job:
        question.update(employer=job["employer"], role=job["title"])
    if more.get("personal") in YES:
        question["personal"] = True
    return question


def employer_asks(rec):
    """{employer: {findings, jobs}}: the ones the person's rules leave to them. An employer is asked about only once it
    answered an application that still runs; until then its jobs go on."""
    out = {}
    for name, ids in employers.of(rec).running().items():
        ids = [i for i in ids if i in rec.jobs and model.answered(model.holder(rec.jobs, i))]
        found = employers.of(rec).asks(name) if ids else []
        if found:
            out[name] = {"findings": found, "jobs": ids}
    return out


def refresh(rec):
    """Bring the questions up to date with the records: ask about employers, end what nobody needs any more."""
    asks = employer_asks(rec)
    for name, ask in asks.items():
        _ask_about(rec, name, **ask)
    for question in all_of(rec).values():
        if question["status"] != "open":
            continue
        if question["kind"] == "decision" and not question.get("manual") and question["employer"] not in asks:
            close(question, "dropped", "Dropped: no application waits on this decision now.")
        elif question["kind"] == "job" or question.get("task") in SIGN_INS:
            _end_with_its_jobs(rec, question)


def _ask_about(rec, name, findings, jobs):
    """The question whether to go on with an employer, with what is found of it today."""
    questions = all_of(rec)
    qid = _id(questions, "decision", "", [], {"employer": name})
    question = questions.get(qid) or {}
    if question.get("status") != "open":
        earlier = {"earlier": question["earlier"]} if question.get("earlier") else {}
        question = {"kind": "decision", "status": "open", "asked": model.today(), "jobs": [], **earlier}
        questions[qid] = question
    first, facts = findings[0], [f"{f['label']} ({f['level']}): {f['fact']}" for f in findings]
    question.update(
        text=f"Allow {name}, or exclude?",
        employer=name,
        category=first["category"],
        categories=[f["category"] for f in findings],
        category_label=first["label"],
        detail=" Also: ".join(facts),
        source=first["source"],
        jobs=sorted({*question["jobs"], *jobs}),
    )


def _end_with_its_jobs(rec, question):
    """A question about jobs that were all sent or are over has nothing left to answer."""
    ids = question["jobs"]
    if question.get("keep") or not ids or not all(settled(rec, j) for j in ids):
        return
    sent = [rec.job(j)["applied"] for j in ids if model.is_sent(rec.job(j))]
    if sent:
        close(question, "closed", f"Closed: the application was sent on {max(sent)}; nothing to answer now.")
        return
    ends = "; ".join(f"{label(rec, j)} was {model.over(rec.all, j)[0]}" for j in ids)
    if question.get("discuss"):  # they wanted to talk about it: only they drop it
        question.update(note=f"{ends}: still needed?", noted_at=now())
    else:
        close(question, "dropped", f"Dropped: {ends}; nothing to answer now.")


# --- the page ---


def page(rec):
    """What the Questions page shows: {"questions": [...], "status": {...}}. Sign-ins whose posting ends come first."""
    clock, rows, n_open = datetime.datetime.now().astimezone(), [], 0
    for qid, question in all_of(rec).items():
        if question["status"] == "open":
            n_open += 1
        elif not _is_recent(question, clock):
            continue
        end = _first_end(rec, question)
        order = (not end, end[0] if end else clock, question.get("category_label", ""), question["asked"], qid)
        rows.append((order, {"id": qid, **_shown(rec, question, end, clock)}))
    handled = rec["questions"].get("handled") or {}
    status = {"at": handled.get("at", ""), "summary": _summary(handled.get("summary", "")), "open": n_open,
              "dashboard": rec.env.get("DASHBOARD_URL") or ""}  # fmt: skip
    return {"questions": [row for _, row in sorted(rows, key=lambda row: row[0])], "status": status}


def _summary(text):
    """What was last handled, for the page to say. The records keep it in words: "2 recorded, 1 to discuss"."""
    said = re.fullmatch(r"(\d+) recorded(?:, (\d+) to discuss)?", text)
    if not said:
        return [text] if text else []
    out = [page_texts.message("handled.recorded", n=int(said[1]))]
    return out + ([page_texts.message("handled.discuss", n=int(said[2]))] if said[2] else [])


def _first_end(rec, question):
    """When the first posting of an open sign-in question ends (model.ends_at); None when none says."""
    if question["status"] != "open" or question.get("task") not in SIGN_INS:
        return None
    ends = [model.ends_at(rec.jobs[j]) for j in question["jobs"] if j in rec.jobs]
    return min((end for end in ends if end), default=None)


def _is_recent(question, clock):
    """Whether a question was done in the last days."""
    try:
        noted = datetime.datetime.fromisoformat(question["noted_at"])
    except (KeyError, ValueError):
        return False
    return clock - noted < datetime.timedelta(SHOWN_DAYS)


def _shown(rec, question, end, clock):
    last = (question.get("earlier") or [{}])[-1]
    ends = end and (end[0].isoformat(timespec="minutes") if end[1] else end[0].date().isoformat())
    keys = ("kind", "detail", "source", "employer", "role", "placeholder", "note", "noted_at", "options", "task",
            "link", "personal")  # fmt: skip
    row = {
        **{k: question.get(k) for k in keys},
        "text": question["text"],
        "ends": ends,
        "earlier": {k: last[k] for k in ("answer", "date") if last.get(k)},
        "jobs": [label(rec, j) for j in question["jobs"]][:8],
        "category": question.get("category_label"),
        "urgent": bool(end and clock <= end[0] < clock + datetime.timedelta(days=1)),
        "done": question["status"] != "open",
    }
    return {k: v for k, v in row.items() if v}


# --- answers ---


def given(env):
    """The career record's form answers: {key: ...}."""
    return career.answers_given(career.record(env))


class Round:
    """The answers of one command: what they changed, and what Claude does next."""

    HEADS = {  # what is left for Claude: a list, and the line over it
        "discuss": "discuss with the person",
        "act on": "act on, then say what you did (questions.py note)",
        "finish": "finish",
        "ask the person": "ask the person (not recorded)",
        "read first": "read first: record a plain answer with answer, reply to a question",
    }

    def __init__(self, rec, source, typed="", replace=False):
        self.rec, self.source, self.typed, self.replace = rec, source, typed, replace
        self.go, self.done, self.lines = [], [], []  # job ids that go on; answers taken off the page; what to print
        self.left = {head: [] for head in self.HEADS}

    def take(self, qid, answer):
        question, answer = all_of(self.rec).get(qid), str(answer).strip()
        if not question or question["status"] != "open":
            self.lines.append(f"{qid}: skipped (no such open question)")
            if question and answer:
                self.done.append(qid)
        elif not answer:
            self.lines.append(f"{qid}: skipped (an empty answer)")
        elif answer == "discuss":
            self.discuss(qid, question)
        elif self.source == "Questions page" and self.is_typed(question):
            private = "[private] " if question.get("personal") else ""
            self.left["read first"].append(f"{private}{qid} | {question['text']} | {answer}")
        elif question.get("options") and answer not in self.values(question):
            self.lines.append(f"{qid}: skipped (it takes {', '.join(self.values(question))})")
        else:
            self.record(qid, question, answer)

    def discuss(self, qid, question):
        question.setdefault("discuss", model.today())
        question.update(note="You chose Discuss: Claude brings it up with you.", noted_at=now())
        self.left["discuss"].append(f"{qid}: {question['text']}")
        if question["kind"] == "decision":  # its jobs go on meanwhile
            self.go += events.answered(self.rec, qid)

    def record(self, qid, question, answer):
        """An answer goes where it belongs; the part for its kind returns the note for the page, "" when it was not
        taken."""
        parts = {"fact": self._fact, "job": self._job, "decision": self._decision, "general": self._general,
                 "task": self._task}  # fmt: skip
        about_a_settled_job = question.get("keep") and question.get("options")
        note = parts["general" if about_a_settled_job else question["kind"]](qid, question, answer)
        if not note:
            return
        if not question.get("personal") and not (question["kind"] == "fact" and self.profile_key(question)):
            question["answer"] = self.entry(self.said(question, answer))
        close(question, "answered", note)
        self.done.append(qid)
        self.lines.append(f"{qid}: recorded - {note}")
        if question["kind"] == "decision" and answer == "allow" and self.is_excluded(question):
            return  # another category of the employer overrides it: its jobs keep waiting
        freed = events.answered(self.rec, qid)
        if not (question["kind"] == "decision" and answer == "exclude"):
            self.go += freed

    @staticmethod
    def is_typed(question):
        """Whether the page has a text box for it, no buttons."""
        return question["kind"] not in ("decision", "task") and not question.get("options")

    @staticmethod
    def values(question):
        return [option["value"] for option in question.get("options") or []]

    @staticmethod
    def said(question, answer):
        """The answer as its button says it."""
        return next((o["label"] for o in question.get("options") or [] if o["value"] == answer), answer)

    def entry(self, answer, **more):
        """An answer as the records keep it, with the person's own words when Claude read it out of them."""
        entry = {"answer": answer, "date": model.today(), "source": self.source, **more}
        if self.typed and self.typed != answer:
            entry["typed"] = self.typed
        return entry

    def is_excluded(self, question):
        return employers.of(self.rec).excluded(question["employer"])

    def _to_send(self, question):
        """The question's jobs that are not over and not sent."""
        return [j for j in question["jobs"] if model.is_open(self.rec.jobs.get(j) or {})]

    def _decision(self, qid, question, answer):
        if answer not in employers.DECISIONS:
            self.lines.append(f"{qid}: skipped (a decision is allow or exclude)")
            return ""
        name, why = question["employer"], question["category_label"]
        for category in question["categories"]:
            employers.of(self.rec).decide(name, answer, category)
        if answer == "exclude":
            out, note = self._to_send(question), f"employer excluded: your decision ({why})"[:120]
            for job_id in out:
                events.end(self.rec, job_id, "employer-excluded", question["category"][:60], note)
            return f"Excluded: {name} is on your list of excluded employers; not sent: {titles(self.rec, out)}."
        if self.is_excluded(question):
            return f"Allowed for {why}; {name} stays excluded for another reason."
        for job_id in question["jobs"]:
            if (self.rec.ended.get(job_id) or {}).get("status") == "excluded":
                events.change(self.rec, job_id, "pending", f"employer allowed: your decision ({why})"[:120])
        self.go += question["jobs"]
        return f"Allowed: {name} is cleared by your decision; going on: {titles(self.rec, self._to_send(question))}."

    def _task(self, qid, question, answer):
        if answer != "done":
            self.lines.append(f"{qid}: skipped (a task's answer is done)")
            return ""
        if question.get("mail"):
            self.left["finish"].append(f"{qid} | {question['text']} | its mail {question['mail']}: label it done")
        return f"Done on {model.today()}."

    def _general(self, qid, question, answer):
        said = self.said(question, answer)
        self.left["act on"].append(f"{qid} | {question['text']} | {said} | {', '.join(question['jobs'])}")
        return f'Your answer: "{said[:80]}". Claude acts on it and notes here what it did.'

    @staticmethod
    def profile_key(question):
        """Where a fact lives in the person's profile; "" for one of the career record."""
        key = question["key"]
        if key.startswith(("person.", "private.")):
            return key
        return f"private.{key}" if question.get("personal") else ""

    def _fact(self, qid, question, answer):
        if self.profile_key(question):
            return self._profile_fact(qid, question, answer)
        with career.edit(self.rec.env) as data:
            answers = data.setdefault("form_answers", {})
            entry, old = self.entry(answer, question=question["text"]), answers.get(question["key"])
            if old:
                old = old if isinstance(old, dict) else {"answer": old}
                entry["history"] = [*(old.get("history") or []), {k: v for k, v in old.items() if k != "history"}]
            answers[question["key"]] = entry
        self.go += question["jobs"]
        waits = titles(self.rec, question["jobs"])
        return f'Saved in your records: "{answer[:80]}". Forms take it from there; waiting on it: {waits}.'

    def _profile_fact(self, qid, question, answer):
        key, env, value = self.profile_key(question), self.rec.env, answer
        if key.startswith("private."):
            value = {"answer": answer, "date": model.today(), "source": self.source,
                     "words": self.typed or answer, "question": question["text"]}  # fmt: skip
        try:
            held = profilelib.get(key, env)
            known = isinstance(held, dict) and isinstance(value, dict) and held.get("answer") == answer
            if not known:
                profilelib.set_value(key, value, held if self.replace else profilelib.ABSENT, env)
        except profilelib.ProfileError as fault:
            why = str(fault)
            if fault.code == 3:
                note = "Your profile holds another answer: Claude asks which one is right."
                question.update(note=note, noted_at=now())
                why = f"the profile holds another value: show both, then answer {qid} ... --replace"
            self.left["ask the person"].append(f"{qid} ({key}): {why}")
            return ""
        self.go += question["jobs"]
        return "Kept in your profile, private." if key.startswith("private.") else f"Saved in your profile ({key})."

    def _job(self, qid, question, answer):
        if not {"skip", "decline"} & set(self.values(question)):
            return self._form_field(question, answer)
        ids, same_as = question["jobs"], question.get("same_as")
        if same_as:
            word = {"skip": "same", "again": "again"}.get(answer, "another")
            for job_id in ids:
                offers.answered(self.rec, job_id, word, same_as)
        if answer not in ("skip", "decline"):
            self.go += ids
            return f"{self.said(question, answer)}: the application goes on; Claude notes here how far it got."
        reason, detail = "person-declined" if answer == "decline" else "other", ""
        if answer == "skip" and same_as:
            reason, detail = "repost", same_as
        for job_id in self._to_send(question):
            events.end(self.rec, job_id, reason, detail, f"your answer ({self.source}): {answer}")
        return f"Not applying: {titles(self.rec, ids)}."

    def _form_field(self, question, answer):
        entry = self.entry(self.said(question, answer), question=question["text"])
        held = [j for j in question["jobs"] if self.rec.job(j)]
        for job_id in held:
            prep = self.rec.job(job_id).setdefault("prep", {})
            others = [a for a in prep.get("answers") or [] if a.get("question") != question["text"]]
            prep["answers"] = [*others, dict(entry)]
        self.go += held
        return "Saved with the application's answers; Claude puts it into the form."

    def finish(self):
        """The lines Claude acts on, and the mark the page's Send button counts from."""
        recorded = sum(1 for line in self.lines if ": recorded - " in line)
        if recorded or self.left["discuss"]:
            to_discuss = sum(1 for q in all_of(self.rec).values() if q["status"] == "open" and q.get("discuss"))
            before = self.rec["questions"].get("handled") or {}
            self.rec["questions"]["handled"] = {
                "at": now(),
                "recorded_at": now() if recorded else before.get("recorded_at", ""),
                "summary": f"{recorded} recorded" + (f", {to_discuss} to discuss" if to_discuss else ""),
            }
        go = sorted({j for j in self.go if j in self.rec.jobs and not model.is_sent(self.rec.jobs[j])})
        out = list(self.lines)
        if go:
            out.append(f"go on with: {' '.join(go)}")
        if self.done:
            out.append(f"delete these answers on the page: {' '.join(self.done)}")
        for key, head in self.HEADS.items():
            if self.left[key]:
                out += [f"{head}:", *(f"  {line}" for line in self.left[key])]
        return out or ["no answers"]


def saved_answers(folder):
    """[(id, answer)] of the page's answers in a folder; a file that is no answer is named and left out."""
    if not os.path.isdir(folder):
        sys.exit(f"no folder {folder}: the page's answers are saved as <folder>/answers/<id>.json")
    out = []
    for file in sorted(pathlib.Path(folder, "answers").glob("*.json")):
        try:
            out.append((file.stem, json.loads(file.read_text(encoding="utf-8-sig"))["answer"]))
        except (OSError, ValueError, TypeError, KeyError):
            print(f"{file.name}: no answer file, left out")
    return out


# --- the commands ---


def listed(rec):
    for qid, question in all_of(rec).items():
        if question["status"] == "open":
            print(f"{qid:44} {question['kind']:8} {question['text']}  [{', '.join(question['jobs'])}]")


def ask(rec, a):
    pairs = [word.partition("=")[::2] for word in a.more]
    if any(key not in KEYS for key, _ in pairs):
        a.refuse(f"add takes {', '.join(k + '=' for k in KEYS)}")
    ids = [value for key, value in pairs if key == "job"]
    more = {key: value for key, value in pairs if key != "job"}
    return add(rec, a.kind, a.text, ids, a.replace, **more)[1]


def record(rec, a):
    answers = Round(rec, "Questions page")
    for qid, answer in saved_answers(a.folder):
        answers.take(qid, answer)
    return answers.finish()


def answer(rec, a):
    text = pathlib.Path(a.file).read_text(encoding="utf-8-sig") if a.file else a.text
    if text is None:
        a.refuse("answer takes the text, or --file")
    answers = Round(rec, "Questions page, read by Claude" if a.typed else "chat", a.typed, a.replace)
    answers.take(a.question, text)
    return answers.finish()


def note(rec, a):
    if a.question not in all_of(rec):
        sys.exit(f"no question {a.question}")
    all_of(rec)[a.question].update(note=a.text, noted_at=now())
    return [f"{a.question}: noted"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    parser.set_defaults(refuse=parser.error)
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    commands.add_parser("list")
    p = commands.add_parser("add")
    p.add_argument("kind", choices=KINDS)
    p.add_argument("text")
    p.add_argument("more", nargs="*", metavar="key=value")
    p.add_argument("--replace", action="store_true")
    p = commands.add_parser("answer")
    p.add_argument("question")
    p.add_argument("text", nargs="?")
    p.add_argument("--file")
    p.add_argument("--typed", default="")
    p.add_argument("--replace", action="store_true")
    p = commands.add_parser("note")
    p.add_argument("question")
    p.add_argument("text")
    commands.add_parser("record").add_argument("folder")
    for p in commands.choices.values():  # --env reads the same before and after the command
        p.add_argument("--env", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command == "list":
        return listed(store.read(env))
    with store.edit(env) as rec:
        said = {"add": ask, "record": record, "answer": answer, "note": note}[a.command](rec, a)
    print("\n".join(said))
    if said != ["no answers"]:
        print("the pages show the records as they were: dashboard.py render <folder>")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
