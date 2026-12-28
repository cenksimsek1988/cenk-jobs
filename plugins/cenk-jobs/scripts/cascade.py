"""What the search reads of a posting without a model: the plugin's own title rule (discipline_out), an ad's
requirement and location lines, its end date (JSON-LD or text), and the funnel rows of its stages in the usage log.

a  the employers the records exclude
b  the place: the source's places first, then the posting's own text
c  the title: the person's title rules, then discipline_out for a software profile
A library of collect_postings.py, fetch_jd.py, offers.py and searchterms.py; screen.py does what comes after.
"""
import datetime
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STAGES = ("a", "b", "c")
PERSON = "person"  # found_by of a link the person sent (track.py add ... found_by=person)
REQ_CHARS = 1500
SHARE, MANY = 0.8, 50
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
    """Whether the person's work is software: their fit settings name a language they work in."""
    import grade

    return bool(grade.work_languages(env))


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


# --- which kind of gap a requirements check named ---
DROP_KIND = re.compile(r"(?:fit:\s*)?a hard gap: ([a-z][a-z_-]*): ")


def drop_kind(note):
    """The gap kind of a requirements-stage drop, as dropped_of writes its note (the job has no fit record), else "":
    a place or title drop has none. Example: "fit: a hard gap: domain: load calculations (requirements check)" ->
    "domain"."""
    m = DROP_KIND.match(str(note or "").strip())
    return m.group(1) if m and m.group(1) not in ("place", "title", "hard") else ""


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
    examples from the commonest reason first, tokens where a model ran, more, and waiting: waits, the postings that wait
    for the next run, none dropped (c: a LinkedIn remote posting with no text saved)."""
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
    the problem row of a stage that drops more than SHARE of more than MANY postings for one reason. Returns
    the row, or None when no run is open or the stage has its row already."""
    import runlog
    rows = runlog.rows(env)
    start = runlog.open_run(rows)
    if start is None or stage_rows(rows, start.get("time")).get(stage):
        return None
    row = dict({"time": datetime.datetime.now().replace(microsecond=0).isoformat(), "run": start.get("time")},
               **stage_row(stage, n_in, counts, samples, tokens, more, waits))
    if start.get("session"):
        row["session"] = start["session"]
    runlog.append(env, row)
    top = max(counts, key=lambda r: (counts[r], r), default="")
    if n_in > MANY and top and counts[top] > SHARE * n_in:
        shown = "; ".join(f"{i} {t[:40]}" for i, t in samples.get(top, [])[:EXAMPLES])
        runlog.note(env, "cascade", f"stage {stage} dropped {counts[top]} of {n_in} for one reason: {top} "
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
    "cascade: a 412>190 | b 190>120 | c 120>45"."""
    parts = []
    for stage in STAGES:
        r = by_stage.get(stage)
        if not r:
            continue
        part = f"{stage} {r.get('in', 0)}>{r.get('out', 0)}"
        if r.get("waiting"):
            part += f" ({r['waiting']} wait)"
        parts.append(part)
    return "cascade: " + " | ".join(parts) if parts else ""
