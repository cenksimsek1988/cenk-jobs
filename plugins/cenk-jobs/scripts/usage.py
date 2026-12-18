"""Usage log and the usage report the person may share with the plugin's developer (only with their yes).

python -I usage.py log <step> <started|ok|failed|stopped> ["<note>"] [variant=<name>] [session=<id>]
                                                               one line per routine step (setup check, gmail,
                                                               search, screen, apply, folders, dashboard, prep, ...);
                                                               the note stays local, it never goes into a report;
                                                               step "run" with started, then ok|failed|stopped,
                                                               marks a whole run (the dashboard shows it)
python -I usage.py last-run                                    the start of the last run before this one: the last
                                                               "run started" row, or while a run is open (its
                                                               start logged, no end yet) the one before it
python -I usage.py due                                         "due" when USAGE_SHARING=yes and no report was drafted
                                                               in the last 7 days; "ask" when USAGE_SHARING is not set
python -I usage.py run-due [at=<YYYY-MM-DDTHH:MM>]             "due" when today is a SEARCH_DAYS day, it is past
                                                               SEARCH_TIME and no "run started" is logged today:
                                                               the active coordinator runs it itself, at once
                                                               (example: the scheduled session stood aside),
                                                               else "not due: <why>"
python -I usage.py report [--out <file>] [--print-json]        write the report JSON (default: next to USAGE_LOG) and
                                                               print To, Subject and the email's text, the summary
                                                               lines: the draft gets the file attached. Its last
                                                               line, after an empty one, is no part of the email:
                                                               "attach: <name>; Report file: <path>; a mail tool
                                                               that takes no file: usage.py report --print-json,
                                                               and draft that text". --print-json: the JSON under
                                                               the summary lines; the last line "Report file:
                                                               <path> (no part of the email ...)"
python -I usage.py mark-drafted                                record that this week's report email was drafted
python -I usage.py stats                                       print the employer_rules block below, for the person
                                                               (works whatever USAGE_SHARING says; sends nothing)

The report holds no personal data: never the person's name, contact details, accounts, CV or letter text, notes,
pay figures or addresses (masked if they appear). It holds:
  applications  how many were sent each week (and the average), by platform and by status
  outcomes      per sent application: employer, role, platform, sent date, stage (pending, no-answer, approved,
                rejected, closed, declined, else "other"), how many hiring steps and their dates (never their
                names), the first "yes" (the first step) and the days it took, or the rejection date
  sites         each connector and job site with its login state (no account names)
  employers     every employer checked, with its verdict and each category's result (flagged with the fact and
                source, clear, or left out when unknown; the person's own categories as one "custom", its status
                only); flagged employers are reported whatever the person decided;
                what employee reviews say (rating, number of reviews, complaint topics, source, date)
  employer_rules  jobs turned down because of the employer rules: excluded before applying, withdrawn after
                applying (before or after a hiring step) and waiting on the person's answer to a "discuss", each
                by category and by where the finding came from (shared list, own check, decision);
                the person's own filters count as "custom"
  steps         how often each routine step ran and how it ended (log takes only a step of one or two short
                lower-case words and the four result words; an older row's other text counts as "other")
  problems      how many problems a run logged, by step (run.py problem; a step outside PROBLEM_STEPS counts as
                "other"); never their text. stats prints the same
A decline's why is one of ethics, relocation, pay, other, and its category one of the plugin's or "custom".
The email goes to DEVELOPER_EMAIL as a Gmail draft; the person reads it and sends it.
Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import datetime
import json
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appview  # noqa: E402
import employerlib as el  # noqa: E402
import hiring  # noqa: E402
import jobstore  # noqa: E402
import loginlib  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
import variants  # noqa: E402
from trackerlib import applied_on, is_over, no_pay, pipeline_entry, site_of  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

DEVELOPER_EMAIL = "cenk.plugins.reports@gmail.com"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+\d[\d ()-]{7,}\d")  # international numbers only, so dates and amounts stay
PROFILE = re.compile(r"(?i)linkedin\.com/in/[\w%-]+|github\.com/[\w-]+")
COMMANDS = ("log", "due", "run-due", "report", "mark-drafted", "stats", "last-run")
LOG_KEYS = ("variant", "session")  # the pairs log takes after its note
# Set by main() for a command; an importer (masker) needs none of them.
env = LOG = now = None


def events():
    """The log's rows with a time, read by variants.usage_rows (0.81.1: a line cut while written was a traceback
    here)."""
    return [r for r in variants.usage_rows(env)[1] if isinstance(r.get("time"), str)]


def ensure_install():
    """An install id lets the developer tell one person's weekly reports apart from another's without a name."""
    if not any(e.get("event") == "install" for e in events()):
        append_line({"time": now.isoformat(), "event": "install", "id": uuid.uuid4().hex[:12]})


def append(row):
    ensure_install()
    append_line(row)


def append_line(row):
    # A cut last line is ended first there (0.81.1). A log that is a folder or cannot be written: one line (0.82.0).
    try:
        variants.append_row(env, row)
    except OSError as fault:
        sys.exit(f"usage log: {recordlib.shown(env, LOG)} cannot be written ({type(fault).__name__}): nothing logged")


def masker(env):
    """A function that removes the person's identity from a string: every spelling of the name and contact, from
    job-search.env and the profile together (profilelib.identity), the accounts and REDACT_FILE. With no name known it
    stops: a report it cannot mask is never written. Importable: it needs env alone."""
    import profilelib
    names, lines = profilelib.identity(env)
    if not names:
        sys.exit("usage report: no name to mask (person.name in the profile, or PERSON_NAME in job-search.env): "
                 "nothing was written")
    exact = names + [env.get(k, "") for k in ("GMAIL_ACCOUNT", "CALENDAR_ACCOUNT", "DRIVE_ACCOUNT")]
    exact += [p.strip() for line in lines for p in line.split("·")]
    exact = sorted({e for e in exact if len(e) >= 4}, key=len, reverse=True)
    # Each part of the name on its own, with its ASCII spelling ("Öztürk" and "Ozturk"), as a whole word: hyphens
    # count as part of a word, so a name inside "name-jobs" stays.
    parts = {p for n in names for w in n.split() if len(w) > 2 for p in (w, w.translate(jsenv.ASCII))}
    # 0.101.0: two letters too, only as a name is written ("Li") and never in a link: the "de" of "Anna de Vries" is no
    # name in "spiegel.de/a" or "Banco de Sabadell".
    short = {w for n in names for w in n.split() if len(w) == 2 and w[0].isupper()}
    name = [re.compile(flags + r"(?<![\w" + before + r"-])(" + "|".join(map(re.escape, sorted(some))) + r")(?![\w-])")
            for flags, before, some in (("(?i)", "", parts), ("", "./", short)) if some]
    pairs = []
    if env.get("REDACT_FILE"):
        if not os.path.isfile(env.path("REDACT_FILE")):  # a typo, a drive not mounted: its masks would be missing
            sys.exit("usage report: REDACT_FILE is set and there is no such file: nothing was written")
        # 0.101.0: one reader of the file, the folders' (appview.redactions): a fault in it is one line, and no
        # report it cannot mask is written; every rule's text becomes "[private]" here.
        pairs = [(p, "[private]") for p, _ in appview.redactions(env)]

    def mask(text):
        for e in exact:
            text = text.replace(e, "[private]")
        for pattern, repl in pairs:
            text = pattern.sub(repl, text)
        for pattern in name:
            text = pattern.sub("[the person]", text)
        return PROFILE.sub("[private]", PHONE.sub("[private]", EMAIL.sub("[private]", text)))
    return mask


def unnamed(check, mask):
    """A check as it may leave the folder (the report, employer.py outgoing and merge --from-checks): its fact masked;
    None when the mask changes its source link: a masked link is no source."""
    source = el.first_link(check.get("source_url")) if check.get("source_url") else ""
    if source and mask(source) != source:
        return None
    return dict(check, fact=mask(str(check["fact"]))) if check.get("fact") else check


def scrub(value, mask, pay=False):
    if isinstance(value, str):
        value = mask(value)
        return no_pay(value) if pay else value
    if isinstance(value, list):
        return [scrub(v, mask, pay) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v, mask, pay) for k, v in value.items()}
    return value


RESULTS = ("started", "ok", "failed", "stopped")  # a step's result: only these words reach a report
# A step's name (variants.step_word): one or two short words, lower-case ("run", "setup check", "shared list"); free
# text ("call Jane at Acme") is refused by log, and an older row's counts as "other" in a report.
step_word = variants.step_word
# A PIPELINE stage as a report names it (0.86.0: no-answer, sent and waiting as pending is).
STAGES = ("pending", "no-answer", "approved", "rejected", "closed", "declined")


# The steps a problem is counted by in a report; any other step word (run.py problem takes any two short words,
# which may be a name) counts as "other", so no free text leaves the computer.
PROBLEM_STEPS = ("run", "no answer", "posting ends", "shared list", "needs", "setup check", "gmail", "calendar",
                 "sessions", "questions", "search", "screen", "plan", "apply", "prep", "folders", "dashboard")


def problem_counts(log):
    """{step: n} of the problem rows (run.py problem, and the scripts' own): their count only, never their text,
    which can name an employer or a file. A keyed row counts once a run (variants.run_problems' rule)."""
    out, start = collections.Counter(), []
    for e in log + [{"step": "run", "result": "started"}]:
        if e.get("step") == "run" and e.get("result") == "started":
            out.update(r.get("in") if r.get("in") in PROBLEM_STEPS else "other" for r in variants.run_problems(start))
            start = []
        start.append(e)
    return dict(out.most_common())


def problems_line(counts):
    return "Problems logged: " + (", ".join(f"{s} {n}" for s, n in counts.items()) or "none") + "."


def entry_of(pipeline, job_id):
    """A job's PIPELINE entry, or the shared process's entry (same_as) in its place; {} for none. A same_as that is
    no job id (a list) names no entry, and a line that is no object is none."""
    p = pipeline.get(job_id) if isinstance(pipeline.get(job_id), dict) else {}
    same = p.get("same_as")
    shared = pipeline.get(same) if isinstance(same, str) and same else None
    return shared if isinstance(shared, dict) and shared else p


def category_word(category):
    """A category as a report names it: one of the plugin's, else "custom" (a person's own filter is never named)."""
    return category if category in el.CATEGORIES else "custom"


def week(day):
    y, w, _ = datetime.date.fromisoformat(day).isocalendar()
    return f"{y}-W{w:02d}"


def turned_down(jobs, pipeline, layout):
    """Jobs the employer rules turned down: before applying, withdrawn after applying (after a step in PIPELINE or a
    step folder, hiring.py, 0.110.0), and waiting on a discuss. layout: the store's."""
    rule_set = el.rules(env)
    custom = {c for c, s in rule_set["categories"].items() if s.get("custom")}
    memo, decided = {}, {}
    # The shared list and EMPLOYER_CHECKS read once, as export_dashboard.employer_view does: each lookup read and
    # indexed both files again, for every open job.
    shared, own = el.blacklist(), el.checks_file(env)
    readers = el.blacklist, el.checks_file
    el.blacklist, el.checks_file = (lambda: shared), (lambda e: own)
    try:
        return _turned_down(jobs, pipeline, rule_set, custom, memo, decided, layout)
    finally:
        el.blacklist, el.checks_file = readers


def _turned_down(jobs, pipeline, rule_set, custom, memo, decided, layout):
    """turned_down's count, with the employer files read once."""
    def why(company):
        if company not in memo:  # a held exclusion (0.85.0) never leaves the folder: counted as unknown
            memo[company] = [f for f in el.excluding(env, company, rule_set) if f["origin"] != "held"]
        return memo[company]

    def flagged(company):
        if company not in decided:
            checks = el.lookup(env, company, facts="flagged")
            decided[company] = (el.decide(env, company, checks, rule_set)[0], checks)
        return decided[company]

    def label(found):
        if found["origin"] == "unknown":
            return "unknown"  # the tracker says excluded, but the rules no longer exclude the employer
        if found["category"] in custom or (found["category"] and found["category"] not in el.CATEGORIES):
            return "custom"
        return found["category"] or ("named_list" if found["origin"] == "list" else "unspecified")

    def block():
        return {"jobs": 0, "by_category": collections.Counter(), "by_origin": collections.Counter()}

    before, after, discuss, scanned = block(), block(), block(), {}
    after.update(before_a_step=0, after_a_step=0)
    for job in jobs:
        company = job.get("company", "")
        p = entry_of(pipeline, job.get("id"))
        sent = job.get("status") == "submitted" or bool(p)
        if p.get("stage") == "declined" and p.get("why") == "ethics":
            target = after
            stepped = p.get("steps") or hiring.folder_steps(env, job, layout, scanned)
            target["after_a_step" if stepped else "before_a_step"] += 1
            found = why(company)
            if p.get("category"):
                found = [{"category": p["category"], "origin": found[0]["origin"] if found else "decision"}]
        elif job.get("status") == "excluded" and not sent:
            target, found = before, why(company)
        elif not sent and not is_over(job.get("status")):
            verdict, checks = flagged(company)
            if verdict != "discuss":
                continue
            target = discuss
            found = []
            # As questions.py asks (0.81.1): a check that counts, in a category no decision of the person's covers.
            covered = el.decisions_in_force(env, company)[1]
            for c, k in checks.items():
                s = rule_set["categories"].get(c)
                if not el.counts(k) or s is None or c in covered:
                    continue
                level = el.level_of(k)  # the second check's own level when there is one
                if level != "none" and el.act_for(s, level) == "discuss":
                    found.append({"category": c, "origin": k.get("origin", "own")})
        else:
            continue
        target["jobs"] += 1
        for f in found or [{"category": "", "origin": "unknown"}]:
            target["by_category"][label(f)] += 1
            target["by_origin"][f["origin"]] += 1
    out = {}
    for key, b in (("excluded_before_applying", before), ("withdrawn_after_applying", after),
                   ("waiting_on_discuss", discuss)):
        out[key] = dict(b, by_category=dict(b["by_category"].most_common()),
                        by_origin=dict(b["by_origin"].most_common()))
    return out


def rules_line(block):
    def part(b):
        cats = ", ".join(f"{c} {n}" for c, n in b["by_category"].items())
        return f"{b['jobs']}" + (f" ({cats})" if cats else "")
    return (f"Turned down because of the employer rules: {part(block['excluded_before_applying'])} before "
            f"applying, {part(block['withdrawn_after_applying'])} withdrawn after applying; "
            f"{part(block['waiting_on_discuss'])} waiting on the person's answer.")


def report():
    st = jobstore.open(env, missing={"tracker": {}}, unset={"pipeline": jobstore.RAISE})
    tracker = st.tracker(scope="all")
    pipeline = st.pipeline("all")
    logins = el.load_json(env.path("LOGINS") if env.get("LOGINS") else "", {"logins": []})
    note = st.note_key
    jobs = st.jobs("all")
    # A row with no id is no application here (0.81.1: a KeyError; records.py check names it).
    sent = [(j, applied_on(j, note)) for j in jobs if j.get("id") and hiring.sent(j, pipeline)]
    sent = [(j, d) for j, d in sent if d]
    weeks = collections.Counter(week(d) for _, d in sent)
    if sent:
        first = min(datetime.date.fromisoformat(d) for _, d in sent)
        span = max(1, ((now.date() - first).days // 7) + 1)
    else:
        span = 0
    outcomes, yes, scanned = [], 0, {}
    for job, day in sorted(sent, key=lambda x: x[1]):
        p = entry_of(pipeline, job["id"])
        # The steps' dates and their count only: a step's name may name a person ("Interview with Jane Doe"). The
        # steps of PIPELINE and of the step folders (hiring.py, 0.110.0).
        came = hiring.came(job, pipeline_entry(pipeline, job["id"]), now.date().isoformat(),
                           hiring.folder_steps(env, job, st.layout, scanned))
        dated = came.dates
        stage = p.get("stage", "pending")
        row = {"employer": job.get("company", ""), "role": job.get("title", ""),
               "platform": job.get("platform") or site_of(job.get("apply_url")), "sent": day,
               "stage": stage if stage in STAGES else "other", "steps": came.steps, "step_dates": dated}
        if came.label == "accepted":
            yes += 1
            row["first_yes"] = dated[0] if dated else ""
            if dated:
                row["days_to_first_yes"] = (datetime.date.fromisoformat(dated[0]) -
                                            datetime.date.fromisoformat(day)).days
        if p.get("stage") in ("rejected", "closed", "declined"):
            row[f"{p['stage']}_on"] = p.get("date", "")
        if p.get("stage") == "declined":
            # Only the plugin's words: a why or a category in the person's own words stays out of a report.
            row["declined_why"] = p.get("why") if p.get("why") in appview.DECLINED_WHY else "other"
            if p.get("category"):
                row["declined_category"] = category_word(p["category"])
        outcomes.append(row)
    employers, mask = [], masker(env)
    for name, entry in sorted(el.merged_entries(env), key=lambda x: x[0]):
        if mask(name) != name:
            continue  # 0.101.0: an employer named after the person: masked, it is no employer on the shared list
        cats = {c: {k: v for k, v in chk.items() if k in el.SHARED_FIELDS}
                for c, chk in entry.get("checks", {}).items() if chk.get("status") in ("flagged", "clear")
                # A finding whose level is undecided stays out of a report: only a settled level is shared.
                and not (chk.get("status") == "flagged" and chk.get("level") == "undecided")}
        cats = {c: k for c, k in ((c, unnamed(k, mask)) for c, k in cats.items()) if k is not None}
        # The person's own categories: one "custom" with its status only, never their names or facts.
        own = [cats.pop(c)["status"] for c in list(cats) if c not in el.CATEGORIES]
        if own:
            cats["custom"] = {"status": "flagged" if "flagged" in own else "clear"}
        # A held (0.85.0, its own or its group's) never leaves the folder: shared_verdict gives the verdict without it.
        row = {"name": name, "verdict": el.shared_verdict(env, name, entry) or "", "checks": cats}
        if entry.get("environment"):
            row["environment"] = {k: v for k, v in entry["environment"].items() if k in el.ENVIRONMENT_FIELDS}
        if set(cats) - {"custom"} or row.get("environment"):  # none of the plugin's: the person's own, left out
            employers.append(row)
    log = events()
    # A result outside the four words (an older row with a note in its place) counts as "other".
    steps = collections.Counter((step_word(e.get("step")), e.get("result") if e.get("result") in RESULTS
                                 else "other") for e in log if e.get("step"))
    install = next((e["id"] for e in log if e.get("event") == "install"), "")
    out = {
        "plugin": "cenk-jobs", "report_date": now.date().isoformat(), "install_id": install,
        "applications": scrub({
            "sent_total": len(sent), "weeks": dict(sorted(weeks.items())), "weeks_counted": span,
            "average_per_week": round(len(sent) / span, 1) if span else 0,
            "by_platform": dict(collections.Counter((j.get("platform") or site_of(j.get("apply_url")) or "unknown")
                                                     for j, _ in sent).most_common()),
            # An older tracker may name the person in a status ("needs-jane"): every such status counts as needs-person.
            "by_status": dict(collections.Counter(
                "needs-person" if s.startswith("needs-") and s != "needs-captcha" else s
                for s in (j.get("status", "") for j in jobs)).most_common()),
            "first_yes": yes, "first_yes_rate": round(yes / len(sent), 3) if sent else 0,
            "rejected": sum(1 for o in outcomes if o["stage"] == "rejected"),
            "closed": sum(1 for o in outcomes if o["stage"] == "closed"),
            "declined": sum(1 for o in outcomes if o["stage"] == "declined"),
        }, mask, pay=True),
        "outcomes": scrub(outcomes, mask, pay=True),
        "sites": scrub([{"kind": r.get("kind", ""), "name": r.get("name") or r.get("id", ""),
                         "status": r.get("status", "")}
                        for r in loginlib.rows_of(env, logins, [], st.jobs("live"))], mask),  # either version
        "employers": scrub(employers, mask),
        "employer_rules": scrub(turned_down(jobs, pipeline, st.layout), mask),
        "steps": scrub([{"step": s, "result": r, "count": n} for (s, r), n in sorted(steps.items())], mask),
        "problems": [{"step": s, "count": n} for s, n in problem_counts(log).items()],  # counts only (0.82.0)
    }
    return out


def email_text(rep, attached=""):
    """The email's text: the summary lines, then the report itself as JSON, or with attached (the report file's
    name, never its path: a folder can hold the person's name) one line that names the file attached to the email."""
    a = rep["applications"]
    flagged = collections.Counter(c for e in rep["employers"] for c, k in e["checks"].items()
                                  if k.get("status") == "flagged")
    failed = [s for s in rep["steps"] if s["result"] not in ("ok", "started")]
    lines = [f"cenk-jobs usage report {rep['report_date']} (install {rep['install_id']})", "",
             f"Applications sent: {a['sent_total']}, about {a['average_per_week']} a week over {a['weeks_counted']} weeks.",
             f"First yes (a first hiring step): {a['first_yes']} ({round(a['first_yes_rate'] * 100)}%); "
             f"rejected: {a['rejected']}; closed (not a rejection): {a['closed']}; declined by the person: "
             f"{a['declined']}.",
             f"Employers checked: {len(rep['employers'])}; flagged by category: "
             + (", ".join(f"{c} {n}" for c, n in flagged.most_common()) or "none") + ".",
             rules_line(rep["employer_rules"]),
             "Steps that did not end ok: " + (", ".join(f"{s['step']} {s['result']} x{s['count']}" for s in failed)
                                              or "none") + ".",
             problems_line({p["step"]: p["count"] for p in rep["problems"]}), ""]
    if attached:
        lines.append(f"The full report (JSON) is the file {attached}, attached to this email. It holds no name, "
                     "contact, CV, pay or address.")
    else:
        lines += ["The full report (JSON) follows. It holds no name, contact, CV, pay or address.", "",
                  json.dumps(rep, ensure_ascii=False, indent=1)]
    return "\n".join(lines)


def is_pair(arg):
    """A key=value word (track.py sent's rule): an identifier key, and no space unless the key is one log takes."""
    key, eq, _ = arg.partition("=")
    return bool(eq) and bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)) and (key in LOG_KEYS or " " not in arg)


def call():
    """(the env file or None, the command's words): --env anywhere; an unknown option or a word a command does not
    take is one line naming it, nothing written (0.101.0: "report --evn x" read the default env file)."""
    args = sys.argv[1:]
    env_arg = None
    if "--env" in args:
        i = args.index("--env")
        if i + 1 >= len(args) or args[i + 1].startswith("--"):
            sys.exit(cli.usage(__doc__, __file__))
        env_arg = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in COMMANDS:
        sys.exit(cli.usage(__doc__, __file__))
    cmd, rest = args[0], args[1:]
    if cmd == "report":
        if "--out" in rest:
            i = rest.index("--out")
            if i + 1 >= len(rest) or rest[i + 1].startswith("--"):
                sys.exit(cli.usage(__doc__, __file__))
            rest = rest[:i] + rest[i + 2:]
        rest = [a for a in rest if a != "--print-json"]
    elif cmd == "run-due":
        rest = rest[1:] if rest[:1] and rest[0].startswith("at=") else rest
    elif cmd == "log":
        rest = [a for a in rest if a.startswith("--")]  # its own words are read with the command
    if rest:
        sys.exit(f"unknown argument {rest[0]}: usage.py --help {cmd} lists what it takes")
    return env_arg, args


def main():
    global env, LOG, now
    env_arg, args = call()
    # The report's text goes into an email as UTF-8, and every other line a session copies on: never "?" for a letter.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    env = jsenv.load(env_arg, __file__)
    LOG = env.path("USAGE_LOG") if env.get("USAGE_LOG") else os.path.join(env.home, "apply", "usage-log.jsonl")
    now = datetime.datetime.now().replace(microsecond=0)
    cmd = args[0]
    if cmd == "log":
        if len(args) < 3 or args[2] not in RESULTS or step_word(args[1]) != args[1]:
            sys.exit(cli.usage(__doc__, __file__))
        # session: the id of the session that does the step (the lock holder's): token_report.py --by step reads the
        # rows, and a "started" row opens a step's time. A key=value word is a pair, never the note (track.py sent).
        pairs = [a for a in args[3:] if is_pair(a)]
        words = [a for a in args[3:] if not is_pair(a)]
        wrong = [a.split("=", 1)[0] + "=" for a in pairs if a.split("=", 1)[0] not in LOG_KEYS]
        if wrong:
            sys.exit(f"unknown key {wrong[0]}: usage.py log takes variant= and session=; nothing logged")
        if len(words) > 1:
            sys.exit(f"unknown argument {words[1]}: usage.py log takes one note, in quotes; nothing logged")
        extra = dict(a.split("=", 1) for a in pairs)
        note = words[0] if words else ""
        append({"time": now.isoformat(), "step": args[1], "result": args[2], "note": note, **extra})
        print("logged", args[1], args[2])
    elif cmd == "last-run":
        # The start of the run before this one: what happened since then is this run's to read (hand-offs, mail).
        # Called before this run logs its own start, that is the last "started" row; called after, the one before it.
        runs_logged = [e for e in events() if e.get("step") == "run"]
        started = [e["time"] for e in runs_logged if e.get("result") == "started"]
        is_open = bool(runs_logged) and runs_logged[-1].get("result") == "started"
        # Open with one start only: that start is this run's own, and no run came before it.
        print(started[-2] if is_open and len(started) > 1 else "no run started yet" if is_open or not started
              else started[-1])
    elif cmd == "due":
        sharing = env.get("USAGE_SHARING", "").lower()
        if sharing not in ("yes", "no"):
            print("ask: USAGE_SHARING is not set; ask the person once whether usage reports may go to the developer")
        elif sharing == "no":
            print("not due: the person said no to usage reports")
        else:
            last = max((e["time"] for e in events() if e.get("event") == "report-drafted"), default="")
            due = not last or (now - datetime.datetime.fromisoformat(last)).days >= 7
            print("due" if due else f"not due: last report drafted {last[:10]}")
    elif cmd == "run-due":
        if len(args) > 1:  # another time than now (tests)
            try:
                now = datetime.datetime.fromisoformat(args[1][3:])
            except ValueError:
                sys.exit(f"at= takes a time like 2026-11-16T19:05: got {args[1][3:]!r}")
        days = (env.get("SEARCH_DAYS") or "weekdays").strip().lower()
        names = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
        wanted = {"daily": names, "weekdays": names[:5], "none": ()}.get(days)
        if wanted is None:
            # The days as text: "Mon, Wed", and a range "Mon-Fri" or "mon to fri" as every day in it.
            found = set()
            for a, b in re.findall(r"\b([a-z]{3})[a-z]*\s*(?:-|–|\bto\b)\s*([a-z]{3})", days):
                if a in names and b in names:
                    i, j = names.index(a), names.index(b)
                    found |= {names[(i + k) % 7] for k in range((j - i) % 7 + 1)}
            found |= {d for d in re.findall(r"\b[a-z]{3}", days) if d in names}
            wanted = tuple(d for d in names if d in found)
            if not wanted:
                print(f"not due: SEARCH_DAYS={days} names no day (daily, weekdays, none, or days like Mon, Wed or "
                      "Mon-Fri)")
                sys.exit(0)
        at = env.get("SEARCH_TIME") or "19:00"
        hour = re.fullmatch(r"([01]?[0-9]|2[0-3]):([0-5][0-9])", at.strip())
        if not hour:  # compared as text, "7pm" read as before 00:00: due all day
            print(f"not due: SEARCH_TIME={at} is no time like 19:00")
            sys.exit(0)
        at = f"{int(hour.group(1)):02d}:{hour.group(2)}"
        started = [e for e in events() if e.get("step") == "run" and e.get("result") == "started"
                   and e.get("time", "")[:10] == now.date().isoformat()]
        if names[now.weekday()] not in wanted:
            print(f"not due: no run on {now:%a} (SEARCH_DAYS={days})")
        elif now.strftime("%H:%M") < at:
            print(f"not due: today's run is at {at}")
        elif started:
            print(f"not due: today's run started at {started[0]['time'][11:16]}")
        else:
            print(f"due: today's {at} run has not started; run it now, in this session")
    elif cmd == "report":
        ensure_install()
        rep = report()
        out = args[args.index("--out") + 1] if "--out" in args else os.path.join(
            os.path.dirname(LOG), f"usage-report-{rep['report_date']}.json")
        el.save_json(out, rep)
        print(f"To: {DEVELOPER_EMAIL}")
        print(f"Subject: cenk-jobs usage report {rep['report_date']} ({rep['install_id']})")
        print()
        attached = "" if "--print-json" in args else os.path.basename(out)
        print(email_text(rep, attached))
        # Not a line of the email, after an empty one: the file's path may hold the person's name.
        print()
        if attached:
            print(f"attach: {attached}; Report file: {out}; a mail tool that takes no file: usage.py report "
                  "--print-json, and draft that text")
        else:
            print(f"Report file: {out} (no part of the email: the text above holds the JSON)")
    elif cmd == "mark-drafted":
        append({"time": now.isoformat(), "event": "report-drafted"})
        print("report drafted", now.date().isoformat())
    elif cmd == "stats":
        st = jobstore.open(env, missing={"tracker": {}}, unset={"pipeline": jobstore.RAISE})
        block = turned_down(st.jobs("all"), st.pipeline("all"), st.layout)
        print(rules_line(block))
        print(problems_line(problem_counts(events())))
        print(json.dumps(block, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
