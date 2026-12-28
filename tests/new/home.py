"""Jane Doe's made-up job search: the records every test starts from, written in the layout the plugin uses today.

The data is plain below. write() is the only place that knows the file layout, read() its counterpart: when the store
changes, these two change and the tests stay.
"""

import hashlib
import json

ENV = {
    "TRACKER": "apply/targets.json",
    "PIPELINE": "apply/pipeline.json",
    "LOGINS": "apply/logins.json",
    "QUESTIONS": "apply/questions.json",
    "SEARCHES": "apply/searches.json",
    "SESSIONS": "apply/sessions.json",
    "EMPLOYER_CHECKS": "apply/employer-checks.json",
    "EMPLOYER_RULES": "career-records/employer-rules.json",
    "MASTER_RECORD": "career-records/career.json",
    "SEARCH_RULES": "apply/search-rules.json",
    "FIT_SETTINGS": "apply/fit-settings.json",
    "POSTINGS_DIR": "apply/postings",
    "LETTERS_DIR": "apply/letters",
    "LETTER_BODIES_DIR": "apply/bodies",
    "APPLICATIONS_DIR": "job-applications",
    "CV_VERSIONS_DIR": "CVs/versions",
    "CVS_DIR": "CVs",
    "RECORDS_DIR": "career-records",
    "CHANGES_LOG": "apply/changes.jsonl",
    "ROLE_TERMS": "backend engineer, tech lead",
    "PLACES": "Rome, Italy",
    "NOT_PLACES": "Naples",
    "REMOTE_REGIONS": "Italy, Europe, EU, EMEA",
    "LETTERS": "asked",
    "ASK_FIRST": "send,free_text",
    "APPLY_FITS": "normal",
    "LONG_SHOTS_PER_DAY": "0",
    "WEAK_PER_DAY": "0",
    "DASHBOARD_URL": "",
}

# id: (employer, title, status, more). A job's url is https://jobs.example.com/<id> unless named.
JOBS = {
    "J1": ("Acme", "Backend Engineer", "found", {"location": "Remote, Italy"}),
    "J2": ("Globex", "Tech Lead", "submitted", {"applied": "2026-11-20", "cv_variant": "Backend"}),
    "J3": ("Initech", "Java Developer", "submitted", {"applied": "2026-11-02", "cv_variant": "Backend"}),
    "J4": ("Umbrella", "Engineering Manager", "skipped", {"reason": "fit-hard", "note": "fit: people management only"}),
    "J5": ("Hooli", "Backend Developer", "closed", {"reason": "posting-closed", "note": "the page says closed"}),
    "J6": ("Vandelay", "Platform Engineer", "pending", {"grade": "high"}),
    "J7": ("Wonka", "Senior Backend Engineer", "account-needed", {"platform_key": "workday"}),
    "J8": ("Stark Arms", "Backend Engineer", "found", {}),
}
HISTORY = {"found": "2026-11-18", "submitted": "2026-11-20"}
PREP = {
    "action": "apply",
    "open": "open",
    "apply_url": "https://jobs.example.com/J6/apply",
    "platform": "Greenhouse",
    "grade": "high",
    "answers": [{"question": "Notice period?", "answer": "Two weeks"}],
    "needs": [],
    "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}],
    "gaps": [],
}
# Ended long ago, so in the archive.
ARCHIVE = {"J90": ("Soylent", "Backend Engineer", "submitted", {"applied": "2026-08-01"}, "rejected", "2026-08-20")}
CHECKS = {
    "Stark Arms": {
        "verdict": "exclude",
        "verdict_date": "2026-11-18",
        "checks": {
            "defence": {
                "status": "flagged",
                "level": "direct",
                "fact": "Stark Arms makes missiles.",
                "checked": "2026-11-18",
                "source_url": "https://news.example.com/stark",
            }
        },
    },
    "Globex": {
        "verdict": "allow",
        "verdict_date": "2026-11-18",
        "checks": {"defence": {"status": "clear", "checked": "2026-11-18"}},
    },
}
RULES = {"version": 1, "categories": {"defence": {"action": "exclude", "indirect": "discuss", "notes": ""}}}
CAREER = {
    "meta": {"name": "Jane Doe"},
    "profile": {"title": "Backend Engineer", "header_and_contact": {"mail": "jane@example.com"}},
    "experience": [
        {
            "company": "Acme Bank",
            "title": "Backend Engineer",
            "from": "2018-01",
            "to": "2025-12",
            "facts": ["Led a team of 4", "Moved payments to Kafka"],
        }
    ],
    "skills": {"levels": {"Java": "9 years", "Kafka": "3 years", "Python": "studied"}},
    "form_answers": {"notice_period": "Two weeks"},
    "learnings": [],
    "never_claim": ["AWS certification"],
}
PROFILE = {
    "schema": 1,
    "person": {
        "name": "Jane Doe",
        "first_name": "Jane",
        "last_name": "Doe",
        "email": "jane@example.com",
        "phone": "+39 06 555 0100",
        "birth_date": "1990-04-01",
        "languages": [{"language": "English", "level": "C1"}, {"language": "Italian", "level": "native"}],
    },
}
CV = {
    "name": "Jane Doe",
    "title": "Backend Engineer",
    "keywords": "Java, Kafka",
    "contact": ["jane@example.com"],
    "summary": "Backend engineer with 9 years of Java.",
    "main_job": {
        "heading": "Acme Bank, 2018 to 2025",
        "roles": ["Backend Engineer"],
        "product": "Payments",
        "groups": [{"title": "Payments", "items": ["Moved payments to Kafka"]}],
    },
    "other_jobs": [],
    "skills": [["Java", "9 years"]],
    "education": ["BSc Mathematics"],
    "certificates": [],
    "volunteering": [],
    "notes": [],
    "history": [],
}
SEARCHES = [
    {
        "id": 1,
        "site": "Acme board",
        "query": "backend engineer, tech lead",
        "alert": False,
        "every_days": 1,
        "added": "2026-11-01",
        "last_checked": None,
        "method": "script",
        "source": "greenhouse",
        "board": "acme",
        "employer": "Acme",
    },
    {
        "id": 2,
        "site": "LinkedIn Italy",
        "query": "backend engineer",
        "alert": False,
        "every_days": 1,
        "added": "2026-11-01",
        "last_checked": None,
        "method": "script",
        "source": "linkedin",
        "board": "Italy",
    },
]
LOGINS = [
    {
        "id": "workday-wonka",
        "name": "Workday · Wonka",
        "kind": "site",
        "status": "signed-out",
        "checked": "2026-11-18T10:00:00",
    }
]


INDEX = (
    "id employer company title own_title url apply_url end_kind end_date file status reason reason_detail applied "
    "grade repeat_of search last in_pipeline stage stage_date urls"
).split()


def text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def digest(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw.encode("utf-8"))
    return digest(raw)


def _row(job, title, status, more):
    note = more.get("note", "")
    day = more.get("applied") or HISTORY["found"]
    index = {k: more[k] for k in ("applied", "reason", "grade") if k in more}
    detail = {
        "url": more.get("url", f"https://jobs.example.com/{job}"),
        "note": 0,  # which history row the note is
        "history": [{"date": day, "status": status, "note": note}],
        **{k: v for k, v in more.items() if k not in ("url", "note", "applied", "reason", "grade")},
    }
    if status == "account-needed":
        index["todo"] = [
            {"kind": "click", "text": "sign in to Workday · Wonka", "login": "Workday · Wonka", "since": day}
        ]
        index["waits_on"] = {"kind": "account-needed", "login": "Workday · Wonka", "since": day}
    return index, detail


def write(folder):
    """The whole made-up folder, today's layout: an index (jobs.json), a file a job, the archive by month."""
    apply = folder / "apply"
    index = {"version": 2, "one_verdict": "2026-11-18"}
    employers = _put(apply / "employers.json", text({"version": 2, "employers": {row[0]: {} for row in JOBS.values()}}))
    jobs = {}
    for job, (employer, title, status, more) in JOBS.items():
        row, detail = _row(job, title, status, more)
        jobs[job] = {"employer": employer, "title": title, "status": status, **row}
        if status == "pending":
            jobs[job]["prep_hash"] = _put(apply / "prep" / f"{job}.json", text({"version": 1, "id": job, "prep": PREP}))
        jobs[job]["detail_hash"] = _put(apply / "jobs" / f"{job}.json", text({"version": 2, "id": job, "row": detail}))
    _put(apply / "jobs.json", text({**index, "employers_hash": employers, "employers": {}, "jobs": jobs}))
    months, lines = {}, ["\t".join(INDEX)]
    for job, (employer, title, status, more, kind, day) in ARCHIVE.items():
        url, file = f"https://jobs.example.com/{job}", f"archive/{day[:7]}.jsonl"
        row = {
            "employer": employer,
            "company": employer,
            "title": title,
            "url": url,
            "status": status,
            "note": "",
            "history": [{"date": more["applied"], "status": status, "note": ""}],
            **more,
            "process": {"outcome": {"kind": kind, "date": day}},
        }
        line = {"id": job, "row": row, "end": {"kind": kind, "date": day}, "archived": day}
        months.setdefault(file, []).append(json.dumps(line, ensure_ascii=False))
        cells = {
            "id": job,
            "employer": employer,
            "company": employer,
            "title": title,
            "own_title": title,
            "url": url,
            "end_kind": kind,
            "end_date": day,
            "file": file,
            "status": status,
            "applied": more["applied"],
            "in_pipeline": "yes",
            "stage": kind,
            "stage_date": day,
            "urls": json.dumps([url]),
        }
        lines.append("\t".join(cells.get(k, "") for k in INDEX))
    for file, rows in months.items():
        _put(apply / file, "\n".join(rows) + "\n")
    _put(apply / "archive" / "index.tsv", "\n".join(lines) + "\n")
    _put(apply / "employer-checks.json", text({"version": 1, "one_verdict": "2026-11-18", "employers": CHECKS}))
    _put(apply / "questions.json", text({"version": 1, "questions": {}}))
    _put(apply / "logins.json", text({"version": 1, "logins": LOGINS}))
    _put(apply / "searches.json", text({"version": 1, "searches": SEARCHES}))
    _put(apply / "fit-settings.json", text({"work_languages": ["Java"]}))
    _put(folder / "CVs" / "versions" / "1 Backend.json", text(CV))
    _put(folder / "CVs" / "Jane-Doe-CV-Backend.pdf", "%PDF-1.4 made up\n")
    _put(folder / "career-records" / "career.json", text(CAREER))
    _put(folder / "career-records" / "employer-rules.json", text(RULES))
    _put(folder / "profile" / "profile.json", text(PROFILE))
    _put(
        folder / "job-search.env",
        "".join(f"{k}={v}\n" for k, v in {"JOB_SEARCH_HOME": folder.as_posix(), **ENV}.items()),
    )


def read(folder, job):
    """One live job as one plain dict: its index row, its detail and its prep; None when it is not live."""
    apply = folder / "apply"
    row = json.loads((apply / "jobs.json").read_text(encoding="utf-8"))["jobs"].get(job)
    if row is None:
        return None
    detail = json.loads((apply / "jobs" / f"{job}.json").read_text(encoding="utf-8"))["row"]
    prep = apply / "prep" / f"{job}.json"
    held = json.loads(prep.read_text(encoding="utf-8"))["prep"] if prep.exists() else {}
    if isinstance(detail.get("note"), int):
        detail["note"] = detail["history"][detail["note"]].get("note", "")
    return {
        "id": job,
        **detail,
        **{k: v for k, v in row.items() if not k.endswith("_hash")},
        **({"prep": held} if held else {}),
    }
