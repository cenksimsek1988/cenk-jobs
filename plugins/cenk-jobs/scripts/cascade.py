"""The fit check, cheapest first (0.89.0): the stages a found posting passes, and one funnel row a stage.

a        the employer verdict: an employer the records exclude (employerlib.check_view, as employer.py check reads it)
b        the place: the source's places first, then the posting's own text (its location lines, its remote mode)
c        the title: the person's title rules (SEARCH_RULES), then the plugin's own rule: a non-software engineering
         discipline is a no for a software profile (discipline_out, software_profile)
b-model  b's unclear places, and c-model every title: one Haiku call per SIFT_BATCH postings (cenk-jobs:sifter;
         SIFT_BATCH and REQ_BATCH are workflows/screen-and-prepare.js's)
d        the requirements: the posting's requirement lines (requirement_lines), REQ_BATCH a call, Sonnet at low
         effort (cenk-jobs:requirements), against a short form of the fit record (fit_short)
e        the full fit check (FIT_MODEL, cenk-jobs:fitter), at most MAX_NEW_PER_RUN a run, the best by d first (no gap,
         then newest); the rest wait for the next run, with their b-model, c-model and d answers (track.py sync
         stores them on the job, stage_answers; the next run asks neither again for FIT_CACHE_DAYS days)
a, b and c run in collect_postings.py, the model stages in workflows/screen-and-prepare.js. Between c and b-model,
with FITSCORE_GATE=on (0.119.2), the fitscore gate (workflow_args.py gate, no token): a posting fitscore.py puts in
skip, every must row named, goes to no model stage, a drop of stage gate. A link the person sent
(found_by person, PERSON) skips b, c, b-model, c-model and d, the search's offer check and the employer's
application limit; an employer the records exclude (a) still keeps it out, with one line. A LinkedIn reader's fit
(collect_postings.READER_FIT, 0.97.0) skips only c and c-model: its answers carry reader_fit while it waits. A library:
collect_postings.py, workflow_args.py, track.py, variants.py and run.py read it.
A stage's row in the usage log (log_stage), only while a run is open: {"time", "event": "cascade", "run": <its start>,
"stage", "in", "out", "dropped": {reason: n}, "examples": [{"id", "title", "reason"}] (three, the commonest reason
first), "tokens": W of the stage's agents, as token_report.py weighs them}. b-model and c-model share one call: the
b-model row holds its tokens. Example: {"stage": "b", "in": 190, "out": 120, "dropped": {"location": 70}}. A stage a
to d (PROBLEM_STAGES; e's drops are its grades) that drops more than SHARE of more than MANY postings for one reason is
one problem row of the run (step cascade).
The run report's line (line): "cascade: a 412>190 | b 190>120 | c 120>45 | d 45>18 | e 18>6 (2 high)".
"""
import datetime
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STAGES = ("a", "b", "c", "b-model", "c-model", "d", "e")
# The agent kind whose transcripts give a model stage's tokens (token_report.py reads them by kind).
KINDS = {"b-model": "cenk-jobs:sifter", "d": "cenk-jobs:requirements", "e": "cenk-jobs:fitter"}
PERSON = "person"  # found_by of a link the person sent (track.py add ... found_by=person)
REQ_CHARS = 1500
SHARE, MANY = 0.8, 50
PROBLEM_STAGES = STAGES[:-1]  # a to d: e drops by grade, where most skipped is an ordinary run
EXAMPLES = 3

# --- c: the plugin's title rule (lesson 277) -------------------------------------------------------------------------
# A non-software engineering discipline, unless the title also holds a software word. Example: "Civil Engineer" and
# "Structural Designer" -> a no; "Software Engineer, Electrical Systems" -> none.
DISCIPLINE = re.compile(r"(?i)\b(civil|mechanical|electrical|structural|chemical|hvac|mep|geotechnical|piping|"
                        r"plumbing|petroleum|mining)\b")
SOFTWARE = re.compile(r"(?i)\b(software|developer|programmer|devops|data|platform|backend|back-end|frontend|"
                      r"front-end|full[- ]?stack|sre|cloud|firmware|web|machine learning|ml|ai|security|qa|"
                      r"automation|it)\b")


def discipline_out(title):
    """Why a title is a non-software engineering discipline, or "". Example: "Senior Civil Engineer" -> "a
    non-software engineering discipline"."""
    return "a non-software engineering discipline" if DISCIPLINE.search(title or "") \
        and not SOFTWARE.search(title or "") else ""


def software_profile(env, fit=None):
    """True for a software profile: the fit settings name work languages (work_languages), or the master record's
    skills hold a programming language (choices.LANGUAGES). Else the discipline rule is off. A fit settings file that
    cannot be read ends in its one line (choices.fit_settings)."""
    import choices
    fit = choices.fit_settings(env) if fit is None else fit
    if fit.get("work_languages"):
        return True
    skills = json.dumps((master(env) or {}).get("skills") or [], ensure_ascii=False)
    patterns = fit.get("languages") or choices.LANGUAGES
    return any(re.search(p, skills, re.I if "i" in f else 0) for p, f in patterns.values())


def master(env):
    """The master record (MASTER_RECORD), or None when there is none or it cannot be read."""
    import recordlib
    try:
        return recordlib.load(env, "career")[0]
    except (OSError, ValueError, SystemExit):
        return None


# --- d: the requirement lines -----------------------------------------------------------------------------------------
_REQ = (r"(?:minimum qualifications|basic qualifications|preferred qualifications|qualifications|requirements|"
        r"required skills|must[- ]haves?|what you(?:.ll)? bring|what we(?:.re| are) looking for|your profile|"
        r"who you are|about you|you have|skills (?:and|&) experience)")
REQ_HEAD = re.compile(rf"(?im)^[ \t#*>_-]*{_REQ}\b[ \t*_:-]*")
REQ_WORD = re.compile(rf"(?i)\b{_REQ}\b[ \t*_:-]*")
END_HEAD = re.compile(r"(?im)^[ \t#*>_-]*(?:nice[- ]to[- ]haves?|bonus points|benefits|perks|what we offer|we offer|"
                      r"our offer|compensation|salary|pay range|about us|about the company|about the team|how to apply|"
                      r"why join|the process|interview process|equal opportunity)\b")
SAVED_HEAD = re.compile(r"(?m)^(?:# Job description:.*|- \*\*(?:Source|Fetched):\*\*.*)$")


def plain(text):
    """A posting's text without HTML tags (a line break per block) and without the saved file's head lines."""
    text = str(text or "")
    if re.search(r"(?i)<(?:p|br|li|div|h\d|ul)\b", text):
        text = re.sub(r"(?i)<(?:br|/p|/li|/h\d|/div|li|p|h\d)\b[^>]*>", "\n", text)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return SAVED_HEAD.sub("", text)


def requirement_lines(text, limit=REQ_CHARS):
    """The posting's requirement lines for stage d: the part under its first requirements heading (Requirements,
    Qualifications, Must have, What you bring, Your profile ...) up to the next heading of another kind (Benefits,
    Nice to have, About us ...); else the text after the first such word; else the text's start. At most limit
    characters, cut at a line end. Example: "...\\nRequirements:\\n- 5 years of Rust\\nBenefits\\n- a bike" -> "- 5
    years of Rust"."""
    text = plain(text)
    head = REQ_HEAD.search(text)
    if head:
        end = END_HEAD.search(text, head.end())
        part = text[head.end():end.start() if end else len(text)]
    else:
        word = REQ_WORD.search(text)
        part = text[word.end():] if word else text
    part = re.sub(r"\n[ \t]*(?:\n[ \t]*)+", "\n", part).strip()  # a list's first dash stays
    if len(part) > limit:
        cut = part.rfind("\n", 0, limit)
        part = part[:cut if cut > limit // 2 else limit].rstrip()
    return part


# --- b: the location lines of a posting's own text --------------------------------------------------------------------
LOCATION_LINE = re.compile(r"(?im)^[ \t#*>_-]*(?:job[ \t]+|work[ \t]+|office[ \t]+)?(?:locations?|based[ \t]+in)"
                           r"[ \t*_]*:[ \t*_]*([^\n]{2,120}?)[ \t*_.]*$")


def location_lines(text):
    """The places a posting's text names on its location lines ("Location: Berlin, Germany", "**Locations:**
    Remote, EU"), at most five. Example: "Job location: Rome" -> ["Rome"]."""
    out = []
    for m in LOCATION_LINE.finditer(plain(text)):
        value = " ".join(m.group(1).split())
        if value and value not in out:
            out.append(value)
    return out[:5]


# --- the posting's end date -------------------------------------------------------------------------------------------
ISO_END = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?")
_MON = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
TEXT_END = re.compile(r"(?i)\b(?:apply\s+(?:by|before)|closing\s+date|closes?\s+on|(?:application\s+)?deadline|"
                      r"applications?\s+close[sd]?(?:\s+on)?)\b[^\n\d]{0,30}?"
                      rf"(?:(\d{{4}}-\d{{2}}-\d{{2}})|(\d{{1,2}})(?:st|nd|rd|th)?\s+{_MON},?\s+(\d{{4}})|"
                      rf"{_MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})|(\d{{1,2}})\.(\d{{1,2}})\.(\d{{4}}))")
LD_JSON = re.compile(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>")


def ends_value(raw):
    """An end date as a job keeps it (ends): YYYY-MM-DD, or a date-time with its offset (YYYY-MM-DDTHH:MM:SS+HH:MM);
    a date-time with no offset is its date; a number is a Unix time (seconds, or milliseconds), in UTC. None for
    anything else. Example: "2026-12-15T23:59:00Z" -> "2026-12-15T23:59:00+00:00"; 1765843199 -> a UTC date-time."""
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        try:
            when = datetime.datetime.fromtimestamp(raw / 1000 if raw > 1e11 else raw, datetime.timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
        return when.isoformat(timespec="seconds")
    text = str(raw or "").strip()
    if not ISO_END.fullmatch(text):
        return None
    try:
        when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00").replace(" ", "T", 1))
    except ValueError:
        return None
    if len(text) == 10 or when.tzinfo is None:
        return when.date().isoformat()
    return when.isoformat(timespec="seconds")


def ld_data(page):
    """Each JSON-LD block of a page, parsed: the raw block, else its HTML-unescaped form; a raw line break or tab in a
    string (a hand-built template) is read (strict=False); a block neither form reads is left out. The one reader of
    JSON-LD: ld_ends and fetch_jd.job_posting_ld. Example: '{"description": "line1<LF>line2"}' -> one dict."""
    out = []
    for m in LD_JSON.finditer(page or ""):
        block = m.group(1).strip()
        for raw in (block, html.unescape(block)):
            try:
                out.append(json.loads(raw, strict=False))
                break
            except ValueError:
                continue
    return out


def ld_ends(page):
    """The end date of a page's JSON-LD (validThrough of its JobPosting, ld_data), or None."""
    for data in ld_data(page):
        todo = [data]
        while todo:
            item = todo.pop(0)
            if isinstance(item, dict):
                found = ends_value(item.get("validThrough")) if "validThrough" in item else None
                if found:
                    return found
                todo.extend(item.values())
            elif isinstance(item, list):
                todo.extend(item)
    return None


def text_ends(text):
    """The date a posting's text gives after "apply by", "closing date", "deadline" or "applications close", as
    YYYY-MM-DD, or None. Forms: 2026-12-15, 15 December 2026, December 15, 2026, 15.12.2026. Example: "Closing date:
    15 December 2026" -> "2026-12-15"."""
    m = TEXT_END.search(plain(text))
    if not m:
        return None
    g = m.groups()
    try:
        if g[0]:
            return ends_value(g[0])
        if g[1]:
            day, month, year = int(g[1]), MONTHS.index(g[2][:3].lower()) + 1, int(g[3])
        elif g[4]:
            day, month, year = int(g[5]), MONTHS.index(g[4][:3].lower()) + 1, int(g[6])
        else:
            day, month, year = int(g[7]), int(g[8]), int(g[9])
        return datetime.date(year, month, day).isoformat()
    except ValueError:
        return None


# --- which term found a job -------------------------------------------------------------------------------------------
def term_of(title, words):
    """The first of a row's terms whose words the title holds (trackerlib.title_has), or "". Example: "Senior Go
    Engineer" with terms rust, go -> "go"."""
    from trackerlib import title_has
    return next((w for w in words if title_has(title or "", [w])), "")


# --- the model stages' drops, as track.py sync records them -----------------------------------------------------------
def result_part(result):
    """The cascade part of a workflow's result, in either form (the list of employers ending with its counts, counts:
    true; the counts of a --script run; either inside {"result": ...}), else {}."""
    result = result.get("result", result) if isinstance(result, dict) else result
    if isinstance(result, list):
        result = next((r for r in result if isinstance(r, dict) and r.get("counts") is True), {})
    part = result.get("cascade") if isinstance(result, dict) else None
    return part if isinstance(part, dict) else {}


CHECKS = {"b-model": ("outside your places", "place check"), "c-model": ("not a role you seek", "title check"),
          "d": ("a requirement you do not meet", "requirements check"), "gate": ("a skip", "fitscore gate")}


# The reason of a stage gate drop (workflow_args.py): its check's name.
GATES = ("fitscore gate", "ad stop", "vector gate")


def dropped_of(part):
    """{job id: the skip's sentence} of the drops the workflow returns (its cascade part's drops: {id: {stage, reason,
    why}}), exactly those: nothing is worked out again. Example: {"P1": "a hard gap: domain: load calculations
    (requirements check)"}. The fitscore gate's (stage gate, 0.119.2; workflow_args.py gate) names no kind: its why
    holds the skip's reason and gaps. Example: "a hard gap: stack: swift, ios (fitscore gate)". The vector gate's
    (0.125.0) the same: "a hard gap: lines like ones you lack: Production Terraform (vector gate)", and an ad stop's
    (0.126.0): "a hard gap: the pay it states is far under yours (ad stop)"."""
    out = {}
    drops = part.get("drops") if isinstance(part, dict) else None
    for job_id, d in (drops if isinstance(drops, dict) else {}).items():
        if not isinstance(d, dict) or d.get("stage") not in CHECKS:
            continue
        default, check = CHECKS[d["stage"]]
        if d["stage"] == "gate" and d.get("reason") in GATES:
            check = d["reason"]
        why = " ".join(str(d.get("why") or default).split())[:120]
        kind = "" if d["stage"] == "gate" else f"{str(d.get('reason') or 'hard')[:40]}: "
        out[str(job_id)] = f"a hard gap: {kind}{why} ({check})"
    return out


DROP_KIND = re.compile(r"(?:fit:\s*)?a hard gap: ([a-z][a-z_-]*): ")


def drop_kind(note):
    """The gap kind of a requirements-stage drop, as dropped_of writes its note (the job has no fit record), else "":
    a place or title drop has none. Example: "fit: a hard gap: domain: load calculations (requirements check)" ->
    "domain"."""
    m = DROP_KIND.match(str(note or "").strip())
    return m.group(1) if m and m.group(1) not in ("place", "title", "hard") else ""


def answers_of(part, today):
    """{job id: stage_answers} of the postings that wait (the cascade part's answers): {date, gaps?, must_haves?,
    reader_fit?}, the date the answer's own (a reused one) else today. Example: {"P2": {"date": "2026-12-01", "gaps":
    [], "must_haves": ["Go"]}}."""
    out = {}
    answers = part.get("answers") if isinstance(part, dict) else None
    for job_id, a in (answers if isinstance(answers, dict) else {}).items():
        if not isinstance(a, dict):
            continue
        date = a.get("date") if isinstance(a.get("date"), str) and len(a["date"]) == 10 else ""
        try:
            date = datetime.date.fromisoformat(date).isoformat() if date else today
        except ValueError:
            date = today
        row = {"date": date}
        if isinstance(a.get("gaps"), list):
            row["gaps"] = [g for g in a["gaps"] if isinstance(g, dict)]
            row["must_haves"] = [str(m) for m in a.get("must_haves") or [] if m]
        if a.get("reader_fit") is True:  # 0.97.0: a reader's fit keeps passing the title rules while it waits
            row["reader_fit"] = True
        out[str(job_id)] = row
    return out


# --- the short form of the fit record (stage d) -----------------------------------------------------------------------
def fit_short(env, fit=None):
    """What stage d checks requirements against: the work languages (the fit settings', else the languages the
    master record's skills name), the level (preferences.level), the first year of work (the experience's earliest
    year), the spoken languages (languages) and the must-haves (preferences.must_haves, else the fit settings').
    A part with no value is left out. Example: {"work_languages": ["Rust", "Go"], "since": 2014, "languages":
    ["English"]}."""
    import choices
    fit = choices.fit_settings(env) if fit is None else fit
    record = master(env) or {}
    skills = json.dumps(record.get("skills") or [], ensure_ascii=False)
    work = list(fit.get("work_languages") or []) or [
        name for name, (p, f) in (fit.get("languages") or choices.LANGUAGES).items()
        if re.search(p, skills, re.I if "i" in f else 0)]
    prefs = record.get("preferences") if isinstance(record.get("preferences"), dict) else {}
    years = [y for job in record.get("experience") or [] if isinstance(job, dict)
             for b in job.get("bullets") or [] if isinstance(b, dict)
             for y in b.get("years") or [] if isinstance(y, int)]
    spoken = [x.get("language") if isinstance(x, dict) else x for x in record.get("languages") or []]
    out = {"work_languages": work, "level": prefs.get("level"), "since": min(years) if years else None,
           "languages": [str(x) for x in spoken if x],
           "must_haves": prefs.get("must_haves") or fit.get("must_haves") or []}
    return {k: v for k, v in out.items() if v}


# --- the funnel rows --------------------------------------------------------------------------------------------------
def tally(drops):
    """({reason: n}, {reason: [(id, title), ...]}) of drops [(reason, id, title)], at most EXAMPLES samples a reason."""
    counts, samples = {}, {}
    for reason, job_id, title in drops:
        counts[reason] = counts.get(reason, 0) + 1
        if len(samples.setdefault(reason, [])) < EXAMPLES:
            samples[reason].append((str(job_id), str(title)))
    return counts, samples


def stage_row(stage, n_in, counts, samples, tokens=None, more=None, waits=0):
    """A stage's row (without time, run and session): in, out (in less the drops and waits), dropped by reason, three
    examples from the commonest reason first, tokens where a model ran, more (e: high, waiting, of the postings after
    its in; d: reused) and waiting: waits, the postings of its in that wait for the next run, none dropped (c: a
    LinkedIn remote posting with no text saved)."""
    examples = []
    for reason in sorted(counts, key=lambda r: (-counts[r], r)):
        for job_id, title in samples.get(reason, []):
            if len(examples) < EXAMPLES:
                examples.append({"id": job_id, "title": title[:80], "reason": reason})
    row = {"event": "cascade", "stage": stage, "in": n_in, "out": max(0, n_in - sum(counts.values()) - waits),
           "dropped": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))), "examples": examples}
    if tokens is not None:
        row["tokens"] = tokens
    row.update(more or {})
    if waits:
        row["waiting"] = waits
    return row


def log_stage(env, stage, n_in, counts, samples, tokens=None, more=None, waits=0):
    """The stage's row in the usage log, only while a run is open (once a stage a run: a second is not written), and
    the problem row of a stage a to d that drops more than SHARE of more than MANY postings for one reason. Returns
    the row, or None when no run is open or the stage has its row already."""
    import variants
    rows = variants.usage_rows(env)[1]
    start = variants.open_run(rows)
    if start is None or stage_rows(rows, start.get("time")).get(stage):
        return None
    row = dict({"time": datetime.datetime.now().replace(microsecond=0).isoformat(), "run": start.get("time")},
               **stage_row(stage, n_in, counts, samples, tokens, more, waits))
    if start.get("session"):
        row["session"] = start["session"]
    variants.append_row(env, row)
    top = max(counts, key=lambda r: (counts[r], r), default="")
    if stage in PROBLEM_STAGES and n_in > MANY and top and counts[top] > SHARE * n_in:
        shown = "; ".join(f"{i} {t[:40]}" for i, t in samples.get(top, [])[:EXAMPLES])
        variants.note(env, "cascade", f"stage {stage} dropped {counts[top]} of {n_in} for one reason: {top} "
                      f"(examples: {shown})", f"check the {stage} rule's reason on these examples",
                      key=f"cascade: {stage} {top}")
    return row


def stage_rows(rows, run_start):
    """{stage: row} of the cascade rows of the run started at run_start (its last row a stage)."""
    out = {}
    for r in rows:
        if r.get("event") == "cascade" and r.get("run") == run_start and r.get("stage") in STAGES:
            out[r["stage"]] = r
    return out


def line(by_stage):
    """The run report's line of {stage: row}, the stages in order, those with a row only; "" with none. Example:
    "cascade: a 412>190 | b 190>120 | c 120>45 | d 45>18 | e 18>6 (2 high)"."""
    parts = []
    for stage in STAGES:
        r = by_stage.get(stage)
        if not r:
            continue
        part = f"{stage} {r.get('in', 0)}>{r.get('out', 0)}"
        if stage == "e":
            extra = [f"{r.get('high', 0)} high"] + ([f"{r['waiting']} wait"] if r.get("waiting") else [])
            part += f" ({'; '.join(extra)})"
        elif r.get("waiting"):
            part += f" ({r['waiting']} wait)"
        parts.append(part)
    return "cascade: " + " | ".join(parts) if parts else ""


def run_line(env, run_start):
    """line() of the run started at run_start, from the usage log."""
    import variants
    return line(stage_rows(variants.usage_rows(env)[1], run_start))


def tokens_since(env, since, session=""):
    """{stage: W} of the model stages' agents (KINDS) whose messages are from since on (a run's start, local time),
    as token_report.py weighs them; {} when the transcripts folder is not there. session: the run's session id (its
    transcript's name), whose agents alone count (0.101.0: another session's fitters were counted too); without it
    every session's. Example: <projects_dir>/<session>/subagents/agent-1.meta.json."""
    import token_report as tr
    folder = tr.projects_dir(env)
    of_kind = {kind: stage for stage, kind in KINDS.items()}
    try:
        start = datetime.datetime.fromisoformat(str(since)[:19])
    except ValueError:
        return {}
    out = {}
    for meta in glob.glob(os.path.join(folder, "*", "subagents", "**", "agent-*.meta.json"), recursive=True) \
            if os.path.isdir(folder) else []:
        if session and os.path.relpath(meta, folder).split(os.sep)[0] != session:
            continue
        try:
            with open(meta, encoding="utf-8-sig") as fh:
                stage = of_kind.get(json.load(fh).get("agentType"))
            if stage:
                for t, model, usage in tr.messages(meta[:-10] + ".jsonl"):
                    when = tr.local(t) if t else None
                    if when and when >= start:
                        out[stage] = out.get(stage, 0) + tr.weight(usage, model)
        except (OSError, ValueError):
            continue
    return {k: round(v) for k, v in out.items()}


def log_workflow(env, stages, session=""):
    """The model stages' rows (b-model, c-model, d, e) of a workflow's counts (its cascade part: {stage: {in, dropped:
    {reason: n}, examples: {reason: [[id, title], ...]}, high, waiting}}), with each stage's tokens since the run's
    start (session: that session's agents alone, tokens_since). Returns the stages logged."""
    import variants
    start = variants.open_run(variants.usage_rows(env)[1])
    if start is None or not isinstance(stages, dict):
        return []
    tokens = tokens_since(env, start.get("time"), session)
    done = []
    for stage in STAGES[3:]:
        part = stages.get(stage)
        if not isinstance(part, dict) or not isinstance(part.get("in"), int):
            continue
        counts = {str(k): v for k, v in (part.get("dropped") or {}).items() if isinstance(v, int) and v > 0}
        samples = {str(k): [(str(x[0]), str(x[1])) for x in v if isinstance(x, list) and len(x) == 2]
                   for k, v in (part.get("examples") or {}).items() if isinstance(v, list)}
        keys = ("high", "waiting") if stage == "e" else ("reused",) if stage == "d" else ()
        more = {k: part[k] for k in keys if isinstance(part.get(k), int)}
        tok = tokens.get(stage, 0) if stage in KINDS else None
        if log_stage(env, stage, part["in"], counts, samples, tok, more):
            done.append(stage)
    return done
