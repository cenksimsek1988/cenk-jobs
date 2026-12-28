"""Questions for the person: what the applications need and the records do not answer. Each is asked once on the
Questions page, and its answer goes where it belongs: the career record, the profile, the job, or the employer's decision.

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
questions.py answer <id> "<answer>"|--file <file> [typed="<their own words>"] [replace=yes]
    an answer given in the chat, or typed on the page and read by Claude (typed= keeps their words)
questions.py note <id> "<text>"                   what became of an answer, shown on the page

A button on the page is recorded at once. Typed text is printed under "read first": Claude reads it, then records it
with answer. --env <job-search.env> names another settings file.
"""

import datetime
import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import employerlib  # noqa: E402
import jobs as events  # noqa: E402
import jsenv  # noqa: E402
import model  # noqa: E402
import offers  # noqa: E402
import profilelib  # noqa: E402
import recordlib  # noqa: E402
import store  # noqa: E402

KINDS = ("fact", "job", "decision", "general", "task")
TASKS = ("sign-in", "sign-up", "ai-interview", "test", "message", "other")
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


def close(question, status, note):
    question.update({"status": status, status: model.today(), "note": note, "noted_at": now()})


# --- asking ---


def options_of(text):
    """The buttons of "a:A|b:B" (or "a:A,b:B" with no "|"): [{value, label}]."""
    parts = [o.strip().partition(":") for o in text.split("|" if "|" in text else ",") if o.strip()]
    return [{"value": value, "label": said or value} for value, _, said in parts]


def _id(questions, kind, text, more):
    """The question's id, from its words; two questions of one id: the second gets a few hex digits more."""
    base, own, size = {
        "fact": (f"fact-{more.get('key', '')}", more.get("key"), 60),
        "job": (f"job-{(more['jobs'] or [''])[0]}-{text}", text, 42),
        "decision": (f"ask-{more.get('employer', '')}", more.get("employer"), 60),
        "general": (f"q-{text}", text, 42),
        "task": (f"t-{text}", text, 42),
    }[kind]
    field = {"fact": "key", "decision": "employer"}.get(kind, "text")
    short = re.sub(r"[^a-z0-9]+", "-", base.lower())[:size].strip("-")
    longer = f"{short}-{hashlib.sha256(str(own).encode()).hexdigest()[:6]}"
    held = questions.get(short)
    return longer if longer in questions or held and held.get(field) != own else short


def _fault(kind, text, more):
    """Why a question cannot be asked like this; "" when it can."""
    links = {u.rstrip("/.,;:") for u in re.findall(r"https?://[^\s\"'<>)]+", f"{text} {more.get('detail', '')}")}
    if kind == "fact" and not more.get("key"):
        return "a fact needs key=<answer key>"
    if kind == "job" and not more["jobs"]:
        return "a job question needs job=<id>"
    if kind == "decision":
        named = [c.strip() for c in more.get("category", "").split(",")]
        known = employerlib.categories(more["env"])
        if not more.get("employer") or not all(c in known for c in named):
            return f"a decision needs employer=<name> and category= of {', '.join(known)}"
    if kind == "task" and (not re.match(r"https?://\S+$", more.get("link", "")) or more.get("kind") not in TASKS):
        return f"a task needs link=<its page> and kind= one of {', '.join(TASKS)}"
    if kind != "task" and not more.get("same_as") and len(more["jobs"]) == 1 and len(links) > 1:
        return f"{len(links)} links and one job: name every job, job=<id> each, or leave the other links out"
    return ""


def add(rec, kind, text, jobs=(), replace=False, **more):
    """Ask one question: (its id, the lines to print). The same question again only adds its jobs."""
    questions, text = all_of(rec), events.capped("question", text, False)[0]
    more = {k: v for k, v in more.items() if v}
    fault = _fault(kind, text, {**more, "jobs": jobs, "env": rec.env})
    if fault:
        sys.exit(fault)
    qid = _id(questions, kind, text, {**more, "jobs": jobs})
    before, new = questions.get(qid) or {}, []
    if kind == "fact" and not replace and (before.get("status") == "answered" or more["key"] in given(rec.env)):
        sys.exit(f"{more['key']} is answered already: --replace asks it again, a new fact takes a key of its own")
    if before.get("status") == "open":
        question = before
        new = [j for j in jobs if j not in question["jobs"]]
        question["jobs"] += new
    else:
        new = list(jobs)
        question = {"kind": kind, "text": text, "status": "open", "asked": model.today(), "jobs": new}
        keep = ("key", "detail", "placeholder", "source", "employer", "category", "same_as", "link", "mail")
        question.update({k: more[k] for k in keep if k in more})
        if kind == "task":
            question["task"] = more["kind"]
        if kind == "decision":
            names = [c.strip() for c in more["category"].split(",")]
            labels = employerlib.rules(rec.env)["categories"]
            question.update(category=names[0], categories=names, manual=True,
                            category_label=(labels.get(names[0]) or {}).get("label", names[0]))  # fmt: skip
        if more.get("options"):
            question["options"] = options_of(more["options"])
        if kind == "job" and rec.job(jobs[0]):
            question.update(employer=rec.job(jobs[0])["employer"], role=rec.job(jobs[0])["title"])
        if more.get("personal") in YES:
            question["personal"] = True
        earlier = list(before.get("earlier") or [])
        answer = before.get("answer")
        answer = answer.get("answer") if isinstance(answer, dict) else answer
        if before.get("status") == "answered" and answer:  # asked again: the old answer stays readable
            earlier.append({"answer": str(answer), "date": before.get("answered", "")})
        if earlier:
            question["earlier"] = earlier
        questions[qid] = question
    # about a job already sent or ended (withdraw it?): it waits for its answer, whatever becomes of the job
    if more.get("keep") in YES or any(model.is_sent(rec.job(j) or {}) or _over(rec, j) for j in question["jobs"]):
        question["keep"] = True
    said = [f"{qid} -> {', '.join(question['jobs']) or 'no job'}"]
    for job_id in new if kind == "task" else ():
        said += events.moved(rec, job_id, "step")
    return qid, said


def _over(rec, job_id):
    return bool(model.over(rec.all, job_id)[0])


def employer_asks(rec):
    """{employer: {findings, jobs}}: the ones the person's rules leave to them. An employer is asked about only once it
    answered an application that still runs; until then its jobs go on."""
    out, seen = {}, {}
    for job_id, job in rec.jobs.items():
        name = job["employer"]
        if not model.is_sent(job) or not model.answered(model.holder(rec.jobs, job_id)) or _over(rec, job_id):
            continue
        if name not in seen:
            found = employerlib.findings(rec.env, name)[1]
            seen[name] = (employerlib.middle_ask(rec.env, name)[0] if found else name, found)
        asked, found = seen[name]
        if found:
            ask = out.setdefault(asked, {"findings": [], "jobs": []})
            ask["findings"] += [f for f in found if f["cat"] not in {g["cat"] for g in ask["findings"]}]
            ask["jobs"].append(job_id)
    return out


def refresh(rec):
    """Bring the questions up to date with the records: ask about employers, end what nobody needs any more."""
    questions, asks = all_of(rec), employer_asks(rec)
    for name, ask in asks.items():
        qid = _id(questions, "decision", "", {"employer": name, "jobs": []})
        first, *rest = ask["findings"]
        question = questions.get(qid) or {}
        if question.get("status") != "open":
            earlier = question.get("earlier")
            question = {"kind": "decision", "status": "open", "asked": model.today(), "jobs": []}
            questions[qid] = {**question, "earlier": earlier} if earlier else question
        also = "".join(f" Also: {f['label']} ({f['level']}): {f['fact']}" for f in rest)
        questions[qid].update(
            text=f"Allow {name}, or exclude?",
            employer=name,
            category=first["cat"],
            categories=[f["cat"] for f in ask["findings"]],
            category_label=first["label"],
            detail=f"{first['label']} ({first['level']}): {first['fact']}{also}",
            source=first["src"],
            jobs=sorted({*questions[qid]["jobs"], *ask["jobs"]}),
        )
    for question in questions.values():
        if question["status"] != "open":
            continue
        ids = question.get("jobs") or []
        if question["kind"] == "decision" and not question.get("manual") and question.get("employer") not in asks:
            close(question, "dropped", "Dropped: no application waits on this decision now.")
        mine = question["kind"] == "job" or question.get("task") in ("sign-in", "sign-up")
        if not mine or question.get("keep") or not ids:
            continue
        sent = [str(rec.job(j).get("applied") or "") for j in ids if rec.job(j) and model.is_sent(rec.job(j))]
        if not all(rec.job(j) and (model.is_sent(rec.job(j)) or _over(rec, j)) for j in ids):
            continue
        if sent:
            close(question, "closed", f"Closed: the application was sent on {max(sent)}; nothing to answer now.")
        else:
            ends = "; ".join(f"{label(rec, j)} was {model.over(rec.all, j)[0]}" for j in ids)
            if question.get("discuss"):  # they wanted to talk about it: only they drop it
                question.update(note=f"{ends}: still needed?", noted_at=now())
            else:
                close(question, "dropped", f"Dropped: {ends}; nothing to answer now.")


# --- the page ---


def page(rec):
    """What the Questions page shows: {"questions": [...], "status": {...}}. Sign-ins whose posting ends come first."""
    clock, rows = datetime.datetime.now().astimezone(), []
    for qid, question in all_of(rec).items():
        is_open = question["status"] == "open"
        if not is_open and not _recent(question, clock):
            continue
        ends = [model.ends_at(rec.jobs[j]) for j in question.get("jobs") or [] if j in rec.jobs]
        ends = [e for e in ends if e] if is_open and question.get("task") in ("sign-in", "sign-up") else []
        rows.append((not ends, min(ends)[0] if ends else clock, question.get("category_label", ""), question["asked"],
                     qid, _shown(rec, question, min(ends) if ends else None, clock)))  # fmt: skip
    rows.sort(key=lambda row: row[:5])
    shown = [{**row[5], "id": row[4], "order": n} for n, row in enumerate(rows)]
    waits = [q for q in all_of(rec).values() if q["status"] == "open"]
    handled = dict(rec["questions"].get("handled") or {"at": "", "summary": "", "recorded_at": ""})
    return {"questions": shown,
            "status": {**handled, "open": len(waits), "dashboard": rec.env.get("DASHBOARD_URL") or ""}}  # fmt: skip


def _recent(question, clock):
    try:
        noted = datetime.datetime.fromisoformat(question["noted_at"].replace("Z", "+00:00"))
        return clock - noted < datetime.timedelta(SHOWN_DAYS)
    except (KeyError, TypeError, ValueError):
        return False


def _shown(rec, question, end, clock):
    text = question["text"]
    if end:
        text += f": posting {'ended' if end[0] < clock else 'ends'} {model.ends_text(end, clock)}"
    last = (question.get("earlier") or [{}])[-1]
    keys = ("kind", "detail", "source", "employer", "role", "placeholder", "note", "noted_at", "options", "task",
            "link")  # fmt: skip
    row = {
        **{k: question.get(k) for k in keys},
        "text": text,
        "earlier": ", ".join(filter(None, (last.get("answer"), last.get("date")))),
        "jobs": [label(rec, j) for j in question.get("jobs") or []][:8],
        "category": question.get("category_label"),
        "urgent": bool(end and clock <= end[0] < clock + datetime.timedelta(days=1)),
    }
    flags = {"open": question["status"] == "open", "done": question["status"] != "open"}
    return {**{k: v for k, v in row.items() if v}, **flags, "personal": bool(question.get("personal"))}


# --- answers ---


def given(env):
    """The career record's form answers: {key: ...}."""
    import careerlib

    return careerlib.answers_given(careerlib.record(env))


class Round:
    """The answers of one command: what they changed, and what Claude does next."""

    def __init__(self, rec, source, typed="", replace=False):
        self.rec, self.source, self.typed, self.replace = rec, source, typed, replace
        self.go, self.done, self.lines = [], [], []
        self.lists = {k: [] for k in ("discuss", "act on", "finish", "ask the person", "read first")}

    def take(self, qid, answer):
        question, answer = all_of(self.rec).get(qid), str(answer).strip()
        if not question or question["status"] != "open" or not answer:
            why = "an empty answer" if question and question["status"] == "open" else "no such open question"
            self.lines.append(f"{qid}: skipped ({why})")
            if question and answer:
                self.done.append(qid)
            return
        if answer == "discuss":
            question.setdefault("discuss", model.today())
            question.update(note="You chose Discuss: Claude brings it up with you.", noted_at=now())
            self.lists["discuss"].append(f"{qid}: {question['text']}")
            if question["kind"] == "decision":  # its jobs go on meanwhile
                self.go += self.end_waits(qid)
            return
        buttons = question["kind"] in ("decision", "task") or question.get("options")
        if self.source == "Questions page" and not buttons:
            private = "[private] " if question.get("personal") else ""
            self.lists["read first"].append(f"{private}{qid} | {question['text']} | {answer}")
            return
        if question.get("options") and answer not in [o["value"] for o in question["options"]]:
            self.lines.append(f"{qid}: skipped (it takes {', '.join(o['value'] for o in question['options'])})")
            return
        kind = "general" if question.get("keep") and question.get("options") else question["kind"]
        note = getattr(self, f"_{kind}")(qid, question, answer)
        if not note:
            return
        entry = {"answer": self.said(question, answer), "date": model.today(), "source": self.source}
        if not question.get("personal") and not (question["kind"] == "fact" and self.profile_key(question)):
            question["answer"] = entry
        close(question, "answered", note)
        self.done.append(qid)
        self.lines.append(f"{qid}: recorded - {note}")
        if not self.still_excluded(question, answer):
            freed = self.end_waits(qid)
            self.go += [] if question["kind"] == "decision" and answer == "exclude" else freed

    @staticmethod
    def said(question, answer):
        return next((o["label"] for o in question.get("options") or [] if o["value"] == answer), answer)

    def still_excluded(self, question, answer):
        """An allow that another category of the employer still overrides: its jobs keep waiting."""
        if question["kind"] != "decision" or answer != "allow":
            return []
        return employerlib.excluding(self.rec.env, question["employer"])

    def end_waits(self, qid):
        """The jobs freed: every wait and to-do that stood for this question, whatever jobs it names."""
        freed = []
        for job_id, job in list(self.rec.jobs.items()):
            if any(w.get("question") == qid for w in [job.get("waits_on") or {}, *(job.get("todo") or [])]):
                events.end_wait(self.rec, job_id, qid, f"answered: {qid}")
                freed.append(job_id)
        return freed

    def _open(self, question):
        """The question's jobs that are not over and not sent."""
        return [j for j in question.get("jobs") or [] if model.is_open(self.rec.jobs.get(j) or {})
                and not model.is_sent(self.rec.jobs[j])]  # fmt: skip

    def _decision(self, qid, question, answer):
        if answer not in employerlib.DECISIONS:
            self.lines.append(f"{qid}: skipped (a decision is allow or exclude)")
            return ""
        name, why = question["employer"], question.get("category_label") or question.get("category", "")
        for category in question.get("categories") or [question["category"]]:
            employerlib.record(self.rec.env, name, verdict=answer, decided=True, category=category)
        if answer == "exclude":
            note = f"employer excluded: your decision ({why})"
            for job_id in (out := self._open(question)):
                events.end(self.rec, job_id, "employer-excluded", question.get("category", "")[:60], note[:120])
            return f"Excluded: {name} is on your list of excluded employers; not sent: {titles(self.rec, out)}."
        still = self.still_excluded(question, answer)
        if still:
            return f"Allowed for {why}; {name} stays excluded for another reason."
        for job_id in question.get("jobs") or []:
            if (self.rec.ended.get(job_id) or {}).get("status") == "excluded":
                events.change(self.rec, job_id, "pending", f"employer allowed: your decision ({why})"[:120])
        self.go += question.get("jobs") or []
        return f"Allowed: {name} is cleared by your decision; going on: {titles(self.rec, self._open(question))}."

    def _task(self, qid, question, answer):
        if answer != "done":
            self.lines.append(f"{qid}: skipped (a task's answer is done)")
            return ""
        if question.get("mail"):
            self.lists["finish"].append(f"{qid} | {question['text']} | its mail {question['mail']}: label it done")
        return f"Done on {model.today()}."

    def _general(self, qid, question, answer):
        said = self.said(question, answer)
        self.lists["act on"].append(f"{qid} | {question['text']} | {said} | {', '.join(question.get('jobs') or [])}")
        return f'Your answer: "{said[:80]}". Claude acts on it and notes here what it did.'

    @staticmethod
    def profile_key(question):
        """Where a fact lives in the person's profile; "" for one of the career record."""
        key = question["key"]
        return key if key.startswith(("person.", "private.")) else f"private.{key}" if question.get("personal") else ""

    def _fact(self, qid, question, answer):
        key, env = self.profile_key(question), self.rec.env
        waits = titles(self.rec, question.get("jobs") or [])
        if not key:
            career, base = recordlib.load_or_exit(env, "career", {})
            answers = career.setdefault("form_answers", {})
            old, entry = answers.get(question["key"]), {"answer": answer, "date": model.today(), "source": self.source}
            if self.typed and self.typed != answer:
                entry["typed"] = self.typed
            if old:
                old = old if isinstance(old, dict) else {"answer": old}
                entry["history"] = [*(old.get("history") or []), {k: v for k, v in old.items() if k != "history"}]
            answers[question["key"]] = {**entry, "question": question["text"]}
            recordlib.save(env, "career", career, base, "questions.py")
            self.go += question.get("jobs") or []
            return f'Saved in your records: "{answer[:80]}". Forms take it from there; waiting on it: {waits}.'
        value = answer
        if key.startswith("private."):
            value = {"answer": answer, "date": model.today(), "source": self.source,
                     "words": self.typed or answer, "question": question["text"]}  # fmt: skip
        try:
            held = profilelib.get(key, env)
            if not (isinstance(held, dict) and isinstance(value, dict) and held.get("answer") == answer):
                profilelib.set_value(key, value, held if self.replace else profilelib.ABSENT, env)
        except profilelib.ProfileError as fault:
            if fault.code != 3:
                self.lists["ask the person"].append(f"{qid} ({key}): {fault}")
                return ""
            question.update(note="Your profile holds another answer: Claude asks which one is right.", noted_at=now())
            self.lists["ask the person"].append(
                f"{qid} ({key}): the profile holds another value: show both, then answer {qid} ... replace=yes"
            )
            return ""
        self.go += question.get("jobs") or []
        return "Kept in your profile, private." if key.startswith("private.") else f"Saved in your profile ({key})."

    def _job(self, qid, question, answer):
        values = [o["value"] for o in question.get("options") or []]
        if "skip" not in values and "decline" not in values:  # a field of the form
            entry = {"question": question["text"], "answer": self.said(question, answer), "date": model.today(),
                     "source": self.source}  # fmt: skip
            if self.typed and self.typed != answer:
                entry["typed"] = self.typed
            held = [j for j in question.get("jobs") or [] if self.rec.job(j)]
            for job_id in held:
                job = self.rec.job(job_id)
                answers = job.setdefault("prep", {}).setdefault("answers", [])
                answers[:] = [a for a in answers if a.get("question") != question["text"]] + [entry]
            self.go += held
            return "Saved with the application's answers; Claude puts it into the form."
        if question.get("same_as"):
            word = {"skip": "same", "again": "again"}.get(answer, "another")
            for job_id in question["jobs"]:
                offers.answered(self.rec.env, job_id, word, question["same_as"])
        if answer in ("skip", "decline"):
            reason, detail = ("person-declined", "") if answer == "decline" else ("other", "")
            if answer == "skip" and question.get("same_as"):
                reason, detail = "repost", question["same_as"]
            for job_id in self._open(question):
                events.end(self.rec, job_id, reason, detail, f"your answer ({self.source}): {answer}")
            return f"Not applying: {titles(self.rec, question['jobs'])}."
        self.go += question["jobs"]
        return f"{self.said(question, answer)}: the application goes on; Claude notes here how far it got."

    def finish(self):
        """The lines Claude acts on, and the mark the page's Send button counts from."""
        talks = sum(1 for q in all_of(self.rec).values() if q["status"] == "open" and q.get("discuss"))
        recorded = sum(1 for line in self.lines if ": recorded - " in line)
        if recorded or self.lists["discuss"]:
            before = self.rec["questions"].get("handled") or {}
            self.rec["questions"]["handled"] = {
                "at": now(),
                "recorded_at": now() if recorded else before.get("recorded_at", ""),
                "summary": f"{recorded} recorded" + (f", {talks} to discuss" if talks else ""),
            }
        go = sorted({j for j in self.go if j in self.rec.jobs and not model.is_sent(self.rec.jobs[j])})
        tell = {
            "discuss": "discuss with the person",
            "act on": "act on, then say what you did (questions.py note)",
            "finish": "finish",
            "ask the person": "ask the person (not recorded)",
            "read first": "read first: record a plain answer with answer, reply to a question",
        }
        out = list(self.lines)
        out += [f"go on with: {' '.join(go)}"] if go else []
        out += [f"delete these answers on the page: {' '.join(self.done)}"] if self.done else []
        for key, head in tell.items():
            out += [f"{head}:", *(f"  {line}" for line in self.lists[key])] if self.lists[key] else []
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


# --- the command ---


def pairs(words):
    """The key=value words of add, as add takes them."""
    out, ids = {}, []
    for word in words:
        key, eq, value = word.partition("=")
        if not eq or key not in KEYS:
            sys.exit(f"add takes {', '.join(k + '=' for k in KEYS)} and --replace: got {word[:40]!r}")
        if key == "job":
            ids.append(value)
        else:
            out[key] = value
    return {**out, "jobs": ids}


def main(argv):
    env_file = None
    if "--env" in argv[:-1]:
        at = argv.index("--env")
        env_file, argv = argv[at + 1], argv[:at] + argv[at + 2 :]
    command, *words = argv or [""]
    env, wrong = jsenv.load(env_file, __file__), cli.usage(__doc__, __file__)
    if command == "list" and not words:
        for qid, question in all_of(store.read(env)).items():
            if question["status"] == "open":
                print(f"{qid:44} {question['kind']:8} {question['text']}  [{', '.join(question.get('jobs') or [])}]")
        return
    if command == "add" and len(words) >= 2 and words[0] in KINDS:
        rest = [w for w in words[2:] if w != "--replace"]
        with store.edit(env) as rec:
            said = add(rec, words[0], words[1], replace="--replace" in words, **pairs(rest))[1]
    elif command == "note" and len(words) == 2:
        with store.edit(env) as rec:
            if words[0] not in all_of(rec):
                sys.exit(f"no question {words[0]}")
            all_of(rec)[words[0]].update(note=words[1], noted_at=now())
        said = [f"{words[0]}: noted"]
    elif command == "record" and len(words) == 1:
        with store.edit(env) as rec:
            answers = Round(rec, "Questions page")
            for qid, answer in saved_answers(words[0]):
                answers.take(qid, answer)
            said = answers.finish()
    elif command == "answer" and len(words) >= 2:
        qid, text, more = words[0], words[1], words[2:]
        if text == "--file" and more:
            text, more = pathlib.Path(more[0]).read_text(encoding="utf-8-sig"), more[1:]
        typed = next((w.partition("=")[2] for w in more if w.startswith("typed=")), "")
        with store.edit(env) as rec:
            source = "Questions page, read by Claude" if typed else "chat"
            answers = Round(rec, source, typed, "replace=yes" in more)
            answers.take(qid, text)
            said = answers.finish()
    else:
        sys.exit(wrong)
    print("\n".join(said))
    if said != ["no answers"]:
        print("the pages show the records as they were: dashboard.py render")


if __name__ == "__main__":
    cli.helped(__doc__, __file__)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
