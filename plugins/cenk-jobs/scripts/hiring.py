"""What came of each sent job, from every store (0.110.0): the one reader of outcomes for every count of them
(evaluate.py, track.py replies, feedback.py silent, usage.py; the fit bench). Seen 18 Dec 2026: counts that missed
the jobs a sweep archived, and hiring steps kept only as step folders.

The jobs are the store's "all": the live rows and the archived ones (records.py archive). A job is sent when its
status is submitted, it has an applied date, or it has a PIPELINE entry of its own. Its steps are its PIPELINE
entry's (its own, or the one its same_as names) and the step folders of its application folder:
build_app_folders.py names them "NN <date> <name>" by the step's number, and one made by hand may have no date
("NN <name>"). A folder numbered past the entry's steps is a step the entry lacks; one of a step's number is that
step. Example: no step in the entry, the folders "01 2026-11-20 Screening call" and "02 Interview" -> 2 steps, both
only in folders.

Its label, the first that holds:
- accepted: a step from either source, or the stage approved: the employer took the CV, whatever came after (a
  rejection, or the person's own withdrawal: "withdrawn after a step");
- rejected: the stage rejected;
- withdrawn: the person's own no (the stage declined: track.py outcome withdrawn or declined) with no step: no
  employer's answer, so neither accepted, rejected nor no answer;
- closed: the role closed or was filled, with no step;
- other: a stage the records do not know (records.py check names it), with no step: an answer of no known kind;
- no answer: trackerlib.no_answer; waiting: the rest.
Depth, how far it went: 0 no step; 1 a step no person takes part in (test, task, ai-interview, other), only
cancelled or not held ones, or the stage approved alone; 2 a call; 3 an interview; 4 two interviews or more; 5 an
offer.
"""
import collections
import os
import re

import appview as av
import fetch_jd
import trackerlib as tl

LABELS = ("accepted", "rejected", "withdrawn", "closed", "other", "no answer", "waiting")
PERSON = ("call", "interview", "task", "offer")  # the step kinds a person takes part in ("by a person")
STEP_FOLDER = re.compile(r"^(\d{2})\s+(?:(\d{4}-\d{2}-\d{2})\s+)?(\S.*)$")
Came = collections.namedtuple("Came", "label depth by_person steps folder_only withdrawn dates")


def sent(job, pipeline):
    """True for a sent job: submitted, an applied date, or a PIPELINE entry of its own."""
    return bool(tl.is_sent(job.get("status")) or job.get("applied")
                or isinstance((pipeline or {}).get(job.get("id")), dict))


def folder_steps(env, job, layout, scanned):
    """The step folders of a job's application folder: [(number, date or "", name)] by name; [] with no folder or no
    APPLICATIONS_DIR. scanned: one dict for a whole count (fetch_jd.folder_for reads the folders' index once); a
    folder it cannot list adds 1 to its "unreadable", which the count names. Example: "01 2026-11-20 Screening call"
    -> (1, "2026-11-20", "Screening call")."""
    if not env.get("APPLICATIONS_DIR") or not job.get("id"):
        return []
    root = env.path("APPLICATIONS_DIR")
    folder = fetch_jd.folder_for(root, str(job["id"]), scanned, av.fixed(root, job, layout))
    try:
        names = sorted(os.listdir(folder)) if folder else []
    except OSError:
        scanned["unreadable"] = scanned.get("unreadable", 0) + 1
        return []
    out = []
    for name in names:
        m = STEP_FOLDER.match(name)
        if m and os.path.isdir(os.path.join(folder, name)):
            out.append((int(m.group(1)), m.group(2) or "", m.group(3).strip()))
    return out


def came(job, entry, today, folders=()):
    """The Came of a sent job: label, depth, whether a person took part, its steps, those only in folders, whether
    the person withdrew after a step, and the steps' dates (sorted; a step with none left out). entry: its PIPELINE
    entry (trackerlib.pipeline_entry); folders: folder_steps; today: YYYY-MM-DD. Example: no step in the entry, the
    folders "01 2026-11-20 Screening call" and "02 Interview" -> accepted, depth 3, a person, 2 steps, 2 only in
    folders, not withdrawn, ["2026-11-20"]."""
    entry = entry if isinstance(entry, dict) else {}
    steps = [s for s in entry.get("steps") or [] if isinstance(s, dict)]
    kinds = {n: (s.get("kind") or tl.step_kind_of(s.get("name")), bool(s.get("cancelled") or s.get("not_held")))
             for n, s in enumerate(steps, 1)}
    extra = {n: (tl.step_kind_of(name), False) for n, _, name in folders if n > len(steps)}
    kinds.update(extra)
    dates = sorted([str(s.get("date") or "")[:10] for s in steps] + [when for n, when, _ in folders if n in extra])
    stage = entry.get("stage")
    if kinds or stage == "approved":
        held = [kind for kind, off in kinds.values() if not off]
        interviews = held.count("interview")
        depth = 5 if "offer" in held else 4 if interviews >= 2 else 3 if interviews else 2 if "call" in held else 1
        return Came("accepted", depth, any(kind in PERSON for kind, _ in kinds.values()), len(kinds), len(extra),
                    stage == "declined", [d for d in dates if tl.ISO_DATE.fullmatch(d)])
    label = {"rejected": "rejected", "declined": "withdrawn", "closed": "closed"}.get(stage)
    if not label and (stage or "pending") not in tl.WAITING_STAGE:
        label = "other"
    if not label:
        label = "no answer" if tl.no_answer(job, entry, today) else "waiting"
    return Came(label, 0, False, 0, 0, False, [])


def of(env, layout, job, pipeline, today, scanned):
    """The Came of a job of the store, None when it was not sent. pipeline: the store's pipeline("all")."""
    if not sent(job, pipeline):
        return None
    folders = folder_steps(env, job, layout, scanned)
    return came(job, tl.pipeline_entry(pipeline, job.get("id")), today, folders)


def sources(rows, archived):
    """One line on where the accepted jobs' steps came from. rows: [(job, Came)] of the sent jobs; archived: the
    archived jobs' ids. Example: "accepted 12: archived 5, steps only in step folders 2 (3 folders), withdrawn after
    a step 1"."""
    got = [(job, c) for job, c in rows if c.label == "accepted"]
    only = sum(1 for _, c in got if c.folder_only and c.folder_only == c.steps)
    return (f"accepted {len(got)}: archived {sum(str(job.get('id')) in archived for job, _ in got)}, steps only in "
            f"step folders {only} ({sum(c.folder_only for _, c in got)} folders), withdrawn after a step "
            f"{sum(c.withdrawn for _, c in got)}")
