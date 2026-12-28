"""Jane Doe's made-up job search: the records every test starts from.

The data is plain below. write() is the only place that knows the file layout, read() its counterpart: when the store
changes, these two change and the tests stay.
"""

import json

ENV = {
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
    "J2": ("Globex", "Tech Lead", "submitted", {"applied": "2026-11-20", "cv": "Backend", "cv_variant": "Backend"}),
    "J3": (
        "Initech",
        "Java Developer",
        "submitted",
        {"applied": "2026-11-02", "cv": "Backend", "cv_variant": "Backend"},
    ),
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
# Ended long ago.
ARCHIVE = {
    "J90": (
        "Soylent",
        "Backend Engineer",
        "submitted",
        {"applied": "2026-08-01", "cv": "Backend"},
        "rejected",
        "2026-08-20",
    )
}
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
            "id": "acme-bank",
            "employer": "Acme Bank",
            "role": "Backend Engineer",
            "dates": {"from": "2018-01", "to": "2025-12"},
            "achievements": [
                {"text": "Moved payments to Kafka", "evidence": "commit 3f2a9bc"},
                {"text": "Cut the nightly run to an hour", "status": "pending"},
            ],
        }
    ],
    "skills": {"levels": [{"level": "At work", "items": ["Java", "Kafka"]}, {"level": "Studied", "items": ["Python"]}]},
    "preferences": {
        "locations": {"search_scope": {"text": "Remote in Italy, or Rome"}},
        "pay": {"private": True, "rule": "at least 60000 EUR gross a year"},
        "employer_rules": [{"id": "ARMS", "date": "2026-11-01", "text": "No arms makers"}],
    },
    "cv_rules": [{"kind": "must_not", "text": "Never name the raise to 60000 EUR"}],
    "form_answers": {
        "notice_period": "Two weeks",
        "pay_expectation": "60000 EUR gross",
        "start_date": {"answer": "2027-01-10", "status": "pending"},
    },
    "decisions": [{"id": "D1", "date": "2026-11-02", "text": "Initech stays allowed", "scope": "employer"}],
    "learnings": [{"date": "2026-11-05", "source": "chat", "fact": "Ran the Kafka on-call rota for two years"}],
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


def text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw.encode("utf-8"))


def _job(job, employer, title, status, more):
    day, note = more.get("applied") or HISTORY["found"], more.get("note", "")
    row = {
        "employer": employer,
        "title": title,
        "url": f"https://jobs.example.com/{job}",
        "status": status,
        "note": note,
        "history": [{"date": day, "status": status, "note": note}],
        **more,
    }
    if status == "account-needed":
        what = {"login": "Workday · Wonka", "since": day}
        row["todo"] = [{"kind": "click", "text": "sign in to Workday · Wonka", **what}]
        row["waits_on"] = {"kind": "account", "what": "sign in to Workday · Wonka", **what}
    if status == "pending":
        row["prep"] = PREP
    return row


def write(folder):
    """The whole made-up folder: the open jobs, the ended ones and what stands beside them."""
    apply = folder / "apply"
    _put(apply / "jobs.json", text({"version": 3, "jobs": {i: _job(i, *row) for i, row in JOBS.items()}}))
    ended = {i: {**_job(i, *row), "outcome": {"kind": kind, "date": day}} for i, (*row, kind, day) in ARCHIVE.items()}
    _put(apply / "ended.json", text({"version": 3, "jobs": ended}))
    _put(apply / "employers.json", text({"employers": {row[0]: {} for row in JOBS.values()}}))
    _put(apply / "employer-checks.json", text({"version": 1, "employers": CHECKS}))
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


def fill(folder):
    """What setup asks a new person for, into the empty folder init_career_folder.py made: the profile, the career
    record, one CV with its PDF, one search and where to look."""
    _put(folder / "profile" / "profile.json", text(PROFILE))
    _put(folder / "career-records" / "career.json", text(CAREER))
    _put(folder / "CVs" / "versions" / "1 Backend.json", text(CV))
    _put(folder / "CVs" / "Jane-Doe-CV-Backend.pdf", "%PDF-1.4 made up\n")
    _put(folder / "apply" / "searches.json", text({"version": 1, "searches": SEARCHES}))
    with open(folder / "job-search.env", "a", encoding="utf-8") as f:
        f.writelines(f"{key}={ENV[key]}\n" for key in ("ROLE_TERMS", "PLACES", "NOT_PLACES", "REMOTE_REGIONS"))


def read(folder, job):
    """One open job as one plain dict; None when it is not open."""
    row = json.loads((folder / "apply" / "jobs.json").read_text(encoding="utf-8"))["jobs"].get(job)
    return {"id": job, **row} if row else None
