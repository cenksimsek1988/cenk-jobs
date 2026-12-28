"""Every command of every plugin script, run on bad input (0.83.0): the table of commands, the checks over it, and
the greps over scripts/.

    python -I tests/commands.py <check> <made-up home, old layout> <work folder> [old|new]

checks:
  table     every script with a __main__ has a row, and every command its --help lists
  skips     the number of skip rows and their scripts (the table check's name line counts them)
  files     each command, each file it reads: missing, 0 bytes, cut, a BOM, a byte that is no UTF-8, a list where an
            object is (or the other way), null at the top
  args      each command: no argument, its last argument dropped, a flag as the last word (--env too), --help, a
            word where a number or a date is, a path that does not exist
  console   each command that prints, its stdout and stderr in cp1252 and stdin a pipe, on records whose names and
            titles hold letters outside cp1252: the UTF-8 run's exit code and records
  writers   one writer of each record kind, two processes at once, 10 rounds
  greps     scripts/: a write outside the two helpers, utf-8 where a person may have edited, json.load unguarded, a
            script that prints with no reconfigure
A failing case is one line, "<script> <command> | <case> | <what was wrong>", 40 at most, then the count.

A row: s the script, c its command word ("" for none), a the arguments (with the command word), r the files it reads
(an env key of a record, or a path under the home; TRACKER reads jobs.json on the new layout, PIPELINE nothing), w it
writes a record, p it prints; n the place in a of a number or a date, f of a path it reads, v of a flag that takes a
value, d of the argument the "last dropped" case drops (None: it needs none); x the exit code of its own call on the
made-up home (not 0: the reason in a comment), or {layout: code} (old, new; 0 when not named); pre the calls that make
its state first; old: the old layout only;
stdin what it reads there; skip the reason it is left out. "{H}" in an argument is the case's home, "{W}" a folder
of its own. A new command of a script is a new row: the table check fails without one.

The audit (AUDIT, on each row's own call) fails a row that reads a file of the home it does not list. Its limits: a
script the command starts (a child: searches.py due --json under collect_postings.py and linkedin.py, variants.py and
career_view.py under workflow_args.py, workflow_args.py under tune.py fit, records.py's run_script) is not under the
hook, so the row lists the child's reads by hand; a file not there at the end of the call (a tmp, one it removed) is
dropped; an open of a path that is no str (a file descriptor) is skipped.

Safety: every case runs a copy of the plugin's folder, on a copy of a made-up home inside the work folder, from a
folder of its own there. Every case's environment names that copy's job-search.env in JOB_SEARCH_ENV, never unset
or empty, so jsenv never walks up to another job-search.env: a call with no --env (the wrong-argument cases) reads
the copy's; CENK_HOME, CLAUDE_CONFIG_DIR, HOME, USERPROFILE, TEMP, TMP, APPDATA, LOCALAPPDATA and
CLAUDE_PROJECT_DIR name folders inside the case's own folder.
Web proxies name a closed local port: a script that fetches by mistake gets a refusal, never a site.
"""
import codecs
import concurrent.futures
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runguard  # noqa: E402  (0.123.0: how many children a pool runs at once)

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(HERE, "..", "plugins", "cenk-jobs"))
SCRIPTS = os.path.join(PLUGIN, "scripts")
TODAY = datetime.date.today()
SOON = (TODAY + datetime.timedelta(days=3)).isoformat()
PAST = (TODAY - datetime.timedelta(days=2)).isoformat()
DEAD = "http://127.0.0.1:9"  # a closed port: a fetch is refused at once
QID = "q-which-city-first"  # the seeded question's id (questions.py: "q-" and its text's slug)


def R(s, a=(), r=(), w=False, p=True, n=None, f=None, v=None, d="last", x=0, pre=(), old=False, stdin="", skip="",
      c=None, e=True, bare=True, owner="", goes_on=None, why="", late=None):
    """A row (see the module doc). e: the script takes --env (fx.py takes none); bare: the command with no argument is
    a wrong call (False: its arguments are all optional, or the owner keeps what it does with none); owner: a wrong
    call the script takes, kept for the owner to decide (its case is avoided: d or bare), in one line; goes_on:
    {read token: why the command ends 0 on that file broken and says nothing of it, by design}; why: why its own call ends other than 0 on
    the made-up home; late: {read token: why the command writes, names the fault in a FAILED line and ends 1 on that
    file missing or broken, by design}. pre: script calls, or ("@write", <path under the home>, <text>) for a file a call needs."""
    a = list(a)
    word = c if c is not None else (a[0] if a and re.fullmatch(r"[a-z][a-z0-9-]*", a[0]) else "")
    if d == "last":
        d = len(a) - 1 if len(a) > (1 if word else 0) else None
    return {"s": s, "c": word, "a": a, "r": list(r), "w": w, "p": p, "n": n, "f": f, "v": v, "d": d, "x": x,
            "pre": [list(p) for p in pre], "old": old, "stdin": stdin, "skip": skip, "e": e, "bare": bare,
            "owner": owner, "goes_on": goes_on or {}, "why": why, "late": late or {}}


T, P, L, Q, SE, EC, SR, CL, MR, UL = ("TRACKER", "PIPELINE", "LOGINS", "QUESTIONS", "SESSIONS", "EMPLOYER_CHECKS",
                                      "SEARCHES", "CHANGES_LOG", "MASTER_RECORD", "apply/usage-log.jsonl")
IX = "job-applications/index.json"
AF = "job-applications/"  # 0.106.0: fetch_jd.kept_text reads a job's application folder (index, overview.md, its text)
OF = "OFFERS"  # 0.102.0: the offer check's file
REC = (T, P)
START = ("run.py", "start", "local_r1", "by-hand")
RR_ROW = ("searches.py", "add", "RR Italy", "java engineer, principal engineer", "source=remoterocketship",
          "board=italy")  # search 2 of the made-up home (0.88.0)
TUNE = ("tune.py", "start")
# A tune run on the made-up home: started, its round 1 one candidate of one feed row, read offline (no answer cached:
# the row is "not read", the pool empty) into pool-1.jsonl and cands-1.json.
TR = "apply/tune/{DATE}"
ROUND = ("@write", f"{TR}/round-1.json",
         json.dumps({"candidates": [{"name": "a", "rows": [{"source": "remotive", "query": "java engineer"}]}]}))
ROUNDED = [TUNE, ROUND, ("tune.py", "round", "1", "--offline")]
RUN = (f"{TR}/run.json",)
POOL = (f"{TR}/pool-1.jsonl", f"{TR}/cands-1.json")
TUNE_READS = ("TRACKER", "EMPLOYER_CHECKS", "MASTER_RECORD", "apply/search-rules.json")  # read by every round

ROWS = [
    # --- track.py ---
    R("track.py", ["add", "J9", "Zeta Labs", "Platform Engineer", "https://example.com/j9"], REC + (CL,), w=True),
    R("track.py", ["add", "--file", "{H}/in/search.json"], REC + (CL, "in/search.json"), w=True, f=2),
    # 0.89.0: a link the person sent (found_by=person), the term that found a job, the posting's end date (a word
    # for it is refused); a dropped link is the row above's case. On an event (closed) a word for ends is left out
    # with one line, as a word for a date key is: no n there.
    R("track.py", ["add", "J8", "Zeta Labs", "Data Engineer", "https://example.com/j8", "found_by=person",
                   "found_term=data engineer", "ends=2026-12-31"], REC + (CL,), w=True, d=None, n=7),
    R("track.py", ["set", "J3", "closed", "posting gone", "ends=2026-12-31T23:59:00+01:00"], (T, CL), w=True, d=None),
    R("track.py", ["role", "J1", "Lead Engineer"], (T, CL), w=True),
    # 0.88.0: the owner's answers of 2 Dec: set, brief, sync, logins.py set, sessions.py order and statusline.py with
    # their optional part left out do as before, their usage lines say so (the 0.88.0 section pins each); employer.py
    # check, searches.py done and seen are refused without it; sent with no letter= is a problem row.
    R("track.py", ["set", "J3", "closed", "posting gone"], (T, CL), w=True, d=2),  # no note: ends 0, writes
    R("track.py", ["set", "--file", "{H}/in/set.tsv"], (T, CL, "in/set.tsv"), w=True, f=2),
    R("track.py", ["sent", "J1", "cv=Backend", "letter=none"], (T, CL, OF), w=True, d=1),
    R("track.py", ["sent", "J1", "cv=Backend"], (T, CL, UL, OF), w=True, d=1),  # no letter=: sent, a problem row or line
    R("track.py", ["signed-in", "Workday"], (T, L, CL), w=True),
    R("track.py", ["end", "J3", "repost", "J1"], (T, CL), w=True, d=2),
    R("track.py", ["end", "--file", "{H}/in/end.tsv"], (T, CL, "in/end.tsv"), w=True, f=2),
    R("track.py", ["todo", "J1", "add", "task", "Call Acme"], (T, CL), w=True),
    R("track.py", ["todo", "J1", "done", "1"], (T, CL), w=True, n=3),
    R("track.py", ["todo", "J1", "list"], (T,)),
    R("track.py", ["wait", "J3", "needs-person", "a phone number"], (T, CL), w=True),
    R("track.py", ["wait", "J3", "needs-person", "a phone number", f"question={QID}"], (T, CL), w=True, d=2),
    R("track.py", ["step", "J1", "add", "name=Interview", f"date={SOON}"], REC + (CL,), w=True, n=4),
    R("track.py", ["step", "J1", "done", "1"], REC + (CL,), w=True, n=3),
    R("track.py", ["step", "J1", "set", "1", "time=10:00"], REC + (CL,), w=True, n=3),
    # 0.88.0: not held, answered by a channel, a key taken out, a step with no date yet, its calendar event
    R("track.py", ["step", "J1", "not-held", "1"], REC + (CL,), w=True, n=3),
    R("track.py", ["step", "J1", "answered", "1", "link"], REC + (CL,), w=True, n=3),
    R("track.py", ["step", "J1", "set", "1", "how="], REC + (CL,), w=True, n=3),
    R("track.py", ["step", "J1", "add", "name=Interview", "proposed=yes"], REC + (CL,), w=True),
    R("track.py", ["step", "J1", "set", "1", "event=evt1"], REC + (CL,), w=True, n=3),
    R("track.py", ["outcome", "J1", "rejected", PAST], REC + (CL,), w=True, n=3),
    R("track.py", ["received", "J1", PAST], REC + (CL,), w=True, n=2),  # 0.86.0; J1 has a step: in PIPELINE
    R("track.py", ["no-answer", "--apply"], REC, w=True, d=None, bare=False),  # 0.86.0: no sent job moves here
    R("track.py", ["ends", "--apply"], REC + (Q,), w=True, d=None, bare=False),  # 0.89.0: no job here ends
    R("track.py", ["show", "J1"], (T,)),
    R("track.py", ["get", "J1", "status"], REC + (L, Q)),
    R("track.py", ["queue"], REC + (L, Q, EC)),
    # no id: the filling settings, ends 0; 0.97.0: the master record's years line
    R("track.py", ["brief", "J1", "--out", "{W}"], REC + (MR, EC, OF, CL), w=True, v=2, bare=False),
    R("track.py", ["reopen"], (T, MR)),
    R("track.py", ["regrade"], REC + (MR,)),
    R("track.py", ["list"], (T,), bare=False),
    R("track.py", ["list", "--employer", "Acme Corp"], REC + (L, Q), v=1, bare=False),
    R("track.py", ["summary"], (T,)),
    R("track.py", ["replies"], REC + (AF,)),  # 0.110.0: hiring.py reads the step folders
    R("track.py", ["sync", "{H}/in/journal.jsonl"], (T, CL, EC, MR, "in/journal.jsonl"), w=True, f=1,
      bare=False),  # no journal: the overrides applied, the queue printed again, ends 0
    R("track.py", ["split"], (T,), old=True),
    # --- records.py ---
    R("records.py", ["show", "J1"], REC + (L, Q, "job-applications/")),
    R("records.py", ["q", "waiting"], REC + (L, Q)),
    R("records.py", ["q", "employer", "Acme Corp"], REC + (L, Q, EC)),
    R("records.py", ["state"], REC + (L, Q, SE)),
    R("records.py", ["apply", "{H}/in/apply.txt", "--check"], REC + (L, Q, "in/apply.txt"), f=1, d=1,
      goes_on={"in/apply.txt": "a file with no line holds nothing to apply: checked 0, refused 0"}),
    R("records.py", ["check"], REC + (L, Q, SE, EC, SR, OF)),
    R("records.py", ["archive"], (T, CL), w=True),
    R("records.py", ["datamap"], (T,), x=2,
      why="jobs.json is version 1 (or absent on the old layout) on the made-up home: one line, nothing read further"),
    # normalize_records.py (0.120.0): jobs.json version 1 to 2 and back; the old layout has no jobs.json: one line
    R("normalize_records.py", ["plan"], (T,), x={"old": 1}, why="the old layout holds no jobs.json: one line"),
    R("normalize_records.py", ["plan", "--out", "{W}/v2"], (T,), v=1, x={"old": 1},
      why="the old layout holds no jobs.json: one line"),
    R("normalize_records.py", ["apply"], (T, CL), w=True, x={"old": 1},
      why="the old layout holds no jobs.json: one line, nothing written"),
    R("normalize_records.py", ["back"], (T, CL), w=True, x={"old": 1},
      why="the old layout holds no jobs.json: one line; on the new, version 1: nothing to do"),
    R("normalize_records.py", ["done"], (T,), w=True, x={"old": 1, "new": 1},
      why="jobs.json is version 1 on the made-up home: one line, nothing removed"),
    R("records.py", ["reopen", "J2"], (T,), w=True),
    R("records.py", ["prep", "J3", "keep"], (T,), w=True, x=1,
      why="the old layout holds no prep files; on the new, J3's row names none: one line each, nothing written"),
    # --- questions.py ---
    R("questions.py", ["add", "general", "Which team first?"], REC + (Q, CL), w=True),
    # 0.88.0: a task item, the person's to do with its page; link= dropped is refused
    R("questions.py", ["add", "task", "Sign in to Acme Careers", "link=https://example.com/acme", "kind=sign-in",
                       "job=J1"], REC + (Q, CL), w=True, d=3),
    R("questions.py", ["list"], (Q,)),
    R("questions.py", ["build", "{W}"], REC + (Q, EC, CL), w=True),
    R("questions.py", ["record", "{H}/in/answers"], (T, Q, MR, "in/answers/answers/" + QID + ".json"), w=True, f=1),
    R("questions.py", ["answer", QID, "Rome"], (T, Q, MR, CL), w=True),
    R("questions.py", ["note", QID, "asked twice"], (Q, CL), w=True),
    # 0.94.0: a draft's hash (it reads only the file: any text is a draft) and a draft task closed
    R("questions.py", ["sha", "{H}/in/search.json"], ("in/search.json",), f=1,
      goes_on={"in/search.json": "any text is a draft: its hash, whatever the file holds"}),
    R("questions.py", ["close", "t-acme-asks-for-slots", "read"], (Q, CL), w=True,
      pre=[("questions.py", "add", "task", "Acme asks for slots", "link=https://example.com/acme", "kind=draft",
            "mail=18c2b")]),
    # --- logins.py ---
    R("logins.py", ["sync"], REC + (L, EC, CL), w=True),
    R("logins.py", ["set", "Workday", "signed-in", "account made"], (L, CL), w=True, d=2),  # no note: ends 0
    R("logins.py", ["seen", "gmail"], (L, CL), w=True),
    R("logins.py", ["show"], (L,)),
    R("logins.py", ["daily"], (L,)),  # 0.99.0: the daily sign-in check's rows; writes nothing
    R("logins.py", ["daily-done", "Workday=in"], (L, CL), w=True),  # 0.99.0
    R("logins.py", ["remove", "Workday"], (T, L, CL), w=True),
    # --- sessions.py ---
    R("sessions.py", ["sync", "{H}/in/sessions.json"], (SE, CL, "in/sessions.json"), w=True, f=1,
      goes_on={"in/sessions.json": "the app's list as it came: one with no session drops none (each row stays, named so)"}),
    R("sessions.py", ["add", "local_s9", "name=globex"], (SE, CL), w=True),
    R("sessions.py", ["drop", "local_s1"], (SE, CL), w=True),
    R("sessions.py", ["stale-handoffs"], (SE,)),
    R("sessions.py", ["set", "local_s1", "state=you"], (SE, CL), w=True),
    R("sessions.py", ["order", "auto"], (SE,), w=True, bare=False),  # no argument: the order printed, ends 0
    R("sessions.py", ["show"], REC + (SE,)),
    R("sessions.py", ["role", "mail"], (SE,), pre=[("sessions.py", "set", "local_s1", "role=mail")]),  # 0.94.0
    R("sessions.py", ["lock", "local_c1"], (), w=True),
    R("sessions.py", ["unlock", "local_c1"], (), pre=[("sessions.py", "lock", "local_c1")]),
    # --- employer.py ---
    R("employer.py", ["check", "Acme Corp"], (EC,)),  # no name: refused (0.88.0)
    R("employer.py", ["check", "--file", "{H}/in/search.json", "--brief"], (EC, "in/search.json"), f=2, d=2,
      bare=False),
    R("employer.py", ["own", "Beta Ltd", "defence", "none"], (EC, CL), w=True),
    R("employer.py", ["recheck-running"], REC + (EC,)),
    R("employer.py", ["rules"], ()),
    R("employer.py", ["shared-update", "--from", "{H}/in/blacklist.json"], (EC, "in/blacklist.json"), f=2, v=1,
      bare=False),
    R("employer.py", ["alias", "Acme Corp", "Acme"], (EC,), w=True),
    R("employer.py", ["split"], (EC,)),
    R("employer.py", ["record", "Gamma Inc", "defence", "clear", "source=https://example.com/g"], (EC, CL), w=True,
      d=3),
    R("employer.py", ["outgoing", "--out", "{W}/outgoing.json"], (EC,), v=1, bare=False),
    R("employer.py", ["environment", "Acme Corp", "reviews=12", "rating=3.5", "source=https://example.com/r"],
      (EC, CL), w=True, n=2),
    R("employer.py", ["decide", "Gamma Inc", "allow"], (T, EC, CL), w=True),
    R("employer.py", ["limit", "Acme Corp", "2"], (T, EC, CL), w=True, n=2),
    R("employer.py", ["one-verdict"], (T, EC), x={"old": 1},
      why="the old layout: one line (migrate it first), nothing written; on the new, the dry run"),
    R("employer.py", ["checks-home"], (T, EC)),
    R("employer.py", ["repair-clear"], (EC,)),
    R("employer.py", ["import-tracker"], (T, EC, CL), w=True, old=True),
    R("employer.py", ["merge", "--into", "{H}/in/merged.json", "{H}/in/report.json"], ("in/report.json",), f=3),
    # --- searches.py ---
    R("searches.py", ["add", "Globex Board", "java engineer", "alert=no"], (SR, CL), w=True),
    R("searches.py", ["import", "{H}/in/search-profile.json"], (SR, CL, "in/search-profile.json"), w=True, f=1),
    R("searches.py", ["rates"], (SR, T)),
    R("searches.py", ["list"], (SR,)),
    R("searches.py", ["due"], (SR, MR, "apply/searches-due.json")),
    R("searches.py", ["scope-ok", "1"], (SR, CL), w=True),
    R("searches.py", ["query", "1", "java developer"], (SR, CL), w=True),
    R("searches.py", ["sites"], (SR, T)),
    R("searches.py", ["fail", "1", "403"], (SR, CL), w=True),
    R("searches.py", ["every", "1", "7"], (SR, CL), w=True, n=2),
    R("searches.py", ["hold", "jobicy", "refuses"], (SR, CL), w=True),
    R("searches.py", ["release", "jobicy"], (SR,), w=True),
    R("searches.py", ["discover", "--file", "{H}/in/links.txt"], (SR, "in/links.txt"), f=2,
      goes_on={"in/links.txt": "a file of links with no link finds no board: its counts say 0"}),
    R("searches.py", ["suggest", "--from", "{H}/in/src"], (SR, T, MR), f=2, v=1, bare=False),
    R("searches.py", ["rules"], (SR, "apply/search-rules.json")),
    R("searches.py", ["mail-query"], (SR, L), bare=False),  # 0.98.0: LOGINS not read is one stderr line, exit 0
    R("searches.py", ["mail-done", "2026-12-14"], (SR, CL), w=True, n=1),  # 0.99.0: the last check's day
    R("searches.py", ["done", "1", "found=2"], (SR, CL), w=True),  # no found=: refused (0.88.0)
    R("searches.py", ["owe", "1", f"{SOON}T10:00"], (SR, CL), w=True, n=2),
    R("searches.py", ["set", "1", "geo=103350119"], (SR,), x=1,  # 0.88.0
      why="row 1 of the made-up home is an agent row, no LinkedIn search: one line, nothing written"),
    R("searches.py", ["seen", "https://example.com/j1"], (SR, T)),  # no link: refused (0.88.0)
    # 0.88.0: a Remote Rocketship title with no page, counted a run; held after two runs; released
    R("searches.py", ["no-page", "2", "2026-12-01T19:00:00", "principal engineer"], (SR, CL), w=True, n=2, d=1,
      pre=[RR_ROW]),
    R("searches.py", ["release", "2", "principal engineer"], (SR, CL), w=True,
      pre=[RR_ROW, ("searches.py", "no-page", "2", "2026-12-01T19:00:00", "principal engineer"),
           ("searches.py", "no-page", "2", "2026-12-02T19:00:00", "principal engineer")]),
    # 0.89.0: a row's terms with their state, the generator (the made-up record gives the skill java alone: a board's
    # title word, no role term), what each term found, refine and its title rules (0.105.0: proposed, learned, declined)
    R("searches.py", ["terms", "1"], (SR,)),
    R("searches.py", ["terms", "1", "add", "rust engineer"], (SR, CL), w=True),
    R("searches.py", ["terms", "1", "remove", "java engineer"], (SR, CL), w=True,  # not the row's last term
      pre=[("searches.py", "terms", "1", "add", "rust engineer")]),
    R("searches.py", ["terms", "1", "retire", "java engineer", "reason=no fit"], (SR, CL), w=True,
      pre=[("searches.py", "terms", "1", "add", "rust engineer")]),
    R("searches.py", ["terms", "1", "--generate"], (SR, MR), d=1),
    R("searches.py", ["terms", "--all", "--generate", "--apply"], (SR, MR, CL), w=True, d=1),
    R("searches.py", ["add", "Globex Board", "--generated", "source=greenhouse", "board=globex"], (SR, MR, CL), w=True),
    R("searches.py", ["rates", "--terms", "1"], (SR, T), d=None, bare=False),
    R("searches.py", ["refine"], (SR, T, MR, "apply/search-rules.json"), bare=False),
    R("searches.py", ["refine", "--apply"], (SR, T, MR, CL, "apply/search-rules.json"), w=True, d=None, bare=False),
    R("searches.py", ["rules", "remove", "sales"], ("apply/search-rules.json",), w=True, bare=False),
    R("searches.py", ["rules", "learn", "sales"], (SR, T, MR, "apply/search-rules.json"), x=1, bare=False,
      why="refine proposes no title word on the made-up home: one line, nothing written"),
    R("searches.py", ["query", "1", "java developer", "by=auto", "reason=tune"], (SR, CL), w=True),
    # --- evaluate.py (0.105.0): the title rules judged on the fit results, read only ---
    R("evaluate.py", ["words"], (T, "apply/search-rules.json")),
    R("evaluate.py", ["rules", "{H}/apply/search-rules.json"], (T, "apply/search-rules.json"), f=1),
    # --- evaluate.py (0.105.0): the fit check against what came of the applications; the repeat test; the jobs
    # no fit check judged ---
    R("evaluate.py", ["grades"], REC + (AF,)),
    R("evaluate.py", ["sample", "3"], (T,), n=1, d=None, bare=False),
    # 0.107.0: the sample leaves out what a fit check stops on before the ad: excluded employers, the search scope
    R("evaluate.py", ["ungraded", "2"], (T, "apply/search-rules.json", AF, EC, MR), n=1, d=None, bare=False),
    # the repeat test's file is no file of the made-up home: one of the case's own (the default, missing, ends 1)
    R("evaluate.py", ["alpha", "{W}/regrades.jsonl"], (), f=1, d=None, bare=False,
      pre=[("@write", "../w/regrades.jsonl", json.dumps({"id": "J1", "grade": "high", "run": 1}) + "\n")]),
    # --- fitbench.py (0.111.0): the fits graded again or as stored, against what came of them, read only ---
    R("fitbench.py", ["run"], REC + (AF, MR)),
    R("fitbench.py", ["run", "--scorer", "stored", "--folds", "all"], REC + (AF, MR),
      bare=False),  # its flags are all optional: run alone is the row above
    R("fitbench.py", ["parse"], REC + (AF, MR)),  # 0.112.0: the stored rows against fitparse.py's
    # 0.113.0: prefilter.py's stops (the title rules, the employer checks), then fitparse.py and fitscore.py
    R("fitbench.py", ["run", "--scorer", "fitscore", "--folds", "all"], REC + (AF, MR, "apply/search-rules.json", EC),
      bare=False),
    # 0.114.0: the filter with and without its title stop, on every recorded job
    R("fitbench.py", ["filter"], REC + (AF, MR, "apply/search-rules.json", EC)),
    # 0.124.0: fitscore's level of each stored requirement row against the fit check's
    R("fitbench.py", ["levels"], REC + (AF, MR)),
    # --- fitparse.py (0.112.0): an ad's requirement rows, token-free; reads no record ---
    R("fitparse.py", ["show", "{H}/in/posting.md"], ("in/posting.md",), f=1),
    # --- fitscore.py (0.113.0): the parsed rows judged against the master record, token-free ---
    R("fitscore.py", ["show", "{H}/in/posting.md"], ("in/posting.md", MR), f=1),
    # --- vectors.py (0.125.0): the vector gate; no model in the made-up home, so its judge ends in one line ---
    R("vectors.py", ["setup"], skip="fetches the model from the net"),
    R("vectors.py", ["seed", "{H}/in/titles.tsv"], ("in/titles.tsv", "apply/title-verdicts.jsonl"), w=True, f=1),
    R("vectors.py", ["bench"], REC, x=1, why="no model on the test computer: one line"),
    R("vectors.py", ["show", "Rust Engineer"], REC, x=1, why="no model on the test computer: one line"),
    R("vectors.py", ["probe"], REC),
    # --- usage.py ---
    R("usage.py", ["log", "search", "ok", "by hand"], (UL,), w=True, d=2),
    R("usage.py", ["last-run"], (UL,)),
    R("usage.py", ["due"], (UL,)),
    R("usage.py", ["run-due"], (UL,)),
    R("usage.py", ["report", "--out", "{W}/report.json"], REC + (UL, L, EC, AF), v=1, bare=False),  # 0.110.0: AF
    R("usage.py", ["mark-drafted"], (UL,), w=True),
    R("usage.py", ["stats"], REC + (UL, EC)),
    # --- run.py ---
    R("run.py", ["start", "local_r1", "by-hand"], (UL,), w=True),
    R("run.py", ["checks", "local_r1"], (UL,) + REC, w=True, pre=[START]),  # 0.88.0: the steps, for the calendar
    R("run.py", ["turn", "local_r1"], (UL, SE, "apply/dashboard-checks.json"), pre=[START],  # 0.94.1: the coordinator
      goes_on={"apply/dashboard-checks.json": "the check lines seen before are a memory: one that cannot be read prints every line as new"}),
    R("run.py", ["finish", "local_r1", "ok"], (UL, T), w=True, pre=[START],  # 0.88.0: a first step's check to-dos
      late={T: "0.101.0: the dashboard cannot be compared with its records: a FAILED line and exit 1, with the run ended, the hand-off written and the lock freed"}),
    R("run.py", ["problem", "local_r1", "search", "a board did not answer"], (UL,), w=True, pre=[START]),
    R("run.py", ["prompt"], ()),
    R("run.py", ["wake", "local_t1", "local_r1", "delivered"], (UL,), w=True),  # 0.99.0: the scheduled task's call
    R("run.py", ["limit", "local_r1", "50"], ()),  # 0.104.0: the week's plan limit; at the limit it ends 1
    R("run.py", ["limit", "local_r1", "95", "go-on"], (UL,), w=True, d=2, pre=[START]),
    # 0.88.0: another prompt at a run's start, and an action a run holds back
    # no argument: the line itself (the row above); a prompt file that cannot be read is the start's problem row,
    # exit 0 (the run goes on): no missing-path case (f)
    R("run.py", ["prompt", "{H}/in/task.md", "--session", "local_r1"], (UL, "in/task.md"), w=True, v=2,
      bare=False, pre=[START]),
    R("run.py", ["held", "local_r1", "booking", "send the slots", "why=a cost choice", "job=J1"], (UL, T), w=True,
      d=4, pre=[START]),
    # 0.88.0: one that is the person's to do: a task item (questions.py add task, a child: its reads listed here)
    R("run.py", ["held", "local_r1", "held form", "type the code in the held form", "why=an emailed code",
                 "task=other", "link=https://example.com/apply/1", "job=J1"], REC + (UL, Q, CL), w=True, d=6,
      pre=[START]),
    # 0.116.0: the tabs left open, from tabs.jsonl beside the tracker (the made-up home has none: no read; its faults
    # are tests/tab_cases.py's); no session id: the calling session's
    R("run.py", ["tabs", "all"], (), bare=False),
    # --- variants.py ---
    R("variants.py", ["current"], (UL,)),
    R("variants.py", ["models"], (UL,)),
    R("variants.py", ["count"], (T, UL)),
    R("variants.py", ["show"], (UL,)),
    R("variants.py", ["funnel", "{H}/in/result.json"], (UL, "in/result.json"), w=True, f=1),
    R("variants.py", ["order"], (UL,)),
    # --- feedback.py ---
    R("feedback.py", ["add", "J1", "rejection"], (T, "apply/reply-feedback.jsonl"), w=True),
    R("feedback.py", ["silent"], REC + ("apply/reply-feedback.jsonl", AF)),  # 0.110.0: the step folders
    R("feedback.py", ["clues"], ("apply/reply-feedback.jsonl",)),
    R("feedback.py", ["analyse"], (MR, "apply/reply-feedback.jsonl")),
    # --- choices.py ---
    R("choices.py", ["show"], ()),
    R("choices.py", ["workflow"], (MR,)),
    R("choices.py", ["set", "MAX_NEW_PER_RUN=20"], (), w=True),
    R("choices.py", ["suggest", "pro"], ()),
    R("choices.py", ["grade", "{H}/in/prepared.json"], (MR, "in/prepared.json"), f=1),
    R("choices.py", ["fit"], (MR,)),
    # --- career_view.py ---
    R("career_view.py", ["screen"], (MR,)),
    R("career_view.py", ["fit"], (MR,)),
    R("career_view.py", ["facts"], (MR,)),
    R("career_view.py", ["form"], (MR,)),
    R("career_view.py", ["letter"], (MR,)),
    R("career_view.py", ["review"], (MR,)),
    R("career_view.py", ["sizes"], (MR,)),
    R("career_view.py", ["get", "skills"], (MR,)),
    R("career_view.py", ["answer", "notice_period"], (MR,)),
    R("career_view.py", ["set", "skills", '["Java", "Kotlin"]'], (MR, CL), w=True),
    R("career_view.py", ["learn", "Led a team of 4 at Acme, 2021", "--source", "x"], (MR, CL), w=True),  # 0.95.0
    R("career_view.py", ["check"], (MR,)),
    R("career_view.py", ["migrate"], (MR,)),
    R("career_view.py", ["evidence", "--job", "J1"], (MR, T), pre=[("career_view.py", "migrate", "--apply")], x=1,
      why="J1 holds no fit result (must_haves, gaps): the screen writes it, no script of the table does"),
    R("career_view.py", ["cvs"], ()),
    R("career_view.py", ["pay", "Rome"], ("apply/pay-by-city.json",)),
    R("career_view.py", ["scope"], (MR,)),
    # 0.118.0: an earlier period of the search scope, its last day in force
    R("career_view.py", ["scope", "--until", "2026-11-16", "--set", "any_mode_places=Rome"], (MR, CL), w=True, n=2,
      bare=False),  # no argument: the scope listed, ends 0
    # --- tune.py ---
    R("tune.py", ["start"], (SR,), w=True),
    R("tune.py", ["round", "1", "--offline"], RUN + (f"{TR}/round-1.json",) + TUNE_READS, n=1, d=1,
      pre=[TUNE, ROUND]),
    R("tune.py", ["fit", "1"], RUN + POOL + TUNE_READS + (UL,), n=1, pre=ROUNDED),  # + its workflow_args.py
    R("tune.py", ["score", "1", "{H}/in/journal.jsonl"],
      RUN + POOL + TUNE_READS + ("in/journal.jsonl", f"{TR}/fit-results.json"), n=1, f=2,
      pre=ROUNDED),
    R("tune.py", ["winner", "1", "a"], RUN + POOL + TUNE_READS + ("SEARCHES", f"{TR}/round-1.json"), n=1,
      pre=ROUNDED),
    R("tune.py", ["clean"], RUN, pre=[TUNE]),
    # --- cost.py, practice.py, linkedin.py, statusline.py ---
    R("cost.py", ["table"], (UL,)),
    R("cost.py", ["calibrate"], ("apply/plan-usage-log.jsonl",)),
    R("cost.py", ["context"], (SE,), x=1,  # 0.94.1: the recorded coordinator's title
      why="it reads a coordinator session's transcript, which no made-up home has (Claude Code writes it)"),
    R("practice.py", ["where"], ()),
    R("practice.py", ["set", "project={H}/practice"], (), w=True),
    R("linkedin.py", ["plan", "--dir", "{W}"], (SR, UL, MR, "apply/searches-due.json"), v=1),  # + searches.py due
    R("linkedin.py", ["plan", "--dir", "{W}", "--done", "3"], (SR, UL, MR, "apply/searches-due.json"), v=3,
      n=4),  # 0.88.0: the pages this run read so far
    R("linkedin.py", ["save", "{H}/in/search.json", "--dir", "{W}"], ("in/search.json",), f=1, v=2, x=1,  # 0.88.0
      why="the made-up home holds no reader's hand-back: a search file is no hand-back, one line, nothing written"),
    R("linkedin.py", ["wait"], (), skip="sleeps 8 to 20 s and reads nothing: no input to break"),
    R("statusline.py", ["--out", "{W}/plan.json"], (), v=0, stdin='{"rate_limits": {}}', c="",
      bare=False),  # no --out: prints nothing, ends 0 (a status line never fails)
    R("linkedin.py", ["messages", "2-AbC=2026-12-01T09:30"], ("apply/linkedin-messages.json",)),  # 0.88.0
    R("linkedin.py", ["handled", "2-AbC", "2026-12-01T09:30"], ("apply/linkedin-messages.json",), w=True, n=2),
    R("statusline.py", ["install"], (), w=True),
    R("statusline.py", ["read"], ("apply/plan-usage.json",)),
    # --- one-command scripts ---
    R("build_cv.py", [], (MR,), skip="needs Chrome: it prints every CV with headless Chrome"),
    R("cheat_sheet.py", ["J1"], REC + (IX,), x=1,
      why="J1 has no hiring step's folder with a keywords.md (the prepare skill writes it)"),
    R("check_setup.py", [], REC + (MR, L), x=1,
      why="a made-up home has FAIL lines: no CV built, no dashboard, no Chrome profile; its own exit is 1"),
    R("build_app_folders.py", [], REC + (EC, IX, "job-applications/"), w=True),
    R("move_to_profile.py", [], (MR, "apply/", "in/")),  # it looks through every text file of the main folder
    R("collect_postings.py", ["--from", "{H}/in/src", "--out", "{W}/found.json"],
      REC + (SR, EC, MR, UL, OF, "apply/pay-by-city.json", "apply/search-rules.json", "apply/searches-due.json"),
      f=1, v=2, bare=False),  # + its searches.py due --json
    R("employer_lookup.py", ["Acme Corp", "--from", "{H}/in/src"], (EC,), f=2),
    R("employer_lookup.py", ["Acme Corp", "--site", "https://acme.example", "--from", "{H}/in/src"], (EC,), f=4),
    R("export_dashboard.py", ["{W}"], REC + (L, Q, SE, EC, SR, UL, IX, OF)),
    R("export_dashboard.py", ["--check"], REC + (L, Q, SE, EC, SR, UL, IX, OF, "apply/dashboard-checks.json"),
      goes_on={"apply/dashboard-checks.json": "the check lines seen before are a memory: one that cannot be read prints every line as new"}),
    # pages.py (0.96.0): both pages rendered from the records (+ its questions.py build, a child); published records
    R("pages.py", ["render", "{W}"], REC + (L, Q, SE, EC, SR, UL, IX, OF), w=True),  # pages.json, dashboard-calendar.json: none yet
    R("pages.py", ["published", "{W}", "dashboard"], (), x=1, d=None,
      why="no render in that folder: one line, nothing recorded"),
    R("fetch_jd.py", ["J1", "--text", "{H}/in/posting.md"], (T, IX, "in/posting.md"), f=2),
    R("fetch_jd.py", ["--missing", "{H}/in/search.json"], (T, "in/search.json"), f=1, c=""),  # 0.88.0
    R("fx.py", ["60000", "EUR", "USD", "--per", "year", "--rates", "{H}/in/rates.xml"], ("in/rates.xml",), n=0, f=6,
      e=False),
    R("init_career_folder.py", ["{W}/newhome"], (), w=True, e=False),
    R("make_letter_pdf.py", ["--company", "Acme Corp", "--role", "Engineer", "--body", "{H}/in/posting.md"], (MR,),
      skip="needs Chrome: it prints the letter with headless Chrome"),
    R("migrate_records.py", ["--to", "{W}/migrated"], REC + (L, Q, SE, EC, SR), old=True),
    R("migrate_records.py", ["--records-2"], REC + (L,), c="", d=None),  # 0.96.0: the dry run, nothing written
    # move_folders.py (0.87.0): the dry run, --cases, --apply; each refused on the old layout in one line
    R("move_folders.py", [], REC + ("job-applications/", "apply/", "in/", "career-records/"), x={"old": 1},
      bare=False, why="the old layout: one line (migrate it first), nothing written; on the new, the dry run"),
    R("move_folders.py", ["--cases"], REC + ("job-applications/", "apply/"), x={"old": 1, "new": 1}, d=None,
      why="the old layout: one line; on the new, no dry run wrote files.tsv before it: one line"),
    R("move_folders.py", ["--apply", "--session", "local_m1"], REC + ("job-applications/", "apply/"), w=True, v=1,
      x={"old": 1, "new": 1}, why="the old layout: one line; on the new, no dry run before it (map.tsv): one line"),
    R("profilelib.py", ["home"], (), c="home"),
    R("profilelib.py", ["get", "cenk-jobs", "form_facts"], (), c="get"),
    # 0.88.0: cenk-base 0.3's settings with cenk-jobs' key list and the job-search folder
    R("profilelib.py", ["list"], (), c="list"),
    R("profilelib.py", ["full", "--common"], (), c="full", x=1,
      why="full without --yes lists the permissions and asks first: exit 1, nothing written"),
    # offers.py (0.102.0): which postings are the same offer
    R("offers.py", ["show", "J1"], (T, P, EC, OF), f=0),
    R("offers.py", ["answer", "J1", "another", "J2"], (T, P, EC, OF, CL), w=True, c="answer"),
    R("offers.py", ["build"], (T, P, EC, OF, AF), c="build"),
    R("offers.py", ["check"], (T, P, EC, OF, AF), c="check"),
    R("token_report.py", [], (), x=1,
      why="it reads this main folder's transcripts, which no made-up home has (Claude Code writes them)"),
    R("workflow_args.py", ["--search", "{H}/in/search.json", "--list"], (T, EC, MR, UL, Q, "in/search.json"), f=1),
    # + its variants.py (the usage log) and career_view.py cvs (no CV version on the made-up home)
]


# --- the made-up homes ---------------------------------------------------------------------------------------------

def env_file(home):
    return os.path.join(home, "job-search.env")


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = data if isinstance(data, bytes) else (data if isinstance(data, str) else json.dumps(
        data, ensure_ascii=False, indent=2)).encode("utf-8")
    with open(path, "wb") as f:
        f.write(raw)


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def child_env(root, home, extra=None):
    """A case's environment: JOB_SEARCH_ENV the home's own file, never unset or empty; every folder a script may look
    in or write to inside root; web proxies on a closed port."""
    env = {k: v for k, v in os.environ.items()
           if k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "JOB_SEARCH_ENV", "TUNE_CACHE")}
    for folder in ("claude-config", "user", "tmp"):
        os.makedirs(os.path.join(root, folder), exist_ok=True)
    env.update(JOB_SEARCH_ENV=env_file(home), CENK_HOME=os.path.join(home, "profile"),
               CLAUDE_CONFIG_DIR=os.path.join(root, "claude-config"), HOME=os.path.join(root, "user"),
               USERPROFILE=os.path.join(root, "user"), TEMP=os.path.join(root, "tmp"), TMP=os.path.join(root, "tmp"),
               TMPDIR=os.path.join(root, "tmp"), APPDATA=os.path.join(root, "user", "appdata"),
               LOCALAPPDATA=os.path.join(root, "user", "localappdata"), CLAUDE_PROJECT_DIR=root,
               HTTP_PROXY=DEAD, HTTPS_PROXY=DEAD, ALL_PROXY=DEAD, RUN_PY_WAIT="0")
    env.update(extra or {})
    if not env["JOB_SEARCH_ENV"] or not os.path.abspath(env["JOB_SEARCH_ENV"]).startswith(os.path.abspath(root)):
        raise SystemExit(f"stopped: a case's JOB_SEARCH_ENV is not inside its own folder: {env['JOB_SEARCH_ENV']}")
    return env


# The console of a case: stdout and stderr reopened in one code page, as a Windows pipe or console gives them under
# -I (which does not read PYTHONIOENCODING, so the variable alone cannot set them).
CONSOLE = ("import io, runpy, sys\n"
           "s = sys.argv[1]; cp = sys.argv.pop(); sys.argv = sys.argv[1:]\n"
           "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding=cp, line_buffering=True)\n"
           "sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding=cp, errors='backslashreplace', "
           "line_buffering=True)\n"
           "sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding=cp)\n"
           "runpy.run_path(s, run_name='__main__')\n")


# The audit of a row's own call: every file the script opens to read (open's mode, os.open's flags), written as a JSON
# list to the path after its arguments; the table names a row's reads, and this tells whether it names them all.
AUDIT = ("import atexit, json, os, runpy, sys\n"
         "s = sys.argv[1]; log = sys.argv.pop(); sys.argv = sys.argv[1:]; seen = set()\n"
         "def hook(event, args):\n"
         "    if event != 'open' or not isinstance(args[0], str):\n"
         "        return\n"
         "    mode, flags = args[1], args[2]\n"
         "    reads = ('r' in mode or '+' in mode) if isinstance(mode, str) else not (flags & (os.O_WRONLY | os.O_RDWR))\n"
         "    if reads:\n"
         "        seen.add(os.path.abspath(args[0]))\n"
         "atexit.register(lambda: open(log, 'w', encoding='utf-8').write(json.dumps(sorted(seen))))\n"
         "sys.addaudithook(hook)\n"
         "runpy.run_path(s, run_name='__main__')\n")


def run(scripts, root, home, script, argv, env_arg=True, stdin="", console=None, timeout=120, audit=None):
    """(exit code, stdout, stderr) of one call from root; exit None when it timed out. audit: a file for AUDIT's list."""
    path = os.path.join(scripts, script)
    tail = ["--env", env_file(home)] if env_arg else []
    cmd = [sys.executable, "-I", "-c", CONSOLE, path, *argv, *tail, console] if console \
        else [sys.executable, "-I", "-c", AUDIT, path, *argv, *tail, audit] if audit \
        else [sys.executable, "-I", path, *argv, *tail]
    extra = {"PYTHONIOENCODING": console} if console else {}
    piped = bool(stdin or console)  # the console's cases read stdin from a pipe; the others read none
    try:
        p = subprocess.run(cmd, input=stdin.encode("utf-8") if piped else None, capture_output=True, cwd=root,
                           stdin=None if piped else subprocess.DEVNULL, timeout=timeout,
                           env=child_env(root, home, extra))
    except subprocess.TimeoutExpired:
        return None, "", f"timed out after {timeout} s"
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def tree(folder):
    """{relative path: bytes} of every file under folder, lock files and caches aside."""
    out = {}
    for base, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            if name.endswith(".lock"):
                continue
            full = os.path.join(base, name)
            try:
                with open(full, "rb") as f:
                    out[os.path.relpath(full, folder).replace("\\", "/")] = f.read()
            except OSError:
                out[os.path.relpath(full, folder).replace("\\", "/")] = None
    return out


def changed(before, after):
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def seed(scripts, root, home):
    """The records the commands read, each made by its own script, and the input files the rows name."""
    i = os.path.join(home, "in")
    write(os.path.join(home, "practice", "pom.xml"), "<project/>\n")
    with open(env_file(home), "a", encoding="utf-8") as f:
        f.write("TUNE_CACHE=tune-cache\n")  # a tune run's cache inside each case's home, never a shared folder
    week = {"used_percentage": 41, "resets_at": int(time.time()) + 86400}
    calls = [("questions.py", "add", "general", "Which city first?"),
             ("sessions.py", "add", "local_s1", "name=acme"),
             ("searches.py", "add", "Acme Board", "java engineer", "alert=no"),
             ("searches.py", "rules", "--write"),
             ("searches.py", "due"),
             ("logins.py", "set", "Workday", "needs-sign-in", "a password reset"),
             ("logins.py", "set", "gmail", "connected", "seen", "kind=connector", "name=Gmail"),
             ("employer.py", "record", "Acme Corp", "defence", "clear", "source=https://example.com/a"),
             ("employer.py", "record", "Beta Ltd", "defence", "flagged", "level=indirect", "fact=sells to an army",
              "source=https://example.com/b"),
             ("usage.py", "log", "search", "ok", "by hand"),
             ("track.py", "todo", "J1", "add", "task", "Call Acme"),
             ("track.py", "step", "J1", "add", "name=Call", f"date={SOON}"),
             ("linkedin.py", "handled", "2-Seed", "2026-11-30T09:00"),  # 0.88.0: linkedin-messages.json
             ("feedback.py", "add", "J3", "silence"),
             ("career_view.py", "pay", "Rome", "--set", "50000 EUR"),
             ("practice.py", "set", f"project={os.path.join(home, 'practice')}"),
             ("statusline.py", "--out", os.path.join(home, "apply", "plan-usage.json"), "--log",
              os.path.join(home, "apply", "plan-usage-log.jsonl")),
             ("offers.py", "build", "--apply"),
             ("build_app_folders.py",),
             ("export_dashboard.py", "--check")]
    for script, *argv in calls:
        stdin = json.dumps({"rate_limits": {"five_hour": week, "seven_day": week}}) if script == "statusline.py" else ""
        code, out, err = run(scripts, root, home, script, argv, env_arg=script != "statusline.py", stdin=stdin)
        if code:
            raise SystemExit(f"the made-up home: {script} {' '.join(argv)} ended {code}: {(out + err).strip()[-300:]}")
    write(os.path.join(i, "task.md"), "Run /cenk-jobs:coordinate for today's run.\n")  # 0.88.0: another prompt
    write(os.path.join(i, "search.json"), {"companies": [{"name": "Zeta Labs", "jobs": [
        {"id": "Z1", "title": "Platform Engineer", "url": "https://example.com/z1"}]}]})
    write(os.path.join(i, "titles.tsv"), "Baker\tdrop\nRust Engineer\topen\n")  # 0.125.0: vectors.py seed
    write(os.path.join(home, "apply", "title-verdicts.jsonl"), json.dumps(
        {"title": "Go Engineer", "verdict": "open", "by": "seed", "date": PAST}) + "\n")
    write(os.path.join(i, "set.tsv"), "J3\tclosed\tposting gone\n")
    write(os.path.join(i, "end.tsv"), "J3\trepost\tJ1\tthe same role\n")
    write(os.path.join(i, "journal.jsonl"), json.dumps({"type": "started", "agentId": "a1",
                                                        "label": "prep-jobs:Gamma Inc"}) + "\n" + json.dumps(
        {"type": "result", "agentId": "a1", "result": {"jobs": [
            {"id": "J3", "action": "skip", "grade": "weak", "reason": "a design role", "read": "full",
             "title": "Designer"}]}}) + "\n")
    write(os.path.join(i, "apply.txt"), 'set J3 closed "posting gone"\n')
    write(os.path.join(i, "answers", "answers", QID + ".json"), {"answer": "Rome"})
    write(os.path.join(i, "sessions.json"), [{"id": "local_s1", "title": "acme",
                                              "lastActivityAt": f"{TODAY}T09:00:00Z"}])
    finding = {"status": "clear", "fact": "makes tools", "source_url": "https://example.com/a", "checked": PAST}
    write(os.path.join(i, "blacklist.json"), {"employers": [{"name": "Acme Corp", "aliases": [],
                                                             "checks": {"defence": finding}}]})
    write(os.path.join(i, "report.json"), {"employers": [{"name": "Acme Corp", "checks": {"defence": finding}}]})
    write(os.path.join(i, "search-profile.json"), {"linkedin": [{"location": "Rome", "remote": False,
                                                                 "queries": ["java engineer"]}]})
    write(os.path.join(i, "links.txt"), "https://boards.greenhouse.io/acme\n")
    write(os.path.join(i, "result.json"), [])
    write(os.path.join(i, "prepared.json"), {"jobs": []})
    write(os.path.join(i, "rates.xml"), f'<Envelope><Cube><Cube time="{PAST}"><Cube currency="USD" rate="1.1"/>'
                                        '</Cube></Cube></Envelope>')
    write(os.path.join(i, "posting.md"), "# Engineer at Acme Corp\n\n" + "We build tools in Java for banks. " * 20)
    write(os.path.join(i, "src", "remotive-feed.json"), {"jobs": []})


def to_new(home):
    """The home on the new layout (newlayout.convert from a copy of it), its tracker and PIPELINE gone."""
    sys.path.insert(0, SCRIPTS)
    import jobstore
    import jsenv
    import newlayout
    src = home + "-was"
    shutil.rmtree(src, ignore_errors=True)
    shutil.copytree(home, src)
    os.environ["CENK_HOME"] = os.path.join(src, "profile")
    newlayout.convert(jobstore.open(jsenv.load(env_file(src)), layout="old"), os.path.join(home, "apply"))
    for name in ("targets.json", "pipeline.json"):
        os.remove(os.path.join(home, "apply", name))
    shutil.rmtree(src)
    return home


def foreign(home):
    """The home's records with a name and a title outside cp1252: Gamma's name, J1's titles."""
    path = os.path.join(home, "apply", "targets.json")
    data = load(path)
    for company in data["companies"]:
        if company["name"] == "Gamma Inc":
            company["name"] = "Gamma " + chr(0x141) + "od" + chr(0x17a)
        for job in company["jobs"]:
            if job["id"] == "J1":
                job["title"] = "Engineer " + chr(0x4E2D)
                job["prep"]["title"] = "Senior Engineer " + chr(0x2192) + " Lead"
    write(path, data)


def bases(home, work):
    """work/plugin (a copy of the plugin: a script that writes into its own folder writes there), and the made-up
    homes old, new, and old-u, new-u with letters outside cp1252; made once, then only copied."""
    done = os.path.join(work, "bases", "ready")
    plugin = os.path.join(work, "plugin")
    if not os.path.isfile(done):
        shutil.rmtree(os.path.join(work, "bases"), ignore_errors=True)
        shutil.rmtree(plugin, ignore_errors=True)
        shutil.copytree(PLUGIN, plugin, ignore=shutil.ignore_patterns("__pycache__"))
        root = os.path.join(work, "bases")
        old = os.path.join(root, "old")
        shutil.copytree(home, old)
        seed(os.path.join(plugin, "scripts"), root, old)
        for name in ("new", "old-u", "new-u"):
            shutil.copytree(old, os.path.join(root, name))
        foreign(os.path.join(root, "old-u"))
        foreign(os.path.join(root, "new-u"))
        to_new(os.path.join(root, "new"))
        to_new(os.path.join(root, "new-u"))
        first_run(os.path.join(plugin, "scripts"), root, home)
        write(done, "ready")
    return os.path.join(plugin, "scripts"), {n: os.path.join(work, "bases", n)
                                             for n in ("old", "new", "old-u", "new-u", "first")}


def first_run(scripts, root, made_up):
    """bases/first: a main folder as init_career_folder.py makes it, the made-up profile beside it: the state a skill
    meets on a first run (no saved search, no job, no question). Its JOB_SEARCH_HOME line goes: a copy then reads its
    own folder."""
    home = os.path.join(root, "first")
    p = subprocess.run([sys.executable, "-I", os.path.join(scripts, "init_career_folder.py"), home],
                       capture_output=True, cwd=root, stdin=subprocess.DEVNULL,
                       env=child_env(root, os.path.join(root, "old")))
    if p.returncode:
        raise SystemExit(f"the first-run home: init_career_folder.py ended {p.returncode}: "
                         f"{p.stdout.decode('utf-8', 'replace')[-200:]}{p.stderr.decode('utf-8', 'replace')[-200:]}")
    with open(env_file(home), encoding="utf-8") as f:
        kept = [x for x in f if not x.startswith("JOB_SEARCH_HOME=")]
    write(env_file(home), "".join(kept) + "PERSON_NAME=Jane Doe\nTUNE_CACHE=tune-cache\n")
    shutil.copytree(os.path.join(made_up, "profile"), os.path.join(home, "profile"))


def stats(folder, locks=False):
    """{relative path: (size, mtime)} of every file under folder, an OS lock's empty file only with locks."""
    out = {}
    for base, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            full = os.path.join(base, name)
            try:
                st = os.stat(full)
                # An OS lock's file is empty and stays (<record>.lock, .coordinator.lock.lock): no change. The
                # coordinator's lock itself holds its holder: a change.
                if locks or not (name.endswith(".lock") and st.st_size == 0):
                    out[os.path.relpath(full, folder).replace("\\", "/")] = (st.st_size, st.st_mtime_ns)
            except OSError:
                pass
    return out


class Slot:
    """A worker's own copy of one made-up home, <work>/s/<base>-<n>/h (and w, its outputs folder), put back as the
    base after each case: a file a case changed (by size or time), added or removed is copied back, removed or made
    again. Copying a home for each case costs seconds on Windows; a walk of stats costs milliseconds."""
    lock = __import__("threading").Lock()
    free = {}
    made = 0

    def __init__(self, work, base):
        with Slot.lock:
            Slot.made += 1
            n = Slot.made
        self.base = base
        self.root = os.path.join(work, "s", f"{os.path.basename(base)}-{n}")
        self.home = os.path.join(self.root, "h")
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.copytree(base, self.home)
        self.index = stats(self.home, locks=True)
        self.dirs = {os.path.relpath(b, self.home) for b, _, _ in os.walk(self.home)}

    def reset(self):
        now = stats(self.home, locks=True)  # a lock a case left (.coordinator.lock) goes too
        for rel, st in now.items():
            if rel not in self.index:
                os.remove(os.path.join(self.home, *rel.split("/")))
        for rel, st in self.index.items():
            if now.get(rel) != st:
                target = os.path.join(self.home, *rel.split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy2(os.path.join(self.base, *rel.split("/")), target)
                self.index[rel] = stats_of(target)
        for base, dirs, _ in os.walk(self.home, topdown=False):
            for d in dirs:
                full = os.path.join(base, d)
                if os.path.relpath(full, self.home) not in self.dirs:
                    shutil.rmtree(full, ignore_errors=True)
        for rel in self.dirs:
            os.makedirs(os.path.join(self.home, rel), exist_ok=True)
        for folder in ("w", "tmp", "user", "claude-config"):
            shutil.rmtree(os.path.join(self.root, folder), ignore_errors=True)
        os.makedirs(os.path.join(self.root, "w"))

    @classmethod
    def take(cls, work, base):
        with cls.lock:
            spare = cls.free.setdefault(base, [])
            slot = spare.pop() if spare else None
        return slot or cls(work, base)

    def give(self):
        self.reset()
        with Slot.lock:
            Slot.free[self.base].append(self)


def stats_of(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


class Case:
    """One call on a slot of a made-up home; done() puts the home back."""

    def __init__(self, work, base, scripts, row):
        self.slot = Slot.take(work, base)
        self.root, self.home, self.scripts = self.slot.root, self.slot.home, scripts
        os.makedirs(os.path.join(self.root, "w"), exist_ok=True)
        for call in row["pre"]:
            if call[0] == "@write":  # a file the call needs, under the home ({DATE}: today)
                write(os.path.join(self.home, *call[1].replace("{DATE}", TODAY.isoformat()).split("/")), call[2])
                continue
            code, out, err = self.run(call[0], list(call[1:]))
            if code:
                self.done()
                raise SystemExit(f"{label(row)}: its first call {' '.join(call)} ended {code}: {last_line(out, err)}")

    def fill(self, arg):
        return arg.replace("{H}", self.home).replace("{W}", os.path.join(self.root, "w"))

    def state(self):
        """What "no file changed" compares: the home and the case's own work folder (an --out file a failing call
        wrote)."""
        return dict(stats(self.home), **{"w/" + k: v for k, v in stats(os.path.join(self.root, "w")).items()})

    def run(self, script, argv, **kw):
        return run(self.scripts, self.root, self.home, script, [self.fill(a) for a in argv], **kw)

    def done(self):
        self.slot.give()


def rec_path(home, token, layout):
    """The file a row's read token names on a layout (None: no file there)."""
    if token in ("TRACKER", "PIPELINE") and layout.startswith("new"):
        return os.path.join(home, "apply", "jobs.json") if token == "TRACKER" else None
    if re.fullmatch(r"[A-Z_]+", token):
        sys.path.insert(0, SCRIPTS)
        import jsenv
        import recordlib
        env = jsenv.Env(env_file(home))
        kind = next((k for k, (key, _) in recordlib.KINDS.items() if key == token), None)
        return recordlib.path(env, kind) if kind else env.path(token)
    return os.path.join(home, *token.replace("{DATE}", TODAY.isoformat()).split("/"))


def listed_reads(home, row, layout):
    """(the files, the folders) a row's reads name on a layout: a token that ends in "/" names a folder and all under
    it; on the new layout the tracker's jobs.json brings its prep/ and archive/ folders, and version 2's jobs/ and
    employers.json (0.120.0)."""
    files, folders = set(), []
    for token in row["r"]:
        if token.endswith("/"):
            folders.append(os.path.normcase(os.path.join(home, *token.strip("/").split("/"))) + os.sep)
            continue
        path = rec_path(home, token, layout)
        if path:
            files.add(os.path.normcase(os.path.abspath(path)))
        if token == "TRACKER" and layout.startswith("new"):
            folders += [os.path.normcase(os.path.join(home, "apply", f)) + os.sep for f in ("prep", "archive", "jobs")]
            files.add(os.path.normcase(os.path.abspath(os.path.join(home, "apply", "employers.json"))))
    return files, folders


# What a row needs not list: the env file (every script's), the profile (cenk-base's, read through its own code).
UNLISTED = ("job-search.env", "profile/")


def unlisted_reads(home, row, layout, opened):
    """The files of the home the own call read that its row does not list (relative, sorted)."""
    files, folders = listed_reads(home, row, layout)
    out = set()
    for path in opened:
        full = os.path.normcase(os.path.abspath(path))
        top = os.path.normcase(os.path.abspath(home)) + os.sep
        if not full.startswith(top) or full.endswith((".lock", ".tmp")) or not os.path.isfile(path):
            continue
        rel = full[len(top):].replace(os.sep, "/")
        if rel in UNLISTED or rel.startswith(UNLISTED[1:]) or full in files or any(full.startswith(f) for f in folders):
            continue
        out.add(rel)
    return sorted(out)


def label(row):
    return f"{row['s']} {row['c'] or ' '.join(row['a'][:1]) or ''}".rstrip()


def last_line(out, err):
    lines = [ln for ln in (err.strip() or out.strip()).splitlines() if ln.strip()]
    return lines[-1].strip() if lines else ""


TRACE = re.compile(r"^Traceback \(most recent call last\)", re.M)


def traced(out, err):
    return bool(TRACE.search(out + "\n" + err))


def norm(text, home):
    """An output without its case folder (its slot's root) and its clock."""
    text = text.replace("\\", "/").replace(os.path.dirname(home).replace("\\", "/"), "<R>")
    text = re.sub(r"\d\d:\d\d(:\d\d)?|took \d+ s|\b\d+(\.\d+)? ?s\b|-\d{6}\b", "<t>", text)
    # A path's length in characters, of any number of digits (0.88.0: move_folders.py's "longest path: 99
    # characters" in one case's slot and "100" in the next one's, whose number has one digit more: <n> for the one,
    # 99 kept for the other, so the BOM case failed now and then).
    text = re.sub(r"\b\d+ characters\b", "<n> characters", text)
    # A size in bytes, of any number of digits (0.89.0: a 98-byte file and its BOM case's 101: "98" kept in one slot,
    # "<n>" in the other).
    text = re.sub(r"\b\d+ bytes\b", "<n> bytes", text)
    # Any other number of 3 digits or more: a case folder's name adds its length to a path inside.
    return re.sub(r"\b\d{3,}\b", "<n>", text)


def pool(jobs):
    """Run the jobs (callables that return their fault lines) in parallel: the fault lines, in order."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=runguard.workers()) as ex:
        return [line for found in ex.map(lambda job: job(), jobs) for line in found]


def report(found, ran, began):
    shown = len(found) if os.environ.get("COMMANDS_ALL") else 40  # COMMANDS_ALL=1: every line (while fixing)
    for line in found[:shown]:
        print(line)
    if len(found) > shown:
        print(f"... {len(found) - shown} more")
    print(f"{len(found)} of {ran} cases failed ({time.monotonic() - began:.0f} s)")
    return 1 if found else 0


def exit_of(row, layout):
    """The exit code of a row's own call on a layout: x, or x's value for the layout when x is {layout: code} (0.85.0:
    employer.py one-verdict ends 1 on the old layout, 0 on the new)."""
    x = row["x"]
    return x.get("old" if layout.startswith("old") else "new", 0) if isinstance(x, dict) else x


def live(layout="old"):
    """The rows a layout runs: every row on the old layout; on the new, those that read the tracker."""
    only = os.environ.get("COMMANDS_ONLY", "").split(",")  # COMMANDS_ONLY=<script>,...: those rows (while fixing)
    return [r for r in ROWS if not r["skip"] and (layout.startswith("old") or (not r["old"] and "TRACKER" in r["r"]))
            and (only == [""] or r["s"] in only)]


def guarded(row, case_name, job):
    """A case's fault lines; one that ends in an exception of the test itself is its own line."""
    def go():
        began = time.monotonic()
        try:
            return job()
        except BaseException as e:  # noqa: BLE001 (a fault of the check is named, the pool goes on)
            return [f"{label(row)} | {case_name} | the check itself: {type(e).__name__}: {str(e)[:200]}"]
        finally:
            if os.environ.get("COMMANDS_TIMES"):  # COMMANDS_TIMES=<file>: each case's seconds (while measuring)
                with open(os.environ["COMMANDS_TIMES"], "a", encoding="utf-8") as f:
                    f.write(f"{label(row)}\t{case_name}\t{time.monotonic() - began:.2f}\n")
    return go


# --- 2: the table ----------------------------------------------------------------------------------------------------

def is_program(path):
    """A script that runs as a program: an `if __name__ == "__main__"` at its top level, or a top-level statement
    (outside a def or a class, a docstring aside) that calls cli.helped( or reads sys.argv (build_app_folders.py and
    move_to_profile.py run at module level)."""
    import ast
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or \
                (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            continue
        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
            return True
        if "sys.argv" in ast.unparse(node) or "cli.helped(" in ast.unparse(node):
            return True
    return False


def mains():
    return sorted(n for n in os.listdir(SCRIPTS) if n.endswith(".py") and is_program(os.path.join(SCRIPTS, n)))


def table(home, work):
    """Every script with a __main__ has a row; every command its --help lists (read now) has one."""
    sys.path.insert(0, SCRIPTS)
    import cli
    bad = []
    root = os.path.join(work, "table")
    shutil.rmtree(root, ignore_errors=True)
    shutil.copytree(home, os.path.join(root, "h"))
    home = os.path.join(root, "h")
    def one(script):
        def job():
            rows = [r for r in ROWS if r["s"] == script]
            if not rows:
                return [f"{script} | table | no row: add one to tests/commands.py"]
            code, out, err = run(SCRIPTS, root, home, script, ["--help"], env_arg=False)
            if code != 0 or not out.strip():
                return [f"{script} | --help | exit {code}: {last_line(out, err)}"]
            words = list(dict.fromkeys(c for c, _, _ in cli.entries(out, script)))
            mine = {r["c"] for r in rows}
            return [f"{script} {w} | table | a command its --help lists has no row" for w in words
                    if w and w not in mine]
        return job
    bad += pool([one(script) for script in mains()])
    # Each read a row names is a file (or a folder) of the made-up home, on each layout the row runs on; a file its
    # first calls make ({DATE}) is made there.
    _, homes = bases(home, work)
    bad += [f"{label(r)} | table | its own call ends {r['x']} with no why" for r in ROWS if r["x"] and not r["why"]]
    for layout in ("old", "new"):
        for row in live(layout):
            for token in row["r"]:
                if "{DATE}" in token:
                    continue
                path = os.path.join(homes[layout], *token.strip("/").split("/")) if token.endswith("/") \
                    else rec_path(homes[layout], token, layout)
                if path is not None and not os.path.exists(path):
                    bad.append(f"{label(row)} | table ({layout}) | {token} names no file of the made-up home")
    for row in ROWS:
        if row["s"] not in mains():
            bad.append(f"{label(row)} | table | a row of no script with a __main__")
    return bad


def owners():
    """The wrong calls a script takes, kept for the owner: one line each under a count."""
    rows = [r for r in ROWS if r["owner"]]
    return f"for the owner: {len(rows)} calls a script takes where its usage names an argument:\n" + \
        "\n".join(f"  {r['owner']}" for r in rows)


def skips():
    rows = [r for r in ROWS if r["skip"]]
    return f"{len(rows)} skipped: " + ", ".join(f"{label(r)} ({r['skip'].split(':')[0]})" for r in rows)


# --- 3: broken files -------------------------------------------------------------------------------------------------

def flipped(raw, lines):
    """The other shape: an object's text as a list holding it, a list's as an object holding it; a JSON lines file
    each line so."""
    def one(text):
        try:
            data = json.loads(text)
        except ValueError:
            return text
        return json.dumps({"items": data} if isinstance(data, list) else [data], ensure_ascii=False)
    text = raw.decode("utf-8-sig", "replace")
    if lines:
        return "".join(one(ln) + "\n" for ln in text.splitlines() if ln.strip()).encode("utf-8")
    return one(text).encode("utf-8")


def variants(path):
    """{name: bytes or None (missing)} for one file a row reads."""
    if os.path.isdir(path):
        return {"missing": None}
    with open(path, "rb") as f:
        raw = f.read()
    half = len(raw) // 2
    out = {"missing": None, "0 bytes": b"", "BOM": codecs.BOM_UTF8 + raw,
           "a byte that is no UTF-8": raw[:half] + b"\xff" + raw[half:]}
    if path.endswith((".json", ".jsonl")):
        out.update({"cut": raw[:half], "the other shape": flipped(raw, path.endswith(".jsonl")),
                    "null": b"null\n"})
    return out


def names_it(line, path, token):
    """A fault line says what is wrong when it names the file: its name, its env key or its folder's."""
    base = os.path.basename(path)
    return any(w and w.lower() in line.lower() for w in (base, os.path.splitext(base)[0], token,
                                                        os.path.basename(os.path.dirname(path))))


def own_call(scripts, work, base, row, layout, plain):
    def job():
        case = Case(work, base, scripts, row)
        try:
            log = os.path.join(case.root, "audit.json")
            code, out, err = case.run(row["s"], row["a"], env_arg=row["e"], stdin=row["stdin"], audit=log)
            plain[(layout, id(row))] = (code, norm(out, case.home))
            if traced(out, err) or code != exit_of(row, layout):
                return [f"{label(row)} | its own call ({layout}) | exit {code}, not {exit_of(row, layout)}: "
                        f"{last_line(out, err)}"]
            try:
                with open(log, encoding="utf-8") as f:
                    opened = json.load(f)
            except (OSError, ValueError):
                return [f"{label(row)} | its own call ({layout}) | no audit of its reads"]
            finally:
                if os.path.exists(log):
                    os.remove(log)
            more = unlisted_reads(case.home, row, layout, opened)
            if more:
                return [f"{label(row)} | its own call ({layout}) | reads what its row does not list: {', '.join(more)}"]
            return []
        finally:
            case.done()
    return job


def file_case(scripts, work, base, row, layout, token, name, plain):
    def job():
        case = Case(work, base, scripts, row)
        try:
            path = rec_path(case.home, token, layout)
            if path is None or not os.path.exists(path):
                return []
            content = variants(path)[name]
            if content is None:
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            else:
                write(path, content)
            before = case.state()
            code, out, err = case.run(row["s"], row["a"], env_arg=row["e"], stdin=row["stdin"])
            after = case.state()
            what = f"{token} {name}"
            line = last_line(out, err)
            if code is None:
                return [f"{label(row)} | {what} | {err}"]
            if traced(out, err):
                return [f"{label(row)} | {what} | a traceback: {line[:160]}"]
            if name == "BOM" and (code, norm(out, case.home)) != plain.get((layout, id(row))):
                return [f"{label(row)} | {what} | not what the plain file gives: exit {code}: {line[:120]}"]
            # An exit other than 0 says what is wrong: a file that is there and broken is named by the last line (by
            # some line, when the row's own call ends so too); a missing file may read as none, and a JSON lines log
            # leaves a broken line out (0.81.1), and the command then ends for its own reason, in a line. One that
            # did as its own call did needed no such file.
            same = (code, norm(out, case.home)) == plain.get((layout, id(row)))
            if token in row["late"] and name != "BOM":
                if code == 1 and any(ln.startswith("FAILED ") for ln in out.splitlines()) and "lock freed" in out:
                    return []
                return [f"{label(row)} | {what} | exit {code}, no FAILED line or the lock kept: {line[:140]}"]
            said = line if code != exit_of(row, layout) else out + "\n" + err
            lenient = name == "missing" or path.endswith(".jsonl")
            if code != 0 and not same and not (lenient and line) and not names_it(said, path, token):
                return [f"{label(row)} | {what} | exit {code}, a last line that names no file: {line[:140]}"]
            # A broken file read as an empty answer with exit 0: the plain run's output, or a line naming the file by
            # its own name or its env key, case kept (a command that goes on by design for this file: its row's
            # goes_on names the file and why).
            if code == 0 and not same and not lenient and name != "BOM" and token not in row["goes_on"] \
                    and not any(w in out + err for w in (os.path.basename(path), token)):
                return [f"{label(row)} | {what} | exit 0, another output and no line naming the file: {line[:120]}"]
            if code != 0 and changed(before, after):
                return [f"{label(row)} | {what} | exit {code} and changed {', '.join(changed(before, after)[:3])}"]
            return []
        finally:
            case.done()
    return job


def files_jobs(scripts, homes, work, layout, plain):
    """(the rows' own calls, which the BOM cases compare with; the cases; their count)."""
    base = homes[layout]
    rows = live(layout)
    first = [guarded(r, "own call", own_call(scripts, work, base, r, layout, plain)) for r in rows]
    jobs, logged = [], set()
    for row in rows:
        # The new layout differs in its records file alone (jobs.json): every other file is the old layout's case.
        # The change log is read by recordlib's save alone (rev: its last line's number), whatever the command: its
        # cases run on each script's first writing row (the time the part may take, B8).
        tokens = [t for t in row["r"] if (layout == "old" or t == "TRACKER")
                  and (t != "CHANGES_LOG" or row["s"] not in logged)]
        if "CHANGES_LOG" in tokens:
            logged.add(row["s"])
        for token in [t for t in tokens if not t.endswith("/")]:
            path = rec_path(base, token, layout)
            if "{DATE}" in token:  # a file its first calls make (a tune run's): the variants of its kind
                names = ["missing", "0 bytes", "BOM", "a byte that is no UTF-8", "cut", "the other shape", "null"]
            elif path is None or not os.path.exists(path):
                continue
            else:
                names = list(variants(path))
            for name in names:
                jobs.append(guarded(row, f"{token} {name}", file_case(scripts, work, base, row, layout, token, name,
                                                                       plain)))
    return first, jobs, len(first) + len(jobs)


# --- 4: wrong arguments ----------------------------------------------------------------------------------------------

def wrong(row):
    """{case: (argv, with --env)} of a row."""
    a, word = row["a"], [row["c"]] if row["c"] else []
    out = {"--help": (["--help"] + word, False), "--env as the last word": (a + ["--env"], False)}
    if len(a) > len(word) and row["bare"]:
        out["no argument"] = (word, False)
    if row["d"] is not None and a[:row["d"]] + a[row["d"] + 1:] != word:
        out["its last argument dropped"] = (a[:row["d"]] + a[row["d"] + 1:], True)
    if row["v"] is not None:
        out[f"{a[row['v']]} as the last word"] = (a[:row["v"]] + a[row["v"] + 2:] + [a[row["v"]]], True)
    if row["n"] is not None:
        key, eq, _ = a[row["n"]].rpartition("=")
        out["a word for a number or a date"] = (a[:row["n"]] + [key + eq + "soon"] + a[row["n"] + 1:], True)
    if row["f"] is not None:
        out["a path that does not exist"] = (a[:row["f"]] + ["{W}/no-such/file.json"] + a[row["f"] + 1:], True)
    return out


def usage_lines(script, word):
    sys.path.insert(0, SCRIPTS)
    import ast
    import cli
    with open(os.path.join(SCRIPTS, script), encoding="utf-8") as f:
        doc = ast.get_docstring(ast.parse(f.read()), clean=False)
    found = cli.entries(doc, script)
    # A command word --help does not list (profilelib.py's, cenk-base's): the script's first usage line.
    return [u for c, u, _ in found if c == word] or [u for _, u, _ in found[:1]]


def arg_case(scripts, work, base, row, name, argv, env_arg):
    def job():
        case = Case(work, base, scripts, row)
        try:
            before = case.state()
            code, out, err = case.run(row["s"], argv, env_arg=env_arg and row["e"], stdin=row["stdin"])
            after = case.state()
            line = last_line(out, err)
            if code is None:
                return [f"{label(row)} | {name} | {err}"]
            if traced(out, err):
                return [f"{label(row)} | {name} | a traceback: {line[:160]}"]
            if name == "--help":
                want = usage_lines(row["s"], row["c"])[:1]
                flat = " ".join(out.split())
                if code != 0 or not want or " ".join(want[0].split()) not in flat:
                    return [f"{label(row)} | --help | exit {code}, its usage line not printed: {line[:120]}"]
                return []
            if code == 0:
                return [f"{label(row)} | {name} | exit 0: {line[:140]}"]
            if not line:
                return [f"{label(row)} | {name} | exit {code} and no line"]
            if changed(before, after):
                return [f"{label(row)} | {name} | exit {code} and changed {', '.join(changed(before, after)[:3])}"]
            return []
        finally:
            case.done()
    return job


def args_jobs(scripts, homes, work, layout, plain):
    jobs = [guarded(row, name, arg_case(scripts, work, homes[layout], row, name, argv, env_arg))
            for row in live(layout) for name, (argv, env_arg) in wrong(row).items()]
    return [], jobs, len(jobs)


# --- 5: the console --------------------------------------------------------------------------------------------------

def records_of(home):
    """The records' text, the clock out of it."""
    out = {}
    for rel, raw in tree(home).items():
        if rel.startswith(("apply/", "career-records/")) and rel.endswith(".json") and raw is not None:
            out[rel] = re.sub(r"\d\d:\d\d(:\d\d(\.\d+)?)?", "<t>", raw.decode("utf-8", "replace"))
    return out


def console_case(scripts, work, base, row):
    def job():
        runs = {}
        for cp in ("utf-8", "cp1252"):
            case = Case(work, base, scripts, row)
            try:
                code, out, err = case.run(row["s"], row["a"], env_arg=row["e"], stdin=row["stdin"], console=cp)
                runs[cp] = (code, out, err, records_of(case.home))
            finally:
                case.done()
        code, out, err, recs = runs["cp1252"]
        line = last_line(out, err)
        if traced(out, err):
            return [f"{label(row)} | cp1252 | a traceback: {line[:160]}"]
        if code != runs["utf-8"][0]:
            return [f"{label(row)} | cp1252 | exit {code}, the UTF-8 run's {runs['utf-8'][0]}: {line[:120]}"]
        if row["w"] and recs != runs["utf-8"][3]:
            diff = sorted(k for k in set(recs) | set(runs["utf-8"][3]) if recs.get(k) != runs["utf-8"][3].get(k))
            return [f"{label(row)} | cp1252 | records not the UTF-8 run's: {', '.join(diff[:3])}"]
        return []
    return job


def console_jobs(scripts, homes, work, layout, plain):
    jobs = [guarded(row, "cp1252", console_case(scripts, work, homes[layout + "-u"], row))
            for row in live(layout) if row["p"] and "TRACKER" in row["r"]]  # the names are the tracker's
    return [], jobs, len(jobs)


# --- 6: two writers --------------------------------------------------------------------------------------------------

# kind: (its file, the two writers' calls of round k: each writes a row that holds its token, which the file then
# holds); jobs (the new layout's) for the tracker on the new layout.
WRITERS = {
    "tracker": ("apply/targets.json", lambda t: ["track.py", "add", t, "Zeta Labs", f"Role {t}", f"https://example.com/{t}"]),
    "pipeline": ("apply/pipeline.json", None),
    "logins": ("apply/logins.json", lambda t: ["logins.py", "set", f"Site{t}", "needs-sign-in", "a reset"]),
    "questions": ("apply/questions.json", lambda t: ["questions.py", "add", "general", f"Which {t} first?"]),
    "sessions": ("apply/sessions.json", lambda t: ["sessions.py", "add", f"local_{t}", f"name={t.lower()}"]),
    "employer-checks": ("apply/employer-checks.json",
                        lambda t: ["employer.py", "record", f"Firm {t}", "defence", "clear",
                                   "source=https://example.com/f"]),
    "searches": ("apply/searches.json", lambda t: ["searches.py", "add", f"Board {t}", "java", "alert=no"]),
    "changes": ("apply/changes.jsonl", lambda t: ["track.py", "add", t, "Zeta Labs", f"Role {t}",
                                                  f"https://example.com/{t}"]),
    "career": ("career-records/career.json", lambda t: ["career_view.py", "set", f"note_{t.lower()}", '"x"', "--new-key"]),
}


SLOW = {"CENK_JOBS_LOCK_WAIT": "60"}  # a writer waits for the other's lock up to a minute (a slow machine)


def pipeline_writer(t):
    job = "J1" if t.endswith("a") else "J3"
    return ["track.py", "step", job, "add", f"name=Call {t}", f"date={SOON}"]


def writers_case(scripts, work, base, kind, layout):
    def job():
        file, make = WRITERS[kind]
        make = make or pipeline_writer
        if kind == "tracker" and layout == "new":
            file = "apply/jobs.json"
        case = Case(work, base, scripts, {"pre": [], "s": "", "c": "", "a": []})
        bad = []
        try:
            for k in range(10):
                tokens = [f"W{k}a", f"W{k}b"]
                procs = []
                for t in tokens:
                    argv = make(t)
                    cmd = [sys.executable, "-I", os.path.join(scripts, argv[0]), *argv[1:], "--env",
                           env_file(case.home)]
                    procs.append(subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                  stdin=subprocess.DEVNULL, cwd=case.root,
                                                  env=child_env(case.root, case.home, SLOW)))
                said = [tuple(x.decode("utf-8", "replace") for x in p.communicate(timeout=120)) for p in procs]
                text = (read_held(os.path.join(case.home, *file.split("/"))) or b"").decode("utf-8", "replace")
                for t, p, (out, err) in zip(tokens, procs, said):  # read once both ended
                    held = (t if kind != "career" else f"note_{t.lower()}") in text
                    if traced(out, err):
                        bad.append(f"{kind} ({layout}) | round {k + 1} | a traceback: {last_line(out, err)[:140]}")
                    elif not ((p.returncode == 0 and held) or (p.returncode == 3 and "STALE" in err)):
                        bad.append(f"{kind} ({layout}) | round {k + 1} | {t}: exit {p.returncode}, in the file: "
                                   f"{held}: {last_line(out, err)[:120]}")
            tmps = [rel for rel in tree(case.home) if rel.endswith(".tmp")]
            if tmps:
                bad.append(f"{kind} ({layout}) | tmp files left | {', '.join(tmps[:3])}")
            return bad
        finally:
            case.done()
    return job


def read_held(path):
    """A record's bytes, tried for about a second while another program holds it (Windows: a replace a moment ago)."""
    for n in range(20):
        try:
            with open(path, "rb") as f:
                return f.read()
        except PermissionError:
            time.sleep(0.05)
    return None


def coordinator_case(scripts, work, base, layout):
    """The coordinator's lock (.coordinator.lock in the main folder): two sessions take it in the same moment, 10
    rounds; each round exactly one "lock: <sid>" (exit 0) and one refusal (exit 1), then the holder frees it."""
    def job():
        case = Case(work, base, scripts, {"pre": [], "s": "", "c": "", "a": []})
        bad = []
        try:
            for k in range(10):
                sids = [f"local_w{k}a", f"local_w{k}b"]
                procs = [subprocess.Popen([sys.executable, "-I", os.path.join(scripts, "sessions.py"), "lock", sid,
                                           "--env", env_file(case.home)], stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, cwd=case.root,
                                          env=child_env(case.root, case.home, SLOW)) for sid in sids]
                said = [tuple(x.decode("utf-8", "replace") for x in p.communicate(timeout=120)) for p in procs]
                codes = [p.returncode for p in procs]
                took = [sid for sid, (out, _) in zip(sids, said) if f"lock: {sid}" in out.splitlines()]
                refused = [sid for sid, (out, _) in zip(sids, said) if "another coordinator holds the lock" in out]
                if any(traced(out, err) for out, err in said):
                    bad.append(f"coordinator lock ({layout}) | round {k + 1} | a traceback: "
                               f"{next(last_line(o, e) for o, e in said if traced(o, e))[:140]}")
                elif sorted(codes) != [0, 1] or len(took) != 1 or len(refused) != 1:
                    bad.append(f"coordinator lock ({layout}) | round {k + 1} | exits {codes}, took {took}, refused "
                               f"{refused}")
                for sid in took:
                    run(scripts, case.root, case.home, "sessions.py", ["unlock", sid])
            return bad
        finally:
            case.done()
    return job


def writers_jobs(scripts, homes, work, layout, plain):
    kinds = [k for k in WRITERS if not (layout == "new" and k == "pipeline")]
    jobs = [guarded({"s": k, "c": f"({layout})", "a": []}, "two writers", writers_case(scripts, work, homes[layout], k,
                                                                                         layout)) for k in kinds]
    jobs.append(guarded({"s": "sessions.py", "c": "lock", "a": []}, "two takes",
                        coordinator_case(scripts, work, homes[layout], layout)))
    return [], jobs, len(jobs) * 20


# --- the calls the skills make --------------------------------------------------------------------------------------

def K(where, *argv, x=None, line="", stdin="", pre=()):
    """A call as a skill or a rules file makes it (where: the file that names it), run on a main folder in the state
    a first run meets ("first": init_career_folder.py's) and a normal run ("old": the seeded made-up home). It ends 0,
    or with the exit x names for that state and a line matching line, the one the skill expects."""
    return {"where": where, "a": list(argv), "x": x or {}, "line": line, "stdin": stdin, "pre": [list(p) for p in pre]}


SEARCH, COORD, APPLY, SETUP, WRITE = ("skills/search", "skills/coordinate", "skills/apply", "skills/setup",
                                      "skills/write")
SKILL_CALLS = [
    K(SEARCH, "linkedin.py", "plan", "--dir", "{W}/linkedin"),
    K(SEARCH, "collect_postings.py", "--linkedin", "{W}/linkedin", "--out", "{W}/search.json", "--add"),
    K(SEARCH, "fetch_jd.py", "--missing", "{W}/search.json",  # 0.88.0, step 4; the collector's file, here none
      pre=[("@write", "../w/search.json", json.dumps({"companies": [{"name": "Zeta Labs", "jobs": []}]}))]),
    K(SEARCH, "searches.py", "due"),
    K(SEARCH, "searches.py", "due", "--all"),
    K(SEARCH, "searches.py", "list"),
    K(SEARCH, "searches.py", "rules", "--write"),
    K(SEARCH, "employer.py", "check", "Acme Corp"),
    K(SEARCH, "employer.py", "recheck-running"),
    K(SEARCH, "employer_lookup.py", "--file", "{W}/s.json", "--record", "--out", "{W}/lookup.json",
      pre=[("@write", "../w/s.json", json.dumps({"companies": [{"name": "Zeta Labs", "jobs": []}]}))]),
    K(SEARCH, "workflow_args.py", "--screen", "Acme Corp", "--out", "{W}/screen"),
    K(SEARCH, "usage.py", "log", "search", "ok", "3 found, 1 cleared"),
    K(COORD, "run.py", "start", "local_s1", "by-hand"),
    K(COORD, "run.py", "checks", "local_s1", pre=[("run.py", "start", "local_s1", "by-hand")]),
    K(COORD, "run.py", "turn", "local_s1", pre=[("run.py", "start", "local_s1", "by-hand")]),
    K(COORD, "run.py", "limit", "local_s1", "50", line="go on: "),
    K(SEARCH, "run.py", "limit", "local_s1", "none", line="go on: "),
    K(APPLY, "run.py", "limit", "local_s1", "50", line="go on: "),
    K("skills/tune-search", "run.py", "limit", "local_s1", "50", line="go on: "),
    K(COORD, "run.py", "problem", "local_s1", "apply", "no tab group", pre=[("run.py", "start", "local_s1", "by-hand")]),
    K(COORD, "run.py", "finish", "local_s1", "ok", pre=[("run.py", "start", "local_s1", "by-hand")]),
    K(COORD, "run.py", "prompt"),
    # 0.88.0: the run's start reads the task's text; an action held back goes through run.py held
    K(COORD, "run.py", "prompt", "{W}/task.md", "--session", "local_s1",
      pre=[("run.py", "start", "local_s1", "by-hand"), ("@write", "../w/task.md", "Run /cenk-jobs:coordinate.\n")]),
    K(COORD, "run.py", "held", "local_s1", "message", "tell apply-acme its form waits", "why=a scheduled run",
      pre=[("run.py", "start", "local_s1", "by-hand")]),
    # 0.88.0: a step the person does is a task item; a source found signed out is one too, by run.py held
    K("RULES/hiring-steps.md", "questions.py", "add", "task", "Take Acme's AI interview",
      "link=https://example.com/ai/7", "kind=ai-interview", "mail=18c2b"),
    K(SEARCH, "run.py", "held", "local_s1", "search", "Sign in to LinkedIn in Chrome", "why=signed out",
      "task=sign-in", "link=https://www.linkedin.com/login", pre=[("run.py", "start", "local_s1", "by-hand")]),
    K("skills/prepare", "linkedin.py", "messages", "2-AbC=2026-12-01T09:30"),
    K("skills/prepare", "linkedin.py", "handled", "2-AbC", "2026-12-01T09:30"),
    # 0.116.0: each session's end step names its tabs left open
    K("skills/prepare", "run.py", "tabs"),
    K(SEARCH, "run.py", "tabs"),
    K(APPLY, "run.py", "tabs"),
    K(COORD, "export_dashboard.py", "--check"),
    K(COORD, "records.py", "state", "--write"),
    # references/migrate.md (0.85.0): the dry run; the old layout and a first run's folder: one line, exit 1
    K(COORD, "employer.py", "one-verdict", x={"first": 1, "old": 1},
      line=r"one-verdict: this folder is on the old layout"),
    # references/migrate.md (0.87.0): the folder move's dry run; the old layout: one line, exit 1
    K(COORD, "move_folders.py", x={"first": 1, "old": 1},
      line=r"move_folders: the records are in the old layout: migrate_records.py first"),
    K(COORD, "sessions.py", "show"),
    K(COORD, "sessions.py", "stale-handoffs"),
    K(COORD, "sessions.py", "add", "local_ab12", "name=apply-acme"),
    K(COORD, "sessions.py", "sync", "-", "--partial",
      stdin="local_ab12\tReady " + chr(0xB7) + " Acme\tyes\tno\t2026-12-01T09:00:00Z\n"),
    K(COORD, "sessions.py", "lock", "local_c1"),
    K(COORD, "sessions.py", "unlock", "local_c1", pre=[("sessions.py", "lock", "local_c1")]),
    K(COORD, "usage.py", "due"),
    K(COORD, "usage.py", "run-due"),
    K(COORD, "variants.py", "count"),
    K(COORD, "variants.py", "order"),
    K(COORD, "track.py", "queue"),
    K(COORD, "track.py", "queue", "--plan"),
    K(COORD, "track.py", "list"),
    K(COORD, "logins.py", "sync"),
    K(COORD, "questions.py", "build", "{W}/questions"),
    K(COORD, "check_setup.py", "--needs"),
    K(COORD, "token_report.py", "--days", "1", x={"first": 1, "old": 1}, line="no transcripts for this main folder"),
    K(APPLY, "records.py", "show", "J1", x={"first": 1}, line="no job J1"),  # a first run has no job yet
    K(APPLY, "track.py", "brief", "J1", "--out", "{W}", x={"first": 1}, line="no job J1"),
    K(APPLY, "track.py", "show", "J1", "--full", x={"first": 1}, line="no job J1"),
    K(WRITE, "career_view.py", "letter", "--out", "{W}/letter.json"),  # skills/write/SKILL.md step 4
    K(WRITE, "fetch_jd.py", "J1", "--force"),  # skills/write/SKILL.md, the posting still open
    K(SETUP, "check_setup.py", "--all", x={"first": 1, "old": 1}, line=r"setup check: \d+ ok"),  # its FAIL lines
    K(SETUP, "choices.py", "show"),
    K(SETUP, "choices.py", "fit", "--set", "work_languages=Java"),
    K(SETUP, "profilelib.py", "home"),
    K(SETUP, "profilelib.py", "coordinator"),
    K(SETUP, "profilelib.py", "full", "--common", x={"first": 1, "old": 1},
      line=r"nothing was written\. Ask the person first|[Nn]o profile"),  # the permissions listed; a yes first
    K(SETUP, "career_view.py", "pay", "Rome", "--set", "50000 EUR"),
    K(SETUP, "tune.py", "start"),
    # 0.89.0: the roles from the record; Mercor's agent row made from it (no role term in either state's record: its
    # one line, nothing written); refine after the fit results
    K(SETUP, "searches.py", "terms", "--all", "--generate"),
    K(SEARCH, "searches.py", "add", "Mercor", "--generated", "alert=no", x={"first": 1, "old": 1},
      line="no term from the record for Mercor"),
    K(SEARCH, "searches.py", "refine", "--apply"),
]


def skill_case(scripts, work, base, call, state):
    def job():
        case = Case(work, base, scripts, {"pre": call["pre"], "s": call["a"][0], "c": "", "a": call["a"]})
        try:
            code, out, err = case.run(call["a"][0], call["a"][1:], stdin=call["stdin"])
            line = last_line(out, err)
            want = call["x"].get(state, 0)
            name = f"{' '.join(call['a'][:2])} | {state} run ({call['where']})"
            if code is None or traced(out, err):
                return [f"{name} | {err if code is None else 'a traceback: ' + line[:140]}"]
            if code != want or (want and not re.search(call["line"], out + "\n" + err)):
                return [f"{name} | exit {code}, not {want}: {line[:140]}"]
            return []
        finally:
            case.done()
    return job


def skills_jobs(scripts, homes, work, layout, plain):
    jobs = [guarded({"s": c["a"][0], "c": " ".join(c["a"][1:2]), "a": []}, state,
                    skill_case(scripts, work, homes[state], c, state))
            for c in SKILL_CALLS for state in ("first", "old")]
    return [], jobs, len(jobs)


# --- every kind in one pool -----------------------------------------------------------------------------------------

JOBS = {"files": files_jobs, "args": args_jobs, "console": console_jobs, "writers": writers_jobs,
        "skills": skills_jobs}


def run_kinds(home, work, pairs):
    """{(kind, layout): (fault lines, cases)} of every kind and layout in pairs, their cases in one pool: the own
    calls first (the BOM cases compare with them), then the rest, the long writers' rounds at its head."""
    scripts, homes = bases(home, work)
    plugin_before = stats(os.path.dirname(scripts))  # the one copy every case runs: a script that writes into it
    plain, built = {}, {}
    for kind, layout in pairs:
        built[(kind, layout)] = JOBS[kind](scripts, homes, work, layout, plain)
    out = {key: [] for key in built}
    # The two-writers rounds first, alone (CR-019: a round on a loaded machine must not fail with the code right),
    # then the own calls (the BOM cases compare with them), then the rest.
    writing = [(key, job) for key, parts in built.items() if key[0] == "writers" for job in parts[1]]
    rest = [(key, job) for key, parts in built.items() if key[0] != "writers" for job in parts[1]]
    for batch in (writing, [(key, job) for key, parts in built.items() for job in parts[0]], rest):
        workers = runguard.workers()  # 0.123.0: min(4, CPU count), 2 inside a parallel.py part
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for (key, _), lines in zip(batch, ex.map(lambda kj: kj[1](), batch)):
                out[key] += lines
    moved = changed(plugin_before, stats(os.path.dirname(scripts)))
    if moved:  # named under the first kind: a write into the plugin's own folder crosses into every case
        out[next(iter(built))] += [f"the plugin's folder | written by a case | {', '.join(moved[:5])}"]
    return {key: (out[key], built[key][2]) for key in built}


# Wrong arguments end before a record is read: their cases run on the old layout alone (the time, B8).
PAIRS = [(k, layout) for layout in ("old", "new") for k in ("files", "args", "console", "writers")
         if (k, layout) != ("args", "new")] + [("skills", "old")]  # the skills' calls: a first and a normal run


def all_kinds(home, work):
    """Every kind and layout at once; each one's lines saved as <work>/results/<kind>-<layout>.txt for result."""
    began = time.monotonic()
    folder = os.path.join(work, "results")
    shutil.rmtree(folder, ignore_errors=True)
    found = run_kinds(home, work, PAIRS)
    os.makedirs(folder)
    for (kind, layout), (lines, ran) in found.items():
        write(os.path.join(folder, f"{kind}-{layout}.txt"), "\n".join(lines + [f"{len(lines)} of {ran}"]) + "\n")
        print(f"{kind} ({layout}): {len(lines)} of {ran} cases failed")
    print(f"took {time.monotonic() - began:.0f} s")
    return 0


def result(work, kind, layout):
    """The lines all_kinds saved for one kind and layout: the check of that kind."""
    path = os.path.join(work, "results", f"{kind}-{layout}.txt")
    if not os.path.isfile(path):
        print(f"no result for {kind} ({layout}): commands.py all did not end")
        return 1
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    found, ran = lines[:-1], int(lines[-1].split(" of ")[1])
    return report(found, ran, time.monotonic())


# --- 7: greps over scripts/ ------------------------------------------------------------------------------------------
# Each grep's allowed places: (file, the line's text, stripped, the reason). A hit not listed fails with file and line.
# Left out as too blunt (tests/commands.py's report, 0.83.0): every open(..., "w"/"a"), shutil.copy/move and os.rename
# (82 places, most a script's own output file: a page, a brief, a PDF, an appended log), and ["id"] of a row (366
# places, most on rows already filtered).
REPLACES = [  # os.replace( outside recordlib: a whole file is written through recordlib.write_file
    ("migratelib.py", "os.replace(marker_path + \".tmp\", marker_path)",
     "the migration's marker is synced to disk (fsync) before its replace"),
    ("newlayout.py", "os.replace(tmp, path)", "the store's own write of jobs.json and the prep files, under its lock"),
    ("statusline.py", "os.replace(tmp, opts[\"--out\"])",
     "the copy in the main folder runs alone, with no recordlib beside it"),
    ("vectors.py", "os.replace(tmp, self.file)", "a cache of vectors (binary) beside the model, never a record"),
    ("vectors.py", 'os.replace(os.path.join(folder, ours + ".tmp"), os.path.join(folder, ours))',
     "the model's own files (binary), on this computer only"),
]
UTF8 = [  # open(..., encoding="utf-8") of a file read: none since 0.88.0 (every read is utf-8-sig, a BOM or not)
]
DECODES = [  # bytes decoded as utf-8 by hand: a web answer, the plugin's own file, or a BOM read away before
    ("fetch_jd.py", 'return raw.decode("utf-8", errors="replace")', "a web answer whose charset Python does not know"),
    ("tune.py", 'recordlib.write_file(backup, before.decode("utf-8"))', "a backup byte for byte: it keeps the BOM"),
    ("fx.py", 'text = resp.read().decode("utf-8")', "the ECB's web answer"),
    ("migrate_records.py", 'text = raw.decode("utf-8", "replace")', "a child script's output"),
    ("newlayout.py", 'raw = read_bytes(index_path(records)).decode("utf-8")', "the archive's index, the store's own"),
    ("recordlib.py", 'tail = f.read().decode("utf-8", errors="replace").strip().splitlines()',
     "the change log's last 8 KB: never its first byte"),
    ("statusline.py", 'raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")', "Claude Code's input"),
    ("variants.py", 'row = json.loads(line.decode("utf-8"))', "a usage log line: the BOM read away before"),
    ("variants.py", 'return not isinstance(json.loads(line.decode("utf-8")), dict)',
     "a usage log line: the BOM read away before"),
    ("variants.py", 'recordlib.write_file(path, "".join(ln.decode("utf-8", "replace") + "\\n" for ln in kept))',
     "the log's own lines written back"),
]
JSON_LOADS = [  # json.load or json.loads with no try around it that catches ValueError
    ("collect_postings.py", "for j in json.loads(text).get(\"postings\", []):", "its caller catches the source's fault"),
    ("collect_postings.py", 'data = next_data(text) if source == "remoterocketship" else text if source == "weworkremotely" else json.loads(text)', "a source's answer: read_search catches any fault of a source as 'not read'"),
    ("collect_postings.py", 'data = json.loads(m.group(1))', "a source's answer: read_search catches any fault of a source as 'not read'"),
    ("collect_postings.py", 'board = json.loads(read(f"ashby-{m.group(1)}.json", API["ashby"].format(board=m.group(1))))', "a source's answer: read_search catches any fault of a source as 'not read'"),
    ("collect_postings.py", 'd = json.loads(read(f"greenhouse-job-{m.group(2)}.json",', "a source's answer: read_search catches any fault of a source as 'not read'"),
    ("collect_postings.py", 'rows = [r for r in json.loads(run("searches.py", "due", "--json", *since_args) or "[]") if r.get("method") == "script"]', "searches.py due --json's own output"),
    ("cost.py", "return json.load(fh)", "the plugin's own cost table"),
    ("employer_lookup.py", "return json.load(r)", "a web answer: its caller catches any fault"),
    ("fetch_jd.py", 'data = json.loads(get(f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{posting}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("fetch_jd.py", 'data = json.loads(get(f"https://{api}/v0/postings/{parts[0]}/{parts[1]}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("fetch_jd.py", 'board = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{parts[0]}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("fetch_jd.py", 'data = json.loads(get(f"https://jobs.workable.com/api/v1/jobs/{parts[1]}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("fetch_jd.py", 'data = json.loads(get(f"https://apply.workable.com/api/v3/accounts/{account}/jobs/{code}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("fetch_jd.py", 'data = json.loads(get(f"https://apply.workable.com/api/v2/accounts/{account}/jobs/{code}"))', "a board's web answer: main catches any fault of a link as 'could not read'"),
    ("init_career_folder.py", 'json.load(open(os.path.join(HERE, "..", "templates", "employer-rules.json"), '
                              'encoding="utf-8-sig")),', "the plugin's own employer-rules template"),
    ("linkedin.py", 'rows = [r for r in json.loads(cp.run("searches.py", "due", "--json", *since_args) or "[]")',
     "searches.py due --json's own output"),
    ("newlayout.py", "if read_month(records, month) != json.loads(json.dumps(lines)):", "its own text, just made"),
    ("recordlib.py", "return json.loads(raw.decode(\"utf-8-sig\"))", "_parse: every caller catches ValueError"),
    ("recordlib.py", "_schemas[kind] = json.load(f)", "the plugin's own schemas"),
    ("workflow_args.py", '"models": json.loads(run(env, "variants.py", "models") or "{}"),', "variants.py models' own output"),
    ("loginlib.py", "top = json.loads(raw.decode(\"utf-8-sig\"))  # as recordlib.load parsed it",
     "bytes recordlib.load has parsed already"),
    ("export_dashboard.py", "events = events_in(json.loads(raw))", "calendar_file: its caller names the file"),
    ("pages.py", "qs.append(dict(json.load(fh), id=name[:-5]))", "questions.py build's own files, just written"),
    ("pages.py", "status = json.load(fh)", "questions.py build's own file, just written"),
    ("employer_lookup.py", "saved = json.load(fh)", "a saved web answer of --from: main names a fault of a name"),
]


def allowed(hits, places):
    """The hits (file, line number, text) no allowed place names; an allowed place with no hit is stale."""
    left = [h for h in hits if not any(f == h[0] and t == h[2] for f, t, _ in places)]  # a line's text, never a file
    stale = [f"{f}: {t}" for f, t, _ in places if not any(h[0] == f and t == h[2] for h in hits)]
    return left, stale


def json_hits(name):
    """json.load or json.loads calls with no enclosing try (in the same function) whose handlers catch ValueError."""
    import ast
    with open(os.path.join(SCRIPTS, name), encoding="utf-8") as f:
        src = f.read()
    lines, hits = src.splitlines(), []
    catch = {"ValueError", "JSONDecodeError", "Exception", "BaseException", "UnicodeDecodeError"}

    def guards(handlers):
        for h in handlers:
            if h.type is None:
                return True
            for n in (h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]):
                if (n.attr if isinstance(n, ast.Attribute) else getattr(n, "id", "")) in catch:
                    return True
        return False

    def walk(node, guarded):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Try) and guards(child.handlers):
                for b in child.body:
                    walk(b, True)
                for part in child.handlers + child.orelse + child.finalbody:
                    walk(part, guarded)
                continue
            inner = False if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) else guarded
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute) and not inner \
                    and child.func.attr in ("load", "loads") and getattr(child.func.value, "id", "") == "json":
                hits.append((name, child.lineno, lines[child.lineno - 1].strip()))
            walk(child, inner)
    walk(ast.parse(src), False)
    return hits


def greps():
    began = time.monotonic()
    names = sorted(n for n in os.listdir(SCRIPTS) if n.endswith(".py"))
    found, ran = [], 0
    replaces, utf8, decodes = [], [], []
    for name in names:
        with open(os.path.join(SCRIPTS, name), encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                text = line.strip()
                if text.startswith("#"):
                    continue
                if name != "recordlib.py" and "os.replace(" in text.split("#")[0]:
                    replaces.append((name, n, text))
                # either quote; a write (its mode after the path) is no read
                if re.search(r"open\(.*encoding=[\"']utf-8[\"'][,)]", text) and not re.search(
                        r", [\"'](w|a|wb|ab|x)[\"'][,)]", text):
                    utf8.append((name, n, text))
                if re.search(r"\.decode\([\"']utf-8[\"'][,)]", text):
                    decodes.append((name, n, text))
    loads = [h for name in names for h in json_hits(name)]
    for what, hits, places in (("a whole file written outside recordlib.write_file (os.replace)", replaces, REPLACES),
                               ("a read of a person's file as utf-8 (utf-8-sig reads a BOM)", utf8, UTF8),
                               ("bytes decoded as utf-8 (utf-8-sig reads a BOM)", decodes, DECODES),
                               ("json.load with no ValueError caught", loads, JSON_LOADS)):
        left, stale = allowed(hits, places)
        ran += len(hits)
        found += [f"{f}:{n} | {what} | {t[:100]}" for f, n, t in left]
        found += [f"tests/commands.py | {what} | an allowed place with no hit: {s[:100]}" for s in stale]
    for name in mains():
        ran += 1
        with open(os.path.join(SCRIPTS, name), encoding="utf-8") as f:
            if "reconfigure(" not in f.read():
                found.append(f"{name} | prints with no stdout.reconfigure | a cp1252 console ends a print in a fault")
    return report(found, ran, began)


# --- main ------------------------------------------------------------------------------------------------------------

if __name__ == "__main__":
    check = sys.argv[1]
    if check == "skips":
        print(skips())
        sys.exit(0)
    if check == "owners":
        print(owners())
        sys.exit(0)
    if check == "greps":
        sys.exit(greps())
    if check == "result":  # commands.py result <kind> <layout> <work folder>
        sys.exit(result(os.path.abspath(sys.argv[4]), sys.argv[2], sys.argv[3]))
    made_up, work = os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    os.makedirs(work, exist_ok=True)
    if check == "table":
        found = table(made_up, work)
        code = report(found, len(ROWS), time.monotonic())
        print(owners())
        sys.exit(code)
    if check == "all":
        sys.exit(all_kinds(made_up, work))
    began = time.monotonic()  # one kind and layout alone (while fixing)
    one = (check, sys.argv[4] if len(sys.argv) > 4 else "old")
    lines, ran = run_kinds(made_up, work, [one])[one]
    sys.exit(report(lines, ran, began))
