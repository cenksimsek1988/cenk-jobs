#!/bin/sh
# Tests for the cenk-jobs scripts, on a made-up job search in a throwaway folder: one PASS or FAIL line per check.
# Why: the tracker's split into summary rows and detail files, the employer decisions and the small scripts must keep
# working on both tracker shapes, and no check may ever touch a real record.
# Usage: sh tests/run.sh          (PYTHON=<python> sh tests/run.sh to pick the interpreter)
# The profile is read through the base plugin cenk-base: CENK_BASE_SRC names its folder, else the session's
# CENK_BASE, else a cenk-base folder beside this repository's main checkout. Example: CENK_BASE_SRC=../cenk-base.
# Exit 0: every check passed. 1: at least one failed. 2: the tests could not start.
# Safety: every script runs with --env <throwaway folder>/<home>/job-search.env and JOB_SEARCH_ENV points there too,
# from a working folder inside the throwaway folder, so no real job-search.env can be found. CENK_HOME always names a
# folder inside the throwaway folder (use() sets each home's own) and the Claude config folder is a throwaway one, so
# no real profile is read or written; use() stops the tests when the cenk folder is anywhere else. The folder is
# removed on exit.
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
S="$HERE/../plugins/cenk-jobs/scripts"
[ -f "$S/track.py" ] || { echo "cannot find the scripts beside $HERE" >&2; exit 2; }
BASE_SRC=${CENK_BASE_SRC:-${CENK_BASE:-}}
if [ -z "$BASE_SRC" ]; then
    common=$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) &&
        BASE_SRC="$(dirname "$(dirname "$common")")/cenk-base"
fi
unset CENK_HOME CENK_PROFILE CENK_BASE
[ -f "${BASE_SRC:-}/lib/profile.py" ] || { echo "cannot find cenk-base (${BASE_SRC:-none}): set CENK_BASE_SRC" >&2; exit 2; }

PY=${PYTHON:-}
if [ -z "$PY" ]; then
    for cand in python3 python; do
        if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import sys" >/dev/null 2>&1; then PY=$cand; break; fi
    done
fi
[ -n "$PY" ] || { echo "no python found: set PYTHON" >&2; exit 2; }

T=$(mktemp -d) || exit 2
trap 'rm -rf "$T"' EXIT INT TERM HUP
# Windows programs need the C:/ form of a Git Bash path; elsewhere cygpath does not exist.
win() { cygpath -m "$1" 2>/dev/null || echo "$1"; }
T=$(win "$T")
S=$(win "$(cd "$S" && pwd)")
cd "$T" || exit 2
CLAUDE_CONFIG_DIR="$T/claude-config"
CENK_BASE=$(win "$(cd "$BASE_SRC" && pwd)")
CENK_HOME="$T/no-cenk-home"
export CLAUDE_CONFIG_DIR CENK_BASE CENK_HOME
unset CLAUDE_PLUGIN_OPTION_PROFILE_PATH

PASSED=0
FAILED=0
pass() { PASSED=$((PASSED + 1)); echo "PASS $1"; }
fail() { FAILED=$((FAILED + 1)); echo "FAIL $1"; }
# check "<name>" <command ...>: PASS when the command exits 0; on FAIL its first lines follow, indented.
check() {
    name=$1
    shift
    if "$@" >"$T/last.out" 2>&1; then pass "$name"; else fail "$name"; head -n 6 "$T/last.out" | sed 's/^/     /'; fi
}

# A helper for the checks: values in JSON files, the split round trip, flat_jobs. Path syntax: a.b.0.c, id=J1 picks
# the list item whose id is J1.
cat >"$T/q.py" <<'PYEOF'
import copy
import json
import os
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
import trackerlib as tl  # noqa: E402
import employerlib as el  # noqa: E402


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def walk(data, path):
    for key in [k for k in path.split(".") if k]:
        if isinstance(data, list):
            if "=" in key:
                name, value = key.split("=", 1)
                data = next(x for x in data if str(x.get(name)) == value)
            else:
                data = data[int(key)]
        else:
            data = data[key]
    return data


def strip_details(tracker):
    tracker = copy.deepcopy(tracker)
    for c in tracker.get("companies", []):
        c.pop("details", None)
        for j in c.get("jobs", []):
            j.pop("details", None)
    for j in tracker.get("jobs", []):
        j.pop("details", None)
    return tracker


cmd = sys.argv[1]
if cmd == "roundtrip":  # q.py roundtrip <original> <split tracker>
    original, split = load(sys.argv[2]), sys.argv[3]
    merged = tl.expand(load(split), split)
    sys.exit(0 if strip_details(merged) == original else 1)
if cmd == "flat":  # q.py flat <original> <split tracker>: the same rows, but for what moved into the details
    drop = ("prep", "history", "earlier", "details", "prep_apply_url")
    one = [{k: v for k, v in r.items() if k not in drop} for r in tl.flat_jobs(load(sys.argv[2]))]
    two = [{k: v for k, v in r.items() if k not in drop} for r in tl.flat_jobs(load(sys.argv[3]))]
    sys.exit(0 if one and one == two else 1)
if cmd == "lookupkeys":  # q.py lookupkeys "<name>" a,b: the lookup keys of the name are exactly these
    sys.exit(0 if sorted(el.keys(sys.argv[2])) == sorted(sys.argv[3].split(",")) else 1)
if cmd == "keys":  # q.py keys <file> a,b,c: the top-level keys are exactly these
    sys.exit(0 if sorted(load(sys.argv[2])) == sorted(sys.argv[3].split(",")) else 1)
if cmd == "nostatus":  # q.py nostatus <file> <path to checks> <status>: no check has this status
    sys.exit(0 if all(c.get("status") != sys.argv[4] for c in walk(load(sys.argv[2]), sys.argv[3]).values()) else 1)
# q.py <file> <path> eq|ne|len|absent|present [value]
path, node, op = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    value, found = walk(load(path), node), True
except (KeyError, IndexError, StopIteration):
    value, found = None, False
if op == "absent":
    sys.exit(0 if not found else 1)
if op == "present":
    sys.exit(0 if found else 1)
want = sys.argv[4]
if op == "eq":
    sys.exit(0 if found and str(value) == want else 1)
if op == "ne":
    sys.exit(0 if found and str(value) != want else 1)
if op == "len":
    sys.exit(0 if found and len(value) == int(want) else 1)
sys.exit(2)
PYEOF
SCRIPTS=$S
export SCRIPTS
q() { "$PY" -I "$T/q.py" "$@"; }

# --- the made-up fixture -------------------------------------------------------------------------------------------
PAD=$(awk 'BEGIN { for (i = 0; i < 150; i++) printf "padding " }')

# mkhome <dir> <tracker shape: old|flat>: a job search folder for Jane Doe, with the older {companies} tracker or the flat one.
mkhome() {
    h=$1
    mkdir -p "$h/apply" "$h/career-records"
    cat >"$h/job-search.env" <<EOF
PERSON_NAME=Jane Doe
NAME_ON_CV=JANE DOE
CONTACT_LINE=jane@example.com
RECORDS_DIR=career-records
CVS_DIR=CVs
CV_VERSIONS_DIR=CVs/versions
CERTIFICATES_DIR=certificates
APPLICATIONS_DIR=job-applications
LETTERS_DIR=apply/letters
LETTER_BODIES_DIR=apply/bodies
MASTER_RECORD=career-records/career.json
TRACKER=apply/targets.json
PIPELINE=apply/pipeline.json
LOGINS=apply/logins.json
QUESTIONS=apply/questions.json
SEARCHES=apply/searches.json
EMPLOYER_CHECKS=apply/employer-checks.json
EOF
    echo '{}' >"$h/apply/pipeline.json"
    mkdir -p "$h/profile"
    cat >"$h/profile/profile.json" <<EOF
{"person": {"name": "Jane Doe", "email": "jane@example.com", "phone": "+39 06 0000 0000", "birth_date": "1990-01-02",
            "address": "1 Example Street, Rome", "languages": [{"language": "English", "level": "native"}]},
 "private": {"diet": {"answer": "vegetarian", "words": "veggie", "date": "2026-11-01", "source": "chat"}},
 "contacts": {"referee-sam": {"name": "Sam Example", "role": "manager", "email": "sam@example.com",
                              "agreed_on": "2026-11-01", "source": "chat"}}}
EOF
    echo '{"logins": []}' >"$h/apply/logins.json"
    cat >"$h/career-records/career.json" <<EOF
{"profile": {"name": "Jane Doe"}, "skills": ["Java"], "languages": ["English"],
 "preferences": {"employer_rules": {"note": "made up"}, "locations": ["Rome"], "pay": {"min": 1}},
 "decisions": [], "form_answers": {"notice_period": "1 month"}, "cv_rules": [], "never_claim": ["a PhD"],
 "private_extra": "not for letters"}
EOF
    if [ "$2" = old ]; then
        cat >"$h/apply/targets.json" <<EOF
{"companies": [
 {"name": "Acme Corp", "verdict": "allow", "origin": "search",
  "hits": [{"criterion": "A", "finding": "Acme builds weapons", "source_url": "https://example.com/f"}],
  "not_counted": ["Acme sponsors a club"], "ties_for_jane": ["Acme has a partner firm"],
  "jobs": [{"id": "J1", "title": "Engineer", "url": "https://example.com/j1", "status": "pending", "applied": "",
            "outcome": "added", "history": [{"date": "2026-11-01", "status": "found", "outcome": "added"}],
            "prep": {"id": "J1", "title": "Senior Engineer", "apply_url": "https://example.com/apply/1",
                     "platform": "Workday", "needs_jane": ["Phone number"],
                     "answers": [{"question": "Notice period", "answer": "1 month"}], "reason": "fits ${PAD}"}}]},
 {"name": "Beta Ltd", "verdict": "exclude", "hits": [],
  "jobs": [{"id": "J2", "title": "Analyst", "url": "https://www.linkedin.com/jobs/view/1234567890/?trackingId=abc",
            "status": "excluded", "outcome": "employer excluded", "apply_url": "https://example.com/a2",
            "prep": {"id": "J2", "apply_url": "https://example.com/other2"}}]},
 {"name": "Gamma Inc", "verdict": "discuss",
  "jobs": [{"id": "J3", "title": "Designer", "url": "https://example.com/j3", "status": "found", "outcome": ""}]},
 {"name": "Epsilon Co", "verdict": "allow",
  "jobs": [{"id": "E1", "title": "Tester", "url": "https://example.com/e1", "status": "found", "outcome": ""}]}
]}
EOF
    else
        cat >"$h/apply/targets.json" <<EOF
{"jobs": [
 {"id": "F1", "company": "Acme Corp", "title": "Developer", "url": "https://example.com/f1", "status": "needs-person",
  "note": "waiting for a phone number", "history": [{"date": "2026-11-01", "status": "found", "note": "added"}]},
 {"id": "F2", "company": "Beta Ltd", "title": "Analyst", "url": "https://www.linkedin.com/jobs/view/1234567890/?trackingId=abc",
  "status": "found", "note": ""}
]}
EOF
    fi
}

# Every script gets its env file explicitly; JOB_SEARCH_ENV is only the second line of defence. Each home's cenk
# folder is its profile/ (CENK_HOME); one outside the throwaway folder stops the tests before any script reads it.
use() {
    H=$1; ENVF="$H/job-search.env"; JOB_SEARCH_ENV=$ENVF; CENK_HOME="$H/profile"; export JOB_SEARCH_ENV CENK_HOME
    where=$("$PY" -I "$S/profilelib.py" --env "$ENVF" home | tr '\\' '/')
    case "$where" in
        "$T"/*) ;;
        *) echo "stopped: the profile of $H is not inside the throwaway folder ($where)" >&2; exit 2 ;;
    esac
}
track() { "$PY" -I "$S/track.py" "$@" --env "$ENVF"; }
employer() { "$PY" -I "$S/employer.py" "$@" --env "$ENVF"; }
questions() { "$PY" -I "$S/questions.py" "$@" --env "$ENVF"; }
searches() { "$PY" -I "$S/searches.py" "$@" --env "$ENVF"; }
backup_of() { ls "$1"/apply/targets.json.before-split-*.json 2>/dev/null | head -n 1; }

mkhome "$T/old" old
mkhome "$T/flat" flat
use "$T/old"
check "safety: the env file is inside the throwaway folder" sh -c '
    case "$1" in "$2"/*) exit 0 ;; *) exit 1 ;; esac' _ "$ENVF" "$T"

# --- split: the dry run ----------------------------------------------------------------------------------------------
cp -R "$T/old" "$T/split"
use "$T/split"
cp "$H/apply/targets.json" "$T/original.json"
track split >"$T/dry.out" 2>&1
check "split dry run: prints counts and bytes" grep -q "bytes: tracker" "$T/dry.out"
check "split dry run: changes nothing" sh -c 'cmp -s "$1" "$2" && [ ! -d "$3/apply/details" ] && [ -z "$(ls "$3"/apply/*.before-split-* 2>/dev/null)" ]' \
    _ "$T/original.json" "$H/apply/targets.json" "$H"

# --- split --apply -----------------------------------------------------------------------------------------------------
check "split --apply: exits 0" track split --apply
check "split --apply: one detail file per job and company with something to move" sh -c \
    '[ -f "$1/apply/details/jobs/J1.json" ] && [ -f "$1/apply/details/jobs/J2.json" ] && [ -f "$1/apply/details/companies/Acme-Corp.json" ] && [ ! -f "$1/apply/details/jobs/J3.json" ] && [ ! -f "$1/apply/details/companies/Epsilon-Co.json" ]' _ "$H"
check "split --apply: a backup of the tracker is kept" sh -c 'cmp -s "$1" "$2"' _ "$T/original.json" "$(backup_of "$H")"
check "split --apply: the tracker is smaller" sh -c '[ "$(wc -c <"$1")" -lt "$(wc -c <"$2")" ]' _ "$H/apply/targets.json" "$T/original.json"
check "split --apply: the summary row has no prep or history, and names its detail" sh -c '
    "$1" -I "$2/q.py" "$3" companies.0.jobs.0.prep absent && "$1" -I "$2/q.py" "$3" companies.0.jobs.0.history absent &&
    "$1" -I "$2/q.py" "$3" companies.0.jobs.0.details eq details/jobs/J1.json' _ "$PY" "$T" "$H/apply/targets.json"
check "split --apply: the row alone holds the resolved title, link, platform and needs" sh -c '
    for kv in "title eq Senior Engineer" "apply_url eq https://example.com/apply/1" "platform eq Workday" "needs.0 eq Phone number"; do
        k=${kv%% *}; rest=${kv#* }; "$1" -I "$2/q.py" "$3" "companies.0.jobs.0.$k" "${rest%% *}" "${rest#* }" || exit 1
    done' _ "$PY" "$T" "$H/apply/targets.json"
check "split --apply: the detail's prep drops what the row says" sh -c '
    "$1" -I "$2/q.py" "$3" prep.id absent && "$1" -I "$2/q.py" "$3" prep.title absent &&
    "$1" -I "$2/q.py" "$3" prep.apply_url absent && "$1" -I "$2/q.py" "$3" prep.platform absent' _ "$PY" "$T" "$H/apply/details/jobs/J1.json"
check "split --apply: the merged view of every row equals the original" q roundtrip "$T/original.json" "$H/apply/targets.json"
check "split --apply: flat_jobs gives the same rows as before" q flat "$T/original.json" "$H/apply/targets.json"
check "split --apply: flat_jobs opens no detail file" sh -c '
    mv "$1/apply/details" "$1/apply/details.hidden" && "$2" -I -c "
import json, sys
sys.path.insert(0, sys.argv[1])
import trackerlib
rows = trackerlib.flat_jobs(json.load(open(sys.argv[2], encoding=\"utf-8\")))
sys.exit(0 if len(rows) == 4 else 1)" "$3" "$1/apply/targets.json"; code=$?
    mv "$1/apply/details.hidden" "$1/apply/details"; exit $code' _ "$H" "$PY" "$S"

# --- split twice -------------------------------------------------------------------------------------------------------
cp "$H/apply/targets.json" "$T/split1.json"
track split --apply >"$T/twice.out" 2>&1
check "split twice: says there is nothing to split" grep -q "nothing to split" "$T/twice.out"
check "split twice: the tracker is unchanged and no second backup is made" sh -c \
    'cmp -s "$1" "$2" && [ "$(ls "$3"/apply/targets.json.before-split-* | wc -l)" -eq 1 ]' _ "$T/split1.json" "$H/apply/targets.json" "$H"

cp -R "$T/split" "$T/split-fresh"  # the tracker as just split, for the checks below that must not see sync's changes

# --- show ----------------------------------------------------------------------------------------------------------------
track show J1 >"$T/show.out" 2>&1
check "show: the summary row and the path of its detail" sh -c 'grep -q "details/jobs/J1.json" "$1" && ! grep -q "\"prep\"" "$1" && grep -q "\"company\": \"Acme Corp\"" "$1"' _ "$T/show.out"
track show J1 --full >"$T/full.out" 2>&1
check "show --full: the merged view holds prep, history and the answers" sh -c 'grep -q "\"prep\"" "$1" && grep -q "\"history\"" "$1" && grep -q "Notice period" "$1" && grep -q "Phone number" "$1"' _ "$T/full.out"
check "brief: reads the prep from the detail" sh -c '"$1" -I "$2/track.py" brief J1 --env "$3" | grep -q "NEED: Phone number"' _ "$PY" "$S" "$ENVF"

# --- the person's own commands on a split tracker ---------------------------------------------------------------------
check "questions answer on a split tracker: the answer goes into the detail's prep" sh -c '
    "$1" -I "$2/questions.py" add job "Why Acme?" job=J1 --env "$3" >/dev/null &&
    "$1" -I "$2/questions.py" answer job-j1-why-acme "Because it fits" --env "$3" >/dev/null &&
    "$1" -I "$4/q.py" "$5/apply/details/jobs/J1.json" "prep.answers.question=Why Acme?.answer" eq "Because it fits" &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.prep absent' _ "$PY" "$S" "$ENVF" "$T" "$H"
check "set on a split tracker: the history goes into the detail file" sh -c '
    "$1" -I "$2/track.py" set J1 submitted "sent in the test" --env "$3" >/dev/null &&
    "$1" -I "$4/q.py" "$5/apply/details/jobs/J1.json" history len 2 &&
    "$1" -I "$4/q.py" "$5/apply/details/jobs/J1.json" history.status=submitted.outcome eq "sent in the test" &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.history absent &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.status eq submitted &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.applied ne ""' _ "$PY" "$S" "$ENVF" "$T" "$H"

cat >"$T/journal.jsonl" <<'EOF'
{"type": "started", "agentId": "a1", "label": "excl-screen:Acme Corp"}
{"type": "result", "agentId": "a1", "result": {"verdict": "allow", "hits": [], "ties": ["Acme sponsors a sports club"]}}
{"type": "started", "agentId": "a2", "label": "prep-jobs:Acme Corp"}
{"type": "result", "agentId": "a2", "result": {"jobs": [{"id": "J1", "action": "apply", "platform": "Greenhouse", "title": "Senior Engineer", "apply_url": "https://example.com/apply/1", "needs": ["Phone number"], "reason": "fits"}]}}
EOF
check "sync on a split tracker: the prep goes into the detail file" sh -c '
    "$1" -I "$2/track.py" sync "$6" --env "$3" >/dev/null &&
    "$1" -I "$4/q.py" "$5/apply/details/jobs/J1.json" prep.action eq apply &&
    "$1" -I "$4/q.py" "$5/apply/details/jobs/J1.json" prep.platform absent &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.prep absent &&
    "$1" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.0.platform eq Greenhouse' _ "$PY" "$S" "$ENVF" "$T" "$H" "$T/journal.jsonl"
check "sync on a split tracker: ties go into the company's detail, the older ties_for key stays" sh -c '
    "$1" -I "$2/q.py" "$3/apply/details/companies/Acme-Corp.json" ties.0 eq "Acme sponsors a sports club" &&
    "$1" -I "$2/q.py" "$3/apply/details/companies/Acme-Corp.json" ties_for_jane.0 eq "Acme has a partner firm" &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.hits absent' _ "$PY" "$T" "$H"
check "sync on a split tracker: still every row of the tracker" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies len 4 && "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.jobs len 1' _ "$PY" "$T" "$H"

# --- the application folders are the same before and after the split -------------------------------------------------------
cp -R "$T/old" "$T/build-flat"
cp -R "$T/old" "$T/build-split"
use "$T/build-flat"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/build1.out" 2>&1
use "$T/build-split"
track split --apply >/dev/null 2>&1
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/build2.out" 2>&1
check "build_app_folders: runs on both" sh -c 'grep -q "applications" "$1" && grep -q "applications" "$2"' _ "$T/build1.out" "$T/build2.out"
# 0.69.0: index.json differs in its "built" time alone (the fingerprints read the rows merged back).
check "build_app_folders: every file is the same on the split tracker" sh -c 'diff -r -x index.json "$1/job-applications" "$2/job-applications" && [ -f "$1/job-applications/not-applied/README.md" ] &&
    grep -v "^ \"built\": " "$1/job-applications/index.json" >"$1/index-nb.json" && grep -v "^ \"built\": " "$2/job-applications/index.json" >"$2/index-nb.json" &&
    cmp -s "$1/index-nb.json" "$2/index-nb.json"' _ "$T/build-flat" "$T/build-split"

# --- employer decisions on the older tracker -----------------------------------------------------------------------------
cp -R "$T/old" "$T/decide"
use "$T/decide"
employer decide "Acme Corp" exclude >/dev/null 2>&1
check "decide exclude: an allow becomes exclude in the older tracker" q "$H/apply/targets.json" companies.name=Acme\ Corp.verdict eq exclude
employer decide "Beta Ltd" allow israel >/dev/null 2>&1
check "decide allow on a category: an exclude stays" q "$H/apply/targets.json" companies.name=Beta\ Ltd.verdict eq exclude
employer decide "Gamma Inc" allow israel >/dev/null 2>&1
check "decide allow on a category: a discuss becomes allow" q "$H/apply/targets.json" companies.name=Gamma\ Inc.verdict eq allow
check "decide: the decision is recorded without a quote" q "$H/apply/employer-checks.json" employers.Gamma\ Inc.decisions.0.category eq israel

cp -R "$T/split-fresh" "$T/decide-split"
use "$T/decide-split"
cp "$H/apply/targets.json" "$T/before-decide.json"
employer decide "Epsilon Co" exclude >/dev/null 2>&1
check "decide on a split tracker: the verdict changes and the details stay linked" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Epsilon Co.verdict" eq exclude &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Acme Corp.details" eq details/companies/Acme-Corp.json &&
    [ -f "$3/apply/details/companies/Acme-Corp.json" ]' _ "$PY" "$T" "$H"

# --- import-tracker: no fact means unknown, never clear ---------------------------------------------------------------------
cp -R "$T/old" "$T/import"
use "$T/import"
employer import-tracker >/dev/null 2>&1
check "import-tracker: an employer with no fact gets unknown, never clear" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Epsilon Co.checks.israel.status" eq unknown &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Epsilon Co.checks.defence.status" eq unknown &&
    "$1" -I "$2/q.py" nostatus "$3/apply/employer-checks.json" "employers.Epsilon Co.checks" clear' _ "$PY" "$T" "$H"
check "import-tracker: a sourced hit becomes a flagged check" q "$H/apply/employer-checks.json" employers.Acme\ Corp.checks.defence.status eq flagged
cp -R "$T/split-fresh" "$T/import-split"
use "$T/import-split"
employer import-tracker >/dev/null 2>&1
check "import-tracker on a split tracker: reads the hits from the company's detail" q "$H/apply/employer-checks.json" employers.Acme\ Corp.checks.defence.status eq flagged

# --- repair-clear ------------------------------------------------------------------------------------------------------------
cp -R "$T/old" "$T/repair"
use "$T/repair"
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {"Delta Inc": {"checks": {"israel": {"status": "clear", "checked": "2026-11-01"},
                                         "defence": {"status": "clear", "fact": "annual report lists no arms", "source_url": "https://example.com/r"}}}}}
EOF
cp "$H/apply/employer-checks.json" "$T/checks-before.json"
employer repair-clear >"$T/repair1.out" 2>&1
check "repair-clear without --apply: counts the check and changes nothing" sh -c 'grep -q "1 employers; israel: 1" "$1" && cmp -s "$2" "$3/apply/employer-checks.json" && [ -z "$(ls "$3"/apply/*.before-repair-* 2>/dev/null)" ]' _ "$T/repair1.out" "$T/checks-before.json" "$H"
employer repair-clear --apply >"$T/repair2.out" 2>&1
check "repair-clear --apply: the clear without a fact becomes unknown" q "$H/apply/employer-checks.json" employers.Delta\ Inc.checks.israel.status eq unknown
check "repair-clear --apply: a sourced clear stays" q "$H/apply/employer-checks.json" employers.Delta\ Inc.checks.defence.status eq clear
check "repair-clear --apply: leaves a backup of the file as it was" sh -c 'cmp -s "$1" "$(ls "$2"/apply/employer-checks.json.before-repair-*.json | head -n 1)"' _ "$T/checks-before.json" "$H"

# --- employers: names, possible matches, alias, and the split into detail files -------------------------------------------
# mkemployers <dir>: a home with three made-up employers; "Examplia Internet GmbH" is excluded and has a history and a review.
mkemployers() {
    cp -R "$T/old" "$1"
    cat >"$1/apply/employer-checks.json" <<'EOF'
{"_about": "made up", "employers": {
 "Examplia Internet GmbH": {"checks": {
    "israel": {"status": "flagged", "level": "direct", "fact": "Examplia Internet supplies an army", "source_url": "https://example.com/n1",
               "checked": "2026-11-01", "history": [{"status": "clear", "fact": "nothing found", "checked": "2026-10-01", "until": "2026-11-01"}]},
    "defence": {"status": "clear", "fact": "annual report lists no arms", "source_url": "https://example.com/r", "checked": "2026-11-01"}},
  "verdict": "exclude", "verdict_date": "2026-11-01", "decisions": [{"date": "2026-11-02", "verdict": "exclude", "category": "israel"}],
  "environment": {"rating": 3.5, "scale": 5, "reviews": 40, "source_url": "https://example.com/rev", "checked": "2026-11-01"}},
 "A Co": {"checks": {}, "verdict": "allow", "verdict_date": "2026-11-01"},
 "Acme Corp": {"checks": {"climate": {"status": "clear", "fact": "no finding", "source_url": "https://example.com/a", "checked": "2026-11-01"}},
               "verdict": "allow", "verdict_date": "2026-11-01"}}}
EOF
}
check "keys: a name that would reduce below 2 characters keeps its legal form" q lookupkeys "A Co" "a co"
check "keys: legal forms are still dropped" q lookupkeys "Examplia Internet GmbH" "examplia internet"

mkemployers "$T/emp"
use "$T/emp"
employer check "A Co" >"$T/c-aco.json" 2>&1
check "check: a one-letter name matches itself exactly" sh -c '"$1" -I "$2/q.py" "$3" 0.match eq exact && "$1" -I "$2/q.py" "$3" 0.verdict eq allow' _ "$PY" "$T" "$T/c-aco.json"
employer check "Examplia" >"$T/c-examplia.json" 2>&1
check "check: a short name is a possible match of the saved full name, and never an allow" sh -c '
    "$1" -I "$2/q.py" "$3" 0.match eq possible && "$1" -I "$2/q.py" "$3" 0.verdict eq discuss &&
    "$1" -I "$2/q.py" "$3" "0.possible.0.name" eq "Examplia Internet GmbH" && "$1" -I "$2/q.py" "$3" "0.possible.0.verdict" eq exclude &&
    "$1" -I "$2/q.py" "$3" 0.reasons.0 eq "possible match: Examplia Internet GmbH (exclude)"' _ "$PY" "$T" "$T/c-examplia.json"
employer check "Zeta Works" >"$T/c-zeta.json" 2>&1
check "check: an unrelated name has match none and verdict allow" sh -c '"$1" -I "$2/q.py" "$3" 0.match eq none && "$1" -I "$2/q.py" "$3" 0.verdict eq allow && "$1" -I "$2/q.py" "$3" 0.possible len 0' _ "$PY" "$T" "$T/c-zeta.json"

cp -R "$T/emp" "$T/emp-alias"
use "$T/emp-alias"
employer alias "Examplia Internet GmbH" "Examplia" >/dev/null 2>&1
employer check "Examplia" >"$T/c-examplia2.json" 2>&1
check "alias: the short name is then an exact match and excluded" sh -c '"$1" -I "$2/q.py" "$3" 0.match eq exact && "$1" -I "$2/q.py" "$3" 0.verdict eq exclude && "$1" -I "$2/q.py" "$3" 0.matched eq "Examplia Internet GmbH"' _ "$PY" "$T" "$T/c-examplia2.json"
check "alias: names.json maps the new key to the saved entry" q "$H/apply/employers/names.json" names.examplia eq "Examplia Internet GmbH"
cp "$H/apply/employers/names.json" "$T/names-before.json"
check "alias: a key that points to another employer is refused and nothing changes" sh -c '
    ! "$1" -I "$2/employer.py" alias "A Co" "Examplia" --env "$3" >"$4" 2>&1 && grep -q "already points to" "$4" && cmp -s "$5" "$6/apply/employers/names.json"' \
    _ "$PY" "$S" "$ENVF" "$T/alias-refused.out" "$T/names-before.json" "$H"

cp -R "$T/emp" "$T/emp-not"
use "$T/emp-not"
employer alias --not "Examplia" "Examplia Internet GmbH" >/dev/null 2>&1
employer check "Examplia" >"$T/c-examplia3.json" 2>&1
check "alias --not: the pair is never offered again" sh -c '"$1" -I "$2/q.py" "$3" 0.match eq none && "$1" -I "$2/q.py" "$3" 0.verdict eq allow' _ "$PY" "$T" "$T/c-examplia3.json"
cp -R "$T/emp" "$T/emp-not2"
use "$T/emp-not2"
employer alias "Examplia Internet GmbH" "Examplia" >/dev/null 2>&1
employer alias --not "Examplia Internet GmbH" "Examplia Cloud" >/dev/null 2>&1
employer check "Examplia Cloud" >"$T/c-examplia4.json" 2>&1
check "alias --not: the other employer is not offered by any of its keys, an alias key included" \
    q "$T/c-examplia4.json" 0.possible len 0
use "$T/emp-not"

cp -R "$T/emp" "$T/emp-split"
use "$T/emp-split"
employer check "Examplia Internet GmbH" "Acme Corp" "A Co" >"$T/before-split.json" 2>&1
cp "$H/apply/employer-checks.json" "$T/emp-original.json"
employer split >"$T/esplit-dry.out" 2>&1
check "employer split dry run: prints counts and bytes" grep -q "bytes" "$T/esplit-dry.out"
check "employer split dry run: changes nothing" sh -c 'cmp -s "$1" "$2/apply/employer-checks.json" && [ ! -d "$2/apply/employers" ] && [ -z "$(ls "$2"/apply/*.before-split-* 2>/dev/null)" ]' _ "$T/emp-original.json" "$H"
check "employer split --apply: exits 0" employer split --apply
check "employer split --apply: a backup of the file as it was, and names.json" sh -c '
    cmp -s "$1" "$(ls "$2"/apply/employer-checks.json.before-split-*.json | head -n 1)" && [ -f "$2/apply/employers/names.json" ]' _ "$T/emp-original.json" "$H"
check "employer split --apply: one folder per employer with something to hold, a file per scope" sh -c '
    d="$1/apply/employers/Examplia-Internet-GmbH"; [ -f "$d/checks.json" ] && [ -f "$d/history.json" ] && [ -f "$d/environment.json" ] &&
    [ -f "$1/apply/employers/Acme-Corp/checks.json" ] && [ ! -f "$1/apply/employers/Acme-Corp/history.json" ] && [ ! -d "$1/apply/employers/A-Co" ]' _ "$H"
check "employer split --apply: the summary holds status and links, no facts" sh -c '
    f="$2/apply/employer-checks.json"; "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.status.israel" eq "flagged direct" &&
    "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.status.defence" eq clear &&
    "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.details.checks" eq employers/Examplia-Internet-GmbH/checks.json &&
    "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.checks" absent && "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.environment" absent &&
    "$1" -I "$3/q.py" "$f" "employers.A Co.details" absent && "$1" -I "$3/q.py" "$f" "employers.Examplia Internet GmbH.decisions.0.category" eq israel &&
    ! grep -q "supplies an army" "$f"' _ "$PY" "$H" "$T"
check "employer split --apply: checks.json holds no history, history.json holds it" sh -c '
    d="$2/apply/employers/Examplia-Internet-GmbH"; "$1" -I "$3/q.py" "$d/checks.json" israel.history absent &&
    "$1" -I "$3/q.py" "$d/history.json" israel.0.until eq 2026-11-01' _ "$PY" "$H" "$T"
cp "$H/apply/employer-checks.json" "$T/emp-split1.json"
employer split --apply >"$T/esplit-twice.out" 2>&1
check "employer split twice: says there is nothing to split, changes nothing, no second backup" sh -c '
    grep -q "nothing to split" "$1" && cmp -s "$2" "$3/apply/employer-checks.json" && [ "$(ls "$3"/apply/employer-checks.json.before-split-* | wc -l)" -eq 1 ]' _ "$T/esplit-twice.out" "$T/emp-split1.json" "$H"
employer check "Examplia Internet GmbH" "Acme Corp" "A Co" >"$T/after-split.json" 2>&1
check "check after the split: the same verdict, facts and match as before" cmp -s "$T/before-split.json" "$T/after-split.json"
mv "$H/apply/employers/Examplia-Internet-GmbH/history.json" "$T/history.hidden"
employer check "Examplia Internet GmbH" >"$T/after-nohist.json" 2>&1
check "check after the split: works with history.json removed, and never opens it" sh -c '"$1" -I "$2/q.py" "$3" 0.verdict eq exclude && "$1" -I "$2/q.py" "$3" 0.checks.israel.fact eq "Examplia Internet supplies an army"' _ "$PY" "$T" "$T/after-nohist.json"
mv "$T/history.hidden" "$H/apply/employers/Examplia-Internet-GmbH/history.json"
employer check "Examplia Internet GmbH" --full >"$T/after-full.json" 2>&1
check "check --full: adds the environment and the history" sh -c '"$1" -I "$2/q.py" "$3" 0.environment.reviews eq 40 && "$1" -I "$2/q.py" "$3" 0.checks.israel.history.0.until eq 2026-11-01' _ "$PY" "$T" "$T/after-full.json"
check "check: without --full no environment and no history" sh -c '"$1" -I "$2/q.py" "$3" 0.environment absent && "$1" -I "$2/q.py" "$3" 0.checks.israel.history absent && "$1" -I "$2/q.py" "$3" 0.has_environment eq True' _ "$PY" "$T" "$T/after-split.json"

employer record "Examplia Internet GmbH" defence flagged level=direct fact="Examplia Internet also builds drones" source=https://example.com/n2 >/dev/null 2>&1
check "record on a split file: the check goes into checks.json and the status into the summary" sh -c '
    d="$2/apply/employers/Examplia-Internet-GmbH"; "$1" -I "$3/q.py" "$d/checks.json" defence.status eq flagged &&
    "$1" -I "$3/q.py" "$d/checks.json" defence.fact eq "Examplia Internet also builds drones" &&
    "$1" -I "$3/q.py" "$2/apply/employer-checks.json" "employers.Examplia Internet GmbH.status.defence" eq "flagged direct" &&
    "$1" -I "$3/q.py" "$2/apply/employer-checks.json" "employers.Examplia Internet GmbH.checks" absent' _ "$PY" "$H" "$T"
check "record on a split file: the replaced check goes into history.json" q "$H/apply/employers/Examplia-Internet-GmbH/history.json" defence.0.status eq clear
employer record "Orion Ltd" israel clear fact="no tie found" source=https://example.com/o >/dev/null 2>&1
check "record on a split file: a new employer gets its folder and its keys in names.json" sh -c '
    [ -f "$2/apply/employers/Orion-Ltd/checks.json" ] && "$1" -I "$3/q.py" "$2/apply/employers/names.json" names.orion eq "Orion Ltd"' _ "$PY" "$H" "$T"

cp -R "$T/emp" "$T/emp-inline"
use "$T/emp-inline"
employer record "Acme Corp" defence clear fact="no arms" source=https://example.com/b >/dev/null 2>&1
check "an unsplit file still works: record keeps the checks inline and makes no folder" sh -c '
    "$1" -I "$3/q.py" "$2/apply/employer-checks.json" "employers.Acme Corp.checks.defence.status" eq clear &&
    "$1" -I "$3/q.py" "$2/apply/employer-checks.json" "employers.Acme Corp.details" absent && [ ! -d "$2/apply/employers" ]' _ "$PY" "$H" "$T"

cp -R "$T/emp-split" "$T/emp-bad"
use "$T/emp-bad"
echo '{"israel": {"status": "clear", "fact": "OUTSIDE-FILE-READ"}}' >"$H/apply/outside.json"
sed 's#"checks": "employers/Examplia-Internet-GmbH/checks.json"#"checks": "../outside.json"#' "$H/apply/employer-checks.json" >"$H/apply/edited.json" && mv "$H/apply/edited.json" "$H/apply/employer-checks.json"
check "a details path outside employers/ is refused, and the file is never read" sh -c '
    ! "$1" -I "$2/employer.py" check "Examplia Internet GmbH" --env "$3" >"$4" 2>&1 && grep -q "not an employer detail file path" "$4" && ! grep -q OUTSIDE-FILE-READ "$4"' _ "$PY" "$S" "$ENVF" "$T/bad.out"
echo '{"israel": {"status": "clear", "fact": "OUTSIDE-FILE-READ"}}' >"$H/apply/checks.json"
sed 's#"checks": "../outside.json"#"checks": "employers/../checks.json"#' "$H/apply/employer-checks.json" >"$H/apply/edited.json" && mv "$H/apply/edited.json" "$H/apply/employer-checks.json"
check "a details path through a '..' folder is refused too" sh -c '! "$1" -I "$2/employer.py" check "Examplia Internet GmbH" --env "$3" >"$4" 2>&1 && ! grep -q OUTSIDE-FILE-READ "$4"' _ "$PY" "$S" "$ENVF" "$T/bad2.out"

cp -R "$T/emp-split" "$T/emp-partial"
use "$T/emp-partial"
"$PY" -I -c 'import json, sys
p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
d["employers"]["Zephyr Ltd"] = {"checks": {"israel": {"status": "clear", "fact": "no tie", "source_url": "https://example.com/z", "checked": "2026-11-01"}}, "verdict": "allow"}
json.dump(d, open(p, "w", encoding="utf-8"))' "$H/apply/employer-checks.json"
check "employer split on a partly split file: exits 0, moves the new entry, keeps the old one" sh -c '
    "$1" -I "$2/employer.py" split --apply --env "$3" >/dev/null 2>&1 && [ -f "$4/apply/employers/Zephyr-Ltd/checks.json" ] &&
    "$1" -I "$5/q.py" "$4/apply/employer-checks.json" "employers.Examplia Internet GmbH.details.checks" eq employers/Examplia-Internet-GmbH/checks.json &&
    "$1" -I "$5/q.py" "$4/apply/employer-checks.json" "employers.Zephyr Ltd.checks" absent' _ "$PY" "$S" "$ENVF" "$H" "$T"

use "$T/emp"
check "alias with a bracketed name writes only the whole-name keys" sh -c '
    "$1" -I "$2/employer.py" alias "Acme Corp" "Acme Mobile (Examplia)" --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$4/q.py" "$5/apply/employers/names.json" "names.acme mobile" eq "Acme Corp" && "$1" -I "$4/q.py" "$5/apply/employers/names.json" names.examplia absent' _ "$PY" "$S" "$ENVF" "$T" "$H"
employer check "Examplia" >"$T/c-ex-after.json" 2>&1
check "alias with a bracketed name: the bracket part is still only a possible match of the other employer" q "$T/c-ex-after.json" 0.match eq possible
use "$T/emp-alias"
rm -f "$H/apply/employers/names.json"
check "alias refuses a key that is a possible match of another employer, and writes nothing" sh -c '
    ! "$1" -I "$2/employer.py" alias "Acme Corp" "Examplia" --env "$3" >"$4" 2>&1 && grep -q "settle .Examplia Internet GmbH. first" "$4" && [ ! -e "$5/apply/employers/names.json" ]' _ "$PY" "$S" "$ENVF" "$T/alias-near.out" "$H"

cp -R "$T/emp-split" "$T/emp-names"
use "$T/emp-names"
L=Examplia-Worldwide-Consulting-And-Software-Development-Services-Europe
employer record "$L Alpha" israel clear fact="no tie" source=https://example.com/l1 >/dev/null 2>&1
employer record "$L Beta" israel clear fact="no tie" source=https://example.com/l2 >/dev/null 2>&1
employer record "NUL" israel clear fact="no tie" source=https://example.com/n >/dev/null 2>&1
check "two long names that differ only after the cut get two folders" sh -c '[ "$(ls "$1/apply/employers" | grep -c "^Examplia-Worldwide")" -eq 2 ]' _ "$H"
check "a reserved Windows name gets a writable folder" sh -c '[ -f "$1/apply/employers/NUL-x/checks.json" ]' _ "$H"
check "no folder name ends in a dot" sh -c '[ -z "$(ls "$1/apply/employers" | grep "[.]$")" ]' _ "$H"

# An undecided level: recorded as such, never a silent direct; the person is asked and the verdict stays.
check "employer record: a flagged finding without a level is refused" sh -c '
    ! "$1" -I "$2/employer.py" record "Lambda Co" defence flagged fact="x" source=https://example.com/u0 --env "$3" >"$4" 2>&1 &&
    grep -q "level=<direct|indirect|undecided>" "$4"' _ "$PY" "$S" "$ENVF" "$T/undec0.out"
employer record "Lambda Co" defence flagged level=undecided fact="a reseller lists an army as a customer" source=https://example.com/u1 >/dev/null 2>&1
employer check "Lambda Co" >"$T/undec1.out" 2>&1
check "employer check: an undecided level leaves the verdict at allow and says ask" sh -c '
    grep -q "allow" "$1" && grep -q "ask: .*(undecided)" "$1" && ! grep -q "exclude" "$1"' _ "$T/undec1.out"
# --- employer levels: the plugin's levels, the second check against the person's own rules, running applications ------------
cp -R "$T/old" "$T/lv"
use "$T/lv"
echo "EMPLOYER_RULES=apply/employer-rules.json" >>"$H/job-search.env"
cat >"$H/apply/employer-rules.json" <<'EOF'
{"categories": {"defence": {"what": "OLD WHAT", "action": "exclude", "indirect": "warn",
                            "notes": "a defence product sold with no customer named counts as sold to armed forces"},
                "israel": {"label": "Ties to Israel", "what": "OLD WHAT", "action": "discuss", "indirect": "allow"}},
 "changes": []}
EOF
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {
 "Acme Corp": {"checks": {"defence": {"status": "flagged", "level": "indirect", "fact": "Acme sells its planning tool to an army",
                                      "source_url": "https://example.com/d1", "checked": "2026-11-01"}},
               "verdict": "allow", "verdict_date": "2026-11-01"},
 "Delta Inc": {"checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Delta builds drones",
                                      "source_url": "https://example.com/d2", "checked": "2026-11-01"}},
               "verdict": "allow", "verdict_date": "2026-11-01"}}}
EOF
cat >"$H/apply/targets.json" <<'EOF'
{"jobs": [{"id": "R1", "company": "Acme Corp", "title": "Engineer", "url": "https://example.com/r1", "status": "submitted"},
          {"id": "R2", "company": "Delta Inc", "title": "Analyst", "url": "https://example.com/r2", "status": "submitted"}]}
EOF
echo '{"R2": {"stage": "rejected", "date": "2026-11-05"}}' >"$H/apply/pipeline.json"
# setrule <field> <value>: the person changes one field of their defence category
setrule() {
    "$PY" -I -c 'import json, sys
p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
d["categories"]["defence"][sys.argv[2]] = sys.argv[3]
json.dump(d, open(p, "w", encoding="utf-8"))' "$H/apply/employer-rules.json" "$1" "$2"
}
employer rules >"$T/lv-rules.json" 2>&1
check "rules: a shared category's what and levels are the plugin's, not the person's copy" sh -c '
    "$1" -I "$2/q.py" "$3" categories.defence.what ne "OLD WHAT" && "$1" -I "$2/q.py" "$3" categories.defence.levels.none present' _ "$PY" "$T" "$T/lv-rules.json"
check "rules: israel is a state category with the state levels" sh -c '
    "$1" -I "$2/q.py" "$3" categories.israel.state eq Israel && "$1" -I "$2/q.py" "$3" categories.israel.levels.none present &&
    "$1" -I "$2/q.py" "$3" categories.israel.what ne "OLD WHAT" && "$1" -I "$2/q.py" "$3" categories.israel.label eq "Ties to Israel"' _ "$PY" "$T" "$T/lv-rules.json"
check "rules: the person's actions and notes stay theirs" sh -c '
    "$1" -I "$2/q.py" "$3" categories.defence.action eq exclude && "$1" -I "$2/q.py" "$3" categories.defence.notes present' _ "$PY" "$T" "$T/lv-rules.json"
employer check "Acme Corp" >"$T/lv-c1.json" 2>&1
check "check: a finding in a category with notes has its second check due" q "$T/lv-c1.json" 0.recheck.0 eq defence
check "check: while a second check is due, an indirect tie set to warn is discuss, never allow" q "$T/lv-c1.json" 0.verdict eq discuss
employer own "Acme Corp" defence direct why="unnamed defence customers count as armed forces" >/dev/null 2>&1
F="$H/apply/employer-checks.json"
check "own: the level for the person sits beside the finding, which stays as found" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.own_level" eq direct &&
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.level" eq indirect' _ "$PY" "$T" "$F"
employer check "Acme Corp" >"$T/lv-c2.json" 2>&1
check "own: the verdict uses the person's level (direct, set to exclude), and nothing is due" sh -c '
    "$1" -I "$2/q.py" "$3" 0.verdict eq exclude && "$1" -I "$2/q.py" "$3" 0.recheck len 0' _ "$PY" "$T" "$T/lv-c2.json"
employer record "Acme Corp" defence flagged level=indirect fact="Acme sells its planning tool to an army" source=https://example.com/d1 >/dev/null 2>&1
check "record: the same finding again keeps its second check" q "$F" "employers.Acme Corp.checks.defence.own_level" eq direct
employer record "Acme Corp" defence flagged level=indirect fact="Acme sells a planning tool to two armies" source=https://example.com/d3 >/dev/null 2>&1
check "record: a new finding drops the old second check, so it is due again" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.own_level" absent &&
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.history.0.own_level" eq direct' _ "$PY" "$T" "$F"
employer own "Acme Corp" defence none why="a general product" >/dev/null 2>&1
employer check "Acme Corp" >"$T/lv-c3.json" 2>&1
check "own none: the finding is not counted for the person" sh -c '
    "$1" -I "$2/q.py" "$3" 0.verdict eq allow && grep -q "not counted" "$3"' _ "$PY" "$T" "$T/lv-c3.json"
check "own: the second check keeps the fingerprint of the notes it judged against" q "$F" "employers.Acme Corp.checks.defence.own_rules" len 12
setrule indirect allow
setrule notes "a defence product  sold with no customer named counts as sold to armed forces"
employer check "Acme Corp" >"$T/lv-c4.json" 2>&1
check "a change to a category's indirect setting, or to the spaces in its notes, leaves its second check as it is" q "$T/lv-c4.json" 0.recheck len 0
setrule notes "a defence product sold with no customer named counts as sold to its armed forces"
employer check "Acme Corp" >"$T/lv-c5.json" 2>&1
check "a change to a category's notes makes its second check due again" q "$T/lv-c5.json" 0.recheck.0 eq defence
employer recheck-running >"$T/lv-r1.json" 2>&1
check "recheck-running: lists a running application whose second check is due; an ended one never" sh -c '
    "$1" -I "$2/q.py" "$3" 0.employer eq "Acme Corp" && "$1" -I "$2/q.py" "$3" 0.recheck.0 eq defence &&
    "$1" -I "$2/q.py" "$3" "" len 1' _ "$PY" "$T" "$T/lv-r1.json"
check "recheck-running: the discuss of a due second check is never saved" q "$F" "employers.Acme Corp.verdict" eq allow
setrule indirect discuss
employer own "Acme Corp" defence indirect why="sales to an army, no defence line" >/dev/null 2>&1
employer recheck-running >"$T/lv-r2.json" 2>&1
check "recheck-running: after the second check, a verdict at discuss for a real reason is listed" sh -c '
    "$1" -I "$2/q.py" "$3" 0.now eq discuss && "$1" -I "$2/q.py" "$3" 0.saved eq allow && "$1" -I "$2/q.py" "$3" 0.recheck len 0' _ "$PY" "$T" "$T/lv-r2.json"
employer own "Acme Corp" defence direct why="unnamed defence customers count as armed forces" >/dev/null 2>&1
employer recheck-running >"$T/lv-r3.json" 2>&1
check "recheck-running: a verdict that moved to exclude is listed with its running job" sh -c '
    "$1" -I "$2/q.py" "$3" 0.now eq exclude && "$1" -I "$2/q.py" "$3" 0.saved eq discuss && "$1" -I "$2/q.py" "$3" 0.jobs.0.id eq R1' _ "$PY" "$T" "$T/lv-r3.json"
check "recheck-running: the moved verdict is saved" q "$F" "employers.Acme Corp.verdict" eq exclude
employer recheck-running >"$T/lv-r4.out" 2>&1
check "recheck-running: the next run lists it only when it moves again" grep -q "nothing moved" "$T/lv-r4.out"
employer record "Lambda Two" defence flagged level=undecided fact="an unsettled reseller claim" source=https://example.com/u2 >/dev/null 2>&1
"$PY" -I "$S/usage.py" report --out "$T/lv-report.json" --env "$ENVF" >/dev/null 2>&1
check "usage run-due: due on a search day after its time with no run started; not before, not on a weekend" sh -c '
    "$1" -I "$2/usage.py" run-due at=2026-11-16T19:05 --env "$3" | grep -q "^due: today.s 19:00 run has not started" &&
    "$1" -I "$2/usage.py" run-due at=2026-11-16T18:30 --env "$3" | grep -q "^not due: today.s run is at 19:00" &&
    "$1" -I "$2/usage.py" run-due at=2026-11-15T19:05 --env "$3" | grep -q "^not due: no run on Sun"' _ "$PY" "$S" "$ENVF"
"$PY" -I "$S/employer.py" merge --from-checks --into "$T/lv-blacklist.json" --env "$ENVF" >/dev/null 2>&1
check "an undecided level is never shared: not in the usage report, not in a merge" sh -c '
    [ -s "$1" ] && [ -s "$2" ] && ! grep -q "unsettled reseller claim" "$1" && ! grep -q "unsettled reseller claim" "$2"' _ "$T/lv-report.json" "$T/lv-blacklist.json"
check "the second check never leaves the person's files: not in the usage report, not in a merge" sh -c '
    [ -s "$1" ] && [ -s "$2" ] && grep -q "Acme sells" "$1" && grep -q "Acme sells" "$2" && ! grep -q "own_" "$1" && ! grep -q "own_" "$2"' _ "$T/lv-report.json" "$T/lv-blacklist.json"
cp -R "$T/old" "$T/lv-sync"
use "$T/lv-sync"
echo "EMPLOYER_RULES=apply/employer-rules.json" >>"$H/job-search.env"
cat >"$H/apply/employer-rules.json" <<'EOF'
{"categories": {"defence": {"action": "exclude", "indirect": "warn",
                            "notes": "a defence product sold with no customer named counts as sold to armed forces"}},
 "changes": []}
EOF
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {"Epsilon Co": {"checks": {"defence": {"status": "flagged", "level": "indirect", "fact": "Epsilon sells software to an army",
                                                     "source_url": "https://example.com/e9", "checked": "2026-11-01"}},
                              "verdict": "discuss", "verdict_date": "2026-11-01"}}}
EOF
cat >"$T/lv-journal.jsonl" <<'EOF'
{"type": "started", "agentId": "b1", "label": "excl-screen:Acme Corp"}
{"type": "result", "agentId": "b1", "result": {"verdict": "allow", "hits": [], "ties": [], "notes": "", "checks": [{"category": "defence", "status": "flagged", "level": "indirect", "fact": "Acme sells its planning tool to an army", "source_url": "https://example.com/d1"}, {"category": "climate", "status": "flagged", "level": "direct", "fact": "Acme was fined for dumping waste", "source_url": "https://example.com/c1"}]}}
{"type": "started", "agentId": "b2", "label": "excl-own:Acme Corp"}
{"type": "result", "agentId": "b2", "result": {"checks": [{"category": "defence", "own_level": "direct", "why": "unnamed defence customers count as armed forces"}, {"category": "climate", "own_level": "none", "why": "not due: climate has no notes"}], "notes": ""}}
{"type": "started", "agentId": "b3", "label": "excl-own:Epsilon Co"}
{"type": "result", "agentId": "b3", "result": {"checks": [{"category": "defence", "own_level": "none", "why": "a general product"}], "notes": ""}}
{"type": "started", "agentId": "b4", "label": "excl-screen:Gamma Inc"}
{"type": "result", "agentId": "b4", "result": {"verdict": "allow", "hits": [], "ties": [], "notes": "", "checks": [{"category": "defence", "status": "flagged", "level": "indirect", "fact": "Gamma sells software to an army", "source_url": "https://example.com/g1"}]}}
EOF
track sync "$T/lv-journal.jsonl" >"$T/lv-sync.out" 2>&1
check "sync: the second check's level is recorded beside the finding and decides the verdict" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Acme Corp.checks.defence.own_level" eq direct &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Acme Corp.checks.defence.level" eq indirect &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Acme Corp.verdict" eq exclude' _ "$PY" "$T" "$H"
check "sync: a known employer's second check alone is recorded, and its verdict follows it" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Epsilon Co.checks.defence.own_level" eq none &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Epsilon Co.verdict" eq allow' _ "$PY" "$T" "$H"
check "sync: a second-check result for a category with no notes of the person's is ignored" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Acme Corp.checks.climate.status" eq flagged &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Acme Corp.checks.climate.own_level" absent' _ "$PY" "$T" "$H"
check "sync: a finding whose second check did not run holds its jobs at discuss; the records keep the verdict from the findings" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Gamma Inc.verdict" eq discuss &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Gamma Inc.verdict" eq allow' _ "$PY" "$T" "$H"
check "withdrawal template: a version with the reason and one without it" sh -c '
    grep -q "^With the reason:" "$1" && grep -q "^Without the reason" "$1"' _ "$S/../templates/withdrawal-email.txt"

# --- shared list updates: the copy last taken in, employers with the person's opinion asked, the rest updated ----------
cp -R "$T/old" "$T/su-first"
use "$T/su-first"
echo '{"employers": {"Acme Corp": {"checks": {}, "verdict": "allow"}}}' >"$H/apply/employer-checks.json"
cp "$H/apply/employer-checks.json" "$T/su-first-before.json"
employer shared-update --apply >"$T/su-first.out" 2>&1
check "shared-update the first time: saves the copy only" sh -c '
    grep -q "first time" "$1" && [ -s "$2/apply/employers/shared-seen.json" ] && cmp -s "$3" "$2/apply/employer-checks.json"' _ "$T/su-first.out" "$H" "$T/su-first-before.json"
cp -R "$T/old" "$T/su"
use "$T/su"
mkdir -p "$H/apply/employers"
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {
 "Acme Corp": {"checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s1", "checked": "2026-11-01"}}, "verdict": "allow"},
 "Delta Inc": {"checks": {"defence": {"status": "flagged", "level": "indirect", "fact": "Delta sells to an army", "source_url": "https://example.com/s3", "checked": "2026-11-01"}},
               "verdict": "allow", "decisions": [{"date": "2026-11-10", "verdict": "allow", "category": "defence"}]},
 "Omega Ltd": {"checks": {"climate": {"status": "flagged", "level": "direct", "fact": "Omega was fined for dumping", "source_url": "https://example.com/s5", "checked": "2026-11-01"}}, "verdict": "discuss"},
 "Sigma Co": {"checks": {"climate": {"status": "clear", "fact": "no finding", "source_url": "https://example.com/s6", "checked": "2026-11-01"}}, "verdict": "allow"},
 "Nova": {"group": true, "checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s12", "checked": "2026-11-01"}}, "verdict": "allow"},
 "Kappa AG": {"checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Kappa makes arms", "source_url": "https://example.com/s15", "checked": "2026-11-05"}},
              "verdict": "exclude", "decisions": [{"date": "2026-11-05", "verdict": "exclude", "category": "defence"}]}}}
EOF
cat >"$T/su-old.json" <<'EOF'
{"employers": [
 {"name": "Acme Corp", "aliases": [], "checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s1", "checked": "2026-11-01"}}},
 {"name": "Delta Inc", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "indirect", "fact": "Delta sells to an army", "source_url": "https://example.com/s3", "checked": "2026-11-01"},
                                               "climate": {"status": "clear", "fact": "no finding", "source_url": "https://example.com/s17", "checked": "2026-11-01"}}},
 {"name": "Kappa AG", "aliases": [], "checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s14", "checked": "2026-11-01"}}},
 {"name": "Omega Ltd", "aliases": [], "checks": {"climate": {"status": "flagged", "level": "direct", "fact": "Omega was fined for dumping", "source_url": "https://example.com/s5", "checked": "2026-11-01"}}},
 {"name": "Sigma Co", "aliases": [], "checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s7", "checked": "2026-11-01"}}},
 {"name": "Zeta GmbH", "aliases": [], "checks": {"defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/s8", "checked": "2026-11-01"}}}]}
EOF
cat >"$T/su-new.json" <<'EOF'
{"employers": [
 {"name": "Acme Corp", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Acme makes drones", "source_url": "https://example.com/s2", "checked": "2026-11-12"}}},
 {"name": "Delta Inc", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Delta has a defence line", "source_url": "https://example.com/s4", "checked": "2026-11-12"},
                                               "climate": {"status": "flagged", "level": "direct", "fact": "Delta was fined for dumping", "source_url": "https://example.com/s16", "checked": "2026-11-12"}}},
 {"name": "Kappa AG", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Kappa makes arms", "source_url": "https://example.com/s15", "checked": "2026-11-12"}}},
 {"name": "Omega Ltd", "aliases": [], "checks": {"climate": {"status": "clear", "fact": "the fine was overturned", "source_url": "https://example.com/s9", "checked": "2026-11-12"}}},
 {"name": "Sigma Co", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "indirect", "fact": "Sigma sells to an army", "source_url": "https://example.com/s10", "checked": "2026-11-12"},
                                              "climate": {"status": "flagged", "level": "severe", "fact": "no source given", "checked": "2026-11-12"}}},
 {"name": "Zeta GmbH", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Zeta makes arms", "source_url": "https://example.com/s11", "checked": "2026-11-12"}}},
 {"name": "Nova Path", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Nova Path makes arms", "source_url": "https://example.com/s13", "checked": "2026-11-12"}}}]}
EOF
employer shared-update --from "$T/su-old.json" --apply >/dev/null 2>&1  # the first time: the old list's fingerprints
cp "$H/apply/employer-checks.json" "$T/su-before.json"
cp "$H/apply/employers/shared-seen.json" "$T/su-seen-before.json"
employer shared-update --from "$T/su-new.json" >"$T/su-dry.out" 2>&1
check "shared-update without --apply: a dry run that writes nothing" sh -c '
    grep -q "dry run" "$1" && cmp -s "$2" "$3/apply/employer-checks.json" && cmp -s "$4" "$3/apply/employers/shared-seen.json"' _ "$T/su-dry.out" "$T/su-before.json" "$H" "$T/su-seen-before.json"
employer shared-update --from "$T/su-new.json" --apply >"$T/su.out" 2>&1
F="$H/apply/employer-checks.json"
check "shared-update: an employer with no opinion of the person's takes the new finding; the old one goes to the history" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.level" eq direct &&
    "$1" -I "$2/q.py" "$3" "employers.Acme Corp.checks.defence.history.0.status" eq clear' _ "$PY" "$T" "$F"
check "shared-update: an employer with the person's opinion gets one question for all its changed categories; its record stays" sh -c '
    [ "$(grep -c "Shared list update for Delta Inc" "$1")" -eq 1 ] && grep "Shared list update for Delta Inc" "$1" | grep -q "Climate" &&
    grep -q "allow since 2026-11-10" "$1" &&
    "$2" -I "$3/q.py" "$4" "employers.Delta Inc.checks.defence.level" eq indirect' _ "$T/su.out" "$PY" "$T" "$F"
check "shared-update: with no opinion of the person's, a retraction (flagged to clear) is followed too; the finding goes to the history" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Omega Ltd.checks.climate.status" eq clear &&
    "$1" -I "$2/q.py" "$3" "employers.Omega Ltd.checks.climate.history.0.status" eq flagged' _ "$PY" "$T" "$F"
check "shared-update: a category with no own check, or an employer not in the records, is left to the shared list" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Sigma Co.checks.defence" absent && "$1" -I "$2/q.py" "$3" "employers.Zeta GmbH" absent' _ "$PY" "$T" "$F"
check "shared-update: a unit's new finding never rewrites the record of a group entry that covers it" q "$F" "employers.Nova.checks.defence.status" eq clear
check "shared-update: no question when the person's record already holds the new finding" sh -c '! grep -q "Kappa AG" "$1"' _ "$T/su.out"
check "shared-update: a malformed shared check (no source, an unknown level) never enters the records" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.Sigma Co.checks.climate.status" eq clear && grep -q "\"invalid\": 1" "$4"' _ "$PY" "$T" "$F" "$T/su.out"
check "shared-update --apply: backs the records up and keeps only fingerprints of the new list" sh -c '
    cmp -s "$1" "$(ls "$2"/apply/employer-checks.json.before-shared-update-*.json | head -n 1)" &&
    grep -q "\"defence\": \"flagged direct [0-9a-f]\{12\}\"" "$2/apply/employers/shared-seen.json" &&
    ! grep -q "Acme makes drones" "$2/apply/employers/shared-seen.json"' _ "$T/su-before.json" "$H"
employer shared-update --from "$T/su-new.json" --apply >"$T/su2.out" 2>&1
check "shared-update: the same version again has nothing to do" grep -q "nothing to do" "$T/su2.out"
employer decide "Acme Corp" exclude defence >/dev/null 2>&1
check "decide: the employer has the person's opinion from now on" q "$F" "employers.Acme Corp.opinion" present
employer record "Sigma Co" sanctions clear fact="not on the lists" source=https://example.com/s18 --person >/dev/null 2>&1
check "record --person: a finding the person stated gives the employer their opinion" q "$F" "employers.Sigma Co.opinion" present

# --- the Questions page: a job's question closes once it is sent; typed answers are read before they are recorded -------
cp -R "$T/flat" "$T/qp"
use "$T/qp"
questions add job "Why do you want to join?" job=F1 >/dev/null 2>&1
track set F1 submitted "sent in the test" >/dev/null 2>&1
questions build "$T/qp-out" >/dev/null 2>&1
QF="$H/apply/questions.json"
check "build: a job question whose job was sent is closed, with a note" sh -c '
    "$1" -I "$2/q.py" "$3" "questions.job-f1-why-do-you-want-to-join.status" eq closed &&
    grep -q "Closed: the application was sent on" "$3" && [ -f "$4/questions/job-f1-why-do-you-want-to-join.json" ]' _ "$PY" "$T" "$QF" "$T/qp-out"
questions add job "What would you change first?" job=F2 >/dev/null 2>&1
track set F2 excluded "employer excluded in the test" >/dev/null 2>&1
questions build "$T/qp-out" >/dev/null 2>&1
check "build: a job question whose job ended unsent is dropped" q "$QF" "questions.job-f2-what-would-you-change-first.status" eq dropped
questions add fact "What is your notice period?" key=notice_period job=F2 >/dev/null 2>&1
mkdir -p "$T/qp-ans/answers"
echo '{"answer": "did we already send this?"}' >"$T/qp-ans/answers/fact-notice-period.json"
questions record "$T/qp-ans" >"$T/qp-rec.out" 2>&1
check "record: a typed answer is read first, never recorded as it is" sh -c '
    "$1" -I "$2/q.py" "$3" "questions.fact-notice-period.status" eq open && grep -q "^fact-notice-period | " "$4" &&
    "$1" -I "$2/q.py" "$5/career-records/career.json" form_answers.notice_period eq "1 month"' _ "$PY" "$T" "$QF" "$T/qp-rec.out" "$H"
questions add fact "Do you need any adjustments for the interview?" key=adjustments personal=yes job=F2 >/dev/null 2>&1
echo '{"answer": "none needed"}' >"$T/qp-ans/answers/fact-adjustments.json"
questions record "$T/qp-ans" >"$T/qp-rec2.out" 2>&1
check "record: a private typed answer is marked [private] under read first" grep -q "^\[private\] fact-adjustments | " "$T/qp-rec2.out"
questions answer fact-adjustments "None needed." typed="none needed" >/dev/null 2>&1
check "answer typed=: a private answer goes into the profile with the person's words and the page as its source" sh -c '
    "$1" -I "$2/q.py" "$3/profile/profile.json" private.adjustments.answer eq "None needed." &&
    "$1" -I "$2/q.py" "$3/profile/profile.json" private.adjustments.words eq "none needed" &&
    "$1" -I "$2/q.py" "$3/profile/profile.json" private.adjustments.source eq "Questions page, read by Claude" &&
    [ ! -e "$3/career-records/personal.json" ]' _ "$PY" "$T" "$H"
questions answer fact-notice-period "One month." >/dev/null 2>&1
check "answer: the answer Claude read and checked is recorded" q "$H/career-records/career.json" form_answers.notice_period.answer eq "One month."
# 0.37.0: a question about a sent job stays open; "|" separates options with a comma; general questions.
questions add job "Withdraw from Acme?" job=F1 options="withdraw:Yes, withdraw it|keep:No, keep it" >/dev/null 2>&1
questions build "$T/qp-out" >/dev/null 2>&1
check "add: a question about a job already sent is kept open by the build, its comma labels whole" sh -c '
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.status" eq open &&
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.keep" eq True &&
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.options" len 2 &&
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.options.0.label" eq "Yes, withdraw it"' _ "$PY" "$T" "$QF"
questions add general "Which monitor holds the call?" >"$T/qp-gen.out" 2>&1
check "add general: a question with no job or key" sh -c 'grep -q "^q-which-monitor-holds-the-call -> no job$" "$1"' _ "$T/qp-gen.out"
rm -f "$T/qp-ans/answers/"*.json
echo '{"answer": "withdraw", "sent": "2026-11-17T10:00:00.000Z"}' >"$T/qp-ans/answers/job-f1-withdraw-from-acme.json"
questions record "$T/qp-ans" >"$T/qp-rec3.out" 2>&1
check "record: a keep question's button answer is kept and listed under act on, never as a form answer; build is named next" sh -c '
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.status" eq answered &&
    "$1" -I "$2/q.py" "$3" "questions.job-f1-withdraw-from-acme.answer.answer" eq "Yes, withdraw it" &&
    grep -q "^act on (.*): job-f1-withdraw-from-acme | Withdraw from Acme? | Yes, withdraw it | F1$" "$4" &&
    grep -q "^next, in this turn: questions.py build" "$4"' _ "$PY" "$T" "$QF" "$T/qp-rec3.out"
questions answer q-which-monitor-holds-the-call "Monitor 2" >/dev/null 2>&1
check "answer: a general question's answer is kept with a note" q "$QF" "questions.q-which-monitor-holds-the-call.answer.answer" eq "Monitor 2"
employer decide "Acme Corp" exclude >"$T/qp-decide.out" 2>&1
check "decide exclude: the employer's running applications are printed, for the withdrawal question" \
    grep -q "^running: F1 | Developer | sent .* | stage sent$" "$T/qp-decide.out"
check "keys: a board's name in brackets is no part of the employer's name" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import employerlib as el
assert el.keys("Examplia (ashby)") == {"examplia"} and "aws" in el.keys("Amazon (AWS)")' "$S"

# --- searches ------------------------------------------------------------------------------------------------------------------
use "$T/flat"
searches due >"$T/due0.out" 2>&1
check "searches due: with no saved search, one line says so" sh -c '[ "$(wc -l <"$1")" -eq 1 ] && grep -q "^no saved search" "$1"' _ "$T/due0.out"
searches sites >"$T/sites0.out" 2>&1
check "searches sites: every site of the tracker without a saved search" sh -c 'grep -q "^example.com | 1 job " "$1" && grep -q "^linkedin.com | 1 job " "$1"' _ "$T/sites0.out"
searches add LinkedIn "Java lead, remote" alert=yes gmail="from:alerts@example.com newer_than:2d" >"$T/s1.out" 2>&1
searches add "Acme careers" "engineering" alert=no every=7 >"$T/s2.out" 2>&1
check "searches add: two rows with their ids" sh -c 'grep -q "^1 LinkedIn" "$1" && grep -q "^2 Acme careers" "$2"' _ "$T/s1.out" "$T/s2.out"
searches due >"$T/due1.out" 2>&1
check "searches due: both are due before they were read" sh -c '[ "$(wc -l <"$1")" -eq 2 ]' _ "$T/due1.out"
searches done 1 found=3 >/dev/null 2>&1
searches due >"$T/due2.out" 2>&1
check "searches done: the search read today is no longer due" sh -c '[ "$(wc -l <"$1")" -eq 1 ] && grep -q "Acme careers" "$1"' _ "$T/due2.out"
searches seen "https://www.linkedin.com/jobs/view/1234567890/?trackingId=other&refId=zzz" "https://example.com/new-job" >"$T/seen.out" 2>&1
check "searches seen: a LinkedIn link with other tracking parameters is known" grep -q "^known https://www.linkedin.com" "$T/seen.out"
check "searches seen: a link nobody saw is new" grep -q "^new https://example.com/new-job" "$T/seen.out"
searches sites >"$T/sites1.out" 2>&1
check "searches sites: a site with a saved search is left out" sh -c '! grep -q linkedin "$1"' _ "$T/sites1.out"
# 2026-11-06 is a Friday, 2026-11-12 a Thursday, 2026-11-14 a Saturday, 2026-11-16 a Monday.
searches done 1 --today 2026-11-06 >/dev/null 2>&1
searches done 2 --today 2026-11-06 >/dev/null 2>&1
searches due --today 2026-11-12 >"$T/due3.out" 2>&1
check "searches due: a site search of every 7 days is not due after 6; the alert is" sh -c 'grep -q LinkedIn "$1" && ! grep -q "Acme careers" "$1"' _ "$T/due3.out"
searches due --today 2026-11-14 >"$T/due4.out" 2>&1
check "searches due: on a Saturday the site search waits, the alert is read" sh -c 'grep -q LinkedIn "$1" && ! grep -q "Acme careers" "$1"' _ "$T/due4.out"
searches due --today 2026-11-16 >"$T/due5.out" 2>&1
check "searches due: the site search is due on the Monday after" sh -c 'grep -q LinkedIn "$1" && grep -q "Acme careers" "$1"' _ "$T/due5.out"
searches add "Beta board" "analyst" alert=no note="no alert offered, 2026-11-13" >/dev/null 2>&1
searches list >"$T/list.out" 2>&1
check "searches add note=: the list shows why a site has no alert" grep -q "Beta board .*| no alert offered, 2026-11-13" "$T/list.out"
searches done 3 --today 2026-11-12 >/dev/null 2>&1
searches due --today 2026-11-13 >"$T/due6.out" 2>&1
check "searches due: a site without an alert is due on the next weekday by default" grep -q "Beta board" "$T/due6.out"
searches done 3 --today 2026-11-13 >/dev/null 2>&1
searches due --today 2026-11-14 >"$T/due7.out" 2>&1
check "searches due: and not on the Saturday after a Friday check" sh -c '! grep -q "Beta board" "$1"' _ "$T/due7.out"

# --- check_setup --needs ---------------------------------------------------------------------------------------------------------
"$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/needs.out" 2>&1
check "check_setup --needs: names the jobs that wait on the person" grep -q "1 job(s) wait: needs-person" "$T/needs.out"
"$PY" -I "$S/check_setup.py" --needs --env "$T/split-fresh/job-search.env" >"$T/needs2.out" 2>&1
check "check_setup --needs: works on a split tracker" sh -c '! grep -q "Traceback" "$1"' _ "$T/needs2.out"

# --- career_view ---------------------------------------------------------------------------------------------------------------------
"$PY" -I "$S/career_view.py" screen --env "$ENVF" >"$T/screen.json" 2>&1
"$PY" -I "$S/career_view.py" facts --env "$ENVF" >"$T/facts.json" 2>&1
check "career_view screen: only the employer rules and the decisions" q keys "$T/screen.json" _about,preferences,decisions
check "career_view screen: only the employer rules from the preferences" q "$T/screen.json" preferences.locations absent
check "career_view facts: the facts a letter may use, not the rest" sh -c '
    "$1" -I "$2/q.py" keys "$3" _about,profile,skills,languages,preferences,form_answers,cv_rules,never_claim,person,form_facts &&
    "$1" -I "$2/q.py" "$3" preferences.locations.0 eq Rome && "$1" -I "$2/q.py" "$3" preferences.employer_rules absent &&
    "$1" -I "$2/q.py" "$3" private_extra absent' _ "$PY" "$T" "$T/facts.json"

# --- the profile: lookup order, compare-and-set, history, settings, erase, create -------------------------------------------
cat >"$T/lookup.py" <<'PYEOF'
import os
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
import jsenv  # noqa: E402
import profilelib as pl  # noqa: E402

base = sys.argv[1]
for name in ("CENK_HOME", "CENK_PROFILE", "CLAUDE_PLUGIN_OPTION_PROFILE_PATH"):
    os.environ.pop(name, None)


def make(path, text="{}"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


drive = os.path.join(base, "d1", "My Drive")
os.makedirs(drive, exist_ok=True)
cfg = os.path.join(base, "config")
own = make(os.path.join(base, "home", "own", "profile.json"))
env = jsenv.load(make(os.path.join(base, "home", "job-search.env"), "PROFILE=own/profile.json\n"))
fails = []


def expect(name, got, want):
    if os.path.normcase(str(got)) != os.path.normcase(str(want)):
        fails.append(f"{name}: got {got}, want {want}")


found = pl.load(env, roots=[drive], claude_dir=cfg)
expect("an old PROFILE line is read as an old place", found["path"], own)
expect("an old PROFILE line: old", found["old"], True)
expect("an old PROFILE line: the cenk folder is suggested", found["suggested"], os.path.join(drive, "cenk"))
if "create copies it" not in pl.move_message(found):
    fails.append("the move message names create")
new = make(os.path.join(drive, "cenk", "profile.json"))
expect("the cenk folder's profile before an old PROFILE line", pl.locate(env, roots=[drive], claude_dir=cfg)["path"],
       new)
os.environ["CENK_HOME"] = os.path.join(base, "named")
expect("CENK_HOME before everything", pl.locate(env, roots=[drive], claude_dir=cfg)["path"],
       os.path.join(base, "named", "profile.json"))
print("\n".join(fails))
sys.exit(1 if fails else 0)
PYEOF
check "profile lookup: cenk-base's order; an old PROFILE line in job-search.env only as an old place" \
    "$PY" -I "$T/lookup.py" "$T/lk"
CENK_BASE= "$PY" -I "$S/profilelib.py" path >"$T/nobase.out" 2>&1
rc=$?
check "profilelib without CENK_BASE: exits 1, says cenk-base is not loaded and how to install it" sh -c '
    [ "$1" -eq 1 ] && grep -q "cenk-base is not loaded" "$2" && grep -q "claude plugin install cenk-jobs@cenk" "$2"' \
    _ "$rc" "$T/nobase.out"
mkdir -p "$T/oldbase/lib"
cp "$BASE_SRC/lib/profile.py" "$T/oldbase/lib/"
CENK_BASE=$(win "$T/oldbase") "$PY" -I "$S/profilelib.py" coordinator >"$T/oldbase.out" 2>&1
rc=$?
check "profilelib coordinator with a cenk-base older than 0.2.0: exits 1, names 0.2.0 and the update line" sh -c '
    [ "$1" -eq 1 ] && grep -q "cenk-base 0.2.0 or later" "$2" && grep -q "claude plugin update cenk-base@cenk" "$2"' \
    _ "$rc" "$T/oldbase.out"
CENK_BASE= "$PY" -I "$S/profilelib.py" coordinator >"$T/nobase-coord.out" 2>&1
rc=$?
check "profilelib coordinator without CENK_BASE: exits 1, says cenk-base is not loaded" sh -c '
    [ "$1" -eq 1 ] && grep -q "cenk-base is not loaded" "$2"' _ "$rc" "$T/nobase-coord.out"
check "profilelib coordinator: prints the shared rules file of cenk-base" sh -c '
    p=$("$1" -I "$2/profilelib.py" coordinator) && [ -f "$p" ] && grep -q "^# Coordinator rules" "$p"' _ "$PY" "$S"

pf() { "$PY" -I "$S/profilelib.py" --env "$ENVF" "$@"; }
cp -R "$T/flat" "$T/pf"
use "$T/pf"
PF="$H/profile/profile.json"
check "profile get: a string as it is; [n] picks a list item" sh -c '
    [ "$("$1" -I "$2/profilelib.py" --env "$3" get person.name)" = "Jane Doe" ] &&
    [ "$("$1" -I "$2/profilelib.py" --env "$3" get "person.languages[0].level")" = native ]' _ "$PY" "$S" "$ENVF"
pf get person.nickname >/dev/null 2>&1
check "profile get: a missing key exits 1" [ "$?" -eq 1 ]
cp "$PF" "$T/pf-before.json"
pf set person.phone '"+39 06 0000 0001"' >/dev/null 2>&1
rc=$?
check "profile set without --old: another value there changes nothing and exits 3" sh -c '[ "$1" -eq 3 ] && cmp -s "$2" "$3"' _ "$rc" "$PF" "$T/pf-before.json"
pf set person.phone '"+39 06 0000 0001"' --old '"+39 06 0000 0000"' >/dev/null 2>&1
check "profile set --old: the new value, and the old one in history" sh -c '
    "$1" -I "$2/q.py" "$3" person.phone eq "+39 06 0000 0001" && "$1" -I "$2/q.py" "$3" history len 1 &&
    "$1" -I "$2/q.py" "$3" history.0.field eq person.phone && "$1" -I "$2/q.py" "$3" history.0.old eq "+39 06 0000 0000"' _ "$PY" "$T" "$PF"
pf set person.phone '"+39 06 0000 0001"' >"$T/pf-same.out" 2>&1
rc=$?
check "profile set: the value it holds already is done, with nothing written" sh -c '[ "$1" -eq 0 ] && grep -q "^unchanged" "$2"' _ "$rc" "$T/pf-same.out"
printf '%s' '{"answer": "none", "words": "nothing", "date": "2026-11-12", "source": "chat"}' | pf set private.allergies - >/dev/null 2>&1
check "profile set -: the value from stdin; a new key adds no history" sh -c '
    "$1" -I "$2/q.py" "$3" private.allergies.answer eq none && "$1" -I "$2/q.py" "$3" history len 1' _ "$PY" "$T" "$PF"
pf set history '[]' >/dev/null 2>&1
rc1=$?
pf set "person.languages[0].level" '"fluent"' >/dev/null 2>&1
rc2=$?
pf set person.phone 'not json' >/dev/null 2>&1
rc3=$?
check "profile set: history, a list index and a value that is not JSON are refused (exit 2)" sh -c '
    [ "$1" -eq 2 ] && [ "$2" -eq 2 ] && [ "$3" -eq 2 ]' _ "$rc1" "$rc2" "$rc3"
pf set settings.common.form_facts '["address"]' --yes >/dev/null 2>&1
check "profile get <plugin> <key>: settings.common when the plugin has none" sh -c '
    [ "$("$1" -I "$2/profilelib.py" --env "$3" get cenk-jobs form_facts)" = address ]' _ "$PY" "$S" "$ENVF"
pf set settings.cenk-jobs.form_facts '["birth_date", "id_number"]' --yes >/dev/null 2>&1
check "profile get <plugin> <key>: the plugin's own setting first, a list joined by commas" sh -c '
    [ "$("$1" -I "$2/profilelib.py" --env "$3" get cenk-jobs form_facts)" = "birth_date, id_number" ]' _ "$PY" "$S" "$ENVF"
cp "$PF" "$T/pf-before.json"
pf set settings.common.form_facts '["address", "health"]' --old '["address"]' >/dev/null 2>"$T/pf-ask.err"
rc=$?
check "profile set under settings without --yes: nothing written, exit 1, the key and both values to ask about" sh -c '
    [ "$1" -eq 1 ] && cmp -s "$2" "$3" && grep -qF "settings.common.form_facts is a setting" "$4" &&
    grep -qF "old value ([\"address\"])" "$4" && grep -qF "new one ([\"address\", \"health\"])" "$4" &&
    grep -qF -- "--yes" "$4"' _ "$rc" "$PF" "$T/pf-before.json" "$T/pf-ask.err"
pf set settings.common.form_facts '["address", "health"]' --old '["address"]' --yes >/dev/null 2>&1
rc1=$?
pf set settings.common.form_facts '["address", "health"]' >"$T/pf-same2.out" 2>&1
rc2=$?
check "profile set under settings --yes: written, the old value in history; the value it holds already needs no yes" sh -c '
    [ "$1" -eq 0 ] && "$2" -I "$3/q.py" "$4" settings.common.form_facts.1 eq health &&
    grep -q "\"field\": \"settings.common.form_facts\"" "$4" && [ "$5" -eq 0 ] && grep -q "^unchanged" "$6"' \
    _ "$rc1" "$PY" "$T" "$PF" "$rc2" "$T/pf-same2.out"
cp "$PF" "$T/pf-before.json"
pf erase settings.common.form_facts >/dev/null 2>"$T/pf-ask2.err"
rc1=$?
cp "$PF" "$T/pf-after-ask.json"
pf erase settings.common.form_facts --yes >/dev/null 2>&1
rc2=$?
check "profile erase under settings: without --yes asks and writes nothing; with it the setting and its history go" sh -c '
    [ "$1" -eq 1 ] && cmp -s "$2" "$3" && grep -qF "old value ([\"address\", \"health\"])" "$4" && [ "$5" -eq 0 ] &&
    "$6" -I "$7/q.py" "$8" settings.common.form_facts absent && ! grep -q "settings.common.form_facts" "$8"' \
    _ "$rc1" "$T/pf-after-ask.json" "$T/pf-before.json" "$T/pf-ask2.err" "$rc2" "$PY" "$T" "$PF"
pf set private.allergies.words '"none at all"' --old '"nothing"' >/dev/null 2>&1
printf '{}\n' >"$H/career-records/career.json.before-move-20261112-000000.json"
pf erase private.allergies >"$T/pf-erase.out" 2>&1
check "profile erase: the value and every history entry under it, nothing else" sh -c '
    "$1" -I "$2/q.py" "$3" private.allergies absent && ! grep -q allergies "$3" && "$1" -I "$2/q.py" "$3" history len 1 &&
    grep -q "^erased private.allergies" "$4" && ! grep -q "Manage versions" "$4"' _ "$PY" "$T" "$PF" "$T/pf-erase.out"
check "profile erase: names the move's backups, which may still hold the value" \
    grep -q "career.json.before-move-20261112-000000.json" "$T/pf-erase.out"
rm -f "$H/career-records/career.json.before-move-20261112-000000.json"
"$PY" -I "$S/career_view.py" facts --env "$ENVF" >"$T/pf-facts.json" 2>/dev/null
check "career_view facts: person without address or birth date, form_facts names only, never private or contacts" sh -c '
    "$1" -I "$2/q.py" "$3" person.name eq "Jane Doe" && "$1" -I "$2/q.py" "$3" person.birth_date absent &&
    "$1" -I "$2/q.py" "$3" person.address absent && "$1" -I "$2/q.py" "$3" form_facts.0 eq birth_date &&
    "$1" -I "$2/q.py" "$3" form_facts len 1 && "$1" -I "$2/q.py" "$3" private absent &&
    "$1" -I "$2/q.py" "$3" contacts absent && ! grep -q "vegetarian\|1990-01-02\|Example Street\|sam@example.com" "$3"' _ "$PY" "$T" "$T/pf-facts.json"
"$PY" -I "$S/check_setup.py" --all --env "$ENVF" >"$T/pf-setup.out" 2>&1
check "check_setup: the profile is found; a form_facts name that is no guarded item is warned about" sh -c '
    grep -q "^OK .*Profile (the person" "$1" && grep -q "^WARN.*form_facts.*id_number" "$1"' _ "$T/pf-setup.out"
questions add fact "What is your date of birth?" key=person.birth_date job=F2 >/dev/null 2>&1
questions answer fact-person-birth-date "1990-02-01" >"$T/pf-q1.out" 2>&1
check "answer to a profile key holding another value: not recorded, asked, the question stays open" sh -c '
    grep -q "^ask the person.*fact-person-birth-date" "$1" && "$2" -I "$3/q.py" "$4" person.birth_date eq 1990-01-02 &&
    "$2" -I "$3/q.py" "$5/apply/questions.json" questions.fact-person-birth-date.status eq open' _ "$T/pf-q1.out" "$PY" "$T" "$PF" "$H"
questions answer fact-person-birth-date "1990-02-01" replace=yes >/dev/null 2>&1
check "answer replace=yes: the person's choice goes in, the old value into history" sh -c '
    "$1" -I "$2/q.py" "$3" person.birth_date eq 1990-02-01 && grep -q "\"field\": \"person.birth_date\"" "$3" &&
    "$1" -I "$2/q.py" "$4/apply/questions.json" questions.fact-person-birth-date.status eq answered' _ "$PY" "$T" "$PF" "$H"

cp -R "$T/flat" "$T/gd"
mkdir -p "$T/gd-drive/My Drive/cenk"
cp "$T/gd/profile/profile.json" "$T/gd-drive/My Drive/cenk/profile.json"
use "$T/gd"
CENK_HOME="$T/gd-drive/My Drive/cenk" pf erase private.diet >"$T/gd-erase.out" 2>&1
check "profile erase in a Google Drive: says the earlier versions still hold the value, and how to delete them" grep -q "Manage versions" "$T/gd-erase.out"

cp -R "$T/flat" "$T/np"
rm -rf "$T/np/profile"
use "$T/np"
pf set person.name '"Jane Doe"' >"$T/np-set.out" 2>&1
rc=$?
check "profile set with no profile: exits 1, creates nothing, says to ask the person" sh -c '
    [ "$1" -eq 1 ] && [ ! -e "$2/profile" ] && grep -q "Ask the person whether to create it there" "$3"' _ "$rc" "$H" "$T/np-set.out"
"$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/np-needs.out" 2>&1
check "check_setup --needs: no profile yet, with the place to suggest" grep -q "^profile: none yet: ask the person where to create it" "$T/np-needs.out"
questions add fact "Any dietary needs?" key=diet personal=yes job=F2 >/dev/null 2>&1
questions answer fact-diet "None." >"$T/np-q.out" 2>&1
check "answer with no profile: not recorded, listed under no profile, nothing created" sh -c '
    grep -q "^no profile.*fact-diet" "$1" && "$2" -I "$3/q.py" "$4/apply/questions.json" questions.fact-diet.status eq open &&
    [ ! -e "$4/profile" ] && [ ! -e "$4/career-records/personal.json" ]' _ "$T/np-q.out" "$PY" "$T" "$H"
pf create "$H/elsewhere" >"$T/np-create1.out" 2>&1
rc=$?
check "profile create: refused in another folder than CENK_HOME names" sh -c '
    [ "$1" -eq 1 ] && [ ! -e "$2/elsewhere" ] && grep -q "CENK_HOME names" "$3"' _ "$rc" "$H" "$T/np-create1.out"
pf create "$H/profile" >/dev/null 2>&1
rc=$?
check "profile create: profile.json in the cenk folder, empty, without touching job-search.env" sh -c '
    [ "$1" -eq 0 ] && [ "$(cat "$2/profile/profile.json")" = "{}" ] && ! grep -q "PROFILE=" "$2/job-search.env"' _ "$rc" "$H"
pf create "$H/profile" >/dev/null 2>&1
rc=$?
check "profile create: refused when a profile exists" [ "$rc" -eq 1 ]
CENK_BASE= "$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/nobase-needs.out" 2>&1
check "check_setup --needs without cenk-base: names it and the install line" sh -c '
    grep -q "^profile: cenk-base is not loaded" "$1" && grep -q "claude plugin install cenk-jobs@cenk" "$1"' _ "$T/nobase-needs.out"
mkdir -p "$T/old-base/lib"
echo 'ABSENT = object()' >"$T/old-base/lib/profile.py"
CENK_BASE="$T/old-base" "$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/oldbase-needs.out" 2>&1
rc=$?
check "check_setup --needs with a cenk-base that lacks what cenk-jobs uses: no traceback, names the cause" sh -c '
    [ "$1" -eq 0 ] && grep -q "^profile: .*cannot be used (no ProfileError" "$2" && ! grep -q Traceback "$2"' \
    _ "$rc" "$T/oldbase-needs.out"

# --- move_to_profile: the person's facts from the old records into the profile, once -----------------------------------
cp -R "$T/flat" "$T/mv"
use "$T/mv"
P="$H/profile/profile.json"
C="$H/career-records/career.json"
echo '{"person": {"name": "Jane Doe", "email": "jane@example.com"}}' >"$P"
cat >"$C" <<EOF
{"profile": {"name": "Jane Doe", "headline": "Engineer", "citizenship": ["Italian"], "work_authorisation": "EU citizen",
             "languages": [{"language": "Italian", "level": "native"}], "location": "Rome, Italy",
             "pronouns_on_linkedin": "she/her",
             "contact": {"email": "jane.doe@example.org", "phone": "+39 06 0000 0007",
                         "linkedin": "https://www.linkedin.com/in/jane-example",
                         "github": {"account": "jane-example", "on_cv": true}}},
 "references": {"_about": "referees", "rows": [
   {"name": "Sam Example", "email": "sam@example.com", "relation": "former manager", "company": "Acme Corp",
    "worked_together_since": "2020", "agreed_on": "2026-11-01"},
   {"name": "Alex Example", "phone": "+39 06 0000 0009", "relation": "colleague"}]},
 "experience": [{"id": "acme", "employer": "Acme Corp", "dates": {"cv": "2020-2024"}}],
 "employment_timeline": {"heading": "Timeline"},
 "history": [{"date": "2026-10-01", "path": "profile.contact.phone", "old": "+39 06 0000 0006"}],
 "skills": ["Java"], "form_answers": {}, "never_claim": []}
EOF
cat >"$H/career-records/personal.json" <<EOF
{"_about": "private", "facts": {
  "adjustments": {"answer": "None needed.", "typed": "none needed", "date": "2026-11-01", "source": "chat"},
  "lawyer": {"name": "Jo Example", "email": "jo@example.com", "role": "employment lawyer"},
  "self_id": {"gender": "woman", "date": "2026-11-01", "words": "woman"}}}
EOF
mkdir -p "$H/notes" "$H/job-applications/pending/acme"
echo "Call me at +39 06 0000 0007" >"$H/notes/old.md"
echo "not a real pdf" >"$H/notes/old.pdf"
echo "+39 06 0000 0007" >"$H/job-applications/pending/acme/answers.md"
cp "$P" "$T/mv-before.json"
"$PY" -I "$S/move_to_profile.py" --env "$ENVF" >"$T/mv-dry.out" 2>&1
rc=$?
check "move dry run: what moves, what differs and what waits; nothing written; exit 3 for a different value" sh -c '
    [ "$1" -eq 3 ] && cmp -s "$2" "$3" &&
    grep -q "^add  *person.phone <- MASTER_RECORD profile.contact.phone" "$4" && grep -q "^done  *person.name" "$4" &&
    grep -q "^different  *person.email" "$4" && grep -q "^confirm  *person.pronouns" "$4" &&
    grep -q "^add  *contacts.referee-sam" "$4" && grep -q "^add  *contacts.lawyer <- PERSONAL_RECORD facts.lawyer" "$4" &&
    grep -q "^add  *private.adjustments <- PERSONAL_RECORD facts.adjustments" "$4" &&
    grep -q "^ask .*contacts.referee-alex" "$4" && grep -q "^by hand .*experience\[0..0\]" "$4" &&
    grep -q "history: entries about profile.contact.phone" "$4"' _ "$rc" "$P" "$T/mv-before.json" "$T/mv-dry.out"
check "move dry run: lists the main-folder files that repeat a value, never an application folder" sh -c '
    grep -q "^  notes/old.md (person.phone)" "$1" && grep -q "^  notes/old.pdf (beside notes/old.md)" "$1" &&
    ! grep -q "job-applications" "$1"' _ "$T/mv-dry.out"
check "move: prints field names and paths, never a value" sh -c '
    ! grep -q "0000 0007\|0000 0009\|sam@example.com\|None needed\|Italian\|she/her\|jane-example" "$1"' _ "$T/mv-dry.out"
"$PY" -I "$S/move_to_profile.py" --env "$ENVF" --apply >"$T/mv-apply.out" 2>&1
rc=$?
check "move --apply: adds what the profile lacks, never writes over another value" sh -c '
    [ "$1" -eq 3 ] && "$2" -I "$3/q.py" "$4" person.phone eq "+39 06 0000 0007" &&
    "$2" -I "$3/q.py" "$4" person.email eq jane@example.com && "$2" -I "$3/q.py" "$4" person.links.github eq jane-example &&
    "$2" -I "$3/q.py" "$4" person.location.city eq Rome && "$2" -I "$3/q.py" "$4" person.nationality.0 eq Italian &&
    "$2" -I "$3/q.py" "$4" contacts.referee-sam.since eq 2020 && "$2" -I "$3/q.py" "$4" contacts.referee-sam.role eq referee &&
    "$2" -I "$3/q.py" "$4" contacts.lawyer.email eq jo@example.com &&
    "$2" -I "$3/q.py" "$4" private.adjustments.words eq "none needed" && "$2" -I "$3/q.py" "$4" private.self_id.gender eq woman &&
    "$2" -I "$3/q.py" "$4" person.pronouns absent && "$2" -I "$3/q.py" "$4" history absent' _ "$rc" "$PY" "$T" "$P"
"$PY" -I "$S/move_to_profile.py" --env "$ENVF" --apply --confirm person.pronouns >/dev/null 2>&1
check "move --apply --confirm: a field to confirm moves only with the person's yes" q "$P" person.pronouns eq she/her
"$PY" -I "$S/move_to_profile.py" --env "$ENVF" --apply --remove-old >/dev/null 2>&1
check "move: --apply and --remove-old together are refused (exit 2)" [ "$?" -eq 2 ]
"$PY" -I "$S/move_to_profile.py" --env "$ENVF" --remove-old >"$T/mv-rm.out" 2>&1
check "move --remove-old: removes only what the profile holds unchanged, after a backup" sh -c '
    "$1" -I "$2/q.py" "$3" profile.contact.phone absent && "$1" -I "$2/q.py" "$3" profile.contact.email eq jane.doe@example.org &&
    "$1" -I "$2/q.py" "$3" profile.contact.github.on_cv eq True && "$1" -I "$2/q.py" "$3" profile.contact.github.account absent &&
    "$1" -I "$2/q.py" "$3" profile.headline eq Engineer && "$1" -I "$2/q.py" "$3" profile.pronouns_on_linkedin absent &&
    "$1" -I "$2/q.py" "$3" references absent && "$1" -I "$2/q.py" "$3" experience.0.employer eq "Acme Corp" &&
    ls "$4"/career-records/career.json.before-move-*.json >/dev/null 2>&1' _ "$PY" "$T" "$C" "$H"
check "move --remove-old: the old private record, all moved, is deleted; its backup is named for deleting" sh -c '
    [ ! -e "$1/career-records/personal.json" ] && grep -q "personal.json.before-move-" "$2"' _ "$H" "$T/mv-rm.out"

# --- to-dos: track.py todo, and the to-dos a sent or ended job loses ---------------------------------------------------
day() { "$PY" -I -c 'import datetime, sys; print((datetime.date.today() + datetime.timedelta(days=int(sys.argv[1]))).isoformat())' "$1"; }
D0=$(day 0)
cp -R "$T/flat" "$T/todo-flat"
use "$T/todo-flat"
TF="$H/apply/targets.json"
track todo F1 add waiting "reply on the interview date" >/dev/null 2>&1
check "todo add: the kind, the text and today as since" sh -c '
    "$1" -I "$2/q.py" "$3" jobs.0.todo.0.kind eq waiting && "$1" -I "$2/q.py" "$3" jobs.0.todo.0.since eq "$4" &&
    "$1" -I "$2/q.py" "$3" jobs.0.todo.0.text eq "reply on the interview date"' _ "$PY" "$T" "$TF" "$D0"
check "todo add: an unknown kind is refused and nothing is written" sh -c '
    ! "$1" -I "$2/track.py" todo F1 add someday "x" --env "$3" >/dev/null 2>&1 && "$1" -I "$4/q.py" "$5" jobs.0.todo len 1' \
    _ "$PY" "$S" "$ENVF" "$T" "$TF"
check "todo add: a due that is no date is refused" sh -c '! "$1" -I "$2/track.py" todo F1 add task "x" due=tomorrow --env "$3" >/dev/null 2>&1' \
    _ "$PY" "$S" "$ENVF"
track todo F1 add todo "approve the letter" session=local_a1 where=pc >/dev/null 2>&1
check "todo add: a to-do names its session by id" q "$TF" jobs.0.todo.1.session eq local_a1
track todo F1 list >"$T/todo-list.out" 2>&1
check "todo list: numbered, with the kind" sh -c 'grep -q "^ 1 waiting " "$1" && grep -q "^ 2 todo .*approve the letter" "$1"' _ "$T/todo-list.out"
track todo F1 done 1 >/dev/null 2>&1
check "todo done <n>: that one goes, the other stays" sh -c '
    "$1" -I "$2/q.py" "$3" jobs.0.todo len 1 && "$1" -I "$2/q.py" "$3" jobs.0.todo.0.text eq "approve the letter"' _ "$PY" "$T" "$TF"
track set F1 needs-person "still waiting" >/dev/null 2>&1
check "set: a status that does not end the job keeps its to-dos" q "$TF" jobs.0.todo len 1
track set F1 submitted "sent in the test" >"$T/todo-set.out" 2>&1
check "set submitted: the to-dos are dropped, printed and kept in the history" sh -c '
    grep -q "dropped 1 to-do(s): approve the letter" "$1" && "$2" -I "$3/q.py" "$4" jobs.0.todo absent &&
    "$2" -I "$3/q.py" "$4" "jobs.0.history.status=submitted.todo_dropped.0.text" eq "approve the letter"' \
    _ "$T/todo-set.out" "$PY" "$T" "$TF"
track todo F1 add task "book the interview" >/dev/null 2>&1
track set F1 submitted "a new note, the same status" >/dev/null 2>&1
check "set: the same status again drops nothing" q "$TF" jobs.0.todo len 1
track todo F2 add click "sign in" >/dev/null 2>&1
track todo F2 add click "open the page" >/dev/null 2>&1
track todo F2 add todo "answer" >/dev/null 2>&1
track todo F2 done kind=click >/dev/null 2>&1
check "todo done kind=: every to-do of that kind" sh -c '
    "$1" -I "$2/q.py" "$3" jobs.1.todo len 1 && "$1" -I "$2/q.py" "$3" jobs.1.todo.0.kind eq todo' _ "$PY" "$T" "$TF"
track set F2 excluded "employer excluded in the test" >/dev/null 2>&1
check "set excluded: the to-dos are dropped too" q "$TF" jobs.1.todo absent
cp -R "$T/old" "$T/todo-split"
use "$T/todo-split"
track split --apply >/dev/null 2>&1
track todo J1 add urgent "type the emailed code" where=pc >/dev/null 2>&1
check "todo on a split tracker, the older shape: the to-do is in the summary row, not the detail" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.jobs.0.todo.0.kind eq urgent &&
    "$1" -I "$2/q.py" "$3/apply/details/jobs/J1.json" todo absent' _ "$PY" "$T" "$H"
track set J1 submitted "sent in the test" >/dev/null 2>&1
check "set submitted on a split tracker: dropped from the row, kept in the detail's history" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.jobs.0.todo absent &&
    "$1" -I "$2/q.py" "$3/apply/details/jobs/J1.json" "history.status=submitted.todo_dropped.0.text" eq "type the emailed code"' \
    _ "$PY" "$T" "$H"

# --- the dashboard export: ended jobs, steps from PIPELINE, one row per job, Claude's next, logins -------------------
# A made-up search. D1 moves forward (a take-home done, a test coming, a questionnaire past due); D2 shares D1's
# process; D3 was rejected and D4 declined after sending; D5 waits on the person; D6's site is signed in; D7 is found;
# D8 is excluded; D9 is sent, with its old not-applied folder kept.
mkhome "$T/dash" flat
use "$T/dash"
cat >"$T/mkdash.py" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
now = datetime.datetime.now().replace(microsecond=0)
job = lambda i, company, title, status, **more: dict(  # noqa: E731
    {"id": i, "company": company, "title": title, "url": f"https://example.com/{i.lower()}", "status": status,
     "note": "made up"}, **more)
jobs = [
    job("D1", "Acme Corp", "Engineer", "submitted", applied=day(-5),
        todo=[{"kind": "waiting", "text": "feedback on the take-home", "since": day(-1)}]),
    job("D2", "Acme Corp", "Staff Engineer", "submitted", applied=day(-5)),
    job("D3", "Beta Ltd", "Analyst", "submitted", applied=day(-5),
        todo=[{"kind": "todo", "text": "approve the letter", "since": day(-5)},
              {"kind": "todo", "text": "a to-do without a date"}]),
    job("D4", "Gamma Inc", "Designer", "submitted", applied=day(-5),
        todo=[{"kind": "todo", "text": "send the withdrawal email", "since": day(-1)},
              {"kind": "todo", "text": "press Submit", "since": day(-5)}]),
    job("D5", "Delta GmbH", "Tester", "needs-person",
        todo=[{"kind": "todo", "text": "the newer to-do", "since": day(-1)},
              {"kind": "todo", "text": "the older to-do", "since": day(-5)},
              {"kind": "task", "text": "call the recruiter", "due": day(-3), "since": day(-5)},
              {"kind": "task", "text": "send the form", "due": day(1), "since": day(-1)},
              {"kind": "waiting", "text": "the recruiter's reply", "since": day(-3)},
              {"kind": "todo", "text": "a to-do from before the since date"}]),
    job("D6", "Epsilon Co", "Developer", "account-needed", platform="Workday"),
    job("D7", "Zeta Works", "Architect", "found"),
    job("D8", "Eta Labs", "Lead", "excluded", platform="Workday",
        todo=[{"kind": "todo", "text": "a to-do left on an excluded job", "since": day(0)}]),
    job("D9", "Theta AG", "Manager", "needs-person"),
]
pipeline = {
    "D1": {"stage": "approved", "steps": [
        {"date": day(-3), "due": day(1), "name": "Take-home task", "with": "the team", "done": day(0)},
        {"date": day(5), "due": day(5), "name": "Online test", "with": "the recruiter",
         "mail": "https://mail.example.com/1"},
        {"date": day(-5), "due": day(-3), "name": "Questionnaire", "with": "the recruiter"}]},
    "D2": {"same_as": "D1"},
    "D3": {"stage": "rejected", "date": day(-3), "reason": "made up"},
    "D4": {"stage": "declined", "date": day(-1), "why": "other", "reason": "made up"},
}
site = lambda i, status, checked, **more: dict(  # noqa: E731
    {"id": i, "name": i, "kind": "site", "status": status, "checked": checked.isoformat(), "note": "made up",
     "jobs": []}, **more)
logins = [
    site("Workday · Epsilon Co", "signed-in", now),
    site("Workday · Eta Labs", "expired", now, fix="sign in again"),
    site("Greenhouse", "signed-in", now - datetime.timedelta(days=6)),
    site("Lever", "signed-in", now - datetime.timedelta(hours=1)),
]
for name, data in (("targets", {"jobs": jobs}), ("pipeline", pipeline), ("logins", {"logins": logins})):
    with open(f"{home}/apply/{name}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
PYEOF
"$PY" -I "$T/mkdash.py" "$H"
build() { "$PY" -I "$S/build_app_folders.py" --env "$ENVF"; }
export_dash() { "$PY" -I "$S/export_dashboard.py" "$@" --env "$ENVF"; }
build >/dev/null 2>&1
# D9 is sent; its not-applied folder holds a file that cannot move (the new folder has one of that name), so it stays.
STALE="$H/job-applications/not-applied/Theta AG - Manager"
track set D9 submitted "sent in the test" >/dev/null 2>&1
mkdir -p "$H/job-applications/pending/$D0 Theta AG - Manager"
echo "my notes" >"$STALE/notes.md"
echo "newer notes" >"$H/job-applications/pending/$D0 Theta AG - Manager/notes.md"
build >"$T/dash-build.out" 2>&1
check "build_app_folders: the sent job's old folder is kept for its notes" sh -c '[ -f "$1/notes.md" ] && grep -q "kept, as they hold other files" "$2"' \
    _ "$STALE" "$T/dash-build.out"
check "build_app_folders: an application that shares a process is filed in that one's stage" sh -c 'ls "$1/job-applications/approved" | grep -q "Acme Corp - Staff Engineer"' _ "$H"
check "build_app_folders: a done step says so and is no next step; the coming one is" sh -c '
    grep -q "Take-home task.*done $2" "$1"/job-applications/approved/*"Acme Corp - Engineer"/overview.md &&
    ! grep "^- \*\*" "$1/job-applications/README.md" | grep -q "Take-home task" &&
    grep "^- \*\*" "$1/job-applications/README.md" | grep -q "Online test"' _ "$H" "$D0"
# A sent job shows only the letter its sent record names: a prepared one for a form with no letter field is left out.
cp "$H/apply/targets.json" "$T/targets-letter.bak"
mkdir -p "$H/apply/letters"
echo "made-up letter" >"$H/apply/letters/prepared-letter.pdf"
cat >"$T/mkletter.py" <<'PYEOF'
import json
import sys

path, key = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as f:
    d = json.load(f)
for j in d["jobs"]:
    if j["id"] == "D9":
        j[key] = "apply/letters/prepared-letter.pdf"
with open(path, "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
PYEOF
"$PY" -I "$T/mkletter.py" "$H/apply/targets.json" letter_pdf
build >/dev/null 2>&1
SENTDIR=$(ls -d "$H"/job-applications/pending/*"Theta AG - Manager" | head -n 1)
check "build_app_folders: a sent job whose record names no letter keeps its prepared one, as before" sh -c '
    grep -q "Cover letter:\*\* \[prepared-letter.pdf\]" "$1/overview.md" && [ -f "$1/prepared-letter.pdf" ]' _ "$SENTDIR"
rm -f "$SENTDIR/prepared-letter.pdf"
track set D9 submitted "sent, the form had no letter field" letter=none >/dev/null 2>&1
build >/dev/null 2>&1
check "build_app_folders: letter=none in the sent record lists no letter and copies none" sh -c '
    grep -q "Cover letter:\*\* none sent (the form had no letter field)" "$1/overview.md" && [ ! -f "$1/prepared-letter.pdf" ]' _ "$SENTDIR"
cp "$T/targets-letter.bak" "$H/apply/targets.json"
rm -f "$SENTDIR/prepared-letter.pdf" "$H/apply/letters/prepared-letter.pdf"
build >/dev/null 2>&1
OUT="$T/dash-out"
# 0.37.0: the calendar and the page against the records. D1's step 2 is in 5 days; D3 (Beta Ltd) was rejected.
cat >"$T/mkcal.py" <<'PYEOF'
import datetime
import json
import sys

day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
ev = lambda i, summary, start, desc="", colour="3": {"id": i, "summary": summary, "description": desc,  # noqa: E731
                                                   "colorId": colour, "start": start, "end": start}
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump({"events": [ev("e1", "Job search · Beta Ltd: reply due", {"date": day(2)}, "[job-search: D3 due]"),
                          ev("e2", "Lunch", {"date": day(1)}, colour="")]}, f)
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump({"events": [ev("e3", "Online test with Acme Corp", {"date": day(5)})]}, f)
PYEOF
"$PY" -I "$T/mkcal.py" "$T/cal-1.json" "$T/cal-2.json"
export_dash --check --all --calendar "$T/cal-1.json" >"$T/cal-1.out" 2>&1
check "export --calendar: an event of an ended job, and a coming step with no event, are named; another event is not" sh -c '
    grep -q "^check: calendar: .* \"Job search · Beta Ltd: reply due\" is for D3 Beta Ltd, which ended (rejected " "$1" &&
    grep -q "^check: calendar: no event for D1 Acme Corp step 2 \"Online test\" on " "$1" && ! grep -q "Lunch" "$1"' _ "$T/cal-1.out"
export_dash --check --all --calendar "$T/cal-2.json" >"$T/cal-2.out" 2>&1
check "export --calendar: an invitation titled with the company on the step's date counts as its event" sh -c '
    ! grep -q "calendar:" "$1" && grep -q "mismatches$" "$1"' _ "$T/cal-2.out"
check "calendar check: an event at another time than the step, by its job tag" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import export_dashboard as x
env = {"CALENDAR_COLOR": "3"}
jobs = [{"id": "J1", "company": "Acme", "status": "submitted"}]
pipe = {"J1": {"stage": "approved", "steps": [{"date": "2026-12-01", "time": "10:00-11:00", "name": "Interview"}]}}
cal = {"events": [{"id": "a", "summary": "Job search · Acme interview", "colorId": "3", "description": "[job-search: J1 step 1]",
                   "start": {"dateTime": "2026-12-01T09:00:00"}}]}
out = x.calendar_checks(env, cal, jobs, pipe, "2026-11-20")
assert len(out) == 1 and "is at 10:00 in PIPELINE, its event at 09:00" in out[0], out
cal["events"][0]["start"]["dateTime"] = "2026-12-01T10:00:00"
assert x.calendar_checks(env, cal, jobs, pipe, "2026-11-20") == []
del pipe["J1"]["steps"][0]["time"]
assert x.calendar_checks(env, cal, jobs, pipe, "2026-11-20") == []' "$S"
check "outcome check: a rejection whose reason says the role was filled reads closed; a plain no does not" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import export_dashboard as x
jobs = [{"id": "J1", "company": "Acme"}, {"id": "J2", "company": "Beta"}, {"id": "J3", "company": "Gamma"}]
pipe = {"J1": {"stage": "rejected", "reason": "email: the position has been filled"},
        "J2": {"stage": "rejected", "reason": "we will not move forward with you"},
        "J3": {"stage": "closed", "reason": "the role was filled"}}
out = x.outcome_checks(jobs, pipe)
assert len(out) == 1 and out[0].startswith("recorded rejected, its reason reads closed: J1 Acme"), out' "$S"
cp "$S/../templates/dashboard/index.html" "$T/page-now.html"
sed 's/data-tab="sessions"/data-tab="old"/' "$S/../templates/dashboard/index.html" >"$T/page-old.html"
check "export --page: the plugin's template passes; an older copy is the first check line" sh -c '
    "$1" -I "$2/export_dashboard.py" --check --page "$3" --env "$5" | grep -qv "dashboard page is not" &&
    ! "$1" -I "$2/export_dashboard.py" --check --page "$3" --env "$5" | grep -q "dashboard page is not" &&
    "$1" -I "$2/export_dashboard.py" --check --page "$4" --env "$5" | head -n 1 | grep -q "^check: the dashboard page is not the plugin.s template"' \
    _ "$PY" "$S" "$T/page-now.html" "$T/page-old.html" "$ENVF"
export_dash "$OUT" >"$T/dash-export.out" 2>&1
check "export: runs and writes the seven files" sh -c 'grep -q "applications, " "$1" && for f in index applications steps actions logins excluded sessions; do [ -f "$2/$f.json" ] || exit 1; done' \
    _ "$T/dash-export.out" "$OUT"
# dq.py <file> <expression>: PASS when the expression is true; R is the file, K a list's rows by key (or id).
cat >"$T/dq.py" <<'PYEOF'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    R = json.load(f)
K = {r.get("key", r.get("id")): r for r in R} if isinstance(R, list) else {}
pos =lambda text: next(i for i, r in enumerate(R) if r.get("text") == text)  # noqa: E731
sys.exit(0 if eval(sys.argv[2]) else 1)
PYEOF
dq() { "$PY" -I "$T/dq.py" "$@"; }
check "export: one application row per job; the kept not-applied folder of a sent job is not counted" dq "$OUT/applications.json" \
    'len(R) == len(K) == 8 and K["D9"]["stage"] == "Waiting for reply"'
check "export: the stage counts follow" dq "$OUT/index.json" \
    'K["stage:Not sent"]["n"] == 3 and K["stage:Waiting for reply"]["n"] == 1 and K["stage:Moving forward"]["n"] == 2'
check "export: the header names weekdays when no days are set" dq "$OUT/index.json" 'K["meta:run"]["label"].endswith("Next: weekdays at 19:00.")'
for d in daily none "Mon, Wed"; do
    { cat "$ENVF"; echo "SEARCH_DAYS=$d"; echo "SEARCH_TIME=08:30"; } >"$H/days.env"
    "$PY" -I "$S/export_dashboard.py" "$T/dash-days" --env "$H/days.env" >/dev/null 2>&1
    cp "$T/dash-days/index.json" "$T/days-$(echo "$d" | tr -d ' ,').json"
done
rm -f "$H/days.env"
check "export: the header follows SEARCH_DAYS and SEARCH_TIME" sh -c '
    "$1" -I "$2/dq.py" "$2/days-daily.json" "K[\"meta:run\"][\"label\"].endswith(\"Next: every day at 08:30.\")" &&
    "$1" -I "$2/dq.py" "$2/days-none.json" "K[\"meta:run\"][\"label\"].endswith(\"No run scheduled.\")" &&
    "$1" -I "$2/dq.py" "$2/days-MonWed.json" "K[\"meta:run\"][\"label\"].endswith(\"Next: Mon, Wed at 08:30.\")"' _ "$PY" "$T"
check "export: a waiting to-do is never in Do now" dq "$OUT/actions.json" 'not any("take-home" in r["text"] or "reply" in r["text"] for r in R)'
check "export: the wait is on the last done step, with since" dq "$OUT/steps.json" \
    'K["D1#1"]["state"] == "done" and K["D1#1"]["awaits"] == "feedback on the take-home" and K["D1#1"]["since"] != ""'
check "export: a job without steps gets a waiting row of its own" dq "$OUT/steps.json" \
    'K["D5#wait"]["state"] == "waiting" and K["D5#wait"]["date"] == K["D5#wait"]["since"] != ""'
check "export: the waits are counted" dq "$OUT/index.json" 'K["actions:waiting"]["n"] == 2'
check "export: a rejected job lists no older to-do" dq "$OUT/actions.json" '"D3:1" not in K and "D3:2" not in K'
check "export: a to-do set on the day a sent job ended stays; an older one goes" dq "$OUT/actions.json" \
    'K["D4:1"]["text"] == "send the withdrawal email" and "D4:2" not in K'
check "export: a job ended by its tracker status lists no to-do" dq "$OUT/actions.json" '"D8:1" not in K'
check "export: a past due date is late, never urgent; one due tomorrow is urgent" dq "$OUT/actions.json" \
    'K["D5:3"]["kind"] == "late" and K["D5:4"]["kind"] == "urgent"'
check "export: a done step due tomorrow makes no row; the coming test makes one task" dq "$OUT/actions.json" \
    '"D1#1:do" not in K and K["D1#2:do"]["kind"] == "task" and K["D1#2:do"]["link"] == "https://mail.example.com/1"'
check "export: a step past its due date without done is late" dq "$OUT/actions.json" \
    'K["D1#3:do"]["kind"] == "late" and "was due" in K["D1#3:do"]["text"]'
check "export: the step states come from PIPELINE" dq "$OUT/steps.json" \
    'K["D1#2"]["state"] == "upcoming" and K["D1#3"]["state"] == "past" and K["D1#1"]["due"] > K["D1#1"]["done"] != ""'
check "export: a shared process is on the steps of the application that owns it, once" dq "$OUT/steps.json" \
    'K["D1#2"]["also"] == ["D2"] and not any(r["app"] == "D2" for r in R)'
check "export: the order is urgent, then dates with the past due first, then the older to-do first" dq "$OUT/actions.json" \
    'R[0]["kind"] == "urgent" and pos("call the recruiter") < pos("the older to-do") < pos("the newer to-do")'
check "export: a job whose site is signed in is Claude's next" dq "$OUT/actions.json" \
    'any(r["kind"] == "queued" and r["apps"] == ["D6"] and "ready to send" in r["text"] for r in R)'
check "export: a found job nobody owns is a Do now row of its own: the gap is never silent" dq "$OUT/actions.json" \
    'K["D7:noowner"]["kind"] == "todo" and K["D7:noowner"]["text"].startswith("Waits on you: unknown, ask Claude")'
check "export: the new kinds are counted" dq "$OUT/index.json" 'K["actions:late"]["n"] == 2 and K["actions:queued"]["n"] == 1'
check "export: an excluded employer's own site is left out, whatever its state" sh -c '
    "$1" -I "$2/dq.py" "$3/logins.json" "not any(\"Eta Labs\" in r[\"id\"] for r in R) and len(R) == 3" &&
    "$1" -I "$2/dq.py" "$3/actions.json" "not any(r[\"key\"].startswith(\"login:\") for r in R)"' _ "$PY" "$T" "$OUT"
check "export: a sign-in checked 6 days ago is stale and not counted as working" sh -c '
    "$1" -I "$2/dq.py" "$3/logins.json" "K[\"Greenhouse\"][\"stale\"] == \"yes\" and K[\"Lever\"][\"stale\"] == \"\"" &&
    "$1" -I "$2/dq.py" "$3/index.json" "\"logins:ok\" not in K"' _ "$PY" "$T" "$OUT"
# A proposed date is no task; a step left open on a job that is over is "ended", never past due.
cp "$H/apply/pipeline.json" "$T/pipeline.bak"
cat >"$T/mkprop.py" <<'PYEOF'
import json
import sys

path, how = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as f:
    p = json.load(f)
if how == "proposed":
    p["D1"]["steps"][1]["proposed"] = True
else:
    p["D1"].update(stage="rejected", date=sys.argv[3])
with open(path, "w", encoding="utf-8") as f:
    json.dump(p, f, indent=2)
PYEOF
"$PY" -I "$T/mkprop.py" "$H/apply/pipeline.json" proposed
export_dash "$T/dash-prop" >/dev/null 2>&1
check "export: a proposed step reads proposed and is no task in Do now" sh -c '
    "$1" -I "$2/dq.py" "$2/dash-prop/steps.json" "K[\"D1#2\"][\"state\"] == \"proposed\"" &&
    "$1" -I "$2/dq.py" "$2/dash-prop/actions.json" "\"D1#2:do\" not in K"' _ "$PY" "$T"
cp "$T/pipeline.bak" "$H/apply/pipeline.json"
"$PY" -I "$T/mkprop.py" "$H/apply/pipeline.json" over "$(day 0)"
export_dash "$T/dash-over" >"$T/over-export.out" 2>&1
check "export: an open step of a job that is over is ended: not upcoming, not past due" sh -c '
    "$1" -I "$2/dq.py" "$2/dash-over/steps.json" "K[\"D1#2\"][\"state\"] == \"ended\" and K[\"D1#3\"][\"state\"] == \"ended\" and K[\"D1#1\"][\"state\"] == \"done\"" &&
    "$1" -I "$2/dq.py" "$2/dash-over/actions.json" "\"D1#2:do\" not in K and \"D1#3:do\" not in K" &&
    ! grep -q "^check: past due: D1 step" "$3"' _ "$PY" "$T" "$T/over-export.out"
cp "$T/pipeline.bak" "$H/apply/pipeline.json"
# With a run recorded, a state from before the run started was not looked at in it: connectors too.
cp "$H/apply/logins.json" "$T/logins.bak"
cat >"$T/mkrun.py" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
now = datetime.datetime.now().replace(microsecond=0)
with open(f"{home}/apply/logins.json", encoding="utf-8") as f:
    data = json.load(f)
for r in data["logins"]:
    if r["id"] == "Lever":
        r["note"] = "create the account first"
data["logins"].append({"id": "gmail", "name": "Gmail", "kind": "connector", "status": "connected",
                       "checked": (now - datetime.timedelta(hours=2)).isoformat(), "note": "answered", "jobs": []})
with open(f"{home}/apply/logins.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
with open(f"{home}/apply/usage-log.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps({"time": (now - datetime.timedelta(minutes=30)).isoformat(), "step": "run", "result": "started"}) + chr(10))
PYEOF
"$PY" -I "$T/mkrun.py" "$H"
export_dash "$T/dash-run" >"$T/run-export.out" 2>&1
check "export: with a run recorded, a state from before its start reads not checked, a connector too" sh -c '
    "$1" -I "$2/dq.py" "$2/dash-run/logins.json" "K[\"Lever\"][\"stale\"] == \"yes\" and K[\"gmail\"][\"stale\"] == \"yes\" and K[\"Workday · Epsilon Co\"][\"stale\"] == \"\"" &&
    "$1" -I "$2/dq.py" "$2/dash-run/logins.json" "sum(1 for r in R if r[\"status\"] in (\"signed-in\", \"connected\") and not r[\"stale\"]) == 1"' _ "$PY" "$T"
check "check: a connector not checked in this run" grep -q "^check: connectors not checked in this run: Gmail (last " "$T/run-export.out"
check "check: a row that reads signed in while its note asks for an account" grep -q "^check: reads signed in or connected, but its note asks for a sign-in or an account: Lever " "$T/run-export.out"
check "check: only a sign-in older than 3 days is named as old" sh -c 'grep "^check: sign-ins not checked for more than 3 days" "$1" | grep -q "Greenhouse" && ! grep "^check: sign-ins not checked for more than 3 days" "$1" | grep -q "Lever"' _ "$T/run-export.out"
cp "$T/logins.bak" "$H/apply/logins.json"
rm -f "$H/apply/usage-log.jsonl"
# The cross-check: one line per mismatch between the records and the page; it changes nothing and never fails a run.
files_of() { find "$1" -type f | sort | cksum; }
# 0.69.0: the folder lines (a second folder, PIPELINE and a folder) are the old road's: without the build's index.
rm -f "$H/job-applications/index.json"
BEFORE=$(files_of "$H")
export_dash --check --all >"$T/check1.out" 2>&1
check "export --check: exits 0 and writes no file" sh -c '[ "$1" = 0 ] && [ "$2" = "$3" ]' _ "$?" "$BEFORE" "$(files_of "$H")"
has() { grep -q "^check: $1" "$T/${2:-check1.out}"; }
check "check: a second folder of one job" \
    has "duplicate folders: 1 (the second is not counted): D9 in pending and not-applied$"
check "check: to-dos on a rejected job, with the command that removes them" has "to-do on an ended job: D3 (rejected $(day -3)), 2 to-do(s) -> track.py todo D3 done all"
check "check: to-dos on a job ended by its status, and on one where a later to-do stays" sh -c '
    grep -q "^check: to-do on an ended job: D8 (excluded), 1 to-do(s) -> track.py todo D8 done all" "$1" &&
    grep -q "^check: to-do on an ended job: D4 (declined .*), 1 to-do(s) -> track.py todo D4 done <n>" "$1"' _ "$T/check1.out"
check "check: the jobs with to-dos without since, in one line" has "to-dos without since: D5 (1) -> track.py todo"
check "check: a past due to-do, and a past due step (records.py steps, with its command)" sh -c '
    grep -q "^check: past due: D5 \"call the recruiter\", due $2" "$1" &&
    grep -q "^check: steps: [0-9]* past step(s) not done: .*D1 step [0-9]* \"Questionnaire\" due $2.* -> track.py step <id> done <n> <date>" "$1"' \
    _ "$T/check1.out" "$(day -3)"
check "check: a job whose site is signed in and that nobody started" has "ready, not started: D6 (Workday .* Epsilon Co is signed in)"
check "check: a found job without an owner" has "no owner: D7 (found or pending; no to-do, question or session)"
check "check: sign-ins not checked for days" has "sign-ins not checked for more than 3 days: Greenhouse (6 days)"
check "check: an excluded employer without a source" has "excluded employers without a source: Eta Labs"
check "check: the last line counts them" grep -q "^check: 1[0-9] mismatches" "$T/check1.out"
cp -R "$T/flat" "$T/clean"
use "$T/clean"
track set F2 skipped "does not fit" >/dev/null 2>&1
# F1 waits on the person: with a to-do that says what, the records agree (0.42.0: without one it is a check line).
track wait F1 needs-person "a phone number" >/dev/null 2>&1
build >/dev/null 2>&1
export_dash --check >"$T/check0.out" 2>&1
check "export --check on records that agree with the page: 0 mismatches, nothing else" sh -c '
    grep -q "^check: 0 mismatches" "$1" && [ "$(wc -l <"$1")" -eq 1 ] || { cat "$1"; false; }' _ "$T/check0.out"
use "$T/dash"
"$PY" -I "$S/logins.py" sync --env "$ENVF" >/dev/null 2>&1
check "logins sync: an excluded employer's own site is marked excluded, also from expired" dq "$H/apply/logins.json" \
    'next(r for r in R["logins"] if "Eta Labs" in r["id"])["status"] == "excluded" and next(r for r in R["logins"] if r["id"] == "Greenhouse")["status"] == "signed-in"'
# The older tracker shape, unsplit and split (built further up): the same rows from both.
for h in build-flat build-split; do
    use "$T/$h"
    track todo J1 add click "sign in to the site" since="$D0" >/dev/null 2>&1
    build >/dev/null 2>&1
    export_dash "$T/dash-$h" >/dev/null 2>&1
done
check "export on the older tracker shape: the to-do is a row" dq "$T/dash-build-flat/actions.json" 'K["J1:1"]["kind"] == "click" and K["J1:1"]["since"] != ""'
check "export: the same rows from a split tracker" sh -c 'for f in applications steps actions logins excluded sessions; do cmp -s "$1/$f.json" "$2/$f.json" || exit 1; done' \
    _ "$T/dash-build-flat" "$T/dash-build-split"
use "$T/dash"
questions add fact "What is your notice period?" key=notice_two job=D7 >/dev/null 2>&1
questions build "$T/dash-q" >/dev/null 2>&1
check "questions build: the status has the time of this check and the open count" sh -c '
    "$1" -I "$2/q.py" "$3" checked ne "" && "$1" -I "$2/q.py" "$3" open eq 1 && "$1" -I "$2/q.py" "$3" at eq ""' \
    _ "$PY" "$T" "$T/dash-q/status/run.json"
# --- sessions: the record from the app's list, the order to answer them, and their rows on the dashboard --------------
use "$T/dash"
sessions() { "$PY" -I "$S/sessions.py" "$@" --env "$ENVF"; }
SF="$H/apply/sessions.json"
check "export without a sessions record: an empty sessions file" dq "$OUT/sessions.json" 'R == []'
# The app's session list as its tool returns it; the second one archives a session, leaves one out and renames one.
cat >"$T/mklist.py" <<'PYEOF'
import json
import sys

home, out, second = sys.argv[1], sys.argv[2], sys.argv[3] in ("2", "3")
row = lambda i, name, title, cwd=home, **more: dict(  # noqa: E731
    {"sessionId": i, "name": name, "title": title, "cwd": cwd, "isArchived": False, "isRunning": False,
     "lastActivityAt": "2026-11-13T08:40:30.321Z", "link": "claude://example/" + i}, **more)
rows = [
    row("local_a1", "apply-delta", "You · Delta open questions" + (" (2 left)" if second else "")),
    row("local_b2", "study-acme", "You · Acme test study"),
    row("local_c3", "answers-zeta", "You · Zeta answers"),
    row("local_d4", "essays-eps", "You · Epsilon essays"),
    row("local_f6", "prep-old", "Done · Old prep", isArchived=second),
    row("local_g7", "job-coordinator", "Job search coordinator"),
    row("local_h8", "elsewhere", "You · Another project", cwd=home + "-other"),
]
if not second:
    rows.append(row("local_e5", "search-today", "Search sweep", isRunning=True))
if sys.argv[3] == "3":  # the second list again, with a session whose title names an employer that said no
    rows.append(row("local_i9", "beta-follow-up", "You · Beta Ltd follow-up"))
with open(out, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False)
PYEOF
"$PY" -I "$T/mklist.py" "$H" "$T/list1.json" 1
sessions sync "$T/list1.json" >"$T/sync1.out" 2>&1
check "sessions sync: the main folder's sessions come in; the main session and another folder's do not" sh -c '
    grep -q "^6 sessions: 6 added" "$1" &&
    "$2" -I "$3/dq.py" "$4" "sorted(s[\"id\"] for s in R[\"sessions\"]) == [\"local_a1\", \"local_b2\", \"local_c3\", \"local_d4\", \"local_e5\", \"local_f6\"]"' \
    _ "$T/sync1.out" "$PY" "$T" "$SF"
check "sessions sync: the state is the title's prefix; a title without one is ready" dq "$SF" \
    '{s["name"]: s["state"] for s in R["sessions"]} == {"apply-delta": "you", "study-acme": "you", "answers-zeta": "you", "essays-eps": "you", "search-today": "ready", "prep-old": "done"}'
sessions set apply-delta jobs=D5 waits="your yes to send the form" >/dev/null 2>&1
sessions set study-acme jobs=D1,D2 >/dev/null 2>&1
sessions set answers-zeta jobs=D7 steps=1 >/dev/null 2>&1
sessions set essays-eps jobs=D6 >/dev/null 2>&1
check "sessions set: waits and jobs, the job in hand first" dq "$SF" \
    'next(s for s in R["sessions"] if s["name"] == "study-acme")["jobs"] == ["D1", "D2"] and next(s for s in R["sessions"] if s["name"] == "apply-delta")["waits"] == "your yes to send the form"'
check "sessions set: a job the tracker does not know is refused" sh -c '! "$1" -I "$2/sessions.py" set essays-eps jobs=NOPE --env "$3" >/dev/null 2>&1' \
    _ "$PY" "$S" "$ENVF"
check "sessions set: a session the record does not know is refused" sh -c '! "$1" -I "$2/sessions.py" set nobody state=done --env "$3" >/dev/null 2>&1' \
    _ "$PY" "$S" "$ENVF"
sessions show >"$T/show1.out" 2>&1
check "sessions show: urgent, then the fixed date, then the fewest steps left, then the rest" sh -c '
    grep -q "^ 1 you   apply-delta .*urgent" "$1" && grep -q "^ 2 you   study-acme .*by $2" "$1" &&
    grep -q "^ 3 you   answers-zeta .*1 step left" "$1" && grep -q "^ 4 you   essays-eps .*waiting since" "$1"' _ "$T/show1.out" "$(day 5)"
sessions set essays-eps tab=yes >/dev/null 2>&1
sessions show >"$T/show1b.out" 2>&1
check "sessions show: a form held open in a tab comes before the fewest steps left" sh -c '
    grep -q "^ 3 you   essays-eps .*form open in a tab" "$1" && grep -q "^ 4 you   answers-zeta .*1 step left" "$1"' _ "$T/show1b.out"
sessions set essays-eps state=done >"$T/held-done.out" 2>&1
check "sessions set 0.46.1: state=done is refused while tab=yes, and nothing is written" sh -c '
    grep -q "holds a filled form (tab=yes)" "$1" && "$2" -I "$3/dq.py" "$4" \
    "[s[\"state\"] for s in R[\"sessions\"] if s.get(\"name\") == \"essays-eps\"] == [\"you\"]"' _ "$T/held-done.out" "$PY" "$T" "$SF"
sessions set essays-eps tab=no >/dev/null 2>&1
check "sessions set: quick is refused and names steps= and tab=" sh -c '"$1" -I "$2/sessions.py" set essays-eps quick=yes --env "$3" 2>&1 | grep -q "steps=1"' \
    _ "$PY" "$S" "$ENVF"
cat >"$T/oldquick.py" <<'PYEOF'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    d = json.load(f)
for s in d["sessions"]:
    if s["name"] == "answers-zeta":
        s.pop("steps", None)
        s["quick"] = True
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(d, f)
PYEOF
"$PY" -I "$T/oldquick.py" "$SF"
sessions show >"$T/show1c.out" 2>&1
check "sessions show: a quick flag of an older record reads as one step left" grep -q "^ 3 you   answers-zeta .*1 step left" "$T/show1c.out"
sessions set answers-zeta steps=1 >/dev/null 2>&1
sessions order essays-eps >/dev/null 2>&1
sessions show >"$T/show2.out" 2>&1
check "sessions order: the named one first, the rule for the rest" sh -c '
    grep -q "^ 1 you   essays-eps .*set by Claude" "$1" && grep -q "^ 2 you   apply-delta" "$1"' _ "$T/show2.out"
sessions order auto >/dev/null 2>&1
check "sessions order auto: the rule alone again" dq "$SF" 'R["order"] == []'
sessions set study-acme state=done >/dev/null 2>&1
sessions show >"$T/show3.out" 2>&1
check "sessions show: a title whose prefix differs from the state is named for a rename; so is one without a prefix" sh -c '
    grep -q "^rename local_b2 to: Done .* Acme test study" "$1" && grep -q "^rename local_e5 to: Ready .* Search sweep" "$1" &&
    ! grep -q "^rename local_a1" "$1"' _ "$T/show3.out"
sessions set study-acme state=you >/dev/null 2>&1
"$PY" -I "$T/mklist.py" "$H" "$T/list2.json" 2
# prep-old still held a form when the app archived it (written by hand: set refuses tab=yes on a done session).
"$PY" -I -c 'import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
[s.update(tab=True) for s in d["sessions"] if s.get("name") == "prep-old"]
json.dump(d, open(sys.argv[1], "w", encoding="utf-8"))' "$SF"
sessions sync "$T/list2.json" >"$T/sync2.out" 2>&1
check "sessions sync again: an archived one is dropped, a missing one stays and is named" sh -c '
    grep -q "1 archived and dropped, 1 not in the list" "$1" && grep -q "^dropped: prep-old" "$1" &&
    grep -q "^not in the list.*: search-today" "$1"' _ "$T/sync2.out"
check "sessions sync 0.46.1: one archived while holding a form is named on its own line" \
    grep -q "^archived while holding a filled form: prep-old (jobs .*); its tab is gone" "$T/sync2.out"
check "sessions sync again: a known one takes its new title and keeps its state, jobs and waits" dq "$SF" \
    'len(R["sessions"]) == 5 and [(s["title"].endswith("(2 left)"), s["state"], s["jobs"]) for s in R["sessions"] if s["id"] == "local_a1"] == [(True, "you", ["D5"])]'
# On the dashboard: D6's to-do names its session; D5 gets an urgent one that names its session; D10 waits on the
# person with no to-do, in a session; D9 has an old to-do outside every session.
track add D10 "Iota BV" "Planner" "https://example.com/d10" >/dev/null 2>&1
track set D10 needs-person "waits on you" >/dev/null 2>&1
sessions set essays-eps jobs=D6,D10 >/dev/null 2>&1
track todo D6 add todo "approve the essays" session=local_d4 >/dev/null 2>&1
track todo D5 add urgent "type the emailed code" session=local_a1 where=pc >/dev/null 2>&1
track todo D9 add todo "an old row outside the sessions" since="$(day -9)" >/dev/null 2>&1
build >/dev/null 2>&1
export_dash "$OUT" >/dev/null 2>&1
check "export: one numbered row per waiting session, in the order, right after the urgent rows" dq "$OUT/actions.json" \
    '[r["key"] for r in R if r["kind"] == "session"] == ["s:local_a1", "s:local_b2", "s:local_c3", "s:local_d4"] and [r["rank"] for r in R if r["kind"] == "session"] == [1, 2, 3, 4] and all(r["kind"] == "urgent" for r in R[:R.index(K["s:local_a1"])])'
check "export: the session row has its title without the prefix, what it waits on, its jobs and its date" dq "$OUT/actions.json" \
    'K["s:local_a1"]["text"].startswith("Delta open questions (2 left)") and "your yes to send the form" in K["s:local_a1"]["text"] and K["s:local_b2"]["apps"] == ["D1", "D2"] and "by " in K["s:local_b2"]["text"]'
check "export: a to-do that names its session is on the session's row, not a row of its own" dq "$OUT/actions.json" \
    '"D6:1" not in K and "approve the essays" in K["s:local_d4"]["text"] and K["s:local_d4"]["apps"] == ["D6", "D10"]'
check "export: an urgent to-do that names its session stays a row of its own" dq "$OUT/actions.json" \
    'any(r["kind"] == "urgent" and r["text"] == "type the emailed code" for r in R)'
check "export: a job in a session has no row from its note and is not Claude's next" dq "$OUT/actions.json" \
    '"D10:todo" not in K and not any(r["kind"] == "queued" for r in R)'
check "export: a session that works alone is one in-progress row" dq "$OUT/actions.json" 'K["s:local_e5"]["kind"] == "working"'
check "export: the rows of a session's jobs come before an older row outside the sessions" dq "$OUT/actions.json" \
    'pos("the older to-do") < pos("the newer to-do") < pos("an old row outside the sessions")'
check "export: the sessions file has every session with its rank, state, jobs and why" dq "$OUT/sessions.json" \
    'len(R) == 5 and K["local_a1"]["rank"] == 1 and K["local_a1"]["apps"] == ["D5"] and K["local_a1"]["why"] == "urgent" and K["local_e5"]["rank"] == 0 and K["local_e5"]["state"] == "ready" and K["local_b2"]["why"].startswith("by ") and not K["local_a1"]["title"].startswith("You")'
check "export: the sessions are counted" dq "$OUT/index.json" \
    'not any(k.startswith("sessions:") for k in K) and K["actions:session"]["n"] == 4 and K["actions:working"]["n"] == 1'

# The cross-check on sessions and steps: a date that passed, jobs that all ended, a title that names an employer
# whose job ended, a title that differs from the state, a to-do naming an unknown session, an old sync, and a
# PIPELINE step the folders do not have yet.
"$PY" -I "$T/mklist.py" "$H" "$T/list3.json" 3
sessions sync "$T/list3.json" >/dev/null 2>&1
sessions set study-acme due="$(day -2)" >/dev/null 2>&1
sessions set answers-zeta jobs=D3 >/dev/null 2>&1
sessions set essays-eps state=done >/dev/null 2>&1
track todo D5 add todo "ask in the session" session=local_zz >/dev/null 2>&1
"$PY" -I -c '
import datetime, json, sys
home = sys.argv[1]
def patch(name, change):
    path = home + "/apply/" + name
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    change(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
patch("pipeline.json", lambda p: p["D1"]["steps"].append({"date": "2030-01-01", "name": "Final talk", "with": "the team"}))
patch("sessions.json", lambda s: s.update(synced=(datetime.datetime.now() - datetime.timedelta(days=3)).replace(microsecond=0).isoformat()))' "$H"
rm -f "$H/job-applications/index.json"  # 0.69.0: a folder that lags PIPELINE is a line on the old road only
export_dash --check --all >"$T/check2.out" 2>&1
check "check: a session whose date is past" has "session study-acme: its date $(day -2) is past -> sessions.py set study-acme state=done" check2.out
check "check: a session whose jobs are all sent or ended" has "session answers-zeta: its jobs are all sent or ended" check2.out
check "check: a session whose title names an employer whose job ended" has "session beta-follow-up: the title names Beta Ltd, whose job D3 is rejected" check2.out
check "check: a session whose title differs from its state" has "session essays-eps: its title says you, its state is done -> rename it" check2.out
check "check: a to-do that names a session the record does not hold, and one whose session is done" sh -c '
    grep -q "^check: to-do of D5 names session local_zz, not in the record" "$1" &&
    grep -q "^check: to-do of D6 names session local_d4, which is done" "$1"' _ "$T/check2.out"
check "check: a to-do older than its job's sending" has "to-do set before D9 was sent: \"an old row outside the sessions\"" check2.out
check "check: a sessions record not synced for days" \
    has "the sessions record was synced 3 days ago -> sessions.py sync - --partial (one line a session: " check2.out
check "check: PIPELINE has a step the folder does not" has "D1: 4 steps in PIPELINE, 3 in its folder -> build_app_folders.py" check2.out
# What to upload: every file at first; after --uploaded, only what changed.
export_dash "$T/up" >"$T/up1.out" 2>&1
check "export: with nothing recorded as on the page, every file is to upload" grep -q "^upload: index.json applications.json steps.json actions.json logins.json excluded.json sessions.json" "$T/up1.out"
check "export --uploaded: without the uploaded files it is refused and records nothing" sh -c '
    ! "$1" -I "$2/export_dashboard.py" --uploaded "$3" --env "$4" >"$5" 2>&1 && grep -q "name the files you uploaded" "$5" &&
    [ ! -f "$6/apply/dashboard-uploads.json" ]' _ "$PY" "$S" "$T/up" "$ENVF" "$T/up-bare.out" "$H"
export_dash --uploaded "$T/up" index.json actions.json >"$T/up-two.out" 2>&1
export_dash "$T/up" >"$T/up1b.out" 2>&1
check "export --uploaded <files>: only the files named are on the page; the others are still to upload" sh -c '
    grep -q "^recorded as on the page: index.json actions.json$" "$1" && grep -q "^never recorded as uploaded: applications.json .* sessions.json" "$1" &&
    grep "^upload:" "$2" | grep -q "sessions.json" && grep "^upload:" "$2" | grep -q "logins.json" &&
    ! grep "^upload:" "$2" | grep -q "actions.json"' _ "$T/up-two.out" "$T/up1b.out"
check "export --uploaded: a name that is no export file is refused" sh -c '
    ! "$1" -I "$2/export_dashboard.py" --uploaded "$3" notes.json --env "$4" >"$5" 2>&1 && grep -q "not a file of the export: notes.json" "$5"' \
    _ "$PY" "$S" "$T/up" "$ENVF" "$T/up-bad.out"
export_dash --uploaded "$T/up" all >"$T/up-rec.out" 2>&1
check "export --uploaded all: records the seven files beside the tracker" sh -c 'grep -q "^recorded as on the page: index.json .* sessions.json" "$1" && [ -f "$2/apply/dashboard-uploads.json" ]' \
    _ "$T/up-rec.out" "$H"
track todo D5 add todo "one more thing" >/dev/null 2>&1
export_dash "$T/up" >"$T/up2.out" 2>&1
check "export after --uploaded: only the changed files are to upload" sh -c '
    grep "^upload:" "$1" | grep -q "actions.json" && ! grep "^upload:" "$1" | grep -q "logins.json" &&
    grep "^unchanged:" "$1" | grep -q "logins.json" && grep "^unchanged:" "$1" | grep -q "excluded.json"' _ "$T/up2.out"

# The pages: each one's script must parse (node --check); without node the check is skipped, and says so.
if command -v node >/dev/null 2>&1; then
    for page in dashboard questions cheat-sheet; do
        "$PY" -I -c 'import re, sys; open(sys.argv[2], "w", encoding="utf-8").write(re.search(r"<script>(.*)</script>", open(sys.argv[1], encoding="utf-8").read(), re.S).group(1))' \
            "$S/../templates/$page/index.html" "$T/page-$page.js"
        check "templates/$page/index.html: the page's script parses" node --check "$T/page-$page.js"
    done
else
    echo "SKIP the pages' scripts: node not found"
fi

# --- the cheat-sheet page -----------------------------------------------------------------------------------------------
cheat() { "$PY" -I "$S/cheat_sheet.py" "$@" --env "$ENVF"; }
check "cheat_sheet: without a keywords.md it says who writes it" sh -c '
    ! "$1" -I "$2/cheat_sheet.py" D1 --env "$3" >"$4" 2>&1 && grep -q "no keywords.md for step 2 of D1" "$4"' _ "$PY" "$S" "$ENVF" "$T/cs0.out"
CSDIR=$(ls -d "$H"/job-applications/approved/*"Acme Corp - Engineer"/02\ * | head -n 1)
cat >"$CSDIR/keywords.md" <<'EOF'
# Numbers
- 12 engineers, **3 teams**
- <uptime> 99.9

## Stack
Java 21, Kafka
EOF
cheat D1 >"$T/cs1.out" 2>&1
check "cheat_sheet: the next open step, three columns by default, blocks and lines counted" sh -c '
    grep -q "cheat-sheet-wide.html$" "$1" && grep -q "^step 2: Online test.* | spot top, 3 columns | 2 blocks, 3 lines" "$1"' _ "$T/cs1.out"
check "cheat_sheet: the page holds the blocks, bold, escaped text, the columns and the email-free top line" sh -c '
    grep -q "column-count: 3" "$1" && grep -q "<h2>Numbers</h2>" "$1" && grep -q "<b>3 teams</b>" "$1" &&
    grep -q "&lt;uptime&gt; 99.9" "$1" && grep -q "<p>Java 21, Kafka</p>" "$1" && grep -q "<b>Online test</b>" "$1" &&
    ! grep -q "__[A-Z]*__" "$1" && ! grep -q "mail.example.com" "$1"' _ "$CSDIR/cheat-sheet-wide.html"
cheat D1 spot=corner >"$T/cs2.out" 2>&1
check "cheat_sheet spot=: two columns in a corner, and the spot is kept in job-search.env" sh -c '
    grep -q "column-count: 2" "$1" && grep -q "^CHEAT_SHEET_SPOT=corner$" "$2"' _ "$CSDIR/cheat-sheet-wide.html" "$ENVF"
cheat D1 >"$T/cs3.out" 2>&1
check "cheat_sheet: the kept spot is used the next time" grep -q "spot corner, 2 columns" "$T/cs3.out"
printf '# __BLOCKS__ and __TOP__\n- a line with __COLUMNS__\n' >"$CSDIR/keywords.md"
cheat D1 >/dev/null 2>&1
check "cheat_sheet: a line that holds a placeholder's text is shown as it is" sh -c '
    grep -q "<h2>__BLOCKS__ and __TOP__</h2>" "$1" && grep -q "<p>a line with __COLUMNS__</p>" "$1" &&
    [ "$(grep -c "class=\"block\"" "$1")" -eq 1 ]' _ "$CSDIR/cheat-sheet-wide.html"
check "cheat_sheet: a spot's place on a monitor, and the page goes on a monitor other than the call's" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import cheat_sheet as c
a, b = (-1920, 0, 1920, 1080, False), (0, 0, 3440, 1400, True)
assert c.place(b, "top") == (0, 0, 3440, 700) and c.place(a, "corner") == (-960, 0, 960, 540)
assert c.page_monitor([a, b], 1) == b and c.page_monitor([a, b], 2) == a and c.page_monitor([b], 1) == b
assert c.page_monitor([a, b], 0) == a and c.page_monitor([], 1) is None' "$S"
check "cheat_sheet call=: a monitor number only, kept in job-search.env" sh -c '
    ! "$1" -I "$2/cheat_sheet.py" D1 call=left --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$2/cheat_sheet.py" D1 call=2 --env "$3" >/dev/null 2>&1 && grep -q "^CALL_MONITOR=2$" "$3"' _ "$PY" "$S" "$ENVF"
check "cheat_sheet: an unknown spot is refused" sh -c '! "$1" -I "$2/cheat_sheet.py" D1 spot=middle --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF"
sed '/^CHEAT_SHEET_SPOT=/d; /^CALL_MONITOR=/d' "$ENVF" >"$T/env.tmp" && cp "$T/env.tmp" "$ENVF"
rm -f "$CSDIR/keywords.md" "$CSDIR/cheat-sheet-wide.html"

# --- 0.34.0: the funnel, collect_postings, variants, token_report -------------------------------------------------------
mkhome "$T/s34" old
use "$T/s34"
# Only an excluded employer stops: a "discuss" employer's and an unscreened employer's prepared jobs are attached.
cat >"$T/s34-journal.jsonl" <<'EOF'
{"type": "started", "agentId": "b1", "label": "prep-jobs:Gamma Inc"}
{"type": "result", "agentId": "b1", "result": {"jobs": [{"id": "J3", "action": "apply", "platform": "Workable", "title": "Designer", "apply_url": "https://example.com/j3", "needs": [], "reason": "fits"}]}}
{"type": "started", "agentId": "b2", "label": "prep-fit:Epsilon Co"}
{"type": "result", "agentId": "b2", "result": {"jobs": [{"id": "E1", "action": "skip", "title": "Tester", "apply_url": "https://example.com/e1", "reason": "the role is junior"}]}}
EOF
track sync "$T/s34-journal.jsonl" >"$T/s34-sync.out" 2>&1
check "sync: a discuss employer's prepared job is attached; its verdict stays discuss" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Gamma Inc.verdict" eq discuss &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Gamma Inc.jobs.0.prep.action" eq apply' _ "$PY" "$T" "$H"
check "sync: an employer the run did not screen gets its fit result (prep-fit:) when no file was written" \
    q "$H/apply/targets.json" "companies.name=Epsilon Co.jobs.0.prep.action" eq skip
# A "discuss" employer is asked about only once it answers with a hiring step.
echo "EMPLOYER_RULES=apply/employer-rules.json" >>"$ENVF"
cat >"$H/apply/employer-rules.json" <<'EOF'
{"categories": {"defence": {"action": "discuss", "indirect": "discuss"}}, "changes": []}
EOF
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {"Gamma Inc": {"checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Gamma sells to an army",
                                                  "source_url": "https://example.com/g1", "checked": "2026-11-01"}}}}}
EOF
cat >"$T/s34-journal2.jsonl" <<'EOF'
{"type": "started", "agentId": "c1", "label": "excl-screen:Epsilon Co"}
{"type": "result", "agentId": "c1", "result": {"verdict": "allow", "hits": [], "ties": [], "checks": [{"category": "defence", "status": "flagged", "level": "direct", "fact": "Epsilon sells to an army", "source_url": "https://example.com/e9"}], "notes": "made up"}}
{"type": "started", "agentId": "c2", "label": "prep-jobs:Epsilon Co"}
{"type": "result", "agentId": "c2", "result": {"jobs": [{"id": "E1", "action": "apply", "title": "Tester", "apply_url": "https://example.com/e1", "needs": [], "reason": "fits"}]}}
EOF
track sync "$T/s34-journal2.jsonl" >/dev/null 2>&1
check "sync: a screened employer the rules set to discuss keeps its prepared job and verdict discuss" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Epsilon Co.verdict" eq discuss &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" "companies.name=Epsilon Co.jobs.0.prep.action" eq apply' _ "$PY" "$T" "$H"
questions build "$T/s34-q1" >/dev/null 2>&1
check "questions build: no question about a discuss employer that has not answered" sh -c '[ ! -f "$1/questions/ask-gamma-inc.json" ]' _ "$T/s34-q1"
track set J3 submitted "sent in the test" >/dev/null 2>&1
echo '{"J3": {"stage": "approved", "steps": []}}' >"$H/apply/pipeline.json"
questions build "$T/s34-q2" >/dev/null 2>&1
check "questions build: the employer answered with a hiring step: Allow, or exclude? is asked" \
    sh -c 'ls "$1/questions" | grep -q "^ask-gamma"' _ "$T/s34-q2"

# collect_postings.py: the searches a script can read, filtered, minus the tracker, added with found_by.
mkhome "$T/cp" flat
use "$T/cp"
check "searches add: a board source without board= is refused" sh -c '
    ! "$1" -I "$2/searches.py" add "Acme jobs" engineer source=greenhouse --env "$3" >/dev/null 2>&1 &&
    ! "$1" -I "$2/searches.py" add "Acme jobs" engineer source=monster board=x --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF"
searches add "Acme jobs" "engineer" source=greenhouse board=acme place="Rome" >/dev/null 2>&1
searches add LinkedIn "developer" source=linkedin place="Rome" >/dev/null 2>&1
searches add "Beta careers" "analyst" alert=no >/dev/null 2>&1
mkdir -p "$T/cp-src"
cat >"$T/cp-src/greenhouse-acme.json" <<'EOF'
{"jobs": [
 {"title": "Senior Engineer", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/1", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Sales Lead", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/2", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Engineer", "location": {"name": "Berlin"}, "absolute_url": "https://boards.example.com/acme/jobs/3", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Platform Engineer", "location": {"name": "Remote"}, "absolute_url": "https://boards.example.com/acme/jobs/4", "first_published": "2026-11-12T08:00:00Z"}
]}
EOF
cat >"$T/cp-src/linkedin-search.json" <<'EOF'
{"postings": [
 {"title": "Java Developer", "company": "Beta Ltd", "place": "Rome, Lazio", "date": "2026-11-12",
  "url": "https://www.linkedin.com/jobs/view/1234567890/?trk=x", "text": ""},
 {"title": "Backend Developer", "company": "Zeta Works", "place": "Rome, Lazio", "date": "2026-11-12",
  "url": "https://www.linkedin.com/search/results/?currentJobId=2222222222&trk=y", "text": ""}
]}
EOF
# A US-remote posting is left out; a bare "Remote" one passes; REMOTE_REGIONS lets "Remote, EU" through.
cat >"$T/cp-src/greenhouse-acme.json" <<'EOF'
{"jobs": [
 {"title": "Senior Engineer", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/1", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Sales Lead", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/2", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Engineer", "location": {"name": "Berlin"}, "absolute_url": "https://boards.example.com/acme/jobs/3", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Platform Engineer", "location": {"name": "Remote"}, "absolute_url": "https://boards.example.com/acme/jobs/4", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Data Engineer", "location": {"name": "Remote, US"}, "absolute_url": "https://boards.example.com/acme/jobs/5", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Cloud Engineer", "location": {"name": "Remote, EU"}, "absolute_url": "https://boards.example.com/acme/jobs/6", "first_published": "2026-11-12T08:00:00Z"},
 {"title": "Old Engineer", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/7", "first_published": "2026-10-20T08:00:00Z"}
]}
EOF
echo "REMOTE_REGIONS=EU, Europe" >>"$ENVF"
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/cp-src" --out "$T/cp-search.json" --add --env "$ENVF" >"$T/cp.out" 2>&1
check "collect_postings: the title and place filters, remote kept, the tracker's link dropped; a board's first read whole" sh -c '
    grep -q "^Acme | Senior Engineer | Rome, Italy | 2026-11-12 | https://boards.example.com/acme/jobs/1 | script:greenhouse:acme$" "$1" &&
    grep -q "| Platform Engineer | Remote |" "$1" && grep -q "| Cloud Engineer | Remote, EU |" "$1" &&
    grep -q "^Acme | Old Engineer | Rome, Italy | 2026-10-20 | " "$1" &&
    ! grep -q "Sales Lead\|jobs/3\|Remote, US\|1234567890" "$1" &&
    grep -q "^Zeta Works | Backend Developer | Rome, Lazio | 2026-11-12 | https://www.linkedin.com/jobs/view/2222222222/ | script:linkedin:search$" "$1" &&
    grep -q "^5 new postings from 2 searches read by script, added to the tracker; window from 2026-11-01 00:00$" "$1"' _ "$T/cp.out"
check "collect_postings --add: each new posting is in the tracker with found_by" sh -c '
    "$1" -I "$2/dq.py" "$3/apply/targets.json" "len([j for j in R[\"jobs\"] if j.get(\"found_by\", \"\").startswith(\"script:\")]) == 5"' _ "$PY" "$T" "$H"
# 0.47.0: the fixture's found row F2 (no finder, never prepared) joins too: the backlog takes any finder's.
check "collect_postings --out: a search file the workflow reads" sh -c '
    "$1" -I "$2/dq.py" "$3" "sorted(c[\"name\"] for c in R[\"companies\"]) == [\"Acme\", \"Beta Ltd\", \"Zeta Works\"] and all(j[\"id\"].startswith(\"P\") or j[\"id\"] == \"F2\" for c in R[\"companies\"] for j in c[\"jobs\"])"' \
    _ "$PY" "$T" "$T/cp-search.json"
searches due >"$T/cp-due.out" 2>&1
check "collect_postings: the script searches are marked read; the agent search is still due" sh -c '
    grep -q "Beta careers" "$1" && ! grep -q "Acme jobs\|LinkedIn" "$1"' _ "$T/cp-due.out"

# 0.34.1: the window from the last run, the cap, LinkedIn's refusal, a board that is gone, sites --add, terms.
cat >"$T/mklog.py" <<'PYEOF'
import json
import sys

with open(sys.argv[1], "a", encoding="utf-8") as f:
    f.write(json.dumps({"time": "2026-11-12T19:00:00", "step": "run", "result": "started"}) + "\n")
    f.write(json.dumps({"time": "2026-11-12T19:40:00", "step": "run", "result": "ok"}) + "\n")
PYEOF
"$PY" -I "$T/mklog.py" "$H/apply/usage-log.jsonl"
searches add "Gone board" "engineer" source=ashby board=gone >/dev/null 2>&1
echo 404 >"$T/cp-src/ashby-gone.status"
echo 429 >"$T/cp-src/linkedin-search.status"
searches add LinkedIn "developer" source=linkedin place="Milan" >/dev/null 2>&1
searches add LinkedIn "developer" source=linkedin place="Turin" >/dev/null 2>&1
echo "MAX_NEW_PER_RUN=1" >>"$ENVF"
"$PY" -I "$S/collect_postings.py" --list --from "$T/cp-src" --out "$T/cp2.json" --env "$ENVF" >"$T/cp2.out" 2>&1
check "collect_postings: the window starts at the last finished run's start" grep -q "window from 2026-11-12 19:00$" "$T/cp2.out"
check "collect_postings 0.50.3: 2 refusals in a row hold the source; due names it and leaves its rows out" sh -c '
    grep -q "^HELD linkedin: 2 refusals in a row (HTTP 429), " "$1" &&
    "$2" -I "$3/searches.py" due --env "$4" >"$5" && grep -q "^held: linkedin since .*: 2 refusals in a row" "$5" &&
    ! grep -q "LinkedIn | developer" "$5" &&
    "$2" -I "$3/searches.py" due --json --env "$4" | grep -qv "\"source\": \"linkedin\""' \
    _ "$T/cp2.out" "$PY" "$S" "$ENVF" "$T/cp2-due.out"
searches release linkedin >"$T/cp2-release.out" 2>&1
check "searches release 0.50.3: a held source's rows are due again" sh -c '
    grep -q "^released: linkedin: its searches are due again$" "$1" &&
    "$2" -I "$3/searches.py" due --env "$4" | grep -q "LinkedIn | developer" &&
    "$2" -I "$3/searches.py" release linkedin --env "$4" | grep -q "^linkedin was not held$"' \
    _ "$T/cp2-release.out" "$PY" "$S" "$ENVF"
rm -f "$T/cp-src/linkedin-search.status"
check "collect_postings --out: at most MAX_NEW_PER_RUN jobs; the tracker's unprepared finds wait" sh -c '
    grep -q "^1 postings for this run.s funnel (MAX_NEW_PER_RUN=1); 5 wait for the next run$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "sum(len(c[\"jobs\"]) for c in R[\"companies\"]) == 1"' _ "$T/cp2.out" "$PY" "$T" "$T/cp2.json"
"$PY" -I "$S/collect_postings.py" --list --from "$T/cp-src" --env "$ENVF" >/dev/null 2>&1
searches list >"$T/cp-list.out" 2>&1
check "searches fail: a board that answers 404 twice is gone, not due, and listed so" sh -c '
    grep -q "Gone board .* gone since" "$1" && ! "$2" -I "$3/searches.py" due --env "$4" | grep -q "Gone board"' \
    _ "$T/cp-list.out" "$PY" "$S" "$ENVF"
searches add "Examplia (ashby)" "engineer" source=ashby board=examplia >/dev/null 2>&1
echo '{"jobs": [{"title": "Backend Engineer", "location": "Remote", "jobUrl": "https://jobs.example.com/examplia/9", "publishedAt": "2026-11-16T08:00:00Z"}]}' >"$T/cp-src/ashby-examplia.json"
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/cp-src" --env "$ENVF" >"$T/cp-ashby.out" 2>&1
check "collect_postings: a site named \"<employer> (ashby)\" gives the employer without the board" \
    grep -q "^Examplia | Backend Engineer | Remote | " "$T/cp-ashby.out"
check "searches add: a script search without terms is refused when ROLE_TERMS is not set" sh -c '
    ! "$1" -I "$2/searches.py" add "Acme jobs" "" source=lever board=acme --env "$3" >"$4" 2>&1 && grep -q "needs terms" "$4"' \
    _ "$PY" "$S" "$ENVF" "$T/terms.out"
mkhome "$T/sa" flat
use "$T/sa"
track add S1 "Grafana Labs" "Engineer" "https://boards.greenhouse.io/grafanalabs/jobs/123" >/dev/null 2>&1
track add S2 "Beta Ltd" "Analyst" "https://jobs.lever.co/beta/abc" >/dev/null 2>&1
track add S3 "Grafana Labs" "Designer" "https://boards.greenhouse.io/grafanalabs/jobs/456" >/dev/null 2>&1
echo "ROLE_TERMS=engineer, analyst" >>"$ENVF"
searches sites --add >"$T/sa.out" 2>&1
check "searches sites --add: one script row per board, named by the employer, with ROLE_TERMS" sh -c '
    grep -q "^2 script searches added$" "$1" && grep -q "Grafana Labs | greenhouse grafanalabs" "$1" &&
    "$2" -I "$3/dq.py" "$4/apply/searches.json" "[r[\"query\"] for r in R[\"searches\"]] == [\"engineer, analyst\"] * 2"' \
    _ "$T/sa.out" "$PY" "$T" "$H"
use "$T/cp"
check "employer check: an employer nobody checked says unknown, never checked, and goes on" sh -c '
    "$1" -I "$2/employer.py" check "Neverseen Widgets" --env "$3" >"$4" 2>&1 &&
    grep -q "unknown, never checked" "$4" && grep -q "\"never_checked\": true" "$4" && ! grep -q "\"verdict\": \"exclude\"" "$4"' \
    _ "$PY" "$S" "$ENVF" "$T/never.out"
mkdir -p "$H/CVs/versions"
echo '{"name": "Jane Doe", "title": "Backend Lead"}' >"$H/CVs/versions/1 Backend Lead.json"
echo '{"name": "Jane Doe", "title": "Data Lead"}' >"$H/CVs/versions/2 Data Lead.json"
echo "made up" >"$H/CVs/Jane-Doe-CV-Backend-Lead.pdf"
"$PY" -I "$S/career_view.py" cvs --env "$ENVF" >"$T/cvs.out" 2>"$T/cvs.err"
check "career_view cvs: only the versions whose PDF exists; a missing one is named" sh -c '
    "$1" -I "$2/dq.py" "$3" "[c[\"variant\"] for c in R] == [\"Backend Lead\"] and R[0][\"file\"].endswith(\"Jane-Doe-CV-Backend-Lead.pdf\")" &&
    grep -q "no PDF for 2 Data Lead.json" "$4"' _ "$PY" "$T" "$T/cvs.out" "$T/cvs.err"
# The free employer lookup: founded or headquartered in a state is direct; the settings exclude, or the notes decide.
mkhome "$T/lk" flat
use "$T/lk"
echo "EMPLOYER_RULES=apply/employer-rules.json" >>"$ENVF"
cat >"$H/apply/employer-rules.json" <<'EOF'
{"categories": {"israel": {"action": "exclude", "indirect": "warn"},
                "defence": {"action": "discuss", "indirect": "discuss", "notes": "Western arms producers are excluded"}},
 "changes": []}
EOF
mkdir -p "$T/lk-src"
echo '{"id": "Q1", "label": "Gamma.io", "description": "software company", "facts": {"country": ["United States"], "origin": ["Israel"], "industry": ["software"]}}' >"$T/lk-src/Gamma.json"
echo '{"id": "Q2", "label": "Arma AG", "description": "German arms maker", "facts": {"country": ["Germany"], "industry": ["arms industry"]}}' >"$T/lk-src/Arma-AG.json"
echo '{"id": "Q3", "label": "Plainsoft", "description": "software company", "facts": {"country": ["Italy"], "industry": ["software"]}}' >"$T/lk-src/Plainsoft.json"
echo '{"id": "Q4", "label": "Delta Defence Systems", "description": "arms maker", "facts": {"country": ["Israel"], "industry": ["arms industry"]}, "exact": false}' >"$T/lk-src/Delta.json"
"$PY" -I "$S/employer_lookup.py" Gamma "Arma AG" Plainsoft Unseenco Delta --from "$T/lk-src" --record --out "$T/lk.json" --env "$ENVF" >"$T/lk.out" 2>&1
check "employer_lookup: founded in Israel is a direct tie and the settings exclude it, before any token" sh -c '
    grep -q "^Gamma | exclude | israel: Wikidata (Gamma.io): founded in Israel" "$1"' _ "$T/lk.out"
check "employer_lookup: a finding the person's notes decide goes to the cheap check" \
    grep -q "^Arma AG | undecided | defence: .* the person.s notes for the category decide" "$T/lk.out"
check "employer_lookup: a name that only starts another item's name never excludes: the cheap check decides" \
    grep -q "^Delta | undecided | not certain it is the same employer: Wikidata Q4" "$T/lk.out"
check "employer_lookup: nothing that touches a rule goes on; no item is undecided" sh -c '
    grep -q "^Plainsoft | go on |" "$1" && grep -q "^Unseenco | undecided | no single Wikidata item" "$1"' _ "$T/lk.out"
"$PY" -I "$S/employer_lookup.py" Gamma Plainsoft --from "$T/lk-src" --env "$ENVF" >"$T/lk2.out" 2>&1
check "employer_lookup --record: the findings are in the records and every lookup in the cache: never twice" sh -c '
    grep -q "^Gamma | exclude | in the list" "$1" && grep -q "^Plainsoft | go on | looked up " "$1" &&
    "$2" -I "$3/dq.py" "$4/apply/employers/public-lookup.json" "sorted(R) == [\"Arma AG\", \"Delta\", \"Gamma\", \"Plainsoft\", \"Unseenco\"]"' \
    _ "$T/lk2.out" "$PY" "$T" "$H"
# The order: from the measured defaults the employer check goes first; a person whose fit check stops more goes fit-first.
check "variants order: with no history, the employer check first (it stops more per token)" sh -c '
    CLAUDE_CONFIG_DIR="$4/no-config" "$1" -I "$2/variants.py" order --env "$3" | grep -q "^employer-first"' _ "$PY" "$S" "$ENVF" "$T"
cat >"$T/funnel.json" <<'EOF'
[{"name": "A", "route": "no-fit", "fits": 0, "fit_ran": true, "quick_ran": false},
 {"name": "B", "route": "no-fit", "fits": 0, "fit_ran": true, "quick_ran": true},
 {"name": "C", "route": "verified", "fits": 1, "fit_ran": true, "quick_ran": true}]
EOF
for n in 1 2 3 4 5 6 7 8 9 10; do "$PY" -I "$S/variants.py" funnel "$T/funnel.json" --env "$ENVF" >/dev/null 2>&1; done
check "variants funnel and order: a fit check that stops most employers moves the order to fit-first" sh -c '
    grep -q "\"fit_stops\": 2" "$4/apply/usage-log.jsonl" &&
    CLAUDE_CONFIG_DIR="$5/no-config" "$1" -I "$2/variants.py" order --env "$3" | grep -q "^fit-first"' _ "$PY" "$S" "$ENVF" "$H" "$T"
"$PY" -I "$S/career_view.py" fit --out "$T/fit-view.json" --env "$ENVF" >/dev/null 2>&1
check "career_view fit: the fit check's smaller view" q keys "$T/fit-view.json" _about,languages,preferences,profile,skills,person

# choices.py: the cost choices, their defaults, a folder from before 0.35.0, and the fit grade.
mkhome "$T/ch" flat
use "$T/ch"
check "choices show: a folder without the keys gets the defaults; ASK_FIRST keeps drafts for approval, sends alone" sh -c '
    "$1" -I "$2/choices.py" show --env "$3" >"$4/ch.out" &&
    grep -q "^APPLY_FITS=normal  (default)" "$4/ch.out" && grep -q "^ASK_FIRST=free_text  (older folder: from APPLY_MODE)" "$4/ch.out"' _ "$PY" "$S" "$ENVF" "$T"
echo "APPLY_MODE=review" >>"$ENVF"
check "choices workflow: the older APPLY_MODE=review asks before sending" sh -c '
    "$1" -I "$2/choices.py" workflow --env "$3" | grep -q "\"askFirst\": \[\"send\", \"free_text\"\]"' _ "$PY" "$S" "$ENVF"
check "choices set: a wrong value is refused and nothing is written" sh -c '
    ! "$1" -I "$2/choices.py" set APPLY_FITS=low --env "$3" >/dev/null 2>&1 && ! grep -q "^APPLY_FITS" "$3"' _ "$PY" "$S" "$ENVF"
"$PY" -I "$S/choices.py" set APPLY_FITS=high MAX_NEW_PER_RUN=unlimited ASK_FIRST= --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/choices.py" set APPLY_FITS=normal --env "$ENVF" >/dev/null 2>&1
check "choices set: each key one line, replaced in place; an empty ASK_FIRST means all alone" sh -c '
    [ "$(grep -c "^APPLY_FITS=" "$3")" = 1 ] && grep -q "^APPLY_FITS=normal$" "$3" && grep -q "^MAX_NEW_PER_RUN=unlimited$" "$3" &&
    "$1" -I "$2/choices.py" workflow --env "$3" | grep -q "\"askFirst\": \[\]"' _ "$PY" "$S" "$ENVF"
check "choices suggest pro: list only, no letters, one run a week" sh -c '
    "$1" -I "$2/choices.py" suggest pro --env "$3" >"$4/sg.out" && grep -q "^APPLY=list$" "$4/sg.out" &&
    grep -q "^LETTERS=never$" "$4/sg.out" && grep -q "^PLAN=pro$" "$4/sg.out"' _ "$PY" "$S" "$ENVF" "$T"
cat >"$T/graded.json" <<'EOF'
{"jobs": [{"id": "G1", "action": "apply", "gaps": []},
          {"id": "G2", "action": "apply", "gaps": [{"kind": "pay_below", "what": "5% under"}]},
          {"id": "G3", "action": "apply", "gaps": [{"kind": "seniority", "what": "lead"}, {"kind": "missing_must_have", "what": "Go"}]},
          {"id": "G4", "action": "apply", "gaps": [{"kind": "hard", "what": "on site in Oslo"}]},
          {"id": "G5", "action": "skip", "reason": "closed", "gaps": []}]}
EOF
"$PY" -I "$S/choices.py" grade "$T/graded.json" --env "$ENVF" >"$T/gr.out" 2>&1
check "choices grade (no requirements): no gap high, one soft gap normal, two a long-shot (a skip at cap 0), a hard gap a skip" sh -c '
    grep -q "^G1 | apply | high | - |" "$1" && grep -q "^G2 | apply | normal | - |" "$1" &&
    grep -q "^G3 | skip | long-shot | - | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): lead; Go" "$1" &&
    grep -q "^G4 | skip | - | - | a hard gap: on site in Oslo" "$1" && grep -q "^G5 | skip | - | - |" "$1"' _ "$T/gr.out"
"$PY" -I "$S/choices.py" set APPLY_FITS=high --env "$ENVF" >/dev/null 2>&1
check "choices grade: with APPLY_FITS=high a normal fit is a skip" sh -c '
    "$1" -I "$2/choices.py" grade "$3" --env "$4" | grep -q "^G2 | skip | normal | - | not a high fit (APPLY_FITS=high): 5% under"' _ "$PY" "$S" "$T/graded.json" "$ENVF"
# statusline.py: the plan's share saved by the status line, read back for the run report.
echo '{"rate_limits": {"five_hour": {"used_percentage": 23.4}, "seven_day": {"used_percentage": 41}}}' |
    "$PY" -I "$S/statusline.py" --out "$H/apply/plan-usage.json" >"$T/sl.out" 2>&1
check "statusline: prints both windows and saves them; read gives the report's line" sh -c '
    grep -q "^5h 23% .* 7d 41%" "$1" &&
    "$2" -I "$3/statusline.py" read --env "$4" | grep -q "^Plan used: 5 hours 23%, 7 days 41%$"' _ "$T/sl.out" "$PY" "$S" "$ENVF"
check "statusline read: nothing without the file" sh -c '
    rm -f "$4/apply/plan-usage.json" && [ -z "$("$1" -I "$2/statusline.py" read --env "$3")" ]' _ "$PY" "$S" "$ENVF" "$H"

# track.py wait and logins sync: a wait is a status and a to-do with its link; one row per Workday tenant host.
mkhome "$T/wk" flat
use "$T/wk"
cat >"$H/apply/targets.json" <<'EOF'
{"companies": [
 {"name": "Zeta Works", "verdict": "allow", "jobs": [{"id": "W1", "title": "Architect", "company": "Zeta Works", "status": "found",
   "apply_url": "https://zw-hr.wd3.myworkdayjobs.com/en-US/careers/job/1"}]},
 {"name": "Acme", "verdict": "allow", "jobs": [{"id": "W2", "title": "Engineer", "company": "Acme", "status": "account-needed",
   "apply_url": "https://acme.wd5.myworkdayjobs.com/x/job/2"}]}]}
EOF
cat >"$H/apply/logins.json" <<'EOF'
{"logins": [
 {"id": "Workday · Zeta Works SpA", "name": "Workday · Zeta Works SpA", "kind": "site", "status": "signed-in",
  "link": "https://zw-hr.wd3.myworkdayjobs.com/en-US/careers", "note": "set by hand", "jobs": []},
 {"id": "beta.wd1.myworkdayjobs.com", "name": "beta.wd1.myworkdayjobs.com", "kind": "site", "status": "signed-in",
  "note": "set by hand", "jobs": []},
 {"id": "acme.wd5.myworkdayjobs.com", "name": "acme.wd5.myworkdayjobs.com", "kind": "site", "status": "needs-sign-in",
  "note": "an application waits on this site's sign-in or account", "jobs": ["W2"]}]}
EOF
check "track wait: only needs-person or account-needed, with what it waits on" sh -c '
    ! "$1" -I "$2/track.py" wait W1 found "x" --env "$3" >/dev/null 2>&1 && ! "$1" -I "$2/track.py" wait W1 needs-person --env "$3" >/dev/null 2>&1' \
    _ "$PY" "$S" "$ENVF"
"$PY" -I "$S/track.py" wait W1 account-needed "Workday sign-in" --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/track.py" wait W1 account-needed "Workday sign-in" --env "$ENVF" >/dev/null 2>&1
check "track wait: the status and one sign-in to-do with the job's own link, never twice" dq "$H/apply/targets.json" \
    '[(j["status"], [(t["kind"], t["text"], t.get("link"), t.get("login")) for t in j["todo"]]) for j in R["companies"][0]["jobs"]] == [("account-needed", [("click", "Workday sign-in", "https://zw-hr.wd3.myworkdayjobs.com/en-US/careers/job/1", "Workday · Zeta Works SpA")])]'
"$PY" -I "$S/track.py" wait W1 needs-person "Self-ratings on the form" --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/track.py" wait W1 account-needed "Self-ratings on the form" --env "$ENVF" >/dev/null 2>&1
check "track wait: the same wait again takes the new kind and sign-in; still one to-do of that text" dq "$H/apply/targets.json" \
    '[(t["kind"], t.get("login")) for t in R["companies"][0]["jobs"][0]["todo"] if t["text"] == "Self-ratings on the form"] == [("click", "Workday \u00b7 Zeta Works SpA")]'
"$PY" -I "$S/logins.py" sync --env "$ENVF" >/dev/null 2>&1
check "logins sync: a host-named row no job matches keeps its state" dq "$H/apply/logins.json" \
    '{r["id"]: r["status"] for r in R["logins"]}.get("beta.wd1.myworkdayjobs.com") == "signed-in"'
check "logins sync: a Workday job matches its tenant host's row, whatever the employer's spelling" dq "$H/apply/logins.json" \
    '{r["id"]: r["jobs"] for r in R["logins"]}["Workday · Zeta Works SpA"] == ["W1"]'
check "logins sync: a row named by its host takes the employer's name; only an unmatched one stays" dq "$H/apply/logins.json" \
    '{r["id"]: r["jobs"] for r in R["logins"]}.get("Workday · Acme") == ["W2"] and [r["id"] for r in R["logins"] if "myworkdayjobs" in r["id"]] == ["beta.wd1.myworkdayjobs.com"]'

# --- 0.35.1: the first real run's faults ---------------------------------------------------------------------------
mkhome "$T/r1" old
use "$T/r1"
cat >"$H/apply/targets.json" <<'EOF'
{"companies": [
 {"name": "Acme (Parent)", "verdict": "allow", "jobs": [
  {"id": "A0", "title": "Senior Software Engineer (m/f/d)", "status": "submitted", "applied": "2026-11-02"}]},
 {"name": "Acme", "verdict": "allow", "jobs": [
  {"id": "A1", "title": "Platform Engineer", "status": "found", "date": "2026-11-14"},
  {"id": "A2", "title": "Tester", "status": "found", "date": "2026-11-13"}]}]}
EOF
cat >"$T/r1-search.json" <<'EOF'
{"companies": [{"name": "Acme", "jobs": [{"id": "P1", "title": "Software Engineer - Senior"},
                                          {"id": "P2", "title": "Staff Software Engineer"}]}]}
EOF
"$PY" -I "$S/reposts.py" "$T/r1-search.json" --env "$ENVF" >"$T/r1-reposts.out" 2>&1
check "reposts: the same employer (a bracketed name) and the same title words are a repost; another title is not" sh -c '
    grep -q "^P1 | Acme | Software Engineer - Senior | repost of A0$" "$1" && ! grep -q "^P2" "$1"' _ "$T/r1-reposts.out"
# Sync: the plugin's labels count even when the person's settings list only older ones; a fit's decision is a status.
echo "TRACKER_SETTINGS=apply/tracker-settings.json" >>"$ENVF"
echo '{"sync": {"labels": {"prep": ["prep-old:"], "exclusion": ["excl-old:"]}}}' >"$H/apply/tracker-settings.json"
cat >"$T/r1-journal.jsonl" <<'EOF'
{"type": "started", "agentId": "f1", "label": "prep-fit:Acme"}
{"type": "result", "agentId": "f1", "result": {"jobs": [{"id": "A1", "action": "apply", "title": "Platform Engineer", "gaps": []}, {"id": "A2", "action": "skip", "title": "Tester", "reason": "a junior role", "gaps": []}]}}
EOF
track sync "$T/r1-journal.jsonl" >/dev/null 2>&1
check "sync: a prep-fit: result counts though the person's settings list only older prep labels" \
    q "$H/apply/targets.json" "companies.name=Acme.jobs.0.prep.grade" eq high
check "sync: a fit's apply becomes pending, its skip skipped with the reason" sh -c '
    "$1" -I "$2/dq.py" "$3" "[(j[\"status\"], j.get(\"outcome\", \"\")) for j in R[\"companies\"][1][\"jobs\"]] == [(\"pending\", \"fit: apply\"), (\"skipped\", \"fit: a junior role\")]"' \
    _ "$PY" "$T" "$H/apply/targets.json"
printf 'A1\tneeds-person\tWorkday sign-in\nA2\tclosed\tthe posting is gone\nA0\tsubmitted\tsent\n' >"$T/r1-batch.tsv"
track set --file "$T/r1-batch.tsv" >/dev/null 2>&1
check "track set --file: three changes in one write, each in its job's history" sh -c '
    "$1" -I "$2/dq.py" "$3" "[j[\"status\"] for c in R[\"companies\"] for j in c[\"jobs\"]] == [\"submitted\", \"needs-person\", \"closed\"] and R[\"companies\"][1][\"jobs\"][1][\"history\"][-1][\"outcome\"] == \"the posting is gone\""' \
    _ "$PY" "$T" "$H/apply/targets.json"
check "track set --file: a line without a status is refused" sh -c '
    printf "A1\n" >"$4/r1-bad.tsv" && ! "$1" -I "$2/track.py" set --file "$4/r1-bad.tsv" --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF" "$T"
# Title terms match whole words; a phrase as a whole.
check "collect: a term matches whole words of the title, a phrase as a whole" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import collect_postings as c
assert not c.title_has("Leadership Coach", ["lead"]) and c.title_has("Tech Lead, Payments", ["tech lead"])
assert not c.title_has("Lead Project Manager", ["tech lead"]) and c.title_has("Senior Java Engineer", ["java"])' "$S"
check "collect: a ruled-out city never passes, also inside an accepted country; PLACES where a search names none" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome", "italy", "vienna"], ["turin"]
assert c.place_ok("Rome, Italy", c.PLACES, []) and c.place_ok("Vienna, Austria", c.PLACES, [])
assert not c.place_ok("Jerome, Idaho", ["rome"], [])
assert not c.place_ok("Turin, Italy", c.PLACES, []) and not c.place_ok("Oslo, Norway", c.PLACES, [])
assert c.place_ok("Remote", c.PLACES, []) and not c.place_ok("Remote, US", c.PLACES, ["eu"])
assert c.wanted({"query": "engineer"}, "Software Engineer", "Vienna, Austria", [], [])' "$S"
"$PY" -I "$S/career_view.py" pay Vienna --set "75000 EUR gross a year" --env "$ENVF" >/dev/null 2>&1
check "career_view pay: a city's figure is kept in the private table and given to the posting in that city" sh -c '
    [ "$("$1" -I "$2/career_view.py" pay vienna --env "$3")" = "75000 EUR gross a year" ] &&
    "$1" -I "$2/career_view.py" pay Lisbon --env "$3" | grep -q "^no figure for Lisbon" &&
    "$1" -I -c "import sys; sys.path.insert(0, sys.argv[1]); import trackerlib as t; assert t.pay_for({\"Vienna\": \"x\"}, \"Vienna, Germany\") == \"x\" and t.pay_for({\"Vienna\": \"x\"}, \"Viennagasse, Rome\") == \"\"" "$2"' \
    _ "$PY" "$S" "$ENVF"
check "workflow: the grades are counted before the APPLY_FITS cut" grep -q "raw_grade === g" "$S/../workflows/screen-and-prepare.js"
# The free lookup: a 429 is a pause and a second pass, not the end; a name holding " | " keeps the line's fields.
mkdir -p "$T/r1-lk"
echo '{"id": "Q7", "label": "Plainsoft", "description": "software company", "facts": {"country": ["Italy"], "industry": ["software"]}}' >"$T/r1-lk/Plainsoft.json"
: >"$T/r1-lk/Plainsoft.throttle"
echo '{"id": "Q8", "label": "Pipe Co", "description": "software company", "facts": {"country": ["Italy"], "industry": ["software"]}}' >"$T/r1-lk/Pipe-Co.json"
"$PY" -I "$S/employer_lookup.py" Plainsoft "Pipe | Co" --from "$T/r1-lk" --wait 0 --env "$ENVF" >"$T/r1-lk.out" 2>&1
check "employer_lookup: after a 429 the employer is looked up again later, and decided" grep -q "^Plainsoft | go on |" "$T/r1-lk.out"
check "employer_lookup: a name holding \" | \" is printed with \" / \"" grep -q "^Pipe / Co | go on |" "$T/r1-lk.out"
# workflow_args: small args, the rules in a file, an excluded employer left out.
mkdir -p "$T/r1-out"
echo '{"companies": [{"name": "Acme", "jobs": [{"id": "P2", "title": "Staff Software Engineer"}]}, {"name": "ACME", "jobs": [{"id": "P4", "title": "Engineer"}]}, {"name": "Beta Ltd", "jobs": [{"id": "P3", "title": "Analyst"}]}]}' >"$T/r1-out/search.json"
echo '{"Beta Ltd": {"verdict": "exclude", "why": "in the list"}, "Acme": {"verdict": "undecided", "why": "two items"}}' >"$T/r1-lookup.json"
CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" --search "$T/r1-out/search.json" --lookup "$T/r1-lookup.json" --env "$ENVF" >"$T/r1-args.out" 2>&1
check "workflow_args: args under 8 KB with the rules in a file; an excluded employer is left out and named" sh -c '
    grep -q "^left out: Beta Ltd | exclude" "$1" && [ "$(wc -c <"$2/args.json")" -lt 8192 ] &&
    "$3" -I "$4/dq.py" "$2/args.json" "[c[\"name\"] for c in R[\"companies\"]] == [\"Acme\", \"ACME\"] and R[\"companies\"][0][\"quick\"] and R[\"rulesFile\"].endswith(\"rules.json\") and \"what\" not in str(R[\"employerRules\"])" &&
    [ -s "$2/rules.json" ] && [ -s "$2/fit.json" ]' _ "$T/r1-args.out" "$T/r1-out" "$PY" "$T"
check "workflow_args: one jobs file per employer, a unique name whatever the case, named in its entry" sh -c '
    "$1" -I "$2/dq.py" "$3/args.json" "[c[\"jobs_file\"].rsplit(\"/\", 1)[1] for c in R[\"companies\"]] == [\"Acme.json\", \"ACME-2.json\"]" &&
    grep -q "\"P4\"" "$3/jobs/ACME-2.json" && ! grep -q "\"P4\"" "$3/jobs/Acme.json"' _ "$PY" "$T" "$T/r1-out"
# searches: --since reaches a script search read earlier today; sites --add skips an excluded employer.
cat >"$H/apply/searches.json" <<'EOF'
{"searches": [{"id": 1, "site": "Acme", "query": "engineer", "method": "script", "source": "greenhouse", "board": "acme",
  "alert": false, "every_days": 1, "last_checked": "2026-11-15T01:00"}]}
EOF
check "searches due --since: a script search read since then is due again" sh -c '
    "$1" -I "$2/searches.py" due --json --since 2026-11-15T00:00 --today 2026-11-15 --env "$3" | grep -q "\"id\": 1" &&
    ! "$1" -I "$2/searches.py" due --json --today 2026-11-15 --env "$3" | grep -q "\"id\": 1"' _ "$PY" "$S" "$ENVF"
cat >"$H/apply/targets.json" <<'EOF'
{"companies": [{"name": "Beta Ltd", "verdict": "exclude", "jobs": [{"id": "B1", "title": "Analyst", "status": "excluded",
  "url": "https://boards.greenhouse.io/betaltd/jobs/1"}]}]}
EOF
echo "ROLE_TERMS=engineer" >>"$ENVF"
searches sites --add >"$T/r1-sites.out" 2>&1
check "searches sites --add: no search for an employer the person excluded" grep -q "^0 script searches added" "$T/r1-sites.out"
# sessions: a scheduled run's session is a coordinator, never a piece; the lock keeps a second coordinator out.
printf '[{"sessionId": "local_r1", "title": "Job search: weekday run", "cwd": "%s"}, {"sessionId": "local_r2", "title": "You · Acme answers", "cwd": "%s"}]' "$H" "$H" >"$T/r1-list.json"
sessions sync "$T/r1-list.json" >/dev/null 2>&1
check "sessions sync: a scheduled run's session is no piece" sh -c '
    "$1" -I "$2/dq.py" "$3" "[s[\"id\"] for s in R[\"sessions\"]] == [\"local_r2\"]"' _ "$PY" "$T" "$H/apply/sessions.json"
check "sessions lock: the first coordinator takes it; a second one is refused and named" sh -c '
    "$1" -I "$2/sessions.py" lock local_a --env "$3" | grep -q "^lock: local_a" &&
    ! "$1" -I "$2/sessions.py" lock local_b --env "$3" >"$4/r1-lock.out" &&
    grep -q "another coordinator holds the lock: local_a" "$4/r1-lock.out"' _ "$PY" "$S" "$ENVF" "$T"
check "sessions unlock: freed, the next one takes it; a stale lock is taken over" sh -c '
    "$1" -I "$2/sessions.py" unlock local_a --env "$3" >/dev/null && "$1" -I "$2/sessions.py" lock local_b --env "$3" >/dev/null &&
    echo "{\"id\": \"local_b\", \"beat\": \"2026-01-01T00:00:00\"}" >"$4/.coordinator.lock" &&
    "$1" -I "$2/sessions.py" lock local_c --env "$3" | grep -q "stale lock of local_b"' _ "$PY" "$S" "$ENVF" "$H"

use "$T/cp"
# variants.py: off by default; a rotation once on; the good-fit count of a run 10 days back.
check "variants: with no file the run's variant is default and its models are empty" sh -c '
    [ "$("$1" -I "$2/variants.py" current --env "$3")" = default ] && [ "$("$1" -I "$2/variants.py" models --env "$3")" = "{}" ]' _ "$PY" "$S" "$ENVF"
cat >"$H/apply/variants.json" <<'EOF'
{"on": true, "rotation": ["a", "b"], "variants": {"a": {"fit": {"model": "sonnet", "effort": "low"}}, "b": {"fit": {"model": "haiku", "effort": "low"}}}}
EOF
cat >"$T/mkruns.py" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
d = (datetime.date.today() - datetime.timedelta(days=10)).isoformat()
with open(f"{home}/apply/usage-log.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps({"time": d + "T00:05:00", "step": "run", "result": "started", "variant": "a"}) + "\n")
    f.write(json.dumps({"time": d + "T23:50:00", "step": "run", "result": "ok"}) + "\n")
with open(f"{home}/apply/targets.json", encoding="utf-8") as f:
    t = json.load(f)
t["jobs"][0]["status"] = "to-apply"
t["jobs"][0]["history"] = [{"date": d, "status": "found"}, {"date": d, "status": "to-apply"}]
t["jobs"][1]["status"] = "skipped"
t["jobs"][1]["history"] = [{"date": d, "status": "to-apply"}, {"date": d, "status": "skipped"}]
with open(f"{home}/apply/targets.json", "w", encoding="utf-8") as f:
    json.dump(t, f, ensure_ascii=False, indent=1)
# A made-up transcript of that day: one main message, one fitter agent.
cc = sys.argv[2]
import os, re
proj = os.path.join(cc, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(home)))
os.makedirs(os.path.join(proj, "s1", "subagents"), exist_ok=True)
msg = lambda i, model, tokens: json.dumps({"type": "assistant", "timestamp": d + "T12:00:00Z", "message": {
    "id": i, "model": model, "usage": {"input_tokens": tokens, "cache_creation_input_tokens": 0,
                                       "cache_read_input_tokens": 0, "output_tokens": 0}}})
with open(os.path.join(proj, "s1.jsonl"), "w", encoding="utf-8") as f:
    f.write(msg("m1", "claude-opus-5-5", 1000) + "\n")
with open(os.path.join(proj, "s1", "subagents", "agent-x1.jsonl"), "w", encoding="utf-8") as f:
    f.write(msg("m2", "claude-sonnet-5-5", 1000) + "\n")
with open(os.path.join(proj, "s1", "subagents", "agent-x1.meta.json"), "w", encoding="utf-8") as f:
    json.dump({"agentType": "cenk-jobs:fitter"}, f)
PYEOF
"$PY" -I "$T/mkruns.py" "$H" "$T/cc"
check "variants: on, the run after a run of a takes b; b's models for the workflow" sh -c '
    [ "$("$1" -I "$2/variants.py" current --env "$3")" = b ] &&
    "$1" -I "$2/variants.py" models --env "$3" | grep -q "\"model\": \"haiku\""' _ "$PY" "$S" "$ENVF"
"$PY" -I "$S/variants.py" count --env "$ENVF" >"$T/var-count.out" 2>&1
"$PY" -I "$S/variants.py" count --env "$ENVF" >"$T/var-count2.out" 2>&1
check "variants count: one good-fit job (the skipped one does not count), logged once" sh -c '
    grep -q "variant a: 1 good-fit jobs" "$1" && grep -q "^0 run(s) counted" "$2" &&
    [ "$(grep -c "run-result" "$3/apply/usage-log.jsonl")" -eq 1 ]' _ "$T/var-count.out" "$T/var-count2.out" "$H"
CLAUDE_CONFIG_DIR="$T/cc" "$PY" -I "$S/token_report.py" --days 30 --json "$T/tok.json" --env "$ENVF" >"$T/tok.out" 2>&1
check "token_report: the run's W, main and agents, per good-fit job; the agent kind; numbers only" sh -c '
    grep -q " a  .* main    0.00M  agents   0.00M  good-fit   1" "$1" &&
    grep -q "^agent cenk-jobs:fitter .* 1 .* 1k W each" "$1" &&
    "$2" -I "$3/dq.py" "$4" "R[\"runs\"][0][\"main_w\"] == 1000 and R[\"runs\"][0][\"agents_w\"] == 600 and R[\"runs\"][0][\"w_per_good_fit\"] == 1600"' \
    _ "$T/tok.out" "$PY" "$T" "$T/tok.json"

use "$T/dash"  # the next section runs in the home it ran in before 0.34.0
# --- review fixes ----------------------------------------------------------------------------------------------------
track add J9 "Acme Corp" "Engineer" "https://boards.example.com/acme/jobs?gh_jid=111" >/dev/null 2>&1
printf '%s
' "https://boards.example.com/acme/jobs?gh_jid=222" "https://boards.example.com/acme/jobs?gh_jid=111&utm_source=mail" >"$T/links.txt"
searches seen --file "$T/links.txt" >"$T/seen2.out" 2>&1
check "searches seen --file: a job id in the query keeps two jobs apart; a tracking parameter does not" sh -c     'grep -q "^new .*gh_jid=222" "$1" && grep -q "^known .*gh_jid=111&utm_source=mail" "$1"' _ "$T/seen2.out"
check "a hand-set details path outside details/ is refused, and no file is written there" sh -c     '! "$1" -I "$2/track.py" set J1 submitted "x" details=../outside.json --env "$3" >/dev/null 2>&1 && [ ! -e "$4/outside.json" ]'     _ "$PY" "$S" "$ENVF" "$H"

# --- 0.38.0: sources in order, remote feeds, title rules, the remote text check, LinkedIn's one retry, duplicates,
# the fit cache, real fit rates, import, the scope from the record ------------------------------------------------------
mkhome "$T/s38" flat
use "$T/s38"
echo "MAX_NEW_PER_RUN=10" >>"$ENVF"
cat >"$T/mk38.py" <<'PYEOF'
import datetime
import json
import os
import sys

home, src = sys.argv[1], sys.argv[2]
today = datetime.date.today().isoformat()
os.makedirs(src, exist_ok=True)
w = lambda name, data: open(os.path.join(src, name), "w", encoding="utf-8").write(  # noqa: E731
    data if isinstance(data, str) else json.dumps(data))
gh = lambda n, title, place: {"title": title, "location": {"name": place},  # noqa: E731
                              "absolute_url": f"https://boards.example.com/acme/jobs/{n}", "first_published": "2026-11-16T08:00:00Z"}
w("greenhouse-acme.json", {"jobs": [gh(1, "Staff Engineer", "Remote"), gh(2, "Junior Engineer", "Remote"),
                                    gh(3, "Sales Engineer Lead", "Remote")]})
w("remoteok-feed.json", [{"legal": "made up"},
    {"position": "Principal Engineer", "company": "Beta Ltd", "location": "Europe", "date": "2026-11-16T09:00:00Z",
     "url": "https://feeds.example.com/beta/1"},
    {"position": "Staff Engineer", "company": "Gamma Inc", "location": "USA only", "date": "2026-11-16T09:00:00Z",
     "url": "https://feeds.example.com/gamma/1"},
    {"position": "Staff Engineer", "company": "Acme", "location": "Worldwide", "date": "2026-11-16T09:00:00Z",
     "url": "https://feeds.example.com/acme/1"},
    {"position": "Staff Engineer", "company": "Delta GmbH", "location": "Worldwide", "date": "2026-11-16T09:00:00Z",
     "url": "https://feeds.example.com/delta/1"}])
card = lambda n, title, company, text: {"title": title, "company": company, "place": "Milan, Lombardy, Italy",  # noqa: E731
                                        "date": "2026-11-16", "url": f"https://www.linkedin.com/jobs/view/{n}/", "text": text}
w("linkedin-search.json", {"postings": [card(5550000001, "Staff Engineer Java", "Zeta Works", "A fully remote role in Italy. " * 12),
                                        card(5550000002, "Principal Architect", "Eta Labs",
                                             "Hybrid: three days a week in our Milan office. " * 8)]})
json.dump({"low": "junior", "level": "staff|principal|lead|architect", "no": "sales", "need": "engineer|architect"},
          open(os.path.join(home, "apply", "search-rules.json"), "w", encoding="utf-8"))
career = json.load(open(os.path.join(home, "career-records", "career.json"), encoding="utf-8"))
career["preferences"]["locations"] = {"base": "made up", "search_scope": {
    "text": "made up", "remote_regions": ["Europe", "Worldwide", "Italy"], "any_mode_places": ["Lisbon"]}}
json.dump(career, open(os.path.join(home, "career-records", "career.json"), "w", encoding="utf-8"))
tracker = json.load(open(os.path.join(home, "apply", "targets.json"), encoding="utf-8"))
tracker["jobs"].append({"id": "S1", "company": "Delta GmbH", "title": "Staff Engineer", "url": "https://example.com/s1",
                        "status": "skipped", "history": [{"date": today, "status": "skipped", "note": "fit: a hard gap"}]})
json.dump(tracker, open(os.path.join(home, "apply", "targets.json"), "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/mk38.py" "$H" "$T/s38-src"
echo "ROLE_TERMS=engineer, architect" >>"$ENVF"
searches add "Acme" "" source=greenhouse board=acme employer=Acme >/dev/null 2>&1
searches add remoteok "engineer, architect" source=remoteok mode=remote >/dev/null 2>&1
searches add "LinkedIn Italy" "staff engineer java, principal architect" source=linkedin place=Italy mode=remote >/dev/null 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/s38-src" --out "$T/s38-search.json" --add --env "$ENVF" >"$T/s38.out" 2>&1
check "0.38 collect: title rules leave titles out before any text; a feed posting outside the scope's regions never comes" sh -c '
    grep -q "^search 1 Acme: title rules left out 1 (a word you drop), 1 (level too low)$" "$1" && ! grep -q "Gamma" "$1"' _ "$T/s38.out"
check "0.38 collect: one job on a board and a feed is screened once (the board kept); a fit skip of 30 days stands" sh -c '
    grep -q "| Acme | Staff Engineer | the same job as P.* (found twice this run)$" "$1" &&
    grep -q "| Delta GmbH | Staff Engineer | the same job as S1, skipped for fit$" "$1"' _ "$T/s38.out"
check "0.38 collect: a remote search hit whose text (saved from Chrome) says no remote is left out" sh -c '
    grep -q "| Eta Labs | Principal Architect | location: its text says nothing of remote work" "$1" &&
    grep -q "^Zeta Works | Staff Engineer Java | " "$1"' _ "$T/s38.out"
check "0.38 collect: the funnel takes boards and feeds first, LinkedIn remote last, each found with its search row" sh -c '
    "$1" -I "$2/dq.py" "$3" "[c[\"name\"] for c in R[\"companies\"]] == [\"Acme\", \"Beta Ltd\", \"Zeta Works\"]" &&
    "$1" -I "$2/dq.py" "$4/apply/targets.json" "[j.get(\"search\") for j in R[\"jobs\"] if j[\"company\"] == \"Beta Ltd\" and j[\"id\"].startswith(\"P\")] == [\"2\"]"' \
    _ "$PY" "$T" "$T/s38-search.json" "$H"
cat >"$T/mk38b.py" <<'PYEOF'
import json
import sys

path = sys.argv[1]
t = json.load(open(path, encoding="utf-8"))
for n in range(20):
    t["jobs"].append({"id": f"R{n}", "company": "Theta AG", "title": "Lead", "url": f"https://example.com/r{n}",
                      "status": "skipped", "search": "3", "prep": {"action": "skip", "reason": "location"}})
t["jobs"].append({"id": "R99", "company": "Iota", "title": "Lead", "url": "https://example.com/r99", "status": "pending",
                  "search": "2", "prep": {"action": "apply", "grade": "normal"}})
json.dump(t, open(path, "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/mk38b.py" "$H/apply/targets.json"
searches rates >"$T/s38-rates.out" 2>&1
check "0.38 searches rates: real fits per row; 20 screened and none asks the person, never drops" sh -c '
    grep -q "^2 remoteok | engineer, architect | found 4 | screened 1 | real fits 1 | 100%$" "$1" &&
    grep -q "^ask the person whether to drop.*3 LinkedIn Italy | staff engineer java, principal architect: 20 screened, 0 real fits$" "$1"' _ "$T/s38-rates.out"
cat >"$T/s38-profile.json" <<'EOF'
{"linkedin": [{"location": "Lisbon", "remote": false, "queries": ["java architect", "staff engineer java"]}],
 "boards": [{"source": "ashby", "board": "examplia", "site": "Examplia"}], "feeds": ["remotive", "nofeed"]}
EOF
searches import "$T/s38-profile.json" >"$T/s38-imp1.out" 2>&1
searches import "$T/s38-profile.json" >"$T/s38-imp2.out" 2>&1
check "0.38 searches import: rows with source, place and mode; a known feed only; again: none added" sh -c '
    grep -q "^4 searches added$" "$1" && grep -q "^0 searches added$" "$2" &&
    "$3" -I "$4/dq.py" "$5" "[(r[\"source\"], r.get(\"mode\")) for r in R[\"searches\"][3:]] == [(\"linkedin\", \"any\"), (\"linkedin\", \"any\"), (\"ashby\", None), (\"remotive\", \"remote\")]"' \
    _ "$T/s38-imp1.out" "$T/s38-imp2.out" "$PY" "$T" "$H/apply/searches.json"
check "0.38 searches add: an unknown mode is refused; a feed needs no board" sh -c '
    ! "$1" -I "$2/searches.py" add X "" source=linkedin mode=hybrid --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$2/searches.py" add Y "engineer" source=jobicy --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF"
check "0.38 feeds: each feed gives title, company, a remote place and a date" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import collect_postings as c
assert c.feed_postings("himalayas", {"jobs": [{"title": "Staff Engineer", "companyName": "Acme", "locationRestrictions": [], "pubDate": 1763280000, "guid": "u"}]}) == [("Staff Engineer", "Acme", "Remote, Worldwide", c.day(1763280000), "u")]
assert c.feed_postings("arbeitnow", {"data": [{"title": "T", "company_name": "B", "location": "Berlin", "created_at": 1763280000, "url": "u", "remote": False}]}) == []
assert c.feed_postings("jobicy", {"jobs": [{"jobTitle": "T", "companyName": "B", "jobGeo": "Europe", "pubDate": "2026-11-16 10:00:00", "url": "u"}]})[0][2] == "Remote, Europe"
none = c.feed_postings("remoteok", [{"position": "T", "company": "B", "location": "", "url": "u"}])[0][2]
assert none == "Remote, no region given" and not c.place_ok(none, [], ["europe", "worldwide"])
assert not hasattr(c, "job_text") and not hasattr(c, "LinkedInQueue")' "$S"
check "0.38 scope: each field of search_scope stands alone; one missing keeps the env value" "$PY" -I -c '
import json, os, sys; sys.path.insert(0, sys.argv[1]); import collect_postings as c
class E(dict):
    home = sys.argv[2]
    def path(self, k): return os.path.join(self.home, self[k])
p = os.path.join(sys.argv[2], "rec.json")
json.dump({"preferences": {"locations": {"search_scope": {"remote_regions": ["EU"]}}}}, open(p, "w"))
assert c.scope_of(E(MASTER_RECORD="rec.json")) == (["eu"], None)
json.dump([1, 2], open(p, "w"))
assert c.scope_of(E(MASTER_RECORD="rec.json")) == (None, None)' "$S" "$T"

# --- 0.40.0: plan cost table, calibration log, coordinator context --------------------------------------------------
"$PY" -I "$S/cost.py" table pro --env "$ENVF" >"$T/cost-table.out" 2>&1
check "cost table: each step with its source, a steady week, shares unknown before a calibration" sh -c '
    grep -q "^  setup  .* share unknown  (estimate)" "$1" && grep -q "^  steady week " "$1" &&
    grep -q "^target: a steady week within 30% of a Pro week (unknown until calibrated)" "$1"' _ "$T/cost-table.out"
rm -f "$T/pl.log"
for pct in 10 10 12; do
    echo "{\"rate_limits\": {\"seven_day\": {\"used_percentage\": $pct, \"resets_at\": 1900000000}}}" |
        "$PY" -I "$S/statusline.py" --out "$T/pl.json" --log "$T/pl.log" >/dev/null 2>&1
done
check "statusline --log: one row per change of the 7-day share" sh -c '
    [ "$(grep -c seven_day "$1")" -eq 2 ] && tail -1 "$1" | grep -q "\"seven_day\": 12"' _ "$T/pl.log"
mkdir -p "$T/c40"
cat >"$T/mk40.py" <<'PYEOF'
import datetime, json, os, re, sys
home, cc, log = sys.argv[1], sys.argv[2], sys.argv[3]
with open(log, "w", encoding="utf-8") as f:
    f.write(json.dumps({"at": "2026-01-01T00:00:00", "seven_day": 10, "resets_at": "r1"}) + "\n")
    f.write(json.dumps({"at": "2026-01-03T00:00:00", "seven_day": 20, "resets_at": "r1"}) + "\n")
proj = os.path.join(cc, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(home)))
os.makedirs(proj, exist_ok=True)
other = os.path.join(cc, "projects", "elsewhere")
os.makedirs(other, exist_ok=True)
def msg(i, at, tokens):
    return json.dumps({"type": "assistant", "timestamp": at, "message": {"id": i, "model": "claude-opus-5-5", "usage": {
        "input_tokens": tokens, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}}})
with open(os.path.join(other, "o.jsonl"), "w", encoding="utf-8") as f:
    f.write(msg("o1", "2026-01-02T00:00:00Z", 1000000) + "\n")
now = datetime.datetime.now(datetime.timezone.utc)
def coordinator(name, started, ctx):
    with open(os.path.join(proj, name + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "user", "timestamp": started.strftime("%Y-%m-%dT%H:%M:%SZ")}) + "\n")
        f.write(json.dumps({"type": "custom-title", "customTitle": "Job search coordinator"}) + "\n")
        f.write(msg(name, now.strftime("%Y-%m-%dT%H:%M:%SZ"), ctx) + "\n")
coordinator(sys.argv[4], now - datetime.timedelta(days=int(sys.argv[5])), int(sys.argv[6]))
PYEOF
"$PY" -I "$T/mk40.py" "$H" "$T/c40" "$H/apply/plan-usage-log.jsonl" k1 0 50000
CLAUDE_CONFIG_DIR="$T/c40" "$PY" -I "$S/cost.py" calibrate max5 --env "$ENVF" >"$T/cal.out" 2>&1
check "cost calibrate: W of every project between two log rows, per point of the rise; Pro week from the plan" sh -c '
    grep -q "^W per 1% of the week: 100k (1.0M W over 10 points" "$1" && grep -q "^Pro week: 2.0M W (from max5, a low figure)" "$1"' \
    _ "$T/cal.out"
CLAUDE_CONFIG_DIR="$T/c40" "$PY" -I "$S/cost.py" context --env "$ENVF" >"$T/ctx1.out" 2>&1
"$PY" -I "$T/mk40.py" "$H" "$T/c40" "$H/apply/plan-usage-log.jsonl" k1 0 250000
CLAUDE_CONFIG_DIR="$T/c40" "$PY" -I "$S/cost.py" context --env "$ENVF" >"$T/ctx2.out" 2>&1
"$PY" -I "$T/mk40.py" "$H" "$T/c40" "$H/apply/plan-usage-log.jsonl" k1 2 50000
CLAUDE_CONFIG_DIR="$T/c40" "$PY" -I "$S/cost.py" context --env "$ENVF" >"$T/ctx3.out" 2>&1
check "cost context: keep today under 200k; hand off past 200k or when started before today" sh -c '
    grep -q "^coordinator context 50k, started .*: keep$" "$1" && grep -q "^coordinator context 250k, .*: hand off$" "$2" &&
    grep -q "^coordinator context 50k, .*: hand off$" "$3"' _ "$T/ctx1.out" "$T/ctx2.out" "$T/ctx3.out"
check "choices: plans pro, max5, max20; SESSION_MODEL sonnet by default" sh -c '
    "$1" -I "$2/choices.py" suggest max20 --env "$3" | grep -q "^SESSION_MODEL=sonnet$" &&
    ! "$1" -I "$2/choices.py" suggest max7 --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF"

# --- 0.41.0: fit score, long-shots, unread, new sources, location check, reply feedback --------------------------------
"$PY" -I "$S/choices.py" set APPLY_FITS=normal LONG_SHOTS_PER_DAY=0 --env "$ENVF" >/dev/null 2>&1
# 0.46.0: the grade comes from the kinds of soft gaps (each 1; a domain kind with no adjacent fact 2); the score stays as
# information.
cat >"$T/score41.json" <<'EOF'
{"jobs": [
 {"id": "G1", "action": "apply", "gaps": [], "read": "full", "requirements": [{"text": "Java", "place": "title", "level": "hands_on"}]},
 {"id": "G2", "action": "apply", "gaps": [{"kind": "stack", "what": "Go as the main language"}], "read": "full", "requirements": []},
 {"id": "G3", "action": "apply", "gaps": [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "staff role"}], "read": "full", "requirements": []},
 {"id": "G4", "action": "apply", "gaps": [{"kind": "domain", "what": "payments", "closest": "none"}], "read": "full", "requirements": []},
 {"id": "G5", "action": "apply", "gaps": [{"kind": "domain", "what": "payments", "closest": "billing service for a retailer"}], "read": "full", "requirements": []},
 {"id": "G6", "action": "apply", "gaps": [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "head role"}, {"kind": "relocation", "what": "moving to another city"}], "read": "full", "requirements": []},
 {"id": "G7", "action": "apply", "gaps": [{"kind": "hard", "what": "security clearance"}], "read": "full", "requirements": []},
 {"id": "G8", "action": "apply", "gaps": [], "read": "summary", "requirements": []},
 {"id": "G9", "action": "skip", "reason": "closed", "gaps": [], "read": "none", "requirements": []},
 {"id": "G10", "action": "apply", "gaps": [], "read": "full", "must_haves": [], "requirements": []},
 {"id": "G11", "action": "apply", "gaps": [{"kind": "stack", "what": "Go"}, {"kind": "stack", "what": "Kubernetes, warning"}], "read": "full", "requirements": []}]}
EOF
"$PY" -I "$S/choices.py" grade "$T/score41.json" --env "$ENVF" >"$T/score41.out" 2>&1
check "fit grade 0.46.0: a read posting with no must-haves and no requirements is never high (no evidence)" \
    grep -q "^G10 | apply | normal | - |" "$T/score41.out"
check "fit grade 0.46.0: two gaps of one kind count once (Go and Kubernetes missing: normal)" \
    grep -q "^G11 | apply | normal | - |" "$T/score41.out"
check "fit grade 0.46.0: soft gap kinds counted (a domain kind with no adjacent fact twice); long-shot and weak are skips at cap 0; hard and unread skip" sh -c '
    grep -q "^G1 | apply | high | 100 |" "$1" && grep -q "^G2 | apply | normal | - |" "$1" &&
    grep -q "^G3 | skip | long-shot | - | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): Go; staff role" "$1" &&
    grep -q "^G4 | skip | long-shot | - | long-shot: 2 soft gap kinds" "$1" && grep -q "^G5 | apply | normal | - |" "$1" &&
    grep -q "^G6 | skip | weak | - | weak: 3 soft gap kinds" "$1" && grep -q "^G7 | skip | - | - | a hard gap: security clearance" "$1" &&
    grep -q "^G8 | skip | unread | - | unread:" "$1" && grep -q "^G9 | skip | - | - | closed" "$1"' _ "$T/score41.out"
if command -v node >/dev/null 2>&1; then
    cat >"$T/score41.js" <<'EOF'
const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8')
const part = src.slice(src.indexOf('const SOFT = '), src.indexOf('const CHANNEL_NOTES'))
const gradedOnly = new Function('A', part + '; return gradedOnly')({ applyFits: 'normal', longShots: 0 })
for (const j of JSON.parse(fs.readFileSync(process.argv[3], 'utf8')).jobs) {
  const g = gradedOnly(j)
  console.log([j.id, g.action, g.grade || '-', g.score === undefined ? '-' : g.score, g.reason || ''].join(' | '))
}
EOF
    node "$T/score41.js" "$S/../workflows/screen-and-prepare.js" "$T/score41.json" >"$T/score41-js.out" 2>&1
    check "fit score: the workflow (JS) grades every job as choices.py does" diff --strip-trailing-cr "$T/score41.out" "$T/score41-js.out"
else
    echo "SKIP fit score in JS: no node"
fi
"$PY" -I "$S/choices.py" set LONG_SHOTS_PER_DAY=2 WEAK_PER_DAY=2 --env "$ENVF" >/dev/null 2>&1
check "fit grade 0.51.0: with LONG_SHOTS_PER_DAY and WEAK_PER_DAY above 0 a long-shot and a weak fit go on" sh -c '
    "$1" -I "$2/choices.py" grade "$3" --env "$4" >"$5" && grep -q "^G3 | apply | long-shot | - |" "$5" &&
    grep -q "^G6 | apply | weak | - |" "$5"' _ "$PY" "$S" "$T/score41.json" "$ENVF" "$T/score41b.out"
track add L4 "Lambda Co" "Lead Java Engineer 4" "https://example.com/lambda/4" found_by=script:greenhouse:lambda >/dev/null 2>&1
"$PY" -I - "$H/apply/targets.json" <<'PYEOF2'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for j in data["jobs"]:
    if j["id"] == "L4":
        j["unread"] = "2026-11-18"
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF2
mkdir -p "$H/apply/postings"
echo "# Job description: Lambda Co - Lead Java Engineer 4" >"$H/apply/postings/L4.md"
track add X41 "Omicron" "Principal Engineer" "https://old.example.com/x41" >/dev/null 2>&1
cat >"$T/mk41.py" <<'PYEOF'
import datetime, hashlib, json, os, sys
src = sys.argv[1]
os.makedirs(src, exist_ok=True)
now = datetime.datetime.now(datetime.timezone.utc)
iso, epoch = now.strftime("%Y-%m-%dT%H:%M:%SZ"), int(now.timestamp())
def w(name, data):
    with open(os.path.join(src, name), "w", encoding="utf-8") as fh:
        fh.write(data if isinstance(data, str) else json.dumps(data))
pid = lambda url: "P" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]  # noqa: E731
uuid = "11111111-2222-3333-4444-555555555555"
rr = lambda i, title, company, url, **more: dict(id=i, roleTitle=title, company={"name": company}, url=url,  # noqa: E731
                                                 locationType="remote", created_at=iso, **more)
jobs = [rr(1, "Staff Java Engineer", "Acme", f"https://jobs.ashbyhq.com/acmeco/{uuid}"),
        rr(2, "Principal Engineer", "Kappa", "https://boards.greenhouse.io/kappa/jobs/777"),
        rr(3, "Lead Java Engineer", "Lambda Two", "https://jobs.example.com/l3"),
        rr(4, "Junior Java Engineer", "Junio", "https://jobs.example.com/j4", isEntryLevel=True),
        rr(5, "Principal Engineer", "Omicron", "https://new.example.com/o")]
w("remoterocketship-italy.json", '<html><script id="__NEXT_DATA__" type="application/json">'
  + json.dumps({"props": {"pageProps": {"initialJobOpenings": jobs}}}) + "</script></html>")
w("ashby-acmeco.json", {"jobs": [{"id": uuid, "location": "Germany", "isRemote": True,
                                  "secondaryLocations": [{"location": "Italy"}], "descriptionPlain": "Build things."}]})
w("greenhouse-job-777.json", {"location": {"name": "Poland"}, "content": "Office in Warsaw."})
w(f"page-{pid('https://jobs.example.com/l3')}.html", "<p>Candidates must be based in the United States.</p>")
w("workable-search-feed.json", {"jobs": [
    {"title": "Team Lead, Customer Success", "workplace": "remote", "locations": ["Italy"], "company": {"title": "Xi"},
     "created": iso, "url": "https://apply.workable.com/xi/j/A1"},
    {"title": "Team Lead Software Engineer", "workplace": "remote", "locations": ["Germany"], "company": {"title": "Mu"},
     "description": "Work from anywhere in Europe.", "created": iso, "url": "https://apply.workable.com/mu/j/B2"},
    {"title": "Team Lead Platform Engineer", "workplace": "hybrid", "locations": ["Italy"], "company": {"title": "Pi"},
     "created": iso, "url": "https://apply.workable.com/pi/j/C3"},
    {"title": "Team Lead Java Engineer", "workplace": "remote", "locations": ["Spain"], "company": {"title": "Rho"},
     "created": iso, "url": "https://apply.workable.com/rho/j/D4"}]})
w("himalayas-search-Italy.json", {"jobs": [{"title": "Staff Java Engineer", "companyName": "Nu",
    "locationRestrictions": ["Italy", "Spain"], "pubDate": epoch, "applicationLink": "https://himalayas.app/companies/nu/jobs/x"}]})
w("jobicy-feed.status", "429 429 200")
w("jobicy-feed.json", {"jobs": []})
PYEOF
"$PY" -I "$T/mk41.py" "$T/s41-src"
searches add "Remote Rocketship Italy" "java engineer, principal engineer" source=remoterocketship board=italy >/dev/null 2>&1
searches add "Workable search" "team lead" source=workable-search >/dev/null 2>&1
searches add "Himalayas Italy" "java engineer" source=himalayas-search board=Italy >/dev/null 2>&1
for n in 1 2 3; do searches add "Jobicy $n" "java engineer" source=jobicy >/dev/null 2>&1; done
"$PY" -I "$S/collect_postings.py" --list --from "$T/s41-src" --out "$T/s41-search.json" --add --env "$ENVF" >"$T/s41.out" 2>&1
check "Remote Rocketship: postings from __NEXT_DATA__, entry-level left out; the posting's own page decides its location" sh -c '
    grep -q "^Acme | Staff Java Engineer | Remote, Italy |" "$1" && ! grep -q "Junio" "$1" &&
    grep -q "| Kappa | Principal Engineer | location on its own page: Poland$" "$1" &&
    grep -q "| Lambda Two | Lead Java Engineer | hires only in United States$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "any(j[\"title\"] == \"Staff Java Engineer\" for c in R[\"companies\"] if c[\"name\"] == \"Acme\" for j in c[\"jobs\"])"' \
    _ "$T/s41.out" "$PY" "$T" "$T/s41-search.json"
check "collect: a posting whose employer and title are in the tracker under another link is left out" \
    grep -q "| Omicron | Principal Engineer | the same job as X41 (already in the tracker)$" "$T/s41.out"
check "Workable search: remote only, with a place or region of the person; a team lead needs an engineering word" sh -c '
    grep -q "a team lead without an engineering word" "$1" && grep -q "^Mu | Team Lead Software Engineer |" "$1" &&
    ! grep -q "^Rho |" "$1" && ! grep -q "^Pi |" "$1"' _ "$T/s41.out"
check "Himalayas search: discovery only, the apply link left for the employer's own page" \
    "$PY" -I "$T/dq.py" "$T/s41-search.json" "[(j[\"apply_url\"], bool(j.get(\"apply_note\"))) for c in R[\"companies\"] if c[\"name\"] == \"Nu\" for j in c[\"jobs\"]] == [(\"\", True)]"
check "feeds 0.50.3: 2 refusals in a row hold the source; its next rows wait for the person" sh -c '
    grep -q "^HELD jobicy: 2 refusals in a row (HTTP 429), " "$1" &&
    grep -q "jobicy is held (2 refusals in a row); it waits for the person.s fix or skip" "$1"' _ "$T/s41.out"
searches release jobicy >/dev/null 2>&1
check "an unread job goes to the next fit check with its saved text" \
    "$PY" -I "$T/dq.py" "$T/s41-search.json" "[j.get(\"text_file\", \"\").endswith(\"postings/L4.md\") for c in R[\"companies\"] for j in c[\"jobs\"] if j[\"id\"] == \"L4\"] == [True]"
check "searches: boards and Workable search weekly by default; every sets a source's rows" sh -c '
    "$1" -I "$2/dq.py" "$3" "[r[\"every_days\"] for r in (R[\"searches\"] if isinstance(R, dict) else R) if r.get(\"source\") == \"workable-search\"] == [7]" &&
    "$4" -I "$5/searches.py" every jobicy 3 --env "$6" | grep -q "^[0-9]* searches read every 3 days$"' \
    _ "$PY" "$T" "$H/apply/searches.json" "$PY" "$S" "$ENVF"
# 0.43.0: board discovery from web search links; a row turned off
searches add "Acme" "java engineer" source=greenhouse board=acme >"$T/d43-add.out" 2>&1
cat >"$T/d43-links.txt" <<'EOF'
https://boards.greenhouse.io/acme/jobs/123
https://job-boards.greenhouse.io/betaco/jobs/456
https://jobs.ashbyhq.com/gamma.io/abc
https://jobs.lever.co/delta/0f1e2d
https://apply.workable.com/epsilon/j/ABC123/
https://job-boards.greenhouse.io/BetaCo/jobs/789
https://example.com/careers/1
EOF
searches discover --file "$T/d43-links.txt" >"$T/d43.out" 2>&1
check "discover: the five link forms, a saved board and a repeat dropped, an unknown host ignored" sh -c '
    grep -q "^new greenhouse betaco https://job-boards.greenhouse.io/betaco/jobs/456$" "$1" &&
    grep -q "^new ashby gamma.io " "$1" && grep -q "^new lever delta " "$1" && grep -q "^new workable epsilon " "$1" &&
    [ "$(grep -c "^new [a-z]* [^ ]* https://" "$1")" -eq 4 ] && ! grep -q "acme\|example.com" "$1" &&
    grep -q "^new boards: 4; links to saved boards: 2; links not on a board: 1$" "$1"' _ "$T/d43.out"
D43=$(cut -d" " -f1 "$T/d43-add.out")
searches every "$D43" off >"$T/d43-off.out" 2>&1
searches due >"$T/d43-due.out" 2>&1
searches list >"$T/d43-list.out" 2>&1
check "every off: the row is never due and listed as off; a number turns it back on" sh -c '
    grep -q "^1 searches off$" "$1" && ! grep -q "^$4 Acme " "$2" && grep -q "^$4 Acme .*| off since " "$3" &&
    "$5" -I "$6/searches.py" every "$4" 7 --env "$7" >/dev/null && "$5" -I "$6/searches.py" due --env "$7" | grep -q "^$4 Acme "' \
    _ "$T/d43-off.out" "$T/d43-due.out" "$T/d43-list.out" "$D43" "$PY" "$S" "$ENVF"
"$PY" -I "$S/init_career_folder.py" "$T/d43-home" "Jane Doe" >"$T/d43-init.out" 2>&1
check "init: the three study-note files, empty, and INTERVIEW_LESSONS_DIR in job-search.env" sh -c '
    for f in technical screening roadmap; do [ -f "$1/career-records/interview-lessons/$f.md" ] &&
        [ ! -s "$1/career-records/interview-lessons/$f.md" ] || exit 1; done &&
    grep -q "^INTERVIEW_LESSONS_DIR=career-records/interview-lessons$" "$1/job-search.env"' _ "$T/d43-home"
H38=$H
mkhome "$T/h41" old
use "$T/h41"
"$PY" -I - "$H/apply/targets.json" <<'PYEOF2'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
data["companies"].append({"name": "Lambda Co", "verdict": "allow", "jobs": [
    {"id": f"L{n}", "title": f"Lead Java Engineer {n}", "url": f"https://example.com/lambda/{n}", "status": "found",
     "outcome": ""} for n in range(1, 6)]})
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF2
"$PY" -I "$S/choices.py" set LONG_SHOTS_PER_DAY=2 --env "$ENVF" >/dev/null 2>&1
LS='"gaps": [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "staff role"}], "requirements": []'
cat >"$T/journal41.jsonl" <<EOF
{"type": "started", "agentId": "l1", "label": "prep-jobs:Lambda Co"}
{"type": "result", "agentId": "l1", "result": {"jobs": [{"id": "L1", "action": "apply", "read": "full", "title": "Lead Java Engineer 1", $LS}, {"id": "L2", "action": "apply", "read": "full", "title": "Lead Java Engineer 2", $LS}, {"id": "L3", "action": "apply", "read": "full", "title": "Lead Java Engineer 3", $LS}, {"id": "L4", "action": "skip", "grade": "unread", "reason": "unread", "read": "summary", "title": "Lead Java Engineer 4", $LS}, {"id": "L5", "action": "apply", "read": "full", "title": "Lead Java Engineer 5", "gaps": [{"kind": "stack", "what": "Go"}, {"kind": "domain", "what": "payments", "closest": "none"}], "requirements": []}]}}
EOF
track sync "$T/journal41.jsonl" >"$T/sync41.out" 2>&1
check "long-shots 0.51.0: at most LONG_SHOTS_PER_DAY in the queue, the rest wait; a weak fit at WEAK_PER_DAY=0 is a skip; an unread job stays found" sh -c '
    [ "$(grep -c "^L[1235] | Lambda Co" "$1")" -eq 2 ] && grep -q "^long-shot fits waiting for a later day (LONG_SHOTS_PER_DAY): 1$" "$1" &&
    ! grep -q "^L[45] | Lambda Co" "$1" &&
    "$2" -I "$3/dq.py" "$4" "next(j for c in R[\"companies\"] for j in c[\"jobs\"] if j[\"id\"] == \"L4\")[\"status\"] == \"found\"" &&
    "$2" -I "$3/dq.py" "$4" "next(j for c in R[\"companies\"] for j in c[\"jobs\"] if j[\"id\"] == \"L4\").get(\"unread\")" &&
    "$2" -I "$3/dq.py" "$4" "next(j for c in R[\"companies\"] for j in c[\"jobs\"] if j[\"id\"] == \"L5\")[\"prep\"][\"grade\"] == \"weak\""' \
    _ "$T/sync41.out" "$PY" "$T" "$H/apply/targets.json"
track set L1 submitted "sent in the test" >/dev/null 2>&1
"$PY" -I "$S/feedback.py" add J1 rejection not_fit="payments domain" --env "$ENVF" >"$T/fb1.out" 2>&1
"$PY" -I "$S/feedback.py" silent --days 0 --add --env "$ENVF" >"$T/fb2.out" 2>&1
"$PY" -I "$S/feedback.py" clues --env "$ENVF" >"$T/fb3.out" 2>&1
check "feedback: a reply line per job, silence after the days given, clues by role type and variant" sh -c '
    grep -q "^feedback J1: rejection (senior-ic" "$1" && grep -q "^L1 | Lambda Co | Lead Java Engineer 1 |" "$2" &&
    grep -q "^- senior-ic: 0 / 1 / 0$" "$3" && grep -q "^- team-tech-lead: 0 / 0 / 1$" "$3" &&
    grep -q "payments domain$" "$3"' _ "$T/fb1.out" "$T/fb2.out" "$H/apply/fit-clues.md"
cat >>"$H/apply/reply-feedback.jsonl" <<'EOF'
{"date": "2026-11-10", "job": "F1", "outcome": "rejection", "score": 66, "grade": "normal"}
{"date": "2026-11-10", "job": "F2", "outcome": "rejection", "score": 67, "grade": "normal"}
{"date": "2026-11-10", "job": "F3", "outcome": "silence", "score": 68, "grade": "normal"}
{"date": "2026-11-10", "job": "F4", "outcome": "rejection", "score": 65, "grade": "normal"}
{"date": "2026-11-10", "job": "F5", "outcome": "rejection", "score": 69, "grade": "normal"}
EOF
check "feedback analyse: replies by score band; a normal band with 5 replies and no invitation proposes a higher normal" sh -c '
    "$1" -I "$2/feedback.py" analyse --env "$3" | grep -q "^proposal: raise normal from 65 to 70: 5 replies at 65-69, no invitation$"' \
    _ "$PY" "$S" "$ENVF"

# --- 0.42.0: the dashboard review: page date logic, list fields as text, check lines, one row per site -------------
mkhome "$T/h42" flat
use "$T/h42"
cat >"$T/mk42.py" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
now = datetime.datetime.now().replace(microsecond=0)
job = lambda i, company, title, status, **more: dict(  # noqa: E731
    {"id": i, "company": company, "title": title, "url": f"https://example.com/{i.lower()}", "status": status,
     "note": ""}, **more)
jobs = [
    job("K1", "Acme Corp", "Staff Engineer", "submitted", applied=day(-20)),
    job("K2", "Acme Corp", "Staff Engineer (m/f/d)", "submitted", applied=day(-1)),
    job("K3", "Kappa Co", "Developer", "needs-jane", note="hand score 68"),
    job("K4", "Lambda Co", "Engineer", "to-apply", grade="long-shot"),
    job("K5", "Mu Ltd", "Analyst", "found", unread=day(-1)),
    job("K6", "Nu Inc", "Lead", "submitted", applied=day(-3),
        todo=[{"kind": "todo", "text": "Claude: score with the weighted fit check", "since": day(-1)}]),
    job("K7", "Xi AG", "Architect", "submitted", applied=day(-30)),
    job("K8", "Omicron SA", "Manager", "submitted", applied=day(-4)),
    job("K9", "Pi Co", "Tester", "submitted", applied=day(-4)),
    job("K10", "Rho Srl", "Developer", "submitted", applied=day(-4)),
    job("K11", "Sigma Co", "Engineer", "account-needed"),
    job("K13", "Tau Ltd", "Engineer", "needs-person",
        todo=[{"kind": "todo", "text": "send the references", "due": day(5), "since": day(-1)}]),
]
pipeline = {
    "K7": {"stage": "approved", "steps": [{"date": day(-12), "name": "Screening call", "done": day(-12)}]},
    "K8": {"stage": "approved", "steps": [{"date": day(3), "name": "Performance chat"}]},
    "K9": {"stage": "pending", "steps": [{"date": day(2), "due": day(2), "name": "Online test"}]},
    "K10": {"stage": "approved", "steps": [{"name": "Phone call (to be proposed)"}]},
}
site = lambda i, status, checked, **more: dict(  # noqa: E731
    {"id": i, "name": i, "kind": "site", "status": status, "checked": checked.isoformat(), "note": "",
     "jobs": []}, **more)
logins = [site("LinkedIn", "signed-in", now - datetime.timedelta(days=5), jobs=["K14"]),
          site("Workday · Acme", "needs-sign-in", now, fix="sign in again"),
          site("LinkedIn Easy Apply", "needs-sign-in", now - datetime.timedelta(hours=2), jobs=["K11"],
               link="https://www.linkedin.com/jobs/"),
          site("linkedin", "needs-sign-in", now - datetime.timedelta(hours=1), jobs=["K12"]),
          site("DataCo", "signed-in", now, link="https://www.linkedin.com/jobs/view/1")]
for name, data in (("targets", {"jobs": jobs}), ("pipeline", pipeline), ("logins", {"logins": logins})):
    with open(f"{home}/apply/{name}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
with open(f"{home}/apply/usage-log.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps({"step": "run", "result": "started",
                        "time": (now - datetime.timedelta(hours=10)).isoformat()}) + "\n")
with open(f"{home}/apply/dashboard-uploads.json", "w", encoding="utf-8") as f:
    json.dump({"at": now.isoformat(), "files": {"index.json": "0" * 64}}, f)
PYEOF
"$PY" -I "$T/mk42.py" "$H"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/export_dashboard.py" "$T/d42" --env "$ENVF" >"$T/d42.out" 2>&1
"$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/d42c.out" 2>&1
check "export 0.42: the same employer and role sent twice is a check line (records.py dupes) and a flag on the later row" sh -c '
    grep -q "^check: dupes: the same employer and role twice: K1 and K2 Acme Corp" "$1" &&
    "$2" -I "$3/dq.py" "$4/applications.json" "K[\"K2\"][\"again\"] == \"re-application of K1\" and K[\"K1\"][\"again\"] == \"\""' \
    _ "$T/d42.out" "$PY" "$T" "$T/d42"
check "export 0.42: a status the plugin does not know is a check line; its note is a Waits on you row with a check" sh -c '
    grep -q "^check: shape: tracker K3 status: .needs-jane. is not one of" "$1" &&
    grep -q "^check: waits: needs-jane with no waits_on and no to-do: .*K3" "$1" &&
    "$2" -I "$3/dq.py" "$4/actions.json" "K[\"K3:todo\"][\"text\"] == \"Waits on you: hand score 68\""' \
    _ "$T/d42.out" "$PY" "$T" "$T/d42"
check "export 0.42: Claude's own to-do, a job ready to send (with its long-shot) and an unread posting are Claude's next" \
    dq "$T/d42/actions.json" \
    'K["K6:1"]["kind"] == "queued" and "1 long-shot wait" in K["queued:send"]["text"] and K["queued:unread"]["kind"] == "queued" and not any(r["key"] == "K4:todo" or r["key"] == "K5:noowner" for r in R)'
check "export 0.42: whole words only: \"Performance chat\" is no task row; a step with no date is proposed" sh -c '
    "$1" -I "$2/dq.py" "$3/actions.json" "not any(\"Performance chat\" in r[\"text\"] for r in R)" &&
    "$1" -I "$2/dq.py" "$3/steps.json" "K[\"K10#1\"][\"state\"] == \"proposed\""' _ "$PY" "$T" "$T/d42"
check "export 0.42: a pending job's PIPELINE steps are rows; Moving forward idle 7 days is a check line" sh -c '
    "$1" -I "$2/dq.py" "$3/steps.json" "K[\"K9#1\"][\"state\"] == \"upcoming\"" &&
    grep -q "^check: moving forward, nothing since .*: K7 Xi AG" "$4"' _ "$PY" "$T" "$T/d42" "$T/d42.out"
check "export 0.42: one row per job board, the plainest name kept, the latest check's state, all its jobs; no job waiting is no need" sh -c '
    "$1" -I "$2/dq.py" "$3/logins.json" "len(R) == 3 and K[\"LinkedIn\"][\"jobs\"] == 3 and K[\"LinkedIn\"][\"status\"] == \"needs-sign-in\" and K[\"LinkedIn\"][\"needs\"] == \"yes\" and K[\"DataCo\"][\"needs\"] == \"\" and not any(r[\"needs\"] for r in R if r[\"id\"].startswith(\"Workday\"))" &&
    grep -q "^check: one site, 3 login rows: LinkedIn, LinkedIn Easy Apply, linkedin -> keep LinkedIn in LOGINS with the latest check (needs-sign-in" "$4" &&
    grep -q "^check: a site.s link is a job board.s page: DataCo" "$4"' _ "$PY" "$T" "$T/d42" "$T/d42.out"
check "export 0.42: a run with no end for hours reads no end recorded; --check says the page is behind" sh -c '
    "$1" -I "$2/dq.py" "$3/index.json" "\"no end recorded\" in K[\"meta:run\"][\"label\"] and K[\"meta:calendar_color\"][\"label\"] == \"3\"" &&
    head -n 1 "$4" | grep -q "^check: the page is behind the records: index.json"' _ "$PY" "$T" "$T/d42" "$T/d42c.out"
check "export 0.42: a to-do with a due date is a task on a deadline" dq "$T/d42/actions.json" 'K["K13:1"]["kind"] == "task"'
# 0.42.1: the export time alone is no change: an upload recorded with another export time, then --check and a new
# export find nothing behind.
"$PY" -I - "$T/d42/index.json" <<'PYEOF'
import json
import sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
for r in rows:
    if r.get("key") == "meta:generated":
        r["label"] = "2000-01-01 00:00"
json.dump(rows, open(sys.argv[1], "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
PYEOF
"$PY" -I "$S/export_dashboard.py" --uploaded "$T/d42" all --env "$ENVF" >/dev/null 2>&1 || echo "setup failed: --uploaded" >&2
"$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/d42c2.out" 2>&1 || echo "setup failed: --check" >&2
"$PY" -I "$S/export_dashboard.py" "$T/d42b" --env "$ENVF" >"$T/d42b.out" 2>&1 || echo "setup failed: export" >&2
check "export 0.42.1: after --uploaded all, another export time is not behind and nothing is to upload" sh -c '
    ! grep -q "page is behind" "$1" && grep -q "^upload: none$" "$2" && grep -q "^unchanged: index.json" "$2"' _ "$T/d42c2.out" "$T/d42b.out"
cat >"$T/run42.py" <<'PYEOF'
import json
import sys
rows = {"alone": [("2026-11-16T22:25:00", "started"), ("2026-11-16T22:57:00", "ok"), ("2026-11-18T01:34:00", "ok")],
        "night": [("2026-11-16T22:25:00", "started"), ("2026-11-17T01:34:00", "ok")]}[sys.argv[2]]
with open(sys.argv[1], "w", encoding="utf-8") as f:
    for t, r in rows:
        f.write(json.dumps({"step": "run", "time": t, "result": r}))
        f.write(chr(10))
PYEOF
"$PY" -I "$T/run42.py" "$H/apply/usage-log.jsonl" alone
"$PY" -I "$S/export_dashboard.py" "$T/d42a" --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$T/run42.py" "$H/apply/usage-log.jsonl" night
"$PY" -I "$S/export_dashboard.py" "$T/d42b" --env "$ENVF" >/dev/null 2>&1
check "export 0.42: an end alone reads no start recorded; a run past midnight keeps its end date" sh -c '
    "$1" -I "$2/dq.py" "$3/index.json" "K[\"meta:run\"][\"label\"].startswith(\"Last run ended 2026-11-18 01:34: finished; no start recorded.\")" &&
    "$1" -I "$2/dq.py" "$4/index.json" "K[\"meta:run\"][\"label\"].startswith(\"Last run 2026-11-16 22:25 to 2026-11-17 01:34: finished.\")"' \
    _ "$PY" "$T" "$T/d42a" "$T/d42b"
cat >"$H/apply/questions.json" <<'QEOF'
{"questions": {"job-k1-old": {"kind": "job", "status": "done", "asked": "2026-11-15", "text": "An older done question",
  "jobs": ["K1"], "note": "Done.", "noted_at": "2099-01-01T00:00:00.000Z"}}}
QEOF
mkdir -p "$T/q42"
questions build "$T/q42" >/dev/null 2>&1
check "questions build 0.42: an older done status is shown under Done" dq "$T/q42/questions/job-k1-old.json" 'R["done"] is True and R["open"] is False'
check "questions build 0.42: with no round recorded, the last answer's time comes from the questions" dq "$T/q42/status/run.json" \
    'R["recorded_at"] == "2099-01-01T00:00:00.000Z"'
check "pay mask 0.42: whole words; \"Moderate\" and \"Corporate\" stay, a salary line is masked" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); from trackerlib import no_pay
assert no_pay("Moderate English, Corporate rate") == "Moderate English, Corporate rate", no_pay("Moderate English, Corporate rate")
assert no_pay("salary 70k") == "[private]"' "$S"
check "choices 0.42: EMAILED_CODES and OPTIONAL_FIELDS default off; bad values refused; show names essays" sh -c '
    "$1" -I "$2/choices.py" show --env "$3" | grep -q "^EMAILED_CODES=off  (default)" &&
    "$1" -I "$2/choices.py" show --env "$3" | grep -q "^OPTIONAL_FIELDS=off  (default)" &&
    "$1" -I "$2/choices.py" show --env "$3" | grep -q "^essays: ask" &&
    ! "$1" -I "$2/choices.py" set EMAILED_CODES=maybe --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$2/choices.py" set EMAILED_CODES=on OPTIONAL_FIELDS=fill --env "$3" >/dev/null &&
    "$1" -I "$2/track.py" brief K4 --env "$3" | head -n 1 | grep -q "^filling: LETTERS=asked EMAILED_CODES=on OPTIONAL_FIELDS=fill first_name=Jane$"' \
    _ "$PY" "$S" "$ENVF"
cat >"$T/ecb.xml" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">
<Cube><Cube time="2026-11-19"><Cube currency="USD" rate="1.0812"/><Cube currency="GBP" rate="0.8400"/></Cube></Cube>
</gesmes:Envelope>
EOF
check "fx: the ECB rate of the saved day, rounded up, with the line naming ECB and the date; a missing rate exits 1" sh -c '
    [ "$("$1" -I "$2/fx.py" 60000 EUR USD --per year --rates "$3")" = \
      "60000 EUR a year = 64872 USD; typed: 65000 USD (ECB 1.0812, 2026-11-19)" ] &&
    [ "$("$1" -I "$2/fx.py" 64872 usd eur --per year --rates "$3")" = \
      "64872 USD a year = 60000 EUR; typed: 60000 EUR (ECB 0.9249, 2026-11-19)" ] &&
    ! "$1" -I "$2/fx.py" 100 EUR JPY --per month --rates "$3" 2>/dev/null' _ "$PY" "$S" "$T/ecb.xml"
if command -v node >/dev/null 2>&1; then
    # The page's own calculations, with the runtime's shapes: list fields as JSON text, numbers as numbers, and a
    # fixed "today". Seen 19 Nov: list fields as text emptied Do now, Sessions and Hiring steps.
    cat >"$T/page42.js" <<'EOF'
const fs = require('fs')
const html = fs.readFileSync(process.argv[2], 'utf8')
const js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'))
const pad = (n) => String(n).padStart(2, '0')
const fmt = (f) => (d) => f === '%H:%M' ? pad(d.getHours()) + ':' + pad(d.getMinutes())
  : d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate())
const calcs = {}
global.window = global
global.d3 = { timeFormat: fmt, timeDay: { offset: (d, n) => new Date(d.getTime() + n * 864e5) } }
global.dash = { calc: (id, o) => { calcs[id] = o }, loader () {}, draw () {}, setParams () {}, setLink () {}, onData () {},
                data: () => ({ status: 'loading', data: [] }) }
global.document = { querySelectorAll: () => [], getElementById: () => null }
global.location = { hash: '' }
new Function(js)()
window.jaToday = () => '2026-11-19'
const apps = [{ id: 'A1', company: 'Acme', role: 'Engineer', stage: 'Moving forward' },
              { id: 'A2', company: 'Acme', role: 'Lead', stage: 'Moving forward' }]
const steps = calcs.steps_view.fn([
  { key: 'A1#1', app: 'A1', step: 'Call', date: '2026-11-18', due: '', state: 'upcoming', also: '["A2"]' },
  { key: 'A1#2', app: 'A1', step: 'Test', date: '2026-11-20', due: '2026-11-25', state: 'upcoming', also: '[]' },
  { key: 'A1#3', app: 'A1', step: 'Phone', date: '', due: '', state: 'proposed', also: '' }], apps)
const k = Object.fromEntries(steps.map((r) => [r.key, r]))
const doNow = calcs.do_now.fn([
  { key: 'x1', app: 'A1', kind: 'task', due: '2026-11-19', text: 'test' },
  { key: 'x2', app: 'A1', kind: 'todo', due: '2026-11-18', text: 'reply' },
  { key: 'x3', app: '', apps: '["A1","A2"]', kind: 'queued', due: '', text: 'two ready' }], apps, [])
const d = Object.fromEntries(doNow.map((r) => [r.key, r]))
const counts = Object.fromEntries(calcs.do_counts.fn(doNow).map((r) => [r.kind, r.n]))
const cal = calcs.calendar_jobs.fn([
  { id: 'c1', start: '2099-01-01T10:00:00', end: '2099-01-01T11:00:00', all_day: false, title: 'Job search · Acme call', color: '', where: '', meet: 'https://meet.example.com/a', link: 'https://cal.example.com/1', job: '' },
  { id: 'c2', start: '2099-01-02T10:00:00', end: '2099-01-02T11:00:00', all_day: false, title: 'Beta call', color: '3', where: 'https://zoom.example.com/b', meet: '', link: 'https://cal.example.com/2', job: '' }],
  apps, [{ key: 'meta:calendar_color', label: '3' }, { key: 'meta:calendar_prefix', label: 'Job search ·' }])
const sess = calcs.sessions_view.fn([{ id: 's1', rank: 1, state: 'you', title: 'Prep', apps: '["A2"]', link: 'https://claude.ai/x' }], apps)
console.log([k['A1#1'].state, k['A1#1'].company, k['A1#2'].when, k['A1#2'].state, k['A1#3'].state,
             d.x1.kind, d.x2.kind, d.x3.for, doNow[0].key, counts.urgent, counts.late, sess[0].jobs, sess[0].link,
             cal.map((e) => e.title + '/' + e.where + '/' + e.link).join(';')].join(' | '))
EOF
    node "$T/page42.js" "$S/../templates/dashboard/index.html" >"$T/page42.out" 2>&1
    # The expected line holds a middle dot and an en dash: written by a heredoc, never passed in argv.
    cat >"$T/page42.want" <<'EOF'
Past | Acme: Engineer; Lead | 2026-11-20 · due 2026-11-25 | Upcoming | Proposed, no date yet | urgent | late | Acme – Engineer; Acme – Lead | x1 | 1 | 1 | Acme – Lead | https://claude.ai/x | Acme call/Video call/https://meet.example.com/a;Beta call/Video call/https://zoom.example.com/b
EOF
    check "page 0.42: list fields as JSON text; past, proposed and due worked out for today; counts from the rows" \
        diff --strip-trailing-cr "$T/page42.want" "$T/page42.out"
else
    echo "SKIP page 0.42 date logic: no node"
fi
# 0.44.0: a sign-in at the employer's own site, one login row per site, discussed and dropped questions, one --check
# for both pages, repeat_of. The middle dot of "Workday · Beta" is written by the heredoc's escape, never in argv.
mkhome "$T/h44" flat
use "$T/h44"
cat >"$T/mk44.py" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
now = datetime.datetime.now().replace(microsecond=0)
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
job = lambda i, company, title, status, **more: dict(  # noqa: E731
    {"id": i, "company": company, "title": title, "url": f"https://www.linkedin.com/jobs/view/{i[1:]}0000/",
     "status": status, "note": ""}, **more)
jobs = [
    job("A1", "Acme Corp", "Backend Engineer", "found", platform="LinkedIn"),
    job("A2", "Beta Ltd", "Platform Engineer", "found", platform="LinkedIn Easy Apply"),
    job("A3", "Gamma Co", "Data Engineer", "skipped"),
    job("A4", "Delta Co", "Engineer", "skipped"),
    job("A5", "Kappa Co", "Staff Engineer", "submitted", applied=day(-20)),
    job("A6", "Kappa Co", "Staff Engineer", "submitted", applied=day(-1)),
    job("A7", "Mu Co", "Engineer", "account-needed", platform="linkedin"),
    job("A8", "Nu Co", "Engineer", "account-needed", platform="linkedin",
        todo=[{"kind": "click", "text": "sign in", "login": "linkedin", "since": day(-1)}]),
    job("A9", "Xi Co", "Engineer", "to-apply", platform="linkedin"),
    job("A10", "Omicron Co", "Engineer", "account-needed", platform="Indeed Apply"),
    job("A11", "Pi Co", "Engineer", "account-needed", platform="indeed apply"),
]
site = lambda i, status, checked, note, **more: dict(  # noqa: E731
    {"id": i, "name": i, "kind": "site", "status": status, "checked": checked.isoformat(), "note": note,
     "jobs": []}, **more)
logins = [site("LinkedIn", "signed-in", now - datetime.timedelta(days=5), "signed in"),
          site("linkedin", "needs-sign-in", now, "an application waits on this site's sign-in or account",
               jobs=["A7"]),
          site("Workday · Beta", "needs-sign-in", now - datetime.timedelta(days=7), "Sign in on Beta's Workday")]
questions = {"_about": "made up", "handled": {"at": "", "summary": "0 recorded, 2 to discuss"}, "questions": {
    "job-a3-why-gamma": {"kind": "job", "text": "Why Gamma?", "status": "open", "asked": day(-3), "jobs": ["A3"],
                         "discuss": day(-2)},
    "job-a4-why-delta": {"kind": "job", "text": "Why Delta?", "status": "open", "asked": day(-3), "jobs": ["A4"]}}}
for name, data in (("targets", {"jobs": jobs}), ("logins", {"logins": logins}), ("questions", questions)):
    with open(f"{home}/apply/{name}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
PYEOF
"$PY" -I "$T/mk44.py" "$H"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/export_dashboard.py" "$T/d44" --env "$ENVF" >"$T/d44.out" 2>&1
"$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/d44c.out" 2>&1
check "export 0.44: a board row sync made never overrides a checked sign-in: the merged row is signed in" \
    dq "$T/d44/logins.json" 'K["LinkedIn"]["status"] == "signed-in"'
check "export 0.44: an account at no named site and a sign-in to-do naming a board are check lines; Claude finds the site" sh -c '
    grep -q "^check: waits: account-needed with no site named: A7 " "$1" &&
    grep -q "^check: waits: a wait or sign-in to-do names a job board.*A8 (linkedin)" "$1" &&
    "$2" -I "$3/dq.py" "$4/actions.json" "K[\"queued:nosite\"][\"text\"].startswith(\"1 application waits on an account\") and \"A7:signin\" not in K"' \
    _ "$T/d44.out" "$PY" "$T" "$T/d44"
check "export 0.44: --check names a Questions page with no build record" grep -q "^check: the Questions page has no build record" "$T/d44c.out"
questions build "$T/q44" >"$T/q44.out" 2>&1
check "build 0.44: a discussed question whose job ended stays open, with what happened" \
    dq "$T/q44/questions/job-a3-why-gamma.json" 'R["open"] and R["note"].startswith("Gamma Co") and R["note"].endswith("was skipped: still needed?")'
check "build 0.44: an undiscussed one is dropped with a note and shown under Done" \
    dq "$T/q44/questions/job-a4-why-delta.json" 'R["done"] and not R["open"] and R["note"].startswith("Dropped: Delta Co") and R["note"].endswith("was skipped; nothing to answer now.")'
check "build 0.44: \"to discuss\" is counted now, not copied from the last record" \
    dq "$T/q44/status/run.json" 'R["summary"] == "0 recorded, 1 to discuss"'
questions build --check >"$T/q44c1.out" 2>&1
questions note job-a3-why-gamma "Asked again in the chat." >"$T/q44n.out" 2>&1
questions build --check >"$T/q44c2.out" 2>&1
"$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/d44c2.out" 2>&1
check "build 0.44: --check is up to date after a build; a note makes the page behind, in export --check too" sh -c '
    grep -q "^the Questions page is up to date$" "$1" && grep -q "^the Questions page is behind the records: 1 file(s)" "$2" &&
    grep -q "^check: the Questions page is behind the records: 1 file(s)" "$3" && grep -q "^pages behind: refresh both" "$4"' \
    _ "$T/q44c1.out" "$T/q44c2.out" "$T/d44c2.out" "$T/q44n.out"
questions add job "Which of these two?" job=A1 detail="https://example.com/p/1 or https://example.com/p/2" >"$T/q44a1.out" 2>&1
echo "exit $?" >>"$T/q44a1.out"
questions add job "Which of these two?" job=A1 detail="https://example.com/p/1 or https://example.com/p/2" --one-job >"$T/q44a2.out" 2>&1
check "questions 0.44: several links with one job are refused; --one-job lets them through" sh -c '
    grep -q "2 links and one job: name every job" "$1" && grep -q "^exit 1$" "$1" && grep -q "^job-a1-which-of-these-two -> A1$" "$2"' \
    _ "$T/q44a1.out" "$T/q44a2.out"
printf 'I build payment systems that stay up.\n' >"$T/q44-answer.md"
questions answer job-a1-which-of-these-two --file "$T/q44-answer.md" >"$T/q44ans.out" 2>&1
check "questions 0.44: answer --file records the text of the file" sh -c '
    grep -q "^job-a1-which-of-these-two: recorded" "$1" && grep -q "I build payment systems that stay up." "$2"' \
    _ "$T/q44ans.out" "$H/apply/targets.json"
track wait A1 account-needed "create the candidate account" >"$T/w44a.out" 2>&1
echo "exit $?" >>"$T/w44a.out"
track wait A1 account-needed "create the candidate account" login="Acme careers" >"$T/w44b.out" 2>&1
track wait A2 account-needed "sign in to LinkedIn" >"$T/w44c.out" 2>&1
"$PY" -I "$S/logins.py" sync --env "$ENVF" >"$T/l44.out" 2>&1
check "wait 0.44: a job found on a board needs login= for its site; with it, sync files the job under that site" sh -c '
    grep -q "account-needed needs login=<site>" "$1" && grep -q "^exit 1$" "$1" && grep -q "^pages behind: refresh both" "$2" &&
    "$3" -I "$4/dq.py" "$5" "[r for r in R[\"logins\"] if r[\"id\"] == \"Acme careers\"][0][\"jobs\"] == [\"A1\"]"' \
    _ "$T/w44a.out" "$T/w44b.out" "$PY" "$T" "$H/apply/logins.json"
check "logins 0.44: an Easy Apply job waits under the board's row; the empty row sync made goes; no second board row" \
    dq "$H/apply/logins.json" '[r["jobs"] for r in R["logins"] if r["id"] == "LinkedIn"] == [["A2"]] and not any(r["id"] in ("linkedin", "LinkedIn Easy Apply") for r in R["logins"])'
check "logins 0.44: two spellings of one board with no row yet make one row" \
    dq "$H/apply/logins.json" '[sorted(r["jobs"]) for r in R["logins"] if "indeed" in r["id"].lower()] == [["A10", "A11"]]'
"$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/needs44.out" 2>&1
check "check_setup 0.44: a planned job whose site is not named asks for no sign-in" sh -c '
    ! grep -q "^sign in to :" "$1" && ! grep -q "Traceback" "$1"' _ "$T/needs44.out"
questions add job "Which one?" job=A2 detail="https://example.com/p/1 and https://example.com/p/1/." >"$T/q44a3.out" 2>&1
check "questions 0.44: one posting written twice is one link" grep -q "^job-a2-which-one -> A2$" "$T/q44a3.out"
check "logins 0.44: a hand-set row no job waits on says so; its old note is in its history; its state stays" \
    dq "$H/apply/logins.json" 'any(r["id"].startswith("Workday") and r["status"] == "needs-sign-in" and r["note"].startswith("no application waits on it (since ") and r["history"][-1]["note"] == "Sign in on Beta'"'"'s Workday" for r in R["logins"])'
track set A6 submitted "" repeat_of=A5 >"$T/r44.out" 2>&1
"$PY" -I "$S/export_dashboard.py" "$T/d44b" --env "$ENVF" >"$T/d44b.out" 2>&1
check "export 0.44: the same role twice is a check line until the later job names the earlier; the flag stays" sh -c '
    grep -q "^check: dupes: the same employer and role twice: A5 and A6 Kappa Co.*repeat_of=A5$" "$1" &&
    ! grep -q "the same employer and role twice" "$2" &&
    "$3" -I "$4/dq.py" "$5/applications.json" "K[\"A6\"][\"again\"] == \"re-application of A5\""' \
    _ "$T/d44.out" "$T/d44b.out" "$PY" "$T" "$T/d44b"
mkhome "$T/h44o" old
use "$T/h44o"
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for n, name in ((7, "Acme Defence Systems"), (8, "Acme Defence Systems GmbH")):
    data["companies"].append({"name": name, "verdict": "allow", "jobs": [
        {"id": f"L4{n}", "title": "Engineer", "url": f"https://example.com/l4{n}", "status": "found", "outcome": ""}]})
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
cat >"$T/journal44.jsonl" <<'EOF'
{"type": "started", "agentId": "c1", "label": "excl-screen:Acme"}
{"type": "result", "agentId": "c1", "result": {"verdict": "exclude", "hits": [{"criterion": "A", "finding": "made up"}], "ties": []}}
{"type": "started", "agentId": "c2", "label": "excl-screen:Acme Defence Systems"}
{"type": "result", "agentId": "c2", "result": {"verdict": "exclude", "hits": [{"criterion": "A", "finding": "made up"}], "ties": []}}
EOF
track sync "$T/journal44.jsonl" >"$T/s44.out" 2>&1
check "sync 0.44: a result labelled with another employer's shorter name is never taken" \
    "$PY" -I "$T/q.py" "$H/apply/targets.json" companies.0.verdict eq allow
check "sync 0.44: a 20-character name that is another employer's whole name is that employer's only" \
    dq "$H/apply/targets.json" '{c["name"]: c["verdict"] for c in R["companies"]}["Acme Defence Systems"] == "exclude" and {c["name"]: c["verdict"] for c in R["companies"]}["Acme Defence Systems GmbH"] == "allow"'
# 0.44.1: the prepared file holds only the jobs to apply to and is merged with the fit result by job id; a reply that
# names the file in a sentence; a job whose review is still due is held; a screened employer is marked, and --screen
# runs once; make_letter_pdf takes the company and role from the prepared file.
mkdir -p "$T/prep441"
cat >"$T/prep441/epsilon-1.json" <<'EOF'
{"company": "Epsilon Co", "jobs": [{"id": "E1", "title": "Tester", "apply_url": "https://example.com/e1/apply", "action": "apply", "platform": "Greenhouse", "variant": "", "salary": 0, "setup": "remote", "cv_pdf": "", "letter_pdf": "", "letter_txt": "", "answers": [{"question": "Notice period", "answer": "1 month"}], "needs": [], "notes": "", "review": "done"}]}
EOF
cat >"$T/prep441/gamma-2.json" <<'EOF'
{"company": "Gamma Inc", "jobs": [{"id": "J3", "title": "Designer", "apply_url": "https://example.com/j3/apply", "action": "apply", "platform": "Ashby", "variant": "", "salary": 0, "setup": "remote", "cv_pdf": "", "letter_pdf": "", "letter_txt": "", "answers": [], "needs": [], "notes": "", "review": "due"}]}
EOF
"$PY" -I - "$T/journal441.jsonl" "$T/prep441" <<'PYEOF'
import json
import sys
journal, folder = sys.argv[1], sys.argv[2].replace("\\", "/")
fit = lambda i, t: {"jobs": [{"id": i, "title": t, "action": "apply", "read": "full", "gaps": [], "reason": "fits",  # noqa: E731
                              "requirements": [{"text": "Testing", "place": "title", "level": "hands_on"}]}]}
rows = [("s1", "excl-screen:Epsilon Co", {"verdict": "allow", "hits": [], "ties": [], "checks": []}),
        ("f1", "prep-fit:Epsilon Co", fit("E1", "Tester")),
        ("v1", "excl-verify:Epsilon Co", {"verdict": "allow", "hits": [], "ties": [], "checks": []}),
        ("p1", "prep-jobs:Epsilon Co", f"Wrote and/or saved {folder}/epsilon-1.json"),
        ("f2", "prep-fit:Gamma Inc", fit("J3", "Designer")),
        ("p2", "prep-jobs:Gamma Inc", f"`{folder}/gamma-2.json`")]
with open(journal, "w", encoding="utf-8") as f:
    for agent, label, result in rows:
        f.write(json.dumps({"type": "started", "agentId": agent, "label": label}) + "\n")
        f.write(json.dumps({"type": "result", "agentId": agent, "result": result}) + "\n")
PYEOF
track sync "$T/journal441.jsonl" >"$T/s441.out" 2>&1
check "sync 0.44.1: a prepared file named in a sentence is read, merged with the fit result by job id" \
    dq "$H/apply/targets.json" '[(j["prep"]["answers"][0]["answer"], j["prep"]["requirements"][0]["text"], j["status"]) for c in R["companies"] if c["name"] == "Epsilon Co" for j in c["jobs"]] == [("1 month", "Testing", "pending")]'
check "sync 0.44.1: a job whose review is still due is held: no prep, still found, marked unreviewed" \
    dq "$H/apply/targets.json" '[(j["status"], "prep" in j, bool(j.get("unreviewed"))) for c in R["companies"] if c["name"] == "Gamma Inc" for j in c["jobs"]] == [("found", False, True)]'
check "sync 0.44.1: an employer whose full check completed is marked screened today" \
    dq "$H/apply/targets.json" '[c.get("screened") for c in R["companies"] if c["name"] == "Epsilon Co"] == [__import__("datetime").date.today().isoformat()]'
CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" --screen "Epsilon Co" --screen "Gamma Inc" --out "$T/scr441" --env "$ENVF" >"$T/scr441.out" 2>&1
check "workflow_args 0.44.1: --screen runs once per employer: a screened one is named, another is screen-only" sh -c '
    grep -q "^screened on .*: Epsilon Co$" "$1" &&
    "$2" -I "$3/dq.py" "$4/args.json" "[(c[\"name\"], c.get(\"screen\"), c.get(\"screen_only\")) for c in R[\"companies\"]] == [(\"Gamma Inc\", True, True)]"' \
    _ "$T/scr441.out" "$PY" "$T" "$T/scr441"
"$PY" -I "$S/make_letter_pdf.py" --job-file "$T/prep441/epsilon-1.json" --job NOPE --body "$T/none.txt" --env "$ENVF" >"$T/ml441a.out" 2>&1
"$PY" -I "$S/make_letter_pdf.py" --job-file "$T/prep441/epsilon-1.json" --job E1 --company Acme --body "$T/none.txt" --env "$ENVF" >"$T/ml441b.out" 2>&1
printf '[]' >"$T/prep441/list.json"
"$PY" -I "$S/make_letter_pdf.py" --job-file "$T/prep441/list.json" --job E1 --body "$T/none.txt" --env "$ENVF" >"$T/ml441c.out" 2>&1
check "make_letter_pdf 0.44.1: --job-file finds the job by id, refuses another shape, never goes with --company" sh -c '
    grep -q "no job .NOPE." "$1" && grep -q "together, without --company and --role" "$2" &&
    grep -q "not a prepared-jobs file" "$3"' _ "$T/ml441a.out" "$T/ml441b.out" "$T/ml441c.out"
check "workflow 0.44.1: whole names in labels, one file per company, the employer check before a first hiring step" sh -c '
    grep -q "const label = (kind, name) => kind + .:. + name$" "$1" && grep -q "findIndex(c => c.name === name) + 1" "$1" &&
    grep -q "if (c.screen_only) return" "$1" && ! grep -q "A.decided" "$1"' _ "$S/../workflows/screen-and-prepare.js"
# 0.44.2: the no-screenshot hook denies a screenshot or a zoom through Claude in Chrome, alone or in a batch, in a
# main folder (job-search.env in it or above it), and an unreadable call that names one; a click, a typed word and a
# call outside a main folder pass with no output.
"$PY" -I - "$T/hk" <<'PYEOF'
import json
import os
import sys

base = sys.argv[1]
main, sub, other = (os.path.join(base, *p) for p in (("main",), ("main", "sub"), ("other",)))
for folder in (sub, other):
    os.makedirs(folder, exist_ok=True)
open(os.path.join(main, "job-search.env"), "w").close()


def call(tool, given, cwd):
    return json.dumps({"session_id": "s1", "transcript_path": "t.jsonl", "cwd": cwd, "permission_mode": "default",
                       "hook_event_name": "PreToolUse", "tool_name": "mcp__claude-in-chrome__" + tool,
                       "tool_input": given})


cases = {"shot": call("computer", {"action": "screenshot", "tabId": 1}, main),
         "zoom": call("computer", {"action": "zoom", "region": [0, 0, 9, 9]}, sub),
         "batch": call("browser_batch", {"actions": [{"name": "computer", "input": {"action": "left_click"}},
                                                     {"name": "computer", "input": {"action": "zoom"}}]}, main),
         "broken": '{"tool_input": {"action": "screenshot"',
         "click": call("computer", {"action": "left_click", "coordinate": [1, 2]}, main),
         "typed": call("computer", {"action": "type", "text": "screenshot"}, main),
         "other": call("computer", {"action": "screenshot"}, other)}
for name, raw in cases.items():
    with open(os.path.join(base, name + ".json"), "w", encoding="utf-8") as f:
        f.write(raw)
PYEOF
for c in shot zoom batch broken click typed other; do
    "$PY" -I "$S/../hooks/no_screenshot.py" <"$T/hk/$c.json" >"$T/hk/$c.out" 2>&1
    echo "exit $?" >>"$T/hk/$c.out"
done
check "hook 0.44.2: a screenshot, a zoom below the main folder, a zoom in a batch and an unreadable call are denied" sh -c '
    for c in shot zoom batch broken; do
        grep -q "permissionDecision.: .deny" "$1/$c.out" && grep -q "^exit 0$" "$1/$c.out" || exit 1
    done' _ "$T/hk"
check "hook 0.44.2: a click, a typed word and a screenshot outside a main folder pass with no output" sh -c '
    for c in click typed other; do [ "$(cat "$1/$c.out")" = "exit 0" ] || exit 1; done' _ "$T/hk"
check "hook 0.44.2: hooks.json runs it on both browsers' computer and browser_batch, with a timeout" \
    dq "$S/../hooks/hooks.json" 'R["hooks"]["PreToolUse"][0]["matcher"] == "mcp__claude-in-chrome__computer|mcp__claude-in-chrome__browser_batch|mcp__Claude_Browser__computer|mcp__Claude_Browser__browser_batch" and R["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"] == 10 and "/hooks/no_screenshot.py" in R["hooks"]["PreToolUse"][0]["hooks"][0]["command"]'
check "rules 0.44.2: the moved parts exist and every skill points to them" sh -c '
    for f in RULES/start.md RULES/tools.md references/install.md references/choices.md references/study.md \
        references/weekly.md references/saved-searches.md; do [ -s "$1/$f" ] || exit 1; done
    grep -q "RULES/start.md" "$1/RULES.md" && grep -q "RULES/tools.md" "$1/RULES.md" &&
    grep -q "references/install.md" "$1/skills/setup/SKILL.md" && grep -q "references/choices.md" "$1/skills/setup/SKILL.md" &&
    grep -q "references/study.md" "$1/skills/prepare/SKILL.md" && grep -q "references/weekly.md" "$1/skills/search/SKILL.md" &&
    grep -q "references/saved-searches.md" "$1/skills/search/SKILL.md" && grep -q "^## Each run$" "$1/skills/coordinate/SKILL.md"' \
    _ "$S/.."
# 0.44.3: the search scope reaches the scripts (career_view.py scope; a row's place narrows; due leaves out a row
# outside it); a Remote Rocketship title with no page is that title's; an unread page with no text is named; sync
# holds an apply job the form step left out and dates only a completed check; --screen runs again after 90 days.
mkhome "$T/h443" flat
use "$T/h443"
"$PY" -I "$S/career_view.py" scope --set any_mode_places=Springfield remote_regions=EU --env "$ENVF" >"$T/sc443.out" 2>&1
"$PY" -I "$S/career_view.py" scope --set colour=red --env "$ENVF" >"$T/sc443b.out" 2>&1
echo "exit $?" >>"$T/sc443b.out"
"$PY" -I "$S/career_view.py" scope remote_regions=Asia --env "$ENVF" >"$T/sc443c.out" 2>&1
echo "exit $?" >>"$T/sc443c.out"
check "scope 0.44.3: --set prints both keys; an unknown key, or a key without --set, is refused" sh -c '
    grep -q "^any_mode_places: Springfield$" "$1" && grep -q "^remote_regions: EU$" "$1" &&
    grep -q "^scope --set takes " "$2" && grep -q "^exit 1$" "$2" &&
    grep -q "^scope alone prints the scope" "$3" && grep -q "^exit 1$" "$3"' _ "$T/sc443.out" "$T/sc443b.out" "$T/sc443c.out"
check "scope 0.44.3: --set writes the master record; an older list of places stays as locations.places" \
    dq "$H/career-records/career.json" 'R["preferences"]["locations"] == {"places": ["Rome"], "search_scope": {"any_mode_places": ["Springfield"], "remote_regions": ["EU"]}}'
searches add "LinkedIn Berlin" "engineer" source=linkedin place=Berlin mode=any >/dev/null 2>&1
searches add "LinkedIn Springfield" "engineer" source=linkedin place="Springfield, Illinois" mode=any >/dev/null 2>&1
searches add "LinkedIn EU remote" "engineer" source=linkedin place="European Union" mode=remote >/dev/null 2>&1
searches due >"$T/due443.out" 2>&1
searches due --json >"$T/due443.json" 2>&1
check "searches 0.44.3: due names a city row outside the scope and leaves it out; one inside it and a remote one stay" sh -c '
    grep -q "^outside the scope: 1 LinkedIn Berlin (Berlin): ask the person to turn it off (searches.py every 1 off) or keep it (searches.py scope-ok 1)$" "$1" &&
    grep -q "^2 LinkedIn Springfield " "$1" && grep -q "^3 LinkedIn EU remote " "$1"' _ "$T/due443.out"
check "searches 0.44.3: due --json leaves the row outside the scope out" \
    dq "$T/due443.json" '[r["site"] for r in R] == ["LinkedIn Springfield", "LinkedIn EU remote"]'
searches scope-ok 1 >"$T/sok443.out" 2>&1
searches due >"$T/due443b.out" 2>&1
searches query 3 "staff engineer, principal engineer" >"$T/q443.out" 2>&1
check "searches 0.44.3: scope-ok keeps a row outside the scope; query replaces a row's terms" sh -c '
    grep -q "^1 LinkedIn Berlin: kept outside the scope$" "$1" && grep -q "^1 LinkedIn Berlin " "$2" &&
    ! grep -q "^outside the scope" "$2" && grep -q "^3 LinkedIn EU remote: staff engineer, principal engineer$" "$3"' \
    _ "$T/sok443.out" "$T/due443b.out" "$T/q443.out"
check "collect 0.44.3: a row's place narrows the person's places; a remote search or posting keeps its own" "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome", "italy"], []
assert not c.wanted({"query": "engineer", "place": "Berlin"}, "Staff Engineer", "Berlin, Germany", [], [])
assert not c.wanted({"query": "engineer", "place": "Berlin"}, "Staff Engineer", "Berlin (Hybrid, remote 2 days)", [], [])
assert c.wanted({"query": "engineer", "place": "Rome"}, "Staff Engineer", "Rome, Lazio, Italy", [], [])
assert c.wanted({"query": "engineer", "place": "Berlin", "mode": "remote"}, "Staff Engineer", "Berlin, Germany", [], [])
assert c.wanted({"query": "engineer", "place": "Berlin"}, "Staff Engineer", "Remote, Germany", [], ["germany"])
assert c.wanted({"query": "engineer"}, "Staff Engineer", "Milan, Italy", [], [])' "$S"
searches every linkedin off >/dev/null 2>&1
mkdir -p "$T/rr443"
"$PY" -I - "$T/rr443" <<'PYEOF'
import datetime
import json
import os
import sys

src = sys.argv[1]
iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
job = {"id": 9, "roleTitle": "Java Engineer", "company": {"name": "Sigma"}, "url": "https://jobs.example.com/sigma-9",
       "locationType": "remote", "created_at": iso}
page = ('<html><script id="__NEXT_DATA__" type="application/json">'
        + json.dumps({"props": {"pageProps": {"initialJobOpenings": [job]}}}) + "</script></html>")
for name, text in (("remoterocketship-spain.status", "404"), ("remoterocketship-spain-p2.json", page),
                   ("remoterocketship-gone.status", "404"), ("remoterocketship-gone-p2.status", "404")):
    with open(os.path.join(src, name), "w", encoding="utf-8") as f:
        f.write(text)
PYEOF
searches add "Remote Rocketship Spain" "staff, java engineer" source=remoterocketship board=spain >/dev/null 2>&1
searches add "Remote Rocketship Gone" "staff, lead" source=remoterocketship board=gone >/dev/null 2>&1
track add U1 "Upsilon" "Java Engineer" "https://jobs.dover.com/upsilon/1" found_by=script:greenhouse:upsilon \
    location="Springfield, Illinois" >/dev/null 2>&1
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
for j in data["jobs"]:
    if j["id"] == "U1":
        j["unread"] = "2026-11-19"
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I "$S/collect_postings.py" --list --from "$T/rr443" --out "$T/rr443.json" --env "$ENVF" >"$T/rr443.out" 2>&1
check "collect 0.44.3: a Remote Rocketship title with no page is skipped and named; only a row with none fails" sh -c '
    grep -q "^no Remote Rocketship page: https://www.remoterocketship.com/country/spain/jobs/staff: drop that title or stack from search 4 " "$1" &&
    "$2" -I "$3/dq.py" "$4" "[(r[\"site\"], r.get(\"fails\", 0)) for r in R[\"searches\"] if r.get(\"source\") == \"remoterocketship\"] == [(\"Remote Rocketship Spain\", 0), (\"Remote Rocketship Gone\", 1)]"' \
    _ "$T/rr443.out" "$PY" "$T" "$H/apply/searches.json"
check "collect 0.44.3: an unread posting with no saved text is named with the file it waits for" \
    grep -q "^no text saved for unread U1 (https://jobs.dover.com/upsilon/1): save it from Chrome as .*/postings/U1.md (references/sites/dover.md)$" "$T/rr443.out"
mkhome "$T/h443s" old
use "$T/h443s"
track add E2 "Epsilon Co" "Tester 2" "https://example.com/e2" >/dev/null 2>&1
track add Z1 "Zeta AG" "Engineer" "https://example.com/z1" >/dev/null 2>&1
mkdir -p "$T/prep443"
"$PY" -I - "$T/journal443.jsonl" "$T/prep443" "$S" "$ENVF" <<'PYEOF'
import json
import sys

journal, folder, scripts, envfile = sys.argv[1], sys.argv[2].replace("\\", "/"), sys.argv[3], sys.argv[4]
sys.path.insert(0, scripts)
import employerlib as el  # noqa: E402
import jsenv  # noqa: E402

cats = list(el.rules(jsenv.load(envfile)).get("categories") or {}) or list(el.CATEGORIES)
clear = [{"category": c, "status": "clear", "level": "", "fact": "nothing found", "source_url": ""} for c in cats]
fit = lambda *jobs: {"jobs": [{"id": i, "title": t, "action": "apply", "read": "full", "gaps": [], "reason": "fits",  # noqa: E731
                               "requirements": [{"text": "Testing", "place": "title", "level": "hands_on"}]}
                              for i, t in jobs]}
prepared = {"company": "Epsilon Co", "jobs": [{"id": "E1", "title": "Tester", "apply_url": "https://example.com/e1/apply",
            "action": "apply", "platform": "Greenhouse", "variant": "", "salary": 0, "setup": "remote", "cv_pdf": "",
            "letter_pdf": "", "letter_txt": "", "answers": [], "needs": [], "notes": "", "review": "done"}]}
with open(folder + "/epsilon-1.json", "w", encoding="utf-8") as f:
    json.dump(prepared, f)
# A Git Bash path (/c/...) on Windows, the plain path elsewhere.
bash_path = "/" + folder[0].lower() + folder[2:] if folder[1:2] == ":" else folder
rows = [("s1", "excl-screen:Epsilon Co", {"verdict": "allow", "hits": [], "ties": [], "checks": clear}),
        ("f1", "prep-fit:Epsilon Co", fit(("E1", "Tester"), ("E2", "Tester 2"))),
        ("p1", "prep-jobs:Epsilon Co", f"Wrote {bash_path}/epsilon-1.json"),
        ("f2", "prep-fit:Gamma Inc", fit(("J3", "Designer"))),
        ("p2", "prep-jobs:Gamma Inc", "Done."),
        ("s3", "excl-screen:Zeta AG", {"verdict": "allow", "hits": [], "ties": [], "checks": [
            {"category": cats[0], "status": "unknown", "level": "", "fact": "not checked", "source_url": ""}]})]
with open(journal, "w", encoding="utf-8") as f:
    for agent, label, result in rows:
        f.write(json.dumps({"type": "started", "agentId": agent, "label": label}) + "\n")
        f.write(json.dumps({"type": "result", "agentId": agent, "result": result}) + "\n")
PYEOF
track sync "$T/journal443.jsonl" >"$T/s443.out" 2>&1
check "sync 0.44.3: a Git Bash path is read; an apply job the form step left out, or one whose step wrote no file, is held" \
    dq "$H/apply/targets.json" '{j["id"]: (j["status"], "prep" in j, bool(j.get("unreviewed"))) for c in R["companies"] for j in c["jobs"] if j["id"] in ("E1", "E2", "J3")} == {"E1": ("pending", True, False), "E2": ("found", False, True), "J3": ("found", False, True)}'
check "sync 0.44.3: a clean screen dates the check; a screen with an unknown and no second check does not" \
    dq "$H/apply/targets.json" '[(c["name"], bool(c.get("screened"))) for c in R["companies"] if c["name"] in ("Epsilon Co", "Zeta AG")] == [("Epsilon Co", True), ("Zeta AG", False)]'
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import datetime
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
for c in data["companies"]:
    if c["name"] == "Epsilon Co":
        c["screened"] = (datetime.date.today() - datetime.timedelta(days=100)).isoformat()
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" --screen "Epsilon Co" --out "$T/scr443" --env "$ENVF" >"$T/scr443.out" 2>&1
check "workflow_args 0.44.3: a full check over 90 days old runs again before a hiring step" sh -c '
    ! grep -q "^screened on" "$1" &&
    "$2" -I "$3/dq.py" "$4/args.json" "[(c[\"name\"], c.get(\"screen\")) for c in R[\"companies\"]] == [(\"Epsilon Co\", True)]"' \
    _ "$T/scr443.out" "$PY" "$T" "$T/scr443"
track add T9 "Theta AG" "Engineer" "https://example.com/t9" >/dev/null 2>&1
track add I1 "Iota AG" "Engineer" "https://example.com/i1" >/dev/null 2>&1
track add K1 "Kappa AG" "Engineer" "https://example.com/k1" >/dev/null 2>&1
"$PY" -I - "$T/jA443.jsonl" "$T/jB443.jsonl" "$T/prep443" <<'PYEOF'
import json
import sys

older, newer, folder = sys.argv[1], sys.argv[2], sys.argv[3].replace("\\", "/")
fit = lambda i: {"jobs": [{"id": i, "title": "Engineer", "action": "apply", "read": "full", "gaps": [], "reason": "fits",  # noqa: E731
                           "requirements": [{"text": "Testing", "place": "title", "level": "hands_on"}]}]}
form = lambda i, **more: {"id": i, "title": "Engineer", "apply_url": "https://example.com/" + i, "action": "apply",  # noqa: E731
                          "platform": "Ashby", "variant": "", "salary": 0, "setup": "remote", "cv_pdf": "",
                          "letter_pdf": "", "letter_txt": "", "answers": [], "needs": [], "notes": "", **more}
for name, data in (("iota-1.json", {"company": "Iota AG", "jobs": [form("I2", review="done")]}),
                   ("kappa-2.json", {"company": "Kappa AG", "jobs": [form("K1")]})):
    with open(folder + "/" + name, "w", encoding="utf-8") as f:
        json.dump(data, f)
unknown = {"verdict": "allow", "hits": [], "ties": [], "checks": [
    {"category": "defence", "status": "unknown", "level": "", "fact": "not checked", "source_url": ""}]}
journals = {older: [("v9", "excl-verify:Theta AG", {"verdict": "allow", "hits": [], "ties": [], "checks": []}),
                    ("p9", "prep-jobs:Iota AG", f"Wrote {folder}/iota-1.json")],
            newer: [("s9", "excl-screen:Theta AG", unknown),
                    ("f9", "prep-fit:Iota AG", fit("I1")),
                    ("f8", "prep-fit:Kappa AG", fit("K1")),
                    ("p8", "prep-jobs:Kappa AG", f"Wrote {folder}/kappa-2.json")]}
for path, rows in journals.items():
    with open(path, "w", encoding="utf-8") as f:
        for agent, label, result in rows:
            f.write(json.dumps({"type": "started", "agentId": agent, "label": label}) + "\n")
            f.write(json.dumps({"type": "result", "agentId": agent, "result": result}) + "\n")
PYEOF
track sync "$T/jA443.jsonl" "$T/jB443.jsonl" >"$T/s443b.out" 2>&1
check "sync 0.44.3: an older run's second check dates nothing; an older form step holds nothing; no review is due" \
    dq "$H/apply/targets.json" '[(c["name"], bool(c.get("screened")), [(j["id"], j["status"]) for j in c["jobs"]]) for c in R["companies"] if c["name"] in ("Theta AG", "Iota AG", "Kappa AG")] == [("Theta AG", False, [("T9", "found")]), ("Iota AG", False, [("I1", "pending")]), ("Kappa AG", False, [("K1", "found")])]'
check "0.44.3 text: the Dover note, board discovery by allowed_domains, the form step checked by its file name" sh -c '
    [ -s "$1/references/sites/dover.md" ] && grep -q "allowed_domains" "$1/references/weekly.md" &&
    ! grep -q "site:greenhouse.io" "$1/references/weekly.md" &&
    grep -q "fileOf(r.c.name).split(./.).pop()" "$1/workflows/screen-and-prepare.js"' _ "$S/.."
# 0.44.4: tabs are closed before a report, the health check opens no tab group, and the apply order is one rule
# that the run, apply, plan and urgent point to.
check "0.44.4 text: tabs closed before a report, no createIfEmpty in the health check, the apply order and its pointers" sh -c '
    grep -q "Before the final report or handoff" "$1/RULES.md" && grep -q "^## Apply order$" "$1/RULES.md" &&
    grep -q "without .createIfEmpty." "$1/RULES/run.md" && grep -q "Close your Chrome tabs before your final report" "$1/skills/coordinate/SKILL.md" &&
    grep -q "only a held .>>>. tab stays open" "$1/agents/applier.md" && grep -q "Apply order" "$1/skills/apply/SKILL.md" &&
    grep -q "apply order" "$1/skills/plan/SKILL.md" && grep -q "Apply order" "$1/RULES/urgent.md" &&
    ! grep -q "apply where the person is" "$1/skills/coordinate/SKILL.md" &&
    ! grep -q "does its pieces as subagents" "$1/skills/schedule/SKILL.md"' _ "$S/.."
check "0.46.1 text: a held form has its tab title, plain link and draft fact; its session is never archived; every site note has a Draft line" sh -c '
    grep -q "^- Every held form is named the same way" "$1/references/filling-session.md" &&
    grep -q "its session is never archived" "$1/RULES.md" && grep -q "Never one with .tab=yes." "$1/skills/coordinate/SKILL.md" &&
    grep -q "one .Held:. line per form left open" "$1/skills/coordinate/SKILL.md" && grep -q "Held:" "$1/skills/apply/SKILL.md" &&
    for f in "$1"/references/sites/*.md; do grep -q "^- Draft: " "$f" || exit 1; done' _ "$S/.."
# --- 0.45.0: recordlib (a stale base refused, the changed rows checked, the change log), PIPELINE by command,
# waits_on and a login row's origin as fields, records.py check -------------------------------------------------
mkhome "$T/h45" flat
use "$T/h45"
"$PY" -I - "$S" "$ENVF" >"$T/r45.out" 2>&1 <<'PYEOF'
import os
import sys
sys.path.insert(0, sys.argv[1])
import jsenv
import recordlib as rl
env = jsenv.load(sys.argv[2])
data, base = rl.load(env, "tracker")
path = rl.path(env, "tracker")
with open(path, "a", encoding="utf-8") as f:
    f.write(" ")
before = open(path, "rb").read()
try:
    rl.save(env, "tracker", data, base, "test", ["F1"])
except SystemExit as e:
    print("exit", e.code)
print("same", open(path, "rb").read() == before, "tmp", os.path.exists(path + ".tmp"))
PYEOF
check "recordlib 0.45.0: a file changed since it was read is not written: STALE, exit 3, no tmp file left" sh -c '
    grep -q "^exit 3" "$1" && grep -q "STALE: apply/targets.json changed since it was read: run the command again" "$1" &&
    grep -q "^same True tmp False" "$1"' _ "$T/r45.out"
track set F2 to-apply "ready" >"$T/x.out" 2>&1
check "recordlib 0.45.0: a write appends its rev, script, file and changed rows to changes.jsonl" "$PY" -I -c '
import json, sys
line = json.loads(open(sys.argv[1], encoding="utf-8").read().splitlines()[-1])
assert line["file"] == "apply/targets.json" and line["ids"] == ["F2"] and line["script"] == "track.py" and line["rev"] >= 1, line
' "$H/apply/changes.jsonl"
track set F2 needs-jane "x" >"$T/x.out" 2>&1
rc=$?
check "track.py 0.45.0: a status outside the schema's vocabulary is refused" sh -c '
    [ "$1" -eq 1 ] && grep -q "status must be one of" "$2"' _ "$rc" "$T/x.out"
track set F2 needs-person "an essay" >"$T/x.out" 2>&1
track set F2 submitted "sent" >>"$T/x.out" 2>&1
check "track.py 0.45.0: a waiting status gets waits_on; a sent job keeps it only in its history" "$PY" -I -c '
import json, sys
f2 = [j for j in json.load(open(sys.argv[1], encoding="utf-8"))["jobs"] if j["id"] == "F2"][0]
assert "waits_on" not in f2 and f2["history"][-1]["waits_on"]["kind"] == "person" and f2["applied"], f2
' "$H/apply/targets.json"
track wait F1 account-needed "sign in to Acme Jobs" login="Acme Jobs" >"$T/x.out" 2>&1
check "track.py 0.45.0: wait writes waits_on {kind, login, since}, not the older login field" "$PY" -I -c '
import json, sys
f1 = [j for j in json.load(open(sys.argv[1], encoding="utf-8"))["jobs"] if j["id"] == "F1"][0]
assert f1["waits_on"]["kind"] == "account" and f1["waits_on"]["login"] == "Acme Jobs" and "login" not in f1, f1
' "$H/apply/targets.json"
track step F2 add name="Recruiter screen" date=2026-11-18 time=10:00-10:30 >"$T/p45.out" 2>&1
track step F2 add name="Take-home" due=2026-11-25 proposed=yes >>"$T/p45.out" 2>&1
track step F2 done 1 2026-11-18 >>"$T/p45.out" 2>&1
track step F2 set 2 proposed=no due=2026-11-26 >>"$T/p45.out" 2>&1
track outcome F2 rejected 2026-11-27 reason="not moving forward" >>"$T/p45.out" 2>&1
track outcome F2 withdrawn 2026-11-28 why=relocation >>"$T/p45.out" 2>&1
check "track.py 0.45.0: step and outcome write PIPELINE: steps by number, an earlier outcome kept in history" "$PY" -I -c '
import json, sys
e = json.load(open(sys.argv[1], encoding="utf-8"))["F2"]
s = e["steps"]
assert s[0]["done"] == "2026-11-18" and s[0]["time"] == "10:00-10:30" and "proposed" not in s[1] and s[1]["due"] == "2026-11-26", e
assert e["stage"] == "declined" and e["why"] == "relocation" and e["history"][0]["stage"] == "rejected", e
' "$H/apply/pipeline.json"
track step F2 add name="Call" date="18 Nov" >"$T/x.out" 2>&1
rc1=$?
track outcome F1 rejected 2026-11-27 >"$T/y.out" 2>&1
rc2=$?
check "track.py 0.45.0: a step date not written YYYY-MM-DD, and an outcome of a job not sent, are refused" sh -c '
    [ "$1" -eq 1 ] && grep -q "date is a date" "$2" && [ "$3" -eq 1 ] && grep -q "an outcome is for a sent job" "$4"' \
    _ "$rc1" "$T/x.out" "$rc2" "$T/y.out"
"$PY" -I "$S/logins.py" sync --env "$ENVF" >"$T/x.out" 2>&1
"$PY" -I "$S/logins.py" set "Acme Jobs" signed-in "signed in" origin=person --env "$ENVF" >>"$T/x.out" 2>&1
check "logins.py 0.45.0: a row sync makes has origin sync; a set row says who: person here" "$PY" -I -c '
import json, sys
rows = {r["id"]: r for r in json.load(open(sys.argv[1], encoding="utf-8"))["logins"]}
assert rows["Acme Jobs"]["origin"] == "person" and rows["Acme Jobs"]["history"][-1]["origin"] == "sync", rows
' "$H/apply/logins.json"
"$PY" -I - "$H" <<'PYEOF'
import json
import os
import sys
p = os.path.join(sys.argv[1], "apply", "targets.json")
data = json.load(open(p, encoding="utf-8"))
f1 = [j for j in data["jobs"] if j["id"] == "F1"][0]
f1["todo"] = [{"kind": "todo", "text": "first", "since": "2026-11-01"},
              {"kind": "todo", "text": "older", "due": "next week"}]
with open(p, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=1)
PYEOF
track todo F1 done 1 >"$T/x.out" 2>&1
rc=$?
check "recordlib 0.45.0: removing a to-do is not refused for an older one below it (only changed parts are checked)" sh -c '
    [ "$1" -eq 0 ] && grep -q "removed 1 to-do" "$2"' _ "$rc" "$T/x.out"
"$PY" -I - "$S" "$ENVF" >"$T/r45n.out" 2>&1 <<'PYEOF'
import sys
sys.path.insert(0, sys.argv[1])
import jsenv
import recordlib as rl
env = jsenv.load(sys.argv[2])
before = rl.rev(env)
data, base = rl.load(env, "tracker")
again = rl.save(env, "tracker", data, base, "test")
print("same base", again == base, "rev", rl.rev(env) == before)
PYEOF
check "recordlib 0.45.0: a write that changes nothing writes and logs nothing" grep -q "^same base True rev True" "$T/r45n.out"
# records.py check: each id on a made-up case, then a clean folder.
mkhome "$T/h45r" flat
use "$T/h45r"
mkdir -p "$H/job-applications"
"$PY" -I - "$H" <<'PYEOF'
import json
import os
import sys
h = sys.argv[1]


def put(name, data):
    with open(os.path.join(h, "apply", name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)


put("targets.json", {"jobs": [
    {"id": "R1", "company": "Acme Corp", "title": "Staff Engineer", "status": "needs-jane"},
    {"id": "R2", "company": "Acme Corp", "title": "Staff Engineer", "status": "submitted", "applied": "2026-11-01",
     "cv": "a.pdf"},
    {"id": "R3", "company": "Acme Corp", "title": "Staff Engineer", "status": "submitted", "applied": "2026-11-05"},
    {"id": "R4", "company": "Beta Ltd", "title": "Lead", "status": "needs-person"},
    {"id": "R5", "company": "Gamma Inc", "title": "Dev", "status": "account-needed", "platform": "linkedin",
     "url": "https://www.linkedin.com/jobs/view/1", "todo": [{"kind": "click", "text": "sign in", "login": "LinkedIn"}]},
    {"id": "R5", "company": "Gamma Inc", "title": "Dev 2", "status": "found"},
    {"id": "R6", "company": "Delta Co", "title": "Eng", "status": "submitted", "applied": "2026-11-02", "cv": "b.pdf",
     "prep": {" gaps": ["x"]}, "repeat_of": "R99"},
    {"id": "R10", "company": "Omega GmbH", "title": "A", "status": "excluded", "note": "employer excluded"},
    {"id": "R11", "company": "Omega GmbH", "title": "B", "status": "pending"},
    {"id": "R12", "company": "Zeta AG", "title": "Ops", "status": "account-needed",
     "url": "https://www.linkedin.com/jobs/view/2"}]})
put("pipeline.json", {"R2": {"stage": "approved", "steps": [
    {"name": "Call", "date": "2026-11-03"}, {"name": "Panel", "date": "2026-11-04", "how": "video, done 4 Nov"}]},
    "R9": {"stage": "pending", "notes": "by hand"}, "R6": {"same_as": "R7"}})
put("questions.json", {"questions": {"q1": {"kind": "job", "status": "open", "text": "x", "jobs": ["R8"]}}})
PYEOF
"$PY" -I "$S/records.py" check --env "$ENVF" >"$T/rc45.out" 2>&1
check "records.py 0.45.0: shape names an unknown status, a key with spaces and a PIPELINE key no reader knows" sh -c '
    grep -q "^check: shape: tracker R1 status: .needs-jane. is not one of" "$1" &&
    grep -q "^check: shape: tracker R6 prep: key . gaps. has spaces around it" "$1" &&
    grep -q "^check: shape: pipeline R9 key .notes. is not in the schema" "$1"' _ "$T/rc45.out"
check "records.py 0.45.0: sent, waits (no waits_on, no to-do, no site, a job board) and links" sh -c '
    grep -q "^check: sent: 1 submitted naming no CV: R3" "$1" &&
    grep -q "^check: waits: needs-person with no waits_on and no to-do: R4 -> track.py wait <id> needs-person" "$1" &&
    grep -q "^check: waits: account-needed with no site named: R12 " "$1" && grep -q "^check: waits: a wait or sign-in to-do names a job board.*R5 (LinkedIn)" "$1" &&
    grep -q "^check: links: 1 question(s) naming jobs not in the tracker: q1 (R8)" "$1" && grep -q "^check: links: PIPELINE entries of no tracker job: R9" "$1" &&
    grep -q "^check: links: same_as naming no PIPELINE entry: R6 (R7)" "$1" && grep -q "^check: links: repeat_of naming no tracker job: R6 (R99)" "$1"' _ "$T/rc45.out"
check "records.py 0.45.0: dupes, steps and employer, each with its command" sh -c '
    grep -q "^check: dupes: one id on two tracker rows: R5" "$1" &&
    grep -q "^check: dupes: the same employer and role twice: R2 and R3 .* -> track.py set R3 submitted \"\" repeat_of=R2" "$1" &&
    grep -q "^check: steps: 1 past step(s) not done: R2 step 1 \"Call\" on 2026-11-03 -> track.py step <id> done <n> <date>" "$1" &&
    grep -q "^check: steps: 1 step(s) done only in its how text: R2 step 2" "$1" &&
    grep -q "^check: employer: Omega GmbH is excluded .*, not sent yet: R11 -> track.py set <id> excluded" "$1" &&
    grep -q "^check: 1[0-9] record faults" "$1"' _ "$T/rc45.out"
export_dash --check --all >"$T/ec45.out" 2>&1
check "export --check 0.45.0: prints records.py's lines in place of its own status, repeat and wait lines" sh -c '
    grep -q "^check: shape: tracker R1 status" "$1" && grep -q "^check: dupes: the same employer and role twice" "$1" &&
    ! grep -q "status not known to the plugin" "$1" && ! grep -q "^check: the same employer and role twice" "$1" &&
    ! grep -q "^check: account-needed with no site named" "$1" && ! grep -q "with no to-do: R4" "$1"' _ "$T/ec45.out"
mkhome "$T/h45c" flat
use "$T/h45c"
"$PY" -I - "$H" <<'PYEOF'
import json
import os
import sys
h = sys.argv[1]
with open(os.path.join(h, "apply", "targets.json"), "w", encoding="utf-8") as f:
    json.dump({"jobs": [{"id": "C1", "company": "Acme Corp", "title": "Engineer", "status": "submitted",
                         "applied": "2026-11-01", "cv": "c.pdf"}]}, f, indent=1)
with open(os.path.join(h, "apply", "pipeline.json"), "w", encoding="utf-8") as f:
    json.dump({"C1": {"stage": "approved", "steps": [{"name": "Call", "date": "2026-11-03", "done": "2026-11-03"}]}},
              f, indent=1)
PYEOF
"$PY" -I "$S/records.py" check --env "$ENVF" >"$T/rc45c.out" 2>&1
check "records.py 0.45.0: a clean folder gives no fault line" sh -c '
    [ "$(grep -c . "$1")" -eq 1 ] && grep -q "^check: 0 record faults" "$1"' _ "$T/rc45c.out"
check "0.45.0 text: records only by their scripts, STALE means run again, PIPELINE by step and outcome" sh -c '
    grep -q "never by hand: each write is checked and logged" "$1/RULES/run.md" && grep -q "STALE" "$1/RULES/run.md" &&
    grep -q "track.py outcome <id> rejected" "$1/RULES/hiring-steps.md" && grep -q "track.py step <id> done <n>" "$1/RULES/run.md" &&
    grep -q "Keeps the shared records" "$1/skills/coordinate/SKILL.md" &&
    ! grep -q "Is the only writer of the shared records" "$1/skills/coordinate/SKILL.md" &&
    grep -q "records.py" "$1/RULES/tools.md"' _ "$S/.."
# --- 0.45.1: the person's name and contact line from the profile; job-search.env's lines only override ------------
mkhome "$T/h451" flat
use "$T/h451"
grep -v -e '^PERSON_NAME=' -e '^NAME_ON_CV=' -e '^CONTACT_LINE=' "$ENVF" >"$ENVF.tmp" && mv "$ENVF.tmp" "$ENVF"
"$PY" -I - "$H/profile/profile.json" <<'PYEOF'
import json
import sys
p = sys.argv[1]
data = json.load(open(p, encoding="utf-8"))
data["person"]["location"] = {"city": "Rome", "country": "Italy"}
data["person"]["links"] = {"linkedin": "https://www.linkedin.com/in/jane-example/"}
with open(p, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=1)
PYEOF
check "profilelib 0.45.1: with no lines in job-search.env, the name, the name on top and the contact line come from the profile" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import jsenv, profilelib
env = jsenv.load(sys.argv[2])
who = profilelib.person(env)
assert (who["name"], who["first"], who["name_on_cv"]) == ("Jane Doe", "Jane", "JANE DOE"), who
assert who["contact_line"].split(" " + chr(183) + " ") == ["Rome", "+39 06 0000 0000", "jane@example.com",
                                                          "linkedin.com/in/jane-example"], who
assert env.file_prefix(who["name"]) == "Jane-Doe"
' "$S" "$ENVF"
printf 'CONTACT_LINE=Rome, jane@example.com\nPERSON_NAME=Jane Doe\n' >>"$ENVF"
check "profilelib 0.45.1: a job-search.env line overrides the profile" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import jsenv, profilelib
assert profilelib.person(jsenv.load(sys.argv[2]))["contact_line"] == "Rome, jane@example.com"
' "$S" "$ENVF"
"$PY" -I "$S/check_setup.py" --env "$ENVF" >"$T/cs451.out" 2>&1
check "check_setup 0.45.1: a line that repeats the profile is named, another wording is not; none of the three is required" sh -c '
    grep -q "job-search.env repeats the profile - PERSON_NAME: remove the line" "$1" &&
    ! grep -q "repeats the profile - .*CONTACT_LINE" "$1" && ! grep -q -E "empty or missing: .*(NAME_ON_CV|CONTACT_LINE)" "$1"' \
    _ "$T/cs451.out"
"$PY" -I "$S/init_career_folder.py" "$T/i451" >"$T/i451.out" 2>&1
check "init_career_folder 0.45.1: no name needed; job-search.env sets no name (the profile holds it)" sh -c '
    [ -f "$1/job-search.env" ] && ! grep -q "^PERSON_NAME=" "$1/job-search.env" && grep -q "^#PERSON_NAME=$" "$1/job-search.env"' \
    _ "$T/i451"
grep -v -e '^PERSON_NAME=' -e '^CONTACT_LINE=' "$ENVF" >"$ENVF.tmp" && mv "$ENVF.tmp" "$ENVF"
employer record "Acme Corp" defence flagged level=direct fact="Jane Doe and +39 06 0000 0000 named in a filing" \
    source=https://example.com/f451 >/dev/null 2>&1
"$PY" -I "$S/usage.py" report --out "$T/r451.json" --env "$ENVF" >"$T/r451.out" 2>&1
check "usage 0.45.1: the report masks the name and the phone that only the profile holds" sh -c '
    [ -s "$1" ] && grep -q "named in a filing" "$1" && ! grep -q -i -e "jane" -e "doe" -e "0000 0000" "$1"' _ "$T/r451.json"
"$PY" -I - "$H/profile/profile.json" <<'PYEOF'
import json
import sys
p = sys.argv[1]
data = json.load(open(p, encoding="utf-8"))
data["person"].pop("name", None)
with open(p, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=1)
PYEOF
"$PY" -I "$S/usage.py" report --out "$T/r451n.json" --env "$ENVF" >"$T/r451n.out" 2>&1
rc1=$?
"$PY" -I "$S/make_letter_pdf.py" --env "$ENVF" >"$T/l451n.out" 2>&1
rc2=$?
check "usage and letters 0.45.1: with no name known, no report is written and no letter is made" sh -c '
    [ "$1" -eq 1 ] && grep -q "no name to mask" "$2" && [ ! -e "$3" ] && [ "$4" -eq 1 ] && grep -q "no name for the letter" "$5"' \
    _ "$rc1" "$T/r451n.out" "$T/r451n.json" "$rc2" "$T/l451n.out"
# --- 0.46.0: posting texts that were unread: JSON-LD JobPosting, Workday's job JSON --------------------------------
check "fetch_jd 0.46.0: a page's JSON-LD JobPosting gives the posting; a Workday link maps to its job JSON" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import fetch_jd as f
page = "<html><head><script type=\"application/ld+json\">{\"@type\": \"JobPosting\", \"title\": \"Engineering Manager\", " \
       "\"datePosted\": \"2026-11-20\", \"jobLocation\": {\"address\": {\"addressLocality\": \"Rome\", \"addressCountry\": \"IT\"}}, " \
       "\"description\": \"&lt;p&gt;Lead a team of eight engineers.&lt;/p&gt;\"}</script></head><body>menu</body></html>"
head, text = f.job_posting_ld(page)
assert head == "Engineering Manager | Rome, IT | posted 2026-11-20" and "Lead a team of eight engineers." in text, (head, text)
assert f.job_posting_ld("<html>no data</html>") is None
assert f.workday_api("https://acme.wd5.myworkdayjobs.com/en-US/Careers/job/Rome/Lead_R1") == \
    "https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/Careers/job/Rome/Lead_R1"
assert f.workday_api("https://boards.greenhouse.io/acme/jobs/1") == ""
' "$S"
# --- 0.46.0: more postings reach the fit check ----------------------------------------------------------------------
check "collect 0.46.0: a board's remote flag, a region-only place, OR-joined LinkedIn terms, the list's text kept" "$PY" -I -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome"], []
assert c.remote_like("emea") and c.remote_like("europe; worldwide") and c.remote_like("remote, us")
assert not c.remote_like("berlin, emea") and not c.remote_like("hybrid - europe") and not c.remote_like("")
assert c.place_ok("EMEA", c.PLACES, ["emea"]) and not c.place_ok("Berlin, EMEA", c.PLACES, ["emea"])
assert c.wanted({"query": "engineer"}, "Engineer", "Europe", [], ["europe"])
assert c.linkedin_keywords(["engineering manager", "cto", " "]) == "\"engineering manager\" OR cto"
body = "<p>" + "Lead the platform team. " * 20 + "</p>"
rows = c.parse("ashby", "Acme", json.dumps({"jobs": [
    {"title": "Engineer", "location": "Germany", "isRemote": True, "jobUrl": "https://jobs.example.com/a/1",
     "publishedAt": "2026-11-16T08:00:00Z", "descriptionHtml": body},
    {"title": "Engineer II", "location": "Remote, EU", "isRemote": True, "jobUrl": "https://jobs.example.com/a/2",
     "publishedAt": "2026-11-16T08:00:00Z", "descriptionHtml": "<p>short</p>"}]}))
assert [r[2] for r in rows] == ["Remote - Germany", "Remote, EU"], rows
assert "Lead the platform team." in c.TEXTS["https://jobs.example.com/a/1"] and "https://jobs.example.com/a/2" not in c.TEXTS
lever = c.parse("lever", "Acme", json.dumps([{"text": "Engineer", "categories": {"location": ""}, "workplaceType": "remote",
                                              "createdAt": 1763280000000, "hostedUrl": "https://jobs.example.com/l/1"}]))
assert lever[0][2] == "Remote", lever
' "$S"
check "linkedin 0.50.3: the Chrome address asks newest first, OR-joined terms, remote filter; no script reads LinkedIn" "$PY" -I -c '
import datetime, sys, urllib.parse
sys.path.insert(0, sys.argv[1])
import collect_postings as c
import linkedin as li
c.fetch = c.get = lambda url: sys.exit("a script read " + url)
start = datetime.datetime.now() - datetime.timedelta(days=1)
q = urllib.parse.parse_qs(urllib.parse.urlparse(li.address({"place": "Rome", "mode": "remote"}, start,
                                                            ["engineering manager", "cto"])).query)
assert q["keywords"] == ["\"engineering manager\" OR cto"] and q["sortBy"] == ["DD"] and q["f_WT"] == ["2"], q
assert q["location"] == ["Rome"] and 86000 < int(q["f_TPR"][0][1:]) < 87000, q
try:
    c.answers({"id": 7, "source": "linkedin", "query": "cto"}, None, start, ["cto"])
    raise AssertionError("read without a saved page")
except OSError as problem:
    assert "not read in Chrome" in str(problem), problem
' "$S"
check "collect 0.46.0: some overlap with US hours keeps a posting; working US hours, or a full overlap, leaves it out" "$PY" -I -c '
import os, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome"], []
for pid, text in (("P461", "Remote in Europe, full-time, with some overlap with US hours each day."),
                  ("P462", "Remote in Europe. You work US hours."),
                  ("P463", "Remote in Europe, with full overlap with US hours.")):
    with open(os.path.join(sys.argv[2], f"page-{pid}.html"), "w", encoding="utf-8") as fh:
        fh.write("<p>" + text + "</p>")
assert c.location_out({"url": "https://jobs.example.com/1", "id": "P461"}, sys.argv[2], ["europe"]) == ""
assert c.location_out({"url": "https://jobs.example.com/2", "id": "P462"}, sys.argv[2], ["europe"]) == "works US hours"
assert c.location_out({"url": "https://jobs.example.com/3", "id": "P463"}, sys.argv[2], ["europe"]) == "works US hours"
' "$S" "$T"
mkhome "$T/r46b" flat
use "$T/r46b"
echo "REMOTE_REGIONS=EMEA" >>"$ENVF"
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
mkdir -p "$T/r46b-src"
cat >"$T/mk46b.py" <<'PYEOF'
import html
import json
import sys

body = html.escape("<p>" + "Lead the payments platform team in Rome. " * 12 + "</p>")
jobs = [{"title": "Senior Engineer", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/1",
         "first_published": "2026-10-20T08:00:00Z", "content": body},
        {"title": "Platform Engineer", "location": {"name": "EMEA"}, "absolute_url": "https://boards.example.com/acme/jobs/2",
         "first_published": "2026-11-12T08:00:00Z", "content": "&lt;p&gt;short&lt;/p&gt;"}]
if sys.argv[2] == "again":
    jobs.append({"title": "Old Engineer", "location": {"name": "Rome, Italy"}, "absolute_url": "https://boards.example.com/acme/jobs/3",
                 "first_published": "2026-10-21T08:00:00Z"})
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/mk46b.py" "$T/r46b-src/greenhouse-acme.json" first
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r46b-src" --out "$T/r46b.json" --add --env "$ENVF" >"$T/r46b.out" 2>&1
check "collect 0.46.0: a board's first read takes its older postings; a region-only place passes; the list's text is the text_file" sh -c '
    grep -q "^Acme | Senior Engineer | Rome, Italy | 2026-10-20 | " "$1" && grep -q "^Acme | Platform Engineer | EMEA | " "$1" &&
    grep -q "^1 posting texts saved for the fit check (boards. lists, LinkedIn pages from Chrome)$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "sorted((j[\"title\"], bool(j.get(\"text_file\"))) for c in R[\"companies\"] for j in c[\"jobs\"]) == [(\"Analyst\", False), (\"Platform Engineer\", False), (\"Senior Engineer\", True)]" &&
    grep -q "Lead the payments platform team in Rome." "$5"/apply/postings/P*.md' _ "$T/r46b.out" "$PY" "$T" "$T/r46b.json" "$H"
"$PY" -I "$T/mk46b.py" "$T/r46b-src/greenhouse-acme.json" again
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r46b-src" --env "$ENVF" >"$T/r46b2.out" 2>&1
check "collect 0.46.0: a board read before keeps its window: an older posting stays out" sh -c '
    ! grep -q "Old Engineer" "$1" && grep -q "^0 new postings from 1 searches read by script" "$1"' _ "$T/r46b2.out"
mkhome "$T/r46" flat
use "$T/r46"
searches add "Beta careers" "analyst" alert=no >/dev/null 2>&1
cat >"$T/mk46.py" <<'PYEOF'
import datetime
import json
import os
import sys

today = datetime.date.today().isoformat()


def job(i, title, status, note, **more):
    return dict({"id": i, "company": "Kappa", "title": title, "url": f"https://example.com/{i}", "status": status,
                 "note": note, "found_by": "agent", "history": [{"date": today, "status": status, "note": note}]}, **more)


jobs = [job("K1", "Engineering Manager", "skipped", "fit: not a high fit (APPLY_FITS=high): Go",
            prep={"action": "skip", "grade": "normal", "reason": "not a high fit (APPLY_FITS=high): Go"}, grade="normal"),
        job("K2", "Staff Engineer", "skipped", "fit: a hard gap: on-site in Oslo"),
        job("K3", "Platform Lead", "skipped", "fit: long-shot: 2 soft gaps (LONG_SHOTS_PER_DAY=0): Go; staff role"),
        job("K4", "Data Engineer", "submitted", "sent", applied=today),
        job("K5", "Backend Engineer", "closed", "the posting is gone"),
        job("K6", "Site Reliability Lead", "skipped", "fit: not a high fit (APPLY_FITS=high): Go"),
        job("K7", "Site Reliability Lead", "found", "posted again under a new link"),
        job("K8", "Release Manager", "skipped", "the person: not now (APPLY_FITS=high)"),
        job("K9", "Delivery Lead", "skipped", "not a high fit (APPLY_FITS=high): Go", location="Oslo, Norway")]
json.dump({"jobs": jobs}, open(os.path.join(sys.argv[1], "apply", "targets.json"), "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/mk46.py" "$H"
echo "PLACES=Rome" >>"$ENVF"
track reopen >"$T/r46-dry.out" 2>&1
check "track reopen 0.46.0: lists only a fit skipped by a setting's cut no longer made, inside the places; a dry run changes nothing" sh -c '
    grep -q "^K1 | Kappa | Engineering Manager | APPLY_FITS no longer cuts it$" "$1" && ! grep -q "^K[2-9] " "$1" &&
    grep -q "^1 left skipped: the same job is in the tracker under a newer row$" "$1" &&
    grep -q "^1 left skipped: outside the person.s places now$" "$1" &&
    grep -q "^1 to reopen; dry run" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[j[\"status\"] for j in R[\"jobs\"]][0] == \"skipped\""' _ "$T/r46-dry.out" "$PY" "$T" "$H/apply/targets.json"
check "collect 0.46.0: a title skipped by a setting's cut no longer made, or closed, blocks no new posting; a hard gap still does" "$PY" -I -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c, jsenv, reposts
c.ENV = jsenv.load(sys.argv[2])
keys = c.tracked_keys()
ids = set(keys.values())
assert not {"K1", "K5", "K6", "K9"} & ids and {"K2", "K3", "K4", "K7", "K8"} <= ids, ids
index = reposts.Index(c.ENV, json.load(open(c.ENV.path("TRACKER"), encoding="utf-8")))
assert index.fit_skip_of("Kappa", "Engineering Manager") == "" and index.fit_skip_of("Kappa", "Staff Engineer") == "K2"
' "$S" "$ENVF"
check "choices 0.46.1: a setting cut is the fit check's own message, with or without fit: before it; the person's note is none" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import choices, jsenv
env = jsenv.load(sys.argv[2])
cut = lambda note: choices.setting_cut(note, env)
assert cut("not a high fit (APPLY_FITS=high): Go") == cut("fit: not a high fit (APPLY_FITS=high): Go") == "APPLY_FITS"
assert cut("the person: not now (APPLY_FITS=high)") == "" and cut("fit: a hard gap: on-site in Oslo") == ""
' "$S" "$ENVF"
"$PY" -I "$S/choices.py" set LONG_SHOTS_PER_DAY=2 --env "$ENVF" >/dev/null 2>&1
track reopen --apply --per-day 0 >"$T/r46-bad.out" 2>&1
check "track reopen 0.46.0: --per-day takes a whole number above 0 and changes nothing otherwise" sh -c '
    grep -q "^--per-day is a whole number above 0" "$1" &&
    "$2" -I "$3/dq.py" "$4" "not any(j.get(\"reopened\") for j in R[\"jobs\"])"' _ "$T/r46-bad.out" "$PY" "$T" "$H/apply/targets.json"
track reopen --apply --per-day 1 >"$T/r46-apply.out" 2>&1
check "track reopen --apply --per-day 0.46.0: back to found with the old fit result in the history row, one a day" sh -c '
    grep -q "^reopened 2: the next run takes 1, then 1 a day until $5; each gets a fit check" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[(j[\"id\"], j[\"status\"], j[\"reopened\"]) for j in R[\"jobs\"] if j.get(\"reopened\")] == [(\"K1\", \"found\", \"$6\"), (\"K3\", \"found\", \"$5\")]" &&
    "$2" -I "$3/dq.py" "$4" "not R[\"jobs\"][0].get(\"prep\") and not R[\"jobs\"][0].get(\"grade\") and R[\"jobs\"][0][\"history\"][-1][\"prep\"][\"grade\"] == \"normal\""' \
    _ "$T/r46-apply.out" "$PY" "$T" "$H/apply/targets.json" \
    "$("$PY" -I -c 'import datetime; print(datetime.date.today() + datetime.timedelta(days=1))')" \
    "$("$PY" -I -c 'import datetime; print(datetime.date.today())')"
mkdir -p "$T/r46-src"
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r46-src" --out "$T/r46.json" --env "$ENVF" >"$T/r46-collect.out" 2>&1
check "collect 0.46.0: a reopened job joins the funnel on its reopened day, whoever found it (0.47.0: any found job too)" sh -c '
    "$1" -I "$2/dq.py" "$3" "sorted(j[\"id\"] for c in R[\"companies\"] for j in c[\"jobs\"]) == [\"K1\", \"K7\"]"' _ "$PY" "$T" "$T/r46.json"
check "workflow 0.50.3: the fit check never fetches a LinkedIn job; no script names the guest pages" sh -c '
    grep -q "with no text_file: never fetch LinkedIn" "$1/workflows/screen-and-prepare.js" &&
    ! grep -rq "jobs-guest" "$1/scripts"/*.py "$1/workflows"' _ "$S/.."
check "choices 0.46.0: FIT_MODEL sonnet by default; opus and opus-max move the fit check to Opus, medium or max effort" sh -c '
    "$1" -I "$2/choices.py" workflow --env "$3" | grep -q "\"fitModel\": \"sonnet\"" &&
    "$1" -I "$2/choices.py" set FIT_MODEL=opus-max --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$2/choices.py" workflow --env "$3" | grep -q "\"fitModel\": \"opus-max\"" &&
    grep -q "^const FIT_MODELS = { opus: { model: .opus., effort: .medium. }, .opus-max.: { model: .opus., effort: .max. } }$" "$2/../workflows/screen-and-prepare.js" &&
    ! "$1" -I "$2/choices.py" set FIT_MODEL=haiku --env "$3" >/dev/null 2>&1' _ "$PY" "$S" "$ENVF"
# --- 0.46.2: Remote Rocketship's generic list is no title's page; searches.py suggest ---------------------------------
mkhome "$T/r462" flat
use "$T/r462"
echo "REMOTE_REGIONS=Europe, Worldwide" >>"$ENVF"
mkdir -p "$T/r462-src" "$T/r462-pages"
"$PY" -I - "$T/r462-src" "$T/r462-pages" "$H/apply/targets.json" <<'PYEOF'
import datetime
import json
import os
import sys

src, pages, tracker = sys.argv[1:4]
now = datetime.datetime.now(datetime.timezone.utc)


def page(query, title, n):
    jobs = [{"id": n, "roleTitle": title, "company": {"name": "Acme"}, "url": f"https://jobs.example.com/acme-{n}",
             "locationType": "remote", "created_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}]
    data = {"props": {"pageProps": {"initialJobOpenings": jobs, "initialWeeklyNewCount": 7}}, "query": query}
    return '<html><script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + "</script></html>"


# collect: the row's first title gives the generic list (a Tech Lead posting among any titles), the second its page
for name, text in (("remoterocketship-europe.json", page({}, "Tech Lead, Payments", 1)),
                   ("remoterocketship-europe-p2.json", page({"jobsInput": "engineering-manager"}, "Engineering Manager", 2))):
    with open(os.path.join(src, name), "w", encoding="utf-8") as f:
        f.write(text)
# suggest: one saved page per country and title
for name, query in (("europe-tech-lead", {}), ("europe-engineering-manager", {"jobsInput": "engineering-manager"}),
                    ("europe-platform-lead", {"jobsInput": "platform-lead"}),
                    ("europe-lead-core-engineer", {"jobsInput": "lead-core-engineer"}),
                    ("worldwide-engineering-manager", {"jobsInput": "engineering-manager"})):
    with open(os.path.join(pages, f"rocketship-{name}.html"), "w", encoding="utf-8") as f:
        f.write(page(query, "Engineering Manager", 3))
today = now.date().isoformat()


def fit(i, title):
    return {"id": i, "company": "Beta", "title": title, "url": f"https://example.com/{i}", "status": "submitted",
            "applied": today, "prep": {"action": "apply", "grade": "high", "reason": "fit"},
            "history": [{"date": today, "status": "found", "note": "found"}]}


with open(tracker, "w", encoding="utf-8") as f:
    json.dump({"jobs": [fit("R1", "Senior Platform Lead (Remote)"), fit("R2", 'Lead "Core" Engineer, Data')]}, f)
PYEOF
searches add "Remote Rocketship Europe" "tech lead, engineering manager" source=remoterocketship board=europe >/dev/null 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r462-src" --out "$T/r462.json" --env "$ENVF" >"$T/r462.out" 2>&1
check "collect 0.46.2: a Remote Rocketship title it does not know gives the generic list: skipped like a 404, never read" sh -c '
    grep -q "^no Remote Rocketship page for that title: https://www.remoterocketship.com/country/europe/jobs/tech-lead gave the generic list" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[j[\"title\"] for c in R[\"companies\"] for j in c[\"jobs\"]] == [\"Engineering Manager\"]"' \
    _ "$T/r462.out" "$PY" "$T" "$T/r462.json"
searches add "Remote Rocketship Europe old" "tech lead" source=remoterocketship board=europe >/dev/null 2>&1
cp "$H/apply/searches.json" "$T/r462-before.json"
searches suggest --from "$T/r462-pages" >"$T/r462-suggest.out" 2>&1
check "searches suggest 0.46.2: drops a title with no page, adds fits' titles and a scope country, changes nothing" sh -c '
    [ "$(grep -c "^drop: \"tech lead\" in search [0-9]*: no title page on europe (generic" "$1")" = 2 ] &&
    grep -q "^add title: \"platform lead\" (1 fit; 7 new a week on europe)$" "$1" &&
    grep -q "^add title: \"lead core engineer\" (1 fit; 7 new a week on europe)$" "$1" &&
    grep -q "^add country: worldwide (7 new a week for \"engineering manager\")$" "$1" &&
    grep -q "^searches.py query [0-9]* \"engineering manager, platform lead, lead core engineer\"$" "$1" &&
    grep -q "^searches.py add \"Remote Rocketship Worldwide\" \"engineering manager, platform lead, lead core engineer\" source=remoterocketship board=worldwide mode=remote$" "$1" &&
    grep -q "^3 commands; nothing was changed" "$1" && cmp -s "$2" "$3"' _ "$T/r462-suggest.out" "$T/r462-before.json" "$H/apply/searches.json"
cp "$H/apply/targets.json" "$T/r462-fits.json"
echo '{"jobs": []}' >"$H/apply/targets.json"
searches suggest --from "$T/r462-pages" >"$T/r462-nofit.out" 2>&1
cp "$T/r462-fits.json" "$H/apply/targets.json"
check "searches suggest 0.46.2: a row left with no title is turned off, never emptied; a quote in a title never reaches a command" sh -c '
    grep -q "^off: search [0-9]*: none of its titles has a page$" "$1" && grep -q "^searches.py every [0-9]* off$" "$1" &&
    grep -q "^searches.py query [0-9]* \"engineering manager\"$" "$1" && ! grep -q "^searches.py query [0-9]* \"\"$" "$1" &&
    ! grep -q "\"core\"" "$2"' _ "$T/r462-nofit.out" "$T/r462-suggest.out"
check "searches suggest 0.46.2: a wrong option is refused with its usage" sh -c '
    "$1" -I "$2/searches.py" suggest --days x --env "$3" 2>&1 | grep -q "^suggest \[--days <n>\] \[--from <dir>\]$"' _ "$PY" "$S" "$ENVF"
# --- 0.46.3: seven lessons of 20-21 Nov (letters, paid plans, drafts, bot checks, refused Submit, AI rule) --------
if command -v node >/dev/null 2>&1; then
    cat >"$T/letter463.js" <<'EOF'
const fs = require('fs')
const head = 'const wantsLetter = j => '
const line = fs.readFileSync(process.argv[2], 'utf8').split('\n').find(l => l.startsWith(head))
const wants = new Function('LETTERS', 'j', 'return (' + line.slice(head.length) + ')')
const out = []
for (const L of ['asked', 'always', 'never']) {
  for (const f of ['yes', 'no', 'unknown']) out.push(`${L} ${f} ${wants(L, { letter_field: f })}`)
}
console.log(out.join('\n'))
EOF
    node "$T/letter463.js" "$S/../workflows/screen-and-prepare.js" >"$T/letter463.out" 2>&1
    check "workflow 0.46.3: a letter only where the fit check read a field that takes one" sh -c '
        [ "$(grep -c " true$" "$1")" = 2 ] && grep -q "^asked yes true$" "$1" &&
        grep -q "^always yes true$" "$1" && grep -q "^always unknown false$" "$1" &&
        grep -q "^asked unknown false$" "$1" && grep -q "^never yes false$" "$1"' _ "$T/letter463.out"
else
    echo "SKIP letters in JS: no node"
fi
check "workflow 0.46.3: the writer gets the ids that take a letter; an email application takes one" sh -c '
    grep -q "writePrompt(r.c, letterIds)" "$1" && grep -q "Cover letter, only for the jobs \${letterIds" "$1" &&
    grep -q "and yes for an application by email" "$1"' _ "$S/../workflows/screen-and-prepare.js"
check "0.46.3 text: no paid plan; drafts read back; no update_draft on a draft with files" sh -c '
    grep -q "^- Never buy or start a plan, subscription, trial or credits" "$1/RULES.md" &&
    grep -q "applies only through <the board> (paid plan)" "$1/workflows/screen-and-prepare.js" &&
    grep -q "applies only through freelancermap (paid plan)" "$1/references/sites/freelancermap.md" &&
    grep -q "read the stored draft back (.get_draft.)" "$1/RULES/hiring-steps.md" &&
    grep -q "never changed with .update_draft." "$1/RULES/hiring-steps.md" &&
    grep -q "hiring-steps.md, \"Mail\"" "$1/templates/withdrawal-email.txt" &&
    grep -q "A posting that applies by email" "$1/skills/apply/SKILL.md"' _ "$S/.."
check "0.46.3 text: bot checks, refused Submits and missing letters are the person's; a vanished form is looked up" sh -c '
    grep -q "blocked \"<what it shows>\"" "$1/RULES.md" &&
    grep -q "blocked \"<what it shows>\"" "$1/references/filling-session.md" &&
    grep -q "needs-person. \"Submit refused\"" "$1/agents/applier.md" &&
    grep -q "needs-person. \"letter\"" "$1/agents/applier.md" && grep -q "no .submit()." "$1/references/filling-applier.md" &&
    grep -q "A held form whose tab is gone" "$1/references/filling-session.md"' _ "$S/.."
check "0.46.3 text: the employer's AI rule is followed; the write skill reads the live page by job id" sh -c '
    grep -q "on AI in hiring (its careers site)" "$1/skills/write/SKILL.md" &&
    grep -q "fetch_jd.py <id> --force" "$1/skills/write/SKILL.md" &&
    ! grep -q "the draft is still written" "$1/RULES.md" &&
    ! grep -q "asks for no AI help" "$1/workflows/screen-and-prepare.js"' _ "$S/.."
# --- 0.46.4: an id on two rows refused; to-dos found; the folders build reads only what it keeps ---------------------
mkhome "$T/r464" flat
use "$T/r464"
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

hist = [{"date": "2026-11-18", "status": "found", "note": "found"},
        {"date": "2026-11-19", "status": "submitted", "note": "sent",
         "todo_dropped": [{"kind": "todo", "text": "upload the CV", "since": "2026-11-18"}]}]
jobs = [{"id": "Z1", "company": "Zeta", "title": "Platform Lead", "url": "https://example.com/z1",
         "status": "submitted", "applied": "2026-11-19", "outcome": "sent", "history": hist},
        {"id": "Z2", "company": "Zeta", "title": "Data Lead", "url": "https://example.com/z2", "status": "found",
         "outcome": "found", "todo": [{"kind": "todo", "text": "sign in", "since": "2026-11-20"}]},
        {"id": "Q1", "company": "Theta", "title": "Engineer", "url": "https://example.com/q1", "status": "skipped",
         "outcome": "fit: a hard gap", "details": "details/jobs/Q1.json"},
        {"id": "D7", "company": "Eta", "title": "Lead", "url": "https://example.com/d7", "status": "found",
         "outcome": ""},
        {"id": "D7", "company": "Iota", "title": "Manager", "url": "https://example.com/d7b", "status": "found",
         "outcome": ""}]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
cp "$H/apply/targets.json" "$T/r464-before.json"
track set D7 skipped "not now" >"$T/r464-dup.out" 2>&1
check "track 0.46.4: an id on two rows is refused, naming both, and nothing is written" sh -c '
    grep -q "^job D7 is on 2 rows (Eta: Lead; Iota: Manager): an id names one job" "$1" && cmp -s "$2" "$3"' \
    _ "$T/r464-dup.out" "$T/r464-before.json" "$H/apply/targets.json"
track show D7 >"$T/r464-show.out" 2>&1
check "track show 0.46.4: an id on two rows shows both rows (read only)" sh -c '
    [ "$(grep -c "\"id\": \"D7\"" "$1")" = 2 ] && grep -q "\"company\": \"Eta\"" "$1" &&
    grep -q "\"company\": \"Iota\"" "$1"' _ "$T/r464-show.out"
track todo Z1 done all >"$T/r464-todo.out" 2>&1
check "track todo done 0.46.4: nothing removed says where the to-dos went: the history, another row" sh -c '
    grep -q "^removed 0 to-do(s)$" "$1" &&
    grep -q "^1 to-do(s) of Z1 were dropped into its history on 2026-11-19, when it became submitted$" "$1" &&
    grep -q "^to-dos at Zeta are on: Z2 (track.py todo <id> list)$" "$1"' _ "$T/r464-todo.out"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/r464-build.out" 2>&1
check "build_app_folders 0.46.4: a skipped row's detail is never read (its missing file stops nothing)" sh -c '
    ! grep -q "does not exist beside" "$1" && [ -n "$(ls "$2"/pending 2>/dev/null)" ]' \
    _ "$T/r464-build.out" "$H/job-applications"
OV=$(ls "$H"/job-applications/pending/*/overview.md 2>/dev/null | head -n 1)
"$PY" -I -c 'import os, sys, time; os.utime(sys.argv[1], (1, 1))' "$OV"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >/dev/null 2>&1
check "build_app_folders 0.46.4: an unchanged file is not written again" \
    "$PY" -I -c 'import os, sys; sys.exit(0 if os.path.getmtime(sys.argv[1]) == 1 else 1)' "$OV"
# --- 0.46.5: every pay figure typed into a form is rounded up until its significant part ends in 0 or 5 -------------
check "paylib 0.46.5: the significant part, in the currency's salary unit, goes up to end in 0 or 5" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import paylib
cases = [((87920, "USD", "year"), 90000), ((6667, "EUR", "month"), 7000), ((14700, "EUR", "month"), 15000),
         ((220000, "TRY", "month"), 220000), ((6500, "EUR", "month"), 6500), ((6700, "EUR", "month"), 7000),
         ((75000, "EUR", "year"), 75000), ((9167, "EUR", "month"), 9500), ((487, "EUR", "day"), 500),
         ((63, "EUR", "hour"), 65), ((2640000, "TRY", "year"), 2640000), ((221001, "try", "month"), 225000),
         ((5123000, "JPY", "year"), 5150000), ((1234567, "INR", "year"), 1500000), ((45123, "SEK", "month"), 50000)]
bad = [(args, paylib.typed(*args), want) for args, want in cases if paylib.typed(*args) != want]
assert not bad, bad
try:
    paylib.typed(100, "EUR", "week")
    sys.exit("a week was accepted")
except ValueError:
    pass
' "$S"
check "fx 0.46.5: the same currency twice gives the typed figure with no rate; no --per is refused" sh -c '
    [ "$("$1" -I "$2/fx.py" 87920 USD USD --per year)" = "87920 USD a year; typed: 90000 USD" ] &&
    [ "$("$1" -I "$2/fx.py" 6,667 eur EUR --per month)" = "6,667 EUR a month; typed: 7000 EUR" ] &&
    [ "$("$1" -I "$2/fx.py" 220000 TRY TRY --per month)" = "220000 TRY a month; typed: 220000 TRY" ] &&
    ! "$1" -I "$2/fx.py" 87920 USD USD >/dev/null 2>&1' _ "$PY" "$S"
check "workflow 0.46.5: the prep and the review make every salary and pay answer the figure fx.py types" sh -c '
    grep -q "^const FX = " "$1" && grep -q "becomes the figure the form gets: run \${FX}" "$1" &&
    grep -q "a pay figure in an answer (current or expected pay) is the one \${FX} prints" "$1" &&
    grep -q "is the figure \${FX} prints after .typed:." "$1" &&
    grep -q "fx.py <amount> <from> <to> --per year|month|day|hour" "$2"' \
    _ "$S/../workflows/screen-and-prepare.js" "$S/../references/filling-session.md"
# --- 0.46.6: more fits from the catch-up's lessons, fewer fit checks wasted on hard skips -------------------------
mkhome "$T/r466" flat
use "$T/r466"
cat >"$T/grade466.json" <<'EOF'
{"jobs": [
 {"id": "T1", "action": "apply", "read": "full", "gaps": [{"kind": "stack", "what": "C#/.NET"}],
  "requirements": [{"text": "C#/.NET", "place": "title", "level": "absent"}]},
 {"id": "T2", "action": "apply", "read": "full", "gaps": [],
  "requirements": [{"text": "Rust", "place": "title", "level": "absent"}]},
 {"id": "T3", "action": "apply", "read": "full", "gaps": [{"kind": "stack", "what": "Kotlin"}],
  "requirements": [{"text": "Kotlin", "place": "title", "level": "adjacent"}]},
 {"id": "T4", "action": "apply", "read": "full", "gaps": [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "head"}],
  "requirements": [{"text": "Go", "place": "title", "level": "absent"}]}]}
EOF
"$PY" -I - "$S" "$T/grade466.json" >"$T/grade466-py.out" <<'PYEOF'
import json
import sys

sys.path.insert(0, sys.argv[1])
import choices

for j in json.load(open(sys.argv[2], encoding="utf-8"))["jobs"]:
    g, why = choices.grade(j)
    print(" | ".join([j["id"], g, why]))
PYEOF
check "grade 0.52.0: a title whose only stack the record lacks is a hard gap; adjacent stays normal" sh -c '
    grep -q "^T1 |  | a hard gap: the title asks C#/.NET, absent from the record$" "$1" &&
    grep -q "^T2 |  | a hard gap: the title asks Rust, absent" "$1" && grep -q "^T3 | normal | $" "$1" &&
    grep -q "^T4 |  | a hard gap: the title asks Go, absent" "$1"' _ "$T/grade466-py.out"
if command -v node >/dev/null 2>&1; then
    cat >"$T/grade466.js" <<'EOF'
const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8')
const part = src.slice(src.indexOf('const SOFT = '), src.indexOf('const CHANNEL_NOTES'))
const gradeOf = new Function('A', part + '; return gradeOf')({ applyFits: 'normal', longShots: 0 })
for (const j of JSON.parse(fs.readFileSync(process.argv[3], 'utf8')).jobs) console.log([j.id, ...gradeOf(j)].join(' | '))
EOF
    node "$T/grade466.js" "$S/../workflows/screen-and-prepare.js" "$T/grade466.json" >"$T/grade466-js.out" 2>&1
    check "grade 0.46.6: the workflow (JS) grades a title stack the record lacks as choices.py does" \
        diff --strip-trailing-cr "$T/grade466-py.out" "$T/grade466-js.out"
else
    echo "SKIP title-stack grade in JS: no node"
fi
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

def job(i, title, note, location):
    return {"id": i, "company": "Lambda", "title": title, "url": f"https://example.com/{i}", "status": "skipped",
            "note": note, "location": location,
            "history": [{"date": "2026-11-12", "status": "skipped", "note": note}]}

jobs = [job("W1", "Platform Lead", "fit: weak fit: Kubernetes in production", "Rome, Italy"),
        job("W2", "Data Lead", "fit: weak fit: 8+ years asked", "Oslo, Norway"),
        job("W3", "QA Lead", "the person: weak fit for me", "Rome, Italy")]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
echo "PLACES=Rome" >>"$ENVF"
track reopen >"$T/r466-plain.out" 2>&1
track reopen --weak >"$T/r466-weak.out" 2>&1
track reopen --weak --apply --per-day 15 >"$T/r466-apply.out" 2>&1
check "track reopen --weak 0.46.6: an old weak skip inside the places comes back for a fresh fit check; none without --weak" sh -c '
    grep -q "^nothing to reopen" "$1" &&
    grep -q "^W1 | Lambda | Platform Lead | the score grade (before 0.46.0) no longer cuts it$" "$2" &&
    ! grep -q "^W[23] " "$2" && grep -q "^1 left skipped: outside the person.s places now$" "$2" &&
    grep -q "^1 to reopen; dry run: nothing was changed (reopen --weak --apply does it)$" "$2" &&
    grep -q "^reopened 1: the next run takes 1" "$3" &&
    "$4" -I "$5/dq.py" "$6" "[(j[\"id\"], j[\"status\"]) for j in R[\"jobs\"] if j.get(\"reopened\")] == [(\"W1\", \"found\")]"' \
    _ "$T/r466-plain.out" "$T/r466-weak.out" "$T/r466-apply.out" "$PY" "$T" "$H/apply/targets.json"
check "collect 0.46.6: Postings in an any-mode city pass a LinkedIn remote search's text gate; Full Remote reads as Remote" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
c.PLACES, c.NOT_PLACES = ["lisbon"], []
li = {"source": "linkedin", "mode": "remote"}
assert c.remote_gate(li, "Lisbon, Portugal (Hybrid)") is False
assert c.remote_gate(li, "Berlin, Germany") is True and c.remote_gate(li, "Remote, Lisbon") is True
assert c.remote_gate({"source": "greenhouse", "mode": "remote"}, "Berlin") is False
for place in ("Full Remote", "Fully remote", "100% Remote", "Fully-Remote"):
    assert c.place_ok(place, c.PLACES, []), place
assert not c.place_ok("Remote, Germany", c.PLACES, ["europe"])
' "$S"
check "collect 0.46.6: a Remote Rocketship posting is placed in its own countries; a language the record lacks leaves it out" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c, jsenv
c.ENV = jsenv.load(sys.argv[2])
c.PLACES, c.NOT_PLACES = ["lisbon"], []
jobs = [{"roleTitle": "Engineering Manager", "company": {"name": "Acme"}, "locationType": "remote",
         "locationCountries": ["Poland", "Malta"], "location": "Poland", "url": "https://example.com/a"},
        {"roleTitle": "Platform Lead", "company": {"name": "Beta"}, "locationType": "remote", "location": "Portugal",
         "url": "https://example.com/b"},
        {"roleTitle": "Data Lead", "company": {"name": "Gamma"}, "locationType": "remote", "requiredLanguages": ["German"],
         "url": "https://example.com/c"},
        {"roleTitle": "QA Lead", "company": {"name": "Delta"}, "locationType": "remote", "url": "https://example.com/d"}]
out = c.feed_postings("remoterocketship", {"jobs": jobs}, "europe")
places = [p[2] for p in out]
assert places == ["Remote, Poland, Malta", "Remote, Portugal", "Remote, Europe"], places
assert c.LANGUAGE_LEFT == {"German": 1}, c.LANGUAGE_LEFT
assert not c.place_ok(places[0], c.PLACES, ["portugal", "europe"]) and c.place_ok(places[1], c.PLACES, ["portugal"])
c.LANGUAGES = c.language_words("Deutsch (C1)") | c.language_words("English")
assert c.language_ok({"requiredLanguages": ["German", "English"]}) and not c.language_ok({"requiredLanguages": ["Dutch"]})
' "$S" "$ENVF"
searches add "Remote Rocketship Europe" "engineering manager" source=remoterocketship board=europe >/dev/null 2>&1
searches add "Remote Rocketship Portugal" "engineering manager" source=remoterocketship board=portugal >/dev/null 2>&1
mkdir -p "$T/r466-src"
"$PY" -I - "$T/r466-src" <<'PYEOF'
import json
import os
import sys

for board in ("europe", "portugal"):
    job = {"id": 1, "roleTitle": "Engineering Manager", "company": {"name": "Acme " + board}, "locationType": "remote",
           "url": f"https://example.com/{board}", "created_at": "2026-11-20T10:00:00Z"}
    data = {"props": {"pageProps": {"initialJobOpenings": [job]}}, "query": {"jobsInput": "engineering-manager"}}
    with open(os.path.join(sys.argv[1], f"remoterocketship-{board}.json"), "w", encoding="utf-8") as f:
        f.write('<html><script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + "</script></html>")
PYEOF
SECOND=$("$PY" -I -c 'import json, sys; d = json.load(open(sys.argv[1], encoding="utf-8")); print(max(r["id"] for r in d["searches"]))' "$H/apply/searches.json")
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r466-src" --rows "$SECOND,999" --env "$ENVF" >"$T/r466-rows.out" 2>&1
check "collect --rows 0.46.6: a widening round reads only its own rows and names a listed one that is not due" sh -c '
    grep -q "^search $2 Remote Rocketship Portugal: " "$1" && ! grep -q "^search [0-9]* Remote Rocketship Europe" "$1" &&
    grep -q "^--rows: not due, not read: 999" "$1"' _ "$T/r466-rows.out" "$SECOND"
check "0.46.6 text: the search stop rule, the title stack in the fit prompt and the grade, reopen --weak" sh -c '
    grep -q "stops after 3 rounds in a row below the best round.s real fits" "$1/skills/search/SKILL.md" &&
    grep -q "is \"absent\", never \"adjacent\": example, C#/.NET in the title" "$1/workflows/screen-and-prepare.js" &&
    grep -q "record without Kafka is a long-shot" "$1/references/choices.md" &&
    grep -q "^python -I track.py reopen \[--weak\]" "$1/scripts/track.py"' _ "$S/.."
# --- 0.46.7: the catch-up's lessons on applying and records -------------------------------------------------------
check "reposts 0.46.7: a title's Stack names nothing of the role: two links of one job match" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import reposts
assert reposts.title_key("Engineering Manager (Java/Kotlin Stack)") == reposts.title_key("Engineering Manager (Java/Kotlin)")
assert reposts.title_key("Engineering Manager (Java)") != reposts.title_key("Engineering Manager (Go)")
' "$S"
mkhome "$T/r467" flat
use "$T/r467"
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

long_name = "Omega Holding International Banking and Payments Services Group"
def job(i, title, status, applied=""):
    return {"id": i, "company": long_name, "title": title, "url": f"https://example.com/{i}", "status": status,
            "note": "sent" if status == "submitted" else "found", "applied": applied,
            "history": [{"date": "2026-11-21", "status": status, "note": "x"}]}

jobs = [job("X1", "Engineering Manager, Payments", "submitted", "2026-11-21"),
        job("X2", "Engineering Manager, Lending", "submitted", "2026-11-21"),
        job("Y1", "Data Lead", "found")]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I -c 'import sys; open(sys.argv[1], "w", encoding="utf-8").write("Y1\tskipped\tnot now\nZZ\tskipped\tgone\nX1\tbogus\tz\n")' "$T/r467-lines.tsv"
track set --file "$T/r467-lines.tsv" >"$T/r467-set.out" 2>&1
check "track set --file 0.46.7: the lines it can are written; an unknown id and a wrong status are named, not fatal" sh -c '
    grep -q "^set --file: line 2, ZZ, not changed: no such job$" "$1" &&
    grep -q "^set --file: line 3, X1, not changed: no status .bogus.$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[j[\"status\"] for j in R[\"jobs\"] if j[\"id\"] == \"Y1\"] == [\"skipped\"]"' \
    _ "$T/r467-set.out" "$PY" "$T" "$H/apply/targets.json"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/r467-build.out" 2>&1
check "build_app_folders 0.51.0: two roles whose names are cut get two folders, each with its id" sh -c '
    [ "$(ls "$1"/pending | wc -l)" -eq 2 ] && ls "$1"/pending | grep -q " (X2)$" && ls "$1"/pending | grep -q " (X1)$"' \
    _ "$H/job-applications"
"$PY" -I "$S/check_setup.py" --env "$ENVF" >"$T/r467-setup.out" 2>&1
check "check_setup 0.46.7: an unset draft_answers is named, with the command that sets it" \
    grep -q "Setting draft_answers - not set, so no essay is drafted" "$T/r467-setup.out"
check "0.46.7 text: application limits, a form-only pay band, the end-list title, no createIfEmpty, the new site notes" sh -c '
    grep -q "states an application limit" "$1/skills/apply/SKILL.md" &&
    grep -q "A pay band only the form shows" "$1/references/filling-session.md" &&
    grep -q "Jane: Acme end list" "$1/RULES.md" && grep -q "Never call .tabs_context_mcp. with .createIfEmpty." "$1/agents/applier.md" &&
    for f in himalayas indeed bamboohr; do grep -q "^- Draft: " "$1/references/sites/$f.md" || exit 1; done &&
    grep -q "Turnstile on Apply" "$1/references/sites/dover.md" && grep -q "comboboxes" "$1/references/sites/smartrecruiters.md"' \
    _ "$S/.."
# --- 0.46.8: an other-language role is a skip at every level; fits waiting to be sent are graded again --------------
mkhome "$T/r468" old
use "$T/r468"
"$PY" -I "$S/choices.py" fit --set work_languages=Cobol --env "$ENVF" >"$T/r468-badset.out" 2>&1
"$PY" -I "$S/check_setup.py" --env "$ENVF" >"$T/r468-setup0.out" 2>&1
"$PY" -I "$S/choices.py" fit --set work_languages=java --env "$ENVF" >"$T/r468-set.out" 2>&1
"$PY" -I "$S/check_setup.py" --all --env "$ENVF" >"$T/r468-setup1.out" 2>&1
"$PY" -I "$S/choices.py" fit --env "$ENVF" >"$T/r468-fit.json" 2>&1
check "choices fit --set 0.46.8: work_languages is written by the list's names and read back; no main language is refused" sh -c '
    grep -q "^not a main language: Cobol" "$1" && grep -q "^work_languages=Java in " "$2" &&
    "$3" -I -c "import json, sys; d = json.load(open(sys.argv[1], encoding=\"utf-8\")); assert d[\"work_languages\"] == [\"Java\"] and \"Go\" in d[\"languages\"]" "$4"' \
    _ "$T/r468-badset.out" "$T/r468-set.out" "$PY" "$T/r468-fit.json"
{ cat "$ENVF"; echo "FIT_SETTINGS=apply/bad-fit.json"; } >"$H/bad-fit.env"
echo '{"languages": {"Go": "Go"}}' >"$H/apply/bad-fit.json"
"$PY" -I "$S/choices.py" fit --env "$H/bad-fit.env" >"$T/r468-badfit.out" 2>&1
"$PY" -I "$S/check_setup.py" --env "$H/bad-fit.env" >"$T/r468-badfit-setup.out" 2>&1
check "fit settings 0.46.8: a languages entry of the wrong shape is refused by name; check_setup reports it, no crash" sh -c '
    grep -q "languages Go: each is \[pattern, flags\], two strings" "$1" &&
    grep -q "^FAIL  Fit settings (FIT_SETTINGS) - .*languages Go: each is" "$2" && grep -q "CV versions" "$2"' \
    _ "$T/r468-badfit.out" "$T/r468-badfit-setup.out"
check "check_setup 0.46.8: work_languages unset is a WARN naming the command; set, it is OK" sh -c '
    grep -q "^WARN  Fit setting work_languages - not set" "$1" && grep -q "choices.py fit --set work_languages=" "$1" &&
    grep -q "^OK    Fit setting work_languages - Java$" "$2"' _ "$T/r468-setup0.out" "$T/r468-setup1.out"
# The four shapes of 21-22 Nov (made-up employers and words), then roles that stay fits.
"$PY" -I - "$T/grade468.json" <<'PYEOF'
import json
import sys

def job(i, title, reqs, gaps=(), read="full"):
    return {"id": i, "title": title, "action": "apply", "read": read, "must_haves": ["x"], "gaps": list(gaps),
            "requirements": [{"text": t, "place": p, "level": lv} for t, p, lv in reqs]}

stack = lambda what: {"kind": "stack", "what": what}  # noqa: E731
jobs = [
    job("G1", "Lead Golang Software Engineer, Billing",
        [("Lead Golang Software Engineer (lead level)", "title", "hands_on"), ("Golang (title)", "title", "absent"),
         ("Experience with software development in Golang", "must", "absent")], [stack("Golang")]),
    job("G2", "Senior Software Engineer, Go SDK",
        [("Senior Software Engineer, Go SDK", "title", "absent"), ("Deep Go expertise", "must", "absent"),
         ("Beyond Go, one more of our client languages (Python, JavaScript, Java)", "must", "hands_on")],
        [stack("Go SDK"), stack("Go concurrency"), stack("A Go module others use"), stack("Go runtime")]),
    job("G3", "Staff Software Engineer, Golang",
        [("Golang", "title", "absent"), ("Deep proficiency in Go", "must", "absent")],
        [stack("Go"), {"kind": "scope", "what": "staff"}]),
    job("G4", "Staff Software Engineer for Identity (Go/Golang)",
        [("Go/Golang (title)", "title", "absent"), ("Using Go and Python", "must", "absent")],
        [stack("Go"), {"kind": "scope", "what": "staff"}, {"kind": "domain", "what": "identity", "closest": "none"}]),
    job("N1", "Senior Java Engineer", [("Java and Python", "must", "hands_on"), ("Python scripting", "must", "adjacent")],
        [stack("Python")]),
    job("N2", "Tech Lead", [("One modern stack (.NET, Python, Go or similar)", "must", "hands_on")]),
    job("N3", "Go-to-market Engineer", [("Java", "must", "hands_on")]),
    job("N4", "Backend Lead", [("Java", "must", "hands_on"), ("Go", "nice", "absent")]),
    job("N5", "Backend Engineer (Java/Kotlin)", [("Kotlin", "must", "adjacent")], [stack("Kotlin")]),
    job("U1", "Staff Golang Engineer", [], read="summary"),
]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I - "$S" "$T/grade468.json" "$T/r468-fit.json" >"$T/grade468-py.out" 2>"$T/grade468-py.err" <<'PYEOF'
import json
import sys

sys.path.insert(0, sys.argv[1])
import choices

fit = json.load(open(sys.argv[3], encoding="utf-8"))
for j in json.load(open(sys.argv[2], encoding="utf-8"))["jobs"]:
    print(" | ".join([j["id"], *choices.grade(j, "normal", fit, 0)]))
    print(" | ".join([j["id"], *choices.grade(j, "normal", None, 0)]), file=sys.stderr)  # no work_languages
PYEOF
check "grade 0.46.8: the four Go shapes are a hard gap with work_languages Java; a Java role asking Python stays a fit" sh -c '
    grep -q "^G1 |  | a hard gap: other-language role (title: Go; must-haves: Go): no work use in the record$" "$1" &&
    grep -q "^G2 |  | a hard gap: other-language role (title: Go): no work use in the record$" "$1" &&
    grep -q "^G3 |  | a hard gap: other-language role (title: Go; must-haves: Go): no work use in the record$" "$1" &&
    grep -q "^G4 |  | a hard gap: other-language role (title: Go; must-haves: Go, Python): no work use in the record$" "$1" &&
    grep -q "^U1 |  | a hard gap: other-language role (title: Go): no work use in the record$" "$1" &&
    grep -q "^N1 | normal | $" "$1" && grep -q "^N2 | high | $" "$1" && grep -q "^N3 | high | $" "$1" &&
    grep -q "^N4 | high | $" "$1" && grep -q "^N5 | normal | $" "$1" &&
    grep -q "^G1 | long-shot | " "$2" && ! grep -q "other-language" "$2"' _ "$T/grade468-py.out" "$T/grade468-py.err"
if command -v node >/dev/null 2>&1; then
    cat >"$T/grade468.js" <<'EOF'
const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8')
const part = src.slice(src.indexOf('const SOFT = '), src.indexOf('const CHANNEL_NOTES'))
const fit = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'))
const [gradeOf, rawGrade] = new Function('A', part + '; return [gradeOf, rawGrade]')({ applyFits: 'normal', longShots: 0, fit })
const jobs = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')).jobs
for (const j of jobs) console.log([j.id, ...gradeOf(j)].join(' | '))
console.error(jobs.map(j => rawGrade(j)).join(','))
EOF
    node "$T/grade468.js" "$S/../workflows/screen-and-prepare.js" "$T/grade468.json" "$T/r468-fit.json" \
        >"$T/grade468-js.out" 2>"$T/grade468-js.err"
    check "grade 0.46.8: the workflow (JS) grades every case as choices.py does, from the languages in args.fit" \
        diff --strip-trailing-cr "$T/grade468-py.out" "$T/grade468-js.out"
    check "grade 0.46.8: the run's raw grade of an other-language role is hard" \
        grep -q "^hard,hard,hard,hard,normal,high,high,high,normal,hard$" "$T/grade468-js.err"
else
    echo "SKIP other-language grade in JS: no node"
fi
check "collect 0.46.8: a title alone that makes an other-language role is left out with the fit check's words" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import choices, collect_postings as c
posts = [{"id": "P1", "title": "Staff Golang Engineer"}, {"id": "P2", "title": "Staff Java Engineer"},
         {"id": "P3", "title": "Go-to-market Manager"}]
left = c.language_left(posts, dict(choices.FIT_DEFAULTS, work_languages=["Java"]))
assert left == {"P1": "fit: a hard gap: other-language role (title: Go): no work use in the record"}, left
assert c.language_left(posts, choices.FIT_DEFAULTS) == {}
assert choices.languages_in("Go the extra mile; Go live; JavaScript", choices.LANGUAGES) == ["JavaScript"]
' "$S"
# Stored fits in a split company tracker: one waiting Go role, one sent, two cuts, one Java role waiting.
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

go_reqs = [{"text": "Golang (title)", "place": "title", "level": "absent"},
           {"text": "Golang", "place": "must", "level": "absent"}]

def job(i, title, status, prep, note):
    return {"id": i, "title": title, "url": f"https://example.com/{i}", "status": status, "outcome": note,
            "applied": "2026-11-21" if status == "submitted" else "", "grade": prep.get("grade", ""),
            "history": [{"date": "2026-11-21", "status": status, "outcome": note}], "prep": dict(prep, id=i, title=title)}

fit = {"action": "apply", "grade": "normal", "read": "full", "gaps": [{"kind": "stack", "what": "Golang"}],
       "requirements": go_reqs}
cut = "long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): Kubernetes; staff"
companies = [
    {"name": "Acme Go", "verdict": "allow", "jobs": [
        job("R1", "Lead Golang Engineer", "pending", fit, "fit: apply"),
        job("R2", "Staff Go Engineer", "submitted", fit, "sent 21 Nov"),
        job("R3", "Senior Go Engineer", "skipped", dict(fit, action="skip", grade="long-shot", reason=cut), "fit: " + cut)]},
    {"name": "Examplia", "verdict": "allow", "jobs": [
        job("R4", "Java Lead", "pending", {"action": "apply", "grade": "normal", "read": "full",
                                          "gaps": [{"kind": "stack", "what": "Kafka"}],
                                          "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]},
            "fit: apply"),
        job("R5", "Platform Lead", "skipped", {"action": "skip", "grade": "long-shot", "read": "full", "reason": cut,
                                              "gaps": [{"kind": "stack", "what": "Kubernetes"}, {"kind": "scope", "what": "staff"}],
                                              "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]},
            "fit: " + cut),
        # a cut the person chose to send over: weak today, but only a hard gap changes it
        job("R6", "Data Platform Lead", "pending", {"action": "skip", "grade": "long-shot", "read": "full", "reason": cut,
                                                   "gaps": [{"kind": "stack", "what": "Kubernetes"}, {"kind": "scope", "what": "staff"},
                                                            {"kind": "domain", "what": "ads", "closest": "none"}],
                                                   "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]},
            "the person: send it")]}]
json.dump({"companies": companies}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
echo "LONG_SHOTS_PER_DAY=3" >>"$ENVF"
track split --apply >/dev/null 2>&1
track regrade >"$T/r468-regrade.out" 2>&1
track regrade --apply >"$T/r468-apply.out" 2>&1
track reopen >"$T/r468-reopen.out" 2>&1
check "track regrade 0.46.8: a dry run names the waiting Go role and counts the sent one; it changes nothing" sh -c '
    grep -q "^R1 | Acme Go | Lead Golang Engineer | pending -> skipped | a hard gap: other-language role (title: Go; must-haves: Go)" "$1" &&
    grep -q "^regrade: 3 waiting to be sent with a stored fit: 1 a skip now, 0 grade(s) changed, 2 unchanged; 1 sent are a hard gap" "$1" &&
    grep -q "^dry run: nothing was changed (regrade --apply does it)$" "$1" && ! grep -q "^R[23456] " "$1"' _ "$T/r468-regrade.out"
check "track regrade --apply 0.46.8: the waiting Go role is skipped with the reason; the sent, the Java role and an override stay" sh -c '
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.jobs.id=R1.status eq skipped &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.0.jobs.id=R2.status eq submitted &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.1.jobs.id=R4.status eq pending &&
    "$1" -I "$2/q.py" "$3/apply/targets.json" companies.1.jobs.id=R6.status eq pending &&
    "$1" -I "$2/q.py" "$3/apply/details/jobs/R6.json" prep.grade eq long-shot &&
    "$1" -I "$2/q.py" "$3/apply/details/jobs/R1.json" prep.regraded eq "$(date +%F)" &&
    "$1" -I "$2/dq.py" "$3/apply/targets.json" "R[\"companies\"][0][\"jobs\"][0][\"outcome\"].startswith(\"fit: a hard gap: other-language role\")"' \
    _ "$PY" "$T" "$H"
check "track reopen 0.46.8: a cut whose stored fit is a hard gap today stays skipped; the other comes back" sh -c '
    grep -q "^1 left skipped: a hard gap under today.s fit rules$" "$1" &&
    grep -q "^R5 | Examplia | Platform Lead | LONG_SHOTS_PER_DAY no longer cuts it$" "$1" && ! grep -q "^R3 " "$1"' \
    _ "$T/r468-reopen.out"
check "0.46.8 text: the rule in the fit prompt and the choices; regrade first in plan and apply; the tools list" sh -c '
    grep -q "an other-language role at every level" "$1/workflows/screen-and-prepare.js" &&
    grep -q "An other-language role, at every level" "$1/references/choices.md" &&
    grep -q "First .track.py regrade --apply." "$1/skills/plan/SKILL.md" &&
    grep -q "First .track.py regrade --apply." "$1/skills/apply/SKILL.md" &&
    grep -q "regrade (the fits" "$1/RULES/tools.md" && grep -q "\"work_languages\"" "$1/templates/fit-settings-example.json"' \
    _ "$S/.."
# --- 0.47.0: platform titles, hires_in, not a job; add --file and any finder's backlog; track.py role, regrade holds --
mkhome "$T/r470" old
use "$T/r470"
{ echo "PLACES=Rome"; echo "REMOTE_REGIONS=Italy, EU"; echo "NOT_PLACES=Turin"; } >>"$ENVF"
"$PY" -I "$S/choices.py" fit --set work_languages=Java --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/choices.py" fit --env "$ENVF" >"$T/r470-fit.json" 2>&1
check "choices fit 0.47.0: the fit settings carry the platforms and the person's places as their scope" "$PY" -I -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
assert "Android" in d["platforms"] and "Go" in d["languages"], sorted(d)
assert d["scope"] == {"places": ["rome"], "regions": ["italy", "eu"], "not_places": ["turin"]}, d["scope"]
' "$T/r470-fit.json"
{ cat "$ENVF"; echo "FIT_SETTINGS=apply/fit-android.json"; } >"$H/android.env"
"$PY" -I "$S/choices.py" fit --set work_languages=Java,android --env "$H/android.env" >"$T/r470-android.out" 2>&1
"$PY" -I "$S/choices.py" fit --env "$H/android.env" >"$T/r470-android.json" 2>&1
check "choices fit --set 0.47.0: work_languages may name a platform, stored by the list's name; its titles stay fits" "$PY" -I -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import choices
fit = json.load(open(sys.argv[3], encoding="utf-8"))
assert open(sys.argv[2], encoding="utf-8").read().startswith("work_languages=Java,Android in "), "set"
assert fit["work_languages"] == ["Java", "Android"], fit["work_languages"]
assert choices.other_language({"title": "Senior Android Engineer"}, fit) == ""
assert choices.other_language({"title": "Senior iOS Engineer"}, fit).startswith("other-language role (title: iOS)")
' "$S" "$T/r470-android.out" "$T/r470-android.json"
{ cat "$ENVF"; echo "FIT_SETTINGS=apply/bad-platform.json"; } >"$H/bad-platform.env"
echo '{"platforms": {"Android": "android"}}' >"$H/apply/bad-platform.json"
{ cat "$ENVF"; echo "FIT_SETTINGS=apply/bad-pattern.json"; } >"$H/bad-pattern.env"
echo '{"platforms": {"Broken": ["(", ""]}}' >"$H/apply/bad-pattern.json"
"$PY" -I "$S/choices.py" fit --env "$H/bad-platform.env" >"$T/r470-badplat.out" 2>&1
"$PY" -I "$S/check_setup.py" --env "$H/bad-pattern.env" >"$T/r470-badpat.out" 2>&1
check "fit settings 0.47.0: a platforms entry of the wrong shape, or a pattern that does not compile, is named" sh -c '
    grep -q "platforms Android: each is \[pattern, flags\], two strings" "$1" &&
    grep -q "^FAIL  Fit settings (FIT_SETTINGS) - fit settings: platforms .Broken.: not a valid pattern" "$2"' \
    _ "$T/r470-badplat.out" "$T/r470-badpat.out"
# Platform titles and hires_in, made-up roles; the person: Java, places Rome, remote regions Italy and the EU, Turin ruled out.
"$PY" -I - "$T/grade470.json" <<'PYEOF'
import json
import sys

def job(i, title, reqs=(("Java", "must", "hands_on"),), hires=None, gaps=()):
    out = {"id": i, "title": title, "action": "apply", "read": "full", "must_haves": ["x"], "gaps": list(gaps),
           "requirements": [{"text": t, "place": p, "level": lv} for t, p, lv in reqs]}
    if hires is not None:
        out["hires_in"] = hires
    return out

jobs = [
    job("A1", "Senior Android Engineer"),
    job("A2", "Java Developer (Android)"),
    job("A3", "Frontend Engineer (React)"),
    job("A4", "Full Stack Engineer (Java, React)"),
    job("A5", "SAP ABAP Developer"),
    job("A6", "Java Developer", (("Java", "must", "hands_on"), ("Salesforce integrations", "must", "absent")),
        gaps=[{"kind": "stack", "what": "Salesforce"}]),
    job("A7", "Reactive Systems Engineer"),
    job("A8", "Senior React Developer"),
    job("H1", "Backend Engineer", hires=["Poland"]),
    job("H2", "Backend Engineer", hires=["Poland", "Italy"]),
    job("H3", "Backend Engineer", hires=["Worldwide"]),
    job("H4", "Backend Engineer", hires=[]),
    job("H5", "Backend Engineer", hires=["Turin, Italy"]),
    job("H6", "Backend Engineer", hires=["EU"]),
    job("H7", "Backend Engineer", hires=["Europe"]),
]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I - "$S" "$T/grade470.json" "$T/r470-fit.json" >"$T/grade470-py.out" 2>"$T/grade470-py.err" <<'PYEOF'
import json
import sys

sys.path.insert(0, sys.argv[1])
import choices

fit = json.load(open(sys.argv[3], encoding="utf-8"))
for j in json.load(open(sys.argv[2], encoding="utf-8"))["jobs"]:
    print(" | ".join([j["id"], *choices.grade(j, "normal", fit, 0)]))
    print(" | ".join([j["id"], *choices.grade(j, "normal", None, 0)]), file=sys.stderr)  # no work languages, no places
PYEOF
check "grade 0.47.0: platform titles are other-language roles, the title only; a posting hiring only elsewhere is a hard gap" sh -c '
    grep -q "^A1 |  | a hard gap: other-language role (title: Android): no work use in the record$" "$1" &&
    grep -q "^A2 | high | $" "$1" &&
    grep -q "^A3 |  | a hard gap: other-language role (title: Frontend): no work use in the record$" "$1" &&
    grep -q "^A4 | high | $" "$1" && grep -q "^A5 |  | a hard gap: other-language role (title: SAP): no work" "$1" &&
    grep -q "^A6 | normal | $" "$1" && grep -q "^A7 | high | $" "$1" && grep -q "^A8 | high | $" "$1" &&
    grep -q "^H1 |  | a hard gap: hires only in Poland, outside the person.s places$" "$1" &&
    grep -q "^H2 | high | $" "$1" && grep -q "^H3 | high | $" "$1" && grep -q "^H4 | high | $" "$1" &&
    grep -q "^H5 |  | a hard gap: hires only in Turin, Italy, outside the person.s places$" "$1" &&
    grep -q "^H6 | high | $" "$1" && grep -q "^H7 | high | $" "$1" &&
    ! grep -q "other-language\|hires only" "$2"' _ "$T/grade470-py.out" "$T/grade470-py.err"
if command -v node >/dev/null 2>&1; then
    node "$T/grade468.js" "$S/../workflows/screen-and-prepare.js" "$T/grade470.json" "$T/r470-fit.json" \
        >"$T/grade470-js.out" 2>"$T/grade470-js.err"
    check "grade 0.47.0: the workflow (JS) grades every case as choices.py does, from args.fit's platforms and scope" \
        diff --strip-trailing-cr "$T/grade470-py.out" "$T/grade470-js.out"
    check "grade 0.47.0: the run's raw grade of a platform title and of a posting hiring elsewhere is hard" \
        grep -q "^hard,high,hard,high,hard,normal,high,high,hard,high,high,high,hard,high,high$" "$T/grade470-js.err"
else
    echo "SKIP platform and hires_in grades in JS: no node"
fi
check "collect 0.47.0: a platform title alone is left out with the fit check's words; React is no platform; a work language keeps it" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import choices, collect_postings as c
posts = [{"id": "P1", "title": "Senior Android Engineer"}, {"id": "P2", "title": "Java Developer (Android)"},
         {"id": "P3", "title": "Senior React Developer"}]
left = c.language_left(posts, dict(choices.FIT_DEFAULTS, work_languages=["Java"]))
assert left == {"P1": "fit: a hard gap: other-language role (title: Android): no work use in the record"}, left
assert sorted(choices.PLATFORMS) == ["Android", "Flutter", "Frontend", "SAP", "Salesforce", "ServiceNow", "iOS"], sorted(choices.PLATFORMS)
' "$S"
# track.py add --file: a search file with a new job, a known link, a known id, one with no id, one with no link.
"$PY" -I - "$T/r470-new.json" <<'PYEOF'
import json
import sys

json.dump({"companies": [
    {"name": "Acme Corp", "jobs": [
        {"id": "P0000001", "title": "Platform Engineer", "url": "https://example.com/p1",
         "apply_url": "https://example.com/apply/p1", "location": "Remote, Italy", "date": "2026-11-20",
         "found_by": "script:himalayas-search:Italy"},
        {"id": "P0000002", "title": "Engineer again", "url": "https://EXAMPLE.com/j1/"},
        # LinkedIn links whose job number is in the query are two jobs; an apply link J1 has too names no twin.
        {"id": "P0000003", "title": "Data Engineer", "url": "https://www.linkedin.com/jobs/search/?currentJobId=111"},
        {"id": "P0000004", "title": "QA Engineer", "url": "https://www.linkedin.com/jobs/search/?currentJobId=222"},
        {"id": "P0000005", "title": "Support Engineer", "url": "https://example.com/s5",
         "apply_url": "https://example.com/apply/1"}]},
    {"name": "Zeta Labs", "jobs": [
        {"id": "J3", "title": "Designer", "url": "https://example.com/other"},
        {"title": "Backend Engineer", "url": "https://example.com/z1"},
        {"id": "P0000009", "title": "No Link Engineer"}]}]}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
track add --file "$T/r470-new.json" >"$T/r470-add.out" 2>&1
track add --file "$T/r470-new.json" >"$T/r470-add2.out" 2>&1
check "track add --file 0.47.0: new jobs are found with their fields; a known id or link, and a job with no link, are named" sh -c '
    grep -q "^added 5 found job(s) from r470-new.json$" "$1" &&
    grep -q "^already tracked: P0000002 | Acme Corp | Engineer again (as J1)$" "$1" &&
    grep -q "^already tracked: J3 | Zeta Labs | Designer$" "$1" &&
    grep -q "^add --file: left out, no employer, title or link: P0000009$" "$1" &&
    grep -q "^add --file: nothing new in r470-new.json$" "$2" &&
    "$3" -I "$4/dq.py" "$5" "[(j[\"status\"], j[\"found_by\"], j[\"apply_url\"], j[\"location\"], j[\"date\"]) for c in R[\"companies\"] if c[\"name\"] == \"Acme Corp\" for j in c[\"jobs\"] if j[\"id\"] == \"P0000001\"] == [(\"found\", \"script:himalayas-search:Italy\", \"https://example.com/apply/p1\", \"Remote, Italy\", \"2026-11-20\")]" &&
    "$3" -I "$4/dq.py" "$5" "[(j[\"id\"], j[\"found_by\"], j[\"history\"][0][\"outcome\"]) for c in R[\"companies\"] if c[\"name\"] == \"Zeta Labs\" for j in c[\"jobs\"]] == [(\"P\" + __import__(\"hashlib\").sha1(b\"https://example.com/z1\").hexdigest()[:8], \"file:r470-new.json\", \"added from r470-new.json\")]"' \
    _ "$T/r470-add.out" "$T/r470-add2.out" "$PY" "$T" "$H/apply/targets.json"
searches add "Beta careers" "analyst" alert=no >/dev/null 2>&1
mkdir -p "$T/r470-src"
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r470-src" --out "$T/r470-search.json" --env "$ENVF" \
    >"$T/r470-collect.out" 2>&1
check "collect 0.47.0: a found job never prepared joins the funnel whoever found it; a discovery source's keeps its note" sh -c '
    "$1" -I "$2/dq.py" "$3" "sorted(j[\"id\"] for c in R[\"companies\"] for j in c[\"jobs\"]) == sorted([\"E1\", \"J3\", \"P0000001\", \"P0000003\", \"P0000004\", \"P0000005\", \"P\" + __import__(\"hashlib\").sha1(b\"https://example.com/z1\").hexdigest()[:8]])" &&
    "$1" -I "$2/dq.py" "$3" "[(j.get(\"apply_url\"), bool(j.get(\"apply_note\"))) for c in R[\"companies\"] for j in c[\"jobs\"] if j[\"id\"] == \"P0000001\"] == [(\"\", True)]"' \
    _ "$PY" "$T" "$T/r470-search.json"
# track.py role and the regrade guard, on a split company tracker: rows the person works on are held, never skipped.
mkhome "$T/r470r" old
use "$T/r470r"
"$PY" -I "$S/choices.py" fit --set work_languages=Java --env "$ENVF" >/dev/null 2>&1
"$PY" -I - "$H/apply/targets.json" "$H/apply/pipeline.json" <<'PYEOF'
import json
import sys

go = {"action": "apply", "grade": "normal", "read": "full", "gaps": [{"kind": "stack", "what": "Golang"}],
      "requirements": [{"text": "Golang (title)", "place": "title", "level": "absent"},
                       {"text": "Golang", "place": "must", "level": "absent"}]}

def job(i, title, status, **more):
    note = "sent 20 Nov" if status == "submitted" else "fit: apply"
    return dict({"id": i, "title": title, "url": f"https://example.com/{i}", "status": status, "outcome": note,
                 "applied": "2026-11-20" if status == "submitted" else "", "grade": "normal",
                 "history": [{"date": "2026-11-20", "status": status, "outcome": note}],
                 "prep": dict(go, id=i, title=title)}, **more)

todo = lambda kind, text: [{"kind": kind, "text": text, "since": "2026-11-22"}]  # noqa: E731
companies = [
    {"name": "Lambda Talent", "verdict": "allow", "jobs": [
        job("M1", "Senior Golang Engineer", "needs-person", todo=todo("todo", "answer the vetting mail")),
        job("M2", "Senior Golang Engineer (pool)", "submitted")]},
    {"name": "Acme Go", "verdict": "allow", "jobs": [
        job("H2", "Lead Golang Engineer", "account-needed", todo=todo("click", "sign in to Acme Go")),
        job("H3", "Staff Golang Engineer", "pending"),
        job("R1", "Golang Engineer", "pending")]}]
json.dump({"companies": companies}, open(sys.argv[1], "w", encoding="utf-8"))
json.dump({"H3": {"stage": "approved", "steps": [{"name": "intro call", "date": "2026-11-25"}]}},
          open(sys.argv[2], "w", encoding="utf-8"))
PYEOF
track split --apply >/dev/null 2>&1
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >/dev/null 2>&1
for d in "$H/job-applications/not-applied/"*Senior\ Golang* "$H/job-applications/pending/"*Senior\ Golang*; do
    [ -d "$d" ] && echo "the person's notes" >"$d/notes.md"
done
track regrade >"$T/r470-regrade.out" 2>&1
track regrade --apply >"$T/r470-regrade-apply.out" 2>&1
check "track regrade 0.47.0: a row with an open to-do or a hiring step is held and named; a sign-in click holds nothing" sh -c '
    grep -q "^held: M1 | Lambda Talent | Senior Golang Engineer | needs-person | a hard gap: other-language role (title: Go; must-haves: Go): no work use in the record: the person is working on it (to-do: answer the vetting mail): record its real role (track.py role M1 \"<the role>\") or skip it by hand$" "$1" &&
    grep -q "^held: H3 | Acme Go | Staff Golang Engineer | pending | .*(a hiring step in PIPELINE)" "$1" &&
    grep -q "^H2 | Acme Go | Lead Golang Engineer | account-needed -> skipped | " "$1" &&
    grep -q "^R1 | Acme Go | Golang Engineer | pending -> skipped | " "$1" &&
    grep -q "^regrade: 4 waiting to be sent with a stored fit: 2 a skip now, 2 held (the person is working on them), 0 grade(s) changed, 0 unchanged; 1 sent are a hard gap" "$1" &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.0.jobs.id=M1.status eq needs-person &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.1.jobs.id=H3.status eq pending &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.1.jobs.id=H2.status eq skipped &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.1.jobs.id=R1.status eq skipped' \
    _ "$T/r470-regrade.out" "$PY" "$T" "$H"
# M1's old folder now names another job (Z9): the build must leave it there; M2's own sent folder moves.
sed -i 's/^- \*\*Job id:\*\* M1$/- **Job id:** Z9/' "$H/job-applications/not-applied/Lambda Talent - Senior Golang Engineer/overview.md"
track role M1 "Backend developer, Java + Kafka" >"$T/r470-role.out" 2>&1
track role M2 "Backend developer, Java + Kafka" >"$T/r470-role2.out" 2>&1
track regrade >"$T/r470-regrade2.out" 2>&1
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/r470-build.out" 2>&1
check "track role 0.47.0: the real role is the title; the posting's title and fit move into history; the status stays" sh -c '
    grep -q "^M1 Lambda Talent: Senior Golang Engineer -> Backend developer, Java + Kafka (needs-person; " "$1" &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.0.jobs.id=M1.title eq "Backend developer, Java + Kafka" &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.0.jobs.id=M1.status eq needs-person &&
    "$2" -I "$3/q.py" "$4/apply/targets.json" companies.0.jobs.id=M1.todo len 1 &&
    "$2" -I "$3/q.py" "$4/apply/details/jobs/M1.json" prep absent &&
    "$2" -I "$3/dq.py" "$4/apply/details/jobs/M1.json" "R[\"history\"][-1][\"posting_title\"] == \"Senior Golang Engineer\" and R[\"history\"][-1][\"prep\"][\"grade\"] == \"normal\" and R[\"history\"][-1][\"grade\"] == \"normal\"" &&
    grep -q "^regrade: 1 waiting to be sent with a stored fit: 0 a skip now, 1 held (the person is working on them), 0 grade(s) changed, 0 unchanged; 0 sent are a hard gap" "$5"' \
    _ "$T/r470-role.out" "$PY" "$T" "$H" "$T/r470-regrade2.out"
check "build_app_folders 0.47.0: the job's own folder of the title track.py role replaced moves, notes and all; another's stays" sh -c '
    p="$1/job-applications/pending"; n="$1/job-applications/not-applied"
    grep -q "^- \*\*Job id:\*\* Z9$" "$n/Lambda Talent - Senior Golang Engineer/overview.md" || exit 1
    ls "$p" | grep "Lambda Talent" | grep -q "Golang" && exit 1
    new=$(ls "$p" | grep "Lambda Talent - Backend developer") && [ -f "$p/$new/notes.md" ] || exit 1
    new=$(ls "$n" | grep "Lambda Talent - Backend developer") && [ ! -f "$n/$new/notes.md" ] || exit 1
    [ -f "$n/Lambda Talent - Senior Golang Engineer/notes.md" ]' _ "$H"
check "0.47.0 text: hires_in, not a job and platforms in the fit prompt and the choices; held rows; role; marketplaces" sh -c '
    grep -q "hires_in: the countries a remote worker must live in" "$1/workflows/screen-and-prepare.js" &&
    grep -q "a listing that is no job (teaching or tutoring students" "$1/workflows/screen-and-prepare.js" &&
    grep -q "or only the platforms Android, iOS, Flutter, SAP, Salesforce, ServiceNow or Frontend (a web framework such as React, and React Native, is no platform here)" "$1/workflows/screen-and-prepare.js" &&
    grep -q "the fit check lists where a remote worker" "$1/references/choices.md" &&
    grep -q "ask the person about each \"held:\" line" "$1/skills/plan/SKILL.md" &&
    grep -q "named after the site" "$1/skills/apply/SKILL.md" && grep -q "track.py role <id>" "$1/references/sites/marketplaces.md" &&
    grep -q "role (the role the person is really in" "$1/RULES/tools.md" &&
    grep -q "^python -I track.py add --file <search file>" "$1/scripts/track.py" &&
    grep -q "^python -I track.py role <id> \"<the real role>\"" "$1/scripts/track.py"' _ "$S/.."
# --- 0.48.0: the collector: terms that only search, every place, Himalayas depth, place lists, WWR, Jobicy tags -----
check "collect 0.48.0: a searching row's terms filter no title when the title rules name need; a board's still do" "$PY" -I -c '
import re, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
need = {"need": re.compile("engineer|developer", re.I)}
li = {"source": "linkedin", "query": "java", "place": "Italy", "mode": "remote"}
assert c.searches_by_terms(li) and c.searches_by_terms({"source": "jobicy", "tag": "backend"})
assert not c.searches_by_terms({"source": "jobicy"}) and not c.searches_by_terms({"source": "greenhouse"})
assert c.wanted(li, "Senior Backend Developer", "Italy", [], ["italy"], need)
assert not c.wanted(li, "Senior Backend Developer", "Italy", [], ["italy"], {})
assert not c.wanted(li, "Senior Backend Developer", "Italy", [], ["italy"], {"no": re.compile("sales")})
assert not c.wanted({"source": "greenhouse", "query": "java"}, "Senior Backend Developer", "Remote", [], [], need)
' "$S"
check "collect 0.48.0: a LinkedIn remote posting placed in the row's country needs no text read; one in a city does" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome"], []
li = {"source": "linkedin", "mode": "remote", "place": "Italy"}
assert c.remote_gate(li, "Italy") is False and c.remote_gate(li, "Milan, Lombardy, Italy") is True
assert c.remote_gate({"source": "linkedin", "mode": "remote", "place": "Germany"}, "Italy") is True
' "$S"
mkdir -p "$T/r480-pages"
check "collect 0.48.0: the location check reads a list of places whole" "$PY" -I -c '
import os, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
c.PLACES, c.NOT_PLACES = ["rome"], []
for pid, text in (("P481", "Locations : Remote - India / Europe"), ("P482", "Locations : Remote - India / Brazil"),
                  ("P483", "You must be based in Germany or Italy."), ("P484", "You must be based in Germany or Austria.")):
    with open(os.path.join(sys.argv[2], f"page-{pid}.html"), "w", encoding="utf-8") as fh:
        fh.write("<p>" + text + "</p>")
out = lambda pid, regions: c.location_out({"url": "https://jobs.example.com/" + pid, "id": pid}, sys.argv[2], regions)  # noqa: E731
assert out("P481", ["europe"]) == "", out("P481", ["europe"])
assert out("P482", ["europe"]) == "location on its own page: Remote, India; Remote, Brazil", out("P482", ["europe"])
assert out("P483", ["italy"]) == "" and out("P484", ["italy"]) == "hires only in Germany, Austria", out("P484", ["italy"])
# A comma joins no two places: a ruled-out city inside an accepted country stays out.
with open(os.path.join(sys.argv[2], "page-P485.html"), "w", encoding="utf-8") as fh:
    fh.write("<p>Remote - Turin, Italy</p>")
c.NOT_PLACES = ["turin"]
assert out("P485", ["italy"]) == "location on its own page: Remote, Turin", out("P485", ["italy"])
' "$S" "$T/r480-pages"
check "collect 0.48.0: a Himalayas search reads on while a page is new enough, 3 pages at most" "$PY" -I -c '
import datetime, json, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
calls = []
def fake(source, url):
    calls.append(url)
    n = int(url.rsplit("&page=", 1)[1]) if "&page=" in url else 1
    days = {1: ["2026-11-22", "2026-11-21"], 2: ["2026-11-21", "2026-11-20"], 3: ["2026-11-20"], 4: ["2026-11-20"]}[n]
    return json.dumps({"jobs": [{"title": "Engineer", "companyName": "Acme", "pubDate": d, "guid": f"u{n}{d}"} for d in days]})
c.paced_fetch = fake
row = {"source": "himalayas-search", "board": "Italy"}
assert len(c.answers(row, None, datetime.datetime(2026, 11, 20), ["engineer"])) == 3, calls
assert calls[1].endswith("&page=2") and calls[2].endswith("&page=3"), calls
calls.clear()
assert len(c.answers(row, None, datetime.datetime(2026, 11, 21, 12), ["engineer"])) == 2, calls
assert c.older_than(json.dumps({"jobs": []}), datetime.datetime(2026, 11, 20)) and c.older_than("x", datetime.datetime(2026, 11, 20))
# A deeper page that fails ends its term only; a refusal (429) there ends the feed.
def failing(code):
    def fetch(source, url):
        if "q=java" in url and "&page=2" in url:
            raise c.Refused(code) if code else OSError("down")
        return fake(source, url)
    return fetch
calls.clear()
c.paced_fetch = failing(0)
assert len(c.answers(row, None, datetime.datetime(2026, 11, 20), ["java", "kotlin"])) == 4, calls
c.paced_fetch = failing(429)
assert len(c.answers(row, None, datetime.datetime(2026, 11, 20), ["java", "kotlin"])) == 1
' "$S"
check "collect 0.48.0: We Work Remotely's feed and Jobicy's tags are read; a board keeps every place it names" "$PY" -I -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
rss = ("<rss><channel><item><title>Acme: Backend Engineer</title><region>Europe Only</region>"
       "<pubDate>Mon, 17 Nov 2026 10:00:00 +0000</pubDate><link>https://wwr.example.com/acme-1</link>"
       "<description><![CDATA[<p>Build &amp; run</p>]]></description></item></channel></rss>")
assert c.parse("weworkremotely", "", rss) == [("Backend Engineer", "Acme", "Remote, Europe Only", "2026-11-17", "https://wwr.example.com/acme-1")]
assert c.feed_urls({"source": "weworkremotely"}, []) == [c.WWR_ALL]
assert c.feed_urls({"source": "weworkremotely", "board": "back-end"}, []) == ["https://weworkremotely.com/categories/back-end.rss"]
assert c.feed_urls({"source": "jobicy", "tag": "java, backend", "place": "europe"}, []) == [
    "https://jobicy.com/api/v2/remote-jobs?count=100&geo=europe&tag=java", "https://jobicy.com/api/v2/remote-jobs?count=100&geo=europe&tag=backend"]
assert all("industry=dev" in u for u in c.feed_urls({"source": "jobicy", "place": "europe"}, []))
c.parse("ashby", "Acme", json.dumps({"jobs": [{"title": "Engineer", "location": "Berlin, Germany", "isRemote": True,
                                                 "secondaryLocations": [{"location": "Italy"}], "jobUrl": "a1", "publishedAt": "2026-11-20"}]}))
c.parse("lever", "Acme", json.dumps([{"text": "Engineer", "categories": {"location": "Berlin", "allLocations": ["Berlin", "Rome"]},
                                      "hostedUrl": "l1", "createdAt": 1763280000000}]))
c.parse("greenhouse", "Acme", json.dumps({"jobs": [{"title": "Engineer", "location": {"name": "Berlin"}, "absolute_url": "g1",
                                                    "offices": [{"name": "Rome", "location": "Rome, Italy"},
                                                                {"name": "EMEA", "location": "EMEA"}]}]}))
# An office name never counts, nor a region alone for an office job: only "Rome, Italy" is kept for g1.
assert c.PLACES_OF == {"a1": ["Remote - Italy"], "l1": ["Rome"], "g1": ["Rome, Italy"]}, c.PLACES_OF
' "$S"
check "title rules 0.48.0: the default drops other roles; soft_no keeps one with an engineering word" "$PY" -I -c '
import json, re, sys
sys.path.insert(0, sys.argv[1])
import collect_postings as c
raw = json.load(open(sys.argv[2], encoding="utf-8"))
rules = {k: re.compile(raw[k], re.I) for k in c.RULE_KEYS if raw.get(k)}
assert "level" not in rules and "senior" not in rules
for title in ("Software Engineer, Customer Platform", "Java Consultant", "Backend Engineer, People Platform",
              "Senior Java Developer", "Business Intelligence Developer"):
    assert c.title_out(title, rules) == "", title
for title in ("Customer Success Manager", "Business Analyst", "Sales Engineer", "Junior Developer", "Product Manager"):
    assert c.title_out(title, rules) != "", title
' "$S" "$S/../templates/search-rules-example.json"
check "searches add 0.48.0: weworkremotely needs no board; tag= is for jobicy only" sh -c '
    "$1" -I "$2/searches.py" add "WWR" "engineer" source=weworkremotely --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$2/searches.py" add "Jobicy" "engineer" source=jobicy tag=java --env "$3" >/dev/null 2>&1 &&
    ! "$1" -I "$2/searches.py" add "Acme" "engineer" source=greenhouse board=acme tag=java --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$4/dq.py" "$5" "[r.get(\"tag\") for r in R[\"searches\"] if r[\"site\"] == \"Jobicy\"] == [\"java\"]"' \
    _ "$PY" "$S" "$ENVF" "$T" "$H/apply/searches.json"
# A collect run: a board posting kept by its second place, a LinkedIn title with no term kept by the rules, WWR read.
mkhome "$T/r480" flat
use "$T/r480"
{ echo "PLACES=Rome"; echo "REMOTE_REGIONS=Italy, Europe"; echo "ROLE_TERMS=engineer"; } >>"$ENVF"
mkdir -p "$T/r480-src"
"$PY" -I - "$T/r480-src" <<'PYEOF'
import json
import os
import sys

src = sys.argv[1]
w = lambda name, text: open(os.path.join(src, name), "w", encoding="utf-8").write(text)  # noqa: E731
w("ashby-acme.json", json.dumps({"jobs": [
    {"title": "Platform Engineer", "location": "Berlin, Germany", "secondaryLocations": [{"location": "Rome, Italy"}],
     "jobUrl": "https://jobs.example.com/acme/1", "publishedAt": "2026-11-20T08:00:00Z"},
    {"title": "Data Engineer", "location": "Berlin, Germany", "jobUrl": "https://jobs.example.com/acme/2",
     "publishedAt": "2026-11-20T08:00:00Z"}]}))
card = lambda n, title, company: {"title": title, "company": company, "place": "Rome, Lazio, Italy",  # noqa: E731
                                  "date": "2026-11-20", "url": f"https://www.linkedin.com/jobs/view/{n}/", "text": ""}
w("linkedin-search.json", json.dumps({"postings": [card(4800000001, "Senior Backend Developer", "Kappa Works"),
                                                   card(4800000002, "Sales Manager", "Lambda SpA")]}))
w("weworkremotely-feed.json", "<rss><channel><item><title>Mu Labs: Backend Engineer</title><region>Europe Only</region>"
  "<pubDate>Thu, 20 Nov 2026 10:00:00 +0000</pubDate><link>https://wwr.example.com/mu-1</link>"
  "<description><![CDATA[<p>Remote in Europe.</p>]]></description></item></channel></rss>")
PYEOF
searches add "Acme jobs" "engineer" source=ashby board=acme >/dev/null 2>&1
searches add "LinkedIn Rome" "java" source=linkedin place=Rome >/dev/null 2>&1
searches add "WWR" "" source=weworkremotely >/dev/null 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r480-src" --env "$ENVF" >"$T/r480-a.out" 2>&1
"$PY" -I "$S/searches.py" rules --env "$ENVF" >"$T/r480-rules0.out" 2>&1; echo "exit $?" >>"$T/r480-rules0.out"
"$PY" -I "$S/searches.py" rules --write --env "$ENVF" >"$T/r480-rules1.out" 2>&1
"$PY" -I "$S/searches.py" rules --write --env "$ENVF" >"$T/r480-rules2.out" 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r480-src" --env "$ENVF" >"$T/r480-b.out" 2>&1
check "collect 0.48.0: a board posting passes by its second place; WWR is read; without rules a LinkedIn row's term filters" sh -c '
    grep -q "^Acme | Platform Engineer | Rome, Italy | 2026-11-20 | https://jobs.example.com/acme/1 | script:ashby:acme$" "$1" &&
    ! grep -q "Data Engineer" "$1" &&
    grep -q "^Mu Labs | Backend Engineer | Remote, Europe Only | 2026-11-20 | https://wwr.example.com/mu-1 | script:weworkremotely:feed$" "$1" &&
    ! grep -q "Kappa Works" "$1"' _ "$T/r480-a.out"
check "collect 0.48.0: with the default title rules a LinkedIn row's term only searches; the rules still drop a sales role" sh -c '
    grep -q "^Kappa Works | Senior Backend Developer | Rome, Lazio, Italy | 2026-11-20 | https://www.linkedin.com/jobs/view/4800000001/ | script:linkedin:search$" "$1" &&
    ! grep -q "Sales Manager" "$1"' _ "$T/r480-b.out"
check "searches rules 0.48.0: none is named with the command; --write puts the default in place once; its keys are checked" sh -c '
    grep -q "^no title rules at .*search-rules.json: every row.s terms filter its titles (searches.py rules --write)$" "$1" &&
    grep -q "^exit 1$" "$1" && grep -q "^wrote .*search-rules.json: the default title rules" "$2" &&
    grep -q "search-rules.json: forms_out, low, no, soft_no, need; need is set: a searching row.s terms only search$" "$2" &&
    grep -q "search-rules.json exists: left as it is$" "$3"' _ "$T/r480-rules0.out" "$T/r480-rules1.out" "$T/r480-rules2.out"
echo '{"need": "("}' >"$H/apply/search-rules.json"
"$PY" -I "$S/searches.py" rules --env "$ENVF" >"$T/r480-rules3.out" 2>&1; echo "exit $?" >>"$T/r480-rules3.out"
check "searches rules 0.48.0: a rule that is no regular expression is named, and the command fails" sh -c '
    grep -q "not readable as title rules" "$1" && grep -q "^exit 1$" "$1"' _ "$T/r480-rules3.out"
# ROW_TERMS=filter: a row's terms stay its title filter, whatever the rules; another value is refused.
cp "$S/../templates/search-rules-example.json" "$H/apply/search-rules.json"
{ cat "$ENVF"; echo "ROW_TERMS=filter"; } >"$H/filter.env"
{ cat "$ENVF"; echo "ROW_TERMS=sometimes"; } >"$H/bad-terms.env"
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r480-src" --env "$H/filter.env" >"$T/r480-c.out" 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/r480-src" --env "$H/bad-terms.env" >"$T/r480-d.out" 2>&1
echo "exit $?" >>"$T/r480-d.out"
"$PY" -I "$S/searches.py" rules --env "$H/filter.env" >"$T/r480-rules4.out" 2>&1
check "collect 0.48.0: ROW_TERMS=filter keeps a row's terms as its title filter; another value is refused" sh -c '
    ! grep -q "Kappa Works" "$1" && grep -q "^Acme | Platform Engineer | Rome, Italy" "$1" &&
    grep -q "^ROW_TERMS is search or filter (empty: search): got .sometimes.$" "$2" && grep -q "^exit 1$" "$2" &&
    grep -q "ROW_TERMS=filter: every row.s terms filter its titles$" "$3"' _ "$T/r480-c.out" "$T/r480-d.out" "$T/r480-rules4.out"
# Flutter is a platform title (0.48.0); React Native and React go to the fit check. Made-up roles; the person: Java.
"$PY" -I - "$T/grade480.json" <<'PYEOF'
import json
import sys

job = lambda i, title: {"id": i, "title": title, "action": "apply", "read": "full", "must_haves": ["x"], "gaps": [],  # noqa: E731
                        "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]}
json.dump({"jobs": [job("F1", "Flutter Developer"), job("F2", "React Native Developer"), job("F3", "Senior React Developer")]},
          open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I - "$S" "$T/grade480.json" "$T/r470-fit.json" >"$T/grade480-py.out" 2>&1 <<'PYEOF'
import json
import sys

sys.path.insert(0, sys.argv[1])
import choices

fit = json.load(open(sys.argv[3], encoding="utf-8"))
for j in json.load(open(sys.argv[2], encoding="utf-8"))["jobs"]:
    print(" | ".join([j["id"], *choices.grade(j, "normal", fit, 0)]))
PYEOF
check "grade 0.48.0: a Flutter title is an other-language role; React Native and React stay with the fit check" sh -c '
    grep -q "^F1 |  | a hard gap: other-language role (title: Flutter): no work use in the record$" "$1" &&
    grep -q "^F2 | high | $" "$1" && grep -q "^F3 | high | $" "$1"' _ "$T/grade480-py.out"
if command -v node >/dev/null 2>&1; then
    node "$T/grade468.js" "$S/../workflows/screen-and-prepare.js" "$T/grade480.json" "$T/r470-fit.json" \
        >"$T/grade480-js.out" 2>/dev/null
    check "grade 0.48.0: the workflow (JS) grades Flutter, React Native and React as choices.py does" \
        diff --strip-trailing-cr "$T/grade480-py.out" "$T/grade480-js.out"
else
    echo "SKIP Flutter grade in JS: no node"
fi
check "0.48.0 text: setup writes the title rules; the search skill names WWR, Jobicy tags and terms that only search" sh -c '
    grep -q "searches.py rules --write" "$1/skills/setup/SKILL.md" && grep -q "work_languages=Java" "$1/skills/setup/SKILL.md" &&
    grep -q "source=weworkremotely board=<category>" "$1/skills/search/SKILL.md" && grep -q "tag=java,backend" "$1/skills/search/SKILL.md" &&
    grep -q "rules (the title rules, checked" "$1/RULES/tools.md" && grep -q "Every place" "$1/scripts/collect_postings.py" &&
    grep -q "\"need\"" "$1/templates/search-rules-example.json" && ! grep -q "\"level\"" "$1/templates/search-rules-example.json" &&
    grep -q "^ROW_TERMS=$" "$1/templates/job-search.env.template" && grep -q "ROW_TERMS=filter" "$1/skills/search/SKILL.md"' _ "$S/.."
# --- 0.49.0: tune-search: candidates over one pool, each job fit-checked once, the winner applied -------------------
mkhome "$T/r490" old
use "$T/r490"
{ echo "PLACES=Rome"; echo "REMOTE_REGIONS=Italy, Europe"; echo "ROLE_TERMS=engineer"; echo "FIT_MODEL=opus";
  echo "TUNE_CACHE=tune-cache"; } >>"$ENVF"
"$PY" -I "$S/choices.py" fit --set work_languages=Java --env "$ENVF" >/dev/null 2>&1
tune() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/tune.py" "$@" --env "$ENVF"; }
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
searches add "Himalayas Italy" "java" source=himalayas-search board=Italy mode=remote >/dev/null 2>&1
tune start >"$T/r490-start.out" 2>&1
RUN490=$(ls -d "$H"/apply/tune/*/ | head -n 1)
# Raw answers in the cache, as the collector asks for them (made-up employers); a known job in the tracker.
"$PY" -I - "$S" "$H" "$RUN490" <<'PYEOF'
import datetime
import json
import os
import sys
import urllib.parse

sys.path.insert(0, sys.argv[1])
import collect_postings as cp
import tune

home, run = sys.argv[2], sys.argv[3]
raw = os.path.join(home, "tune-cache", "raw")
os.makedirs(raw, exist_ok=True)
put = lambda url, data: open(os.path.join(raw, tune.cache_key(url)), "w", encoding="utf-8").write(json.dumps(data))  # noqa: E731
today = datetime.date.today().isoformat()
gh = lambda n, title: {"title": title, "location": {"name": "Rome, Italy"}, "first_published": today + "T08:00:00Z",  # noqa: E731
                       "absolute_url": f"https://boards.example.com/acme/jobs/{n}"}
put(cp.API["greenhouse"].format(board="acme"), {"jobs": [gh(1, "Senior Engineer"), gh(2, "Data Analyst")]})
him = lambda term: cp.FEED_API["himalayas-search"].format(board="Italy", term=urllib.parse.quote(term))  # noqa: E731
hj = lambda title, company, n: {"title": title, "companyName": company, "locationRestrictions": ["Italy"],  # noqa: E731
                                "pubDate": today, "applicationLink": f"https://jobs.example.com/{n}"}
put(him("java"), {"jobs": [hj("Backend Developer", "Kappa Works", "kappa-1"), hj("Java Engineer", "Lambda Labs", "lambda-1")]})
put(him("engineer"), {"jobs": [hj("Platform Engineer", "Mu Co", "mu-1"), hj("Senior Golang Engineer", "Nu Go", "nu-1"),
                               hj("Java Engineer", "Lambda Labs", "lambda-1")]})
for term in ("java", "engineer"):
    put(him(term) + "&page=2", {"jobs": []})
tracker_path = os.path.join(home, "apply", "targets.json")
tracker = json.load(open(tracker_path, encoding="utf-8"))
tracker["companies"].append({"name": "Lambda Labs", "verdict": "allow", "jobs": [{
    "id": "L1", "title": "Java Engineer", "url": "https://jobs.example.com/lambda-1", "status": "submitted",
    "applied": "2026-11-20", "outcome": "sent", "grade": "high",
    "prep": {"action": "apply", "grade": "high", "read": "full", "must_haves": ["Java"], "gaps": [],
             "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]}}]})
json.dump(tracker, open(tracker_path, "w", encoding="utf-8"))
greenhouse = {"site": "Acme jobs", "query": "engineer", "source": "greenhouse", "board": "acme"}
json.dump({"candidates": [
    {"name": "today", "rows": [greenhouse, {"site": "Himalayas Italy", "query": "java", "source": "himalayas-search",
                                            "board": "Italy", "mode": "remote"}], "rules": None},
    {"name": "wide", "rows": [greenhouse, {"site": "Himalayas Italy", "query": "java, engineer",
                                           "source": "himalayas-search", "board": "Italy", "mode": "remote"}],
     "rules": {"low": "\\bjunior\\b", "need": "engineer|developer"}}]},
    open(os.path.join(run, "round-1.json"), "w", encoding="utf-8"))
PYEOF
tune round 1 --offline >"$T/r490-round.out" 2>&1
check "tune 0.49.0: start fixes the window and the counted model; a round reads each row once from the cache" sh -c '
    grep -q "window from .*, counted model opus, budget 35000000 tokens" "$1" &&
    grep -q "^read: Acme jobs | engineer: 2 postings in the window$" "$2" &&
    grep -q "^read: Himalayas Italy | java, engineer: 4 postings in the window$" "$2" &&
    grep -q "^round 1: 6 postings in the window from " "$2"' _ "$T/r490-start.out" "$T/r490-round.out"
check "tune 0.49.0: each candidate filters the same postings; a known job is graded; an other-language title is counted" sh -c '
    "$1" -I "$2/dq.py" "$3/cands-1.json" "[R[c][k] for c in (\"today\", \"wide\") for k in (\"jobs\", \"known\", \"to check\", \"other-language title\", \"high (counted)\")] == [2, 1, 1, 0, 1, 4, 1, 3, 1, 1]"' \
    _ "$PY" "$T" "$RUN490"
"$PY" -I -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d["budget"] = 1000; json.dump(d, open(p, "w"))' "$RUN490/run.json"
tune fit 1 >"$T/r490-over.out" 2>&1; echo "exit $?" >>"$T/r490-over.out"
"$PY" -I -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d["budget"] = 35000000; json.dump(d, open(p, "w"))' "$RUN490/run.json"
tune fit 1 >"$T/r490-fit0.out" 2>&1
tune fit 1 >"$T/r490-fit.out" 2>&1
check "tune fit 0.49.0: a run past the budget is refused; else the jobs to check and a script with its args inside" sh -c '
    grep -q "3 employers on sonnet are about 114000 tokens, 1000 left of TUNE_TOKENS=1000: the run stops here" "$1" &&
    grep -q "^exit 1$" "$1" && grep -q "^round 1: 3 jobs at 3 employers on sonnet, about 114000 tokens (114000 of 35000000 spent)" "$2" &&
    grep -q "^const A = {" "$3/fit/1/run.js" && grep -q "\"countsOnly\": *true" "$3/fit/1/run.js" &&
    grep -q "\"apply\": *\"list\"" "$3/fit/1/run.js" && grep -q "\"fitModel\": *\"sonnet\"" "$3/fit/1/run.js" &&
    "$4" -I "$5/dq.py" "$3/fit/1/search.json" "sorted(c[\"name\"] for c in R[\"companies\"]) == [\"Acme\", \"Kappa Works\", \"Mu Co\"] and all(j.get(\"text_file\") is None or j[\"text_file\"] for c in R[\"companies\"] for j in c[\"jobs\"])"' \
    _ "$T/r490-over.out" "$T/r490-fit.out" "$RUN490" "$PY" "$T"
# The fit runs' journals, made up: the screen (Sonnet) grades, then the counted model re-checks the screen's high.
"$PY" -I - "$RUN490" "$T/r490-j1.jsonl" "$T/r490-j1b.jsonl" "$T/r490-j2.jsonl" <<'PYEOF'
import json
import sys

run = sys.argv[1]
search = json.load(open(run + "/fit/1/search.json", encoding="utf-8"))
ids = {c["name"]: c["jobs"][0]["id"] for c in search["companies"]}
fit = lambda i, gaps: {"id": i, "title": "x", "action": "apply", "read": "full", "must_haves": ["Java"], "gaps": gaps,  # noqa: E731
                       "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]}
stack = {"kind": "stack", "what": "Kafka"}


def journal(path, results):
    with open(path, "w", encoding="utf-8") as fh:
        for n, (name, jobs) in enumerate(results):
            fh.write(json.dumps({"type": "started", "agentId": f"a{n}", "label": "prep-fit:" + name}) + "\n")
            fh.write(json.dumps({"type": "result", "agentId": f"a{n}", "result": json.dumps({"company": name, "jobs": jobs})}) + "\n")


journal(sys.argv[2], [("Kappa Works", [fit(ids["Kappa Works"], [])]), ("Mu Co", [fit(ids["Mu Co"], [stack])])])
journal(sys.argv[3], [("Acme", [fit(ids["Acme"], [stack, {"kind": "scope", "what": "staff"}])])])
journal(sys.argv[4], [("Kappa Works", [fit(ids["Kappa Works"], [])])])
PYEOF
# The first run's Acme check failed: the next fit run holds it alone, its tokens added to the first run's.
tune score 1 "$T/r490-j1.jsonl" >"$T/r490-score1.out" 2>&1
tune fit 1 >"$T/r490-fit2.out" 2>&1
tune score 1 "$T/r490-j1b.jsonl" >"$T/r490-score1b.out" 2>&1
tune fit 1 --recheck >"$T/r490-recheck.out" 2>&1
tune score 1 "$T/r490-j2.jsonl" --recheck >"$T/r490-score2.out" 2>&1
check "tune score 0.49.0: results kept whole; a failed check goes into the next fit run, its tokens added; the counted model's re-check decides the best" sh -c '
    grep -q "^round 1: 2 fit results on sonnet kept$" "$1" && grep -q "^round 1 best: today, 1 high on opus$" "$1" &&
    grep -q "^round 1: 1 jobs at 1 employers on sonnet, about 38000 tokens (152000 of 35000000 spent)" "$7" &&
    grep -q "^round 1: 1 fit results on sonnet kept$" "$8" &&
    grep -q "^round 1: 1 jobs at 1 employers on opus, about 100000 tokens (252000 of 35000000 spent)" "$2" &&
    grep -q "^round 1: 1 fit results on opus kept$" "$3" && grep -q "^round 1 best: wide, 2 high on opus$" "$3" &&
    grep -q "^best so far: 2 high on opus (round 1, wide); rounds since without a new best: 0$" "$3" &&
    "$4" -I "$5/dq.py" "$6/cands-1.json" "[R[\"wide\"][k] for k in (\"checked\", \"to check\", \"high (screen)\", \"high (counted)\", \"normal\", \"long-shot\")] == [3, 0, 2, 2, 1, 1]"' \
    _ "$T/r490-score1.out" "$T/r490-recheck.out" "$T/r490-score2.out" "$PY" "$T" "$RUN490" "$T/r490-fit2.out" "$T/r490-score1b.out"
echo '{"need": "the person.s own"}' >"$H/apply/search-rules.json"
tune winner 1 wide >"$T/r490-dry.out" 2>&1
tune winner 1 wide --apply >"$T/r490-win.out" 2>&1
tune winner 1 wide --apply >"$T/r490-win2.out" 2>&1
tune clean >"$T/r490-clean.out" 2>&1
check "tune winner 0.49.0: the person's rules are kept beside the new ones once, a second --apply changes nothing more" sh -c '
    grep -q "the person.s own" "$1"/apply/search-rules.before-tune-*.json && grep -q "^saved searches: 0 added, 0 turned off, 0 turned on again$" "$2" &&
    grep -q "0 high fits no tracker job holds" "$2"' _ "$H" "$T/r490-win2.out"
check "tune winner 0.49.0: a dry run names the changes; --apply replaces the searches and rules, adds the new high fit" sh -c '
    grep -q "^winner wide (round 1): 2 rows: 1 saved already (0 turned on again), 1 new; 1 saved script rows turned off; title rules replaced .*; 1 high fits no tracker job holds, added with their fit results$" "$1" &&
    grep -q "^dry run: nothing was changed" "$1" &&
    grep -q "^saved searches: 1 added, 1 turned off, 0 turned on again$" "$2" && grep -q "^added 1 found job(s) from new-high-fits.json$" "$2" &&
    "$3" -I "$4/dq.py" "$5/apply/searches.json" "[(r[\"query\"], bool(r.get(\"off\"))) for r in R[\"searches\"]] == [(\"engineer\", False), (\"java\", True), (\"java, engineer\", False)]" &&
    "$3" -I "$4/dq.py" "$5/apply/search-rules.json" "R == {\"low\": \"\\\\bjunior\\\\b\", \"need\": \"engineer|developer\"}" &&
    "$3" -I "$4/dq.py" "$5/apply/targets.json" "[(j[\"status\"], j.get(\"grade\")) for c in R[\"companies\"] if c[\"name\"] == \"Kappa Works\" for j in c[\"jobs\"]] == [(\"pending\", \"high\")]" &&
    [ ! -d "$5/tune-cache" ] && grep -q "^no cache at " "$6"' \
    _ "$T/r490-dry.out" "$T/r490-win.out" "$PY" "$T" "$H" "$T/r490-clean.out"
check "0.49.0 text: the skill, its tools line, the router, the coordinator's table and the env keys" sh -c '
    grep -q "^name: tune-search$" "$1/skills/tune-search/SKILL.md" && grep -q "tune.py winner <round> <candidate>" "$1/skills/tune-search/SKILL.md" &&
    grep -q "^- .tune.py.: the tune-search run" "$1/RULES/tools.md" && grep -q "tune-search" "$1/RULES.md" &&
    grep -q "/cenk-jobs:tune-search" "$1/skills/coordinate/SKILL.md" &&
    grep -q "^TUNE_TOKENS=35000000$" "$1/templates/job-search.env.template" && grep -q "^TUNE_CACHE=$" "$1/templates/job-search.env.template" &&
    grep -q "countsOnly" "$1/workflows/screen-and-prepare.js"' _ "$S/.."

# --- 0.49.1: regrade --apply names what it saved ----------------------------------------------------------------------
# A grade raised alone printed only the pages line (seen 23 Nov): the write could not be told from a dry run.
mkhome "$T/r491" old
use "$T/r491"
"$PY" -I "$S/choices.py" fit --set work_languages=Java --env "$ENVF" >/dev/null 2>&1
cat >"$T/r491.py" <<'PYEOF'
import json
import sys

raised = {"action": "apply", "grade": "normal", "read": "full", "gaps": [],
          "requirements": [{"text": "Kubernetes operations", "place": "must", "level": "hands_on"}]}
go = {"action": "apply", "grade": "normal", "read": "full", "gaps": [{"kind": "stack", "what": "Golang"}],
      "requirements": [{"text": "Golang (title)", "place": "title", "level": "absent"},
                       {"text": "Golang", "place": "must", "level": "absent"}]}


def job(i, title, status, fit, **more):
    return dict({"id": i, "title": title, "url": f"https://example.com/{i}", "status": status, "outcome": "fit: apply",
                 "applied": "", "grade": "normal",
                 "history": [{"date": "2026-11-20", "status": status, "outcome": "fit: apply"}],
                 "prep": dict(fit, id=i, title=title)}, **more)


if sys.argv[2:] == ["more"]:
    # Beside G1: a skip now (G2) and a row the person works on (G3), held.
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    data["companies"][0]["jobs"] += [
        job("G2", "Golang Engineer", "pending", go),
        job("G3", "Senior Golang Engineer", "needs-person", go,
            todo=[{"kind": "todo", "text": "answer the vetting mail", "since": "2026-11-22"}])]
else:
    data = {"companies": [{"name": "Acme", "verdict": "allow",
                           "jobs": [job("G1", "Platform Engineer", "pending", raised)]}]}
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/r491.py" "$H/apply/targets.json"
track regrade >"$T/r491-dry.out" 2>&1
track regrade --apply >"$T/r491-apply.out" 2>&1
"$PY" -I "$T/r491.py" "$H/apply/targets.json" more
track regrade --apply >"$T/r491-mixed.out" 2>&1
track regrade --apply >"$T/r491-again.out" 2>&1
check "track regrade --apply 0.49.1: a grade raised alone is named as saved; the dry run names no save" sh -c '
    grep -q "^G1 | Acme | Platform Engineer | grade normal -> high$" "$1" &&
    grep -q "^dry run: nothing was changed (regrade --apply does it)$" "$1" && ! grep -q "^regrade --apply: saved" "$1" &&
    grep -q "^regrade --apply: saved 1 row(s): 1 grade(s) changed, 0 set to skipped$" "$2" &&
    "$3" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.id=G1.grade eq high' \
    _ "$T/r491-dry.out" "$T/r491-apply.out" "$PY" "$T" "$H"
check "track regrade --apply 0.49.1: the saved line counts the skips and the held rows; with nothing to write, none" sh -c '
    grep -q "^regrade --apply: saved 1 row(s): 0 grade(s) changed, 1 set to skipped; 1 held, not changed$" "$1" &&
    "$3" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.id=G2.status eq skipped &&
    "$3" -I "$4/q.py" "$5/apply/targets.json" companies.0.jobs.id=G3.status eq needs-person &&
    grep -q "^regrade: 2 waiting to be sent with a stored fit: 0 a skip now, 1 held (the person is working on them), 0 grade(s) changed, 1 unchanged;" "$2" &&
    ! grep -q "^regrade --apply: saved" "$2"' _ "$T/r491-mixed.out" "$T/r491-again.out" "$PY" "$T" "$H"

# --- 0.49.2: the scheduled run's takeover waits for the lock; prompt and hand-off rules -------------------------------
# The 19:00 run stood aside on five weekdays (16-23 Nov): a lost or held reply must not skip the day, so the run waits
# for the lock (lock --wait); the task's prompt is the plugin's one line; a hand-off's "not sent" is checked at its
# source, its Draft line naming the thread.
mkhome "$T/r492" old
use "$T/r492"
cat >"$T/r492.py" <<'PYEOF'
import datetime
import json
import sys

# A lock whose beat turns stale about 3 seconds from now (LOCK_MINUTES is 30).
beat = (datetime.datetime.now() - datetime.timedelta(minutes=29, seconds=57)).isoformat(timespec="seconds")
json.dump({"id": "local_h", "since": beat, "beat": beat}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
sessions lock local_h >/dev/null 2>&1
check "sessions lock --wait 0.49.2: a fresh lock stays refused; the refusal printed once, exit 1 naming the holder" sh -c '
    ! "$1" -I "$2/sessions.py" lock local_r --wait 0.05 --env "$3" >"$4/r492-busy.out" 2>&1 &&
    [ "$(grep -c "^another coordinator holds the lock: local_h" "$4/r492-busy.out")" -eq 1 ] &&
    grep -q "^lock --wait: local_h still holds the lock after 0.05 min (last beat [0-9][0-9]:[0-9][0-9]): write no record; tell the person$" "$4/r492-busy.out"' \
    _ "$PY" "$S" "$ENVF" "$T"
"$PY" -I "$T/r492.py" "$H/.coordinator.lock"
check "sessions lock --wait 0.49.2: the wait takes the lock once the holder's beat is 30 minutes old" sh -c '
    "$1" -I "$2/sessions.py" lock local_r --wait 0.1 --env "$3" >"$4/r492-stale.out" 2>&1 &&
    grep -q "^stale lock of local_h" "$4/r492-stale.out" && grep -q "^lock: local_r$" "$4/r492-stale.out" &&
    "$1" -I "$4/q.py" "$5/.coordinator.lock" id eq local_r' _ "$PY" "$S" "$ENVF" "$T" "$H"
check "sessions lock --wait 0.49.2: a wait that is no number is refused, the lock unchanged" sh -c '
    ! "$1" -I "$2/sessions.py" lock local_x --wait soon --env "$3" >/dev/null 2>&1 &&
    "$1" -I "$4/q.py" "$5/.coordinator.lock" id eq local_r' _ "$PY" "$S" "$ENVF" "$T" "$H"
check "0.49.2 rules: the task's prompt is one line, read each run; the takeover waits; a hand-off's Draft line is checked" sh -c '
    grep -q "^- The prompt is that one line, nothing else" "$1/skills/schedule/SKILL.md" &&
    grep -q "Each run also reads the task.s prompt" "$1/skills/schedule/SKILL.md" &&
    grep -q "sessions.py lock <id> --wait 45" "$1/skills/schedule/SKILL.md" &&
    grep -q "sessions.py lock <its id> --wait 45" "$1/skills/coordinate/SKILL.md" &&
    grep -q "one .Draft:. line per email draft" "$1/skills/coordinate/SKILL.md" &&
    grep -q "in:sent to:<recipient> after:<the draft.s date>" "$1/skills/coordinate/SKILL.md" &&
    grep -q "^4. The scheduled task (/cenk-jobs:schedule)" "$1/RULES/run.md"' _ "$S/.."
# --- 0.50.0: the quick-check flag; employer.py outgoing for the shared list ----------------------------------------
cp -R "$T/old" "$T/q50"
use "$T/q50"
cat >"$H/apply/employer-checks.json" <<'EOF'
{"employers": {
 "Rho Ltd": {"checks": {"israel": {"status": "flagged", "level": "indirect", "fact": "Jane Doe found a Rho office in Tel Aviv", "source_url": "https://example.com/r1", "checked": "2026-11-20"},
                        "climate": {"status": "flagged", "level": "undecided", "fact": "Rho may pollute", "source_url": "https://example.com/r2", "checked": "2026-11-20"},
                        "defence": {"status": "clear", "fact": "no arms", "source_url": "https://example.com/r3", "checked": "2026-11-20"}},
             "verdict": "exclude", "decisions": [{"date": "2026-11-20", "verdict": "exclude", "category": "israel"}]},
 "Tau Inc": {"checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Tau makes arms", "source_url": "https://example.com/t1", "checked": "2026-10-01"}},
             "verdict": "exclude"}}}
EOF
employer record "Phi AG" defence flagged level=direct fact="Phi sells drones" source=https://example.com/p1 --quick >"$T/q50-rec.out" 2>&1
check "record --quick 0.50.0: the check is saved with quick true and says so" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Phi AG.checks.defence.quick" eq True &&
    grep -q "from a quick check" "$4"' _ "$PY" "$T" "$H" "$T/q50-rec.out"
cat >"$T/q50-journal.jsonl" <<'EOF'
{"type": "started", "agentId": "q1", "label": "excl-quick:Acme Corp"}
{"type": "result", "agentId": "q1", "result": {"verdict": "exclude", "hits": [], "ties": [], "notes": "", "checks": [{"category": "defence", "status": "flagged", "level": "direct", "fact": "Acme makes drones", "source_url": "https://example.com/a1"}]}}
{"type": "started", "agentId": "q2", "label": "excl-quick:Gamma Inc"}
{"type": "result", "agentId": "q2", "result": {"verdict": "allow", "hits": [], "ties": [], "notes": "", "checks": [{"category": "defence", "status": "clear", "fact": "no arms", "source_url": "https://example.com/g2"}]}}
{"type": "started", "agentId": "q3", "label": "excl-screen:Gamma Inc"}
{"type": "result", "agentId": "q3", "result": {"verdict": "allow", "hits": [], "ties": [], "notes": "", "checks": [{"category": "defence", "status": "clear", "fact": "no arms after a full screen", "source_url": "https://example.com/g3"}]}}
EOF
track sync "$T/q50-journal.jsonl" >"$T/q50-sync.out" 2>&1
check "sync 0.50.0: a finding of the quick check alone is saved with quick true; one with a full screen is not" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Acme Corp.checks.defence.quick" eq True &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Gamma Inc.checks.defence.quick" absent' _ "$PY" "$T" "$H"
employer outgoing --out "$T/q50-out.json" >"$T/q50-out.txt" 2>&1
check "outgoing 0.50.0: flagged, sourced findings with a settled level; clear and undecided left out; quick kept" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.name=Rho Ltd.checks.israel.level" eq indirect &&
    "$1" -I "$2/q.py" "$3" "employers.name=Rho Ltd.checks.climate" absent &&
    "$1" -I "$2/q.py" "$3" "employers.name=Rho Ltd.checks.defence" absent &&
    "$1" -I "$2/q.py" "$3" "employers.name=Phi AG.checks.defence.quick" eq True &&
    grep -q "from a quick check" "$4"' _ "$PY" "$T" "$T/q50-out.json" "$T/q50-out.txt"
check "outgoing 0.50.0: the person's name masked; no decision, verdict or second check leaves" sh -c '
    ! grep -q "Jane\|Doe" "$1" && grep -q "the person found a Rho office" "$1" &&
    ! grep -q "decisions\|verdict\|own_level" "$1"' _ "$T/q50-out.json"
employer outgoing --since 2026-11-01 --out "$T/q50-since.json" >/dev/null 2>&1
check "outgoing --since 0.50.0: a finding dated before the day is left out" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.name=Tau Inc" absent && "$1" -I "$2/q.py" "$3" "employers.name=Rho Ltd" present' _ "$PY" "$T" "$T/q50-since.json"
cat >"$T/q50-bl.json" <<'EOF'
{"employers": [{"name": "Phi AG", "aliases": [], "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "old quick finding", "source_url": "https://example.com/p0", "checked": "2026-11-01", "quick": true}}}]}
EOF
"$PY" -I "$S/employer.py" merge "$T/q50-out.json" --into "$T/q50-bl.json" >/dev/null 2>&1
check "merge 0.50.0: a quick finding enters the shared list with its flag; a quick one stays until a full one comes" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.name=Rho Ltd.checks.israel.status" eq flagged &&
    "$1" -I "$2/q.py" "$3" "employers.name=Phi AG.checks.defence.quick" eq True' _ "$PY" "$T" "$T/q50-bl.json"
echo '{"employers": [{"name": "Phi AG", "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "Phi sells drones to an army", "source_url": "https://example.com/p2", "checked": "2026-11-22"}}}]}' >"$T/q50-full.json"
"$PY" -I "$S/employer.py" merge "$T/q50-full.json" --into "$T/q50-bl.json" >/dev/null 2>&1
check "merge 0.50.0: a full screen's finding replaces a quick one of the same level" sh -c '
    "$1" -I "$2/q.py" "$3" "employers.name=Phi AG.checks.defence.quick" absent &&
    "$1" -I "$2/q.py" "$3" "employers.name=Phi AG.checks.defence.source_url" eq https://example.com/p2' _ "$PY" "$T" "$T/q50-bl.json"
echo '{"employers": [{"name": "Phi AG", "checks": {"defence": {"status": "flagged", "level": "direct", "fact": "newer quick text", "source_url": "https://example.com/p3", "checked": "2026-12-01", "quick": true}}}]}' >"$T/q50-late.json"
"$PY" -I "$S/employer.py" merge "$T/q50-late.json" --into "$T/q50-bl.json" >/dev/null 2>&1
check "merge 0.50.0: a quick finding never replaces a full one, however new" q "$T/q50-bl.json" "employers.name=Phi AG.checks.defence.source_url" eq https://example.com/p2
employer record "Phi AG" defence flagged level=direct fact="Phi sells drones" source=https://example.com/p1 >/dev/null 2>&1
check "record 0.50.0: a full check finding what the quick one found drops the flag and writes no history item" sh -c '
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Phi AG.checks.defence.quick" absent &&
    "$1" -I "$2/q.py" "$3/apply/employer-checks.json" "employers.Phi AG.checks.defence.history" absent' _ "$PY" "$T" "$H"
(cd "$T" && "$PY" -I "$S/employer.py" outgoing --out q50-bare.json --env "$ENVF" >/dev/null 2>&1)
check "outgoing --out 0.50.0: a bare file name is written in the current folder" test -s "$T/q50-bare.json"
# --- 0.50.2: a fresh coordinator on the person's yes; "setup check" ------------------------------------------------
check "0.50.2 rules: the coordinator asks before a fresh one; a waiting one is named; no health check left" sh -c '
    grep -q "^- A fresh coordinator is the person.s choice" "$1/skills/coordinate/SKILL.md" &&
    grep -q "never start one alone" "$1/skills/coordinate/SKILL.md" &&
    grep -q "cannot be stopped or archived from here: take the lock back" "$1/skills/coordinate/SKILL.md" &&
    grep -q "^## The setup check" "$1/RULES/run.md" &&
    ! grep -rqi "health check" "$1/RULES.md" "$1/RULES" "$1/skills" "$1/references" "$1/scripts" "$1/templates"' _ "$S/.."
# --- 0.50.3: LinkedIn read in Chrome; a blocked source held ---------------------------------------------------------
mkhome "$T/l53" flat
use "$T/l53"
{ echo "ROLE_TERMS=engineer"; echo "PLACES=Rome"; echo "REMOTE_REGIONS=Italy, Europe"; } >>"$ENVF"
for n in 1 2 3 4 5 6 7 8 9 10 11; do searches add "LinkedIn $n" "engineer" source=linkedin place=Rome >/dev/null 2>&1; done
searches add "LinkedIn remote" "engineer" source=linkedin place=Italy mode=remote >/dev/null 2>&1
"$PY" -I "$S/linkedin.py" plan --dir "$T/l53-li" --env "$ENVF" >"$T/l53-plan.out" 2>&1
check "linkedin plan 0.50.3: at most 10 addresses a run, city rows first; the rest named and left due" sh -c '
    [ "$(grep -c " | https://www.linkedin.com/jobs/search/?keywords=engineer&location=Rome&f_TPR=r[0-9]*&sortBy=DD | " "$1")" -eq 10 ] &&
    grep -q "^1 | LinkedIn 1 | .* | .*/l53-li/1.json$" "$1" &&
    grep -q "^11 | LinkedIn 11: stays due (10 LinkedIn pages a run)$" "$1" &&
    grep -q "^12 | LinkedIn remote: stays due" "$1" && grep -q "^10 LinkedIn pages to read in Chrome; at most 60 " "$1" &&
    test -d "$2"' _ "$T/l53-plan.out" "$T/l53-li"
"$PY" -I - "$T/l53-li" <<'PYEOF'
import json
import os
import sys

post = lambda n, title, place, text: {"title": title, "company": "Acme", "place": place, "date": "2026-11-26",  # noqa: E731
                                      "url": f"https://www.linkedin.com/jobs/view/backend-at-acme-{n}/?trk=x", "text": text}
json.dump({"postings": [post(4700000001, "Backend Engineer", "Rome, Lazio, Italy", "Build the platform. " * 20)]},
          open(os.path.join(sys.argv[1], "1.json"), "w", encoding="utf-8"))
json.dump({"postings": [post(4700000002, "Platform Engineer", "Milan, Lombardy, Italy", "A fully remote role. " * 20),
                        post(4700000003, "Cloud Engineer", "Turin, Piedmont, Italy", "")]},
          open(os.path.join(sys.argv[1], "12.json"), "w", encoding="utf-8"))
open(os.path.join(sys.argv[1], "3.json"), "w", encoding="utf-8").write('{"postings": [{"title": "cut off')
open(os.path.join(sys.argv[1], "4.json"), "w", encoding="utf-8").write('[]')
PYEOF
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --linkedin "$T/l53-li" --out "$T/l53-search.json" --add --env "$ENVF" >"$T/l53.out" 2>&1
check "collect 0.50.3: the saved pages are read, links kept as /jobs/view/<number>/; a row without its page stays due" sh -c '
    grep -q "^Acme | Backend Engineer | Rome, Lazio, Italy | 2026-11-26 | https://www.linkedin.com/jobs/view/4700000001/ | script:linkedin:search$" "$1" &&
    grep -q "^search 2 LinkedIn 2: not read (not read in Chrome (linkedin.py plan; " "$1" &&
    "$2" -I "$3/searches.py" due --env "$4" | grep -q "^2 LinkedIn 2 | " &&
    ! "$2" -I "$3/searches.py" due --env "$4" | grep -q "^1 LinkedIn 1 | "' _ "$T/l53.out" "$PY" "$S" "$ENVF"
check "collect 0.50.3: a broken or wrong-shaped saved page costs only its own row, which stays due" sh -c '
    grep -q "^search 3 LinkedIn 3: not read (.*3.json: not a {\"postings\": \[...\]} page); it stays due$" "$1" &&
    grep -q "^search 4 LinkedIn 4: not read (.*4.json: not a {\"postings\": \[...\]} page); it stays due$" "$1" &&
    grep -q "^search 12 LinkedIn remote: 2 matching, read$" "$1"' _ "$T/l53.out"
check "collect 0.50.3: a page's texts become the postings' text files; a remote posting with no text is named and waits" sh -c '
    "$1" -I "$2/dq.py" "$3" "sorted(j[\"title\"] for c in R[\"companies\"] for j in c[\"jobs\"] if j.get(\"text_file\")) == [\"Backend Engineer\", \"Platform Engineer\"]" &&
    grep -q "^no text saved for P[0-9a-f]* (https://www.linkedin.com/jobs/view/4700000003/): save it from Chrome as " "$4" &&
    grep -q "^1 LinkedIn remote postings wait for the next run: no text saved from Chrome$" "$4"' _ "$PY" "$T" "$T/l53-search.json" "$T/l53.out"
searches hold linkedin "a security check on every page, 2026-11-27" >"$T/l53-hold.out" 2>&1
"$PY" -I "$S/linkedin.py" plan --dir "$T/l53-li" --env "$ENVF" >"$T/l53-plan2.out" 2>&1
check "searches hold 0.50.3: a held LinkedIn gives no address, its cause and how to release it" sh -c '
    grep -q "^held: linkedin: a security check on every page, 2026-11-27; tell the person now" "$1" &&
    grep -q "^LinkedIn is held since [0-9-]*: a security check on every page, 2026-11-27: nothing to read" "$2" &&
    ! grep -q "jobs/search" "$2" && "$3" -I "$4/searches.py" due --env "$5" | grep -q "^held: linkedin since "' \
    _ "$T/l53-hold.out" "$T/l53-plan2.out" "$PY" "$S" "$ENVF"
track add L1 "Acme" "Engineer" "https://www.linkedin.com/jobs/view/4999999999/" >/dev/null 2>&1
"$PY" -I "$S/fetch_jd.py" L1 --posting --env "$ENVF" >"$T/l53-jd.out" 2>&1
check "fetch_jd 0.50.3: a LinkedIn link is never read by a script: it names Chrome" sh -c '
    grep -q "^L1 could not read https://www.linkedin.com/jobs/view/4999999999/ - ValueError a LinkedIn job: read its text in Chrome" "$1" &&
    grep -q "^L1 FAILED: no link gave the posting text$" "$1"' _ "$T/l53-jd.out"
check "linkedin wait 0.50.3: a random gap of 8 to 20 s" "$PY" -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import linkedin as li
waits = []
li.time.sleep = waits.append
sys.argv = ["linkedin.py", "wait"]
for _ in range(50):
    li.main()
assert all(8 <= w <= 20 for w in waits) and len(set(waits)) > 40, waits
' "$S"
# --- 0.50.4: forms on five sites; one applier per site batch ---------------------------------------------------------
check "0.50.4 forms: the site notes, filling rules, the applier batch and Gmail's lag" sh -c '
    grep -q "click that option in .\.select__menu." "$1/references/sites/greenhouse.md" &&
    grep -q "the form.s own is the last one" "$1/references/sites/greenhouse.md" &&
    grep -q "himalayas.app/apply/<code>" "$1/references/sites/himalayas.md" &&
    grep -q "Please complete the CAPTCHA verification" "$1/references/sites/dover.md" &&
    grep -q "Success! Thank you" "$1/references/sites/zoho-recruit.md" && grep -q "^- Draft: " "$1/references/sites/breezy.md" &&
    grep -q "^- A Radix select" "$1/references/filling-applier.md" && grep -q "prefilled answer against the brief" "$1/references/filling-applier.md" &&
    grep -q "one applier for the batch, resumed" "$1/skills/apply/SKILL.md" &&
    grep -q "navigate your own tab to it" "$1/agents/applier.md" &&
    grep -q "search lags new mail by minutes" "$1/RULES/hiring-steps.md"' _ "$S/.."
# --- 0.51.0: records: logins remove, set --file no-ops, replies, WEAK_PER_DAY, employer limits, app folders -----------
mkhome "$T/h51" flat
use "$T/h51"
"$PY" -I - "$H" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
SENT = (datetime.date.today() - datetime.timedelta(days=9)).isoformat()
def job(i, company, status, grade="", applied=""):
    return {"id": i, "company": company, "title": f"Engineer {i}", "url": f"https://example.com/{i}", "status": status,
            "note": "waiting for a phone number" if i == "F1" else "x", "applied": applied, "grade": grade,
            "history": [{"date": "2026-11-20", "status": status, "note": "x"}]}

jobs = [job("F1", "Acme Corp", "needs-person"), job("F2", "Beta Ltd", "found"),
        job("F3", "Acme Corp", "submitted", "high", SENT), job("F4", "Delta Co", "submitted", "high", SENT),
        job("F5", "Delta Co", "submitted", "long-shot", SENT), job("F6", "Acme Corp GmbH", "found"),
        job("F7", "Zeta Co", "to-apply", "weak"), job("F8", "Zeta Co", "to-apply", "long-shot")]
json.dump({"jobs": jobs}, open(f"{home}/apply/targets.json", "w", encoding="utf-8"))
json.dump({"F3": {"stage": "approved", "steps": [{"name": "screening call", "date": "2026-11-25"}]},
           "F5": {"stage": "rejected", "date": "2026-11-24"}}, open(f"{home}/apply/pipeline.json", "w", encoding="utf-8"))
json.dump({"logins": [{"id": "Old Site", "name": "Old Site", "kind": "site", "status": "expired", "jobs": [],
                       "history": [{"status": "signed-in"}]},
                      {"id": "Wait Site", "name": "Wait Site", "kind": "site", "status": "needs-sign-in",
                       "jobs": ["F1"]}]}, open(f"{home}/apply/logins.json", "w", encoding="utf-8"))
PYEOF
"$PY" -I "$S/logins.py" remove "Old Site" --env "$ENVF" >"$T/l51-rm.out" 2>&1
"$PY" -I "$S/logins.py" remove "Wait Site" --env "$ENVF" >"$T/l51-wait.out" 2>&1; echo "exit=$?" >>"$T/l51-wait.out"
"$PY" -I "$S/logins.py" remove "No Site" --env "$ENVF" >"$T/l51-none.out" 2>&1; echo "exit=$?" >>"$T/l51-none.out"
check "logins.py remove 0.51.0: a row and its history go; a row a job waits on and an unknown id are refused" sh -c '
    grep -q "^Old Site removed$" "$1" && grep -q "^Wait Site is kept: 1 job(s) wait on it (F1)$" "$2" &&
    grep -q "^exit=1$" "$2" && grep -q "^no login .No Site." "$3" &&
    "$4" -I "$5/dq.py" "$6" "[r[\"id\"] for r in R[\"logins\"]] == [\"Wait Site\"]"' \
    _ "$T/l51-rm.out" "$T/l51-wait.out" "$T/l51-none.out" "$PY" "$T" "$H/apply/logins.json"
"$PY" -I -c 'import sys; t = chr(9); open(sys.argv[1], "w", encoding="utf-8").write(t.join(("F1", "needs-person", "waiting for a phone number")) + chr(10) + (t.join(("F2", "skipped", "not a fit")) + chr(10)) * 2)' "$T/s51.tsv"
track set --file "$T/s51.tsv" >"$T/s51.out" 2>&1
check "track set --file 0.51.0: a line equal to the saved status and note adds no history (a repeated line too); the others are written" sh -c '
    grep -q "^set --file: 2 line(s) equal to the saved status and note, no change: F1, F2$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[len(j[\"history\"]) for j in R[\"jobs\"] if j[\"id\"] in (\"F1\", \"F2\")] == [1, 2]" &&
    "$2" -I "$3/dq.py" "$4" "[j[\"status\"] for j in R[\"jobs\"] if j[\"id\"] == \"F2\"] == [\"skipped\"]"' \
    _ "$T/s51.out" "$PY" "$T" "$H/apply/targets.json"
track replies 2>&1 | tr -s " " >"$T/r51.out"
check "track replies 0.51.0: sent jobs per grade: invited, rejected, closed, no reply" sh -c '
    grep -q "^grade sent invited rejected closed no reply$" "$1" && grep -q "^high 2 1 0 0 1$" "$1" &&
    grep -q "^long-shot 1 0 1 0 0$" "$1" && grep -q "^total 3 1 1 0 1$" "$1"' _ "$T/r51.out"
"$PY" -I - "$T/g51.json" <<'PYEOF'
import json
import sys

gaps2 = [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "staff role"}]
gaps3 = gaps2 + [{"kind": "seniority", "what": "principal"}]
jobs = [{"id": i, "action": "apply", "read": "full", "title": "Lead", "gaps": g, "requirements": []}
        for i, g in (("W1", gaps2), ("W2", gaps3))]
json.dump({"jobs": jobs}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I "$S/choices.py" grade "$T/g51.json" --env "$ENVF" >"$T/g51-0.out" 2>&1
"$PY" -I "$S/choices.py" set WEAK_PER_DAY=1 --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/choices.py" grade "$T/g51.json" --env "$ENVF" >"$T/g51-1.out" 2>&1
"$PY" -I "$S/choices.py" set WEAK_PER_DAY=some --env "$ENVF" >"$T/g51-bad.out" 2>&1
check "WEAK_PER_DAY 0.51.0: a weak fit has its own cap; LONG_SHOTS_PER_DAY counts long-shots only; a number only" sh -c '
    grep -q "^W1 | skip | long-shot | - | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): " "$1" &&
    grep -q "^W2 | skip | weak | - | weak: 3 soft gap kinds (WEAK_PER_DAY=0): " "$1" &&
    grep -q "^W1 | skip | long-shot | " "$2" && grep -q "^W2 | apply | weak | - | $" "$2" &&
    grep -q "WEAK_PER_DAY is a number" "$3" && grep -q "^WEAK_PER_DAY=1$" "$4"' \
    _ "$T/g51-0.out" "$T/g51-1.out" "$T/g51-bad.out" "$ENVF"
cat >"$T/t51a.py" <<'PYEOF'
import os, sys
sys.path.insert(0, sys.argv[1])
import choices, jsenv
env = jsenv.load(sys.argv[2], os.path.join(sys.argv[1], "choices.py"))
assert choices.setting_cut("fit: weak: 3 soft gap kinds (LONG_SHOTS_PER_DAY=0): x", env) == "WEAK_PER_DAY"
assert choices.setting_cut("weak: 3 soft gap kinds (WEAK_PER_DAY=0): x", env) == "WEAK_PER_DAY"
assert choices.setting_cut("long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): x", env) == ""
assert choices.per_day(env) == (0, 1)
PYEOF
check "WEAK_PER_DAY 0.51.0: a weak cut written under LONG_SHOTS_PER_DAY=0 reopens with WEAK_PER_DAY above 0" \
    "$PY" -I "$T/t51a.py" "$S" "$ENVF"
employer limit "Acme Corp" 1 >"$T/e51.out" 2>&1
employer limit "Delta Co" 3 >>"$T/e51.out" 2>&1
check "employer.py limit 0.51.0: saved on the employer; reached once its sent jobs meet it, by any shared name" sh -c '
    grep -q "^Acme Corp -> at most 1 applications$" "$1" &&
    grep -q "^reached: Acme Corp: 1 of 1 applications sent (its limit) - its other roles are left out$" "$1" &&
    ! grep -q "^reached: Delta" "$1"' _ "$T/e51.out"
cat >"$T/t51b.py" <<'PYEOF'
import json, os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import employerlib as el, jsenv, trackerlib as tl
emp = os.path.join(sys.argv[1], "employer.py")
env = jsenv.load(sys.argv[2], emp)
jobs = tl.flat_jobs(json.load(open(env.path("TRACKER"), encoding="utf-8")))
reached = el.at_limit(env, jobs)
assert reached == {"Acme Corp": (1, 1)}, reached
assert el.limit_hit("Acme Corp GmbH", reached).startswith("Acme Corp: 1 of 1"), reached
assert el.limit_hit("Delta Co", reached) == ""
subprocess.run([sys.executable, "-I", emp, "limit", "Acme Corp", "0", "--env", sys.argv[2]], check=True,
               capture_output=True)
el._FILES.clear()
assert el.at_limit(env, jobs) == {}


def limit(*numbers):
    out = subprocess.run([sys.executable, "-I", emp, "limit", "Delta Co", *numbers, "--env", sys.argv[2]], check=True,
                         capture_output=True, text=True).stdout
    el._FILES.clear()
    return out


# A window: the two Delta jobs were sent 9 days ago.
assert "Delta Co -> at most 2 applications in 30 days" in limit("2", "30")
assert el.at_limit(env, jobs) == {"Delta Co": (2, 2)}, el.at_limit(env, jobs)
limit("2", "5")
assert el.at_limit(env, jobs) == {}, el.at_limit(env, jobs)
PYEOF
check "employer limit 0.51.0: another spelling is named; 0 removes it; a window counts only the jobs sent in its days" \
    "$PY" -I "$T/t51b.py" "$S" "$ENVF"
check "employer limit 0.51.0: the funnel and the send queue leave out an employer at its limit" sh -c '
    grep -q "el.at_limit(ENV, flat_jobs" "$1/scripts/collect_postings.py" &&
    grep -q "held: {j\[.id.\]} | {name} | {el.limit_hit" "$1/scripts/track.py"' _ "$S/.."
APPS="$H/job-applications/not-applied"
mkdir -p "$APPS/Gone Co - Engineer"
printf -- "- **Job id:** GONE1\n" >"$APPS/Gone Co - Engineer/overview.md"
echo "[.ShellClassInfo]" >"$APPS/Gone Co - Engineer/desktop.ini"
"$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/b51.out" 2>&1
check "build_app_folders 0.51.0: a stale not-applied folder with Drive's desktop.ini in it is removed" sh -c '
    [ ! -d "$1/Gone Co - Engineer" ] && grep -q "1 removed" "$2"' _ "$APPS" "$T/b51.out"
"$PY" -I "$S/export_dashboard.py" "$T/d51" --env "$ENVF" >"$T/d51.out" 2>&1
check "export 0.51.0: the to-send line counts long-shots and weak fits apart, each with its setting" \
    dq "$T/d51/actions.json" \
    '"(1 long-shot wait for a later day: LONG_SHOTS_PER_DAY; 1 weak fit wait for a later day: WEAK_PER_DAY)" in K["queued:send"]["text"]'
check "0.51.0 text: one source for years of experience, in the prep prompt, the apply skill and the filling rules" sh -c '
    grep -q "only from form_answers.years_of_experience" "$1/workflows/screen-and-prepare.js" &&
    grep -q "form_answers.years_of_experience. line" "$1/skills/apply/SKILL.md" &&
    grep -q "form_answers.years_of_experience" "$1/references/filling-session.md" &&
    grep -q "^WEAK_PER_DAY=0$" "$1/templates/job-search.env.template"' _ "$S/.."
# --- 0.52.0: search: reposts by vacancy id, title technologies, leads by hand, progress and a 429 retry, Chrome texts --
mkhome "$T/h52" flat
use "$T/h52"
{ echo "ROLE_TERMS=engineer"; echo "PLACES=Rome"; echo "REMOTE_REGIONS=Italy, Europe"; } >>"$ENVF"
"$PY" -I - "$H" "$T" <<'PYEOF'
import json
import os
import sys

home, tmp = sys.argv[1], sys.argv[2]
def job(i, company, title, url, status, **more):
    return dict({"id": i, "company": company, "title": title, "url": url, "status": status, "note": "x",
                 "history": [{"date": "2026-11-20", "status": status, "note": "x"}]}, **more)

jobs = [job("V1", "Acme Holding International", "Staff Engineer", "https://boards.greenhouse.io/acmeholding/jobs/4567890",
            "submitted", applied="2026-11-20"),
        # two leads with one place label: the first added by hand, the second found by a script
        job("H1", "Eta Co", "Backend Engineer", "https://example.com/eta/1", "found", location="Remote, Germany"),
        job("S1", "Sigma Co", "Backend Engineer", "https://example.com/sigma/1", "found", location="Remote, Germany",
            found_by="script:greenhouse:sigma"),
        job("B1", "Beta Co", "Engineer", "https://beta.bamboohr.com/careers/12", "found")]
json.dump({"jobs": jobs}, open(f"{home}/apply/targets.json", "w", encoding="utf-8"))
json.dump({"companies": [{"name": "Acme", "jobs": [
    {"id": "P9", "title": "Engineer, Platform (Staff)", "url": "https://acme.example/careers?gh_jid=4567890"},
    {"id": "P8", "title": "Data Engineer", "url": "https://acme.example/careers?gh_jid=1111111"}]}]},
    open(f"{tmp}/r52-search.json", "w", encoding="utf-8"))
os.makedirs(f"{tmp}/from52")
json.dump({"jobs": []}, open(f"{tmp}/from52/greenhouse-acme.json", "w", encoding="utf-8"))
long_title = [{"text": "Senior engineer level", "place": "title", "level": "hands_on"}]
json.dump({"jobs": [
    {"id": "X1", "action": "apply", "read": "full", "gaps": [],
     "requirements": long_title + [{"text": "Kafka", "place": "title", "level": "absent"}]},
    {"id": "X2", "action": "apply", "read": "full", "gaps": [],
     "requirements": [{"text": "Java", "place": "title", "level": "hands_on"},
                      {"text": "Kafka", "place": "title", "level": "absent"}]},
    {"id": "X3", "action": "apply", "read": "full", "gaps": [],
     "requirements": [{"text": "Engineering Manager role", "place": "title", "level": "absent"}]},
    {"id": "X4", "action": "apply", "read": "full", "gaps": [],
     "requirements": [{"text": "Sr. Kafka Engineer", "place": "title", "level": "absent"}]},
    {"id": "X5", "action": "apply", "read": "full", "gaps": [],
     "requirements": [{"text": "Payments", "place": "title", "level": "absent", "closest": "none"}]}]},
    open(f"{tmp}/grade52.json", "w", encoding="utf-8"))
json.dump({"employers": 5, "fit_ran": 4, "fit_stops": 3, "quick_ran": 2, "quick_stops": 1, "failed": [], "grades": {}},
          open(f"{tmp}/counts52.json", "w", encoding="utf-8"))
json.dump({"employers": 5, "fit_ran": 4, "failed": [], "grades": {}}, open(f"{tmp}/counts52-old.json", "w", encoding="utf-8"))
open(f"{tmp}/text52.txt", "w", encoding="utf-8").write("We build payment systems in Java. " * 12)
open(f"{tmp}/text52-short.txt", "w", encoding="utf-8").write("Engineer")
PYEOF
"$PY" -I "$S/reposts.py" "$T/r52-search.json" --env "$ENVF" >"$T/r52.out" 2>&1
cat >"$T/t52a.py" <<'PYEOF'
import sys
sys.path.insert(0, sys.argv[1])
import reposts

u = "0a1b2c3d-4e5f-6071-8293-a4b5c6d7e8f9"
assert reposts.vacancy_id("https://job-boards.greenhouse.io/acme/jobs/4567890?gh_src=x") == "greenhouse:4567890"
assert reposts.vacancy_id("https://boards.greenhouse.io/embed/job_app?for=acme&token=4567890") == "greenhouse:4567890"
assert reposts.vacancy_id(f"https://jobs.lever.co/acme/{u}/apply") == "lever:" + u
assert reposts.vacancy_id(f"https://jobs.ashbyhq.com/Acme/{u.upper()}") == "ashby:" + u
assert reposts.vacancy_id("https://apply.workable.com/acme/j/1A2B3C4D5E/") == "workable:1a2b3c4d5e"
assert reposts.vacancy_id("https://example.com/jobs/12") == "" and reposts.vacancy_id(None) == ""
PYEOF
check "reposts 0.52.0: the same vacancy id is a repost under another employer spelling and title; another id is not" sh -c '
    grep -q "^P9 | Acme | Engineer, Platform (Staff) | repost of V1$" "$1" && ! grep -q "^P8" "$1" &&
    "$2" -I "$3/t52a.py" "$4"' _ "$T/r52.out" "$PY" "$T" "$S"
"$PY" -I - "$S" "$T/grade52.json" >"$T/grade52-py.out" <<'PYEOF'
import json
import sys

sys.path.insert(0, sys.argv[1])
import choices

for j in json.load(open(sys.argv[2], encoding="utf-8"))["jobs"]:
    g, why = choices.grade(j)
    print(" | ".join([j["id"], g, why]))
PYEOF
check "grade 0.52.0: no title technology held is a hard gap, however the title is split; one held beside it is not" sh -c '
    grep -q "^X1 |  | a hard gap: the title asks Kafka, absent from the record$" "$1" &&
    grep -q "^X2 | long-shot | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): the title asks Kafka, not held$" "$1" &&
    grep -q "^X4 |  | a hard gap: the title asks Sr. Kafka Engineer, absent from the record$" "$1"' _ "$T/grade52-py.out"
check "grade 0.52.0: a title requirement about the role alone, or an industry domain, is no technology: a long-shot" sh -c '
    grep -q "^X3 | long-shot | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): the title asks Engineering Manager role, not held$" "$1" &&
    grep -q "^X5 | long-shot | long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): the title asks Payments, not held$" "$1"' \
    _ "$T/grade52-py.out"
if command -v node >/dev/null 2>&1; then
    cat >"$T/grade52.js" <<'EOF'
const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8')
const part = src.slice(src.indexOf('const SOFT = '), src.indexOf('const CHANNEL_NOTES'))
const gradeOf = new Function('A', part + '; return gradeOf')({ applyFits: 'normal', longShots: 0 })
for (const j of JSON.parse(fs.readFileSync(process.argv[3], 'utf8')).jobs) console.log([j.id, ...gradeOf(j)].join(' | '))
EOF
    node "$T/grade52.js" "$S/../workflows/screen-and-prepare.js" "$T/grade52.json" >"$T/grade52-js.out" 2>&1
    check "grade 0.52.0: the workflow (JS) grades a title's technologies as choices.py does" \
        diff --strip-trailing-cr "$T/grade52-py.out" "$T/grade52-js.out"
else
    echo "SKIP title technologies in JS: no node"
fi
cat >"$T/t52c.py" <<'PYEOF'
import re
import sys
sys.path.insert(0, sys.argv[1])
import choices

src = open(sys.argv[2], encoding="utf-8").read()
words = re.search("const ROLE_WORDS = '([a-z ]+)'", src).group(1).split(" ")
assert set(words) == set(choices.ROLE_WORDS) and len(words) == len(set(words)), set(words) ^ set(choices.ROLE_WORDS)
assert choices.title_technology({"text": "C#/.NET"}) == "c# net"
assert choices.title_technology({"text": "Senior Software Engineer"}) == ""
PYEOF
check "grade 0.52.0: the workflow and choices.py hold one list of role words"     "$PY" -I "$T/t52c.py" "$S" "$S/../workflows/screen-and-prepare.js"
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
"$PY" -I "$S/collect_postings.py" --list --since 2026-11-01 --from "$T/from52" --out "$T/c52-search.json" --add --env "$ENVF" >"$T/c52.out" 2>&1
check "collect 0.52.0: a lead added by hand is not left out by its place label; a script's posting with that label is" sh -c '
    grep -q "^left out: S1 | Sigma Co | Backend Engineer | outside your places: Remote, Germany$" "$1" &&
    ! grep -q "^left out: H1 " "$1" &&
    "$2" -I "$3/dq.py" "$4" "sorted(j[\"id\"] for c in R[\"companies\"] for j in c[\"jobs\"]) == [\"B1\", \"H1\"]"' \
    _ "$T/c52.out" "$PY" "$T" "$T/c52-search.json"
check "collect 0.52.0: a progress line per source as its first search starts" \
    grep -q "^reading greenhouse: 1 search (1 of 1 sources)$" "$T/c52.out"
cat >"$T/t52b.py" <<'PYEOF'
import sys
import urllib.error
sys.path.insert(0, sys.argv[1])
import collect_postings as cp

cp.RETRY_WAIT, waits, calls = 7, [], []
cp.time.sleep = waits.append


def answer(*codes):
    left = list(codes)

    def get(url):
        calls.append(url)
        code = left.pop(0)
        if code != 200:
            raise urllib.error.HTTPError(url, code, "x", None, None)
        return "page"
    return get


cp.get = answer(429, 200)
assert cp.fetch("https://example.com/a") == "page" and waits == [7] and len(calls) == 2
cp.get = answer(429, 429)
try:
    cp.fetch("https://example.com/b")
    raise SystemExit("a second 429 must be a refusal")
except cp.Refused as problem:
    assert problem.code == 429 and len(calls) == 4 and waits == [7, 7]
cp.get = answer(404)
try:
    cp.fetch("https://example.com/c")
    raise SystemExit("a 404 must be a refusal")
except cp.Refused as problem:
    assert problem.code == 404 and len(calls) == 5 and waits == [7, 7]
PYEOF
check "collect 0.52.0: a 429 is tried once more after the wait; a second one, or a 404, is a refusal at once" \
    "$PY" -I "$T/t52b.py" "$S"
"$PY" -I "$S/fetch_jd.py" B1 --posting --env "$ENVF" >"$T/j52.out" 2>&1
"$PY" -I "$S/fetch_jd.py" B1 --posting --text "$T/text52-short.txt" --env "$ENVF" >"$T/j52-short.out" 2>&1
"$PY" -I "$S/fetch_jd.py" B1 --posting --text "$T/text52.txt" --env "$ENVF" >"$T/j52-text.out" 2>&1
check "fetch_jd 0.52.0: a page no script reads prints a chrome line and makes no call; --text saves what Chrome read" sh -c '
    grep -q "^B1 chrome | https://beta.bamboohr.com/careers/12 | read the posting there in Chrome (get_page_text), write its text to a file, then: fetch_jd.py B1 --posting --text <file>$" "$1" &&
    ! grep -q "could not read" "$1" && grep -q "^B1 FAILED: only 8 characters found" "$2" &&
    grep -q "^B1 saved [0-9]* chars -> postings$" "$3" &&
    grep -q "^- \*\*Fetched:\*\* .* (read in the person.s Chrome)$" "$4/apply/postings/B1.md" &&
    grep -q "^- \*\*Source:\*\* https://beta.bamboohr.com/careers/12$" "$4/apply/postings/B1.md" &&
    ! grep -q "Posting data" "$4/apply/postings/B1.md"' _ "$T/j52.out" "$T/j52-short.out" "$T/j52-text.out" "$H"
"$PY" -I "$S/variants.py" funnel "$T/counts52.json" --env "$ENVF" >"$T/v52.out" 2>&1
"$PY" -I "$S/variants.py" funnel "$T/counts52-old.json" --env "$ENVF" >"$T/v52-old.out" 2>&1
check "variants funnel 0.52.0: the counts of a --script run are logged; counts with no fit_stops are named" sh -c '
    grep -q "^logged: fit 3 of 4 stopped, employer check 1 of 2$" "$1" &&
    grep -q "older than 0.52.0 (no fit_stops)" "$2" &&
    grep -q "\"step\": \"funnel\".*\"fit_runs\": 4, \"fit_stops\": 3, \"quick_runs\": 2, \"quick_stops\": 1" "$3/apply/usage-log.jsonl"' \
    _ "$T/v52.out" "$T/v52-old.out" "$H"
check "0.52.0 text: read before a title-only skip, hires_in from the posting's text, the script run's stop counts" sh -c '
    grep -q "Never skip a found posting as a weak fit by its title alone" "$1/skills/search/SKILL.md" &&
    grep -q "from the posting.s text only, never from the place label of its listing" "$1/workflows/screen-and-prepare.js" &&
    grep -q "fit_stops: results.filter" "$1/workflows/screen-and-prepare.js" &&
    grep -q "A title whose technologies are all absent from the record is a hard gap" "$1/references/choices.md" &&
    for f in bamboohr dover himalayas zoho-recruit; do grep -q -e "--text" "$1/references/sites/$f.md" || exit 1; done' \
    _ "$S/.."
# --- 0.53.0: the token report by session, tool, step and agent; the usage log's session and started rows -------------
mkhome "$T/h53" flat
use "$T/h53"
"$PY" -I - "$H" "$T/cc53" <<'PYEOF'
import datetime
import json
import os
import re
import sys

home, cc = sys.argv[1], sys.argv[2]
proj = os.path.join(cc, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(home)))
sid = "abcdef0123456789"
os.makedirs(os.path.join(proj, sid, "subagents"), exist_ok=True)
now = datetime.datetime.now(datetime.timezone.utc)
at = now.strftime("%Y-%m-%dT%H:%M:%SZ")


def assistant(i, model, fresh, read, write, call):
    return {"type": "assistant", "timestamp": at, "sessionId": sid, "message": {"id": i, "model": model,
                                                                             "content": [call], "usage": {
        "input_tokens": fresh, "cache_read_input_tokens": read, "cache_creation_input_tokens": write,
        "output_tokens": 10}}}


def use(i, name, given):
    return {"type": "tool_use", "id": i, "name": name, "input": given}


def result(i, content):
    return {"type": "user", "timestamp": at, "sessionId": sid, "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "content": content}]}}


# Every input and every result holds the word MARKER: no report may print it.
bash = use("t1", "Bash", {"command": "python -I C:/p/scripts/track.py list MARKER --env C:/x/job-search.env"})
lines = [
    {"type": "custom-title", "customTitle": "Job search coordinator", "sessionId": sid},
    assistant("m1", "claude-opus-5-5", 2000, 9000, 1000, bash),
    # a line of another type that repeats the call: never counted twice
    {"type": "api-request-blob", "timestamp": at, "message": {"content": [bash]}},
    result("t1", "MARKER" + "a" * 494),
    assistant("m2", "claude-opus-5-5", 1000, 18000, 1000, use("t2", "Write", {
        "file_path": "C:/x/MARKER.txt", "content": "MARKER" + "b" * 94})),
    result("t2", [{"type": "text", "text": "MARKER" + "c" * 14}]),
    assistant("m3", "claude-opus-5-5", 1000, 13000, 1000, use("t3", "mcp__x__list_sessions", {"q": "MARKER"})),
    result("t3", "MARKER" + "d" * 2994),
]
with open(os.path.join(proj, sid + ".jsonl"), "w", encoding="utf-8") as f:
    f.write("".join(json.dumps(x) + "\n" for x in lines))
# A forked session: its file repeats the first message, its call and its result, under the first session's id.
# Its name sorts first: the line's session id, not the file order, says who wrote the message.
with open(os.path.join(proj, "00fork0123456789.jsonl"), "w", encoding="utf-8") as f:
    f.write("".join(json.dumps(x) + "\n" for x in ({"type": "custom-title", "customTitle": "A fork"}, lines[1],
                                                    lines[3])))
# A transcript last written 10 days ago, holding a message dated now: the report of 3 days never opens it.
stale = os.path.join(proj, "zzstale0123456789.jsonl")
with open(stale, "w", encoding="utf-8") as f:
    f.write(json.dumps(assistant("old1", "claude-opus-5-5", 500000, 0, 0, bash)) + "\n")
ten_days_ago = (now - datetime.timedelta(days=10)).timestamp()
os.utime(stale, (ten_days_ago, ten_days_ago))
agent = [assistant("a1", "claude-sonnet-5-5", 1000, 4000, 0, use("u1", "Read", {"file_path": "C:/x/MARKER.md"})),
         result("u1", "MARKER" + "e" * 694)]
with open(os.path.join(proj, sid, "subagents", "agent-a1.jsonl"), "w", encoding="utf-8") as f:
    f.write("".join(json.dumps(x) + "\n" for x in agent))
with open(os.path.join(proj, sid, "subagents", "agent-a1.meta.json"), "w", encoding="utf-8") as f:
    json.dump({"agentType": "cenk-jobs:fitter"}, f)
# A run around the messages: the search step is open for 35 minutes.
here = datetime.datetime.now().replace(microsecond=0)
t = lambda minutes: (here + datetime.timedelta(minutes=minutes)).isoformat()  # noqa: E731
rows = [{"time": t(-60), "step": "run", "result": "started", "variant": "a"},
        {"time": t(-30), "step": "search", "result": "started", "session": "s1"},
        {"time": t(5), "step": "search", "result": "ok"},
        {"time": t(10), "step": "run", "result": "ok"}]
with open(f"{home}/apply/usage-log.jsonl", "w", encoding="utf-8") as f:
    f.write("".join(json.dumps(r) + "\n" for r in rows))
PYEOF
report() { CLAUDE_CONFIG_DIR="$T/cc53" "$PY" -I "$S/token_report.py" "$@" --days 3 --env "$ENVF"; }
report --by tool --json "$T/t53.json" >"$T/t53-tool.out" 2>&1
report --by session >"$T/t53-session.out" 2>&1
report --by agent >"$T/t53-agent.out" 2>&1
report --by step >"$T/t53-step.out" 2>&1
report --compare "$T/t53.json" >"$T/t53-compare.out" 2>&1
report --by tool --title "nobody" >"$T/t53-none.out" 2>&1
report --by tool --session abcdef01 >"$T/t53-one.out" 2>&1
report >"$T/t53-default.out" 2>&1
check "token_report --by tool 0.53.0: calls, characters read and typed per tool, and per script named in a shell call" sh -c '
    grep -q "^tool mcp__x__list_sessions | calls 1 | read 3000 | typed " "$1" &&
    grep -q "^tool Bash | calls 1 | read 500 | typed " "$1" && grep -q "^tool Write | calls 1 | read 20 | typed " "$1" &&
    grep -q "^script track.py | calls 1 | read 500$" "$1" &&
    grep -q "^agent-tool Read | calls 1 | read 700 | typed " "$1" &&
    "$2" -I "$3/dq.py" "$4" "[t[\"typed\"] >= 100 for t in R[\"tools\"] if t[\"name\"] == \"Write\"] == [True]" &&
    ! grep -q "^tool " "$5" && diff "$1" "$6"' _ "$T/t53-tool.out" "$PY" "$T" "$T/t53.json" "$T/t53-none.out" "$T/t53-one.out"
check "token_report 0.53.0: with no --by the report is the one it was: a line per run, per agent kind, the total" sh -c '
    grep -q "^run [0-9T:-]* a  *[0-9]* min  main    0.01M  agents   0.00M  good-fit   -  per good-fit " "$1" &&
    grep -q "^agent cenk-jobs:fitter  *1  *1k W each  {.sonnet-5-5.: 1}$" "$1" &&
    grep -q "^last 3 days: main sessions 0.0M W, agents 0.0M W$" "$1" && [ "$(grep -c "" "$1")" -eq 3 ]' \
    _ "$T/t53-default.out"
check "token_report --by session 0.53.0: requests, the first and the largest context, characters read and typed" sh -c '
    grep -q "^session abcdef01 | Job search coordinator | opus-5-5 | requests 3 | start 12k | max 20k | W 0.0[0-9]M | read 3520 | typed [0-9]*$" "$1" &&
    grep -q "^total | sessions 1 | requests 3 | " "$1"' _ "$T/t53-session.out"
cat >"$T/t53b.py" <<'PYEOF'
import json
import sys
sys.path.insert(0, sys.argv[1])
import token_report as tr

# m1 4200 + m2 4100 + m3 3600 W: the fork's copy of m1 adds nothing, nor the transcript last written before the window.
totals = json.load(open(sys.argv[2], encoding="utf-8"))["totals"]
assert totals["main_w"] == 11900, totals
assert tr.script_of("python -I C:/p/scripts/track.py list") == "track.py"
assert tr.script_of('python -c "print(1)"') == "(inline python)" and tr.script_of("python -I - <<EOF") == "(inline python)"
assert tr.script_of("git status") == "(other)"
PYEOF
check "token_report 0.53.0: a message a forked session repeats is counted once; inline python has its own name" sh -c '
    "$1" -I "$2/t53b.py" "$3" "$2/t53.json" && ! grep -q "00fork01" "$4" && ! grep -q "calls 2" "$5"' \
    _ "$PY" "$T" "$S" "$T/t53-session.out" "$T/t53-tool.out"
check "token_report --by agent and --by step 0.53.0: requests and start per agent kind; a step from its started row" sh -c '
    grep -q "^agent cenk-jobs:fitter | count 1 | W [0-9]*k each | requests 1 each | start 5k | read 700 each | " "$1" &&
    grep -q "^step search | 35 min | requests 3 | main [0-9]*k W | agents [0-9]*k W$" "$2"' \
    _ "$T/t53-agent.out" "$T/t53-step.out"
check "token_report 0.53.0: no report prints or keeps an input's or a result's text, nor a title in the JSON" sh -c '
    ! grep -l "MARKER" "$1"/t53*.out "$1/t53.json" && ! grep -q "Job search coordinator" "$1/t53.json"' _ "$T"
check "token_report --compare 0.53.0: a file against itself gives only zeros, per tool and per agent kind" sh -c '
    grep -q "^tool Bash | calls 1 -> 1 (0) | read 500 -> 500 (0) | typed [0-9]* -> [0-9]* (0)$" "$1" &&
    grep -q "^agent cenk-jobs:fitter | count 1 -> 1 (0) | " "$1" && ! grep -q "([+-][0-9]" "$1" &&
    grep -q "^agent-tool Read | calls 1 -> 1 (0) | read 700 -> 700 (0) | " "$1" &&
    [ "$(grep -c "(0)" "$1")" -eq "$(grep -c "" "$1")" ]' _ "$T/t53-compare.out"
"$PY" -I "$S/usage.py" log write started session=s1 --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/usage.py" log write ok "two letters" variant=a session=s1 --env "$ENVF" >/dev/null 2>&1
CLAUDE_CONFIG_DIR="$T/cc53" "$PY" -I "$S/cost.py" context --log --env "$ENVF" >"$T/c53.out" 2>&1
cat >"$T/t53.py" <<'PYEOF'
import json
import sys

rows = lambda name: [json.loads(x) for x in open(f"{sys.argv[1]}/apply/{name}", encoding="utf-8") if x.strip()]  # noqa: E731
logged = [(r["result"], r.get("session"), r["note"], r.get("variant")) for r in rows("usage-log.jsonl")
          if r.get("step") == "write"]
assert logged == [("started", "s1", "", None), ("ok", "s1", "two letters", "a")], logged
kept = [(r["session"], r["context"]) for r in rows("context-log.jsonl")]
assert kept == [("abcdef0123456789", 15000)], kept
PYEOF
check "usage log and cost context --log 0.53.0: a started row with its session; the context kept with the session id" sh -c '
    grep -q "^coordinator context 15k, started .*: keep$" "$1" && "$2" -I "$3/t53.py" "$4"' \
    _ "$T/c53.out" "$PY" "$T" "$H"
check "0.53.0 text: the run's token report comes after its end row; the tools list names the new options" sh -c '
    grep -q "after the end row, so the run is in its own report" "$1/skills/coordinate/SKILL.md" &&
    grep -q "by session|tool|step|" "$1/RULES/tools.md"' _ "$S/.."
# --- 0.54.0: the practice skill and its project; STUDY_MODEL; employer_lookup.py --help ------------------------------
mkhome "$T/h54" flat
use "$T/h54"
practice() { "$PY" -I "$S/practice.py" "$@" --env "$ENVF"; }
mkdir -p "$T/practice54"
practice where acme >"$T/p54-unset.out" 2>&1; echo "exit=$?" >>"$T/p54-unset.out"
practice set project="$T/no-such-folder" >"$T/p54-nofolder.out" 2>&1; echo "exit=$?" >>"$T/p54-nofolder.out"
practice set project="$T/practice54" package=Io.Github >"$T/p54-badpackage.out" 2>&1; echo "exit=$?" >>"$T/p54-badpackage.out"
cp "$ENVF" "$T/p54-env-refused"
practice set project="$T/practice54" package=io.github.janedoe.practice >"$T/p54-set.out" 2>&1
practice where >"$T/p54-where.out" 2>&1
practice where "Acme Corp" >"$T/p54-acme.out" 2>&1
practice where "1st Co" >"$T/p54-digit.out" 2>&1
practice where "Final" >"$T/p54-keyword.out" 2>&1
practice set package=io.case.practice >"$T/p54-keyword-package.out" 2>&1; echo "exit=$?" >>"$T/p54-keyword-package.out"
check "practice.py 0.54.0: not set, it names the question to ask; a missing folder and a wrong package are refused" sh -c '
    grep -q "^PRACTICE_PROJECT is not set: ask the person once for the folder of their practice project" "$1" &&
    grep -q "^exit=1$" "$1" && grep -q "^no such folder: " "$2" && grep -q "^exit=1$" "$2" &&
    grep -q "^package is lower-case names joined by dots" "$3" && grep -q "^exit=1$" "$3" &&
    ! grep -q "^PRACTICE_" "$4"' _ "$T/p54-unset.out" "$T/p54-nofolder.out" "$T/p54-badpackage.out" "$T/p54-env-refused"
check "practice.py 0.54.0: the project and base package are kept; a job gives its package, test folder and command" sh -c '
    grep -q "^PRACTICE_PROJECT=.*/practice54$" "$1" && grep -q "^PRACTICE_PACKAGE=io.github.janedoe.practice$" "$1" &&
    grep -q "^no pom.xml in it: " "$1" && grep -q "^PRACTICE_PACKAGE=io.github.janedoe.practice$" "$2" &&
    grep -q "^project: .*/practice54$" "$3" && grep -q "^package: io.github.janedoe.practice$" "$3" &&
    grep -q "^package: io.github.janedoe.practice.acmecorp$" "$4" &&
    grep -q "^folder: .*/practice54/src/test/java/io/github/janedoe/practice/acmecorp$" "$4" &&
    grep -q "^test: mvn -q test -Dtest=<Class>Test$" "$4" &&
    grep -q "^package: io.github.janedoe.practice.j1stco$" "$5"' \
    _ "$T/p54-set.out" "$ENVF" "$T/p54-where.out" "$T/p54-acme.out" "$T/p54-digit.out"
check "practice.py 0.54.0: a Java keyword is never a package part: j before a job's, a base package refused" sh -c '
    grep -q "^package: io.github.janedoe.practice.jfinal$" "$1" && grep -q "none a Java keyword" "$2" &&
    grep -q "^exit=1$" "$2" && grep -q "^PRACTICE_PACKAGE=io.github.janedoe.practice$" "$3"' \
    _ "$T/p54-keyword.out" "$T/p54-keyword-package.out" "$ENVF"
"$PY" -I "$S/choices.py" show --env "$ENVF" >"$T/c54-show.out" 2>&1
"$PY" -I "$S/choices.py" set STUDY_MODEL=sonnet --env "$ENVF" >"$T/c54-set.out" 2>&1
"$PY" -I "$S/choices.py" set STUDY_MODEL=opus --env "$ENVF" >"$T/c54-bad.out" 2>&1
check "STUDY_MODEL 0.54.0: main by default, sonnet on the person's word, nothing else" sh -c '
    grep -q "STUDY_MODEL.*main" "$1" && grep -q "^STUDY_MODEL=sonnet$" "$2" &&
    grep -q "STUDY_MODEL is one of main, sonnet: got .opus." "$3"' _ "$T/c54-show.out" "$ENVF" "$T/c54-bad.out"
"$PY" -I "$S/employer_lookup.py" --help >"$T/e54-help.out" 2>&1; echo "exit=$?" >>"$T/e54-help.out"
"$PY" -I "$S/employer_lookup.py" --bogus Acme --env "$ENVF" >"$T/e54-bogus.out" 2>&1; echo "exit=$?" >>"$T/e54-bogus.out"
check "employer_lookup.py 0.54.0: --help prints the usage and looks nothing up; an unknown option is refused" sh -c '
    grep -q "^The free employer lookup: " "$1" && grep -q "^python -I employer_lookup.py <name>" "$1" &&
    grep -q "^exit=0$" "$1" && ! grep -q "^--help | " "$1" &&
    grep -q "^unknown option --bogus: employer_lookup.py --help lists them$" "$2" && grep -q "^exit=1$" "$2"' \
    _ "$T/e54-help.out" "$T/e54-bogus.out"
cat >"$T/t54.py" <<'PYEOF'
import re
import sys

plugin = sys.argv[1]
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
skill = read("skills/practice/SKILL.md")
described = re.search('description: "(.*)"', skill).group(1)
assert len(described) < 300, len(described)
assert "practice.py where" in skill and "../../references/practice.md" in skill
assert "Claude never writes the\n  solution" in skill or "never writes the solution" in skill
# The body reads the rules only for its hand-off.
assert "`../../RULES.md` only when it writes its hand-off" in skill
assert "practise" not in re.search('description: "(.*)"', read("skills/prepare/SKILL.md")).group(1).lower()
assert "/cenk-jobs:practice" in read("skills/prepare/SKILL.md")
assert "`practice` (coding tasks and a quiz" in read("RULES.md")
assert "/cenk-jobs:practice" in read("skills/coordinate/SKILL.md") and "`STUDY_MODEL`" in read("skills/coordinate/SKILL.md")
assert "One topic a session" in read("references/study.md")
assert "// TODO" in read("references/practice.md") and "src/main" in read("references/practice.md")
# Lessons 213, 218, 224, 235-237, 239-241: one fact and one example each, in the site's note.
market, linkedin = read("references/sites/marketplaces.md"), read("references/sites/linkedin.md")
assert '"Add" button stays disabled' in market and "micro1" in market and "my.askable.com/login" in market
assert "shadow root" in linkedin and '"Follow company" is ticked by default' in linkedin
assert "creates its file input only when clicked" in linkedin and "by its name" in linkedin
for name, fact in (("workable", "api/v2/accounts"), ("careers-page", "application-root")):
    note = read(f"references/sites/{name}.md")
    assert "- Draft: " in note and fact in note, name
sys.path.insert(0, plugin + "/scripts")
import json
import urllib.error

import fetch_jd

calls = []


def get(url, final=None):
    calls.append(url)
    if "/api/v3/" in url:
        raise urllib.error.HTTPError(url, 404, "x", None, None)
    return json.dumps({"title": "Engineer", "location": {"city": "Rome", "country": "Italy"}, "published": "2026-11-20",
                       "description": "<p>" + "We build payment systems. " * 20 + "</p>"})


fetch_jd.get = get
head, body = fetch_jd.fetch("https://apply.workable.com/acme/j/1A2B3C4D5E")
assert [u.split("/api/")[1][:2] for u in calls] == ["v3", "v2"], calls
assert head.startswith("Engineer | Rome, Italy") and len(body) > 300, (head, len(body))
PYEOF
check "0.54.0 text: the practice skill's description under 300 characters; the site notes; Workable's v2 route after a 404" \
    "$PY" -I "$T/t54.py" "$S/.."
# --- 0.55.0: narrow reads of the records; a wrong call prints one usage line ----------------------------------------
mkhome "$T/h55" flat
use "$T/h55"
"$PY" -I - "$H" <<'PYEOF'
import datetime
import json
import sys

home = sys.argv[1]
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731


def job(i, company, status, grade, **more):
    prep = {"action": "apply", "variant": "backend", "letter_pdf": "letter.pdf", "needs": more.pop("needs", []),
            "apply_url": f"https://example.com/apply/{i}", "grade": grade}
    return dict({"id": i, "company": company, "title": f"Engineer {i}", "url": f"https://example.com/{i}",
                 "status": status, "note": "x", "grade": grade, "prep": prep,
                 "history": [{"date": day(-20), "status": status, "note": "x"}]}, **more)


jobs = [job("Q1", "Acme Corp", "to-apply", "high", platform="Greenhouse"),
        job("Q2", "Beta Ltd", "account-needed", "normal", waits_on={"kind": "account", "login": "Workday · Beta"}),
        job("Q3", "Gamma Inc", "needs-person", "high", waits_on={"kind": "person", "since": day(-9)},
            todo=[{"kind": "task", "text": "answer the essay", "since": day(-9)}]),
        job("Q4", "Delta Co", "to-apply", "weak"),
        job("Q5", "Eps Co", "skipped", "normal"),
        job("Q6", "Zeta Co", "submitted", "high", applied=day(-20)),
        job("Q7", "Eta Co", "submitted", "normal", applied=day(-20)),
        job("Q8", "Theta Co", "to-apply", "normal", needs=["essay: why us"]),
        job("Q9", "Acme Corp GmbH", "found", "")]
json.dump({"jobs": jobs}, open(f"{home}/apply/targets.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"Q6": {"stage": "approved", "steps": [{"name": "screening call", "date": day(-5), "done": day(-5)},
                                                  {"name": "technical interview", "date": day(3), "time": "14:00"}]},
           "Q7": {"stage": "rejected", "date": day(-3)}}, open(f"{home}/apply/pipeline.json", "w", encoding="utf-8"))
json.dump({"logins": [{"id": "Workday · Beta", "name": "Workday · Beta", "kind": "site", "status": "needs-sign-in",
                       "jobs": ["Q2"], "note": "sign in"},
                      {"id": "LinkedIn", "name": "LinkedIn", "kind": "site", "status": "signed-in", "jobs": []},
                      {"id": "Gmail", "name": "Gmail", "kind": "connector", "status": "connected"}]},
          open(f"{home}/apply/logins.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"questions": {"essay-q3": {"kind": "general", "text": "Why Gamma?", "status": "open", "asked": day(-9),
                                      "jobs": ["Q3"]}}}, open(f"{home}/apply/questions.json", "w", encoding="utf-8"))
PYEOF
track show Q1 >"$T/n55-show.out" 2>&1
track show Q1 --full >"$T/n55-full.out" 2>&1
track get Q6 status,grade,pipeline,todo,login >"$T/n55-get.out" 2>&1
track get Q6 bogus >"$T/n55-bogus.out" 2>&1; echo "exit=$?" >>"$T/n55-bogus.out"
check "track show and get 0.55.0: show is the summary row on every shape, --full the whole; get prints one line" sh -c '
    ! grep -q "\"prep\"\|\"history\"" "$1" && grep -q "\"status\": \"to-apply\"" "$1" && grep -q "\"prep\"" "$2" &&
    grep -q "^left out: prep, history (track.py show Q1 --full; " "$1" && ! grep -q "^left out" "$2" &&
    grep -q "^status=submitted | grade=high | pipeline=approved, next technical interview [0-9-]* | todo=0 | login=-$" "$3" &&
    [ "$(grep -c "" "$3")" -eq 1 ] && grep -q "^no field bogus on Q6: one of " "$4" && grep -q "^exit=1$" "$4"' \
    _ "$T/n55-show.out" "$T/n55-full.out" "$T/n55-get.out" "$T/n55-bogus.out"
"$PY" -I "$S/records.py" show Q3 Q6 Q2 --env "$ENVF" >"$T/n55-context.out" 2>&1
check "records show 0.55.0: a job's context in at most 8 lines: row, link, process, to-dos, sign-in, questions, CV" sh -c '
    grep -q "^Q3 | needs-person | high | Gamma Inc | Engineer Q3$" "$1" && grep -q "^apply: https://example.com/apply/Q3$" "$1" &&
    grep -q "^todo: task answer the essay$" "$1" && grep -q "^questions: essay-q3$" "$1" &&
    grep -q "^pipeline: approved, next technical interview " "$1" && grep -q "^login: Workday · Beta needs-sign-in$" "$1" &&
    [ "$(grep -c "^cv: backend | letter: yes$" "$1")" -eq 3 ] && [ "$(grep -c "" "$1")" -le 24 ] &&
    ! grep -q "\"prep\"\|history" "$1"' _ "$T/n55-context.out"
track list --open >"$T/n55-open.out" 2>&1
track list --count >"$T/n55-count.out" 2>&1
track list --employer "Acme Corp" >"$T/n55-employer.out" 2>&1
track list submitted >"$T/n55-list.out" 2>&1
check "track list 0.55.0: --open leaves out ended jobs, tab-separated; --count; --employer; a status as before" sh -c '
    [ "$(grep -c "" "$1")" -eq 7 ] && ! grep -q "^Q5\|^Q7" "$1" &&
    grep -q "^Q1	to-apply	high	Acme Corp	Engineer Q1$" "$1" && grep -q "^submitted	2$" "$2" &&
    grep -q "^total	9$" "$2" && [ "$(cut -f1 "$3" | tr "\n" " ")" = "Q1 Q9 " ] &&
    [ "$(grep -c "^Q[67] *submitted " "$4")" -eq 2 ]' \
    _ "$T/n55-open.out" "$T/n55-count.out" "$T/n55-employer.out" "$T/n55-list.out"
track queue >"$T/n55-queue.out" 2>&1
"$PY" -I "$S/choices.py" set WEAK_PER_DAY=2 --env "$ENVF" >/dev/null 2>&1
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
only = [dict(j, id=j["id"] + "w") for j in data["jobs"] if j["id"] == "Q4"]
json.dump({"jobs": only}, open(sys.argv[1] + ".weak.json", "w", encoding="utf-8"))
PYEOF
cp "$H/apply/targets.json" "$T/n55-targets.json"
cp "$H/apply/targets.json.weak.json" "$H/apply/targets.json"
track queue >"$T/n55-weak.out" 2>&1
cp "$T/n55-targets.json" "$H/apply/targets.json"
check "track queue 0.55.0: round 1 before 2 before 3; a sign-in makes round 2; a day's room holds; an all-weak batch says so" sh -c '
    [ "$(grep "^[123] | " "$1" | cut -d" " -f1,3 | tr "\n" ";")" = "1 Q1;2 Q2;3 Q3;3 Q8;" ] &&
    grep -q "^1 | Q1 | high | - | cv backend | letter yes | waits - | Acme Corp | Engineer Q1$" "$1" &&
    grep -q "^2 | Q2 | normal | Workday · Beta: needs sign-in | cv backend | letter yes | waits account | Beta Ltd | " "$1" &&
    grep -q "^3 | Q8 | normal | .* | waits needs | Theta Co | " "$1" &&
    grep -q "^held: Q4 | Delta Co | weak: over today.s WEAK_PER_DAY$" "$1" && ! grep -q "^all weak$" "$1" &&
    grep -q "^1 | Q4w | weak | " "$2" && grep -q "^all weak$" "$2"' _ "$T/n55-queue.out" "$T/n55-weak.out"
for name in waiting steps outcomes logins stale; do "$PY" -I "$S/records.py" q $name --env "$ENVF" >"$T/n55-q-$name.out" 2>&1; done
"$PY" -I "$S/records.py" q employer "Acme Corp" --env "$ENVF" >"$T/n55-q-employer.out" 2>&1
check "records q 0.55.0: waiting, steps, outcomes, logins, stale and one employer, tab-separated, each with its count" sh -c '
    grep -q "^Q2	account-needed	account	Workday · Beta	Beta Ltd	Engineer Q2$" "$1/n55-q-waiting.out" &&
    grep -q "^2 waiting$" "$1/n55-q-waiting.out" &&
    grep -q "^[0-9-]*	14:00	Q6	Zeta Co	technical interview$" "$1/n55-q-steps.out" && grep -q "^1 steps$" "$1/n55-q-steps.out" &&
    grep -q "^[0-9-]*	rejected	Q7	Eta Co	Engineer Q7$" "$1/n55-q-outcomes.out" && grep -q "^1 outcomes$" "$1/n55-q-outcomes.out" &&
    grep -q "^Workday · Beta	site	needs-sign-in	1	sign in$" "$1/n55-q-logins.out" && grep -q "^1 logins$" "$1/n55-q-logins.out" &&
    grep -q "	Q3	needs-person	Gamma Inc	" "$1/n55-q-stale.out" && ! grep -q "	Q7	" "$1/n55-q-stale.out" &&
    grep -q "^Q1	to-apply	high	Engineer Q1$" "$1/n55-q-employer.out" && grep -q "^verdict	" "$1/n55-q-employer.out" &&
    grep -q "^2 employer$" "$1/n55-q-employer.out"' _ "$T"
"$PY" -I "$S/usage.py" last-run --env "$ENVF" >"$T/n55-last0.out" 2>&1
"$PY" -I - "$H/apply/usage-log.jsonl" <<'PYEOF'
import json
import sys

rows = [{"time": "2026-11-26T19:00:00", "step": "run", "result": "started"},
        {"time": "2026-11-26T21:40:00", "step": "run", "result": "ok"},
        {"time": "2026-11-27T19:00:00", "step": "run", "result": "started"}]
with open(sys.argv[1], "a", encoding="utf-8") as f:
    f.write("".join(json.dumps(r) + "\n" for r in rows))
PYEOF
"$PY" -I "$S/usage.py" last-run --env "$ENVF" >"$T/n55-last.out" 2>&1
"$PY" -I "$S/usage.py" log run ok --env "$ENVF" >/dev/null 2>&1
"$PY" -I "$S/usage.py" last-run --env "$ENVF" >"$T/n55-last-closed.out" 2>&1
"$PY" -I "$S/career_view.py" get person.phone --env "$ENVF" >"$T/n55-cperson.out" 2>&1; echo "exit=$?" >>"$T/n55-cperson.out"
"$PY" -I "$S/career_view.py" get preferences.locations --env "$ENVF" >"$T/n55-cget.out" 2>&1
"$PY" -I "$S/career_view.py" get nope.x --env "$ENVF" >"$T/n55-cnone.out" 2>&1; echo "exit=$?" >>"$T/n55-cnone.out"
"$PY" -I "$S/career_view.py" answer notice_period --env "$ENVF" >"$T/n55-answer.out" 2>&1
"$PY" -I "$S/career_view.py" answer smoker --env "$ENVF" >"$T/n55-noanswer.out" 2>&1; echo "exit=$?" >>"$T/n55-noanswer.out"
"$PY" -I "$S/logins.py" show --open --env "$ENVF" >"$T/n55-logins.out" 2>&1
check "one fact, one call 0.55.0: the last run's start; a master-record key; a form answer or \"not in the records\"" sh -c '
    grep -q "^no run started yet$" "$1/n55-last0.out" && grep -q "^2026-11-26T19:00:00$" "$1/n55-last.out" &&
    grep -q "^2026-11-27T19:00:00$" "$1/n55-last-closed.out" &&
    grep -q "^person.phone: the person.s own facts are in their profile" "$1/n55-cperson.out" &&
    grep -q "^exit=1$" "$1/n55-cperson.out" &&
    grep -q "^\[\"Rome\"\]$" "$1/n55-cget.out" && grep -q "^no such key: nope.x$" "$1/n55-cnone.out" &&
    grep -q "^exit=1$" "$1/n55-cnone.out" && grep -q "^1 month$" "$1/n55-answer.out" &&
    grep -q "^not in the records$" "$1/n55-noanswer.out" && grep -q "^exit=1$" "$1/n55-noanswer.out" &&
    [ "$(grep -c "" "$1/n55-logins.out")" -eq 1 ] && grep -q "^Workday · Beta " "$1/n55-logins.out"' _ "$T"
for s in track questions usage; do "$PY" -I "$S/$s.py" bogus --env "$ENVF" >"$T/n55-wrong-$s.out" 2>&1; echo "exit=$?" >>"$T/n55-wrong-$s.out"; done
"$PY" -I "$S/track.py" --help set >"$T/n55-help-set.out" 2>&1; echo "exit=$?" >>"$T/n55-help-set.out"
"$PY" -I "$S/track.py" --help >"$T/n55-help.out" 2>&1
"$PY" -I "$S/track.py" set J1 >"$T/n55-wrong-set.out" 2>&1
track show Q1 --help >"$T/n55-help-late.out" 2>&1
check "usage 0.55.0: a wrong call prints its own usage under 300 characters; --help <command> only that command" sh -c '
    for s in track questions usage; do [ "$(wc -c <"$1/n55-wrong-$s.out")" -lt 300 ] && grep -q "^usage: $s.py <command> " "$1/n55-wrong-$s.out" &&
        grep -q "^exit=1$" "$1/n55-wrong-$s.out" || exit 1; done
    [ "$(grep -c "^python -I track.py set " "$1/n55-help-set.out")" -eq 2 ] && ! grep -q "track.py add" "$1/n55-help-set.out" &&
    grep -q "^exit=0$" "$1/n55-help-set.out" && [ "$(wc -c <"$1/n55-help.out")" -gt 5000 ] &&
    [ "$(wc -c <"$1/n55-wrong-set.out")" -lt 300 ] && grep -q "\"id\": \"Q1\"" "$1/n55-help-late.out"' _ "$T"
"$PY" -I "$S/check_setup.py" --env "$ENVF" >"$T/n55-setup-small.out" 2>&1
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
data["jobs"][0]["history"] = [{"date": "2026-11-01", "status": "found", "note": "x" * 1000}] * 1100
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
"$PY" -I "$S/check_setup.py" --env "$ENVF" >"$T/n55-setup-big.out" 2>&1
check "check_setup 0.55.0: a tracker over 1 MB in one file is a warning that names the split; a small one is none" sh -c '
    ! grep -q "Tracker in one file" "$1" &&
    grep -q "^WARN .*Tracker in one file.* KB, rewritten at every change: track.py split (a dry run" "$2"' \
    _ "$T/n55-setup-small.out" "$T/n55-setup-big.out"
cat >"$T/t55.py" <<'PYEOF'
import sys

plugin = sys.argv[1]
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
rules = read("RULES.md")
assert "is read through its script, never with `cat`, `sed` or inline Python" in rules
assert "`career_view.py answer <key>`" in rules and '"not in the records": ask on the Questions page' in rules
plan = read("skills/plan/SKILL.md")
assert "`track.py queue`" in plan and "`all weak`" in plan and "(`track.py list`)" not in plan
assert "`records.py show <id>`" in read("skills/apply/SKILL.md") and "letter_txt" not in read("skills/apply/SKILL.md")
coordinate = read("skills/coordinate/SKILL.md")
assert "`sessions.py stale-handoffs`" in coordinate and "`records.py show <id>`" in coordinate
assert "this\n   session opens no record for them" in read("skills/search/SKILL.md")
assert "career_view.py get\n   preferences.interview_scheduling" in read("skills/prepare/SKILL.md")
tools = read("RULES/tools.md")
assert "`<script> --help <command>`" in tools and "`views.py`" in tools and "`cli.py`" in tools
# No script ends a wrong call with its whole docstring any more.
import glob
left = [p for p in glob.glob(f"{plugin}/scripts/*.py") if "sys.exit(__doc__)" in open(p, encoding="utf-8").read()]
assert not left, left
PYEOF
check "0.55.0 text: records read through their scripts; a fact asked, never inferred; the plan by the queue" \
    "$PY" -I "$T/t55.py" "$S/.."
# --- 0.56.0 (the plan's commit 5): applying: every form by an applier; filling rules in two files; the brief file ----
mkhome "$T/h58" flat
use "$T/h58"
"$PY" -I - "$H/apply/targets.json" <<'PYEOF'
import json
import sys

prep = {"id": "A1", "title": "Engineer", "action": "apply", "platform": "Greenhouse", "variant": "backend",
        "apply_url": "https://example.com/apply/A1", "letter_pdf": "apply/letters/A1.pdf",
        "letter_txt": "apply/letters/A1.txt", "needs": [],
        "answers": [{"question": "Why us?", "answer": "x" * 400}, {"question": "Notice period", "answer": "1 month"}]}
job = {"id": "A1", "company": "Acme Corp", "title": "Engineer", "url": "https://example.com/A1", "status": "to-apply",
       "note": "ready", "prep": prep, "history": [{"date": "2026-11-20", "status": "to-apply", "note": "ready"}]}
json.dump({"jobs": [job]}, open(sys.argv[1], "w", encoding="utf-8"))
PYEOF
track brief A1 >"$T/b58-old.out" 2>&1
track brief A1 --out "$T/briefs58" >"$T/b58-out.out" 2>&1
check "track brief --out 0.56.0: the brief as a file: every answer whole, the letter text, name, email and phone" sh -c '
    grep -q "^A1 -> .*/briefs58/A1.txt$" "$1" && [ "$(grep -c "" "$1")" -eq 1 ] && ! grep -q "jane@example.com" "$1" &&
    grep -q "^filling: LETTERS=asked EMAILED_CODES=off OPTIONAL_FIELDS=off first_name=Jane$" "$2" &&
    grep -q "^contact: name=Jane Doe | email=jane@example.com | phone=+39 06 0000 0000$" "$2" &&
    grep -q "^   letter_txt: apply/letters/A1.txt$" "$2" && grep -q "=> x\{400\}$" "$2" &&
    ! grep -q "1990-01-02\|Example Street\|vegetarian" "$2"' _ "$T/b58-out.out" "$T/briefs58/A1.txt"
check "track brief 0.56.0: without --out the output is the one it was: answers cut, no contact line" sh -c '
    grep -q "^filling: LETTERS=asked EMAILED_CODES=off OPTIONAL_FIELDS=off first_name=Jane$" "$1" &&
    grep -q "^== A1 Acme Corp | Engineer | apply | Greenhouse$" "$1" &&
    grep -q "^   url: https://example.com/apply/A1$" "$1" && grep -q "^   cv:  | letter: apply/letters/A1.pdf$" "$1" &&
    grep -q "^   Q: Why us? => x\{150\}$" "$1" && grep -q "^   Q: Notice period => 1 month$" "$1" &&
    ! grep -q "^contact:\|letter_txt" "$1" && ! grep -q "jane@example.com" "$1"' _ "$T/b58-old.out"
cat >"$T/t58.py" <<'PYEOF'
import sys

plugin = sys.argv[1]
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
pointer, applier, session = read("references/filling.md"), read("references/filling-applier.md"), \
    read("references/filling-session.md")
assert len(pointer) < 600 and "filling-applier.md" in pointer and "filling-session.md" in pointer
assert "(session)" not in applier and "(session)" not in session
assert "One `browser_batch` with every fill of that page" in applier and "slice(0, 5000)" in applier
assert "are never in a brief" in applier and "Read the title back before you return" in applier
# Rules of the old single file that an applier must still read.
for line in ("return before Submit, also when the brief says", "a gender, demographic or EEO field: stop and return it",
             "Read the hint under a count question", "return which fields"):
    assert line in applier, line
assert "never handed to a screen-and-prepare agent or an applier" in session
for line in ("- Every held form is named the same way", "- A held form whose tab is gone",
             'blocked "<what it shows>"', "form_answers.years_of_experience", "track.py brief <id> ... --out <dir>"):
    assert line in session, line
agent = read("agents/applier.md")
assert "references/filling-applier.md` first" in agent and "one `browser_batch` with every fill" in agent
assert "read its title back" in agent and "8000" not in agent and "browser_batch" in agent.split("---")[1]
assert "only the fields whose value did not come from your brief" in agent
skill = read("skills/apply/SKILL.md")
assert "Every form is filled by a `cenk-jobs:applier`, a single one too" in skill
assert "named after the site" in skill and "dover, marketplaces" not in skill
assert "`track.py brief <id> --out <dir>`" in skill and "filling-session.md" in skill
assert "Every form is filled by a `cenk-jobs:applier`, a single one too" in read("skills/coordinate/SKILL.md")
PYEOF
check "0.56.0 text: every form by an applier; a page in three calls; the session's and the applier's filling rules" \
    "$PY" -I "$T/t58.py" "$S/.."
# --- 0.57.0 (the plan's commit 3, part one): one value of the master record written; the state from the records -----
mkhome "$T/h57" flat
use "$T/h57"
career() { "$PY" -I "$S/career_view.py" "$@" --env "$ENVF"; }
career set form_answers.notice_period '"2 months"' --old '"3 months"' >"$T/k57-wrong.out" 2>&1; echo "exit=$?" >>"$T/k57-wrong.out"
cp "$H/career-records/career.json" "$T/k57-before.json"
career set form_answers.smoker no >"$T/k57-nokey.out" 2>&1; echo "exit=$?" >>"$T/k57-nokey.out"
career set person.phone '"x"' >"$T/k57-person.out" 2>&1; echo "exit=$?" >>"$T/k57-person.out"
career set form_answers..x yes --new-key >"$T/k57-emptypart.out" 2>&1; echo "exit=$?" >>"$T/k57-emptypart.out"
career set form_answers.brand_new yes --new-key --old no >"$T/k57-oldmissing.out" 2>&1; echo "exit=$?" >>"$T/k57-oldmissing.out"
cmp -s "$H/career-records/career.json" "$T/k57-before.json"; echo "same=$?" >"$T/k57-same.out"
career set form_answers.notice_period '"2 months"' --old '"1 month"' >"$T/k57-set.out" 2>&1
career set form_answers.notice_period '"2 months"' >"$T/k57-again.out" 2>&1
career set form_answers.driving_licence yes --new-key >"$T/k57-new.out" 2>&1
career answer notice_period >"$T/k57-answer.out" 2>&1
cat >"$T/t57.py" <<'PYEOF'
import json
import sys

home, tmp = sys.argv[1], sys.argv[2]
out = lambda name: open(f"{tmp}/k57-{name}.out", encoding="utf-8").read()  # noqa: E731
assert "refused: form_answers.notice_period holds another value than --old" in out("wrong") and "exit=3" in out("wrong")
assert "no such key: form_answers.smoker: --new-key makes it" in out("nokey") and "exit=1" in out("nokey")
assert "the person's own facts are in their profile" in out("person") and "exit=1" in out("person")
assert "is no key" in out("emptypart") and "exit=1" in out("emptypart")
assert "holds no value: --old has nothing to replace" in out("oldmissing") and "exit=3" in out("oldmissing")
assert out("same").strip() == "same=0"  # no refused call changed the file
assert out("set").strip() == "ok form_answers.notice_period"
assert out("again").strip() == "unchanged form_answers.notice_period"
assert out("new").strip() == "ok form_answers.driving_licence" and out("answer").strip() == "2 months"
record = json.load(open(f"{home}/career-records/career.json", encoding="utf-8"))
assert record["form_answers"] == {"notice_period": "2 months", "driving_licence": "yes"}, record["form_answers"]
assert record["never_claim"] == ["a PhD"]  # every other key as it was
history = [json.loads(x) for x in open(f"{home}/career-records/career-history.jsonl", encoding="utf-8")]
assert [(h["key"], h["old"]) for h in history] == [("form_answers.notice_period", "1 month")], history
# The change log names the file and the top-level key, never a value.
log = [json.loads(x) for x in open(f"{home}/apply/changes.jsonl", encoding="utf-8")]
career = [x for x in log if x["file"].endswith("career.json")]
assert len(career) == 2 and all(x["ids"] == ["form_answers"] and x["script"] == "career_view.py" for x in career), log
assert "2 months" not in open(f"{home}/apply/changes.jsonl", encoding="utf-8").read()
PYEOF
check "career_view set 0.57.0: one value written; a wrong --old exits 3; a new key needs --new-key; the old value kept" \
    "$PY" -I "$T/t57.py" "$H" "$T"
"$PY" -I - "$H" <<'PYEOF'
import json
import sys

home = sys.argv[1]
jobs = [{"id": f"W{n:02d}", "company": f"Employer number {n} Holding", "title": "Engineer", "url": f"https://example.com/{n}",
         "status": "needs-person", "note": "x", "waits_on": {"kind": "person", "since": "2026-11-20"},
         "history": [{"date": "2026-11-20", "status": "needs-person", "note": "x"}]} for n in range(60)]
jobs.append({"id": "S1", "company": "Zeta Co", "title": "Engineer", "url": "https://example.com/s1", "status": "submitted",
             "note": "sent", "applied": "2026-11-10", "history": []})
json.dump({"jobs": jobs}, open(f"{home}/apply/targets.json", "w", encoding="utf-8"))
json.dump({"S1": {"stage": "approved", "steps": [{"name": "technical interview", "date": "2099-01-05", "time": "14:00"}]}},
          open(f"{home}/apply/pipeline.json", "w", encoding="utf-8"))
json.dump({"synced": "", "order": [], "sessions": [
    {"id": "local_a1", "name": "apply-acme", "title": "Apply · Acme", "state": "you", "waits": "your yes to send 2 forms"},
    {"id": "local_b2", "name": "prep-old", "title": "Done · prep", "state": "done"}]},
    open(f"{home}/apply/sessions.json", "w", encoding="utf-8"))
PYEOF
"$PY" -I "$S/records.py" state --env "$ENVF" >"$T/s57.out" 2>&1
"$PY" -I "$S/records.py" check --env "$ENVF" >"$T/s57-check.out" 2>&1; echo "exit=$?" >>"$T/s57-check.out"
check "records check 0.57.0: the master record, now a recordlib kind, is no record the check reads" sh -c '
    grep -q "^check: [0-9]* record faults$" "$1" && grep -q "^exit=0$" "$1" && ! grep -q "Traceback" "$1"' _ "$T/s57-check.out"
"$PY" -I "$S/records.py" state --write --env "$ENVF" >"$T/s57-write.out" 2>&1
check "records state 0.57.0: the coordinator's hand-off from the records, under 1,500 characters; --write saves it" sh -c '
    [ "$(tr -d "\r" <"$1" | wc -c)" -le 1501 ] && [ "$(tr -d "\r" <"$1" | wc -c)" -ge 1300 ] &&
    grep -q "^# Job search coordinator: state from the records, " "$1" &&
    grep -q "^Waits on the person (60; records.py q waiting):$" "$1" && grep -q "^- W00 Employer number 0 Holding: needs-person (person)$" "$1" &&
    grep -q "^- +[0-9]* more$" "$1" && grep -q "^- 2099-01-05 14:00 S1 Zeta Co: technical interview$" "$1" &&
    grep -q "^Open sessions (1; sessions.py show):$" "$1" && grep -q "^- apply-acme: you, your yes to send 2 forms$" "$1" &&
    ! grep -q "prep-old" "$1" && grep -q "^ok state -> .*/handoffs/job-search-coordinator.md (" "$2" &&
    grep -q "^Waits on the person (60; " "$3/handoffs/job-search-coordinator.md"' \
    _ "$T/s57.out" "$T/s57-write.out" "$H"
# --- 0.58.0 (the plan's commit 3, part two): one batch write; hand-offs as lines ---
# Two equal folders: h58b takes the lines through records.py apply, h58c the same commands one by one.
mkhome "$T/h58b" flat
mkhome "$T/h58c" flat
cat >"$T/f58.py" <<'PYEOF'
import json
import sys


def job(i, company, status, **more):
    return dict({"id": i, "company": company, "title": f"Engineer {i}", "url": f"https://example.com/{i}",
                 "status": status, "note": "x", "history": [{"date": "2026-11-20", "status": status, "note": "x"}]},
                **more)


for home in sys.argv[1:]:
    jobs = [job("B1", "Acme Corp", "to-apply"), job("B2", "Acme Corp", "to-apply"), job("B3", "Beta Ltd", "to-apply"),
            job("B4", "Gamma Inc", "submitted", applied="2026-11-20"),
            job("B5", "Delta Co", "submitted", applied="2026-11-20"),
            job("B6", "Eps Co", "to-apply", todo=[{"kind": "task", "text": "old task", "since": "2026-11-20"}]),
            job("B7", "Zeta Co", "needs-person", waits_on={"kind": "person", "since": "2026-11-20"},
                todo=[{"kind": "todo", "text": "answer the recruiter", "since": "2026-11-20"}]),
            job("B8", "Eta Co", "to-apply"),
            # Its session named the held form in a to-do of its own (references/filling-session.md).
            job("B9", "Theta Co", "to-apply", todo=[{
                "kind": "urgent", "since": "2026-11-20", "where": "pc",
                "text": 'Held: ">>> Jane: Theta review, Submit sends it <<<", https://theta.example/apply/9'}])]
    json.dump({"jobs": jobs}, open(f"{home}/apply/targets.json", "w", encoding="utf-8"))
    json.dump({"B5": {"stage": "approved", "steps": [{"name": "screening call", "date": "2026-11-25"}]}},
              open(f"{home}/apply/pipeline.json", "w", encoding="utf-8"))
    json.dump({"synced": "", "order": [], "sessions": [
        {"id": "local_a1", "name": "apply-acme", "title": "Apply Acme", "state": "ready"}]},
        open(f"{home}/apply/sessions.json", "w", encoding="utf-8"))
PYEOF
"$PY" -I "$T/f58.py" "$T/h58b" "$T/h58c"
# sum58.py <folder>: one sha256 over every file of the folder: two equal sums mean nothing was written.
cat >"$T/sum58.py" <<'PYEOF'
import hashlib
import os
import sys

total = hashlib.sha256()
for root, dirs, files in os.walk(sys.argv[1]):
    dirs.sort()
    for name in sorted(files):
        path = os.path.join(root, name)
        total.update(os.path.relpath(path, sys.argv[1]).replace(os.sep, "/").encode("utf-8"))
        with open(path, "rb") as fh:
            total.update(fh.read())
print(total.hexdigest())
PYEOF
use "$T/h58b"
apply58() { "$PY" -I "$S/records.py" apply "$@" --env "$ENVF"; }
sum58() { "$PY" -I "$T/sum58.py" "$H" >"$T/a58-$1.out"; }
mkdir -p "$H/handoffs"
cat >"$H/handoffs/apply-acme.md" <<'EOF'
set B1 submitted "sent with the backend CV" cv=CVs/backend.pdf letter=none
wait B2 account-needed "create the Workday account" login="Workday Acme"
todo B3 add task "write the essay" due=2026-12-05

todo B6 done all
step B4 add name="technical interview" date=2026-12-03 time=14:00
step B5 done 1 2026-11-25
step B5 add name="take-home" due=2026-12-10
step B5 set 2 due=2026-12-12
step B5 cancel 2 2026-12-01
outcome B4 rejected 2026-12-04 reason="position filled"
login "Workday Acme" needs-sign-up "no account yet"
log apply ok "2 sent"
question job "Why Acme?" job=B3
fact form_answers.notice_period="2 months"
fact form_answers.smoker=no
fact person.phone
held B8 ">>> Jane: Eta review, Submit sends it <<<" https://eta.example/apply/8 draft=no
draft B7 thread=18c2f0a1b2c3 reply
ask B7 essay "Why Zeta?"
weak technical "2026-11-29 Acme technical: Kafka consumer groups, answered weakly -> study rebalancing"
open B7 needs-person
open B1 to-apply
note "the Eta form has no login"
done sent=1 held=1 asked=1 open=2
EOF
sum58 sum0
apply58 "$H/handoffs/apply-acme.md" --check >"$T/a58-check.out" 2>&1; echo "exit=$?" >>"$T/a58-check.out"
sum58 sum1
apply58 "$H/handoffs/apply-acme.md" --session local_coord >"$T/a58-apply.out" 2>&1
echo "exit=$?" >>"$T/a58-apply.out"
sum58 sum2
apply58 "$H/handoffs/apply-acme.md" --session local_coord >"$T/a58-again.out" 2>&1
echo "exit=$?" >>"$T/a58-again.out"
sum58 sum3
cp -r "$T/h58b" "$T/h58b1"  # the folder as the first file left it
# The same writes, each by its own command, in the second folder.
use "$T/h58c"
{
    track set B1 submitted "sent with the backend CV" cv=CVs/backend.pdf letter=none
    track wait B2 account-needed "create the Workday account" login="Workday Acme"
    track todo B3 add task "write the essay" due=2026-12-05
    track todo B6 done all
    track step B4 add name="technical interview" date=2026-12-03 time=14:00
    track step B5 done 1 2026-11-25
    track step B5 add name="take-home" due=2026-12-10
    track step B5 set 2 due=2026-12-12
    track step B5 cancel 2 2026-12-01
    track outcome B4 rejected 2026-12-04 reason="position filled"
    "$PY" -I "$S/logins.py" set "Workday Acme" needs-sign-up "no account yet" --env "$ENVF"
    "$PY" -I "$S/usage.py" log apply ok "2 sent" --env "$ENVF"
    questions add job "Why Acme?" job=B3
    "$PY" -I "$S/career_view.py" set form_answers.notice_period "2 months" --env "$ENVF"
    track todo B8 add todo ">>> Jane: Eta review, Submit sends it <<< (the site keeps a draft: no)" \
        link=https://eta.example/apply/8 session=local_a1
    "$PY" -I "$S/sessions.py" set local_a1 tab=yes --env "$ENVF"
    track todo B7 add todo "Send the draft: reply (thread 18c2f0a1b2c3)"
} >"$T/a58-direct.out" 2>&1
use "$T/h58b"
# Bad lines: checked first (nothing written), then applied (the right lines still run).
cat >"$T/bad58.txt" <<'EOF'
set B3 skipped "not a fit after all"
set B99 submitted "no such job"
set B2 sent "no such status"
bogus B1 x
todo B3 add chore "no such kind"
note "an open quote
step B5 done 9
fact person.phone="+39 06 0000 0000"
fact preferences.pay.day_rate=450
set B3 to-apply "x" --env /elsewhere/job-search.env
ask B7 answer "Is EUR 70-90k right?"
outcome B5 declined 2026-12-04 offer="EUR 90,000"
EOF
apply58 "$T/bad58.txt" --check >"$T/a58-badcheck.out" 2>&1; echo "exit=$?" >>"$T/a58-badcheck.out"
sum58 sum4
apply58 "$T/bad58.txt" >"$T/a58-bad.out" 2>&1; echo "exit=$?" >>"$T/a58-bad.out"
# Prose is never run: an older hand-off, the coordinator's state file, an essay that starts with an action word.
cat >"$H/handoffs/old-prose.md" <<'EOF'
# Handoff: apply-acme

Acme, Staff Engineer: submitted with the backend CV.
set B8 skipped "a line inside prose"
EOF
cat >"$H/handoffs/write-acme.answer.md" <<'EOF'
open source has been my way of working for ten years.
set B8 skipped "a line inside an essay"
EOF
"$PY" -I "$S/records.py" state --write --env "$ENVF" >/dev/null 2>&1
sum58 sum5
apply58 "$H/handoffs/old-prose.md" >"$T/a58-prose.out" 2>&1; echo "exit=$?" >>"$T/a58-prose.out"
apply58 "$H/handoffs/old-prose.md" --check >"$T/a58-prosecheck.out" 2>&1; echo "exit=$?" >>"$T/a58-prosecheck.out"
apply58 "$H/handoffs/job-search-coordinator.md" >"$T/a58-state.out" 2>&1; echo "exit=$?" >>"$T/a58-state.out"
apply58 "$H/handoffs/write-acme.answer.md" >"$T/a58-essay.out" 2>&1; echo "exit=$?" >>"$T/a58-essay.out"
sum58 sum6
# An edited hand-off: what the records already hold is added once.
cat >"$H/handoffs/prep-zeta.md" <<'EOF'
held B8 ">>> Jane: Eta review, Submit sends it <<<" https://eta.example/apply/8 draft=no
held B9 ">>> Jane: Theta review, Submit sends it <<<" https://theta.example/apply/9 draft=yes
draft B7 thread=18c2f0a1b2c3 reply
weak technical "2026-11-29 Acme technical: Kafka consumer groups, answered weakly -> study rebalancing"
weak behavioural "- 2026-11-29 Acme screening: notice period, answered late -> say it first"
note "one more"
done sent=0 held=1 asked=0 open=0
EOF
apply58 "$H/handoffs/prep-zeta.md" --session local_coord >"$T/a58-edited.out" 2>&1
echo "exit=$?" >>"$T/a58-edited.out"
# The lock, and lines from stdin.
cat >"$T/lock58.txt" <<'EOF'
todo B8 add todo "one more"
EOF
cat >"$T/locked58.txt" <<'EOF'
todo B8 add todo "never written"
note "never printed"
EOF
apply58 "$T/lock58.txt" --session local_coord >"$T/a58-lock.out" 2>&1; echo "exit=$?" >>"$T/a58-lock.out"
apply58 "$T/locked58.txt" --session local_other >"$T/a58-locked.out" 2>&1; echo "exit=$?" >>"$T/a58-locked.out"
apply58 - >"$T/a58-stdin.out" 2>&1 <<'EOF'
note "from stdin"
open B1 submitted
EOF
echo "exit=$?" >>"$T/a58-stdin.out"
# Without --session: the coordinator's records are refused; a file that only printed prints again.
cat >"$T/nosession58.txt" <<'EOF'
fact form_answers.notice_period="3 months"
weak roadmap "2026-11-29 study plan: system design first"
fact form_answers.smoker=no
note "kept"
EOF
apply58 "$T/nosession58.txt" >"$T/a58-nosession.out" 2>&1; echo "exit=$?" >>"$T/a58-nosession.out"
apply58 "$T/nosession58.txt" >"$T/a58-nosession2.out" 2>&1; echo "exit=$?" >>"$T/a58-nosession2.out"
# A held title that is only a part of another to-do's text still gets its own to-do.
cat >"$T/held58.txt" <<'EOF'
held B7 "recruiter" https://zeta.example/apply/7 draft=no
EOF
apply58 "$T/held58.txt" >"$T/a58-held.out" 2>&1; echo "exit=$?" >>"$T/a58-held.out"
apply58 >"$T/a58-usage.out" 2>&1; echo "exit=$?" >>"$T/a58-usage.out"
"$PY" -I "$S/records.py" --help apply >"$T/a58-help.out" 2>&1
cat >"$T/t58b.py" <<'PYEOF'
import json
import sys

part, tmp, b, c, plugin, first = sys.argv[1:7]
out = lambda name: open(f"{tmp}/a58-{name}.out", encoding="utf-8", errors="replace").read()  # noqa: E731
lines = lambda name: out(name).splitlines()  # noqa: E731
load = lambda home, rel: json.load(open(f"{home}/{rel}", encoding="utf-8"))  # noqa: E731
rows = lambda home, rel: [json.loads(x) for x in open(f"{home}/{rel}", encoding="utf-8") if x.strip()]  # noqa: E731
job = lambda home, i: next(j for j in load(home, "apply/targets.json")["jobs"] if j["id"] == i)  # noqa: E731
texts = lambda home, i: [t["text"] for t in job(home, i).get("todo") or []]  # noqa: E731
notes = lambda home, name: open(f"{home}/career-records/interview-lessons/{name}",  # noqa: E731
                                encoding="utf-8").read()
HELD = ">>> Jane: Eta review, Submit sends it <<< (the site keeps a draft: no)"
DRAFT = "Send the draft: reply (thread 18c2f0a1b2c3)"
WEAK = "- 2026-11-29 Acme technical: Kafka consumer groups, answered weakly -> study rebalancing"

if part == "check":
    assert lines("check") == ["checked 24, refused 0", "exit=0"], out("check")
    assert out("sum0") == out("sum1")  # nothing written
elif part == "same":
    # Every record is what the same commands, run one by one, left in the second folder.
    for rel in ("apply/targets.json", "apply/pipeline.json", "apply/questions.json", "career-records/career.json",
                "apply/sessions.json"):
        assert load(first, rel) == load(c, rel), rel
    bare = lambda home: [{k: v for k, v in r.items() if k != "checked"}  # noqa: E731
                         for r in load(home, "apply/logins.json")["logins"]]
    assert bare(first) == bare(c) and bare(c)[0]["status"] == "needs-sign-up", bare(first)
    logged = lambda home: [(r["step"], r["result"], r["note"])  # noqa: E731
                           for r in rows(home, "apply/usage-log.jsonl") if "step" in r]
    assert logged(first) == logged(c) == [("apply", "ok", "2 sent")], logged(first)
    # The change log names the same scripts, files and rows: each write went through its own command.
    changes = lambda home: [(r["script"], r["file"], r["ids"])  # noqa: E731
                            for r in rows(home, "apply/changes.jsonl")]
    assert changes(first) == changes(c) and len(changes(c)) == 16, changes(first)
    assert {s for s, _, _ in changes(c)} == {"track.py", "logins.py", "questions.py", "career_view.py", "sessions.py"}
    assert job(first, "B1")["status"] == "submitted" and job(first, "B1")["letter"] == "none"
    assert job(first, "B2")["waits_on"]["login"] == "Workday Acme" and not texts(first, "B6")
    assert texts(first, "B3") == ["write the essay"]
    steps = load(first, "apply/pipeline.json")["B5"]["steps"]
    assert (steps[0]["done"], steps[1]["due"], steps[1]["cancelled"]) == ("2026-11-25", "2026-12-12", "2026-12-01")
    assert load(first, "apply/pipeline.json")["B4"]["stage"] == "rejected"
    assert load(first, "career-records/career.json")["form_answers"]["notice_period"] == "2 months"
    assert "error" not in out("direct").lower() and "usage:" not in out("direct"), out("direct")
elif part == "handoff":
    said = lines("apply")
    assert said == [
        "question: job-b3-why-acme -> B3",
        "fact form_answers.notice_period: replaced a value (the old one: career-history.jsonl)",
        "fact form_answers.smoker=no: no such key -> career_view.py set form_answers.smoker ... --new-key",
        "fact person.phone: the profile holds it",
        'ask B7 essay "Why Zeta?" -> questions.py add job "..." job=B7',
        "open B1 to-apply: the tracker says submitted",
        "note: the Eta form has no login",
        "done sent=1 held=1 asked=1 open=2",
        'pages behind: refresh both (RULES/run.md, "Dashboard")',
        "applied 24, refused 0",
        "exit=0"], said
    held = job(first, "B8")["todo"]
    assert [(t["kind"], t["text"], t["link"], t["session"]) for t in held] == [
        ("todo", HELD, "https://eta.example/apply/8", "local_a1")], held
    assert load(first, "apply/sessions.json")["sessions"][0]["tab"] is True
    assert texts(first, "B7") == ["answer the recruiter", DRAFT], texts(first, "B7")
    assert notes(first, "technical.md").splitlines() == [WEAK]
    assert notes(first, "screening.md") == "" and notes(first, "roadmap.md") == ""  # made, empty
elif part == "fact":
    # A key the record lacks is printed with its command, never written; a profile key is only named.
    record = load(b, "career-records/career.json")
    assert "smoker" not in record["form_answers"] and "day_rate" not in record["preferences"]["pay"], record
    assert "person" not in record and "+39" not in out("apply") + out("bad") + out("badcheck")
    assert ("fact preferences.pay.day_rate=<line 9>: no such key -> career_view.py set preferences.pay.day_rate ... "
            "--new-key") in lines("bad"), out("bad")
    assert "450" not in out("bad") and "70-90k" not in out("bad")
    history = rows(b, "career-records/career-history.jsonl")
    assert [(h["key"], h["old"]) for h in history] == [("form_answers.notice_period", "1 month")], history
elif part == "again":
    assert lines("again")[0].startswith("already applied 20") and lines("again")[0].endswith(": nothing changed")
    assert lines("again")[1:] == ["exit=0"], out("again")
    assert out("sum2") == out("sum3") and out("sum1") != out("sum2")  # the first run wrote, the second nothing
    ledger = rows(b, "apply/apply-ledger.jsonl")
    assert (ledger[0]["applied"], ledger[0]["refused"], ledger[0]["unchanged"]) == (24, 0, 0), ledger[0]
    assert len(ledger[0]["sha"]) == 64 and sorted(ledger[0]) == ["applied", "at", "refused", "sha", "unchanged"]
elif part == "badcheck":
    assert lines("badcheck") == [
        "line 2: refused: no job B99 in the tracker",
        "line 3: refused: no status 'sent'",
        "line 4: refused: no action 'bogus'",
        "line 5: refused: no to-do kind 'chore'",
        "line 6: unreadable: No closing quotation",
        "line 8: refused: fact person.phone: a profile key takes no value here (profilelib.py set writes it)",
        "line 10: refused: --env is no argument of a line",
        "checked 12, refused 7",
        "exit=1"], out("badcheck")
    assert out("sum3") == out("sum4")  # nothing written
elif part == "bad":
    said = lines("bad")
    assert said[:7] == lines("badcheck")[:7], said
    assert said[7] == "line 1: dropped 1 to-do(s): write the essay", said[7]  # what a set took off an ended job
    assert said[8].startswith("line 7: refused: step done <n>: B5 has 2 step(s)"), said[8]  # its command's refusal
    assert said[10] == ('ask B7 answer "Is [private] right?" (line 11) -> questions.py add fact "..." '
                        "key=<answer key> job=B7"), said[10]
    # A command's refusal that echoes its argument shows no pay figure.
    assert said[11].startswith("line 12: refused: outcome declined takes ") and "[private]" in said[11], said[11]
    assert "90,000" not in out("bad")
    assert said[-2:] == ["applied 3, refused 9", "exit=0"], said
    assert job(b, "B3")["status"] == "skipped" and job(b, "B2")["status"] == "account-needed"
    assert "done" not in load(b, "apply/pipeline.json")["B5"]["steps"][1]
elif part == "prose":
    for name in ("prose", "prosecheck", "state"):
        assert lines(name) == ["not a line file: read it by hand", "exit=2"], out(name)
    assert lines("essay") == ["line 1: refused: open <job id> <status>", "not a line file: read it by hand",
                              "exit=2"], out("essay")
    assert out("sum5") == out("sum6") and job(b, "B8")["status"] == "to-apply"
elif part == "edited":
    assert lines("edited") == ["held B8: no session row -> sessions.py set prep-zeta tab=yes",
                               "held B9: no session row -> sessions.py set prep-zeta tab=yes", "note: one more",
                               "done sent=0 held=1 asked=0 open=0", "applied 3, refused 0, unchanged 4", "exit=0"]
    assert texts(b, "B8").count(HELD) == 1 and texts(b, "B7").count(DRAFT) == 1
    assert len(texts(b, "B9")) == 1  # the to-do its session wrote names the tab title: no second one
    assert notes(b, "technical.md").splitlines() == [WEAK]
    assert notes(b, "screening.md").splitlines() == [
        "- 2026-11-29 Acme screening: notice period, answered late -> say it first"]
elif part == "lock":
    assert lines("lock")[-2:] == ["applied 1, refused 0", "exit=0"], out("lock")
    assert json.load(open(f"{b}/.coordinator.lock", encoding="utf-8"))["id"] == "local_coord"
    assert lines("locked")[0].startswith("another coordinator holds the lock: local_coord"), out("locked")
    assert lines("locked")[1:] == ["exit=1"] and "never printed" not in out("locked")
    assert "one more" in texts(b, "B8") and "never written" not in texts(b, "B8")
    assert lines("stdin") == ["note: from stdin", "applied 2, refused 0", "exit=0"], out("stdin")
    # The ledger: the four files that changed something; no check, no prose, no refused lock, no stdin.
    counts = [(r["applied"], r["refused"], r["unchanged"]) for r in rows(b, "apply/apply-ledger.jsonl")]
    assert counts == [(24, 0, 0), (3, 9, 0), (3, 0, 4), (1, 0, 0), (1, 0, 0)], counts
elif part == "guard":
    theirs = "the coordinator's, a hand-off line applied with --session"
    assert lines("nosession") == [
        f"line 1: refused: the master record: {theirs}",
        f"line 2: refused: the study notes: {theirs}",
        "fact form_answers.smoker=no: no such key -> career_view.py set form_answers.smoker ... --new-key",
        "note: kept", "applied 2, refused 2", "exit=0"], out("nosession")
    assert lines("nosession2") == lines("nosession")  # only printed: never in the ledger, so it prints again
    assert load(b, "career-records/career.json")["form_answers"]["notice_period"] == "2 months"
    assert notes(b, "roadmap.md") == ""
    assert lines("held") == ["held B7: no session row -> sessions.py set held58 tab=yes",
                             'pages behind: refresh both (RULES/run.md, "Dashboard")', "applied 1, refused 0",
                             "exit=0"], out("held")
    assert "recruiter (the site keeps a draft: no)" in texts(b, "B7") and "answer the recruiter" in texts(b, "B7")
elif part == "text":
    read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
    assert lines("usage")[0] == "usage: records.py apply <file|-> [--session <id>] [--check]", out("usage")
    assert "exit=1" in lines("usage")
    helped = out("help")
    assert helped.startswith("python -I records.py apply <file|-> [--session <id>] [--check]")
    handoff = read("references/handoff.md")
    for line in ('held <job id> "<tab title>" <link> draft=yes|no',
                 "draft <job id> thread=<thread id> reply|withdrawal|application",
                 'ask <job id> decision|essay|answer|account|code|other "<text>"', "fact <key>=<value>",
                 'weak technical|behavioural|roadmap "<line>"', "open <job id> <status>", 'note "<text>"',
                 "done sent=<n> held=<n> asked=<n> open=<n>"):
        assert f"- `{line}`: " in handoff and f"    {line} " in helped, line
    assert "`records.py apply handoffs/<short name>.md --check`" in handoff
    coordinate = read("skills/coordinate/SKILL.md")
    assert "`records.py apply <file> --session <its own id>`" in coordinate
    assert "One block per job, by company and role: status (`submitted`" not in coordinate
    for skill in ("coordinate", "apply", "search", "plan", "prepare", "write", "practice"):
        assert "../../references/handoff.md" in read(f"skills/{skill}/SKILL.md"), skill
    for skill in ("apply", "search", "plan", "prepare"):
        text = read(f"skills/{skill}/SKILL.md")
        assert "`records.py apply <file>`" in text and "`records.py apply <file> --check`" in text, skill
    assert "references/handoff.md" in read("RULES.md") and "references/handoff.md" in read("RULES/urgent.md")
    assert "the shared records only through their scripts, which refuse a stale base" in read("RULES.md")
    assert "Only it writes the" not in read("RULES.md") and "instead of writing records" not in read("RULES.md")
    assert "apply (a file of writes" in read("RULES/tools.md")
else:
    sys.exit(f"no part {part}")
PYEOF
t58b() { "$PY" -I "$T/t58b.py" "$1" "$T" "$T/h58b" "$T/h58c" "$S/.." "$T/h58b1"; }
check "records apply 0.58.0: --check on a right file says how many lines it checked and writes nothing" t58b check
check "records apply 0.58.0: one of each action leaves each record as its own command does" t58b same
check "records apply 0.58.0: hand-off lines: held and draft to-dos, tab=yes, the study note; the rest is printed" \
    t58b handoff
check "records apply 0.58.0: a fact for a key the record lacks is printed, not written; no profile or pay value" \
    t58b fact
check "records apply 0.58.0: the same file again changes nothing and says so" t58b again
check "records apply 0.58.0: --check on bad lines names each with its number, exits 1 and writes nothing" t58b badcheck
check "records apply 0.58.0: a refused line names its number and the rest still apply" t58b bad
check "records apply 0.58.0: prose (an older hand-off, the state file, an essay) exits 2 and changes nothing" t58b prose
check "records apply 0.58.0: an edited hand-off adds its held, draft and weak lines once" t58b edited
check "records apply 0.58.0: --session takes the lock; another coordinator's lock: nothing written; stdin: no ledger" \
    t58b lock
check "records apply 0.58.0: no --session: a fact and a weak line refused; printed lines again; a held title whole" \
    t58b guard
check "0.58.0 text: the hand-off lines in references/handoff.md and the help; the skills and rules point to it" \
    t58b text
# --- 0.59.0 (the plan's commit 4, part one): sessions by id; quiet checks ---
# h59: the sessions record, the setup check, logins, questions and the usage report; h59j: the same sessions record
# synced from the list as JSON; h59s: hand-offs older and newer than their sessions; h59x: the export's check lines.
mkhome "$T/h59" flat
mkhome "$T/h59j" flat
mkhome "$T/h59s" flat
mkhome "$T/h59x" flat
cat >"$T/f59.py" <<'PYEOF'
import datetime
import hashlib
import json
import os
import subprocess
import sys

mode = sys.argv[1]
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def job(i, company, status, **more):
    return dict({"id": i, "company": company, "title": "Engineer", "url": f"https://example.com/{i}",
                 "status": status, "note": "x", "history": [{"date": day(-12), "status": status, "note": "x"}]}, **more)


def stale_folder(home, n):
    write(f"{home}/job-applications/not-applied/Employer {n:02d} Holding - Engineer/overview.md",
          f"# Employer {n:02d} Holding - Engineer\n\n- **Job id:** S{n:02d}\n")


if mode == "title":  # f59.py title <home> <scripts>: a title with a middle dot never goes through the shell's argv
    home, scripts = sys.argv[2:4]
    done = subprocess.run([sys.executable, "-I", f"{scripts}/sessions.py", "add", "local_t1", "name=titled",
                           "title=You · Titled piece", "--env", f"{home}/job-search.env"],
                          capture_output=True, text=True, encoding="utf-8")
    print((done.stdout + done.stderr).strip())
elif mode == "lists":  # f59.py lists <tmp> <h59> <h59j>: one session list as lines and as JSON; a link on a known row
    tmp, home, other = sys.argv[2:5]
    record = load(f"{home}/apply/sessions.json")
    next(s for s in record["sessions"] if s["id"] == "local_a1")["link"] = "claude://example/a1"
    for h in (home, other):
        write(f"{h}/apply/sessions.json", record)
    # Each with the app's last activity, in three spellings of a time: lines carry it in their fifth field.
    listed = [("local_a1", "You · Acme forms (2 left)", True, False, "2026-11-22T08:00:30.321Z"),
              ("local_b2", "You · Beta prep", False, True, "2026-11-21T08:00:00Z"),
              ("local_n9", "You · New piece", False, False, "2026-11-22T09:30:00+02:00"),
              ("local_g7", "Job search coordinator", False, False, "2026-11-22T10:00:00")]
    word = lambda flag: "yes" if flag else "no"  # noqa: E731
    write(f"{tmp}/n59-list.tsv", "".join("\t".join((i, title, word(runs), word(gone), last)) + "\n"
                                        for i, title, runs, gone, last in listed))
    write(f"{tmp}/n59-list.json", [{"sessionId": i, "title": title, "cwd": other, "isRunning": runs, "isArchived": gone,
                                    "lastActivityAt": last} for i, title, runs, gone, last in listed])
    # Three fields only, the yes|no field with its name, and an empty line: a1 runs, so it is active at the sync.
    write(f"{tmp}/n59-part.tsv", "\t".join(("local_n9", "You · New piece, renamed", "running no")) + "\n\n"
          + "\t".join(("local_a1", "You · Acme forms (2 left)", "yes")) + "\n")
    write(f"{tmp}/n59-bad.tsv", "local_z1 with no tab\n")
    write(f"{tmp}/n59-bad5.tsv", "\t".join(("local_a1", "You · Acme forms", "no", "no", "yesterday")) + "\n")
elif mode == "twins":  # f59.py twins <home>: two rows with one name, as the app's list can give them
    write(f"{sys.argv[2]}/apply/sessions.json", {"synced": "", "order": [], "sessions": [
        {"id": i, "name": "twin", "title": "", "state": "ready", "waits": "", "jobs": [], "since": "2026-11-20"}
        for i in ("local_t1", "local_t2")]})
elif mode == "handoffs":  # f59.py handoffs <tmp> <home>: six rows, and hand-offs older and newer than their activity
    tmp, home = sys.argv[2:4]
    row = lambda i, name, state, active="": {"id": i, "name": name, "title": "", "state": state,  # noqa: E731
                                             "waits": "", "jobs": [], "since": "2026-11-20", "active": active}
    write(f"{home}/apply/sessions.json", {"synced": "", "order": [], "sessions": [
        row("local_s1", "apply-acme", "you", "2026-11-20T10:00"), row("local_s2", "prep-beta", "ready"),
        row("local_s3", "study-gamma", "ready", "2026-11-20T10:00"), row("local_s4", "done-piece", "done"),
        row("local_s5", "write-delta", "you", "2026-11-20T10:00"), row("local_s6", "", "ready")]})
    for name, when in (("apply-acme.md", "2026-11-19T09:00"), ("study-gamma.md", "2026-11-21T09:00"),
                       ("write-delta.answer.md", "2026-11-21T09:00")):
        write(f"{home}/handoffs/{name}", "done sent=0 held=0 asked=0 open=0\n")
        stamp = datetime.datetime.fromisoformat(when).timestamp()
        os.utime(f"{home}/handoffs/{name}", (stamp, stamp))
    # study-gamma worked again after its hand-off and stopped: only the list's last activity says so.
    write(f"{tmp}/n59-s3.tsv",
          "\t".join(("local_s3", "Ready · Gamma study", "no", "no", "2026-11-22T08:00:00Z")) + "\n")
elif mode == "folder":  # f59.py folder <home> <n>: a CLAUDE.md of n characters; past 5,000 also two strays in handoffs/
    home, n = sys.argv[2], int(sys.argv[3])
    write(f"{home}/CLAUDE.md", "x" * n)
    for name in ("apply-acme.md", "write-acme.answer.md", ".hidden"):
        write(f"{home}/handoffs/{name}", "note \"made up\"\n")
    if n > 5000:
        write(f"{home}/handoffs/report.csv", "a,b\n")
        write(f"{home}/handoffs/data/numbers.json", "{}")
elif mode == "export":  # f59.py export <tmp> <home>: sent jobs with steps, ten stale folders, one job in two folders
    tmp, home = sys.argv[2:4]
    jobs = [job("C1", "Acme Corp", "submitted", applied=day(-10)), job("C2", "Beta Ltd", "submitted", applied=day(-10)),
            job("C3", "Gamma Inc", "submitted", applied=day(-10)), job("P1", "Delta Co", "submitted", applied=day(-5))]
    jobs += [job(f"S{n:02d}", f"Employer {n:02d} Holding", "skipped") for n in range(1, 11)]
    write(f"{home}/apply/targets.json", {"jobs": jobs})
    write(f"{home}/apply/pipeline.json", {
        "C1": {"stage": "approved", "steps": [{"name": "Technical interview", "date": day(5), "time": "10:00"}]},
        "C2": {"stage": "rejected", "date": day(-1), "reason": "we will not move forward"},
        "C3": {"stage": "approved", "steps": [{"name": "Screening call", "date": day(7), "time": "14:00"}]}})
    for n in range(1, 11):
        stale_folder(home, n)
    for stage in ("pending", "approved"):
        write(f"{home}/job-applications/{stage}/Delta Co - Engineer/overview.md",
              f"# Delta Co - Engineer\n\n- **Job id:** P1\n- **Applied:** {day(-5)}\n")
    # A page that is behind: the record of what is on the page names one file, with another content.
    write(f"{home}/apply/dashboard-uploads.json", {"at": "2026-11-20T10:00:00", "files": {"index.json": "0" * 64}})
    # A connector nobody checked for ten days: its line is printed at every --check.
    seen = (datetime.datetime.now() - datetime.timedelta(days=10)).replace(microsecond=0).isoformat()
    write(f"{home}/apply/logins.json", {"logins": [{"id": "gmail", "name": "Gmail", "kind": "connector", "jobs": [],
                                                    "status": "connected", "checked": seen, "note": "answered"}]})
    # The calendar tool's answer, wrapped twice (a tool result whose text is JSON), and the same events as lines:
    # an event of the ended C2 (its tag with no space; in the lines the job id alone), a private event, and Gamma's
    # own invitation with no colour and no tag.
    events = [{"id": "e1", "summary": "Job search · Beta Ltd: reply due", "colorId": "3", "start": {"date": day(2)},
               "description": "[job-search:C2 due]"},
              {"id": "e2", "summary": "Lunch", "start": {"date": day(1)}},
              {"id": "e3", "summary": "Interview with Gamma Inc", "start": {"dateTime": day(7) + "T14:00:00"},
               "attendees": [{"email": "recruiter@example.com"}]}]
    write(f"{tmp}/n59-cal.json", [{"type": "text", "text": json.dumps({"result": {"events": events, "more": []}})}])
    write(f"{tmp}/n59-cal.tsv", "".join("\t".join(fields) + "\n" for fields in (
        ("e1", "Job search · Beta Ltd: reply due", day(2), "3", "C2"), ("e2", "Lunch", day(1)),
        ("e3", "Interview with Gamma Inc", day(7) + "T14:00:00", "", ""))))
    write(f"{tmp}/n59-cal-bad.tsv", "\t".join(("e1", "Lunch", day(1))) + "\n" + "\t".join(("e9", "No start")) + "\n")
elif mode == "stale":  # f59.py stale <home> <n>: one more job that ended, with its not-applied folder
    home, n = sys.argv[2], int(sys.argv[3])
    tracker = load(f"{home}/apply/targets.json")
    tracker["jobs"].append(job(f"S{n:02d}", f"Employer {n:02d} Holding", "skipped"))
    write(f"{home}/apply/targets.json", tracker)
    stale_folder(home, n)
elif mode == "checked":  # f59.py checked <home>: Gmail's last check was days ago, so a new one always changes its row
    logins = load(f"{sys.argv[2]}/apply/logins.json")
    next(r for r in logins["logins"] if r["id"] == "gmail")["checked"] = "2026-11-20T10:00:00"
    write(f"{sys.argv[2]}/apply/logins.json", logins)
elif mode == "dup":  # f59.py dup <home> off|on: the second folder of P1 goes, or is there again
    path = f"{sys.argv[2]}/job-applications/approved/Delta Co - Engineer"
    if sys.argv[3] == "off":
        os.remove(f"{path}/overview.md")
        os.rmdir(path)
    else:
        write(f"{path}/overview.md", f"# Delta Co - Engineer\n\n- **Job id:** P1\n- **Applied:** {day(-5)}\n")
elif mode == "seen":  # f59.py seen <home> yesterday|list|garbage|dir|none: the kept lines, as another day left them
    path, how = f"{sys.argv[2]}/apply/dashboard-checks.json", sys.argv[3]
    kept = load(path) if how == "yesterday" else None
    if os.path.isdir(path):
        os.rmdir(path)
    elif os.path.exists(path):
        os.remove(path)
    if how == "yesterday":  # the same lines, kept the day before
        write(path, dict(kept, at=day(-1) + "T10:00:00"))
    elif how == "list":
        write(path, ["a line"])
    elif how == "garbage":
        write(path, "not json {")
    elif how == "dir":  # a folder of that name: it cannot be read, and the new lines cannot replace it
        os.mkdir(path)
elif mode == "sum":  # f59.py sum <home>: one line a file, its path and sha256: what a command wrote
    home = sys.argv[2]
    for root, dirs, files in os.walk(home):
        dirs.sort()
        for name in sorted(files):
            with open(os.path.join(root, name), "rb") as fh:
                print(os.path.relpath(os.path.join(root, name), home).replace(os.sep, "/"),
                      hashlib.sha256(fh.read()).hexdigest())
else:
    sys.exit(f"no mode {mode}")
PYEOF
# run59 <name> <command ...>: the command's output and its exit code in n59-<name>.out.
run59() { name59=$1; shift; "$@" >"$T/n59-$name59.out" 2>&1; echo "exit=$?" >>"$T/n59-$name59.out"; }
s59() { "$PY" -I "$S/sessions.py" "$@" --env "$ENVF"; }
l59() { "$PY" -I "$S/logins.py" "$@" --env "$ENVF"; }
c59() { "$PY" -I "$S/check_setup.py" "$@" --env "$ENVF"; }
x59() { "$PY" -I "$S/export_dashboard.py" "$@" --env "$ENVF"; }
sum59() { "$PY" -I "$T/f59.py" sum "$H" >"$T/n59-$1.out"; }
# sessions add, set, drop.
use "$T/h59j"
"$PY" -I "$T/f59.py" title "$H" "$S" >"$T/n59-title.out" 2>&1
cp "$H/apply/sessions.json" "$T/n59-title.json"
use "$T/h59"
run59 add s59 add local_a1 name=apply-acme jobs=F1
run59 set s59 set apply-acme state=you waits="your yes to send 2 forms" steps=1
run59 known s59 add local_a1 name=apply-acme-2 state=ready
run59 known-bare s59 add local_a1 name=apply-acme-2
run59 add2 s59 add local_b2 name=prep-beta state=you
s59 add local_c3 name=study-gamma >/dev/null 2>&1
s59 add local_d4 name=old-piece >/dev/null 2>&1
s59 add local_e5 name=by-id-piece >/dev/null 2>&1
run59 taken s59 add local_x9 name=prep-beta
run59 badstate s59 add local_x9 name=new-piece state=done
run59 badjob s59 add local_x9 name=new-piece jobs=NOPE
run59 noname s59 add local_x9 title=Untitled
run59 usage s59 add
s59 order old-piece apply-acme-2 >/dev/null 2>&1
s59 set apply-acme-2 tab=yes >/dev/null 2>&1
run59 drop-held s59 drop apply-acme-2
s59 set apply-acme-2 tab=no >/dev/null 2>&1
run59 drop s59 drop old-piece
run59 drop-gone s59 drop old-piece
run59 drop-id s59 drop local_e5
cp "$H/apply/sessions.json" "$T/n59-sessions0.json"
# sessions sync: the same list as lines (h59) and as JSON (h59j), then a partial list from stdin and bad lines.
"$PY" -I "$T/f59.py" lists "$T" "$T/h59" "$T/h59j"
run59 sync-lines s59 sync "$T/n59-list.tsv"
cp "$H/apply/sessions.json" "$T/n59-lines-after.json"
use "$T/h59j"
run59 sync-json s59 sync "$T/n59-list.json"
cp "$H/apply/sessions.json" "$T/n59-json-after.json"
# Two rows with one name: the message names their ids.
"$PY" -I "$T/f59.py" twins "$H"
run59 twins s59 set twin state=done
use "$T/h59"
run59 partial s59 sync - --partial <"$T/n59-part.tsv"
cp "$H/apply/sessions.json" "$T/n59-partial-after.json"
run59 badline s59 sync "$T/n59-bad.tsv"
run59 badline5 s59 sync "$T/n59-bad5.tsv"
run59 sync-bare s59 sync
cp "$H/apply/sessions.json" "$T/n59-badline-after.json"
# sessions stale-handoffs; then a line whose last activity is after a hand-off.
use "$T/h59s"
"$PY" -I "$T/f59.py" handoffs "$T" "$H"
sum59 stale-sum0
run59 stale s59 stale-handoffs
sum59 stale-sum1
s59 sync - --partial <"$T/n59-s3.tsv" >/dev/null 2>&1
run59 stale2 s59 stale-handoffs
# logins seen.
use "$T/h59"
l59 set gmail connected "answered" kind=connector name=Gmail >/dev/null 2>&1
l59 set calendar needs-reconnect "no answer: timed out" kind=connector name="Google Calendar" \
    fix="reconnect it in the app" >/dev/null 2>&1
l59 set "Acme Jobs" needs-sign-in "a sign-in page" >/dev/null 2>&1
"$PY" -I "$T/f59.py" checked "$H"
cp "$H/apply/changes.jsonl" "$T/n59-changes0.jsonl"
run59 seen l59 seen gmail calendar
cp "$H/apply/changes.jsonl" "$T/n59-changes1.jsonl"
cp "$H/apply/logins.json" "$T/n59-logins1.json"
run59 seen-bad l59 seen gmail "Acme Jobs" nosuch
cp "$H/apply/changes.jsonl" "$T/n59-changes2.jsonl"
run59 seen-none l59 seen
# questions record.
mkdir -p "$T/n59-ans/answers"
run59 q-none questions record "$T/n59-ans"
questions add job "Relocate to Rome?" job=F2 options="yes:Yes,no:No" >/dev/null 2>&1
echo '{"answer": "yes"}' >"$T/n59-ans/answers/job-f2-relocate-to-rome.json"
run59 q-one questions record "$T/n59-ans"
questions add general "Which monitor holds the call?" >/dev/null 2>&1
run59 q-answer questions answer q-which-monitor-holds-the-call "Monitor 2"
# The usage report.
run59 report "$PY" -I "$S/usage.py" report --out "$T/n59-report.json" --env "$ENVF"
run59 report-json "$PY" -I "$S/usage.py" report --out "$T/n59-report2.json" --print-json --env "$ENVF"
# check_setup: a small CLAUDE.md and only hand-offs in handoffs/, then 6,000 characters and two strays.
"$PY" -I "$T/f59.py" folder "$H" 100
run59 setup c59
run59 setup-all c59 --all
"$PY" -I "$T/f59.py" folder "$H" 6000
run59 setup-big c59
# export --check: the new lines, the page line every time, --all; then the calendar as it comes.
use "$T/h59x"
"$PY" -I "$T/f59.py" export "$T" "$H"
sum59 sum0
run59 check1 x59 --check
sum59 sum1
run59 check2 x59 --check
run59 all x59 --check --all
sum59 sum2
"$PY" -I "$T/f59.py" stale "$H" 11
run59 check3 x59 --check
run59 export x59 "$T/n59-export"
# A line that went and came back is new: the second folder of P1 goes, then is there again.
"$PY" -I "$T/f59.py" dup "$H" off
run59 gone x59 --check
"$PY" -I "$T/f59.py" dup "$H" on
run59 back x59 --check
# The kept lines count on their own day only; a kept file of another shape; one that cannot be written.
"$PY" -I "$T/f59.py" seen "$H" yesterday
run59 day2 x59 --check
cp "$H/apply/dashboard-checks.json" "$T/n59-seen-day2.json"
"$PY" -I "$T/f59.py" seen "$H" list
run59 seen-list x59 --check
"$PY" -I "$T/f59.py" seen "$H" garbage
run59 seen-garbage x59 --check
"$PY" -I "$T/f59.py" seen "$H" dir
run59 seen-dir x59 --check
sum59 sum-dir
"$PY" -I "$T/f59.py" seen "$H" none
x59 --check >/dev/null 2>&1
run59 cal-json x59 --check --all --calendar "$T/n59-cal.json"
run59 cal-lines x59 --check --all --calendar "$T/n59-cal.tsv"
run59 cal-q1 x59 --check --calendar "$T/n59-cal.tsv"
run59 cal-q2 x59 --check
run59 cal-q3 x59 --check --calendar "$T/n59-cal.json"
run59 cal-bad x59 --check --calendar "$T/n59-cal-bad.tsv"
run59 all-export x59 "$T/n59-export" --all
for word59 in add drop stale-handoffs sync; do
    "$PY" -I "$S/sessions.py" --help "$word59" >"$T/n59-help-$word59.out" 2>&1
done
"$PY" -I "$S/logins.py" --help seen >"$T/n59-help-seen.out" 2>&1
cat >"$T/t59.py" <<'PYEOF'
import datetime
import json
import os
import re
import sys

part, tmp, plugin = sys.argv[1:4]
out = lambda name: open(f"{tmp}/n59-{name}.out", encoding="utf-8", errors="replace").read()  # noqa: E731
lines = lambda name: out(name).splitlines()  # noqa: E731
load = lambda name: json.load(open(f"{tmp}/n59-{name}", encoding="utf-8"))  # noqa: E731
rows = lambda name: [json.loads(x) for x in open(f"{tmp}/n59-{name}", encoding="utf-8") if x.strip()]  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
sessions = lambda name: {s["id"]: s for s in load(name)["sessions"]}  # noqa: E731
sums = lambda name: dict(x.rsplit(" ", 1) for x in lines(name))  # noqa: E731
PAGES = 'pages behind: refresh both (RULES/run.md, "Dashboard")'
TODAY = datetime.date.today().isoformat()
ADD = 'usage: sessions.py add <id> name=<short name> [title="<title>"] [state=ready|you] [jobs=<ids>]'
LINE = "id<TAB>title<TAB>running yes|no[<TAB>archived yes|no[<TAB>last activity]]"
flat = lambda text: " ".join(text.split())  # noqa: E731


def local(stamp):
    """The app's time as this computer's, to the minute: what a row's active holds."""
    when = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return (when.astimezone().replace(tzinfo=None) if when.tzinfo else when).isoformat(timespec="minutes")


def checks(name):
    """(the check lines without their count line, the count line) of an export's output."""
    found = [x for x in lines(name) if x.startswith("check: ")]
    return found[:-1], found[-1]


if part == "add":
    assert lines("add") == ["added: apply-acme", "exit=0"], out("add")
    assert lines("set") == ["apply-acme -> state=you, waits=your yes to send 2 forms, jobs=['F1'], steps=1", "exit=0"]
    # A state given for a known id is not taken, and the answer says which command takes it.
    assert lines("known") == ["known: apply-acme-2 (state and jobs: sessions.py set)", "exit=0"], out("known")
    assert lines("known-bare") == ["known: apply-acme-2", "exit=0"], out("known-bare")
    assert lines("add2") == ["added: prep-beta", "exit=0"], out("add2")
    assert "the name prep-beta is the row local_b2" in out("taken") and "exit=1" in out("taken"), out("taken")
    assert "state is ready or you" in out("badstate") and "exit=1" in out("badstate"), out("badstate")
    assert "not in the tracker: NOPE" in out("badjob") and "exit=1" in out("badjob"), out("badjob")
    for wrong in ("noname", "usage"):
        assert lines(wrong)[0] == ADD and lines(wrong)[-1] == "exit=1", out(wrong)
    got = sessions("sessions0.json")
    assert set(got) == {"local_a1", "local_b2", "local_c3"}, sorted(got)  # no refused call left a row
    # The known id kept its state and jobs: add changed only the name.
    a1 = got["local_a1"]
    assert (a1["name"], a1["state"], a1["jobs"], a1["steps"]) == ("apply-acme-2", "you", ["F1"], 1), a1
    assert a1["since"] == TODAY, a1["since"]
    assert got["local_b2"]["state"] == "you" and got["local_c3"]["state"] == "ready" and got["local_c3"]["jobs"] == []
    # A title's prefix gives the state when none is named.
    titled = sessions("title.json")["local_t1"]
    assert lines("title") == ["added: titled"] and titled["state"] == "you", (out("title"), titled)
    assert titled["title"] == "You · Titled piece", ascii(titled["title"])
elif part == "drop":
    assert "apply-acme-2 holds a filled form (tab=yes)" in out("drop-held") and "exit=1" in out("drop-held")
    assert lines("drop") == ["dropped: old-piece", "exit=0"], out("drop")
    # A session the record does not hold: the message names add, never the list's sync.
    assert lines("drop-gone") == ["no session 'old-piece' in the record: `sessions.py show` lists them; a new one "
                                  "comes in with `sessions.py add <id> name=<short name>`", "exit=1"], out("drop-gone")
    assert lines("drop-id") == ["dropped: by-id-piece", "exit=0"], out("drop-id")  # by its id
    record = load("sessions0.json")
    assert record["order"] == ["local_a1"], record["order"]
    assert not {"local_d4", "local_e5"} & set(sessions("sessions0.json"))
    # A name two rows share: the ids to use are named, and nothing is written.
    assert lines("twins") == ["more than one session 'twin' in the record: name it by its id: local_t1, local_t2",
                              "exit=1"], out("twins")
elif part == "sync":
    want = ["3 sessions: 1 added, 1 archived and dropped, 1 not in the list", "added: local_n9 (you)",
            "dropped: prep-beta (you)", "not in the list (it stays; list 200, archived included): study-gamma (ready)",
            "exit=0"]
    assert lines("sync-lines") == want, out("sync-lines")
    assert lines("sync-json") == want, out("sync-json")
    # The last activity included: a line's fifth field is kept as the JSON list's lastActivityAt is.
    keys = ("id", "name", "title", "state", "running", "waits", "jobs", "since", "steps", "tab", "active")
    same = lambda name: [{k: s.get(k) for k in keys} for s in load(name)["sessions"]]  # noqa: E731
    assert same("lines-after.json") == same("json-after.json"), (same("lines-after.json"), same("json-after.json"))
    got = sessions("lines-after.json")
    assert set(got) == {"local_a1", "local_c3", "local_n9"}, sorted(got)  # the coordinator's own title is no row
    a1 = got["local_a1"]
    assert a1["title"] == "You · Acme forms (2 left)" and a1["running"] is True and a1["state"] == "you", a1
    # A line carries no link: the link stays. Its last activity is the app's time on this computer's clock, for a
    # running session too, whatever the spelling of its zone.
    assert a1["link"] == "claude://example/a1" and a1["active"] == local("2026-11-22T08:00:30.321Z"), a1
    n9 = got["local_n9"]
    assert n9["state"] == "you" and n9["name"] == "" and n9["active"] == local("2026-11-22T09:30:00+02:00"), n9
    assert "active" not in got["local_c3"]  # the session the list left out
    assert load("lines-after.json")["synced"].startswith(TODAY)
elif part == "partial":
    assert lines("partial") == ["3 sessions: 0 added, 0 archived and dropped", "exit=0"], out("partial")
    got = sessions("partial-after.json")
    assert set(got) == {"local_a1", "local_c3", "local_n9"}, sorted(got)
    n9 = got["local_n9"]
    assert n9["title"] == "You · New piece, renamed" and n9["running"] is False, n9
    assert n9["active"] == local("2026-11-22T09:30:00+02:00")  # a line with no last activity leaves it as it was
    # A line with no last activity that says running: active at this sync.
    assert got["local_a1"]["active"].startswith(TODAY) and got["local_a1"]["running"] is True, got["local_a1"]
    # The session the list left out is as it was, and no line named it.
    assert got["local_c3"] == sessions("lines-after.json")["local_c3"] and "study-gamma" not in out("partial")
    for bad in ("badline", "badline5"):  # too few fields; a last activity that is no time
        assert lines(bad) == [f"sync: line 1 is not {LINE}", "exit=1"], out(bad)
    assert lines("sync-bare")[0] == "usage: sessions.py sync <list.json|lines file|-> [--partial]", out("sync-bare")
    assert lines("sync-bare")[-1] == "exit=1"
    assert load("badline-after.json") == load("partial-after.json")  # a bad line: nothing written
elif part == "stale":
    older = "local_s1 | apply-acme | active 2026-11-20T10:00 | handoff older"
    none = ["local_s2 | prep-beta | active 2026-11-20 | handoff none",
            "local_s5 | write-delta | active 2026-11-20T10:00 | handoff none"]
    # A row with no name has no hand-off file to look for: named with the command that names it, never counted.
    bare = "local_s6 | (no name) | active 2026-11-20 | no name -> sessions.py add local_s6 name=<short name>"
    assert lines("stale") == [older, none[0], none[1], bare, "3 stale hand-offs", "exit=0"], out("stale")
    assert sums("stale-sum0") == sums("stale-sum1") and len(sums("stale-sum0")) > 5  # it writes nothing
    # A line said study-gamma was last active after its hand-off, and not running: now its hand-off is older.
    again = f"local_s3 | study-gamma | active {local('2026-11-22T08:00:00Z')} | handoff older"
    assert lines("stale2") == [older, none[0], again, none[1], bare, "4 stale hand-offs", "exit=0"], out("stale2")
elif part == "check":
    first, count = checks("check1")
    assert lines("check1")[-1] == "exit=0" and len(first) >= 3, out("check1")
    assert all(x.startswith("check: ") for x in lines("check1")[:-1]), out("check1")
    page = first[0]
    assert page.startswith("check: the page is behind the records: index.json applications.json "), page
    assert count == f"check: {len(first)} mismatches ({len(first)} new, 0 unchanged)", count
    # The second call, the same day: the page line and the connector line again, no other line, and the counts.
    gmail = [x for x in first if x.startswith("check: connectors not checked in this run: Gmail (last ")]
    assert len(gmail) == 1 and len(first) >= 5, first
    assert lines("check2") == [page, gmail[0], f"check: {len(first)} mismatches (0 new, {len(first)} unchanged)",
                               "exit=0"], out("check2")
    # The one file --check writes is the lines it keeps: no record, no page file.
    before, after = sums("sum0"), sums("sum1")
    assert set(after) - set(before) == {"apply/dashboard-checks.json"}, sorted(set(after) - set(before))
    assert all(after[k] == v for k, v in before.items()) and len(before) > 10, "a record changed"
elif part == "all":
    first, _ = checks("check1")
    every, count = checks("all")
    rest = lambda found: [x for x in found if not x.startswith("check: stale folders: ")]  # noqa: E731
    assert rest(every) == rest(first) and len(every) == len(first), (every, first)  # but the uncapped folder line
    assert count == f"check: {len(first)} mismatches", count
    assert sums("sum2") == sums("sum1")  # --all writes nothing, the kept lines too
    # One more stale folder changes its line: that one is new, the rest unchanged.
    third, count3 = checks("check3")
    gmail = [x for x in first if x.startswith("check: connectors not checked")]
    assert len(third) == 3 and third[0] == first[0] and third[2:] == gmail, out("check3")
    assert third[1].startswith("check: stale folders: 11 (") and third[1].endswith(", and 3 more"), third[1]
    assert count3 == f"check: {len(first)} mismatches (1 new, {len(first) - 1} unchanged)", count3
    # The export prints every line, with the plain count line, and takes no --all.
    exported, count4 = checks("export")
    assert count4 == f"check: {len(first) - 1} mismatches", count4
    assert rest(exported) == rest(first)[1:], exported  # every line but the page's, which only --check has
    assert any(x.startswith("upload: ") for x in lines("export"))
    assert lines("all-export")[0].startswith("usage: export_dashboard.py") and lines("all-export")[-1] == "exit=1"
elif part == "folders":
    head = "check: stale folders: {} (not counted; the job is sent or ended): "
    item = "S{:02d} in not-applied (skipped)"
    stale = lambda name: [x for x in checks(name)[0] if x.startswith("check: stale folder")]  # noqa: E731
    # --check: the count and 8 jobs, each with its folder, then how many more.
    assert stale("check1") == [head.format(10) + ", ".join(item.format(n) for n in range(1, 9)) + ", and 2 more"], \
        stale("check1")
    # --check --all and the export: every job.
    assert stale("all") == [head.format(10) + ", ".join(item.format(n) for n in range(1, 11))], stale("all")
    assert stale("export") == [head.format(11) + ", ".join(item.format(n) for n in range(1, 12))], stale("export")
    twice = [x for x in checks("check1")[0] if x.startswith("check: duplicate folder")]
    assert twice == ["check: duplicate folders: 1 (the second is not counted): P1 in pending and approved"], twice
elif part == "days":
    kept, _ = checks("check3")  # what a call prints when nothing is new: the page line and the connector line
    page, gmail = kept[0], kept[2]
    total = len(checks("check1")[0])
    twice = "check: duplicate folders: 1 (the second is not counted): P1 in pending and approved"
    # A line that went: one mismatch fewer, nothing new. The same line back: it is new again.
    assert lines("gone") == [page, gmail, f"check: {total - 1} mismatches (0 new, {total - 1} unchanged)", "exit=0"], \
        out("gone")
    assert lines("back") == [page, twice, gmail, f"check: {total} mismatches (1 new, {total - 1} unchanged)",
                             "exit=0"], out("back")
    # The same lines kept yesterday: every line is new, and the file is today's again.
    full, count = checks("day2")
    assert len(full) == total and twice in full and count == f"check: {total} mismatches ({total} new, 0 unchanged)", \
        out("day2")
    assert load("seen-day2.json")["at"].startswith(TODAY) and len(load("seen-day2.json")["lines"]) == total
    # A kept file that is a list, or no JSON at all: every line new, no traceback.
    for name in ("seen-list", "seen-garbage"):
        assert checks(name) == (full, count) and lines(name)[-1] == "exit=0" and "Traceback" not in out(name), out(name)
    # The kept lines cannot be written (a folder of that name): said in one line before the count, exit 0.
    body, count_dir = checks("seen-dir")
    assert body[:-1] == full and count_dir == count and lines("seen-dir")[-1] == "exit=0", out("seen-dir")
    assert re.fullmatch(r"check: the seen lines were not kept: \w+Error", body[-1]), body[-1]
    assert "Traceback" not in out("seen-dir") and not any(k.endswith(".tmp") for k in sums("sum-dir"))
elif part == "calendar":
    cal = lambda name: [x for x in lines(name) if x.startswith("check: calendar: ")]  # noqa: E731
    wrapped, typed = cal("cal-json"), cal("cal-lines")
    assert wrapped == typed and len(wrapped) == 2, (wrapped, typed)
    assert '"Job search · Beta Ltd: reply due" is for C2 Beta Ltd, which ended (rejected ' in wrapped[0], wrapped[0]
    assert wrapped[1].startswith('check: calendar: no event for C1 Acme Corp step 1 "Technical interview" on '), wrapped
    # Gamma's own invitation, no colour and no tag, on its step's date: no "no event" line for C3.
    assert not any("C3" in x or "Gamma" in x for x in wrapped + typed), wrapped + typed
    assert "Lunch" not in out("cal-json") + out("cal-lines")
    assert lines("cal-json")[-1] == lines("cal-lines")[-1] == "exit=0"
    # The same rule on its own: the invitation on the step's date is its event; none, or one on another day, is
    # "no event"; one at another time is named with both times.
    sys.path.insert(0, f"{plugin}/scripts")
    import export_dashboard as x
    env, since = {"CALENDAR_COLOR": "3"}, "2026-11-20"
    jobs = [{"id": "J1", "company": "Gamma Inc", "status": "submitted"}]
    pipe = {"J1": {"stage": "approved", "steps": [{"date": "2026-12-01", "time": "14:00", "name": "Screening call"}]}}
    invite = {"id": "a", "summary": "Interview with Gamma Inc", "start": {"dateTime": "2026-12-01T14:00:00"}}
    assert x.calendar_checks(env, [invite], jobs, pipe, since) == []
    assert len(x.calendar_checks(env, [], jobs, pipe, since)) == 1
    moved = dict(invite, start={"dateTime": "2026-12-02T14:00:00"})
    assert "no event for J1 Gamma Inc step 1" in x.calendar_checks(env, [moved], jobs, pipe, since)[0]
    late = dict(invite, start={"dateTime": "2026-12-01T16:00:00"})
    assert "is at 14:00 in PIPELINE, its event at 16:00" in x.calendar_checks(env, [late], jobs, pipe, since)[0]
    # An answer with an empty list has no events; one with no list is no calendar answer.
    assert x.events_in({"events": [], "more": "x"}) == [] and x.events_in({"note": "none"}) is None
    # The untagged rule takes the company's name as whole words, and no name of 3 characters or fewer.
    call = {"J2": {"stage": "approved", "steps": [{"date": "2026-12-01", "name": "Call"}]}}
    beta = [{"id": "J2", "company": "Beta", "status": "submitted"}]
    lunch = {"id": "b", "summary": "Alphabeta lunch", "start": {"date": "2026-12-01"}}
    assert "no event for J2 Beta step 1" in x.calendar_checks(env, [lunch], beta, call, since)[0]
    assert x.calendar_checks(env, [dict(lunch, summary="Lunch with Beta")], beta, call, since) == []
    eta = [{"id": "J2", "company": "Eta", "status": "submitted"}]
    dinner = dict(lunch, summary="Eta dinner")
    assert "no event for J2 Eta step 1" in x.calendar_checks(env, [dinner], eta, call, since)[0]
    # In the category (its colour set), the short name still names its job, as before.
    assert x.calendar_checks(env, [dict(dinner, colorId="3")], eta, call, since) == []
    # A tag written with no space after the colon names its job: here one that ended.
    over = {"C2": {"stage": "rejected", "date": "2026-11-18"}}
    tagged = {"id": "c", "summary": "Reply due", "start": {"date": "2026-12-01"}, "description": "[job-search:C2]"}
    named = x.calendar_checks(env, [tagged], [{"id": "C2", "company": "Beta Ltd", "status": "submitted"}], over, since)
    assert len(named) == 1 and '"Reply due" is for C2 Beta Ltd, which ended (rejected 2026-11-18)' in named[0], named
elif part == "calkept":
    cal = lambda name: [x for x in lines(name) if x.startswith("check: calendar: ")]  # noqa: E731
    number = lambda name: [int(n) for n in re.findall(r"\d+", checks(name)[1])]  # noqa: E731
    total, new, _ = number("cal-q1")
    assert len(cal("cal-q1")) == 2 and new == 2, out("cal-q1")
    # A call without --calendar has two lines fewer and forgets neither: the next call with one prints none again.
    assert number("cal-q2") == [total - 2, 0, total - 2] and not cal("cal-q2"), out("cal-q2")
    assert number("cal-q3") == [total, 0, total] and not cal("cal-q3"), out("cal-q3")
    bad = out("cal-bad")
    assert "is not readable (line 2 is not id<TAB>summary<TAB>start<TAB>colorId<TAB>tag" in bad and "exit=1" in bad, bad
elif part == "setup":
    def split(name):
        body = lines(name)
        found = re.fullmatch(r"setup check: (\d+) ok, (\d+) warn, (\d+) fail", body[-2])
        assert found, body[-2:]
        return body[:-2], [int(n) for n in found.groups()], body[-1]
    quiet, (ok, warn, fail), code = split("setup")
    assert quiet and all(x.startswith(("WARN  ", "FAIL  ")) for x in quiet), out("setup")  # no OK line, no header
    assert sum(x.startswith("WARN") for x in quiet) == warn and sum(x.startswith("FAIL") for x in quiet) == fail
    assert fail > 0 and code == "exit=1" and ok > 5, (ok, warn, fail, code)
    full, numbers, code_all = split("setup-all")
    assert full[0].startswith("Env file: ") and full[1].startswith("Main folder: "), full[:2]
    assert numbers == [ok, warn, fail] and code_all == code
    assert sum(x.startswith("OK  ") for x in full) == ok and [x for x in full if x[:4] in ("WARN", "FAIL")] == quiet
    assert "OK    Main folder CLAUDE.md - 100 characters" in full and "OK    handoffs/ holds only hand-offs" in full
    big, numbers_big, _ = split("setup-big")
    assert numbers_big == [ok - 2, warn + 2, fail], (numbers_big, ok, warn, fail)
    assert any(x.startswith("WARN  Main folder CLAUDE.md - 6,000 characters, over 5,000: ") for x in big), big
    assert any(x.startswith("WARN  handoffs/ holds only hand-offs - 2 other: data/, report.csv: ") for x in big), big
elif part == "seen":
    assert lines("seen") == ["connected: gmail, calendar", PAGES, "exit=0"], out("seen")
    before, after = rows("changes0.jsonl"), rows("changes1.jsonl")
    assert after[:len(before)] == before and len(after) == len(before) + 1, len(after) - len(before)  # one write
    last = after[-1]
    assert (last["script"], last["file"]) == ("logins.py", "apply/logins.json"), last
    assert last["ids"] == ["calendar", "gmail"], last
    got = {r["id"]: r for r in load("logins1.json")["logins"]}
    assert got["gmail"]["status"] == got["calendar"]["status"] == "connected" and got["gmail"]["note"] == "answered"
    assert "history" not in got["gmail"] and got["gmail"]["checked"] == got["calendar"]["checked"], got["gmail"]
    # The one that had not answered: its earlier state is kept, and how to reconnect it.
    cal = got["calendar"]
    assert cal["note"] == "answered" and cal["fix"] == "reconnect it in the app" and cal["origin"] == "claude", cal
    assert [(h["status"], h["note"]) for h in cal["history"]] == [("needs-reconnect", "no answer: timed out")], cal
    assert got["Acme Jobs"]["status"] == "needs-sign-in"
    bad = lines("seen-bad")
    assert bad[0].startswith("no connector row: Acme Jobs, nosuch (connectors: calendar, gmail). Nothing written."), bad
    assert bad[-1] == "exit=1" and rows("changes2.jsonl") == after
    assert lines("seen-none")[0] == "usage: logins.py seen <id> [<id> ...]" and lines("seen-none")[-1] == "exit=1"
elif part == "record":
    assert lines("q-none") == ["no answers", "exit=0"], out("q-none")
    one = lines("q-one")
    assert one[0].startswith("job-f2-relocate-to-rome: recorded - Yes: the application goes on"), one
    assert one[1] == "go on with: F2" and one[2].endswith("then run build): job-f2-relocate-to-rome"), one
    assert one[3].startswith("next, in this turn: questions.py build") and one[4:] == [PAGES, "exit=0"], one
    assert "none" not in out("q-one")  # no list that holds nothing
    # answer prints each list, as before.
    spoken = out("q-answer")
    for head in ("go on with: none", "discuss with the person: none", "ask the person (", "no profile (",
                 "read first ("):
        assert head in spoken, (head, spoken)
    assert "act on (do what the answer says, then questions.py note): q-which-monitor-holds-the-call | " in spoken
elif part == "report":
    short, full = lines("report"), out("report-json")
    assert short[0].startswith("To: ") and short[1].startswith("Subject: cenk-jobs usage report "), short[:2]
    assert short[2] == f"Report file: {tmp}/n59-report.json" and short[3] == "", short[2:4]
    assert short[4].startswith("cenk-jobs usage report ") and any(x.startswith("Applications sent: ") for x in short)
    # The email's last line names the file, by name only; then, after an empty line, what whoever drafts it does.
    assert short[-4:] == ["The full report (JSON) is the file n59-report.json, attached to this email. It holds no "
                          "name, contact, CV, pay or address.", "",
                          "attach: n59-report.json (the Report file above); a mail tool that takes no file: usage.py "
                          "report --print-json, and draft that text", "exit=0"], short[-4:]
    assert '"plugin"' not in out("report") and len(short) < 17, len(short)
    assert load("report.json")["plugin"] == "cenk-jobs" and load("report2.json")["plugin"] == "cenk-jobs"
    assert "The full report (JSON) follows. It holds no name" in full and '"plugin": "cenk-jobs"' in full
    assert "attach" not in full and full.rstrip().endswith("exit=0")  # the JSON is in the text: nothing to attach
elif part == "text":
    helped = lambda word: open(f"{tmp}/n59-help-{word}.out", encoding="utf-8", errors="replace").read()  # noqa: E731
    assert helped("add").startswith("python -I sessions.py add <id> name=<short name> [title=")
    assert helped("drop").startswith("python -I sessions.py drop <id|name>") and "tab=yes" in helped("drop")
    assert helped("stale-handoffs").startswith("python -I sessions.py stale-handoffs")
    assert helped("sync").startswith("python -I sessions.py sync <list.json|lines file|-> [--partial]")
    assert "last activity" in helped("sync") and "(no name)" in helped("stale-handoffs")
    assert helped("seen").startswith("python -I logins.py seen <id> [<id> ...]")
    coordinate = flat(read("skills/coordinate/SKILL.md"))
    for words in ("`list_sessions` with `linked: true`", "`sessions.py sync - --partial`",
                  "`sessions.py stale-handoffs`", "`sessions.py add <id> name=<short name> jobs=<ids>`",
                  "`sessions.py drop <name>`",
                  "`id<TAB>title<TAB>running yes|no<TAB>archived yes|no<TAB>last activity`",
                  "`local_ab12<TAB>You · Acme open questions<TAB>no<TAB>no<TAB>2026-11-29T17:02:00Z`",
                  "An id whose message cannot be delivered (a session archived outside a run) is dropped: "
                  "`sessions.py drop <id>`",
                  "drafts the email (they send it) with the report file attached (the `Report file:` line; a mail "
                  "tool that takes no file: `usage.py report --print-json`, whose text holds the JSON), then "
                  "`usage.py mark-drafted`"):
        assert words in coordinate, words
    assert "`sessions.py sync <file>`" not in coordinate and "limit 200" not in coordinate
    run = flat(read("RULES/run.md"))
    assert "`logins.py seen <id> <id> ...`" in run and 'no answer is `needs-reconnect`: there is no "down"' in run
    assert "- Refresh: `logins.py sync`, `build_app_folders.py`, export" in run and "sessions.py sync <list" not in run
    for words in ("prints alone the ones new since the last `--check` of the same day",
                  "the first one of a day prints every line; the connector line and each page line every time",
                  "`--check --all` prints every one"):
        assert words in run, words
    tools = flat(read("RULES/tools.md"))
    for words in ("seen (the connectors that answered, in one write)", "add (after a start), drop (after an archive)",
                  "`--partial`", "stale-handoffs (the sessions to ask for a hand-off;", "`--print-json`",
                  "a line's fifth field the last activity", "an `attach:` line",
                  "the ones new since the last `--check` of the same day, the first one of a day every line, the "
                  "connector line and each page line every time", "`--check --all`: every one",
                  "`--calendar <file>`", "(`--all`: every line; `--needs`",
                  "record (only the lists that hold something; none: `no answers`)"):
        assert words in tools, words
    steps = flat(read("RULES/hiring-steps.md"))
    assert "A line printed earlier the same day is not printed again; `--all` prints every line." in steps
    assert "`check_setup.py --all`" in read("skills/setup/SKILL.md")
    script = flat(read("scripts/export_dashboard.py"))
    assert "the one file --check writes" in script and "The first --check of a day prints every line" in script
elif part == "hints":
    # The session check line names the run's one sync as it is run now, never a saved list.
    sys.path.insert(0, f"{plugin}/scripts")
    import export_dashboard as x
    done = [{"id": "local_a1", "name": "apply-acme", "state": "done", "title": ""}]
    now = datetime.datetime(2026, 11, 29, 12, 0)
    said = lambda synced: x.session_checks({"synced": synced}, done, [], {}, "2026-11-29", now,  # noqa: E731
                                           lambda name: set())
    assert said("") == ["the sessions record was never synced -> sessions.py sync - --partial (one line a session: "
                        "/cenk-jobs:coordinate, the handoff check)"], said("")
    old = said("2026-11-26T12:00:00")
    assert old[0].startswith("the sessions record was synced 3 days ago -> sessions.py sync - --partial ("), old
    assert said("2026-11-29T09:00:00") == []
    # No message of sessions.py sends anyone to a saved list any more: its usage line names all three forms.
    assert "sync <list.json>" not in read("scripts/sessions.py")
else:
    sys.exit(f"no part {part}")
PYEOF
t59() { "$PY" -I "$T/t59.py" "$1" "$T" "$S/.."; }
check "sessions add 0.59.0: a row by id, then set on it; a known id prints known, and where state and jobs change" \
    t59 add
check "sessions drop 0.59.0: by name and by id; refused while tab=yes; a name two rows share names their ids" \
    t59 drop
check "sessions sync 0.59.0: lines give what the same list as JSON gives, the last activity too; the link stays" \
    t59 sync
check "sessions sync --partial 0.59.0: from stdin; a session the list leaves out is not named; a bad line is" \
    t59 partial
check "sessions stale-handoffs 0.59.0: missing, or older than the last activity a line gave; a row with no name" \
    t59 stale
check "export --check 0.59.0: every line once, then the page and connector lines and the counts; one file written" \
    t59 check
check "export --check --all 0.59.0: every line and nothing written; a changed line is new; the export as before" \
    t59 all
check "export 0.59.0: stale and duplicate folders, one line a kind: 8 jobs under --check, every job with --all" \
    t59 folders
check "export --check 0.59.0: kept lines count on their day only; a line that came back is new; a failed write said" \
    t59 days
check "export --calendar 0.59.0: a wrapped answer and lines agree; an untagged invitation by the company's whole name" \
    t59 calendar
check "export --check 0.59.0: calendar lines stay kept over a call with no --calendar; a bad calendar line is named" \
    t59 calkept
check "check_setup 0.59.0: no OK line, the count; --all every line; a CLAUDE.md of 6,000 and a stray hand-off warn" \
    t59 setup
check "logins seen 0.59.0: two connectors in one write; an id that is no connector row: nothing written" t59 seen
check "questions record 0.59.0: nothing to record is one line; only the lists that hold something; answer as before" \
    t59 record
check "usage report 0.59.0: To, Subject, the file, the summary and the attach line; --print-json: the JSON as text" \
    t59 report
check "0.59.0 hints: the session check line names sync - --partial; no message of sessions.py a saved list" t59 hints
check "0.59.0 text: the skills, the rules and each script's help name the new commands and options" t59 text
# --- 0.60.0 (the plan's commit 4, part two): the run's script steps in four commands ---
# h60: a run from its start to its end, beside a transcript of today; h60o: a run left open 8 hours ago, variants
# on, a coordinator of six days, the lock lost before the end; h60c: a folder with no job and no transcript; h60e:
# another coordinator's lock, an open run, a usage log nobody can read; p60: a copy of the plugin, where the shared
# list is a made-up one and a script can be replaced by a stub.
mkhome "$T/h60" flat
mkhome "$T/h60o" flat
mkhome "$T/h60c" flat
mkhome "$T/h60e" flat
cp -R "$(dirname "$S")" "$T/p60"
cat >"$T/f60.py" <<'PYEOF'
import datetime
import hashlib
import json
import os
import re
import sys

mode, home = sys.argv[1:3]
now = datetime.datetime.now().replace(microsecond=0)
ago = lambda **k: (now - datetime.timedelta(**k)).isoformat()  # noqa: E731


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def rows(path, found):
    write(path, "".join(json.dumps(r) + "\n" for r in found))


def check(status, fact, link, **more):
    return dict({"status": status, "fact": fact, "source_url": link, "checked": "2026-11-12"}, **more)


def run_row(when, result, note=""):
    return {"time": when, "step": "run", "result": result, "note": note}


def listed(found):
    return {"employers": [{"name": name, "aliases": [], "checks": checks} for name, checks in found.items()]}


if mode == "main":  # f60.py main <home> <tmp>: the choices, the plan's share, a sign-in to ask for, a run to count
    tmp = sys.argv[3]
    with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
        f.write("APPLY_FITS=high\n")
    write(f"{home}/apply/plan-usage.json", {"at": now.isoformat(), "five_hour": {"used_percentage": 23},
                                            "seven_day": {"used_percentage": 41}})
    with open(f"{home}/apply/targets.json", encoding="utf-8") as f:
        tracker = json.load(f)
    # A posting's title with a pay figure: no line that is passed on may show it.
    tracker["jobs"].append({"id": "P1", "company": "Acme Corp", "title": "Engineer (EUR 70-90k)",
                            "status": "to-apply", "url": "https://example.com/p1", "platform": "Greenhouse",
                            "note": "ready", "history": [{"date": "2026-10-01", "status": "to-apply", "note": "x"}]})
    write(f"{home}/apply/targets.json", tracker)
    # A connector nobody checked for ten days: the export's check names it at every call. The planned job's site
    # needs a sign-in (0.68.0: a site with no login row asks for none, check_setup.py as views.queue).
    write(f"{home}/apply/logins.json", {"logins": [{"id": "gmail", "name": "Gmail", "kind": "connector", "jobs": [],
                                                    "status": "connected", "checked": ago(days=10), "note": "ok"},
                                                   {"id": "Greenhouse", "name": "Greenhouse", "kind": "site",
                                                    "jobs": [], "status": "needs-sign-in", "checked": ago(days=1),
                                                    "note": "not signed in"}]})
    # A run that ended nine days ago: variants.py count counts it at the next end.
    rows(f"{home}/apply/usage-log.jsonl", [run_row(ago(days=9), "started", "scheduled"),
                                           run_row(ago(days=9, minutes=-40), "ok")])
    # The person's records: Acme Corp with no opinion of theirs, Delta Inc with a decision.
    indirect = check("flagged", "Delta sells to an army", "https://example.com/s3", level="indirect")
    write(f"{home}/apply/employer-checks.json", {"employers": {
        "Acme Corp": {"checks": {"defence": check("clear", "no arms", "https://example.com/s1")}, "verdict": "allow"},
        "Delta Inc": {"checks": {"defence": indirect}, "verdict": "allow",
                      "decisions": [{"date": "2026-11-10", "verdict": "allow", "category": "defence"}]}}})
    # The list they took in last, and the new one: Acme changes in one category, Delta in two, and one of Delta's
    # facts holds double quotes.
    write(f"{tmp}/n60-old.json", listed({
        "Acme Corp": {"defence": check("clear", "no arms", "https://example.com/s1")},
        "Delta Inc": {"defence": indirect, "climate": check("clear", "no finding", "https://example.com/s17")}}))
    write(f"{tmp}/n60-new.json", listed({
        "Acme Corp": {"defence": check("flagged", "Acme makes drones", "https://example.com/s2", level="direct")},
        "Delta Inc": {"defence": check("flagged", 'Delta sells "dual-use" parts', "https://example.com/s4",
                                       level="direct"),
                      "climate": check("flagged", "Delta was fined for dumping", "https://example.com/s16",
                                       level="direct")}}))
elif mode == "open":  # f60.py open <home>: a run started 8 hours ago with no end row; variants on; no usage reports
    with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
        f.write("USAGE_SHARING=no\n")
    rows(f"{home}/apply/usage-log.jsonl", [run_row(ago(hours=8), "started", "scheduled")])
    write(f"{home}/apply/variants.json", {"on": True, "rotation": ["a", "b"], "variants": {
        "a": {"fit": {"model": "sonnet", "effort": "low"}}, "b": {"fit": {"model": "haiku", "effort": "low"}}}})
elif mode == "log":  # f60.py log <home> <hours>: the usage log is one run started that long ago, with no end row
    rows(f"{home}/apply/usage-log.jsonl", [run_row(ago(hours=int(sys.argv[3])), "started", "scheduled")])
elif mode == "broken":  # f60.py broken <home>: a usage log whose last line was cut while it was written
    write(f"{home}/apply/usage-log.jsonl", json.dumps(run_row(ago(hours=9), "started", "scheduled")) + "\n"
          + json.dumps(run_row(ago(hours=8), "ok"))[:17] + "\n")
elif mode == "clean":  # f60.py clean <home>: no job; a run due at every minute of every day
    with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
        f.write("SEARCH_DAYS=daily\nSEARCH_TIME=00:00\n")
    write(f"{home}/apply/targets.json", {"jobs": []})
elif mode == "transcript":  # f60.py transcript <home> <days ago> <n> <n>: the coordinator's transcript: n requests
    # of a small context, then (with a second n) 5 between and n of a large one; its first line dated <days ago>
    days, small, large = (int(x) for x in sys.argv[3:6])
    proj = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects",
                        re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(home)))
    sid = "c0ffee0123456789"
    first = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)

    def request(n, fresh, read, made, out):
        at = (first + datetime.timedelta(seconds=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"type": "assistant", "timestamp": at, "sessionId": sid, "message": {
            "id": f"m{n}", "model": "claude-opus-5-5", "content": [], "usage": {
                "input_tokens": fresh, "cache_read_input_tokens": read, "cache_creation_input_tokens": made,
                "output_tokens": out}}}
    # W: 12,000 a small request, 21,000 between, 30,250 a large one (cache write 1.25, cache read 0.1, output 5).
    found = [{"type": "custom-title", "customTitle": "Job search coordinator", "sessionId": sid}]
    found += [request(n, 1000, 80000, 2000, 100) for n in range(small)]
    if large:
        found += [request(n, 1000, 160000, 2000, 300) for n in range(small, small + 5)]
        found += [request(n, 1000, 240000, 3000, 300) for n in range(small + 5, small + 5 + large)]
    rows(os.path.join(proj, sid + ".jsonl"), found)
elif mode == "taken":  # f60.py taken <home>: another coordinator holds the lock, its beat this minute
    write(f"{home}/.coordinator.lock", {"id": "local_z9", "since": ago(minutes=5), "beat": ago(seconds=0)})
elif mode == "stale":  # f60.py stale <home>: another coordinator's lock, its last beat an hour ago
    write(f"{home}/.coordinator.lock", {"id": "local_z9", "since": ago(hours=2), "beat": ago(hours=1)})
elif mode == "free":  # f60.py free <home>: nobody holds the lock
    os.remove(f"{home}/.coordinator.lock")
elif mode == "uploads":  # f60.py uploads <home>: the record of the page names one file, with another content
    write(f"{home}/apply/dashboard-uploads.json", {"at": "2026-11-20T10:00:00", "files": {"index.json": "0" * 64}})
elif mode == "slow":  # f60.py slow <script>: run as a command it sleeps two minutes first; imported, it is as it was
    with open(home, encoding="utf-8") as f:
        text = f.read()
    tail = 'if __name__ == "__main__":\n    main()\n'
    assert text.endswith(tail), "the script does not end with its main()"
    write(home, text[:-len(tail)] + 'if __name__ == "__main__":\n    import time\n    time.sleep(120)\n    main()\n')
elif mode == "sum":  # f60.py sum <home>: one line a file, its path and sha256: what a command wrote
    for root, dirs, files in os.walk(home):
        dirs.sort()
        for name in sorted(files):
            with open(os.path.join(root, name), "rb") as fh:
                print(os.path.relpath(os.path.join(root, name), home).replace(os.sep, "/"),
                      hashlib.sha256(fh.read()).hexdigest())
else:
    sys.exit(f"no mode {mode}")
PYEOF
# run60 <name> <command ...>: the command's output and its exit code in n60-<name>.out.
run60() { name60=$1; shift; "$@" >"$T/n60-$name60.out" 2>&1; echo "exit=$?" >>"$T/n60-$name60.out"; }
f60() { "$PY" -I "$T/f60.py" "$@"; }
r60() { "$PY" -I "$S/run.py" "$@" --env "$ENVF"; }
p60() { "$PY" -I "$T/p60/scripts/run.py" "$@" --env "$ENVF"; }
# q60 <command ...>: run.py of the copy with every limit at 10 seconds.
q60() { RUN_PY_TIMEOUT=10 "$PY" -I "$T/p60/scripts/run.py" "$@" --env "$ENVF"; }
sum60() { f60 sum "$H" >"$T/n60-$1.out"; }
log60() { cp "$H/apply/usage-log.jsonl" "$T/n60-$1.jsonl"; }
# A run's start: one line. Again, by another id: the open run is named before any lock, and nothing is touched.
use "$T/h60"
f60 main "$H" "$T"
f60 transcript "$H" 0 3 0
run60 start r60 start local_a1 scheduled
log60 log-start
sum60 sum-again0
run60 start2 r60 start local_b2 by-hand
sum60 sum-again1
# The checks, on the plugin's copy: the list the person took in last is the old one, the copy's list the new one.
"$PY" -I "$T/p60/scripts/employer.py" shared-update --from "$T/n60-old.json" --apply --env "$ENVF" >/dev/null 2>&1
cp "$T/n60-new.json" "$T/p60/data/blacklist.json"
sum60 sum-checks0
run60 checks p60 checks local_a1
sum60 sum-checks1
log60 log-checks
# One script fails: its line, and the others still run.
cat >"$T/p60/scripts/employer.py" <<'PYEOF'
import sys

sys.exit("boom: a made-up failure")
PYEOF
run60 failing p60 checks local_a1
log60 log-failing
# One script never ends: it is ended at its limit, and the others still run.
cat >"$T/p60/scripts/employer.py" <<'PYEOF'
import time

time.sleep(120)
PYEOF
run60 hanging q60 checks local_a1
log60 log-hanging
# The setup check ends early, with no count line: what it printed, then that it did not finish.
cp "$S/employer.py" "$T/p60/scripts/employer.py"
cat >"$T/p60/scripts/check_setup.py" <<'PYEOF'
import sys

if "--needs" in sys.argv:
    print("nothing needed from the person")
    sys.exit(0)
print("OK    Python 3.10 or newer - 3.14")
print("FAIL  Main folder (JOB_SEARCH_HOME) - missing: /nowhere")
print("WARN  USAGE_SHARING - not set")
sys.exit(1)
PYEOF
run60 nocount p60 checks local_a1
log60 log-nocount
# A turn the person started, by an id that holds no lock: every new check line once a day, the connector line
# never; then the page behind the records, a Questions page never built, and one built before its last question.
"$PY" -I "$S/export_dashboard.py" --check --all --env "$ENVF" >"$T/n60-all.out" 2>&1
sum60 sum-turn0
run60 turn r60 turn local_b2
sum60 sum-turn1
run60 turn2 r60 turn local_b2
f60 uploads "$H"
questions add general "Which monitor holds the call?" >/dev/null 2>&1
run60 turn3 r60 turn local_b2
questions build "$T/n60-page" >/dev/null 2>&1
questions add general "Which room holds the call?" >/dev/null 2>&1
run60 turn4 r60 turn local_b2
log60 log-turn
run60 cost "$PY" -I "$S/cost.py" context --env "$ENVF"
# A run's end: the end row, the token line, the run counted, the hand-off, the lock, the usage report's word.
run60 finish r60 finish local_a1 ok
log60 log-finish
sum60 sum-finish
cp "$H/handoffs/job-search-coordinator.md" "$T/n60-handoff.md"
# An open run of 8 hours ago is closed, then the new one starts with its variant; a coordinator of six days; then
# another coordinator takes the lock, and the run still ends in the log.
use "$T/h60o"
f60 open "$H"
f60 transcript "$H" 6 10 10
run60 old-start r60 start local_o1 by-hand
log60 log-old
run60 old-turn r60 turn local_o1
run60 old-cost "$PY" -I "$S/cost.py" context --env "$ENVF"
f60 taken "$H"
sum60 sum-lost0
run60 lost-finish r60 finish local_o1 failed
sum60 sum-lost1
log60 log-lost
# A folder with no job and no transcript: four lines, no lock and no folder's path; a stale lock stays as it is;
# an end with no start; a run with no transcripts; a token report that never ends.
use "$T/h60c"
f60 clean "$H"
run60 clean-turn r60 turn local_c1
sum60 sum-clean
run60 clean-finish r60 finish local_c1 stopped
f60 stale "$H"
sum60 sum-stale0
run60 stale-turn r60 turn local_c1
sum60 sum-stale1
run60 bare-start r60 start local_c1 by-hand
run60 bare-finish r60 finish local_c1 ok
run60 slow-start p60 start local_c1 scheduled
f60 slow "$T/p60/scripts/token_report.py"
run60 slow-finish q60 finish local_c1 ok
sum60 sum-slow
# Another coordinator's fresh lock: start and checks are refused, a turn reads on; an open run stops a start
# before any lock; a usage log nobody can read starts nothing.
use "$T/h60e"
f60 taken "$H"
sum60 sum-held0
run60 held-start r60 start local_e1 by-hand
run60 held-checks r60 checks local_e1
sum60 sum-held1
run60 held-turn r60 turn local_e1
sum60 sum-held2
f60 free "$H"
f60 log "$H" 1
sum60 sum-open0
run60 open-start r60 start local_e1 scheduled
sum60 sum-open1
f60 broken "$H"
sum60 sum-broken0
run60 broken-start r60 start local_e1 scheduled
sum60 sum-broken1
run60 broken-finish r60 finish local_e1 ok
sum60 sum-broken2
# Wrong calls: the command's usage line, nothing locked.
for call60 in "" "start local_a1" "start local_a1 tomorrow" "finish local_a1 done" "turn" "checks local_a1 more"; do
    # shellcheck disable=SC2086
    "$PY" -I "$S/run.py" $call60 --env "$ENVF" >"$T/n60-wrong-$(echo "$call60" | tr ' ' '-').out" 2>&1
    echo "exit=$?" >>"$T/n60-wrong-$(echo "$call60" | tr ' ' '-').out"
done
sum60 sum-wrong
for word60 in start checks turn finish; do
    "$PY" -I "$S/run.py" --help "$word60" >"$T/n60-help-$word60.out" 2>&1
done
cat >"$T/t60.py" <<'PYEOF'
import datetime
import glob
import inspect
import json
import os
import re
import sys

part, tmp, plugin = sys.argv[1:4]
out = lambda name: open(f"{tmp}/n60-{name}.out", encoding="utf-8", errors="replace").read()  # noqa: E731
lines = lambda name: out(name).splitlines()  # noqa: E731
kept = lambda name: open(f"{tmp}/n60-{name}.jsonl", encoding="utf-8")  # noqa: E731
rows = lambda name: [json.loads(x) for x in kept(name) if x.strip()]  # noqa: E731
runs = lambda name: [r for r in rows(name) if r.get("step") == "run"]  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
sums = lambda name: dict(x.rsplit(" ", 1) for x in lines(name))  # noqa: E731
changed = lambda a, b: {k for k in set(sums(a)) | set(sums(b)) if sums(a).get(k) != sums(b).get(k)}  # noqa: E731
flat = lambda text: " ".join(text.split())  # noqa: E731
munged = lambda home: re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(f"{tmp}/{home}"))  # noqa: E731
TODAY = datetime.date.today().isoformat()
HELD = (r"another coordinator holds the lock: local_z9, last beat \d\d:\d\d: write no record; ask it to hand off "
        "and stop, or wait")
LAST = "hand-off written; lock freed; usage report: "
LOCK, KEPT, LOG = ".coordinator.lock", "apply/dashboard-checks.json", "apply/usage-log.jsonl"
STEPS = lambda name: [(r["step"], r["result"], r["note"]) for r in rows(name)[-3:]]  # noqa: E731
OPEN = r" \d\d:\d\d has no end row \(under 6 hours ago\): no new run started"


def no_folder(name, home):
    """No line of an output names the transcripts folder: not its path, not the name made of the main folder's."""
    text = out(name)
    assert "claude-config" not in text and "projects" not in text and munged(home) not in text, name


if part == "start":
    first = lines("start")
    assert re.fullmatch(r"run started \d\d:\d\d \(scheduled\); apply: auto, high fits, sent alone; plan used: 5 "
                        r"hours 23%, 7 days 41%; variant default", first[0]), first
    assert first[1:] == ["exit=0"], first
    started = runs("log-start")[-1]
    # The row the older text asked for, with the session's id; variants off: no variant on it.
    assert (started["result"], started["note"], started["session"]) == ("started", "scheduled", "local_a1")
    assert "variant" not in started and started["time"].startswith(TODAY), started
    # Again, by an id that holds no lock: the open run is named, exit 2. Nothing is logged, and the lock is the
    # first session's, its beat as it was: the usage log is read before any lock.
    again = lines("start2")
    assert re.fullmatch(r"a run started " + TODAY + OPEN, again[0]) and again[1:] == ["exit=2"], again
    assert changed("sum-again0", "sum-again1") == set() and LOCK in sums("sum-again1")
    # With no lock at all: none is left behind.
    alone = lines("open-start")
    assert re.fullmatch(r"a run started \d{4}-\d\d-\d\d" + OPEN, alone[0]) and alone[1:] == ["exit=2"], alone
    assert changed("sum-open0", "sum-open1") == set() and LOCK not in sums("sum-open1")
elif part == "held":
    # Another coordinator's fresh lock: start and checks print its refusal and write nothing.
    for name in ("held-start", "held-checks"):
        got = lines(name)
        assert len(got) == 2 and re.fullmatch(HELD, got[0]) and got[1] == "exit=1", got
    assert changed("sum-held0", "sum-held1") == set() and LOG not in sums("sum-held1")
    # A turn takes no lock: it prints its lines and ends 0, and the lock file is as it was.
    turn = lines("held-turn")
    assert turn[0].startswith("run: ") and turn[1] == "context: no coordinator transcript", turn
    assert turn[2] == "pages: current" and turn[3].startswith("checks: ") and turn[-1] == "exit=0", turn
    assert "holds the lock" not in out("held-turn")
    assert changed("sum-held1", "sum-held2") == {KEPT} and LOCK in sums("sum-held2")
    # A stale lock, its beat an hour old: a turn leaves it too, and names nobody.
    assert lines("stale-turn") == lines("clean-turn") and "stale lock" not in out("stale-turn")
    assert changed("sum-stale0", "sum-stale1") <= {KEPT} and LOCK in sums("sum-stale1")
    # No turn of any home took or refreshed a lock.
    assert LOCK not in sums("sum-clean") and LOCK not in changed("sum-turn0", "sum-turn1")
elif part == "checks":
    got = lines("checks")
    ask = [x for x in got if x.startswith("ask: ")]
    # One line an employer, as the Questions page keeps one question an employer: both changes in its question
    # and in its detail, each with its source; the command's category and source are the first change's; the
    # double quotes of a fact are single ones, so the printed command is whole.
    assert len(ask) == 1 and ask[0].startswith("ask: Shared list update for Delta Inc: "), got
    assert "flagged indirect -> flagged direct" in ask[0] and "clear -> flagged direct" in ask[0], ask[0]
    assert ask[0].endswith(
        '. Your setting: allow since 2026-11-10 (defence). Allow, or exclude? | questions.py add decision "..." '
        'employer="Delta Inc" category=climate detail="climate: Delta was fined for dumping '
        "(https://example.com/s16); defence: Delta sells 'dual-use' parts (https://example.com/s4)\" "
        "source=https://example.com/s16"), ask[0]
    assert ask[0].count('"') == 6, ask[0]  # "...", the employer, the detail: no quote of a value among them
    assert "updated: Acme Corp | defence: clear -> flagged direct | Acme makes drones | https://example.com/s2" in got
    assert "shared list: 1 to ask, 1 updated -> each ask on the Questions page, then employer.py shared-update " \
        "--apply" in got, got
    # The three parts in their order: the shared list, what the run waits on, the setup check and its count.
    needs = [x for x in got if x.startswith("needs: ")]
    assert "needs: sign in to Greenhouse: 1 planned, first Acme Corp, Engineer ([private])" in needs, needs
    assert "needs: 1 job(s) wait: needs-person" in needs, needs
    setup = [x for x in got if x.startswith(("WARN ", "FAIL "))]
    assert setup and any(x.startswith("FAIL Dashboard - not created yet") for x in setup), setup
    count = re.fullmatch(r"setup check: (\d+) ok, (\d+) warn, (\d+) fail", got[-2])
    assert count and got[-1] == "exit=0", got[-2:]  # a FAIL line is the check's answer, not a failure of the call
    assert [int(n) for n in count.groups()[1:]] == [sum(x.startswith(w) for x in setup) for w in ("WARN", "FAIL")]
    shared = [x for x in got if x.startswith(("updated: ", "shared list: "))]
    assert got == ask + shared + needs + setup + got[-2:], got
    assert "FAILED" not in out("checks") and not any(x.startswith("OK") for x in got)
    # A dry run: the person's records and the list they took in are as they were; one row a step in the log.
    assert changed("sum-checks0", "sum-checks1") - {LOCK} == {LOG}, changed("sum-checks0", "sum-checks1")
    assert [r["session"] for r in rows("log-checks")[-3:]] == ["local_a1"] * 3
    assert STEPS("log-checks") == [("shared list", "ok", "1 to ask, 1 updated"),
                                   ("needs", "ok", f"{len(needs)} lines"),
                                   ("setup check", "ok", got[-2][len("setup check: "):])], STEPS("log-checks")
elif part == "failing":
    got, before = lines("failing"), lines("checks")
    assert got[0] == "FAILED employer.py shared-update: boom: a made-up failure", got[:2]
    # The others still ran, and the call ends 0.
    rest = [x for x in before if not x.startswith(("ask: ", "updated: ", "shared list: "))]
    assert got[1:] == rest and got[-1] == "exit=0" and len(got) > 5, (got, rest)
    assert STEPS("log-failing")[0] == ("shared list", "failed", ""), STEPS("log-failing")
    assert [s[:2] for s in STEPS("log-failing")[1:]] == [("needs", "ok"), ("setup check", "ok")]
    # A script that never ends is ended at its limit, named, and the others still ran.
    hung = lines("hanging")
    assert hung[0] == "FAILED employer.py shared-update: timed out after 10 s" and hung[1:] == rest, hung
    assert STEPS("log-hanging")[0] == ("shared list", "failed", ""), STEPS("log-hanging")
    # The token report never ends at a run's end: named, and the hand-off is written and the lock freed all the same.
    slow = lines("slow-finish")
    assert re.fullmatch(r"run started \d\d:\d\d \(scheduled\); .*", lines("slow-start")[0]), lines("slow-start")
    assert re.fullmatch(r"run finished \d\d:\d\d \(ok\)", slow[0]), slow
    assert slow[1:] == ["FAILED token_report.py --days 1: timed out after 10 s", LAST + "ask", "exit=0"], slow
    assert LOCK not in sums("sum-slow") and "handoffs/job-search-coordinator.md" in sums("sum-slow")
elif part == "nocount":
    # The setup check ended with no count line: its WARN and FAIL lines (no OK line), then that it did not finish.
    got = lines("nocount")
    tail = ["FAIL Main folder (JOB_SEARCH_HOME) - missing: /nowhere", "WARN USAGE_SHARING - not set",
            "FAILED check_setup.py setup check: it ended with no count line (exit 1)", "exit=0"]
    assert got[-4:] == tail and not any(x.startswith(("OK", "needs: ")) for x in got), got
    assert got[:-4] == [x for x in lines("checks") if x.startswith(("ask: ", "updated: ", "shared list: "))], got
    assert STEPS("log-nocount") == [("shared list", "ok", "1 to ask, 1 updated"), ("needs", "ok", "0 lines"),
                                    ("setup check", "failed", "")], STEPS("log-nocount")
elif part == "turn":
    first, second, third, fourth = lines("turn"), lines("turn2"), lines("turn3"), lines("turn4")
    assert re.fullmatch(r"run: not due: .+", first[0]), first
    assert first[1] == f"context: 83k since {TODAY}: keep", first[1]  # no cost while it says keep
    assert first[2] == "pages: current", first
    # The export's own check names the connector nobody checked, at every call; a turn never passes it on: the
    # run's setup check reads the connectors. Every other line comes once a day.
    every = [x for x in lines("all") if x.startswith("check: ")][:-1]
    gmail = [x for x in every if x.startswith("check: connectors not checked in this run: Gmail (last ")]
    assert len(gmail) == 1 and len(every) >= 3, every
    assert first[3] == f"checks: {len(every)} new, 0 unchanged", first[3]  # the export's count, that line in it
    assert first[4:] == [x for x in every if x not in gmail] + ["exit=0"], (first, every)
    # The same day again: four lines.
    assert second == first[:3] + [f"checks: 0 new, {len(every)} unchanged", "exit=0"], second
    # The page behind the records, and the Questions page: one line names both; the page lines are not repeated.
    files = "index.json applications.json steps.json actions.json logins.json excluded.json sessions.json"
    assert third[2] == f"pages: behind ({files}; Questions page: no build record)", third[2]
    assert re.fullmatch(r"pages: behind \(" + files + r"; Questions page: \d+ file\(s\)\)", fourth[2]), fourth[2]
    for got in (third, fourth):
        assert re.fullmatch(r"checks: \d+ new, \d+ unchanged", got[3]) and got[-1] == "exit=0", got
        assert not any("behind the records" in x or "Questions page" in x for x in got[3:]), got
    assert not any("connectors not checked" in out(name) for name in ("turn", "turn2", "turn3", "turn4"))
    # It logs no row and writes no record: only the check lines it keeps. The lock is the run's, its beat as it was.
    assert rows("log-turn") == rows("log-nocount")
    assert changed("sum-turn0", "sum-turn1") == {KEPT}, changed("sum-turn0", "sum-turn1")
    # The transcript is read once, in this process: cost.py's own finder; the command prints what it printed.
    assert lines("cost") == [f"coordinator context 83k, started {TODAY}: keep", "exit=0"], out("cost")
    source = read("scripts/run.py")
    assert "cost.coordinator(env)" in source and '"cost.py"' not in source and "glob" not in source
elif part == "old":
    first = lines("old-start")
    left = runs("log-old")[0]["time"]  # the run the fixture left open, 8 hours ago
    assert re.fullmatch(r"run started \d\d:\d\d \(by hand\); apply: auto, high and normal fits, sent alone; "
                        r"variant a; the run of \d{4}-\d\d-\d\d \d\d:\d\d had no end row: logged stopped", first[0])
    assert f"; the run of {left[:10]} {left[11:16]} had no end row" in first[0] and first[1:] == ["exit=0"], first
    got = [(r["result"], r.get("note"), r.get("variant"), r.get("session")) for r in runs("log-old")]
    assert got == [("started", "scheduled", None, None),
                   ("stopped", "no end row: closed by the next start", None, "local_o1"),
                   ("started", "by hand", "a", "local_o1")], got
    # Six days old: hand off, with what a call costs now and what it cost while fresh; cost.py as before.
    since = (datetime.datetime.now() - datetime.timedelta(days=6)).date().isoformat()
    turn = lines("old-turn")
    assert turn[1] == f"context: 244k since {since}: hand off (30k W a call; fresh 12k)", turn[1]
    assert turn[2] == "pages: current" and turn[-1] == "exit=0", turn
    assert lines("old-cost") == [f"coordinator context 244k, started {since}: hand off", "exit=0"], out("old-cost")
    # Another coordinator took the lock before the end: its refusal, then the run's own rows all the same: the end
    # row, the token line. No hand-off is written, the lock stays the other one's, and the call ends 1.
    end = lines("lost-finish")
    assert re.fullmatch(HELD, end[0]) and re.fullmatch(r"run finished \d\d:\d\d \(failed\)", end[1]), end
    started = runs("log-old")[-1]["time"][:16]
    assert re.fullmatch(r"tokens: run " + started + r" a \d+ min main \d+\.\d\dM agents 0\.00M good-fit - per "
                        r"good-fit - \(counted 7 days after the run\)", end[2]), end[2]
    assert end[3:] == ["lock not held: no hand-off written; usage report: not due", "exit=1"], end
    last = runs("log-lost")[-1]
    assert (last["result"], last["session"]) == ("failed", "local_o1"), last
    assert changed("sum-lost0", "sum-lost1") == {LOG} and LOCK in sums("sum-lost1")
    assert "handoffs/job-search-coordinator.md" not in sums("sum-lost1")
elif part == "clean":
    got = lines("clean-turn")
    assert got == ["run: due: today's 00:00 run has not started; start a fresh session for it now",
                   "context: no coordinator transcript", "pages: current", "checks: 0 new, 0 unchanged", "exit=0"], got
    assert len(got) - 1 <= 4
    # No line names the transcripts folder, whose path and name hold the account's.
    no_folder("clean-turn", "h60c")
    no_folder("held-turn", "h60e")
    # An end with no start row: no token line, and the rest as ever.
    end = lines("clean-finish")
    assert re.fullmatch(r"run finished \d\d:\d\d \(stopped\); no start row: no token line", end[0]), end
    assert end[1:] == [LAST + "ask", "exit=0"], end
    # A run in a folder with no transcripts: the token report's failure, the folder named by a word, not its path.
    bare = lines("bare-start")
    assert re.fullmatch(r"stale lock of local_z9 \(last beat [0-9T:-]+\) taken over", bare[0]), bare
    assert re.fullmatch(r"run started \d\d:\d\d \(by hand\); .*", bare[1]) and bare[2:] == ["exit=0"], bare
    end = lines("bare-finish")
    assert end[1:] == ["FAILED token_report.py --days 1: no transcripts for this main folder on this computer "
                       "(<transcripts>)", LAST + "ask", "exit=0"], end
    no_folder("bare-finish", "h60c")
elif part == "broken":
    # A usage log with a line cut short: no start (it cannot tell whether a run is open), nothing locked or written.
    got = lines("broken-start")
    assert got == ["FAILED usage log: not readable (JSONDecodeError): no run started", "exit=1"], got
    assert changed("sum-broken0", "sum-broken1") == set() and LOCK not in sums("sum-broken1")
    # An end goes on: the log is named, usage.py's own refusal of the row too, then no start row, the hand-off and
    # the lock.
    end = lines("broken-finish")
    assert end[0] == "FAILED usage log: not readable (JSONDecodeError)", end
    assert end[1].startswith("FAILED usage.py log run: json.decoder.JSONDecodeError"), end[1]
    assert end[2] == "no start row: no token line" and end[-2:] == [LAST + "ask", "exit=0"], end
    moved = changed("sum-broken1", "sum-broken2")
    assert moved == {"handoffs/job-search-coordinator.md"} and LOCK not in sums("sum-broken2"), moved
elif part == "finish":
    got = lines("finish")
    assert re.fullmatch(r"run finished \d\d:\d\d \(ok\)", got[0]), got
    started = runs("log-start")[-1]["time"][:16]
    assert re.fullmatch(r"tokens: run " + started + r" default \d+ min main \d+\.\d\dM agents 0\.00M good-fit - "
                        r"per good-fit - \(counted 7 days after the run\)", got[1]), got[1]
    assert re.fullmatch(r"counted: run \d{4}-\d\d-\d\dT\d\d:\d\d variant default: 0 good-fit jobs", got[2]), got[2]
    assert got[3:] == [LAST + "ask", "exit=0"], got
    # The end row with the session's id, after it the run counted; the hand-off written; the lock freed.
    end = runs("log-finish")[-1]
    assert (end["result"], end["session"]) == ("ok", "local_a1") and end["time"].startswith(TODAY), end
    assert rows("log-finish")[-1]["step"] == "run-result", rows("log-finish")[-1]
    handoff = open(f"{tmp}/n60-handoff.md", encoding="utf-8").read()
    assert handoff.startswith("# Job search coordinator: state from the records, ") and "- F1 Acme Corp" in handoff
    assert "handoffs/job-search-coordinator.md" in sums("sum-finish") and LOCK not in sums("sum-finish")
elif part == "wrong":
    usage = {"": "usage: run.py <command> ...: start, checks, turn, finish",
             "start-local_a1": "usage: run.py start <session id> by-hand|scheduled",
             "start-local_a1-tomorrow": "usage: run.py start <session id> by-hand|scheduled",
             "finish-local_a1-done": "usage: run.py finish <session id> ok|failed|stopped",
             "turn": "usage: run.py turn <session id>", "checks-local_a1-more": "usage: run.py checks <session id>"}
    for name, line in usage.items():
        got = lines(f"wrong-{name}")
        assert got[0] == line and got[-1] == "exit=1" and len(got) == 3, (name, got)
    # A wrong call takes no lock and logs nothing: the folder is as the end before it left it.
    assert sums("sum-wrong") == sums("sum-broken2") and LOCK not in sums("sum-wrong")
    # No line of any call shows a value of the profile, or the pay figure of a posting's title.
    for path in glob.glob(f"{tmp}/n60-*.out"):
        if os.path.basename(path).startswith("n60-sum"):
            continue
        text = open(path, encoding="utf-8", errors="replace").read()
        for value in ("jane@example.com", "0000 0000", "Example Street", "1990-01-02", "vegetarian", "Sam Example",
                      "70-90k", "Traceback"):
            assert value not in text, (path, value)
elif part == "words":
    sys.path.insert(0, f"{plugin}/scripts")
    import cost
    import records
    import run
    import token_report
    said = lambda *shown: run.apply_words(list(shown))  # noqa: E731
    assert said("APPLY=auto", "APPLY_FITS=high", "ASK_FIRST=free_text") == "auto, high fits, sent alone"
    assert said("APPLY=auto  (default)", "APPLY_FITS=normal  (default)", "ASK_FIRST=send,free_text") == \
        "auto, high and normal fits, sent after your yes"
    assert said("APPLY=auto", "APPLY_FITS=normal", "ASK_FIRST=") == "auto, high and normal fits, sent alone"
    assert said("APPLY=list", "APPLY_FITS=high", "ASK_FIRST=send") == "list"  # a list sends nothing
    assert said("essays: ask  (ASK_FIRST free_text)") == ""  # no line a part comes from: the part is left out
    # An ask item with one change: its fact and source, as before; a double quote in a name or a fact is a single
    # one; an item of the older shape, with no list of changes, is its own one change.
    one = {"employer": 'Acme "Labs"', "category": "defence", "question": "Q?",
           "changes": [{"category": "defence", "fact": 'makes "drones"', "source": "https://example.com/s2"}]}
    assert run.ask_line(one) == ('ask: Q? | questions.py add decision "..." employer="Acme \'Labs\'" '
                                 "category=defence detail=\"makes 'drones'\" source=https://example.com/s2")
    bare = {"employer": "Acme", "category": "defence", "question": "Q?", "fact": "f", "source": "https://a.example"}
    assert run.ask_line(bare) == ('ask: Q? | questions.py add decision "..." employer="Acme" category=defence '
                                  'detail="f" source=https://a.example')
    # The limits: 300 seconds a script, 600 for the two that read the most; RUN_PY_TIMEOUT replaces both.
    os.environ.pop("RUN_PY_TIMEOUT", None)
    assert [run.limit_of(x) for x in ("usage.py", "token_report.py", "export_dashboard.py")] == [300, 600, 600]
    for given, want in (("10", [10, 10]), ("soon", [300, 600]), ("0", [300, 600]), ("-5", [300, 600])):
        os.environ["RUN_PY_TIMEOUT"] = given
        assert [run.limit_of(x) for x in ("usage.py", "token_report.py")] == want, given
    os.environ.pop("RUN_PY_TIMEOUT")
    # records.py's own caller passes no limit: the parameter is by name only, and None unless given.
    limit = inspect.signature(records.run_script).parameters["timeout"]
    assert limit.default is None and limit.kind is inspect.Parameter.KEYWORD_ONLY
    assert read("scripts/records.py").count("timeout=") == 2  # run_script's own two: no caller of records.py's
    # A failed script's words: the home folder is "~" in every spelling of its separators, this folder's
    # transcripts "<transcripts>"; a folder whose name only starts like the home folder is another one.
    env = type("Env", (dict,), {"home": f"{tmp}/h60c"})()
    there, sep = os.path.expanduser("~"), os.sep
    assert run.hide(env, f"no such file: '{there}{sep}jobs{sep}x.json'") == f"no such file: '~{sep}jobs{sep}x.json'"
    assert run.hide(env, "in " + there.replace(sep, "/") + "/jobs") == "in ~/jobs", "forward slashes"
    assert run.hide(env, "in " + there.replace(sep, sep * 2) + "x") == "in " + there.replace(sep, sep * 2) + "x"
    assert run.hide(env, "in " + there.replace(sep, sep * 2) + sep + "jobs") == f"in ~{sep}jobs", "doubled"
    assert run.hide(env, f"none ({token_report.projects_dir(env)})") == "none (<transcripts>)", "transcripts"
    # One read gives the context and the cost: cost.py's finder returns each request's W, oldest first.
    path, first, last, weights = cost.coordinator(type("Env", (dict,), {"home": f"{tmp}/h60o"})())
    assert os.path.basename(path) == "c0ffee0123456789.jsonl" and len(weights) == 25, (path, len(weights))
    assert run.call_cost(weights) == (30250, 12000) and run.call_cost([]) is None, run.call_cost(weights)
    assert cost.coordinator(env) is None  # no transcript with the title
elif part == "text":
    for word, head in (("start", "<session id> by-hand|scheduled"), ("checks", "<session id>"),
                       ("turn", "<session id>"), ("finish", "<session id> ok|failed|stopped")):
        helped = open(f"{tmp}/n60-help-{word}.out", encoding="utf-8", errors="replace").read()
        assert helped.startswith(f"python -I run.py {word} {head}\n") and len(helped.splitlines()) > 3, helped[:200]
    assert "RUN_PY_TIMEOUT=<seconds>" in read("scripts/run.py") and "takes none" in read("scripts/run.py")
    coordinate = flat(read("skills/coordinate/SKILL.md"))
    for words in ("`run.py start <own id> by-hand|scheduled`", "`run.py checks <own id>`", "`run.py turn <own id>`",
                  "`run.py finish <own id> ok|failed|stopped`",
                  "`run started 19:02 (scheduled); apply: auto, high fits, sent alone; plan used: 5 hours 23%, 7 "
                  "days 41%; variant default`",
                  "Load the app tools a run uses in one ToolSearch call (`select:` with their names), and each "
                  "connector's tools in one keyword search: never one tool a call.",
                  "`context: 245k since 2026-11-23: hand off (30k W a call; fresh 14k)`",
                  '"This coordinator holds 245k tokens since 23 Nov: each call costs about 30k W, a fresh one about '
                  '14k. Hand off?"',
                  "is taken and refreshed by `run.py start`, `checks` and `finish` and by `records.py apply "
                  "--session`; `run.py turn` only reads and takes none",
                  "a single write command outside them: `sessions.py lock <its own local_... id>` first",
                  "It only reads: it takes no lock and logs no row.",
                  "Exit 1 (another coordinator took the lock meanwhile)",
                  "`FAILED <script> <step>: <line>`",
                  "in a turn `run.py turn` did not start (a message from another session, a trigger): `usage.py "
                  "run-due`"):
        assert words in coordinate, words
    # The steps run.py runs are no longer asked for one by one in "Each run".
    each = coordinate[coordinate.index("## Each run"):coordinate.index("## The coordinator session")]
    for gone in ("`usage.py log run started", "`usage.py log run ok`", "`choices.py show`", "`statusline.py read`",
                 "`variants.py current`", "`employer.py shared-update` (a dry run)", "`sessions.py unlock <id>`"):
        assert gone not in each, gone
    schedule = flat(read("skills/schedule/SKILL.md"))
    assert "`run.py start <own id> scheduled`" in schedule, "schedule: the start"
    assert "`run.py finish <own id> ok|failed|stopped`" in schedule, "schedule: the end"
    rules = flat(read("RULES/run.md"))
    assert "`run.py checks`" in rules and "`run.py turn`" in rules, "RULES/run.md"
    tools = flat(read("RULES/tools.md"))
    assert "- `run.py`: the run's script steps" in tools and all(
        x in tools for x in ("start (`by-hand|scheduled`", "checks (", "turn (", "finish (`ok|failed|stopped`"))
    # This release's version or a later one: a check that pins the version breaks at every release.
    assert tuple(int(n) for n in json.loads(read(".claude-plugin/plugin.json"))["version"].split(".")) >= (0, 60, 0)
else:
    sys.exit(f"no part {part}")
PYEOF
t60() { "$PY" -I "$T/t60.py" "$1" "$T" "$S/.."; }
check "run start 0.60.0: one line and the started row; an open run: exit 2 before any lock, nothing logged" \
    t60 start
check "run 0.60.0: another id's fresh lock refuses start and checks; a turn takes no lock, fresh or stale" t60 held
check "run checks 0.60.0: one ask line an employer, every change in it; updated, needs, WARN and FAIL; a dry run" \
    t60 checks
check "run 0.60.0: a script that fails or never ends prints FAILED, the others still run; the lock is freed" \
    t60 failing
check "run checks 0.60.0: a setup check with no count line: its WARN and FAIL lines, then FAILED" t60 nocount
check "run turn 0.60.0: four lines and the day's new check lines, never the connector line; pages; no row" \
    t60 turn
check "run 0.60.0: an older open run logged stopped; a hand-off's cost; the lock lost at the end: exit 1" t60 old
check "run 0.60.0: four lines on a clean folder; no transcript and no transcripts: no folder's path printed" \
    t60 clean
check "run 0.60.0: a usage log nobody can read: no start, exit 1; an end still frees the lock" t60 broken
check "run finish 0.60.0: the end row, the token line, the run counted, the hand-off written, the lock freed" \
    t60 finish
check "run 0.60.0: a wrong call prints its usage line and takes no lock; no profile value or pay figure printed" \
    t60 wrong
check "run 0.60.0: the apply words, an ask line, the limits, the hidden folders, one read of the transcript" \
    t60 words
check "0.60.0 text: the skills, the rules and the script's help name the four commands; the version" t60 text
# --- 0.61.0 (the plan's commit 6): the career parts as data, each with a size budget ---
# h61: a made-up record and profile, no parts file of the person's; h61n: a record with no preferences and no
# profile; h61o: the person's file with every kind of path, dropped keys and budgets; h61m: their file with one
# budget and nothing else; h61b: files that cannot be used; h61c: the file CAREER_PARTS names.
for h61 in h61 h61n h61o h61m h61b h61c; do mkhome "$T/$h61" flat; done
cat >"$T/f61.py" <<'PYEOF'
import json
import os
import sys

RECORD = {
    "meta": {"about": "made up"},
    "profile": {"_about": "How the CV presents the person", "headline": "Backend engineer",
                "summary": "Twelve years of Java services",
                "notes": {"style": {"tone": "plain", "typed": "typed-profile"}}},
    "employment_timeline": [{"employer": "Acme", "from": "2019-03", "to": "2024-06"},
                            {"employer": "Beta Ltd", "from": "2014-01", "to": "2019-02"}],
    "experience": [
        {"employer": "Acme", "title": "Senior Engineer", "from": "2019-03", "to": "2024-06",
         "achievements": [{"id": "a1", "text": "Led the billing migration", "status": "confirmed", "source": "CV 2024"},
                          {"id": "a2", "text": "Cut cloud cost by 40%", "status": "pending", "source": "chat"}]},
        {"employer": "Beta Ltd", "title": "Engineer", "from": "2014-01", "to": "2019-02",
         "achievements": [{"id": "b1", "text": "Built the claims API", "status": "confirmed", "source": "CV 2019"}]}],
    "education": [{"school": "Example University", "degree": "BSc Computer Science", "completed": True}],
    "certificates": [{"name": "Example Cloud Practitioner", "year": 2022}],
    "skills": {"levels": {"Java": "expert", "Kotlin": "working"}, "tools": ["Docker", "Kafka"],
               "claims": [{"skill": "Rust", "status": "pending"}, {"skill": "Go", "status": "confirmed"}]},
    "languages": ["English", "Italian"],
    "preferences": {
        "employer_rules": {"note": "made up", "rules": [{"date": "2026-11-01", "rule": "no weapons makers"}]},
        "locations": {"places": ["Rome"], "search_scope": {"remote_regions": ["EU"]}},
        "work_modes": ["remote", "hybrid"],
        "pay": {"private": True, "rules": [{"city": "Rome", "min": 61000}]},
        "availability": "from 2027-01",
        "interview_scheduling": ["mornings"]},
    "decisions": [
        {"id": "d1", "scope": "employer", "about": "Acme", "value": "allow", "date": "2026-11-02",
         "typed_words": "typed-d1"},
        {"id": "d2", "scope": "cv", "about": "photo", "value": "no photo", "date": "2026-11-03"},
        {"id": "d3", "scope": "employer", "about": "Gamma Inc", "value": "exclude", "date": "2026-11-04",
         "status": "pending"}],
    "form_answers": {
        "_about": "Answers the person gave for application forms.",
        "notice_period": {"answer": "1 month", "date": "2026-11-05", "source": "chat",
                          "question": "What is your notice period?",
                          "history": [{"answer": "2 months", "date": "2026-10-01", "source": "chat"}]},
        "years_of_experience": "Java 9, total 12",
        "relocation": {"answer": "no", "date": "2026-11-06", "source": "questions page", "typed": "typed-relocation"},
        "visa": {"answer": "not needed", "date": "2026-11-07", "source": "chat", "status": "pending"}},
    "cv_rules": [{"rule": "two pages", "date": "2026-11-01"}],
    "never_claim": ["a PhD"],
    "not_known": ["Kubernetes in production"],
    "open_questions": ["made-up open question"],
    "private": {"old": "old-private-copy"},
    "private_extra": "not for letters",
}
PROFILE = {
    "person": {"name": "Jane Doe", "pronouns": "she/her", "email": "jane@example.com", "phone": "+39 06 0000 0000",
               "birth_date": "1990-01-02", "address": "1 Example Street, Rome", "location": "Rome, Italy",
               "languages": [{"language": "English", "level": "native"}, {"language": "Italian", "level": "C1"}],
               "links": {"linkedin": "https://example.com/in/janedoe"}, "nationality": "Italian",
               "work_authorisation": "EU citizen"},
    "employment": [{"employer": "Acme", "from": "2019-03-04", "to": "2024-06-28"}],
    "private": {"diet": {"answer": "vegetarian", "words": "veggie", "date": "2026-11-01", "source": "chat"}},
    "contacts": {"referee-sam": {"name": "Sam Example", "role": "manager", "email": "sam@example.com",
                                 "agreed_on": "2026-11-01", "source": "chat"}},
    "settings": {"cenk-jobs": {"form_facts": ["birth_date"], "draft_answers": "yes"}},
}
BARE = {"profile": {"headline": "Backend engineer"}, "skills": ["Java"], "decisions": []}
# The person's own parts file: every kind of path, a key dropped by name and one by pattern, two budgets, a part
# with a new name. fit and screen give no person and no extra: each keeps its default.
OWN = {
    "version": 1,
    "drop_keys": ["source"],
    "drop_key_patterns": ["^typed"],
    "parts": {
        "fit": {"budget": 100, "paths": ["profile{headline,notes}", "skills.levels", "preferences.pay"]},
        "screen": {"budget": 8000, "paths": ["preferences.employer_rules", "decisions[scope=employer]"]},
        "letter": {"paths": ["profile", "experience[]{employer,title}", "experience[].achievements[]{id,text,status}",
                             "form_answers[]{answer,source,history}"]},
        "notes": {"paths": ["decisions[]{id,value}", "open_questions"], "person": ["name"]},
    },
}
BROKEN = {
    "json": '{"version": 1, "parts": {',
    "path": dict(OWN, parts={"fit": {"paths": ["skills.levels", "experience[.achievements"]}}),
    "pattern": dict(OWN, drop_key_patterns=["typed("]),
    "long-pattern": dict(OWN, drop_key_patterns=["^typed", "a" * 101]),
    "person": dict(OWN, parts={"fit": {"person": ["languages", "birth_date"]}}),
    "profile-path": dict(OWN, parts={"letter": {"paths": ["private.old"]}}),
    "extra": dict(OWN, parts={"screen": {"extra": ["employment"]}}),
    "version": dict(OWN, version=2),
    "key": dict(OWN, drop_key_pattern=["^typed"]),
}


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def main(mode, home, *more):
    record, profile = f"{home}/career-records/career.json", f"{home}/profile/profile.json"
    own = f"{home}/career-records/career-parts.json"
    if mode == "record":
        write(record, RECORD)
        write(profile, PROFILE)
    elif mode == "bare":  # no preferences in the record, no profile beside it
        write(record, BARE)
        os.remove(profile)
    elif mode == "own":
        write(own, OWN)
    elif mode == "own-min":  # one budget: every part keeps its paths
        write(own, {"version": 1, "parts": {"form": {"budget": 8000}}})
    elif mode == "own-at":  # a parts file somewhere else, for CAREER_PARTS
        write(more[0], {"parts": {"fit": {"paths": ["languages"]}}})
    elif mode == "broken":
        write(own, BROKEN[more[0]])
    elif mode == "big":  # one experience item of 100,000 characters: more than one Read returns
        data = dict(RECORD, experience=RECORD["experience"] + [{"employer": "Acme", "title": "Filler",
                                                                 "text": "x" * 100000}])
        write(record, data)
    elif mode == "search":  # one employer, two postings, the first with its saved text
        folder = more[0]
        text = f"{home}/apply/postings/P1.md"
        write(text, "Backend Engineer at Acme. Must have: 5 years of Java.\n")
        write(f"{folder}/search.json", {"companies": [{"name": "Acme", "jobs": [
            {"id": "P1", "title": "Backend Engineer", "url": "https://example.com/p1", "text_file": text},
            {"id": "P2", "title": "Platform Engineer", "url": "https://example.com/p2"}]}]})
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f61() { "$PY" -I "$T/f61.py" "$@"; }
# run61 <name> <command ...>: the command's stdout in n61-<name>.out; its stderr, then its exit code, in
# n61-<name>.err.
run61() { name61=$1; shift; "$@" >"$T/n61-$name61.out" 2>"$T/n61-$name61.err"; echo "exit=$?" >>"$T/n61-$name61.err"; }
c61() { "$PY" -I "$S/career_view.py" "$@" --env "$ENVF"; }
s61() { "$PY" -I "$S/check_setup.py" "$@" --env "$ENVF"; }
w61() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" "$@" --env "$ENVF"; }
# No parts file of the person's: the three old parts, the three new ones, the sizes, the setup check, the workflow.
use "$T/h61"
f61 record "$H"
for p61 in screen fit facts form letter review; do run61 "def-$p61" c61 "$p61"; done
run61 def-out c61 facts --out "$T/n61-parts/facts.json"
run61 def-sizes c61 sizes
run61 def-nopart c61 nopart
run61 def-get c61 get person.phone
run61 def-get-private c61 get private.old
run61 def-answer c61 answer notice_period
run61 def-setup s61 --all
run61 help-sizes c61 --help sizes
f61 search "$H" "$T/r61"
f61 search "$H" "$T/r61l"
run61 args w61 --search "$T/r61/search.json" --tag t61
run61 args-list w61 --search "$T/r61l/search.json" --list
# A part's file that cannot be written: a folder is in its place.
mkdir -p "$T/r61w/form.json"
run61 args-unwritable w61 --screen "Acme" --out "$T/r61w"
if command -v node >/dev/null 2>&1; then
    # The workflow as it is, run with an agent that answers at once: the prompt each step got. Modes: new (the
    # arguments as written: the made-up profile has draft_answers on), nodraft (draftAnswers off), old (a call of
    # before 0.61.0: none of the three new records, no text files), old-nodraft.
    cat >"$T/p61.js" <<'EOF'
const fs = require('fs')
const [file, argsFile, outFile, mode] = process.argv.slice(2)
const args = JSON.parse(fs.readFileSync(argsFile, 'utf8'))
if (mode.startsWith('old')) {
  for (const key of ['formRecord', 'letterRecord', 'reviewRecord']) delete args[key]
  for (const c of args.companies) delete c.text_files
}
if (mode.endsWith('nodraft')) args.draftAnswers = false
const job = (id, letterField, more) => ({ id, title: 'Engineer ' + id, apply_url: 'https://example.com/' + id,
  open: 'yes', action: 'apply', reason: 'fits', platform: 'Greenhouse', variant: 'Backend', salary: 0,
  letter_field: letterField, questions: [], must_haves: ['5 years of Java'], hires_in: [], read: 'full',
  requirements: [{ text: 'Java', place: 'must', level: 'hands_on' }], gaps: [], ...more })
// P3's one gap is pay under the pay rule: its words hold a pay figure.
const PAY_GAP = { kind: 'pay_below', what: 'the posting pays 55000 EUR a year, under the pay rule' }
const FIT = { company: 'Acme', jobs: [
  job('P1', 'yes', { gaps: [{ kind: 'stack', what: 'no Kubernetes in production', closest: 'Docker at Acme' }] }),
  job('P2', 'no', { must_haves: ['Kotlin'] }),
  job('P3', 'yes', { gaps: [PAY_GAP] })] }
const prompts = {}
const agent = async (prompt, opts) => {
  const kind = String(opts.label).split(':')[0]
  prompts[kind] = prompt
  if (kind === 'prep-fit') return FIT
  if (kind === 'prep-jobs') return prompt // the form step's reply names the file it wrote: the prompt holds it
  if (kind === 'write-jobs') return { file: '', letters: 1, free_text: 0, notes: '' }
  return { file: '', jobs_checked: 1, fixes: [], open_issues: [] }
}
const pipeline = async (items, ...stages) => {
  const out = []
  for (const item of items) {
    let r = item
    for (const stage of stages) r = await stage(r)
    out.push(r)
  }
  return out
}
// The script has a top-level return: it runs as the body of an async function, its export line a plain const.
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const body = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
// letterJobs alone, with gaps no fit check should return: null, a text, a pay gap; one job whose gaps are no list.
const part = body.slice(body.indexOf('const letterJobs = '), body.indexOf('\nconst writePrompt = '))
const letterJobs = new Function(part + '; return letterJobs')()
const odd = { jobs: [job('P1', 'yes', { gaps: [null, 'a text', PAY_GAP, { kind: 'stack', what: 'no Kafka' }] }),
  job('P3', 'yes', { gaps: 'none' })] }
new AsyncFunction('args', 'agent', 'pipeline', body)(args, agent, pipeline)
  .then(() => fs.writeFileSync(outFile, JSON.stringify({ ...prompts, odd: letterJobs({}, odd, ['P1', 'P3']) })))
  .catch(e => { console.error(String((e && e.stack) || e)); process.exit(1) })
EOF
    for m61 in new nodraft old old-nodraft; do
        node "$T/p61.js" "$S/../workflows/screen-and-prepare.js" "$T/r61/args.json" "$T/n61-prompts-$m61.json" "$m61" \
            >"$T/n61-node-$m61.out" 2>&1
    done
    NODE61=yes
else
    NODE61=
fi
use "$T/h61n"
f61 bare "$H"
for p61 in screen fit facts form; do run61 "bare-$p61" c61 "$p61"; done
run61 args-noprofile w61 --screen "Acme" --out "$T/r61n"
# The person's own file: paths, dropped keys, budgets; then a record whose facts pass what one Read returns.
use "$T/h61o"
f61 record "$H"
f61 own "$H"
for p61 in screen fit facts form letter review notes; do run61 "own-$p61" c61 "$p61"; done
run61 own-sizes c61 sizes
run61 own-nopart c61 nopart
run61 own-setup s61 --all
f61 big "$H"
run61 big-sizes c61 sizes
run61 big-setup s61
use "$T/h61m"
f61 record "$H"
f61 own-min "$H"
for p61 in screen fit facts form letter review; do run61 "min-$p61" c61 "$p61"; done
use "$T/h61b"
f61 record "$H"
for k61 in json path pattern long-pattern person profile-path extra version key; do
    f61 broken "$H" "$k61"
    run61 "broken-$k61" c61 facts
done
run61 broken-sizes c61 sizes
run61 broken-setup s61
run61 broken-args w61 --screen "Acme" --out "$T/r61b"
# The setup check names the parts file's fault with no master record too.
rm "$H/career-records/career.json"
run61 broken-setup-norecord s61
use "$T/h61c"
f61 record "$H"
echo "CAREER_PARTS=apply/my-parts.json" >>"$ENVF"
run61 at-missing c61 fit
run61 at-missing-setup s61
cp "$H/career-records/career.json" "$T/n61-career.json"
echo "{" >"$H/career-records/career.json"
run61 at-missing-setup-norecord s61
cp "$T/n61-career.json" "$H/career-records/career.json"
f61 own-at "$H" "$H/apply/my-parts.json"
run61 at-fit c61 fit
cat >"$T/t61.py" <<'PYEOF'
import json
import os
import re
import sys

part, tmp, plugin = sys.argv[1:4]
sys.path.insert(0, tmp)
import f61  # noqa: E402  (the made-up record and profile)

R, P = f61.RECORD, f61.PROFILE
out = lambda name: open(f"{tmp}/n61-{name}.out", encoding="utf-8").read()  # noqa: E731
err = lambda name: open(f"{tmp}/n61-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
view = lambda name: json.loads(out(name))  # noqa: E731
text = lambda data: json.dumps(data, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
flat = lambda words: " ".join(words.split())  # noqa: E731
slash = lambda words: words.replace(chr(92), "/")  # noqa: E731
about = lambda name: {"_about": f"The {name} part of the master record. Facts only."}  # noqa: E731
keep = lambda data, *keys: {k: data[k] for k in keys if k in data}  # noqa: E731
SHOWN = ("name", "pronouns", "email", "phone", "location", "languages", "links", "nationality", "work_authorisation")
FOUR = ("languages", "location", "nationality", "work_authorisation")
person = lambda keys: {k: v for k, v in P["person"].items() if k in keys}  # noqa: E731
PREFS = {"preferences": keep(R["preferences"], "locations", "work_modes", "pay", "availability")}
# What screen, fit and facts printed before 0.61.0, written out key by key in the order the script built them.
OLD = {
    "screen": {**about("screen"), "preferences": keep(R["preferences"], "employer_rules"), "decisions": R["decisions"]},
    "fit": {**about("fit"), **keep(R, "profile", "employment_timeline", "education", "skills", "languages"), **PREFS,
            "person": person(FOUR)},
    "facts": {**about("facts"), **keep(R, "profile", "employment_timeline", "experience", "education", "certificates",
                                       "skills", "languages"), **PREFS, **keep(R, "form_answers", "cv_rules"),
              **keep(R, "never_claim", "not_known"), "person": person(SHOWN), "employment": P["employment"],
              "form_facts": ["birth_date"]},
}
ANSWERS = {"notice_period": "1 month", "years_of_experience": "Java 9, total 12", "relocation": "no"}
DATED = {"_about": R["form_answers"]["_about"], "notice_period": {"answer": "1 month", "date": "2026-11-05"},
         "years_of_experience": "Java 9, total 12", "relocation": {"answer": "no", "date": "2026-11-06"}}
PENDING = ("Cut cloud cost by 40%", "Rust", "Gamma Inc", "not needed", '"pending"')
# The profile's guarded and private values, and the record's old copy of a private one: in no part, on no line.
NEVER_SHOWN = ("1990-01-02", "Example Street", "vegetarian", "sam@example.com", "old-private-copy", "not for letters")
VALUES = ("Jane", "Acme", "61000", "jane@example.com", "Rome", "Java", "billing")
SIX = ("screen", "fit", "facts", "form", "letter", "review")
KEY_FAULT = "unknown key drop_key_pattern (known: version, drop_keys, drop_key_patterns, parts)"
size = lambda name: len(out(name).rstrip("\n"))  # noqa: E731


def fault(name, home, file="career-records/career-parts.json"):
    """The one line a file that cannot be used gives, after its path; nothing on stdout, exit 1, no value."""
    lines = err(name)
    assert out(name) == "" and len(lines) == 2 and lines[1] == "exit=1", (name, out(name)[:80], lines)
    where, _, why = slash(lines[0]).partition(f"/{home}/{file}: ")
    assert why and "Traceback" not in lines[0] and not any(v in why for v in VALUES + NEVER_SHOWN), lines[0]
    return why


if part == "old":
    for name, want in OLD.items():
        assert out(f"def-{name}") == text(want) + "\n", (name, out(f"def-{name}")[:300])
        assert err(f"def-{name}") == ["exit=0"], err(f"def-{name}")
    # The pending items and every field of an answer are in them, as before.
    assert all(words in out("def-facts") for words in PENDING[:2] + PENDING[3:]) and "Gamma Inc" in out("def-screen")
    assert view("def-facts")["form_answers"]["notice_period"]["source"] == "chat"
    # --out: the same text in the file, and its path and size in bytes.
    written = open(f"{tmp}/n61-parts/facts.json", encoding="utf-8").read()
    assert written == text(OLD["facts"]), written[:200]
    assert out("def-out") == f"{tmp}/n61-parts/facts.json {len(written.encode())} bytes\n", out("def-out")
    # A record with no preferences: the empty object stays; no profile: facts says so, fit and screen say nothing.
    bare = f61.BARE
    assert out("bare-screen") == text({**about("screen"), "preferences": {}, "decisions": []}) + "\n"
    assert out("bare-fit") == text({**about("fit"), **keep(bare, "profile", "skills"), "preferences": {}}) + "\n"
    assert out("bare-facts") == text({**about("facts"), **keep(bare, "profile", "skills"), "preferences": {}}) + "\n"
    assert err("bare-screen") == err("bare-fit") == ["exit=0"], (err("bare-screen"), err("bare-fit"))
    said = err("bare-facts")
    assert len(said) == 2 and said[1] == "exit=0", said
    assert said[0].startswith("No readable profile: the facts view has no person facts. No profile at "), said
    # A word that is no part, with no file of the person's: the usage, as before.
    assert out("def-nopart") == "" and err("def-nopart")[0].startswith("usage: career_view.py <command> ...: "), \
        err("def-nopart")
    assert err("def-nopart")[-1] == "exit=1"
elif part == "new":
    form, letter, review = view("def-form"), view("def-letter"), view("def-review")
    # form: the fit part's paths, the answers as {key: answer}, the never-claim lists, the person's shown keys,
    # employment, form_facts. No experience, no CV rules.
    assert list(form) == ["_about", "profile", "employment_timeline", "education", "skills", "languages",
                          "preferences", "form_answers", "never_claim", "not_known", "person", "employment",
                          "form_facts"], list(form)
    assert form["_about"] == about("form")["_about"] and form["preferences"] == PREFS["preferences"]
    assert form["form_answers"] == ANSWERS, form["form_answers"]
    assert form["person"] == person(SHOWN) and form["employment"] == P["employment"]
    assert form["form_facts"] == ["birth_date"] and form["never_claim"] == ["a PhD"]
    assert form["profile"] == R["profile"] and form["skills"]["claims"] == [{"skill": "Go", "status": "confirmed"}]
    # review: what facts holds, each answer as its answer and date; letter: the same without the answers.
    assert list(review) == list(OLD["facts"]), list(review)
    assert review["form_answers"] == DATED, review["form_answers"]
    assert [[a["id"] for a in job["achievements"]] for job in review["experience"]] == [["a1"], ["b1"]]
    assert review["experience"][0]["achievements"][0] == R["experience"][0]["achievements"][0]
    for key in ("profile", "employment_timeline", "education", "certificates", "languages", "preferences",
                "cv_rules", "never_claim", "not_known", "person", "employment", "form_facts"):
        assert review[key] == OLD["facts"][key], key
    assert letter == {**{k: v for k, v in review.items() if k != "form_answers"}, **about("letter")}
    for name in ("form", "letter", "review"):
        got = out(f"def-{name}")
        assert err(f"def-{name}") == ["exit=0"] and not any(words in got for words in PENDING + NEVER_SHOWN), name
    # No profile: a new part says so, as facts does.
    assert view("bare-form") == {**about("form"), **keep(f61.BARE, "profile", "skills"), "preferences": {}}
    assert err("bare-form")[0].startswith("No readable profile: the form view has no person facts. "), err("bare-form")
elif part == "paths":
    # [key=value]: the decisions of one scope (the pending one is left out, the typed words dropped).
    assert view("own-screen") == {**about("screen"), "preferences": keep(R["preferences"], "employer_rules"),
                                  "decisions": [keep(R["decisions"][0], "id", "scope", "about", "value", "date")]}
    # {a,b} on an object, a dotted path into another, and the person keys the file does not give: the default's.
    assert view("own-fit") == {**about("fit"), "profile": {"headline": "Backend engineer",
                                                           "notes": {"style": {"tone": "plain"}}},
                               "skills": {"levels": R["skills"]["levels"]},
                               "preferences": {"pay": R["preferences"]["pay"]}, "person": person(FOUR)}
    # [] with {a,b}, twice into one list: the two paths add up, item by item.
    letter = view("own-letter")
    assert letter["experience"] == [
        {"employer": "Acme", "title": "Senior Engineer",
         "achievements": [{"id": "a1", "text": "Led the billing migration", "status": "confirmed"}]},
        {"employer": "Beta Ltd", "title": "Engineer",
         "achievements": [{"id": "b1", "text": "Built the claims API", "status": "confirmed"}]}], letter["experience"]
    # [] on an object takes each value: an answer is its answer and date before any path, so no source, no history.
    assert letter["form_answers"] == {"_about": R["form_answers"]["_about"], "notice_period": {"answer": "1 month"},
                                      "years_of_experience": "Java 9, total 12", "relocation": {"answer": "no"}}
    assert "employment_timeline" not in letter and letter["employment"] == P["employment"]  # extra: the default's
    # A part with a new name, printed by its name; [] with {a,b} on a list of the record.
    assert view("own-notes") == {**about("notes"), "decisions": [{"id": "d1", "value": "allow"},
                                                                 {"id": "d2", "value": "no photo"}],
                                 "open_questions": R["open_questions"], "person": {"name": "Jane Doe"}}
    # A part the file does not name is the default one.
    assert list(view("own-form")) == list(view("def-form")) and view("own-form")["form_answers"] == ANSWERS
    # A word that is no part: one line that names the file, exit 1.
    assert fault("own-nopart", "h61o") == ("no part 'nopart': the parts are screen, fit, facts, form, letter, review, "
                                           "notes"), err("own-nopart")
    # The paths themselves, on a made-up list: two paths into it add up item by item; an item with nothing of the
    # path is left out; a value that is no text is compared as JSON; a plain item has no fields and stays.
    sys.path.insert(0, f"{plugin}/scripts")
    import careerlib
    rows = {"rows": [{"k": "x", "n": 1, "on": True}, {"k": "y", "n": 2}, "plain"]}

    def picked(*paths):
        got = {}
        for path in paths:
            got = careerlib.choose(got, rows, *careerlib.parse(path))
        return careerlib.made(got)
    assert picked("rows[n=2]{k}", "rows[on=true]") == {"rows": [rows["rows"][0], {"k": "y"}]}
    assert picked("rows[].on") == {"rows": [{"on": True}]} and picked("rows{k}")["rows"] == [{"k": "x"}, {"k": "y"},
                                                                                           "plain"]
    for path in ("rows[", "rows{}", "rows..k", "rows[k]", ""):
        try:
            careerlib.parse(path)
        except ValueError:
            continue
        raise AssertionError(f"read as a path: {path!r}")
elif part == "drop":
    # By name, at depth 3 (experience, achievements, source), and by pattern at depth 4 (profile.notes.style.typed)
    # and inside a list (decisions[].typed_words): in every part, the person's new one too.
    assert R["experience"][0]["achievements"][0]["source"] == "CV 2024" and "source" in out("def-facts")
    facts = view("own-facts")
    assert facts["experience"][0]["achievements"] == [{"id": "a1", "text": "Led the billing migration",
                                                       "status": "confirmed"}], facts["experience"][0]
    assert facts["profile"]["notes"] == {"style": {"tone": "plain"}}, facts["profile"]
    assert "typed-profile" in out("def-fit") and "typed-d1" in out("def-screen")
    for name in SIX + ("notes",):
        got = out(f"own-{name}")
        assert '"source"' not in got and "typed" not in got and err(f"own-{name}") == ["exit=0"], name
    # The part's own first line stays, and what is not dropped is as it was.
    assert facts["_about"] == about("facts")["_about"] and facts["person"] == person(SHOWN)
    assert facts["cv_rules"] == R["cv_rules"] and facts["preferences"] == PREFS["preferences"]
elif part == "pending":
    # Once the person has a file, whatever it holds: no pending item in any part, an answer its answer and date.
    for home in ("own", "min"):
        for name in SIX:
            got = out(f"{home}-{name}")
            assert not any(words in got for words in PENDING + NEVER_SHOWN), (home, name)
    assert [d["id"] for d in view("min-screen")["decisions"]] == ["d1", "d2"]
    assert view("min-fit")["skills"]["claims"] == [{"skill": "Go", "status": "confirmed"}]
    assert view("min-facts")["form_answers"] == view("min-review")["form_answers"] == DATED
    assert [[a["id"] for a in job["achievements"]] for job in view("min-facts")["experience"]] == [["a1"], ["b1"]]
    # A file with one budget: every part keeps its paths, its person keys and its computed lines.
    for name in SIX:
        assert list(view(f"min-{name}")) == list(view(f"def-{name}")), name
    assert view("min-form") == view("def-form") and view("min-letter") == view("def-letter")
    assert view("min-fit")["person"] == person(FOUR) and view("min-screen")["decisions"][0]["typed_words"] == "typed-d1"
elif part == "sizes":
    # One line a part, the size of what the part prints; no budget: no bracket.
    assert out("def-sizes").splitlines() == [f"{name} {size(f'def-{name}'):,} characters" for name in SIX], \
        out("def-sizes")
    own = out("own-sizes").splitlines()
    assert own == [f"screen {size('own-screen'):,} characters (budget 8,000): ok",
                   f"fit {size('own-fit'):,} characters (budget 100): over",
                   *[f"{name} {size(f'own-{name}'):,} characters" for name in ("facts", "form", "letter", "review",
                                                                                 "notes")]], own
    assert size("own-fit") > 100 and size("own-screen") < 8000
    big = out("big-sizes").splitlines()
    assert re.fullmatch(r"facts 10\d,\d{3} characters", big[2]) and big[1] == own[1], big
    line = re.compile(r"[a-z]+ [0-9,]+ characters( \(budget [0-9,]+\): (over|ok))?")
    for name in ("def-sizes", "own-sizes", "big-sizes"):
        assert all(line.fullmatch(x) for x in out(name).splitlines()) and err(name) == ["exit=0"], out(name)
        assert not any(v in out(name) for v in VALUES + NEVER_SHOWN), name
    helped = out("help-sizes")
    assert helped.startswith("python -I career_view.py sizes ") and "(budget 10,000): over" in helped, helped
elif part == "broken":
    want = {"json": "not valid JSON (",
            "path": "part fit: path 'experience[.achievements' cannot be read: [] or [key=value] is expected at "
                    "character 11",
            "pattern": "drop_key_patterns: 'typed(' is no regular expression (",
            "long-pattern": "drop_key_patterns: a pattern over 100 characters",
            "person": "part fit: person may hold only languages, location, nationality, work_authorisation: not "
                      "birth_date",
            "profile-path": "part letter: path 'private.old': private is the profile's, never a path of a part",
            "extra": "part screen: extra may hold only form_answers, never_claim: not employment",
            "version": "its version is not 1, the one this plugin reads",
            "key": KEY_FAULT}
    for kind, words in want.items():
        why = fault(f"broken-{kind}", "h61b")
        assert why.startswith(words), (kind, why)
    # A pattern over 100 characters is the file's fault, and the line does not repeat it; one of 100 is read.
    assert fault("broken-long-pattern", "h61b") == want["long-pattern"]
    sys.path.insert(0, f"{plugin}/scripts")
    import careerlib
    assert careerlib.checked("made-up.json", {"drop_key_patterns": ["a" * 100]})["patterns"][0].pattern == "a" * 100
    # The same line from sizes, from the setup check (a FAIL) and from the workflow's arguments (nothing written).
    assert fault("broken-sizes", "h61b") == want["key"]
    setup = [x for x in out("broken-setup").splitlines() if "areer part" in x]
    assert len(setup) == 1 and setup[0].startswith("FAIL  Career parts file - ") and setup[0].endswith(want["key"]), \
        setup
    args = err("broken-args")
    assert args[0].startswith("career_view.py parts failed: ") and args[0].endswith(want["key"]), args
    assert args[1:] == ["exit=1"] and not os.path.exists(f"{tmp}/r61b/args.json")
    # CAREER_PARTS: a file that is not there is a fault, never the defaults; the file it names is read.
    assert fault("at-missing", "h61c", "apply/my-parts.json") == "no such file (CAREER_PARTS in job-search.env)"
    assert view("at-fit") == {**about("fit"), "languages": R["languages"], "person": person(FOUR)}, view("at-fit")
    # get and answer as before: never person, private or contacts.
    for name, key in (("def-get", "person.phone"), ("def-get-private", "private.old")):
        assert err(name) == [f"{key}: the person's own facts are in their profile: profilelib.py get <key>",
                             "exit=1"], err(name)
        assert out(name) == ""
    assert out("def-answer") == "1 month\n"
elif part == "setup":
    parts = lambda name: [x for x in out(name).splitlines() if "career part" in x.lower()]  # noqa: E731
    # No file of the person's: an OK line a part, shown with --all only; no budget, no warning.
    assert parts("def-setup") == [f"OK    career part {name} - {size(f'def-{name}'):,} characters" for name in SIX], \
        parts("def-setup")
    # Over its budget: a WARN that names both numbers and the file to change; within it: OK with the budget.
    own = parts("own-setup")
    assert own[0] == f"OK    career part screen - {size('own-screen'):,} characters, budget 8,000", own
    assert own[1] == (f"WARN  career part fit - {size('own-fit'):,} characters, budget 100: narrow its paths or drop "
                      "keys in the person's career-parts.json (career_view.py --help)"), own
    assert len(own) == 7 and all(x.startswith("OK    career part ") for x in own[2:]), own
    # Over 90,000 characters, budget or none: a WARN; without --all only the WARN lines are printed.
    big = parts("big-setup")
    assert len(big) == 3 and big[0] == own[1], big
    for line, name in zip(big[1:], ("facts", "review")):
        assert re.fullmatch(rf"WARN  career part {name} - 10\d,\d{{3}} characters, over 90,000, more than one Read "
                            r"returns: narrow its paths or drop keys in the person's career-parts\.json "
                            r"\(career_view\.py --help\)", line), line
    assert not any(v in x for x in own + big for v in VALUES + NEVER_SHOWN)
    # The parts file is checked whether or not the master record can be read: its fault is named beside the
    # record's own FAIL, for a file that cannot be used and for a CAREER_PARTS that names no file.
    lost = out("broken-setup-norecord").splitlines()
    assert any(x.startswith("FAIL  Master record - missing: ") for x in lost), lost
    named = parts("broken-setup-norecord")
    assert named == parts("broken-setup") and len(named) == 1 and named[0].endswith(KEY_FAULT), named
    assert named[0].startswith("FAIL  Career parts file - "), named
    missing = parts("at-missing-setup")
    assert len(missing) == 1 and missing[0].startswith("FAIL  Career parts file - "), missing
    assert slash(missing[0]).endswith("/h61c/apply/my-parts.json: no such file (CAREER_PARTS in job-search.env)")
    assert not any(x.startswith("FAIL  Master record") for x in out("at-missing-setup").splitlines())
    gone = out("at-missing-setup-norecord").splitlines()
    assert any(x.startswith("FAIL  Master record - not valid JSON: ") for x in gone), gone
    assert parts("at-missing-setup-norecord") == missing
    for name in ("broken-setup-norecord", "at-missing-setup", "at-missing-setup-norecord"):
        assert "Traceback" not in out(name) + "".join(err(name)) and err(name)[-1] == "exit=1", err(name)
elif part == "args":
    said = err("args")
    assert said == ["exit=0"], said
    A = json.load(open(f"{tmp}/r61/args.json", encoding="utf-8"))
    # Every argument of before, and the three new ones; each names its part's file beside args.json.
    for key in ("person", "masterRecord", "envFile", "scripts", "python", "searchFile", "outDir", "bodiesDir",
                "lettersDir", "tag", "screenRecord", "factsRecord", "fitRecord", "rulesFile", "employerRules", "known",
                "cvs", "order", "models", "draftAnswers", "companies"):
        assert key in A, key
    for name in SIX:
        assert A[name + "Record"] == f"{A['outDir']}/{name}.json", A[name + "Record"]
        # The file is what career_view.py <part> prints.
        assert open(f"{tmp}/r61/{name}.json", encoding="utf-8").read() + "\n" == out(f"def-{name}"), name
    assert os.path.samefile(A["outDir"], f"{tmp}/r61") and A["person"] == "Jane Doe" and A["tag"] == "t61"
    # Each posting's saved text by job id, only where one was saved; none on a list run.
    acme = A["companies"][0]
    assert [c["name"] for c in A["companies"]] == ["Acme"] and list(acme["text_files"]) == ["P1"], acme
    assert os.path.samefile(acme["text_files"]["P1"], f"{tmp}/h61/apply/postings/P1.md")
    listed = json.load(open(f"{tmp}/r61l/args.json", encoding="utf-8"))
    assert listed["apply"] == "list" and "text_files" not in listed["companies"][0], listed["companies"]
    assert all(name + "Record" in listed for name in SIX)
    # The workflow's text names the three, each with the facts part behind it.
    script = read("workflows/screen-and-prepare.js")
    for name in ("form", "letter", "review"):
        assert f"factsOf(A.{name}Record, '{name}')" in script, name
    assert "${record || FACTS_RECORD}" in script and "the text file first; WebFetch only when it has none" in script
    assert "WebFetch only, to read a posting" not in script
    assert "A.draftAnswers ? REVIEW_FACTS : factsOf(A.letterRecord, 'letter')" in script
    # No readable profile: said once on stderr, in the words career_view.py facts prints; the six files are written.
    none = err("args-noprofile")
    assert none == [err("bare-facts")[0], "exit=0"], none
    assert none[0].startswith("No readable profile: the facts view has no person facts. "), none
    assert all(os.path.isfile(f"{tmp}/r61n/{name}.json") for name in SIX + ("args",)), os.listdir(f"{tmp}/r61n")
    assert open(f"{tmp}/r61n/facts.json", encoding="utf-8").read() + "\n" == out("bare-facts")
    # A part's file that cannot be written (a folder is in its place): one line with the file's name alone, exit 1,
    # no traceback, no arguments written.
    stuck = err("args-unwritable")
    assert out("args-unwritable") == "" and len(stuck) == 2 and stuck[1] == "exit=1", (out("args-unwritable"), stuck)
    assert re.fullmatch(r"form\.json: cannot be written \((PermissionError|IsADirectoryError)\)", stuck[0]), stuck
    assert not os.path.exists(f"{tmp}/r61w/args.json") and os.path.isfile(f"{tmp}/r61w/fit.json")
elif part == "prompts":
    A = json.load(open(f"{tmp}/r61/args.json", encoding="utf-8"))
    assert A["draftAnswers"] is True  # the made-up profile sets draft_answers
    got = {}
    for mode in ("new", "nodraft", "old", "old-nodraft"):
        assert os.path.isfile(f"{tmp}/n61-prompts-{mode}.json"), open(f"{tmp}/n61-node-{mode}.out").read()[:600]
        got[mode] = json.load(open(f"{tmp}/n61-prompts-{mode}.json", encoding="utf-8"))
    new, old = got["new"], got["old"]
    HELD = {
        "person": "person (name, contact, nationality, languages, location, work authorisation, links)",
        "employment": "employment (the true dates of each job)",
        "profile": "profile (how the CV presents Jane Doe, availability)",
        "experience": "experience (the CV's own wording and dates)",
        "skills": "skills", "education": "education (an unfinished degree stays unfinished)", "languages": "languages",
        "places": "preferences.locations and preferences.work_modes (where Jane Doe will work)",
        "pay": "preferences.pay (PRIVATE: use it only for a salary or rate field, never in a letter)",
        "answers": "form_answers (answers Jane Doe has given)", "cv_rules": "cv_rules"}
    LAST = ', and every list of things never to claim (such as never_claim) or claims marked "pending" (never used).'
    # The never-invent and guarded-items sentences, word for word as before 0.61.0.
    NEVER = ("Never invent experience, numbers, skills or answers. Anything the record does not answer truthfully "
             "goes into needs. Never answer an ID number. Guarded items: date of birth (birth_date), street address "
             "(address), references, criminal record (criminal_record), relatives at the company (relatives), "
             'health. One that form_facts names gets the answer "from the profile" and no value (the session that '
             "fills the form types Jane Doe's own); every other one goes into needs.")

    def facts(record, keys):
        held = ", ".join(HELD[k] for k in keys)
        return f"JANE DOE'S FACTS: read {record} (JSON): {held}{LAST}\n{NEVER}\n"


    whole = list(HELD)
    form = ("form", [k for k in HELD if k not in ("experience", "cv_rules")])
    # Each step reads its own part and lists what that part holds; no other part's file is in its prompt. The write
    # step also drafts free-text answers when draftAnswers is on: it then reads the review part, which holds the
    # form answers; with it off, the letter part, which holds none.
    reads = {"new": {"prep-jobs": form, "write-jobs": ("review", whole), "review-jobs": ("review", whole)},
             "nodraft": {"prep-jobs": form, "write-jobs": ("letter", [k for k in HELD if k != "answers"]),
                         "review-jobs": ("review", whole)}}
    for mode, steps in reads.items():
        for kind, (name, keys) in steps.items():
            prompt = got[mode][kind]
            assert facts(A[name + "Record"], keys) in prompt, (mode, kind, prompt[:700])
            assert not any(A[other + "Record"] in prompt for other in SIX if other != name), (mode, kind)
            assert prompt.count(NEVER) == 1, (mode, kind)
    assert "Write the cover letters and the free-text answers of Jane Doe's applications" in new["write-jobs"]
    assert "Write the cover letters of Jane Doe's applications" in got["nodraft"]["write-jobs"]
    # A call of before 0.61.0 passes none of the three: the facts part, listed as it was, drafts on or off.
    for mode in ("old", "old-nodraft"):
        for kind in ("prep-jobs", "write-jobs", "review-jobs"):
            prompt = got[mode][kind]
            assert facts(A["factsRecord"], whole) in prompt and prompt.count(NEVER) == 1, (mode, kind, prompt[:700])
    write = new["write-jobs"]
    assert "No browser, NO WebSearch. To read a posting: the text file first; WebFetch only when it has none." in write
    # The writer gets the letter jobs alone: each one's saved text file, and the must-haves and gaps the fit check
    # read. A pay_below gap is left out: its words hold a pay figure, and none reaches the writer's prompt.
    letter_jobs = lambda prompt: json.loads(prompt[prompt.index("LETTER JOBS ("):].split("): ", 1)[1])  # noqa: E731
    gap = {"kind": "stack", "what": "no Kubernetes in production", "closest": "Docker at Acme"}
    assert letter_jobs(write) == [
        {"id": "P1", "text_file": A["companies"][0]["text_files"]["P1"], "must_haves": ["5 years of Java"],
         "gaps": [gap]},
        {"id": "P3", "text_file": "", "must_haves": ["5 years of Java"], "gaps": []}], letter_jobs(write)
    assert "Cover letter, only for the jobs P1, P3 " in write and "LETTER JOBS below" in write
    assert [(j["id"], j["text_file"]) for j in letter_jobs(old["write-jobs"])] == [("P1", ""), ("P3", "")]
    for mode, prompts in got.items():
        assert "55000" not in prompts["write-jobs"] and "pay_below" not in prompts["write-jobs"], mode
        assert "LETTER JOBS" not in prompts["prep-jobs"] and "LETTER JOBS" not in prompts["review-jobs"], mode
    # letterJobs alone, on gaps no fit check should return (null, a text, a gaps that is no list): no crash, the
    # gap that is one stays, the pay gap and its figure do not.
    assert letter_jobs(new["odd"]) == [
        {"id": "P1", "text_file": "", "must_haves": ["5 years of Java"],
         "gaps": [{"kind": "stack", "what": "no Kafka"}]},
        {"id": "P3", "text_file": "", "must_haves": ["5 years of Java"], "gaps": []}], new["odd"]
    assert "55000" not in new["odd"]
elif part == "text":
    write = flat(read("skills/write/SKILL.md"))
    assert "`career_view.py letter --out <file>` (a file in the session's scratchpad), read once" in write
    assert "career_view.py facts" not in write, "skills/write: the facts part"
    tools = flat(read("RULES/tools.md"))
    for words in ("- `career_view.py`: one part of the master record (screen, fit, facts; form, letter and review for "
                  "those steps)", "sizes: each part against its budget, no value. Example: `fit 32,619 characters "
                  "(budget 10,000): over`", "- The parts file: `templates/career-parts.json`",
                  "the person's `career-parts.json` beside the master record (or `CAREER_PARTS`)",
                  "`careerlib.py` (the master record's parts)"):
        assert words in tools, words
    template = read("templates/job-search.env.template").splitlines()
    assert "CAREER_PARTS=" in template, "the env template declares CAREER_PARTS"
    # The defaults name the six parts, none with a budget, and drop nothing.
    defaults = json.loads(read("templates/career-parts.json"))
    assert list(defaults["parts"]) == list(SIX) and defaults["version"] == 1
    assert defaults["drop_keys"] == defaults["drop_key_patterns"] == []
    assert all(p["budget"] is None for p in defaults["parts"].values())
    helped = read("scripts/career_view.py")
    for words in ("career_view.py form [--out <file>]", "career_view.py letter [--out <file>]",
                  "career_view.py review [--out <file>]", "experience[].achievements[]{id,text,status}",
                  "decisions[scope=employer]", "drop_key_patterns"):
        assert words in helped, words
    # facts is said for what it is now; a pattern meets key names only, in the help and in the module's own text.
    helped = flat(helped)
    assert "facts [--out <file>] the whole of what a text may use: " in helped, "the facts line"
    assert "A call written before 0.61.0 reads it, and the review part starts from it; the workflow's steps read " \
        "form, letter and review." in helped, "the facts line: who reads it"
    assert "what a letter or a form may use" not in helped
    for words in ("what the workflow's form step reads", "what the workflow's write step reads for letters",
                  "what the workflow's review step reads, and its write step when that also drafts free-text answers",
                  "A pattern is at most 100 characters and is matched against key names only, never against a value"):
        assert words in helped, words
    assert "at most 100 characters, compiled once when the file is loaded and matched against key names only, never " \
        "against a value" in flat(read("scripts/careerlib.py"))
    script = read("workflows/screen-and-prepare.js")
    assert "formRecord, letterRecord, reviewRecord" in script and "companies[].text_files" in script
    # This release's version or a later one: a check that pins the version breaks at every release.
    assert tuple(int(n) for n in json.loads(read(".claude-plugin/plugin.json"))["version"].split(".")) >= (0, 61, 0)
else:
    sys.exit(f"no part {part}")
PYEOF
t61() { "$PY" -I "$T/t61.py" "$1" "$T" "$S/.."; }
check "career parts 0.61.0: with no file of the person's, screen, fit and facts print what they printed, to the byte" \
    t61 old
check "career parts 0.61.0: form, letter and review by default; no pending item, no guarded or private value" t61 new
check "career parts 0.61.0: the person's file: [], [key=value] and {a,b}; a field not given; a new part; no part" \
    t61 paths
check "career parts 0.61.0: a key dropped by name at depth 3 and one by pattern, in every part" t61 drop
check "career parts 0.61.0: with the person's file a pending item is in no part, an answer its answer and date" \
    t61 pending
check "career_view sizes 0.61.0: one line a part, over or ok by its budget, no value of the record or the profile" \
    t61 sizes
check "career parts 0.61.0: a file that cannot be used is one line and exit 1; CAREER_PARTS; get and answer as before" \
    t61 broken
check "check_setup 0.61.0: a part over its budget or 90,000 characters warns; the parts file's fault, record or none" \
    t61 setup
check "workflow_args 0.61.0: six parts, three new arguments; no profile said once; an unwritable file is one line" \
    t61 args
if [ -n "$NODE61" ]; then
    check "workflow 0.61.0: each prompt reads its part, the writer the review part for drafts; no pay gap; old calls" \
        t61 prompts
else
    echo "SKIP workflow prompts 0.61.0: no node"
fi
check "0.61.0 text: the write skill, the tools rule, the env template, the defaults and the script's help" t61 text
# --- 0.62.0 (the plan's commit 10): the fit check: saved forms, a second prompt, short answers for skips ---
# h62: fetch_jd.py --posting, the web replaced by a stub; h62c: the collector on a made-up Greenhouse board (--from),
# then the workflow's arguments with no variant, on a list run and with a variant whose fit step names "v2"; h62b:
# variants that name a prompt nobody builds; h62s: a tracker of employers for track.py sync.
for h62 in h62 h62c h62b h62s; do mkhome "$T/$h62" flat; done
cat >"$T/f62.py" <<'PYEOF'
import hashlib
import html
import json
import os
import sys

# A made-up Greenhouse job's questions, as the board's API gives them with ?questions=true: a text field, the CV, a
# cover letter, an essay, a select, a multi-select, another file field, a hidden field, a statement to tick and a
# field of a type the script does not list.
QUESTIONS = [
    {"required": True, "label": "First Name", "fields": [{"name": "first_name", "type": "input_text"}]},
    {"required": True, "label": "Resume/CV", "fields": [{"name": "resume", "type": "input_file"},
                                                         {"name": "resume_text", "type": "textarea"}]},
    {"required": False, "label": "Cover Letter", "fields": [{"name": "cover_letter", "type": "input_file"},
                                                             {"name": "cover_letter_text", "type": "textarea"}]},
    {"required": True, "label": "Why  do you want to work at Acme?",
     "fields": [{"name": "question_1", "type": "textarea"}]},
    {"required": True, "label": "Do you need a visa?",
     "fields": [{"name": "question_2", "type": "multi_value_single_select",
                 "values": [{"value": 1, "label": "Yes"}, {"value": 0, "label": "No"}]}]},
    {"required": False, "label": "Which languages do you speak?",
     "fields": [{"name": "question_3[]", "type": "multi_value_multi_select",
                 "values": [{"value": 11, "label": "English"}, {"value": 12, "label": "Italian"}]}]},
    {"required": False, "label": "Additional documents", "fields": [{"name": "question_4", "type": "input_file"}]},
    {"required": False, "label": "Source", "fields": [{"name": "question_5", "type": "input_hidden"}]},
    {"required": True, "label": "I confirm the statements above are true",
     "fields": [{"name": "question_6", "type": "multi_value_single_select",
                 "values": [{"value": 1, "label": "I confirm"}]}]},
    {"required": False, "label": "Earliest start", "fields": [{"name": "question_7", "type": "input_made_up"}]},
]
# What the saved form holds of them: the form's own words, no answer.
FORM = {"open": "yes", "letter_field": "yes", "questions": [
    {"question": "First Name", "kind": "fact", "options": []},
    {"question": "Resume/CV", "kind": "fact", "options": []},
    {"question": "Why do you want to work at Acme?", "kind": "free_text", "options": []},
    {"question": "Do you need a visa?", "kind": "select", "options": ["Yes", "No"]},
    {"question": "Which languages do you speak?", "kind": "select", "options": ["English", "Italian"]},
    {"question": "Additional documents (file upload)", "kind": "fact", "options": []},
    {"question": "I confirm the statements above are true", "kind": "select", "options": ["I confirm"]},
    {"question": "Earliest start", "kind": "fact", "options": []},
]}
STALE = {"open": "yes", "letter_field": "no",
         "questions": [{"question": "A form of an earlier run", "kind": "fact", "options": []}]}
LONG = "Build the payments platform with the team in Rome. " * 12
link = lambda n: f"https://boards.greenhouse.io/acme/jobs/{n}"  # noqa: E731
pid = lambda n: "P" + hashlib.sha1(link(n).encode("utf-8")).hexdigest()[:8]  # noqa: E731
V2 = {"fit": {"model": "sonnet", "effort": "low", "prompt": "v2"}}
VARIANTS = {"v2": V2, "value": {"fit": {"model": "sonnet", "prompt": "v3"}},
            "step": {"fit": {"model": "sonnet"}, "writer": {"model": "sonnet", "prompt": "v2"}},
            "v1": {"fit": {"prompt": "v1"}}}


def fit_job(i, **more):
    return dict({"id": i, "title": "Engineer " + i, "apply_url": "https://example.com/" + i.lower(), "open": "yes",
                 "action": "apply", "reason": "fits", "platform": "Greenhouse", "variant": "Backend", "salary": 0,
                 "letter_field": "unknown", "must_haves": ["5 years of Java"], "hires_in": [], "read": "full",
                 "gaps": []}, **more)


HARD = [{"kind": "hard", "what": "on-site in Oslo"}]
REQS = [{"text": "Java", "place": "must", "level": "hands_on"}]
GO = "Senior Golang Engineer"  # a title that names only another language, for a record of Java
# One employer's fit result. No job holds questions but S4, a result of the first prompt.
# Answered short, with no requirements: S1 a hard gap, S5 a closed posting. S2: a hard gap the fit check left as
# "apply", with no requirements. With requirements: S3 a fit, S4 a stack gap, S6 a posting not read in full, S7 a
# domain gap with no adjacent fact, S8 nothing checked (an empty list, no must-haves), S12 a title technology the
# record lacks. To apply to, with no requirements list: S9 (its title names only another language), S10 (no
# must-haves either), S11 (null in the list's place, a soft gap).
FIT_JOBS = [
    fit_job("S1", open="check in browser", action="skip", reason="on-site in Oslo", platform="", variant="",
            gaps=HARD),
    fit_job("S2", gaps=HARD),
    fit_job("S3", requirements=REQS),
    fit_job("S4", letter_field="no", questions=[{"question": "Notice period", "kind": "fact"}],
            requirements=REQS + [{"text": "Kotlin", "place": "must", "level": "absent"}],
            gaps=[{"kind": "stack", "what": "Kotlin"}]),
    fit_job("S5", open="no", action="skip", reason="the posting is closed", must_haves=[]),
    fit_job("S6", read="summary", requirements=REQS),
    fit_job("S7", requirements=REQS, gaps=[{"kind": "domain", "what": "payments", "closest": "none"}]),
    fit_job("S8", must_haves=[], requirements=[]),
    fit_job("S9", title=GO, must_haves=["5 years of Go"]),
    fit_job("S10", must_haves=[]),
    fit_job("S11", requirements=None, gaps=[{"kind": "stack", "what": "Kotlin"}]),
    fit_job("S12", title=GO, must_haves=["5 years of Go"],
            requirements=[{"text": "Golang", "place": "title", "level": "absent"}]),
]


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def main(mode, home, *more):
    if mode == "tracker":  # four found jobs: two Greenhouse links, one on an EU board, one on another site
        links = {"G1": link(101), "G2": link(102), "G3": "https://job-boards.eu.greenhouse.io/acme/jobs/103",
                 "G4": "https://example.com/jobs/4"}
        write(f"{home}/apply/targets.json", {"jobs": [
            {"id": i, "company": "Acme", "title": "Backend Engineer", "url": url, "status": "found", "note": ""}
            for i, url in links.items()]})
    elif mode == "board":  # the board's list, each posting's own answer, and a form file of an earlier run
        src, round_ = more
        posting = lambda n, title, text: {  # noqa: E731
            "title": title, "location": {"name": "Rome, Italy"}, "absolute_url": link(n),
            "first_published": "2026-11-20T08:00:00Z", "content": html.escape("<p>" + text + "</p>")}
        own = {"location": {"name": "Rome, Italy"}, "content": html.escape("<p>" + LONG + "</p>")}
        asked = dict(own, questions=QUESTIONS)
        write(f"{src}/greenhouse-acme.json", {"jobs": [
            posting(101, "Senior Engineer", LONG), posting(102, "Platform Engineer", LONG),
            posting(103, "Data Engineer", LONG), posting(104, "Cloud Engineer", "short")]})
        if round_ == "first":
            # 101: its answer holds the questions; 102: it holds none; 103: no answer (the call fails), and a
            # form file of an earlier run; 104: the questions, and no text in the board's list.
            write(f"{src}/greenhouse-job-101.json", asked)
            write(f"{src}/greenhouse-job-102.json", own)
            write(f"{src}/greenhouse-job-104.json", asked)
            write(f"{home}/apply/postings/{pid(103)}.questions.json", STALE)
        else:  # the next run: 101 answers no more, 102 now holds the questions
            os.remove(f"{src}/greenhouse-job-101.json")
            write(f"{src}/greenhouse-job-102.json", asked)
    elif mode == "variants":
        write(f"{home}/apply/variants.json", {"on": True, "rotation": ["a"], "variants": {"a": VARIANTS[more[0]]}})
    elif mode == "sync":  # one employer's eight found jobs, the run's journal, and the same jobs for the grade
        tmp = more[0]
        write(f"{home}/apply/targets.json", {"companies": [{"name": "Acme", "verdict": "allow", "jobs": [
            {"id": j["id"], "title": j["title"], "url": j["apply_url"], "status": "found", "outcome": ""}
            for j in FIT_JOBS]}]})
        rows = [{"type": "started", "agentId": "f1", "label": "prep-fit:Acme"},
                {"type": "result", "agentId": "f1", "result": {"company": "Acme", "jobs": FIT_JOBS}}]
        write(f"{tmp}/j62.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        write(f"{tmp}/g62.json", {"jobs": FIT_JOBS})
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f62() { "$PY" -I "$T/f62.py" "$@"; }
# run62 <name> <command ...>: the command's stdout in n62-<name>.out; its stderr, then its exit code, in
# n62-<name>.err.
run62() { name62=$1; shift; "$@" >"$T/n62-$name62.out" 2>"$T/n62-$name62.err"; echo "exit=$?" >>"$T/n62-$name62.err"; }
c62() { "$PY" -I "$S/collect_postings.py" --list "$@" --env "$ENVF"; }
v62() { "$PY" -I "$S/variants.py" "$@" --env "$ENVF"; }
w62() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" "$@" --env "$ENVF"; }
use "$T/h62"
f62 tracker "$H"
H62=$H
# The collector: the board's list gives each posting's text; the posting's own answer, read for the location check,
# gives its form. No call leaves the computer: every answer is a file of r62-src.
use "$T/h62c"
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
mkdir -p "$T/r62d" "$T/r62l" "$T/r62v"
f62 board "$H" "$T/r62-src" first
run62 collect c62 --since 2026-11-01 --from "$T/r62-src" --out "$T/r62d/search.json" --add
f62 board "$H" "$T/r62-src" again
run62 collect-again c62 --since 2026-11-01 --from "$T/r62-src" --out "$T/r62-again.json"
# The workflow's arguments from the first run's postings: no variant, a list run, then a variant that names "v2".
cp "$T/r62d/search.json" "$T/r62l/search.json"
cp "$T/r62d/search.json" "$T/r62v/search.json"
echo "made-up clues" >"$H/apply/fit-clues.md"
run62 models-none v62 models
run62 args w62 --search "$T/r62d/search.json" --tag t62
run62 args-list w62 --search "$T/r62l/search.json" --list
f62 variants "$H" v2
run62 current v62 current
run62 models-v2 v62 models
run62 args-v2 w62 --search "$T/r62v/search.json" --tag t62
# A prompt nobody builds, a prompt on another step, and "v1" by name.
use "$T/h62b"
for k62 in value step v1; do
    f62 variants "$H" "$k62"
    run62 "models-$k62" v62 models
done
f62 variants "$H" value
run62 args-wrong w62 --screen "Acme" --out "$T/r62b"
use "$T/h62s"
f62 sync "$H" "$T"
run62 sync track sync "$T/j62.jsonl"
if command -v node >/dev/null 2>&1; then
    # The workflow as it is, run with an agent that answers at once (as the 0.61.0 check runs it): the prompt and the
    # options each step got. Its arguments are made up and fixed, so the fit prompt they build is one fixed text.
    cat >"$T/p62.js" <<'EOF'
const fs = require('fs')
const [file, outFile, gradeFile, argsFile, argsFileV2] = process.argv.slice(2)
const BASE = { masterRecord: 'C:/made-up/career.json', searchFile: 'C:/made-up/run/search.json',
  outDir: 'C:/made-up/run', scripts: 'C:/made-up/scripts', python: 'python', envFile: 'C:/made-up/job-search.env',
  bodiesDir: 'C:/made-up/bodies', lettersDir: 'C:/made-up/letters', tag: 't62' }
const FULL = { ...BASE, person: 'Jane Doe', fitRecord: 'C:/made-up/run/fit.json',
  factsRecord: 'C:/made-up/run/facts.json', fitClues: 'C:/made-up/fit-clues.md', letters: 'always',
  cvs: [{ variant: 'Backend', file: 'C:/made-up/cv-backend.pdf', use: 'backend and platform roles' },
    { variant: 'Lead', file: 'C:/made-up/cv-lead.pdf', use: '' }],
  fit: { weights: { title: 4, must_years: 3, must: 2, nice: 1 }, grades: { high: 80, normal: 65, long_shot: 50 },
    channel_notes: { 'a job board': 'few replies' }, languages: { Java: ['java', 'i'], Go: ['golang', 'i'] },
    platforms: { Android: ['android', 'i'] }, work_languages: ['Java'] },
  companies: [{ name: 'Acme', jobs_file: 'C:/made-up/run/jobs/Acme.json', applied_jobs: ['Backend Engineer'],
    text_files: { P1: 'C:/made-up/postings/P1.md' },
    questions_files: { P1: 'C:/made-up/postings/P1.questions.json' } }] }
const BARE = { ...BASE, companies: [{ name: 'Beta Ltd' }] }
const V2 = { fit: { model: 'sonnet', effort: 'low', prompt: 'v2' } }
// The optional parts of the first fit prompt, each reached by a case whose prompt is pinned (t62.py, V1):
//   the person's name: given (full), not given (bare)
//   the jobs: the employer's own file (full), its entry in the search file (bare)
//   the record part: fitRecord (full), factsRecord when no fitRecord is passed (facts), masterRecord (bare)
//   applied jobs: one (full), two, joined (more), none (bare)
//   the CV list: one with its use and one without (full), none (bare)
//   the clues file: given (full), not given (more, bare)
//   work languages: one (full), two and a platform, joined (more), none (bare)
//   channel notes: one (full), two, joined (more), none (bare)
//   LETTERS: always (full), asked (asked, more), never (never: the words of asked), not given (bare)
const { fitRecord, ...NO_FIT_RECORD } = FULL
const MORE = { ...FULL, letters: 'asked', fitClues: undefined,
  fit: { ...FULL.fit, channel_notes: { 'a job board': 'few replies', 'a company page': 'more replies' },
    languages: { Java: ['java', 'i'], Kotlin: ['kotlin', 'i'], Go: ['golang', 'i'] },
    work_languages: ['Java', 'Kotlin', 'Android'] },
  companies: [{ ...FULL.companies[0], applied_jobs: ['Backend Engineer', 'Platform Engineer'] }] }
const REQS = [{ text: 'Java', place: 'must', level: 'hands_on' }]
const job = (id, more) => ({ id, title: 'Engineer ' + id, apply_url: 'https://example.com/' + id, open: 'yes',
  action: 'apply', reason: 'fits', platform: 'Greenhouse', variant: 'Backend', salary: 0, letter_field: 'unknown',
  must_haves: ['5 years of Java'], hires_in: [], read: 'full', requirements: REQS, gaps: [], ...more })
const ASKED = [{ question: 'Notice period', kind: 'fact' }]
// Every job to apply to holds its requirements. L1: nothing of the form read; L2: questions read, the letter field
// not; L3: a form with no letter field; L4: a letter field; L5: no letter_field at all; L6: a hard gap, answered
// short; L7: a closed posting, answered short. Nothing of the form read, as L1, but: L8 an Easy Apply job; L9 a
// posting not checked open; L10 no apply link; L11 Easy Apply in other letters; L12 a JOIN job, its site's name as
// the platform.
const SHORT = { requirements: undefined }
const FIT = { company: 'Acme', jobs: [
  job('L1', {}), job('L2', { questions: ASKED }), job('L3', { letter_field: 'no', questions: [] }),
  job('L4', { letter_field: 'yes', questions: ASKED }), job('L5', { letter_field: undefined, questions: [] }),
  job('L6', { ...SHORT, action: 'skip', reason: 'on-site in Oslo', gaps: [{ kind: 'hard', what: 'on-site in Oslo' }] }),
  job('L7', { ...SHORT, open: 'no', action: 'skip', reason: 'the posting is closed', must_haves: [] }),
  job('L8', { platform: 'LinkedIn Easy Apply' }), job('L9', { open: 'check in browser' }),
  job('L10', { apply_url: '' }), job('L11', { platform: 'Linkedin easy apply' }), job('L12', { platform: 'JOIN' })] }
// A fit result of the second prompt whose jobs to apply to name only another language in the title. T1: no
// requirements at all; T2: the title's requirement, absent from the record; T3: a Java job, to tell the three apart.
const GO = { title: 'Senior Golang Engineer', must_haves: ['5 years of Go'] }
const TITLES = { company: 'Acme', jobs: [job('T1', { ...GO, ...SHORT }),
  job('T2', { ...GO, requirements: [{ text: 'Golang', place: 'title', level: 'absent' }] }), job('T3', {})] }
// The cases that go on past the fit check, each with the fit result it answers; every other case stops there.
const ANSWERS = { always: FIT, asked: FIT, never: FIT, 'always-v2': FIT, titles: TITLES, 'titles-v2': TITLES }
// No fit settings: the other-language rule of the settings is off, so only the requirements can tell on a title.
const NO_SETTINGS = { ...FULL, fit: undefined }
const CASES = {
  full: FULL, bare: BARE, facts: NO_FIT_RECORD, more: MORE,
  'full-model': { ...FULL, models: { fit: { model: 'haiku', effort: 'low' } } },
  'full-v1': { ...FULL, models: { fit: { prompt: 'v1' } } },
  'full-odd': { ...FULL, models: { fit: { prompt: 'V2' } } },
  'full-v2': { ...FULL, models: V2 },
  'bare-v2': { ...BARE, models: V2 },
  'asked-v2': { ...FULL, letters: 'asked', models: V2 },
  always: FULL, asked: { ...FULL, letters: 'asked' }, never: { ...FULL, letters: 'never' },
  'always-v2': { ...FULL, models: V2 },
  titles: NO_SETTINGS, 'titles-v2': { ...NO_SETTINGS, models: V2 },
  // The arguments workflow_args.py wrote: with no variant, and with the variant whose fit step names "v2".
  args: JSON.parse(fs.readFileSync(argsFile, 'utf8')),
  'args-v2': JSON.parse(fs.readFileSync(argsFileV2, 'utf8')),
}
const pipeline = async (items, ...stages) => {
  const out = []
  for (const item of items) {
    let r = item
    for (const stage of stages) r = await stage(r)
    out.push(r)
  }
  return out
}
// The script has a top-level return: it runs as the body of an async function, its export line a plain const.
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const body = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
const run = async (name, args) => {
  const seen = { prompts: {}, labels: {}, fit: null }
  const agent = async (prompt, opts) => {
    const [kind, employer] = String(opts.label).split(':')
    seen.prompts[kind] = prompt
    seen.labels[opts.label] = prompt
    if (kind === 'prep-fit') {
      const { label, phase, schema, ...options } = opts
      seen.fit = { options, required: schema.properties.jobs.items.required, schema: JSON.stringify(schema) }
      return ANSWERS[name] || { company: employer, jobs: [] }
    }
    if (kind === 'prep-jobs') return prompt // the form step's reply names the file it wrote: the prompt holds it
    if (kind === 'write-jobs') return { file: '', letters: 1, free_text: 0, notes: '' }
    return { file: '', jobs_checked: 1, fixes: [], open_issues: [] }
  }
  const script = new AsyncFunction('args', 'agent', 'pipeline', body)
  seen.result = await script(JSON.parse(JSON.stringify(args)), agent, pipeline)
  return seen
}
const main = async () => {
  const out = {}
  for (const [name, args] of Object.entries(CASES)) out[name] = await run(name, args)
  // The grade alone, on a fit result's jobs (the part of the script the 0.46.6 check takes).
  const part = body.slice(body.indexOf('const SOFT = '), body.indexOf('const CHANNEL_NOTES'))
  const graders = new Function('A', part + '; return [gradeOf, rawGrade]')
  const [gradeOf, rawGrade] = graders({ applyFits: 'normal', longShots: 0 })
  const jobs = JSON.parse(fs.readFileSync(gradeFile, 'utf8')).jobs
  out.grades = jobs.map(j => [j.id, ...gradeOf(j)].join(' | '))
  out.raw = jobs.map(j => rawGrade(j))
  fs.writeFileSync(outFile, JSON.stringify(out))
}
main().catch(e => { console.error(String((e && e.stack) || e)); process.exit(1) })
EOF
    node "$T/p62.js" "$S/../workflows/screen-and-prepare.js" "$T/n62-node.json" "$T/g62.json" "$T/r62d/args.json" \
        "$T/r62v/args.json" >"$T/n62-node.out" 2>&1
    NODE62=yes
else
    NODE62=
fi
cat >"$T/t62.py" <<'PYEOF'
import contextlib
import hashlib
import html
import io
import json
import os
import sys
import urllib.error

part, tmp, plugin, envf = sys.argv[1:5]
sys.path.insert(0, tmp)
sys.path.insert(0, f"{plugin}/scripts")
import f62  # noqa: E402  (the made-up form, board and fit result)

out = lambda name: open(f"{tmp}/n62-{name}.out", encoding="utf-8").read()  # noqa: E731
err = lambda name: open(f"{tmp}/n62-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
load = lambda path: json.load(open(path, encoding="utf-8"))  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
flat = lambda words: " ".join(words.split())  # noqa: E731
slash = lambda words: words.replace(chr(92), "/")  # noqa: E731
sha = lambda words: hashlib.sha256(words.encode("utf-8")).hexdigest()  # noqa: E731
P101, P102, P103, P104 = (f62.pid(n) for n in (101, 102, 103, 104))
# The fit prompt the workflow of 0.61.0 builds from p62.js's made-up arguments, as sha256. Computed once, by this
# same p62.js, from that release's script (git show ae3cbcd:plugins/cenk-jobs/workflows/screen-and-prepare.js, on a
# copy): the first prompt version must build the same text for ever. The five cases reach every optional part of
# the prompt (p62.js lists each part and its case): full: each part given once, LETTERS always; asked: the same
# with LETTERS asked; more: two of each list, no clues file; facts: no fitRecord; bare: only what the script needs.
V1 = {"full": "4577c8f1b7233f1fef6a431b837d44c70770b60a9a908bbbe24002ff76cc874a",
      "asked": "7be6ad548dd2ed8e473fc7bc21a08f046edc085d80f7c1ce38ae80c8d14e516f",
      "more": "753ea5da41054c29d09c5d92f097bb51d7d9fa23f1ab9b1e3f2fa1821bb04a68",
      "facts": "ed0b66a7c4488d1021693b11008913275ab2b94ec6f24cf86af18d6a25cb7982",
      "bare": "83ddde442174c13dc6c8f8edce8d9f8725b501f7e8b037681ec4708cb6bc70a7"}
# The schema 0.61.0 gives its fit call (JSON.stringify of it), as sha256, computed the same way.
V1_SCHEMA = "caee586003d9fb7e7ee5e5c421c5e63d27ce6ab2a8dc67f04f80246186c5c745"
KINDS = ("hard", "stack", "domain", "scope", "relocation", "seniority", "pay_below", "missing_must_have")
# What a job of the fit result must hold: 0.61.0's list for the first prompt, to the key and in its order; the
# second prompt's list is that one without requirements and questions.
REQUIRED = ("id", "title", "apply_url", "open", "action", "reason", "platform", "variant", "salary", "letter_field",
            "questions", "must_haves", "hires_in", "read", "requirements", "gaps")
LOOSE = ("requirements", "questions")
NO_REQS = "unread: no requirements returned; the next run checks it again"
ANOTHER_KIND = ("a role of another kind than the record's, judged by its must-haves and not by its title (a "
                '"Team Lead" whose must-haves are payments advisory and compliance, for an engineer' "'s record), ")
REFUSED = "only the fit step takes a prompt, v1 or v2"


def gap_rules(prompt):
    """[(kind, its rule's words)] of the first prompt version's gaps sentence, in its order."""
    head = "gaps: every gap, one per requirement that misses, of its most specific kind: "
    tail = "; a nice-to-have, plus or bonus item is never a gap; [] when none; "
    rest, found = prompt[prompt.index(head) + len(head):prompt.index(tail)], []
    for n, kind in enumerate(KINDS):
        assert rest.startswith(kind + " ("), (kind, rest[:60])
        if n + 1 < len(KINDS):
            cut = rest.index("), " + KINDS[n + 1] + " (")
            found.append((kind, rest[len(kind) + 2:cut]))
            rest = rest[cut + 3:]
        else:
            assert rest.endswith(")"), rest[-40:]
            found.append((kind, rest[len(kind) + 2:-1]))
    return found


if part == "form":
    import fetch_jd
    # The made-up answer gives the form: each kind, the options, the letter field; the form's own words only.
    made = fetch_jd.greenhouse_form({"title": "Backend Engineer", "questions": f62.QUESTIONS})
    assert made == f62.FORM, made
    assert set(made) == {"open", "letter_field", "questions"}
    assert all(set(q) == {"question", "kind", "options"} for q in made["questions"])
    assert {q["kind"] for q in made["questions"]} == {"fact", "select", "free_text"}
    plain = [q for q in f62.QUESTIONS if q["label"] != "Cover Letter"]
    assert fetch_jd.greenhouse_form({"questions": plain})["letter_field"] == "no"
    # A cover letter the employer asks as a question of its own is the letter field too, and no question.
    own = plain + [{"label": "Cover letter (optional)", "fields": [{"name": "question_9", "type": "textarea"}]}]
    named = fetch_jd.greenhouse_form({"questions": own})
    assert named["letter_field"] == "yes" and named["questions"] == f62.FORM["questions"], named
    # No questions in the answer, or none that is one: no form, never an empty one.
    for data in ({"title": "Backend Engineer"}, {"questions": []}, {"questions": "x"}, {"questions": [None, {}]},
                 [], None, {"questions": [{"label": "Cover Letter", "fields": [{"name": "cover_letter"}]}]}):
        assert fetch_jd.greenhouse_form(data) is None, data
    # A field in a shape nobody expects is a fact with no options, never a crash.
    odd = {"questions": [{"label": "Odd one", "fields": ["x", {"type": ["a list"], "values": {"a": 1}}]}]}
    assert fetch_jd.greenhouse_form(odd)["questions"] == [{"question": "Odd one", "kind": "fact", "options": []}]
    # By its label, only a file field or a textarea is the letter field. A select or a text field that mentions a
    # cover letter stays a question and sets no letter field; a file field of that label is the letter field.
    ask = lambda label, kind: {"label": label, "fields": [{  # noqa: E731
        "name": "question_8", "type": kind, "values": [{"value": 1, "label": "Yes"}, {"value": 0, "label": "No"}]}]}
    mentions = [ask("Did you attach a cover letter?", "multi_value_single_select"),
                ask("Link to your cover letter", "input_text")]
    asked = fetch_jd.greenhouse_form({"questions": plain + mentions})
    assert asked["letter_field"] == "no" and asked["questions"][-2:] == [
        {"question": "Did you attach a cover letter?", "kind": "select", "options": ["Yes", "No"]},
        {"question": "Link to your cover letter", "kind": "fact", "options": []}], asked
    filed = fetch_jd.greenhouse_form({"questions": plain + mentions + [ask("Cover Letter", "input_file")]})
    assert filed["letter_field"] == "yes" and filed["questions"] == asked["questions"], filed
    # The file is valid JSON whatever the form holds: every key, only its questions, no question, no key at all.
    folder = f"{tmp}/k62"
    os.makedirs(folder, exist_ok=True)
    only = {"questions": f62.FORM["questions"]}
    for name, found, want in (("whole", f62.FORM, f62.FORM), ("only", only, only),
                              ("none", {"open": "yes", "questions": []}, {"open": "yes", "questions": []}),
                              ("empty", {}, {"questions": []}),
                              ("odd", {"open": "yes", "questions": "x"}, {"open": "yes", "questions": []})):
        path = fetch_jd.save_form(folder, name, found)
        assert os.path.samefile(path, f"{folder}/{name}.questions.json") and load(path) == want, (name, load(path))
    # One question a line, between the line of the other keys and the closing line.
    lines = open(f"{folder}/only.questions.json", encoding="utf-8").read().split("\n")
    assert lines[0] == '{"questions": [' and lines[-2:] == ["]}", ""] and len(lines) == 11, lines
    assert all(json.loads(x.rstrip(",")) == q for x, q in zip(lines[1:9], f62.FORM["questions"]))
elif part == "fetch":
    import fetch_jd
    calls = []
    page = "<p>" + "We build payment systems in Rome. " * 12 + "</p>"

    def get(url, final=None):
        """The web, made up: Acme's Greenhouse board. Job 102's form is not answered; job 103 is on the EU board,
        which answers only on the EU API."""
        calls.append(url)
        if "/jobs/102?questions=true" in url or ("//boards-api.greenhouse.io/" in url and "/jobs/103" in url):
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        if "greenhouse.io" not in url:
            return page
        data = {"title": "Backend Engineer", "location": {"name": "Rome, Italy"}, "updated_at": "2026-11-20",
                "content": html.escape(page)}
        return json.dumps(dict(data, questions=f62.QUESTIONS) if url.endswith("?questions=true") else data)

    fetch_jd.get = get
    api, eu = "https://boards-api.greenhouse.io/v1/boards/acme/jobs/", "https://boards-api.eu.greenhouse.io"
    assert fetch_jd.form(f62.link(101)) == f62.FORM and calls == [api + "101?questions=true"], calls
    # An EU board: the EU API after the first one's refusal.
    del calls[:]
    assert fetch_jd.form("https://job-boards.eu.greenhouse.io/acme/jobs/103") == f62.FORM
    assert calls == [api + "103?questions=true", eu + "/v1/boards/acme/jobs/103?questions=true"], calls
    # A link of another site, or one that names no job: no form and no call.
    del calls[:]
    for url in ("https://example.com/jobs/4", "https://jobs.lever.co/acme/abc", "https://jobs.ashbyhq.com/acme/1-2",
                "https://boards.greenhouse.io/acme/jobs", "", None):
        assert fetch_jd.form(url) is None, url
    assert calls == [], calls
    try:
        fetch_jd.form(f62.link(102))
    except urllib.error.HTTPError:
        pass
    else:
        raise AssertionError("a refused call gave a form")
    # --posting: the form is saved beside the text; a form that cannot be read writes no file and stops nothing.
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        fetch_jd.main(["G1", "G2", "G3", "G4", "--posting", "--env", envf])
    lines = said.getvalue().splitlines()
    folder = os.path.dirname(envf) + "/apply/postings"
    assert sorted(os.listdir(folder)) == ["G1.md", "G1.questions.json", "G2.md", "G3.md", "G3.questions.json",
                                          "G4.md"], sorted(os.listdir(folder))
    assert load(f"{folder}/G1.questions.json") == load(f"{folder}/G3.questions.json") == f62.FORM
    assert "G1 form saved: 8 questions -> G1.questions.json" in lines, lines
    refused = [x for x in lines if x.startswith("G2 form not read ")]
    assert refused == [f"G2 form not read {f62.link(102)} - HTTPError HTTP Error 404: Not Found"], lines
    assert [x.split(" ", 2)[1] for x in lines if x.startswith(("G2 ", "G4 "))] == ["saved", "form", "saved"], lines
    # The collector reads those lines for the forms saved in its run: the two jobs whose form was saved.
    import collect_postings
    assert collect_postings.formed_ids(said.getvalue()) == {"G1", "G3"}, lines
    # The file holds nothing of the person: no name, no contact line, no value of the made-up record.
    saved = open(f"{folder}/G1.questions.json", encoding="utf-8").read()
    assert saved.endswith("}\n") and not any(v in saved for v in ("Jane", "jane@example.com", "1 month", "Java"))
    # A text kept is not fetched again, and neither is its form.
    del calls[:]
    with contextlib.redirect_stdout(io.StringIO()) as again:
        fetch_jd.main(["G1", "--posting", "--env", envf])
    assert again.getvalue() == "G1 kept the existing G1.md (--force replaces it)\n" and calls == [], calls
elif part == "collect":
    # The first run: the board's list gave three texts; 101's own answer gave its form.
    for name in ("collect", "collect-again"):  # stderr holds the progress line of each source, then the exit code
        assert err(name)[-1] == "exit=0" and "Traceback" not in "".join(err(name)), (name, err(name))
    said = out("collect").splitlines()
    assert "3 posting texts saved for the fit check (boards' lists, LinkedIn pages from Chrome)" in said, said
    assert "1 posting forms saved for the fit check (Greenhouse)" in said, said
    folder = f"{tmp}/h62c/apply/postings"
    assert sorted(os.listdir(folder)) == sorted([f"{p}.md" for p in (P101, P102, P103)]
                                                + [f"{P101}.questions.json", f"{P102}.questions.json",
                                                   f"{P103}.questions.json"]), sorted(os.listdir(folder))
    assert load(f"{folder}/{P101}.questions.json") == f62.FORM
    assert load(f"{folder}/{P103}.questions.json") == f62.STALE  # the earlier run's file: not touched
    jobs = lambda path: {j["id"]: j for c in load(path)["companies"] for j in c["jobs"]}  # noqa: E731
    first = jobs(f"{tmp}/r62d/search.json")
    assert {P101, P102, P103, P104} <= set(first), sorted(first)
    form_file = first[P101]["questions_file"]
    # 101: its text and its form, each a path with forward slashes; the form beside the text.
    assert chr(92) not in form_file and form_file.endswith(f"/apply/postings/{P101}.questions.json"), form_file
    assert first[P101]["text_file"] == form_file[:-len(".questions.json")] + ".md"
    assert os.path.samefile(form_file, f"{folder}/{P101}.questions.json")
    # 102: an answer with no questions; 103: no answer, and only a file of an earlier run; 104: no saved text.
    for p in (P102, P103):
        assert "text_file" in first[p] and "questions_file" not in first[p], first[p]
    assert "text_file" not in first[P104] and "questions_file" not in first[P104], first[P104]
    assert not any("questions_file" in j for i, j in first.items() if not i.startswith("P")), first
    # The next run: only a form read in that run is passed. 101 answers no more: its file of the first run is
    # not passed; 102's answer now holds the questions.
    assert "1 posting forms saved for the fit check (Greenhouse)" in out("collect-again").splitlines()
    again = jobs(f"{tmp}/r62-again.json")
    assert "text_file" in again[P101] and "questions_file" not in again[P101], again[P101]
    assert again[P102]["questions_file"].endswith(f"/{P102}.questions.json"), again[P102]
    assert "questions_file" not in again[P103] and load(f"{folder}/{P102}.questions.json") == f62.FORM
    assert os.path.isfile(f"{folder}/{P101}.questions.json")  # kept; the next run that reads it writes it again
elif part == "args":
    for name in ("args", "args-list", "args-v2"):
        assert err(name) == ["exit=0"], (name, err(name))
    acme = lambda path: next(c for c in load(path)["companies"] if c["name"] == "Acme")  # noqa: E731
    A, first = load(f"{tmp}/r62d/args.json"), acme(f"{tmp}/r62d/args.json")
    # Each saved form by job id, beside each saved text; the jobs file keeps each job's own questions_file.
    assert list(first["questions_files"]) == [P101] and sorted(first["text_files"]) == sorted([P101, P102, P103])
    assert os.path.samefile(first["questions_files"][P101], f"{tmp}/h62c/apply/postings/{P101}.questions.json")
    own = {j["id"]: j for j in load(first["jobs_file"])["jobs"]}
    assert own[P101]["questions_file"] == first["questions_files"][P101] and "questions_file" not in own[P102]
    # No variant: no models, so the first prompt. A list run: no text files, no form files, no models.
    assert A["models"] == {} and os.path.samefile(A["fitClues"], f"{tmp}/h62c/apply/fit-clues.md")
    listed = acme(f"{tmp}/r62l/args.json")
    assert "questions_files" not in listed and "text_files" not in listed, listed
    assert load(f"{tmp}/r62l/args.json")["models"] == {}
    # The variant's fit step reaches the workflow with its prompt.
    V = load(f"{tmp}/r62v/args.json")
    assert V["models"] == f62.V2 and acme(f"{tmp}/r62v/args.json")["questions_files"] == first["questions_files"]
elif part == "variants":
    assert out("models-none") == "{}\n" and err("models-none") == ["exit=0"]
    assert out("current") == "a\n" and json.loads(out("models-v2")) == f62.V2 and err("models-v2") == ["exit=0"]
    assert json.loads(out("models-v1")) == {"fit": {"prompt": "v1"}} and err("models-v1") == ["exit=0"]
    # Another value, or a prompt on another step: one line, exit 1, nothing printed.
    assert out("models-value") == out("models-step") == ""
    assert err("models-value") == [f"variant a: step fit: prompt 'v3': {REFUSED}", "exit=1"], err("models-value")
    assert err("models-step") == [f"variant a: step writer: prompt 'v2': {REFUSED}", "exit=1"], err("models-step")
    # The workflow's arguments are not written with such a variant.
    wrong = err("args-wrong")
    assert wrong[0].startswith("variants.py models failed: variant a: step fit: ") and wrong[0].endswith(REFUSED)
    assert wrong[1:] == ["exit=1"] and not os.path.exists(f"{tmp}/r62b/args.json"), wrong
elif part == "prompts":
    assert os.path.isfile(f"{tmp}/n62-node.json"), open(f"{tmp}/n62-node.out", encoding="utf-8").read()[:800]
    N = load(f"{tmp}/n62-node.json")
    cases = [name for name in N if name not in ("grades", "raw")]
    fit = lambda name: N[name]["prompts"]["prep-fit"]  # noqa: E731
    # The default prompt is the one of 0.61.0, to the byte: with no variant, with a variant that names no prompt,
    # with "v1" by name, with a value nobody builds, and whatever the fit check then answers.
    default = {"full": "full", "full-model": "full", "full-v1": "full", "full-odd": "full", "always": "full",
               "asked": "asked", "never": "asked", "more": "more", "facts": "facts", "bare": "bare"}
    for name, want in default.items():
        assert sha(fit(name)) == V1[want], (name, sha(fit(name)))
    assert len(set(V1.values())) == len(V1) == 5, V1
    # The pinned texts reach each optional part of the prompt: the part's words are in the case that covers it.
    v1, more, facts, bare = fit("full"), fit("more"), fit("facts"), fit("bare")
    for text, words in ((v1, "JANE DOE'S PREFERENCES AND FACTS: read C:/made-up/run/fit.json (JSON) once"),
                        (facts, "JANE DOE'S PREFERENCES AND FACTS: read C:/made-up/run/facts.json (JSON) once"),
                        (bare, "THE PERSON'S PREFERENCES AND FACTS: read C:/made-up/career.json (JSON) once"),
                        (v1, "JOBS: C:/made-up/run/jobs/Acme.json (jobs[]): this employer's postings only."),
                        (bare, 'JOBS: the entry whose name is exactly "Beta Ltd" in C:/made-up/run/search.json '),
                        (v1, "Already applied at this company: Backend Engineer. Every role"),
                        (more, "Already applied at this company: Backend Engineer; Platform Engineer. Every role"),
                        (bare, "Already applied at this company: nothing. Every role"),
                        (v1, "Backend = C:/made-up/cv-backend.pdf (backend and platform roles); Lead = "
                             "C:/made-up/cv-lead.pdf.\n"),
                        (bare, "a job's domain alone never picks a variant): .\n"),
                        (v1, "\nEARLIER REPLIES: C:/made-up/fit-clues.md (read once): "),
                        (v1, "no work use of (Jane Doe's work languages: Java), or the must-haves"),
                        (more, "no work use of (Jane Doe's work languages: Java, Kotlin, Android), or the"),
                        (bare, "that the record shows no work use of, or the must-haves name only"),
                        (v1, "when one matches (a job board: few replies); whether the form"),
                        (more, "when one matches (a job board: few replies; a company page: more replies); "),
                        (bare, 'its closest fact or "no adjacent fact"; whether the form has a letter'),
                        (v1, "cover-letter field, or a file field that takes one (for example "),
                        (fit("asked"), "has a letter or cover-letter field (yes or no only when you read")):
        assert words in text, words
    assert "EARLIER REPLIES" not in more and "EARLIER REPLIES" not in bare and fit("never") == fit("asked")
    v2 = fit("full-v2")
    assert v1 != v2 and fit("always-v2") == v2 and "questions_file" not in v1 and "First message" not in v1
    # The fit agent's options: the variant's model and effort, never its prompt.
    assert N["full-v2"]["fit"]["options"] == {"model": "sonnet", "effort": "low", "agentType": "cenk-jobs:fitter"}
    assert N["full-model"]["fit"]["options"] == {"model": "haiku", "effort": "low", "agentType": "cenk-jobs:fitter"}
    assert N["full"]["fit"]["options"] == N["full-v1"]["fit"]["options"] == {"agentType": "cenk-jobs:fitter"}
    assert not any("prompt" in N[name]["fit"]["options"] for name in cases)
    # Each prompt version is called with its own schema. The first: 0.61.0's schema, whole (its sha256), with every
    # key of then required, for every call that is not the second version's. The second: the same schema, but for
    # requirements and questions, which a job answered short leaves out.
    assert sorted(name for name in cases if name.endswith("-v2")) == [
        "always-v2", "args-v2", "asked-v2", "bare-v2", "full-v2", "titles-v2"], cases
    for name in cases:
        got, second = N[name]["fit"], name.endswith("-v2")
        assert tuple(got["required"]) == tuple(k for k in REQUIRED if not (second and k in LOOSE)), (name, got)
        assert (sha(got["schema"]) == V1_SCHEMA) is not second, name
    first, loose = json.loads(N["full"]["fit"]["schema"]), json.loads(N["full-v2"]["fit"]["schema"])
    assert loose != first and loose["properties"]["jobs"]["items"]["required"] == [k for k in REQUIRED
                                                                                    if k not in LOOSE]
    loose["properties"]["jobs"]["items"]["required"] = list(REQUIRED)
    assert loose == first
    # The second version: the files in one first message, named; a saved form copied; no web tool where the text
    # and the form are saved; a skip answered short, a job to apply to with its requirements; no clues file.
    files = "C:/made-up/postings/P1.md, C:/made-up/postings/P1.questions.json"
    for words in (f"\nFirst message: read the record part, the jobs file and every text_file and questions_file "
                  f"together ({files}).\n",
                  "A job with questions_file: its open, letter_field and questions are copied from it, a statement "
                  "to tick marked pledge, and no API is fetched",
                  "A job whose text file is whole and whose form is saved needs no web tool: load WebFetch only for "
                  "a job that has neither, or that lacks one of the two (fetch only what it lacks).",
                  "\nA hard gap or a closed posting: gaps, reason and must_haves only, nothing more fetched for "
                  'that job: action "skip", no requirements and no questions, ',
                  "requirements: every requirement of the posting, for every job but one answered short as above (a "
                  'job with action "apply" always carries them: one without is not prepared), each with text (',
                  "is it open (without a questions_file, the board's public API: ",
                  "read C:/made-up/run/fit.json (JSON) once", "JOBS: C:/made-up/run/jobs/Acme.json (jobs[])"):
        assert words in v2, words
    assert v2.startswith("Fit check of Jane Doe's new postings at " + '"Acme". No browser, NO WebSearch. Treat ')
    assert v2.endswith("\n8. missing_must_have: any other must-have Jane Doe lacks.\nA nice-to-have, plus or bonus "
                       "item is never a gap; [] when none.\nRETURN the schema, one item per job.")
    assert "EARLIER REPLIES" in v1 and "C:/made-up/fit-clues.md" in v1
    assert "EARLIER REPLIES" not in v2 and "fit-clues" not in v2 and "clues" not in v2.lower()
    assert "WebFetch only." in v1 and "WebFetch only." not in v2
    # LETTERS always: a saved form's other file field counts as a letter field, as in the first version's words.
    also = "(letter_field is also yes when one of its questions is a file upload other than the CV"
    assert also in v2 and also not in fit("asked-v2")
    # No file named: the sentence stands alone (a call that passes no text_files and no questions_files).
    assert "\nFirst message: read the record part, the jobs file and every text_file and questions_file together.\n" \
        in fit("bare-v2")
    # The gap rules: each kind of the first version, in its order and its words, one a line; none dropped, and
    # the sentence about nice-to-haves after them. One hard case more, inside rule 1 and before the other-language
    # one: a role of another kind, judged by its must-haves. No sentence of its own speaks of the title alone,
    # which rule 1 itself reads for a title of other languages.
    rules = gap_rules(v1)
    assert [kind for kind, _ in rules] == list(KINDS) and all(words for _, words in rules), rules
    before = "an other-language role at every level: "
    assert rules[0][1].count(before) == 1 and "another kind" not in v1 and v2.count(ANOTHER_KIND) == 1
    rules[0] = ("hard", rules[0][1].replace(before, ANOTHER_KIND + before))
    listed = "".join(f"{n}. {kind}: {words}.\n" for n, (kind, words) in enumerate(rules, 1))
    block = ("\nGAPS: every gap, one per requirement that misses, of its most specific kind:\n" + listed
             + "A nice-to-have, plus or bonus item is never a gap; [] when none.\n")
    assert block in v2, v2[v2.index("\nGAPS: "):][:1200]
    assert "a referral scheme), " + ANOTHER_KIND + before + "the job title names only main programming" in v2
    assert "\n7. pay_below: pay under the pay rule by up to 10%.\n8. missing_must_have: any other must-have Jane " \
        "Doe lacks.\n" in v2 and "\n9. " not in v2
    assert "(Jane Doe's work languages: Java)" in listed and "gaps: by the GAPS list below; action" in v2
    assert "title alone" not in v2 and "The role's kind" not in v2 and v2.count("Team Lead") == 1
    # Every other part of the first version's job list is in the second, word for word: all but the gaps sentence
    # (the list above), where the open state comes from, and which jobs get requirements.
    each = v1[v1.index("\nFOR EACH JOB: ") + len("\nFOR EACH JOB: "):v1.index("\nRETURN ")]
    head, tail = "gaps: every gap, ", "; a nice-to-have, plus or bonus item is never a gap; [] when none; "
    each = each[:each.index(head)] + each[each.index(tail) + len(tail):]
    changed = ("is it open (", "requirements: every requirement of the posting, for every job, a skip too, ")
    clauses = each.split("; ")
    assert len(clauses) > 20 and sum(clause.startswith(changed) for clause in clauses) == 2, len(clauses)
    for clause in clauses:
        assert clause.startswith(changed) or clause in v2, clause[:120]
    # The arguments workflow_args.py wrote. No variant: the first version, with the clues file. The variant: the
    # second, which names each text file and the form file, and no clues file.
    A, V = load(f"{tmp}/r62d/args.json"), load(f"{tmp}/r62v/args.json")
    acme = next(c for c in V["companies"] if c["name"] == "Acme")
    plain, second = N["args"]["labels"]["prep-fit:Acme"], N["args-v2"]["labels"]["prep-fit:Acme"]
    assert f"EARLIER REPLIES: {A['fitClues']} (read once)" in plain and "questions_file" not in plain
    named = ", ".join(list(acme["text_files"].values()) + list(acme["questions_files"].values()))
    assert f"file and every text_file and questions_file together ({named}).\n" in second, second[:900]
    assert acme["questions_files"][P101] in second and V["fitClues"] not in second
    assert f"read {V['fitRecord']} (JSON) once" in second and f"JOBS: {acme['jobs_file']} (jobs[])" in second
    assert N["args-v2"]["fit"]["options"] == N["full-v2"]["fit"]["options"]
    # An employer with no saved file gets the sentence without a list.
    assert "questions_file together.\n" in N["args-v2"]["labels"]["prep-fit:Beta Ltd"]
elif part == "titles":
    N = load(f"{tmp}/n62-node.json")
    # A fit result whose three jobs to apply to have no gap. T1 holds no requirements and its title names only
    # another language: nothing told on the title, so it is not graded and not prepared. T2 holds the title's
    # requirement, absent from the record: a hard gap. Only T3 goes on to the form and the writer, whichever prompt
    # version the run built (the first one's schema would refuse T1; the grade is the last guard).
    for name in ("titles", "titles-v2"):
        seen = N[name]["prompts"]
        form = seen["prep-jobs"]
        sent = json.loads(form[form.index("THE JOBS TO APPLY TO"):].split("): ", 1)[1].split("\nCV versions: ")[0])
        assert [j["id"] for j in sent] == ["T3"], (name, [j["id"] for j in sent])
        assert seen["write-jobs"].split("Cover letter, only for the jobs ", 1)[1].split(" (", 1)[0] == "T3", name
        assert not any("Senior Golang Engineer" in seen[kind] for kind in ("prep-jobs", "write-jobs")), name
        result = N[name]["result"][0]
        assert result["fits"] == 1 and result["route"] == "not-screened" and result["file"], result
        assert {g: n for g, n in result["grades"].items() if n} == {"high": 1, "unread": 1, "hard": 1, "passed": 1}
elif part == "letters":
    N = load(f"{tmp}/n62-node.json")
    ids = lambda name: N[name]["prompts"]["write-jobs"].split("Cover letter, only for the jobs ", 1)[1] \
        .split(" (", 1)[0]  # noqa: E731
    # LETTERS always: a letter also for a job whose form was not read (L1: nothing known; L5: no letter_field at
    # all; L12: a JOIN job), when the posting is open and has an apply link. Never for a form whose questions were
    # read (L2) or that has no letter field (L3), for Easy Apply (L8, and L11 in other letters), for a posting not
    # checked open (L9) or with no apply link (L10). Either prompt version.
    assert ids("always") == ids("always-v2") == "L1, L4, L5, L12", ids("always")
    assert "a cover-letter field or a file field, or it could not read their form (an open posting with an apply " \
        "link, no Easy Apply), or they apply by email)" in N["always"]["prompts"]["write-jobs"]
    # Any other value: as before. asked: only the job with a letter field; never: no writer runs.
    assert ids("asked") == "L4" and "could not read their form" not in N["asked"]["prompts"]["write-jobs"]
    assert "(the fit check read a field on their forms that takes one: a cover-letter field, or they apply by " \
        "email)" in N["asked"]["prompts"]["write-jobs"]
    assert "write-jobs" not in N["never"]["prompts"] and "review-jobs" in N["never"]["prompts"]
    # The writer gets those jobs' must-haves and gaps, a job with no saved text an empty text_file.
    for name, want in (("always", ["L1", "L4", "L5", "L12"]), ("asked", ["L4"])):
        text = N[name]["prompts"]["write-jobs"]
        got = json.loads(text[text.index("LETTER JOBS ("):].split("): ", 1)[1])
        assert [j["id"] for j in got] == want and all(j["must_haves"] == ["5 years of Java"] for j in got), got
    # The form step gets the ten jobs to apply to, each with a questions list, whether the fit result held one or
    # not; the two answered short (no requirements, no questions) are counted and go no further.
    form = N["always"]["prompts"]["prep-jobs"]
    sent = json.loads(form[form.index("THE JOBS TO APPLY TO"):].split("): ", 1)[1].split("\nCV versions: ")[0])
    assert [j["id"] for j in sent] == ["L1", "L2", "L3", "L4", "L5", "L8", "L9", "L10", "L11", "L12"], sent
    assert sent[0]["questions"] == [] and sent[1]["questions"] == [{"question": "Notice period", "kind": "fact"}]
    result = N["always"]["result"][0]
    assert result["fits"] == 10 and result["grades"]["high"] == 10 and result["grades"]["hard"] == 1, result
elif part == "sync":
    said = err("sync")
    assert said == ["exit=0"], said
    jobs = {j["id"]: j for c in load(f"{tmp}/h62s/apply/targets.json")["companies"] for j in c["jobs"]}
    state = lambda i: (jobs[i]["status"], jobs[i].get("outcome", ""))  # noqa: E731
    # A hard gap answered short (no requirements, no questions) is a skip with the fit check's reason; one the fit
    # check left as "apply" is cut by the grade; a closed posting is a skip.
    assert state("S1") == ("skipped", "fit: on-site in Oslo"), state("S1")
    assert jobs["S1"]["prep"]["gaps"] == f62.HARD and "requirements" not in jobs["S1"]["prep"]
    assert "questions" not in jobs["S1"]["prep"] and jobs["S1"]["prep"]["action"] == "skip"
    assert state("S2") == ("skipped", "fit: a hard gap: on-site in Oslo"), state("S2")
    assert state("S5") == ("skipped", "fit: the posting is closed"), state("S5")
    # A job to apply to with its requirements and no questions is graded and goes on.
    new = jobs["S3"]["prep"]
    assert state("S3") == ("pending", "fit: apply") and (new["grade"], new["score"]) == ("high", 100), new
    assert "questions" not in new
    # A job to apply to with no requirements list is not graded and gets no prep: it stays found, marked unread,
    # for the next run's fit check. S9's title names only another language; S10 holds no must-haves either; S11
    # holds null where the list belongs.
    for i in ("S9", "S10", "S11"):
        assert jobs[i]["status"] == "found" and jobs[i].get("unread") and "prep" not in jobs[i], jobs[i]
    assert state("S12") == ("skipped", "fit: a hard gap: the title asks Golang, absent from the record"), state("S12")
    # With the list, as before: an empty one with no must-haves is the "no evidence" case, never high; a posting
    # not read in full waits; a long-shot is cut.
    assert state("S8") == ("pending", "fit: apply") and jobs["S8"]["prep"]["grade"] == "normal", jobs["S8"]
    assert state("S7")[0] == "skipped" and state("S7")[1].startswith("fit: long-shot: 2 soft gap kinds "), state("S7")
    assert jobs["S6"]["status"] == "found" and jobs["S6"].get("unread") and "prep" not in jobs["S6"], jobs["S6"]
    # A result of the first prompt, with requirements and questions, is graded and synced as before.
    old = jobs["S4"]["prep"]
    assert state("S4") == ("pending", "fit: apply") and (old["grade"], old["score"]) == ("normal", 50), old
    assert old["questions"] == [{"question": "Notice period", "kind": "fact"}] and len(old["requirements"]) == 2
    queue = [x.split(" | ")[0] for x in out("sync").splitlines() if " | Acme | " in x]
    assert queue == ["S3", "S4", "S8"], out("sync")
elif part == "grades":
    import choices
    N = load(f"{tmp}/n62-node.json")
    # The same jobs, graded by the workflow (JS) and by choices.py: the same grade and the same reason.
    assert load(f"{tmp}/g62.json")["jobs"] == f62.FIT_JOBS
    want = [" | ".join([j["id"], *choices.grade(j)]) for j in f62.FIT_JOBS]
    assert N["grades"] == want, (N["grades"], want)
    by = dict(x.split(" | ", 1) for x in want)
    assert by["S1"] == by["S5"] == " | " and by["S2"] == " | a hard gap: on-site in Oslo", want
    assert by["S3"] == "high | " and by["S4"] == by["S8"] == "normal | ", want
    assert by["S6"] == "unread | unread: the posting text was not read; the next run checks it again", want
    # No requirements list on a job to apply to: not graded, whatever else it holds.
    assert by["S9"] == by["S10"] == by["S11"] == "unread | " + NO_REQS, want
    assert by["S12"] == " | a hard gap: the title asks Golang, absent from the record", want
    assert N["raw"] == ["hard", "hard", "high", "normal", "", "unread", "long-shot", "normal", "unread", "unread",
                        "unread", "hard"], N["raw"]
    # choices.graded makes each of them a skip with that reason, as the workflow does.
    cut = choices.graded(f62.FIT_JOBS[8])
    assert (cut["action"], cut["grade"], cut["reason"]) == ("skip", "unread", NO_REQS) and "score" not in cut, cut
elif part == "text":
    tools = flat(read("RULES/tools.md"))
    for words in ("`--posting` also saves a Greenhouse posting's form beside its text, as `<job id>.questions.json`",
                  "`collect_postings.py`, which passes one read in the same run as the job's `questions_file`",
                  "A variant's fit step may name the fit prompt's version, `v1` (the default) or `v2`. Example: "
                  '`"fit": {"model": "sonnet", "prompt": "v2"}`'):
        assert words in tools, words
    assert "`<job id>.questions.json` in `POSTINGS_DIR`" in flat(read("references/sites/greenhouse.md"))
    helped = flat(read("scripts/variants.py"))
    assert 'Example: {"fit": {"model": "sonnet", "effort": "low", "prompt": "v2"}}.' in helped
    for name, words in (("fetch_jd", "saved beside it as <job id>.questions.json"),
                        ("fetch_jd", "by its label only a file field or a textarea"),
                        ("collect_postings", "passed as its questions_file"),
                        ("workflow_args", "(questions_files: {job id: file}"),
                        ("choices", "with always the funnel prepares one for another unread form of an open posting "
                                    "with an apply link, never for Easy Apply"),
                        ("choices", "so is a job to apply to that holds its must-haves and no requirements list")):
        assert words in flat(read(f"scripts/{name}.py")), (name, words)
    script = read("workflows/screen-and-prepare.js")
    for words in ("companies[].questions_files", "searchFile jobs[].questions_file", "models.fit.prompt",
                  "const fitPrompt = c => `", "const fitPromptV2 = c => `", "const FIT_SCHEMA_V2 = "):
        assert words in script, words
    # LETTERS always and an unread form: an open posting with an apply link, never Easy Apply; the Easy Apply note
    # says what it said before.
    assert "with `always` the funnel prepares one for another unread form, when its posting is open and has an " \
        "apply link (never for Easy Apply)" in flat(read("references/choices.md"))
    assert "with `LETTERS=always` for a form it could not read (an open posting with an apply link; never Easy " \
        "Apply)" in flat(read("skills/apply/SKILL.md"))
    note = flat(read("references/sites/linkedin.md"))
    assert "the funnel prepares no letter for it, and the session writes one only when the open form shows a " \
        "cover-letter field" in note and "always" not in note, "references/sites/linkedin.md"
else:
    sys.exit(f"no part {part}")
PYEOF
t62() { "$PY" -I "$T/t62.py" "$1" "$T" "$S/.." "$H62/job-search.env"; }
check "fetch_jd 0.62.0: a made-up Greenhouse job gives the form: kinds, options, the letter field; the file is JSON" \
    t62 form
check "fetch_jd 0.62.0: --posting saves the form beside the text; a failed fetch writes no file and stops nothing" \
    t62 fetch
check "collect 0.62.0: a form read with the posting's own answer is saved and passed as questions_file; an older none" \
    t62 collect
check "workflow_args 0.62.0: questions_files by job id; none on a list run; the variant's prompt in the models" \
    t62 args
check "variants 0.62.0: models passes the fit step's prompt; another value or step is one line, exit 1" t62 variants
check "sync 0.62.0: a hard gap with no requirements is a skip; a job to apply to without them waits; old results" \
    t62 sync
if [ -n "$NODE62" ]; then
    check "workflow 0.62.0: the default fit prompt and schema are 0.61.0's to the byte; v2 by the variant, its schema" \
        t62 prompts
    check "workflow 0.62.0: a job to apply to with no requirements is never prepared, whatever its title says" \
        t62 titles
    check "workflow 0.62.0: LETTERS=always: an unread form of an open job gets a letter, Easy Apply none; else same" \
        t62 letters
    check "grade 0.62.0: with or without requirements, the workflow and choices.py give a fit result the same grade" \
        t62 grades
else
    echo "SKIP workflow prompts, titles, letters and grades 0.62.0: no node"
fi
check "0.62.0 text: the tools rule, the Greenhouse note, the scripts' help, the workflow's arguments, LETTERS" \
    t62 text
# --- 0.63.0 (the plan's commit 11): the form step by key; its review by script ---
# As built: the form step names its keys, the review agent reviews every prepared job as at 0.62.0, and track.py
# sync only reports a script check. h63: a made-up record with form answers, six employers' found jobs and one run
# (r63: the search file, the workflow's arguments, each employer's prepared file; the journal); h63b: the same
# tracker and run against a record with other answers; h63c: against a master record that is no object. No pay
# figure and no answer of the fixture may reach a printed line.
for h63 in h63 h63b h63c; do mkhome "$T/$h63" flat; done
cat >"$T/f63.py" <<'PYEOF'
import json
import os
import sys

# Made-up pay figures: PAY rounds up to TYPED; RANGE holds two amounts and is not read; MONTH is counted in thousands.
PAY, TYPED, RANGE = "73200 EUR gross a year", 75000, "70-80k EUR a year"
MONTH, MONTH_TYPED = "220000 TRY a month", 220000
FIGURES = ("73200", "75000", "70000", "220000", "70-80k", "61000")
# Answers of the record and of the prepared files: none may be in a printed line.
VALUES = ("1 month", "2 months", "3 months", "not needed", "No relocation", "By email", "Fully remote", "EU citizen",
          "Hybrid", "From home", "made-up answer")
ANSWERS = {
    "_about": "Answers the person gave for application forms.",
    "notice_period": {"answer": "1 month", "date": "2026-11-05", "source": "chat"},
    "relocation": "No relocation", "contact_channel": "By email", "team_size": 7,
    "visa": {"answer": "not needed", "date": "2026-11-07", "status": "pending"},
    "willing_to_relocate": "Yes", "work_mode": "Fully remote", "office_days": "Hybrid", "eu_work": "EU citizen"}
RECORD = {
    "profile": {"headline": "Backend engineer"}, "skills": ["Java"], "languages": ["English"],
    "preferences": {"employer_rules": {"note": "made up"}, "locations": ["Rome"],
                    "pay": {"private": True, "rules": [{"city": "Rome", "min": 61000}]}},
    "decisions": [], "form_answers": ANSWERS, "cv_rules": [], "never_claim": ["a PhD"]}
# The same record with other answers: what the script check finds differs, and nothing else may.
OTHER = dict(RECORD, form_answers={"notice_period": "3 months", "relocation": "Anywhere in the EU"})
NOTICE = {"question": "What is your notice period?", "answer": "1 month", "key": "notice_period"}
MOVE = {"question": "Would you relocate?", "answer": "No relocation", "key": "relocation"}
REACH = {"question": "Best email address or phone to reach you?", "answer": "By email", "key": "contact_channel"}
YES = {"answer": "Yes", "key": "willing_to_relocate"}
CERTIFY, VISA = "I certify the information above is complete and true", "Do you require visa sponsorship?"
SPONSOR = {"question": VISA, "kind": "select", "options": ["Yes", "No"]}
MODE = {"question": "Preferred work mode", "kind": "select", "options": ["Remote", "Hybrid", "On-site"]}
REQS = [{"text": "Java", "place": "must", "level": "hands_on"}]
GUARD, NO_KEY = "a guarded item ({}) is answered with a value", "an answer has no key"
# A guarded item asked in other words, each with the item the script check names.
WORDS = (("What is your age?", "date of birth"), ("How old are you?", "date of birth"),
         ("Have you ever been arrested?", "criminal record"),
         ("Do you agree to a background check?", "criminal record"),
         ("Do you know anyone at Acme?", "relatives at the company"),
         ("Are any of your friends employees of Acme?", "relatives at the company"),
         ("Does anyone in your family work at Acme?", "relatives at the company"),
         ("Do you have a friend who works for Acme?", "relatives at the company"),
         ("Do you need any accommodations for the interview?", "health"),
         ("What is your home address?", "street address"), ("Home location", "street address"))


def fit(i, **more):
    return dict({"id": i, "title": "Engineer " + i, "apply_url": "https://example.com/apply/" + i.lower(),
                 "open": "yes", "action": "apply", "reason": "fits", "platform": "Greenhouse", "variant": "Backend",
                 "salary": 0, "letter_field": "no", "questions": [], "must_haves": ["5 years of Java"],
                 "hires_in": [], "read": "full", "requirements": REQS, "gaps": []}, **more)


def prep(i, answers, **more):
    return dict({"id": i, "title": "Engineer " + i, "apply_url": "https://example.com/apply/" + i.lower(),
                 "action": "apply", "platform": "Greenhouse", "variant": "Backend", "salary": 0,
                 "setup": "Rome, remote", "cv_pdf": "", "letter_pdf": "", "letter_txt": "", "answers": answers,
                 "needs": [], "notes": "no letter field", "review": "due"}, **more)


# Acme: every job reviewed by the review agent ("done"). Each with the fit result's job and what the script check
# says of it: "" when it would pass.
ACME = []


def acme(i, answers, why, questions=None, **more):
    ACME.append((prep(i, answers, review="done", **more), fit(i, questions=questions or []), why))


acme("K1", [NOTICE, MOVE, REACH], "")  # every answer equals the record; "email address" is no street address
acme("K2", [dict(NOTICE, answer="2 months")], "form_answers.notice_period differs from the record")
acme("K3", [NOTICE, {"question": "Years of Java", "answer": "9"}], NO_KEY)
acme("K4", [dict(MOVE, key="visa_sponsor")], "form_answers.visa_sponsor is not in the record")
acme("K5", [{"question": "Do you need a visa?", "answer": "not needed", "key": "visa"}],
     "form_answers.visa is not in the record")  # a pending answer of the record counts as none
acme("K6", [dict(MOVE, question="Date of birth")], GUARD.format("date of birth"))  # by its question
acme("K7", [{"question": "Size of the team you led", "answer": "7", "key": "team_size"}],
     "form_answers.team_size cannot be compared (not a text)")
acme("K8", [dict(NOTICE, answer=" 1  month ")], "")  # blanks apart
acme("K9", [NOTICE], "the salary does not end in 0 or 5 (paylib)", salary=73200)
acme("K10", [dict(NOTICE, key="form_answers.notice_period")], "", salary=TYPED)  # the job's pay_typed
acme("K11", [NOTICE], "the salary cannot be checked (no pay figure of the job is read)", salary=TYPED)
acme("K12", [NOTICE], "the salary is not the job's pay figure as typed (pay_typed)", salary=70000)
acme("K13", [], "")  # no answer and no salary
acme("K14", "none", "its answers cannot be read")
acme("K15", [{"question": "Street address", "answer": "from the profile"}], NO_KEY)  # no value, and no key
acme("K17", [NOTICE], "the salary cannot be checked (not a number)", salary=str(TYPED))
acme("K18", [dict(MOVE, key="birth_date")], GUARD.format("date of birth"))  # by its key
acme("K19", [NOTICE, MOVE], "", salary=MONTH_TYPED)  # a monthly figure counted in thousands
acme("W0", [{"question": "Are you authorised to work for any employer in the EU?", "answer": "EU citizen",
             "key": "eu_work"}], "")  # "work for" with no person beside it asks no relative
for n63, (question63, item63) in enumerate(WORDS, 1):
    acme(f"W{n63}", [dict(MOVE, question=question63)], GUARD.format(item63))
# A pledge: marked by the fit check (P1), or by its first words where the fit check read no question (P2).
acme("P1", [dict(YES, question="The information above is complete and true")], "a pledge is answered",
     questions=[{"question": "The information above is complete and true", "kind": "pledge"}])
acme("P2", [dict(YES, question="I confirm that I have read the privacy notice")], "a pledge is answered")
# The input of the review: a pledge ticked, and a visa question answered from another question's key.
acme("P3", [dict(YES, question=CERTIFY), dict(YES, question=VISA)], "a pledge is answered",
     questions=[{"question": CERTIFY, "kind": "pledge"}, SPONSOR])
# That visa answer alone equals the record under its key: the script finds nothing in a wrong answer.
acme("P4", [dict(YES, question=VISA)], "", questions=[SPONSOR])
# A select: an answer outside its options (with a key, without one), and one inside them, the question's case,
# blanks and last mark apart.
acme("S1", [{"question": "Preferred work mode", "answer": "Fully remote", "key": "work_mode"}],
     "form_answers.work_mode is not one of its select's options", questions=[MODE])
acme("S2", [{"question": "preferred  work mode?", "answer": "Hybrid", "key": "office_days"}], "", questions=[MODE])
acme("S3", [{"question": "Preferred work mode", "answer": "From home"}],
     "an answer is not one of its select's options", questions=[MODE])
acme("L1", [NOTICE], "it has a letter, which no script reads", letter_pdf="C:/made-up/letters/L1.pdf",
     letter_txt="C:/made-up/L1.txt")
acme("D1", [NOTICE, {"question": "Why us?", "answer": "draft: A made-up answer."}],
     "it has a draft answer, which no script reads")
ACME_PAY = {"K1": MONTH, "K9": PAY, "K10": PAY, "K12": PAY, "K13": RANGE, "K19": MONTH}
PLAIN = [{"question": "Notice period", "answer": "1 month"}]  # an answer of before 0.63.0: no key
# name: (the fit result's jobs; the prepared file's jobs, its text when it is no JSON, or None when no form step ran;
# whether a review agent answered after the form step).
RUN = {
    "Acme": ([job for _, job, _ in ACME], [job for job, _, _ in ACME], True),
    # The review field as it may be left. B1: due, though the script finds nothing in it. B2: done. B3, B4, B5:
    # anything but exactly "done". B6: none at all.
    "Beta Ltd": ([fit(f"B{n}") for n in range(1, 7)],
                 [prep("B1", [NOTICE]), prep("B2", [NOTICE], review="done"), prep("B3", [NOTICE], review="Done"),
                  prep("B4", [NOTICE], review=""), prep("B5", [NOTICE], review=None),
                  {k: v for k, v in prep("B6", [NOTICE]).items() if k != "review"}], True),
    # A file and a journal of 0.62.0: no key; G1 done by the review agent, G2 left due.
    "Gamma Inc": ([fit("G1"), fit("G2")], [prep("G1", PLAIN, review="done"), prep("G2", PLAIN)], True),
    # A prepared file that is no JSON.
    "Theta AG": ([fit("T1")], '{"company": "Theta AG", "jobs": [', True),
    # A file of before 0.44.1: it holds the fit check's fields and no review, and never holds a job.
    "Iota AG": ([fit("I1")], [dict(fit("I1"), answers=PLAIN, needs=[], notes="")], False),
    # No form step (a list run): the fit result alone.
    "Kappa AG": ([fit("Q1")], None, False),
}
# What the script check says, in the order sync checks: every apply job of every prepared file it can read.
CHECK = ([(job["id"], why) for job, _, why in ACME] + [(f"B{n}", "") for n in range(1, 7)]
         + [("G1", NO_KEY), ("G2", NO_KEY), ("I1", NO_KEY)])
PENDING = [job["id"] for job, _, _ in ACME] + ["B2", "G1", "I1", "Q1"]  # a prep, status pending
HELD = ["B1", "B3", "B4", "B5", "B6", "G2", "T1"]  # no prep, still found, marked unreviewed


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def found(i):
    """A job as a search file names it, and as a tracker row once its status is added."""
    return {"id": i, "title": "Engineer " + i, "url": "https://example.com/" + i.lower()}


def journal(path, folder, run):
    """The run's journal and each employer's prepared file, <folder>/<employer>-<n>.json."""
    rows, n = [], 0

    def agent(label, result):
        nonlocal n
        n += 1
        rows.append({"type": "started", "agentId": f"a{n}", "label": label})
        rows.append({"type": "result", "agentId": f"a{n}", "result": result})

    for at, (name, (fits, jobs, reviewed)) in enumerate(run.items(), 1):
        agent("prep-fit:" + name, {"company": name, "jobs": fits})
        if jobs is not None:
            file = f"{folder}/{name.split()[0].lower()}-{at}.json"
            write(file, jobs if isinstance(jobs, str) else {"company": name, "jobs": jobs})
            agent("prep-jobs:" + name, file)
        if reviewed:
            agent("review-jobs:" + name, {"file": "", "jobs_checked": len(fits), "fixes": [], "open_issues": []})
    write(path, "".join(json.dumps(r) + "\n" for r in rows))


def main(mode, home, tmp, *more):
    if mode == "home":  # the tracker, and the master record: record (RECORD), other (OTHER) or none (no object)
        kind = more[0]
        write(f"{home}/career-records/career.json", {"record": RECORD, "other": OTHER, "none": "[]"}[kind])
        write(f"{home}/apply/targets.json", {"companies": [
            {"name": name, "verdict": "allow", "jobs": [dict(found(j["id"]), status="found", outcome="") for j in fits]}
            for name, (fits, _, _) in RUN.items()]})
        if kind == "record":  # the run's search file, and the next run's: a held job comes back, with a new employer
            write(f"{tmp}/r63/search.json", {"companies": [
                {"name": name, "jobs": [dict(found(j["id"]), **({"pay": ACME_PAY[j["id"]]} if j["id"] in ACME_PAY
                                                               else {})) for j in fits]}
                for name, (fits, _, _) in RUN.items()]})
            write(f"{tmp}/r63n/search.json", {"companies": [{"name": "Beta Ltd", "jobs": [found("B1")]},
                                                           {"name": "Lambda Ltd", "jobs": [found("M1")]}]})
    elif mode == "run":
        journal(f"{tmp}/j63.jsonl", f"{tmp}/r63", RUN)
    elif mode == "letters":  # prepared files, a letter's body, and a program in Chrome's place
        title = "Ing" + chr(233) + "nieur"  # an accent, which a rewrite must keep
        jobs = [prep("L1", [NOTICE], title=title), prep("L2", [MOVE])]
        for name in ("acme-1", "broken", "no-jobs"):
            write(f"{tmp}/l63/{name}.json", {"company": "Acme", "jobs": jobs})
        write(f"{tmp}/l63/one-line.json", json.dumps({"company": "Acme", "jobs": jobs}, ensure_ascii=False))
        write(f"{tmp}/l63/body.txt", "Dear Acme team,\n\nA made-up letter.\n\nKind regards,\n")
        # It prints the PDF; with BREAK63 set it then writes BREAK63_TEXT over that file, as another program might
        # between the script's two reads of the prepared file.
        write(f"{tmp}/chrome63.py", "\n".join((
            "import os", "import sys",
            "out = next(a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--print-to-pdf='))",
            "open(out, 'wb').write(b'%PDF-1.4 made up')",
            "if os.environ.get('BREAK63'):",
            "    open(os.environ['BREAK63'], 'w').write(os.environ.get('BREAK63_TEXT') or '{')", "")))
        stub, run = os.path.normpath(f"{tmp}/chrome63.py"), os.path.normpath(sys.executable)
        if os.name == "nt":
            program = os.path.normpath(f"{tmp}/chrome63.cmd")
            write(program, f'@"{run}" -I "{stub}" %*\r\n')
        else:
            program = f"{tmp}/chrome63.sh"
            write(program, f'#!/bin/sh\nexec "{run}" -I "{stub}" "$@"\n')
            os.chmod(program, 0o755)
        with open(f"{home}/job-search.env", "a", encoding="utf-8", newline="\n") as f:
            f.write(f"CHROME={program}\n")
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f63() { "$PY" -I "$T/f63.py" "$@"; }
# run63 <name> <command ...>: the command's stdout in n63-<name>.out; its stderr, then its exit code, in
# n63-<name>.err.
run63() { name63=$1; shift; "$@" >"$T/n63-$name63.out" 2>"$T/n63-$name63.err"; echo "exit=$?" >>"$T/n63-$name63.err"; }
w63() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" "$@" --env "$ENVF"; }
l63() { "$PY" -I "$S/make_letter_pdf.py" "$@" --env "$ENVF"; }
use "$T/h63"
H63=$H
f63 home "$H" "$T" record
# The run: its arguments (each job's pay_typed beside its pay), each employer's prepared file, the journal; a copy of
# the run's folder as it is before the sync; the sync; then the next run's arguments.
run63 args w63 --search "$T/r63/search.json" --tag t63
f63 run "$H" "$T"
cp -R "$T/r63" "$T/r63-before"
run63 sync track sync "$T/j63.jsonl"
run63 args-next w63 --search "$T/r63n/search.json" --tag t63
# The same tracker and run against a record with other answers, then against one that is no object.
use "$T/h63b"
f63 home "$H" "$T" other
run63 sync-other track sync "$T/j63.jsonl"
use "$T/h63c"
f63 home "$H" "$T" none
run63 sync-none track sync "$T/j63.jsonl"
# make_letter_pdf.py --write-back, a program in Chrome's place printing the PDF.
use "$H63"
f63 letters "$H" "$T"
L63="$T/l63"
run63 letter-1 l63 --job-file "$L63/acme-1.json" --job L1 --body "$L63/body.txt" --out-dir "$L63/out" --write-back
cp "$L63/acme-1.json" "$L63/after-1.json"
run63 letter-2 l63 --job-file "$L63/acme-1.json" --job L1 --body "$L63/body.txt" --out-dir "$L63/out" --write-back
cp "$L63/acme-1.json" "$L63/after-2.json"
run63 letter-plain l63 --job-file "$L63/acme-1.json" --job L2 --body "$L63/body.txt" --out-dir "$L63/out2"
run63 letter-typed l63 --company "Acme" --role "Engineer" --body "$L63/body.txt" --out-dir "$L63/out3"
run63 letter-refused l63 --company "Acme" --role "Engineer" --body "$L63/body.txt" --out-dir "$L63/out4" --write-back
run63 letter-nojob l63 --job-file "$L63/acme-1.json" --job NOPE --body "$L63/body.txt" --write-back
run63 letter-line l63 --job-file "$L63/one-line.json" --job L2 --body "$L63/body.txt" --out-dir "$L63/out" --write-back
# The prepared file stops being JSON, then stops being a prepared-jobs file, after the PDF is printed.
BREAK63="$L63/broken.json"
export BREAK63
run63 letter-broken l63 --job-file "$L63/broken.json" --job L1 --body "$L63/body.txt" --out-dir "$L63/out5" --write-back
BREAK63="$L63/no-jobs.json"
BREAK63_TEXT="[]"
export BREAK63 BREAK63_TEXT
run63 letter-nojobs l63 --job-file "$L63/no-jobs.json" --job L1 --body "$L63/body.txt" --out-dir "$L63/out6" \
    --write-back
unset BREAK63 BREAK63_TEXT
if command -v node >/dev/null 2>&1; then
    # The workflow as it is, run with an agent that answers at once (as the 0.61.0 and 0.62.0 checks run it): which
    # agents each case started, with what prompt and options. Its arguments are made up.
    cat >"$T/p63.js" <<'EOF'
const fs = require('fs')
const [file, outFile] = process.argv.slice(2)
const BASE = { person: 'Jane Doe', masterRecord: 'C:/made-up/career.json', searchFile: 'C:/made-up/run/search.json',
  outDir: 'C:/made-up/run', scripts: 'C:/made-up/scripts', python: 'python', envFile: 'C:/made-up/job-search.env',
  bodiesDir: 'C:/made-up/bodies', lettersDir: 'C:/made-up/letters', tag: 't63', letters: 'asked',
  formRecord: 'C:/made-up/run/form.json', letterRecord: 'C:/made-up/run/letter.json',
  reviewRecord: 'C:/made-up/run/review.json', cvs: [{ variant: 'Backend', file: 'C:/made-up/cv-backend.pdf', use: '' }],
  companies: [{ name: 'Acme', jobs_file: 'C:/made-up/run/jobs/Acme.json' }] }
const job = (id, more) => ({ id, title: 'Engineer ' + id, apply_url: 'https://example.com/' + id, open: 'yes',
  action: 'apply', reason: 'fits', platform: 'Greenhouse', variant: 'Backend', salary: 0, letter_field: 'no',
  questions: [{ question: 'Notice period', kind: 'fact' }], must_haves: ['5 years of Java'], hires_in: [],
  read: 'full', requirements: [{ text: 'Java', place: 'must', level: 'hands_on' }], gaps: [], ...more })
const PLAIN = { company: 'Acme', jobs: [job('N1', {})] }
const LETTER = { company: 'Acme', jobs: [job('N1', { letter_field: 'yes' })] }
const ESSAY = { company: 'Acme', jobs: [job('N1', { questions: [{ question: 'Why us?', kind: 'free_text' }] })] }
const FILE = 'C:/made-up/run/Acme-1.json'
const wrote = (letters, drafts) => ({ file: FILE, letters, free_text: drafts, notes: '' })
// reply: what the form step answers (null: its own prompt, as the checks of 0.61.0 and 0.62.0 answer); written: what
// the writer answers (null: it failed). counted and marked: a count after the path and an employer's unreviewed
// mark, which nothing reads.
const CASES = {
  plain: { fit: PLAIN, reply: FILE },
  counted: { fit: PLAIN, reply: FILE + ' unkeyed: 0' },
  echo: { fit: PLAIN, reply: null },
  marked: { fit: PLAIN, args: { companies: [{ ...BASE.companies[0], unreviewed: true }] }, reply: FILE },
  letter: { fit: LETTER, reply: FILE, written: wrote(1, 0) },
  'letter-none': { fit: LETTER, reply: FILE, written: wrote(0, 0) },
  'writer-failed': { fit: LETTER, reply: FILE, written: null },
  draft: { fit: ESSAY, args: { draftAnswers: true }, reply: FILE, written: wrote(0, 1) },
}
const pipeline = async (items, ...stages) => {
  const out = []
  for (const item of items) {
    let r = item
    for (const stage of stages) r = await stage(r)
    out.push(r)
  }
  return out
}
// The script has a top-level return: it runs as the body of an async function, its export line a plain const.
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const body = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
const run = async c => {
  const seen = { labels: [], prompts: {}, options: {} }
  const agent = async (prompt, opts) => {
    const kind = String(opts.label).split(':')[0]
    const { label, phase, schema, ...options } = opts
    seen.labels.push(label)
    seen.prompts[kind] = prompt
    seen.options[kind] = options
    if (kind === 'prep-fit') return c.fit
    if (kind === 'prep-jobs') return c.reply === null ? prompt : c.reply
    if (kind === 'write-jobs') return c.written
    return { file: FILE, jobs_checked: 1, fixes: [], open_issues: [] }
  }
  const script = new AsyncFunction('args', 'agent', 'pipeline', body)
  seen.result = await script(JSON.parse(JSON.stringify({ ...BASE, ...(c.args || {}) })), agent, pipeline)
  return seen
}
const main = async () => {
  const out = {}
  for (const [name, c] of Object.entries(CASES)) out[name] = await run(c)
  fs.writeFileSync(outFile, JSON.stringify(out))
}
main().catch(e => { console.error(String((e && e.stack) || e)); process.exit(1) })
EOF
    node "$T/p63.js" "$S/../workflows/screen-and-prepare.js" "$T/n63-node.json" >"$T/n63-node.out" 2>&1
    NODE63=yes
else
    NODE63=
fi
cat >"$T/t63.py" <<'PYEOF'
import datetime
import json
import os
import re
import sys

part, tmp, plugin = sys.argv[1:4]
sys.path.insert(0, tmp)
sys.path.insert(0, f"{plugin}/scripts")
import f63  # noqa: E402  (the made-up record, run, pay figures and what the script check says of each job)

out = lambda name: open(f"{tmp}/n63-{name}.out", encoding="utf-8").read()  # noqa: E731
err = lambda name: open(f"{tmp}/n63-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
load = lambda path: json.load(open(path, encoding="utf-8"))  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
flat = lambda words: " ".join(words.split())  # noqa: E731
slash = lambda words: words.replace(chr(92), "/")  # noqa: E731
TODAY = datetime.date.today().isoformat()
NOT_REVIEWED = "{}: not reviewed: held for the next run"  # 0.62.0's line for a job whose review is not done
SUMMARY = "script check (reported only; the review agent decides): {} apply jobs, {} would pass, {} would not"
SYNCS = {"sync": "h63", "sync-other": "h63b", "sync-none": "h63c"}
NEVER = ("Never invent experience, numbers, skills or answers. Anything the record does not answer truthfully "
         "goes into needs. Never answer an ID number. Guarded items: date of birth (birth_date), street address "
         "(address), references, criminal record (criminal_record), relatives at the company (relatives), "
         'health. One that form_facts names gets the answer "from the profile" and no value (the session that '
         "fills the form types Jane Doe's own); every other one goes into needs.")
# Step 5 of the workflow and the form step's return as 0.62.0 has them, to the letter.
STEP_5 = ("  // 5. Review: Opus where a letter or a draft was written, else the plain review.\n"
          "  async r => {\n"
          "    if (!r.prepReply) return r\n"
          "    const step = r.written && (r.written.letters || r.written.free_text || r.written.failed) ? 'review' "
          ": 'review_plain'\n"
          "    const review = await agent(reviewPrompt(r.c, !!(r.written && r.written.failed)), opts(step, "
          "'review-jobs', r.c.name, 'Review', { schema: REVIEW_SCHEMA, agentType: 'cenk-jobs:reviewer' }))\n"
          "    return { ...r, review }\n"
          "  },\n"
          ")\n")
FORM_RETURN = "    return { ...r, prepReply: String(reply).slice(0, 300) }\n"


def rows(home="h63"):
    return {j["id"]: j for c in load(f"{tmp}/{home}/apply/targets.json")["companies"] for j in c["jobs"]}


def held(job):
    return job["status"] == "found" and "prep" not in job and job.get("unreviewed") == TODAY


def attached(job):
    return job["status"] == "pending" and "prep" in job and "unreviewed" not in job


def block(name):
    """(the script check's lines in a sync's output: the count, then one a job that would not pass; its other
    lines)."""
    said = out(name).splitlines()
    at = next(i for i, x in enumerate(said) if x.startswith("script check (reported only"))
    size = 1 + int(said[at].rsplit(", ", 1)[1].split()[0])
    return said[at:at + size], said[:at] + said[at + size:]


def private(text, name):
    """No pay figure and no answer of the fixture in a printed text."""
    assert not any(figure in text for figure in f63.FIGURES), name
    assert not any(value in text for value in f63.VALUES), name


def tree(folder):
    """{a file's path under the folder: its bytes}."""
    found = {}
    for where, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(where, name)
            found[slash(os.path.relpath(path, folder))] = open(path, "rb").read()
    return found


if part == "pay":
    import paylib
    cases = {"75000 EUR gross a year": (75000.0, "EUR", "year"), "75k EUR per year": (75000.0, "EUR", "year"),
             "EUR 75,000 a year": (75000.0, "EUR", "year"), "75.000 EUR yearly": (75000.0, "EUR", "year"),
             "450 EUR a day": (450.0, "EUR", "day"), "62.50 EUR an hour": (62.5, "EUR", "hour"),
             chr(0x20AC) + "6,667 a month": (6667.0, "EUR", "month"), "USD 87920 annually": (87920.0, "USD", "year"),
             f63.MONTH: (220000.0, "TRY", "month")}
    for text, want in cases.items():
        assert paylib.figure(text) == want, (text, paylib.figure(text))
    # Not exactly one amount, one currency and one period: not read, nothing guessed.
    for text in (f63.RANGE, "75000 EUR", "75000 a year", "$90000 a year", "75000 EUR a year plus VAT",
                 "75000 EUR a year (13 salaries)", "0 EUR a year", "75 000 EUR a year", "1.234,50 EUR a month",
                 "75000 EUR a year or 6250 EUR a month", "", None, 75000):
        assert paylib.figure(text) is None and paylib.typed_of(text) is None, text
    # The typed figure, in the figure's own currency and period; one already there stays.
    typed = {f63.PAY: f63.TYPED, "75000 EUR gross a year": 75000, "6,667 EUR a month": 7000, "62.50 EUR an hour": 65,
             f63.MONTH: f63.MONTH_TYPED, "USD 87920 annually": 90000}
    for text, want in typed.items():
        assert paylib.typed_of(text) == want and isinstance(paylib.typed_of(text), int), (text, paylib.typed_of(text))
elif part == "args":
    assert err("args") == err("args-next") == ["exit=0"], (err("args"), err("args-next"))
    A = load(f"{tmp}/r63/args.json")
    acme = next(c for c in A["companies"] if c["name"] == "Acme")
    jobs = {j["id"]: j for j in load(acme["jobs_file"])["jobs"]}
    # pay_typed right after pay: the figure rounded in its own currency and period; pay stays as it was.
    for i, (pay, typed) in {"K9": (f63.PAY, f63.TYPED), "K19": (f63.MONTH, f63.MONTH_TYPED)}.items():
        keys = list(jobs[i])
        assert jobs[i]["pay"] == pay and jobs[i]["pay_typed"] == typed, jobs[i]
        assert keys[keys.index("pay") + 1] == "pay_typed", keys
    # A figure that is not read (a range) gets none; a job with no pay figure gets none.
    assert jobs["K13"]["pay"] == f63.RANGE and "pay_typed" not in jobs["K13"], jobs["K13"]
    assert "pay" not in jobs["K2"] and "pay_typed" not in jobs["K2"], jobs["K2"]
    # One line counts the jobs whose figure was not read; no printed line and no argument holds a pay figure.
    said = out("args").splitlines()
    assert ("pay_typed not set for 1 job: the pay figure is not one amount, one currency and one period; the form "
            "step rounds it with fx.py") in said, said
    private(out("args") + "\n".join(err("args")), "workflow_args.py")
    private(open(f"{tmp}/r63/args.json", encoding="utf-8").read(), "args.json")
    # No argument of 0.62.0 is gone and none is new, before a sync and after one that held Beta Ltd's B1.
    again = load(f"{tmp}/r63n/args.json")
    assert rows()["B1"].get("unreviewed") == TODAY and [c["name"] for c in again["companies"]] == ["Beta Ltd",
                                                                                                  "Lambda Ltd"]
    known = {"name", "jobs_file", "text_files", "questions_files", "verdict", "ties", "screen", "screen_only", "known",
             "own", "quick", "lookup", "applied_jobs", "recheck"}  # the keys of an employer's entry at 0.62.0
    for args in (A, again):
        assert all(set(c) <= known for c in args["companies"]), [sorted(c) for c in args["companies"]]
elif part == "review":
    assert err("sync") == ["exit=0"] and "Traceback" not in out("sync"), err("sync")
    jobs, (_, said) = rows(), block("sync")
    # 0.62.0's handling. A review agent's "done" gets its prep (every job of Acme, B2, G1); so does a job of a file
    # of before 0.44.1 (I1) and of a fit result alone (Q1), neither with a review. Its "due" is held (B1, G2); so
    # is a job the form step wrote no review for (B6) and every job of a file that is no JSON (T1).
    for i in f63.PENDING:
        assert attached(jobs[i]), (i, jobs[i])
    assert jobs["B2"]["prep"]["review"] == jobs["G1"]["prep"]["review"] == "done"
    assert "review" not in jobs["I1"]["prep"] and "review" not in jobs["Q1"]["prep"]
    # 0.63.0's hardening: a review that is anything but exactly "done" is held too ("Done", "", null).
    assert [f63.RUN["Beta Ltd"][1][n]["review"] for n in (2, 3, 4)] == ["Done", "", None]
    for i in f63.HELD:
        assert held(jobs[i]), (i, jobs[i])
    assert [x for x in said if ": not reviewed: " in x] == [NOT_REVIEWED.format(i) for i in f63.HELD], said
    queue = [x.split(" | ")[0] for x in said if " | apply | " in x]
    assert sorted(queue) == sorted(f63.PENDING), queue
elif part == "check":
    lines, rest = block("sync")
    # One count line, then one line a job that would not pass, in the order checked: the reason, with its key.
    want = [f"{i}: {why}" for i, why in f63.CHECK if why]
    assert len(f63.CHECK) == 48 and len(want) == 34, (len(f63.CHECK), len(want))
    assert lines == [SUMMARY.format(48, 14, 34)] + want, lines
    said = dict(f63.CHECK)
    # Nothing found: every keyed answer equals the record (blanks apart, the key with or without form_answers.),
    # the salary is 0 or the job's pay_typed, a select's answer is one of its options.
    assert all(said[i] == "" for i in ("K1", "K8", "K10", "K13", "K19", "W0", "S2")), said
    # A differing keyed answer, an unkeyed one, a key the record lacks or holds pending, no text to compare.
    assert said["K2"] == "form_answers.notice_period differs from the record" and said["K3"] == f63.NO_KEY
    assert said["K4"] == "form_answers.visa_sponsor is not in the record" and said["K5"].endswith("not in the record")
    assert said["K7"] == "form_answers.team_size cannot be compared (not a text)"
    # A pledge answered: marked by the fit check, or by its words. A select's answer outside its options.
    assert said["P1"] == said["P2"] == "a pledge is answered"
    assert said["S1"] == "form_answers.work_mode is not one of its select's options"
    assert said["S3"] == "an answer is not one of its select's options"
    # The input of the review is reported for its pledge. Its visa answer alone is not: it equals the record under
    # the key it names, which is why the check only reports.
    assert said["P3"] == "a pledge is answered" and said["P4"] == ""
    assert f63.RUN["Acme"][1][[j["id"] for j in f63.RUN["Acme"][1]].index("P4")]["answers"][0]["key"] == \
        "willing_to_relocate"
    # Reported only. A job the check finds something in has its prep, as the review agent's "done" says; a job it
    # finds nothing in is held, as the review agent's "due" says; no stored prep holds a mark of the check.
    jobs = rows()
    found = [i for i, why in f63.CHECK if why and i != "G2"]
    assert len(found) == 33 and all(attached(jobs[i]) for i in found), found
    assert said["B1"] == "" and held(jobs["B1"])
    # 0.67.0: sync writes platform_key, cv_variant and mode_key beside platform, variant and setup.
    assert all(set(j.get("prep", {})) <= set(f63.fit("x")) | set(f63.prep("x", [])) | {"grade", "score"}
               | {"platform_key", "cv_variant", "mode_key"} for j in jobs.values())
    # No pay figure and no answer in any line of the three syncs.
    for name in SYNCS:
        private(out(name) + "\n".join(err(name)), name)
elif part == "guarded":
    said = dict(f63.CHECK)
    lines, _ = block("sync")
    # By its key, by the question's own words, and by each other wording; "work for" alone asks no relative.
    assert said["K18"] == said["K6"] == f63.GUARD.format("date of birth")
    assert len(f63.WORDS) == 11 and {item for _, item in f63.WORDS} == {
        "date of birth", "criminal record", "relatives at the company", "health", "street address"}
    for n, (question, item) in enumerate(f63.WORDS, 1):
        assert f"W{n}: {f63.GUARD.format(item)}" in lines, (question, item)
    assert said["W0"] == "" and not any(x.startswith("W0: ") for x in lines)
    # The list is the one of the workflow's own sentence, each item with its profile key.
    import profilelib
    source = read("scripts/track.py")
    block_ = source[source.index("GUARDED = {\n") + len("GUARDED = "):]
    guarded = eval(block_[:block_.index("\n}\n") + 2])
    sentence = re.search(r"Guarded items: (.*?)\. One that form_facts names", read("workflows/screen-and-prepare.js"))
    named = [re.fullmatch(r"(.+?)(?: \((\w+)\))?", item).groups() for item in sentence.group(1).split(", ")]
    assert [(key or label, label) for label, key in named] == [(k, v[0]) for k, v in guarded.items()], named
    assert tuple(guarded) == profilelib.FORM_FACTS, tuple(guarded)
    assert all(re.search("(?i)" + words, label) for label, words in guarded.values()), guarded
elif part == "same":
    for name in SYNCS:
        assert err(name) == ["exit=0"] and "Traceback" not in out(name), (name, err(name))
    blocks = {name: block(name) for name in SYNCS}
    # The script check finds other things against another record, and everything against one it cannot read.
    assert blocks["sync"][0][0] == SUMMARY.format(48, 14, 34)
    assert blocks["sync-other"][0][0] == SUMMARY.format(48, 1, 47), blocks["sync-other"][0][0]
    assert blocks["sync-none"][0] == [SUMMARY.format(48, 0, 48)] + [
        f"{i}: the master record cannot be read" for i, _ in f63.CHECK], blocks["sync-none"][0][:3]
    # Whatever it finds, the tracker is the same to the byte, every other line of the sync is the same, and the
    # run's folder (the prepared files, the jobs files, the arguments) is as it was before the sync.
    trackers = [open(f"{tmp}/{home}/apply/targets.json", "rb").read() for home in SYNCS.values()]
    assert trackers[0] == trackers[1] == trackers[2] and len(trackers[0]) > 20000, len(trackers[0])
    assert blocks["sync"][1] == blocks["sync-other"][1] == blocks["sync-none"][1], blocks["sync-other"][1][:5]
    before, after = tree(f"{tmp}/r63-before"), tree(f"{tmp}/r63")
    assert before == after and len(before) > 10 and "acme-1.json" in before and "jobs/Acme.json" in before, len(before)
elif part == "agent":
    assert os.path.isfile(f"{tmp}/n63-node.json"), open(f"{tmp}/n63-node.out", encoding="utf-8").read()[:800]
    N = load(f"{tmp}/n63-node.json")
    labels = lambda name: [x.split(":")[0] for x in N[name]["labels"]]  # noqa: E731
    plain = {"model": "sonnet", "effort": "low", "agentType": "cenk-jobs:reviewer"}
    # As at 0.62.0, the review agent starts for every employer whose form step named its file: the plain review
    # where nothing was written (whatever the form step's reply says after the path, whatever the employer's
    # entry holds), the review agent's own model where a letter or a draft was written or the writer failed.
    for name in ("plain", "counted", "echo", "marked"):
        assert labels(name) == ["prep-fit", "prep-jobs", "review-jobs"], (name, labels(name))
        assert N[name]["options"]["review-jobs"] == plain, name
    assert labels("letter-none") == ["prep-fit", "prep-jobs", "write-jobs", "review-jobs"], labels("letter-none")
    assert N["letter-none"]["options"]["review-jobs"] == plain
    for name in ("letter", "draft", "writer-failed"):
        assert labels(name) == ["prep-fit", "prep-jobs", "write-jobs", "review-jobs"], (name, labels(name))
        assert N[name]["options"]["review-jobs"] == {"agentType": "cenk-jobs:reviewer"}, name
    assert len(N) == 8 and all(case["result"][0]["review"]["jobs_checked"] == 1 for case in N.values())
    assert "THE WRITER FAILED for this employer" in N["writer-failed"]["prompts"]["review-jobs"]
    assert "THE WRITER FAILED" not in N["letter"]["prompts"]["review-jobs"]
    # The text of step 5 and of the form step's return is 0.62.0's, to the letter; nothing of a script standing in
    # for the review agent is in the script.
    script = read("workflows/screen-and-prepare.js")
    assert STEP_5 in script and FORM_RETURN in script
    for words in ("allKeyed", "r.keyed", "unreviewed", "unkeyed", "by: 'track.py sync'"):
        assert words not in script, words
elif part == "prompts":
    N = load(f"{tmp}/n63-node.json")
    form, write = N["plain"]["prompts"]["prep-jobs"], N["letter"]["prompts"]["write-jobs"]
    drafts, review = N["draft"]["prompts"]["write-jobs"], N["letter"]["prompts"]["review-jobs"]
    # The form step: each answer of a form answer's value names its key; pay_typed is the salary where the fit
    # check's salary is the pay figure's amount, and fx.py runs for any other; its reply is the file's path.
    for words in ('Each answer that is the value of form_answers.<key> word for word names that key as its key '
                  '(example: {"question": "Notice period", "answer": "1 month", "key": "notice_period"}), and every '
                  "other answer (from another part of the record, reworded, a part of a value, a select's option in "
                  "other words) has no key.",
                  "A job with pay_typed (beside its field pay in C:/made-up/run/jobs/Acme.json: its pay figure "
                  "rounded up until its significant part ends in 0 or 5) whose salary from the fit check is that pay "
                  "figure's amount and whose form asks pay in that pay figure's "
                  'currency, or names none: its salary is pay_typed, with no "python" -I "C:/made-up/scripts/fx.py".',
                  "Any other salary (it is not the pay figure's amount, the form's currency differs, or the job has "
                  "no pay_typed) keeps its value from "
                  'the fit check and becomes the figure the form gets: run "python" -I "C:/made-up/scripts/fx.py" '):
        assert words in form, words
    assert form.endswith("Write it with the Write tool (UTF-8), never with Python in the shell. Then reply with one "
                         "line: the file path."), form[-200:]
    assert "unkeyed" not in form
    # The schema the form step writes by: an answer may name its key; question and answer are required, as before.
    schema = form[form.index("exactly the fields of this schema: "):].split(": ", 1)[1].split("\nThe file: ")[0]
    schema = json.loads(schema)
    answer = schema["properties"]["jobs"]["items"]["properties"]["answers"]["items"]
    assert answer["properties"]["key"] == {"type": "string"} and answer["required"] == ["question", "answer"], answer
    assert schema["properties"]["jobs"]["items"]["properties"]["review"]["enum"] == ["due", "done"]
    # No prompt asks to prove that the file parses; only the reviewer, who has the tool, is told to use Edit.
    for name, prompt in (("form", form), ("write", write), ("drafts", drafts), ("review", review)):
        assert "prove it parses" not in prompt and "json.load" not in prompt, name
        assert ("Edit tool" in prompt) is (name == "review"), name
        assert prompt.count(NEVER) == 1, name
    agents = {name: read(f"agents/{name}.md") for name in ("former", "writer", "reviewer")}
    tools = {name: re.search(r"(?m)^tools: (.*)$", text).group(1).split(", ") for name, text in agents.items()}
    assert "Edit" not in tools["former"] and "Edit" not in tools["writer"] and "Edit" in tools["reviewer"], tools
    # The letter's paths are written by the script, for the writer and for the reviewer.
    for words in ('--out-dir "C:/made-up/letters/t63-<job id>" --write-back (the company and the role come from '
                  "that file: never type them into the command); it prints the PDF path, or fails loudly if it "
                  "could not write it, and writes both paths into that job's letter_txt and letter_pdf itself: "
                  "never type them into the JSON. One such command at a time.",
                  "Never change the JSON file yourself: the letter command writes the two paths, and nothing else "
                  "in it is yours."):
        assert words in write, words
    assert "Put both paths" not in write and "Put both paths" not in drafts
    assert ("Change the JSON file only for the free-text answers and a need this prompt names: read it again first "
            "(a letter command changes it), then write it whole with the Write tool (UTF-8), never with Python in "
            "the shell. Never change a job's action or review, its letter_txt or letter_pdf, answers you did not "
            "write, or the needs you did not answer.") in drafts
    for words in ('--out-dir "<the same out-dir>" --write-back (it writes letter_txt and letter_pdf into that job '
                  "itself: never type them), and correct what else is wrong in the JSON with the Edit tool (UTF-8), "
                  "never with Python in the shell.",
                  '3. Once a job is checked (and fixed where needed), set its review to "done". A job you could not '
                  'check keeps "due".'):
        assert words in review, words
elif part == "letter":
    folder = f"{tmp}/l63"
    before = [f63.prep("L1", [f63.NOTICE], title="Ing" + chr(233) + "nieur"), f63.prep("L2", [f63.MOVE])]
    first, second = out("letter-1").splitlines(), out("letter-2").splitlines()
    assert err("letter-1") == err("letter-2") == ["exit=0"], (err("letter-1"), err("letter-2"))
    # The first run prints the PDF's path, as before, and says what it wrote; the PDF is there.
    assert len(first) == 2 and os.path.samefile(os.path.dirname(first[0]), f"{folder}/out"), first
    assert first[0].endswith("-Cover-Letter-Acme.pdf") and open(first[0], "rb").read().startswith(b"%PDF"), first
    assert first[1] == "letter_txt and letter_pdf written into job L1 of acme-1.json", first
    # Both paths in that job, with forward slashes; every other field and the other job as they were; the accent
    # kept; the file is still JSON with its indent.
    after = load(f"{folder}/after-1.json")
    paths = {"letter_txt": slash(os.path.normpath(f"{folder}/body.txt")), "letter_pdf": slash(first[0])}
    assert after == {"company": "Acme", "jobs": [dict(before[0], **paths), before[1]]}, after
    text = open(f"{folder}/after-1.json", encoding="utf-8").read()
    assert chr(92) not in text and "Ing" + chr(233) + "nieur" in text, text[:80]
    assert text.splitlines()[1].startswith(' "'), text[:80]
    # The second run writes nothing: the file is the same to the byte, and the script says so.
    assert second == [first[0], "unchanged: job L1 of acme-1.json already holds both paths"], second
    same = lambda a, b: open(f"{folder}/{a}", "rb").read() == open(f"{folder}/{b}", "rb").read()  # noqa: E731
    assert same("after-1.json", "after-2.json") and not os.path.exists(f"{folder}/acme-1.json.tmp")
    # The call forms of before: --job-file without --write-back prints the path and leaves the file alone; so does
    # --company and --role, which --write-back never goes with; an unknown job writes nothing.
    assert err("letter-plain") == ["exit=0"] and len(out("letter-plain").splitlines()) == 1, out("letter-plain")
    assert same("after-2.json", "acme-1.json") and load(f"{folder}/acme-1.json")["jobs"][1] == before[1]
    assert err("letter-typed") == ["exit=0"] and out("letter-typed").strip().endswith("-Cover-Letter-Acme.pdf")
    assert err("letter-refused") == ["--write-back goes with --job-file <prepared json> --job <id>: it writes into "
                                     "that file", "exit=1"], err("letter-refused")
    assert out("letter-refused") == "" and not os.path.exists(f"{folder}/out4")
    refused = err("letter-nojob")
    assert out("letter-nojob") == "" and refused[-1] == "exit=1" and "no job 'NOPE'" in refused[0], refused
    # A file in one line is written with an indent, and holds what it held plus the two paths.
    line = load(f"{folder}/one-line.json")
    assert err("letter-line") == ["exit=0"] and line["jobs"][0] == before[0], err("letter-line")
    assert {k: v for k, v in line["jobs"][1].items() if not k.startswith("letter_")} == \
        {k: v for k, v in before[1].items() if not k.startswith("letter_")} and line["jobs"][1]["letter_pdf"], line
    # A file that is no JSON any more, or no prepared-jobs file any more, once the PDF is printed: the PDF's path,
    # then one line and exit 1, no traceback; the file as the other program left it, no temporary file beside it.
    for name, file, left, words in (
            ("letter-broken", "broken.json", "{", ": not readable as JSON any more (JSONDecodeError): the PDF is "
                                                  "written, letter_txt and letter_pdf are not written back"),
            ("letter-nojobs", "no-jobs.json", "[]", ": not a prepared-jobs file any more: the PDF is written, "
                                                    "letter_txt and letter_pdf are not written back")):
        said, printed = err(name), out(name).splitlines()
        assert len(said) == 2 and said[1] == "exit=1" and "Traceback" not in said[0], (name, said)
        assert slash(said[0]).endswith(f"/l63/{file}{words}"), (name, said[0])
        assert len(printed) == 1 and open(printed[0], "rb").read().startswith(b"%PDF"), (name, printed)
        assert open(f"{folder}/{file}", encoding="utf-8").read() == left and not os.path.exists(
            f"{folder}/{file}.tmp"), name
elif part == "text":
    tools = flat(read("RULES/tools.md"))
    for words in ("sync (a screening run's journal; then a script check of the prepared answers, reported only: the "
                  "keyed answers against the record, a pledge, a select's options, the guarded items, the salary. "
                  "It changes no job. Example: `J7: form_answers.notice_period differs from the record`)",
                  "Each job with a pay figure gets `pay_typed` beside `pay` in its employer's jobs file",
                  "Who reviews a prepared job: the review agent, every one, as before 0.63.0; `track.py sync` holds a "
                  "job whose review is not `done`. Its script check only reports: an answer that equals the record "
                  "under its key may still answer another question.",
                  "with `--write-back` it writes `letter_txt` and `letter_pdf` into that job of the file",
                  "The funnel's form step runs it only where the salary is not the job's pay figure, the form's "
                  "currency is not that figure's, or "
                  "the job has no `pay_typed`."):
        assert words in tools, words
    search = flat(read("skills/search/SKILL.md"))
    assert "then the form answers, the letter and the review. Then `track.py sync <journal>`" in search
    assert "its `script check` lines are reported only and change no job: the review agent reviewed each one" in search
    helped = flat(read("scripts/track.py"))
    for words in ('then a script check of the prepared answers, reported only: one count line, and a line a job '
                  'that would not pass. Example: "J7: form_answers.notice_period differs from the record"',
                  'From 0.63.0 a review that is anything but exactly "done" is held the same way',
                  "It changes no job's review, holds and releases nothing, writes no file and never changes the "
                  "exit code: the review agent reviews every prepared job, as before.",
                  "a keyed answer that equals the record is NOT proof that its key fits the question",
                  "NOT proof that the key fits its question, which is why this check only reports."):
        assert words in helped, words
    for name, words in (("make_letter_pdf", "--job-file <file> --job <id> --write-back: also writes the body's path "
                                            "and the PDF's into that job of the file"),
                        ("make_letter_pdf", "a file that is no JSON any more once the PDF is built: one line and "
                                            "exit 1, the paths not written"),
                        ("workflow_args", "gets pay_typed beside it in that file"),
                        ("paylib", "typed_of() rounds it in its own currency and period"),
                        ("trackerlib", "A file that cannot be read or is no JSON is no result"),
                        ("careerlib", "track.py sync compares a prepared answer with")):
        assert words in flat(read(f"scripts/{name}.py")), (name, words)
    assert "unreviewed" not in read("scripts/workflow_args.py")
    script = read("workflows/screen-and-prepare.js")
    assert "answers[].key (0.63.0)" in script and "prove it parses" not in script and "JSON_FILE" not in script
else:
    sys.exit(f"no part {part}")
PYEOF
t63() { "$PY" -I "$T/t63.py" "$1" "$T" "$S/.."; }
check "paylib 0.63.0: a pay figure's text is read only with one amount, currency and period; typed in its own" \
    t63 pay
check "workflow_args 0.63.0: pay_typed beside pay; a figure not read is counted; no pay figure printed; no new key" \
    t63 args
check "sync 0.63.0: review as at 0.62.0 (done: a prep; due, none after a form step, no JSON: held); not done is held" \
    t63 review
check "sync 0.63.0: the script check's count and one line a job that would not pass; reported only; no value" \
    t63 check
check "sync 0.63.0: a guarded item by key, by its words and by other wordings; the list is the workflow's sentence" \
    t63 guarded
check "sync 0.63.0: whatever the script check finds, the tracker and the run's files are the same to the byte" \
    t63 same
if [ -n "$NODE63" ]; then
    check "workflow 0.63.0: the review agent starts for every employer and on the same models, as at 0.62.0" \
        t63 agent
    check "workflow 0.63.0: the form prompt names keys and pay_typed; --write-back; no parse proof; same sentences" \
        t63 prompts
else
    echo "SKIP workflow review agent and prompts 0.63.0: no node"
fi
check "make_letter_pdf 0.63.0: --write-back writes both paths once; a file broken meanwhile is one line, exit 1" \
    t63 letter
check "0.63.0 text: the tools rule, the search skill, the scripts' help, the workflow's arguments" t63 text
# --- 0.64.0 (the plan's commit 12): the search prints counts and exceptions ---
# h64e: a search file of three made-up employers (one excluded by the person's decision, one a possible match of a
# saved employer, one never checked) for employer.py check --brief and workflow_args.py --script; h64c and h64l: the
# collector on a made-up Greenhouse board and two refused Lever boards (--from), then searches.py due; h64s, h64n,
# h64o: one run's journal for track.py sync, then variants.py funnel with the counts, with nothing, with the list.
for h64 in h64e h64c; do mkhome "$T/$h64" flat; done
for h64 in h64s; do mkhome "$T/$h64" old; done
cat >"$T/f64.py" <<'PYEOF'
import json
import os
import sys

link = lambda n: f"https://boards.greenhouse.io/acme/jobs/{n}"  # noqa: E731
REQS = [{"text": "Java", "place": "must", "level": "hands_on"}]


def fit_job(i, **more):
    return dict({"id": i, "title": "Engineer " + i, "apply_url": "https://example.com/" + i.lower(), "open": "yes",
                 "action": "apply", "reason": "fits", "platform": "Greenhouse", "variant": "Backend", "salary": 0,
                 "letter_field": "no", "questions": [], "must_haves": ["Java"], "hires_in": [], "read": "full",
                 "requirements": REQS, "gaps": []}, **more)


HARD = [{"kind": "hard", "what": "on-site in Oslo"}]
# The run: Epsilon Co's E1 fits (high); Gamma Inc's J3 is a hard gap, so its fit check stops it; Gamma Inc's cheap
# check started and returned nothing.
FITS = {"Epsilon Co": [fit_job("E1")],
        "Gamma Inc": [fit_job("J3", action="skip", reason="on-site in Oslo", gaps=HARD)]}
COUNTS = {"employers": 2, "fit_ran": 2, "fit_stops": 1, "quick_ran": 1, "quick_stops": 0, "failed": [],
          "grades": {"high": 1, "hard": 1}}
# A long-shot to apply to (two soft gap kinds), cut by LONG_SHOTS_PER_DAY=0; a cheap check that finds a direct
# defence tie, which the rules of that run exclude.
LONG_SHOT = fit_job("D1", gaps=[{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "staff role"}])
QUICK_EXCLUDE = {"verdict": "allow", "hits": [], "ties": [], "notes": "", "checks": [
    {"category": "defence", "status": "flagged", "level": "direct", "fact": "made up",
     "source_url": "https://example.com/d"}]}
LISTED = [{"name": "Epsilon Co", "route": "not-screened", "fits": 1, "fit_ran": True, "quick_ran": False},
          {"name": "Gamma Inc", "route": "no-fit", "fits": 0, "fit_ran": True, "quick_ran": True},
          dict(COUNTS, counts=True)]


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def main(mode, home, *more):
    if mode == "employers":
        write(f"{home}/apply/employer-checks.json", {"_about": "made up", "employers": {
            "Acme Defence Systems": {"checks": {}, "verdict": "exclude", "verdict_date": "2026-11-01",
                                     "decisions": [{"date": "2026-11-02", "verdict": "exclude",
                                                    "category": "defence"}]},
            "Acme Arms Ltd": {"checks": {}, "verdict": "exclude", "verdict_date": "2026-11-01",
                              "decisions": [{"date": "2026-11-02", "verdict": "exclude",
                                             "category": "defence-industry"}]},
            "Examplia Internet GmbH": {"checks": {}, "verdict": "allow", "verdict_date": "2026-11-01"}}})
        write(f"{home}/apply/targets.json", {"jobs": [
            {"id": "X1", "company": "Acme Defence Systems", "title": "Engineer", "url": "https://example.com/x1",
             "status": "found", "note": ""},
            {"id": "X2", "company": "Acme Defence Systems", "title": "Lead", "url": "https://example.com/x2",
             "status": "submitted", "note": "sent", "applied": "2026-11-20"},
            {"id": "X5", "company": "Acme Arms Ltd", "title": "Engineer", "url": "https://example.com/x5",
             "status": "found", "note": ""},
            {"id": "X3", "company": "Examplia", "title": "Engineer", "url": "https://example.com/x3",
             "status": "found", "note": ""},
            {"id": "X4", "company": "Zetaxample Labs", "title": "Engineer", "url": "https://example.com/x4",
             "status": "found", "note": ""}]})
        job = lambda i, name: {"id": i, "title": "Engineer", "url": f"https://example.com/{i.lower()}",  # noqa: E731
                               "location": "Rome, Italy", "date": "2026-11-28", "found_by": "script:greenhouse:acme",
                               "apply_url": f"https://example.com/{i.lower()}"}
        write(more[0], {"companies": [
            {"name": "Acme Defence Systems", "jobs": [job("X1", ""), job("X2", ""), job("X9", "")]},
            {"name": "Acme Arms Ltd", "jobs": [job("X5", "")]},
            {"name": "Examplia", "jobs": [job("X3", "")]}, {"name": "Zetaxample Labs", "jobs": [job("X4", "")]}]})
        write(more[1], {"Zetaxample Labs": {"verdict": "undecided", "why": "no single Wikidata item matches the name"}})
    elif mode == "board":  # one Greenhouse board; two Lever boards that answer 429
        src = more[0]
        posting = lambda n, title, place: {  # noqa: E731
            "title": title, "location": {"name": place}, "absolute_url": link(n),
            "first_published": "2026-11-27T08:00:00Z", "content": "&lt;p&gt;Build things.&lt;/p&gt;"}
        write(f"{src}/greenhouse-acme.json", {"jobs": [
            posting(101, "Backend Engineer", "Rome, Italy"), posting(102, "Sales Engineer", "Rome, Italy"),
            posting(103, "Platform Engineer", "Rome, Italy"), posting(104, "Data Engineer", "Rome, Italy")]})
        for board in ("beta", "gamma"):
            write(f"{src}/lever-{board}.status", "429")
        write(f"{home}/apply/search-rules.json", {"no": "sales"})
    elif mode == "sync":  # the run's journal; Gamma Inc's cheap check started and returned nothing
        tmp = more[0]
        rows = []
        for n, (name, jobs) in enumerate(FITS.items()):
            rows += [{"type": "started", "agentId": f"f{n}", "label": "prep-fit:" + name},
                     {"type": "result", "agentId": f"f{n}", "result": {"company": name, "jobs": jobs}}]
        rows.append({"type": "started", "agentId": "q1", "label": "excl-quick:Gamma Inc"})
        write(f"{tmp}/j64.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        write(f"{tmp}/counts64.json", COUNTS)
        write(f"{tmp}/list64.json", LISTED)
    elif mode == "exact":  # one run as the workflow stub runs it (p64.js, case exact): a fit cut, a cheap exclusion
        tmp = more[0]
        data = json.load(open(f"{home}/apply/targets.json", encoding="utf-8"))
        data["companies"] += [{"name": n, "verdict": "", "jobs": [{"id": i, "title": "Engineer", "status": "found",
                                                                    "url": f"https://example.com/{i.lower()}",
                                                                    "outcome": ""}]}
                              for n, i in (("Delta Co", "D1"), ("Omega Co", "O9"))]
        write(f"{home}/apply/targets.json", data)
        write(f"{home}/apply/employer-rules.json", {"categories": {"defence": {"action": "exclude"}}})
        rows = [{"type": "started", "agentId": "d1", "label": "prep-fit:Delta Co"},
                {"type": "result", "agentId": "d1", "result": {"company": "Delta Co", "jobs": [LONG_SHOT]}},
                {"type": "started", "agentId": "o1", "label": "excl-quick:Omega Co"},
                {"type": "result", "agentId": "o1", "result": QUICK_EXCLUDE}]
        write(f"{tmp}/jx64.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    elif mode == "runs":  # run A: two cheap checks, one excluding; run B: an employer check alone, and its 0/0
        tmp = more[0]
        rows = [{"type": "started", "agentId": "a1", "label": "excl-quick:Acme Corp"},
                {"type": "result", "agentId": "a1", "result": dict(QUICK_EXCLUDE, verdict="exclude")},
                {"type": "started", "agentId": "a2", "label": "excl-quick:Gamma Inc"},
                {"type": "result", "agentId": "a2", "result": {"verdict": "allow", "hits": [], "ties": [],
                                                               "checks": [], "notes": ""}}]
        write(f"{tmp}/ja64.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        rows = [{"type": "started", "agentId": "b1", "label": "excl-screen:Epsilon Co"},
                {"type": "result", "agentId": "b1", "result": {"verdict": "allow", "hits": [], "ties": [],
                                                               "checks": [], "notes": ""}}]
        write(f"{tmp}/jb64.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        write(f"{tmp}/countsb64.json", dict(COUNTS, employers=1, fit_ran=0, fit_stops=0, quick_ran=0, quick_stops=0,
                                            grades={}))
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f64() { "$PY" -I "$T/f64.py" "$@"; }
# run64 <name> <command ...>: the command's stdout in n64-<name>.out; its stderr, then its exit code, in n64-<name>.err.
run64() { name64=$1; shift; "$@" >"$T/n64-$name64.out" 2>"$T/n64-$name64.err"; echo "exit=$?" >>"$T/n64-$name64.err"; }
c64() { "$PY" -I "$S/collect_postings.py" "$@" --env "$ENVF"; }
v64() { "$PY" -I "$S/variants.py" "$@" --env "$ENVF"; }
w64() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" "$@" --env "$ENVF"; }
# The employer check of a search file: brief alone, then with --record twice; the run script with the lookup.
use "$T/h64e"
mkdir -p "$T/r64"
f64 employers "$H" "$T/r64/search.json" "$T/r64/lookup.json"
cp "$H/apply/targets.json" "$T/t64-before.json"
run64 brief employer check --file "$T/r64/search.json" --brief
cp "$H/apply/targets.json" "$T/t64-brief.json"
run64 record employer check --file "$T/r64/search.json" --brief --record
cp "$H/apply/targets.json" "$T/t64-record.json"
run64 record2 employer check --file "$T/r64/search.json" --brief --record
run64 one employer check "Examplia"
run64 lonely employer check "Examplia" --record
run64 script w64 --search "$T/r64/search.json" --lookup "$T/r64/lookup.json" --script "$T/r64/run.js"
# The collector: the same folder twice, read by default and with --list.
use "$T/h64c"
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
searches add "Beta jobs" "engineer" source=lever board=beta >/dev/null 2>&1
searches add "Gamma jobs" "engineer" source=lever board=gamma >/dev/null 2>&1
track add S1 "Acme" "Platform Engineer" "https://boards.greenhouse.io/acme/jobs/103" >/dev/null 2>&1
f64 board "$H" "$T/r64-src"
cp -R "$T/h64c" "$T/h64l"
mkdir -p "$T/r64c" "$T/r64l"
run64 collect c64 --since 2026-11-01 --from "$T/r64-src" --out "$T/r64c/search.json" --add
use "$T/h64l"
run64 collect-list c64 --since 2026-11-01 --from "$T/r64-src" --out "$T/r64l/search.json" --add --list
# searches.py due: the day's first call whole, then counts; --all; a new hold whole at once.
use "$T/h64c"
"$PY" -I "$S/career_view.py" scope --set any_mode_places=Springfield --env "$ENVF" >/dev/null 2>&1
searches add "LinkedIn Berlin" "engineer" source=linkedin place=Berlin mode=any >/dev/null 2>&1
run64 due1 searches due
run64 due2 searches due
cp "$H/apply/searches-due.json" "$T/sd64-before.json"
run64 due-all searches due --all
cp "$H/apply/searches-due.json" "$T/sd64-all.json"
run64 due3 searches due
searches hold remotive "a made-up refusal, 2026-11-29" >/dev/null 2>&1
run64 due4 searches due
cp "$H/apply/searches-due.json" "$T/sd64-4.json"
run64 due-json searches due --json
cp "$H/apply/searches-due.json" "$T/sd64-json.json"
# track.py sync logs the run's funnel row once; variants.py funnel then completes it (counts, or the list).
use "$T/h64s"
f64 sync "$H" "$T"
cp -R "$T/h64s" "$T/h64n"
cp -R "$T/h64s" "$T/h64o"
run64 sync track sync "$T/j64.jsonl"
run64 sync-again track sync "$T/j64.jsonl"
cp "$H/apply/usage-log.jsonl" "$T/u64-before.jsonl"
run64 funnel v64 funnel "$T/counts64.json"
cp "$H/apply/usage-log.jsonl" "$T/u64-once.jsonl"
run64 funnel-again v64 funnel "$T/counts64.json"
cp "$H/apply/usage-log.jsonl" "$T/u64-twice.jsonl"
run64 sync-all track sync "$T/j64.jsonl" --all
use "$T/h64n"
run64 sync-none track sync "$T/j64.jsonl" --no-funnel
run64 funnel-none v64 funnel "$T/counts64.json"
use "$T/h64o"
run64 sync-old track sync "$T/j64.jsonl"
run64 funnel-list v64 funnel "$T/list64.json"
# The same run as the workflow stub's case exact: sync's counts are the workflow's.
mkhome "$T/h64x" old
use "$T/h64x"
echo "EMPLOYER_RULES=apply/employer-rules.json" >>"$ENVF"
for k64 in APPLY_FITS=high LONG_SHOTS_PER_DAY=0 WEAK_PER_DAY=0; do
    "$PY" -I "$S/choices.py" set "$k64" --env "$ENVF" >/dev/null 2>&1
done
f64 exact "$H" "$T"
run64 sync-exact track sync "$T/jx64.jsonl"
# Run A's sync row of today (no fit, two cheap checks), then run B: an employer check alone, whose counts are 0/0.
mkhome "$T/h64a" old
use "$T/h64a"
f64 runs "$H" "$T"
run64 sync-a track sync "$T/ja64.jsonl"
run64 sync-b track sync "$T/jb64.jsonl"
cp "$H/apply/usage-log.jsonl" "$T/u64a-before.jsonl"
run64 funnel-b v64 funnel "$T/countsb64.json"
if command -v node >/dev/null 2>&1; then
    # The workflow as it is and the run script workflow_args.py wrote, run with an agent that answers at once (as
    # the 0.61.0 and 0.62.0 checks run it): what each returns.
    cat >"$T/p64.js" <<'EOF'
const fs = require('fs')
const [file, runFile, outFile] = process.argv.slice(2)
const BASE = { masterRecord: 'C:/made-up/career.json', searchFile: 'C:/made-up/run/search.json',
  outDir: 'C:/made-up/run', scripts: 'C:/made-up/scripts', python: 'python', envFile: 'C:/made-up/job-search.env',
  bodiesDir: 'C:/made-up/bodies', lettersDir: 'C:/made-up/letters', tag: 't64', person: 'Jane Doe',
  order: 'employer-first',
  companies: [{ name: 'Acme' }, { name: 'Beta Ltd' }, { name: 'Gamma Inc', quick: true, lookup: 'made up' }] }
const REQS = [{ text: 'Java', place: 'must', level: 'hands_on' }]
const job = (id, more) => ({ id, title: 'Engineer ' + id, apply_url: 'https://example.com/' + id, open: 'yes',
  action: 'apply', reason: 'fits', platform: 'Greenhouse', variant: 'Backend', salary: 0, letter_field: 'no',
  questions: [], must_haves: ['Java'], hires_in: [], read: 'full', requirements: REQS, gaps: [], ...more })
// Acme: one high fit; Beta Ltd: a hard gap only (a fit stop); Gamma Inc: no fit answer (failed).
const FITS = { Acme: [job('A1', {})],
  'Beta Ltd': [job('B1', { action: 'skip', gaps: [{ kind: 'hard', what: 'Oslo' }] })],
  'Delta Co': [job('D1', { gaps: [{ kind: 'stack', what: 'Go' }, { kind: 'scope', what: 'staff role' }] })] }
// Case exact: the run of fixture f64.py exact (LONG_SHOT, QUICK_EXCLUDE) with that home's settings: APPLY_FITS=high,
// LONG_SHOTS_PER_DAY=0, WEAK_PER_DAY=0, defence direct excludes.
const QUICK_EXCLUDE = { verdict: 'allow', hits: [], ties: [], notes: '', checks: [{ category: 'defence',
  status: 'flagged', level: 'direct', fact: 'made up', source_url: 'https://example.com/d' }] }
const EXACT = { ...BASE, applyFits: 'high', longShots: 0, weak: 0, countsOnly: true,
  employerRules: { categories: { defence: { action: 'exclude' } } },
  companies: [{ name: 'Delta Co' }, { name: 'Omega Co', quick: true, lookup: 'made up' }] }
const pipeline = async (items, ...stages) => {
  const out = []
  for (const item of items) {
    let r = item
    for (const stage of stages) r = await stage(r)
    out.push(r)
  }
  return out
}
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const run = async (path, args) => {
  const body = fs.readFileSync(path, 'utf8').replace('export const meta', 'const meta')
  const agent = async (prompt, opts) => {
    const [kind, employer] = String(opts.label).split(':')
    if (kind === 'prep-fit') return FITS[employer] ? { company: employer, jobs: FITS[employer] } : null
    if (kind === 'excl-quick') return employer === 'Omega Co' ? QUICK_EXCLUDE : null
    if (kind === 'prep-jobs') return prompt
    if (kind === 'write-jobs') return { file: '', letters: 0, free_text: 0, notes: '' }
    return { file: '', jobs_checked: 1, fixes: [], open_issues: [] }
  }
  return new AsyncFunction('args', 'agent', 'pipeline', body)(JSON.parse(JSON.stringify(args)), agent, pipeline)
}
const main = async () => {
  const out = { list: await run(file, BASE), counts: await run(file, { ...BASE, countsOnly: true }),
    script: await run(runFile, {}), exact: await run(file, EXACT) }
  fs.writeFileSync(outFile, JSON.stringify(out))
}
main().catch(e => { console.error(String((e && e.stack) || e)); process.exit(1) })
EOF
    node "$T/p64.js" "$S/../workflows/screen-and-prepare.js" "$T/r64/run.js" "$T/n64-node.json" >"$T/n64-node.out" 2>&1
    NODE64=yes
else
    NODE64=
fi
cat >"$T/t64.py" <<'PYEOF'
import json
import os
import sys

part, tmp, plugin = sys.argv[1:4]
sys.path.insert(0, tmp)
import f64  # noqa: E402  (the made-up run)

out = lambda name: open(f"{tmp}/n64-{name}.out", encoding="utf-8").read()  # noqa: E731
lines = lambda name: out(name).splitlines()  # noqa: E731
err = lambda name: open(f"{tmp}/n64-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
load = lambda path: json.load(open(path, encoding="utf-8"))  # noqa: E731
raw = lambda path: open(path, "rb").read()  # noqa: E731
read = lambda rel: open(f"{plugin}/{rel}", encoding="utf-8").read()  # noqa: E731
flat = lambda words: " ".join(words.split())  # noqa: E731
KEYS = {"employers", "fit_ran", "quick_ran", "fit_stops", "quick_stops", "failed", "grades"}


def funnel_rows(home):
    path = f"{tmp}/{home}/apply/usage-log.jsonl"
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()] if os.path.isfile(path) else []
    return [r for r in rows if r.get("step") == "funnel"]


def job(path, i):
    data = load(path)
    return next(j for j in data.get("jobs") or [j for c in data.get("companies", []) for j in c["jobs"]]
                if j["id"] == i)


if part == "brief":
    assert err("brief") == ["exit=0"], err("brief")
    said = lines("brief")
    # One line for the excluded employer and one for the possible match, then the counts; nothing for the others.
    assert said[0] == "Acme Defence Systems | exclude | the person decided exclude on 2026-11-02 (defence)", said
    assert said[1] == "Acme Arms Ltd | exclude | the person decided exclude on 2026-11-02 (defence-industry)", said
    assert said[2] == ("Examplia | possible | may be Examplia Internet GmbH (allow): employer.py alias or alias "
                       "--not"), said
    assert said[3:] == ["checked 4: 2 exclude, 1 possible, 0 recheck, 1 never checked"], said
    assert not any("Zetaxample" in x for x in said), said
    # Without --record nothing is written.
    assert raw(f"{tmp}/t64-before.json") == raw(f"{tmp}/t64-brief.json")
    # The verdicts are check's own: the same view as check "<name>" prints, which is unchanged.
    assert err("one") == ["exit=0"] and json.loads(out("one"))[0]["match"] == "possible", out("one")[:200]
    assert "goes with --file and --brief" in out("lonely") + "\n".join(err("lonely")), err("lonely")
elif part == "record":
    assert err("record") == err("record2") == ["exit=0"], (err("record"), err("record2"))
    first, again = lines("record"), lines("record2")
    assert first[:4] == lines("brief") and again[:4] == lines("brief"), (first, again)
    assert first[4:] == ["recorded excluded: 2 jobs of 2 employers (track.py end --file); 1 already so or sent or "
                         "ended; 1 not in the tracker"], first
    assert again[4:] == ["recorded excluded: 0 jobs of 2 employers (track.py end --file); 3 already so or sent or "
                         "ended; 1 not in the tracker"], again
    x1 = job(f"{tmp}/t64-record.json", "X1")
    assert (x1["status"], x1["note"]) == ("excluded", "employer excluded: Defence industry"), x1
    # A decision's category key with a hyphen names itself (no label in the rules), never "the employer rules".
    x5 = job(f"{tmp}/t64-record.json", "X5")
    assert (x5["status"], x5["note"]) == ("excluded", "employer excluded: defence-industry"), x5
    # A sent job and the other employers' jobs stay as they were; twice with --record writes once.
    assert job(f"{tmp}/t64-record.json", "X2")["status"] == "submitted"
    assert [job(f"{tmp}/t64-record.json", i)["status"] for i in ("X3", "X4")] == ["found", "found"]
    assert raw(f"{tmp}/t64-record.json") == raw(f"{tmp}/h64e/apply/targets.json")
    assert [h["status"] for h in x1.get("history", [])].count("excluded") == 1, x1
elif part == "script":
    assert err("script")[-1] == "exit=0", err("script")
    said = lines("script")
    assert any(x.startswith("left out: Acme Defence Systems | exclude | ") for x in said), said
    assert any(x.startswith("left out: Acme Arms Ltd | exclude | ") for x in said), said
    assert any("run.js: the run script, " in x for x in said), said
    text = open(f"{tmp}/r64/run.js", encoding="utf-8").read()
    head = next(x for x in text.splitlines() if x.startswith("const A = {"))
    args = json.loads(head[len("const A = "):])
    assert args["countsOnly"] is True and args.get("apply") != "list", args.get("apply")
    by = {c["name"]: c for c in args["companies"]}
    assert sorted(by) == ["Examplia", "Zetaxample Labs"], sorted(by)
    assert by["Zetaxample Labs"]["quick"] is True and by["Zetaxample Labs"]["lookup"].startswith("no single"), by
    # The old form still works: args.json beside it holds the same args.
    old = load(f"{tmp}/r64/args.json")
    assert [c["name"] for c in old["companies"]] == [c["name"] for c in args["companies"]]
    assert "countsOnly" not in old
elif part == "node":
    N = load(f"{tmp}/n64-node.json")
    listed, counts, script = N["list"], N["counts"], N["script"]
    want = {"employers": 3, "fit_ran": 2, "fit_stops": 1, "quick_ran": 1, "quick_stops": 0, "failed": ["Gamma Inc"],
            "grades": {"high": 1, "hard": 1}}
    # The list as before, the counts its last item; a run script's counts alone; the seven keys in each.
    assert [r["name"] for r in listed[:-1]] == ["Acme", "Beta Ltd", "Gamma Inc"], listed
    assert listed[-1] == dict(want, counts=True), listed[-1]
    assert all(k in r for r in listed[:-1] for k in ("name", "route", "fits", "fit_ran", "quick_ran", "grades"))
    assert counts == want and set(counts) == KEYS, counts
    assert set(script) == KEYS and script["employers"] == 2, script
    # The run sync reads from its journal (f64.py exact): the workflow's counts, a fit cut and a cheap exclusion.
    assert N["exact"] == {"employers": 2, "fit_ran": 1, "fit_stops": 1, "quick_ran": 1, "quick_stops": 1,
                          "failed": [], "grades": {"long-shot": 1}}, N["exact"]
    assert err("sync-exact") == ["exit=0"], err("sync-exact")
    row = funnel_rows("h64x")
    assert len(row) == 1 and [row[0][k] for k in ("fit_runs", "fit_stops", "quick_runs", "quick_stops")] == [
        N["exact"][k] for k in ("fit_ran", "fit_stops", "quick_ran", "quick_stops")], (row, N["exact"])
elif part == "collect":
    assert err("collect")[-1] == err("collect-list")[-1] == "exit=0", (err("collect"), err("collect-list"))
    short, full = lines("collect"), lines("collect-list")
    # No per-posting line by default: no posting's own line, no "left out:" line, no search's "matching" line.
    assert not any(" | https://boards.greenhouse.io/" in x for x in short), short
    assert not any(x.startswith("left out: ") for x in short) and not any("matching, read" in x for x in short)
    assert not any("title rules left out" in x for x in short), short
    assert "by source: greenhouse 1 search read, 2 new" in short, short
    assert "left out 2: 1 title rule, 1 seen before (--list: every posting's line)" in short, short
    # --list has them.
    assert sum(1 for x in full if " | https://boards.greenhouse.io/acme/jobs/" in x) == 2, full
    assert any(x.startswith("search 1 Acme jobs: title rules left out 1 (a word you drop)") for x in full), full
    assert any(x == "search 1 Acme jobs: 3 matching, read" for x in full), full
    assert "left out 2: 1 title rule, 1 seen before" in full, full
    # Every line that asks the session to act is in both, word for word.
    act = [x for x in full if x.startswith("HELD ") or " not read (" in x]
    assert len(act) == 3 and any(x.startswith("HELD lever: 2 refusals in a row (HTTP 429), ") for x in act), act
    assert all(x in short for x in act), (act, short)
    # The files it writes are the same.
    ids = lambda path: [(c["name"], [j["id"] for j in c["jobs"]]) for c in load(path)["companies"]]  # noqa: E731
    assert ids(f"{tmp}/r64c/search.json") == ids(f"{tmp}/r64l/search.json"), ids(f"{tmp}/r64c/search.json")
    # The two new postings, and S1 and F2, the tracker's found jobs of earlier runs, which join the funnel as before.
    funnel = [j["id"] for c in load(f"{tmp}/r64c/search.json")["companies"] for j in c["jobs"]]
    assert len(funnel) == 4 and {"S1", "F2"} <= set(funnel), funnel
elif part == "due":
    assert all(err(n) == ["exit=0"] for n in ("due1", "due2", "due-all", "due3", "due4")), err("due4")
    first, second, every, third, fourth = (lines(n) for n in ("due1", "due2", "due-all", "due3", "due4"))
    held = [x for x in first if x.startswith("held: lever since ")]
    outside = [x for x in first if x.startswith("outside the scope: ")]
    assert len(held) == 1 and len(outside) == 1 and outside[0].startswith("outside the scope: 4 LinkedIn Berlin"), first
    rows = [x for x in first if x not in held + outside]
    # The day's next call: the due rows as before, one counts line for the lines already printed whole.
    assert second == rows + ["held 1, outside the scope 1: searches.py due --all"], second
    assert every == first and third == second, (every, third)
    # A new hold is printed whole at once; the old lines stay counted.
    new = [x for x in fourth if x.startswith("held: remotive since ")]
    assert len(new) == 1 and fourth[-1] == "held 1, outside the scope 1: searches.py due --all", fourth
    assert not any(x.startswith("held: lever") for x in fourth), fourth
    state = load(f"{tmp}/h64c/apply/searches-due.json")
    assert sorted(state["lines"]) == sorted(held + outside + new), state
    assert isinstance(json.loads(out("due-json")), list)
    # due --all and due --json write nothing.
    assert raw(f"{tmp}/sd64-before.json") == raw(f"{tmp}/sd64-all.json")
    assert raw(f"{tmp}/sd64-4.json") == raw(f"{tmp}/sd64-json.json")
elif part == "sync":
    assert err("sync") == err("sync-again") == ["exit=0"], (err("sync"), err("sync-again"))
    said = lines("sync")
    # The funnel row from the journal, all four counts: Gamma Inc's cheap check started and returned nothing.
    assert "funnel row logged: fit 1 of 2 stopped, employer check 0 of 1" in said, said
    assert "this run: 2 jobs fit-checked at 2 employers: 1 high, 1 hard" in said, said
    # This journal's jobs only: E1, never J1 of an earlier run, which one line counts.
    queue = [x.split(" | ")[0] for x in said if x.count(" | ") >= 7]
    assert queue == ["E1"], said
    assert "1 pending job of earlier runs not listed: track.py sync <journal> --all, or track.py queue" in said
    assert "funnel row: logged for j64.jsonl already: no second row" in lines("sync-again"), lines("sync-again")
    queue = [x.split(" | ")[0] for x in lines("sync-all") if x.count(" | ") >= 7]
    assert sorted(queue) == ["E1", "J1"], lines("sync-all")
    rows = funnel_rows("h64s")
    assert len(rows) == 1, rows
    assert rows[0]["journal"].endswith("/j64.jsonl") and rows[0]["by"] == "track.py sync", rows
elif part == "funnel":
    assert err("funnel") == err("funnel-again") == ["exit=0"], err("funnel")
    same = ["track.py sync logged this run's funnel row (j64.jsonl): no second row"]
    assert lines("funnel") == lines("funnel-again") == same, (lines("funnel"), lines("funnel-again"))
    # The log is only appended to: the funnel after the sync writes nothing, twice.
    assert raw(f"{tmp}/u64-before.jsonl") == raw(f"{tmp}/u64-once.jsonl") == raw(f"{tmp}/u64-twice.jsonl")
    rows = funnel_rows("h64s")
    assert len(rows) == 1 and [rows[0][k] for k in ("fit_runs", "fit_stops", "quick_runs", "quick_stops")] == [
        2, 1, 1, 0], rows
    # An older session's list result: the counts item is no employer; the same run, so no second row.
    assert lines("funnel-list") == lines("funnel"), lines("funnel-list")
    assert len(funnel_rows("h64o")) == 1 and funnel_rows("h64o")[0]["quick_stops"] == 0
    # --no-funnel: no row from the sync, so the funnel logs its own as before.
    assert not any("funnel row" in x for x in lines("sync-none")), lines("sync-none")
    assert lines("funnel-none") == ["logged: fit 1 of 2 stopped, employer check 0 of 1"], lines("funnel-none")
    assert len(funnel_rows("h64n")) == 1 and "journal" not in funnel_rows("h64n")[0]
    # Run A's sync row (0 fits, 2 cheap checks, 1 stop), run B logs none and its result is 0/0: not the same run, so a
    # full row is appended and A's line stays byte for byte.
    assert "funnel row logged: fit 0 of 0 stopped, employer check 1 of 2" in lines("sync-a"), lines("sync-a")
    assert not any("funnel row" in x for x in lines("sync-b")), lines("sync-b")
    assert lines("funnel-b") == ["logged: fit 0 of 0 stopped, employer check 0 of 0"], lines("funnel-b")
    before, after = raw(f"{tmp}/u64a-before.jsonl"), raw(f"{tmp}/h64a/apply/usage-log.jsonl")
    assert after.startswith(before) and after[len(before):].count(b"{") == 1, after[len(before):]
    rows = funnel_rows("h64a")
    assert len(rows) == 2 and rows[0]["journal"].endswith("/ja64.jsonl") and "journal" not in rows[1], rows
elif part == "text":
    search = flat(read("skills/search/SKILL.md"))
    for words in ("`employer.py check --file <outDir>/search.json --brief --record`",
                  "`checked 25: 1 exclude, 1 possible, 2 recheck, 9 never checked`",
                  "`employer.py check \"<name>\" ...` for one employer",
                  "`employer_lookup.py --file <outDir>/search.json --record --out <outDir>/lookup.json`",
                  "`workflow_args.py --search <outDir>/search.json --lookup <outDir>/lookup.json --script "
                  "<outDir>/run.js`, then the Workflow tool with `scriptPath`",
                  "`variants.py funnel <the workflow's result>` (after that row it writes nothing",
                  # The rules of steps 3 and 4, kept.
                  "\"exclude\": the job is recorded `excluded` with its category",
                  "An employer it calls \"unknown, never checked\" goes on, and the run report counts such employers.",
                  "A `recheck` list (a second check against the person's own rules is due) sends it to step 4 with "
                  "`screen: true`, `known` and `own`",
                  "the person is asked about a \"discuss\" employer only once it answers",
                  "`match` \"possible\" is \"discuss\" until Claude settles it",
                  "then the form answers, the letter and the review. Then `track.py sync <journal>`",
                  # The report: counts and exceptions, and its rules.
                  "an excluded employer, a possible match, a held source",
                  "A posting at an employer where the person has applications running is shown with them",
                  "Every fitting role at one employer is proposed at the same time",
                  "Log it: `usage.py log search ok \"<n found, n cleared>\"`",
                  "`records.py apply <file> --check`", "6. `build_app_folders.py` and the dashboard refresh.",
                  "`searches.py due --all`", "`--list` adds a line per posting"):
        assert words in search, words
    assert "One row per posting" not in search and "Pass that file's content" not in search
    tools = flat(read("RULES/tools.md"))
    for words in ("`--file <search.json> --brief`", "`--list`: a line per posting too",
                  "due (a `held:` or `outside the scope:` line whole once a day", "`--no-funnel`: no row",
                  "`--script <run.js>`: the run script for the Workflow tool's `scriptPath`, with `--lookup` too",
                  "`funnel` writes nothing after the row `track.py sync` logged for the same run",
                  "it keeps the day's held and outside-the-scope lines in `searches-due.json` beside the tracker",
                  "`due --all` and `due --json` write nothing"):
        assert words in tools, words
    for name, words in (("employer", "check --file <search.json> --brief [--record]"),
                        ("collect_postings", "--list: also one line per new posting"),
                        ("searches", "due [--json] [--all]"), ("track", "--no-funnel: no row"),
                        ("variants", "it adds no second row"), ("workflow_args", "--script without --list"),
                        ("export_dashboard", "keeps its held and outside-the-scope lines in searches-due.json")):
        assert words in flat(read(f"scripts/{name}.py")), (name, words)
    assert '"--no-funnel"' in read("scripts/tune.py")
    assert "counts: true" in read("workflows/screen-and-prepare.js")
else:
    sys.exit(f"no part {part}")
PYEOF
t64() { "$PY" -I "$T/t64.py" "$1" "$T" "$S/.."; }
check "0.64.0 employer check --brief: the exceptions and the counts, check's own verdicts; nothing written" t64 brief
check "0.64.0 employer check --brief --record: the excluded employer's job excluded once; a sent job left" t64 record
check "0.64.0 workflow_args --script with --lookup: the run script without --list; args.json as before" t64 script
if [ -n "$NODE64" ]; then
    check "0.64.0 workflow: every return holds the seven counts; the list as before, the counts its last item" t64 node
else
    echo "SKIP 0.64.0 workflow: the returned counts (no node)"
fi
check "0.64.0 collect: counts by source and reason by default, the posting lines with --list, action lines kept" \
    t64 collect
check "0.64.0 searches due: held and outside lines whole once a day, then counts; --all; a new hold at once" t64 due
check "0.64.0 sync: the funnel row once, the counts per grade, this journal's jobs only; --all every job" t64 sync
check "0.64.0 variants funnel after a sync: no second row, nothing rewritten; another run appends" \
    t64 funnel
check "0.64.0 text: the search skill's new calls and kept rules, the tools rule, the scripts' help" t64 text

# --- 0.65.0 (the plan's commit 13, part one): the career record in two shapes ---
# h65a: a made-up record at schema 1; h65b: the same facts at schema 2, written by hand; h65c: records at schema 3.
# Each home: every part, sizes, the setup check, get, answer, set, check, evidence, questions.py add and answer, the
# collector's languages; the record is kept after every write command (n65-<name>.json) to see that nothing set
# meta.schema. Made-up pay figures (61000, 75000) and answers: none may reach a line check or evidence prints.
for h65 in h65a h65b h65c h65d h65e; do mkhome "$T/$h65" flat; done
cat >"$T/f65.py" <<'PYEOF'
import json
import os
import sys

SUMMARY = "I built payment services for ten years at Acme and Beta Ltd, leading teams of up to five engineers."
COMMON = {
    "profile": {"headline": "Backend engineer", "summary": SUMMARY},
    "employment_timeline": [{"employer": "Acme", "from": "2019-03", "to": "2024-06"}],
    "education": [{"school": "Example University", "degree": "BSc Computer Science"}],
    "certificates": [{"name": "Example Cloud Practitioner", "year": 2022}],
    "languages": ["Italian"],
    "cv_rules": [{"rule": "two pages", "date": "2026-11-01"}],
    "private_extra": "kept as stored",
}
JOB = {"id": "acme", "employer": "Acme", "title": "Senior Engineer", "from": "2019-03", "to": "2024-06"}
ONE = {"id": "acme-1", "text": "Led a team of five; ran hiring and the release plan."}
TWO = {"id": "acme-2", "text": "Moved the payments service to Java 21."}
THREE = {"id": "acme-3", "text": "Wrote the team's Go tooling."}
RECORD1 = dict(COMMON, **{
    "experience": [dict(JOB, achievements=[ONE, TWO, THREE])],
    "skills": {"levels": {"Java": "expert"}},
    "preferences": {"locations": {"places": ["Rome"]}, "work_modes": ["remote"],
                    "pay": {"private": True, "rules": [{"city": "Rome", "min": 61000}]}},
    "notes": ["contract.type: permanent (2026-11-06)"],
    "form_answers": {
        "notice_period": {"answer": "1 month", "date": "2026-11-05", "source": "chat",
                          "question": "What is your notice period?", "typed": "typed-notice"},
        "relocation": {"answer": "no", "date": "2026-11-06", "source": "chat"},
        "visa": {"answer": "not needed", "date": "2026-11-07", "source": "chat", "status": "pending"}},
    "never_claim": ["a PhD"],
})
RECORD2 = dict(COMMON, **{
    "meta": {"schema": 2},
    "experience": [dict(JOB, employment="employment.acme-2019", bullets=[
        dict(ONE, skills=["leadership", "hiring"], domain=["payments"], scope="team:5", years=[2023, 2024]),
        dict(TWO, skills=["java"], domain=[]), dict(THREE, skills=["go"])])],
    "skills": [{"key": "java", "level": "hands_on", "last_used": 2024, "evidence": ["acme-2"]}],
    "scope": {"largest_team": 5, "managers_reporting": False},
    "facts": [{"key": "contract.type", "value": "permanent", "as_of": "2026-11-06", "source": "chat"}],
    "rules": {"never_claim": [{"key": "phd", "text": "a PhD"}]},
    "preferences": {"locations": {"places": ["Rome"]}, "work_modes": ["remote"],
                    "pay": {"target": {"amount": 75000, "currency": "EUR", "per": "year", "gross": True},
                            "floor_pct": 10}},
    "answers": {
        "notice_period": {"value": 1, "unit": "month", "as_of": "2026-11-05", "source": "chat"},
        "relocation": {"value": "no", "long": "Open to moving inside Italy only.", "as_of": "2026-11-06",
                       "source": "chat", "typed": "typed-relocation", "question": "Would you relocate?"},
        "visa": {"value": "not needed", "as_of": "2026-11-07", "source": "chat", "status": "pending"}},
})
# The same at 2 with what check counts: a fact as one string, a key outside the vocabulary, an item with no id.
LOOSE = dict(RECORD2, facts=RECORD2["facts"] + ["contract.hours: 40 (2026-11-06)"],
             answers=dict(RECORD2["answers"], favourite_colour={"value": "blue", "as_of": "2026-11-06"}),
             experience=RECORD2["experience"] + [{"employer": "Beta Ltd", "bullets": [{"text": "Built an API."}]}])
PROFILE = {"person": {"name": "Jane Doe", "email": "jane@example.com", "languages": [{"language": "Deutsch"}],
                      "location": "Rome, Italy"}}
TRACKER = {"jobs": [
    {"id": "E1", "company": "Acme", "title": "Engineering Lead", "url": "https://example.com/e1", "status": "pending",
     "prep": {"must_haves": ["5 years of Java", "hiring experience"],
              "gaps": [{"kind": "domain", "what": "no payments background named"}]}},
    # A fit result whose gaps and requirements are no lists: they count as none.
    {"id": "E2", "company": "Acme", "title": "Java Engineer", "url": "https://example.com/e2", "status": "pending",
     "prep": {"must_haves": ["Java"], "gaps": "none", "requirements": {"text": "hiring"}}},
    {"id": "F2", "company": "Beta Ltd", "title": "Analyst", "url": "https://example.com/f2", "status": "found"}]}
LONG = "Yes, from the first of February; a later date is possible when the notice period at Acme runs longer."
# Half migrated, at 2: one answer only in form_answers, achievements in one item, an empty bullets list beside
# achievements in another, bullets in a third, and a top-level never-claim list beside rules.never_claim.
HALF = dict(RECORD2, **{
    "experience": [dict(JOB, achievements=[dict(ONE, skills=["hiring"])]),
                   {"id": "beta", "employer": "Beta Ltd", "title": "Engineer", "bullets": [],
                    "achievements": [dict(TWO, skills=["java"])]},
                   {"id": "gamma", "employer": "Gamma Inc", "title": "Lead", "bullets": [dict(THREE, skills=["go"])]}],
    "form_answers": {"relocation": {"answer": "no", "date": "2026-11-06", "source": "chat"}},
    "answers": {"notice_period": {"value": 1, "unit": "month", "as_of": "2026-11-05", "source": "chat"}},
    "never_claim": ["a PhD"], "rules": {"never_claim": [{"key": "msc", "text": "an MSc"}]}})
# The person's parts file with no "schema 2" set: their fit leaves out the pay rule.
OWN_PARTS = {"version": 1, "parts": {"fit": {"paths": ["profile", "skills", "preferences.locations"]}}}
SHOE_Q = {"kind": "fact", "text": "Your shoe size?", "status": "open", "asked": "2026-11-01", "jobs": [],
          "key": "shoe_size"}
NOTICE_Q = {"kind": "fact", "text": "What is your notice period?", "status": "open", "asked": "2026-11-20",
            "jobs": [], "key": "notice_period"}


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def main(mode, home=""):
    record = f"{home}/career-records/career.json"
    if mode in ("record1", "record2"):
        write(record, RECORD1 if mode == "record1" else RECORD2)
        write(f"{home}/profile/profile.json", PROFILE)
        write(f"{home}/apply/targets.json", TRACKER)
    elif mode == "loose":
        write(record, LOOSE)
    elif mode == "schema3":
        write(record, dict(RECORD2, meta={"schema": 3}))
        write(f"{home}/apply/targets.json", TRACKER)
        write(f"{home}/apply/questions.json", {"questions": {"fact-notice-period": NOTICE_Q}})
    elif mode == "half":  # plus a question asked before the vocabulary, and a profile that cannot be read
        write(record, HALF)
        write(f"{home}/apply/targets.json", TRACKER)
        write(f"{home}/apply/questions.json", {"questions": {"fact-shoe-size": SHOE_Q}})
        with open(f"{home}/profile/profile.json", "w", encoding="utf-8") as f:
            f.write("{")
    elif mode == "own-parts":
        write(f"{home}/career-records/career-parts.json", OWN_PARTS)
    elif mode == "broken":  # an answer at 2 that is no object
        write(record, dict(RECORD2, answers={"notice_period": "1 month"}))
    elif mode == "old1":  # the stored entry, as set --old takes it at schema 1
        print(json.dumps(RECORD1["form_answers"]["notice_period"]))
    elif mode == "long":
        print(LONG)
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f65() { "$PY" -I "$T/f65.py" "$@"; }
# run65 <name> <command ...>: stdout in n65-<name>.out; stderr, then the exit code, in n65-<name>.err.
run65() { name65=$1; shift; "$@" >"$T/n65-$name65.out" 2>"$T/n65-$name65.err"; echo "exit=$?" >>"$T/n65-$name65.err"; }
# snap65 <name>: the record as the last command left it.
snap65() { cp "$H/career-records/career.json" "$T/n65-$1.json"; }
c65() { "$PY" -I "$S/career_view.py" "$@" --env "$ENVF"; }
s65() { "$PY" -I "$S/check_setup.py" "$@" --env "$ENVF"; }
l65() {
    "$PY" -I -c '
import sys
sys.stdout.reconfigure(errors="replace")
sys.path.insert(0, sys.argv[1])
import collect_postings as c, jsenv
c.ENV = jsenv.load(sys.argv[2])
print(" ".join(sorted(c.known_languages())))
' "$S" "$ENVF"
}
LONG65=$(f65 long)
for s65 in a b; do
    use "$T/h65$s65"
    f65 "record$([ "$s65" = a ] && echo 1 || echo 2)" "$H"
    for p65 in screen fit facts form letter review; do run65 "$s65-$p65" c65 "$p65"; done
    run65 "$s65-sizes" c65 sizes
    run65 "$s65-setup" s65 --all
    run65 "$s65-get" c65 get form_answers.notice_period
    run65 "$s65-get-all" c65 get form_answers
    run65 "$s65-answer" c65 answer notice_period
    run65 "$s65-answer-pending" c65 answer visa
    run65 "$s65-check" c65 check
    run65 "$s65-evidence" c65 evidence --job E1
    run65 "$s65-evidence1" c65 evidence --job E1 --limit 1
    run65 "$s65-evidence-nofit" c65 evidence --job F2
    run65 "$s65-evidence0" c65 evidence --job E1 --limit 0
    run65 "$s65-evidence-e2" c65 evidence --job E2
    run65 "$s65-languages" l65
    run65 "$s65-set-wrong" c65 set form_answers.notice_period '"2 months"' --old '"3 months"'
    snap65 "$s65-set-wrong"
    if [ "$s65" = a ]; then old65=$(f65 old1); else old65='"1 month"'; fi
    run65 "$s65-set" c65 set form_answers.notice_period '"2 months"' --old "$old65"
    snap65 "$s65-set"
    run65 "$s65-set-long" c65 set form_answers.relocation "\"$LONG65\""
    snap65 "$s65-set-long"
    run65 "$s65-answer-set" c65 answer notice_period
    run65 "$s65-add-notice" questions add fact "What is your notice period?" key=notice_period
    run65 "$s65-q-answer" questions answer fact-notice-period "3 months" "typed=three months"
    snap65 "$s65-q-answer"
    run65 "$s65-add-start" questions add fact "When can you start?" key=start_date
    run65 "$s65-q-long" questions answer fact-start-date "$LONG65"
    snap65 "$s65-q-long"
    run65 "$s65-add-unknown" questions add fact "Your favourite colour?" key=favourite_colour
    run65 "$s65-add-alias" questions add fact "Do you have the right to work?" key=right_to_work
    run65 "$s65-add-visa" questions add fact "Do you need a visa?" key=visa
    run65 "$s65-add-links" questions add fact "See https://a.example/1 and https://b.example/2" key=shift_work \
        job=F1 --new-key
    run65 "$s65-add-new" questions add fact "Your favourite colour?" key=favourite_colour --new-key
    snap65 "$s65-add-new"
    # A pending answer set to its own text is stored as settled; meta.schema and meta are never set.
    run65 "$s65-set-pending" c65 set form_answers.visa '"not needed"'
    run65 "$s65-answer-visa" c65 answer visa
    snap65 "$s65-set-pending"
    run65 "$s65-set-meta" c65 set meta.schema 3
    run65 "$s65-set-meta-all" c65 set meta '{"schema": 1}'
    mkdir -p "$H/handoffs"
    printf '%s\n' 'fact meta.schema=3' >"$H/handoffs/meta65.md"
    run65 "$s65-apply-meta" "$PY" -I "$S/records.py" apply "$H/handoffs/meta65.md" --session local_coord --env "$ENVF"
    snap65 "$s65-meta"
    [ -f "$H/career-records/answer-keys.json" ] && cp "$H/career-records/answer-keys.json" "$T/n65-$s65-keys.json"
    [ -f "$H/career-records/career-history.jsonl" ] && cp "$H/career-records/career-history.jsonl" "$T/n65-$s65-history.jsonl"
    [ -f "$H/career-records/career-log.jsonl" ] && cp "$H/career-records/career-log.jsonl" "$T/n65-$s65-log.jsonl"
done
use "$T/h65b"
f65 loose "$H"
run65 b-check-loose c65 check
# h65d: a hand-off's fact lines on a record at 2 (records.py apply): form_answers.<key> names answers.<key>.
use "$T/h65d"
f65 record2 "$H"
mkdir -p "$H/handoffs"
printf '%s\n' 'fact form_answers.relocation=yes' 'fact form_answers.heard_from="a friend"' >"$H/handoffs/fact65.md"
run65 d-apply "$PY" -I "$S/records.py" apply "$H/handoffs/fact65.md" --session local_coord --env "$ENVF"
snap65 d-apply
# The person's parts file with no "schema 2" set: their fit applies as written at 2 (no pay rule); a WARN line.
f65 own-parts "$H"
run65 d-fit c65 fit
run65 d-setup s65 --all
# h65e: a half-migrated record at 2, a question asked before the vocabulary, a profile that cannot be read.
use "$T/h65e"
f65 half "$H"
for p65 in form letter review facts; do run65 "e-$p65" c65 "$p65"; done
run65 e-answer c65 answer relocation
run65 e-get c65 get form_answers.relocation
run65 e-check c65 check
run65 e-evidence c65 evidence --job E1
run65 e-languages l65
run65 e-q-shoe questions answer fact-shoe-size "42"
snap65 e-q-shoe
run65 e-check-shoe c65 check
use "$T/h65c"
f65 schema3 "$H"
cp "$H/career-records/career.json" "$T/n65-c-before.json"
for p65 in fit sizes check scope; do run65 "c-$p65" c65 "$p65"; done
run65 c-get c65 get profile
run65 c-answer c65 answer notice_period
run65 c-set c65 set form_answers.notice_period '"2 months"'
run65 c-evidence c65 evidence --job E1
run65 c-add questions add fact "When can you start?" key=start_date
run65 c-q-answer questions answer fact-notice-period "3 months"
run65 c-setup s65
run65 c-languages l65
mkdir -p "$H/handoffs"
printf '%s\n' 'fact form_answers.notice_period="2 months"' >"$H/handoffs/fact65.md"
run65 c-apply "$PY" -I "$S/records.py" apply "$H/handoffs/fact65.md" --session local_coord --env "$ENVF"
w65() { CLAUDE_CONFIG_DIR="$T/no-config" "$PY" -I "$S/workflow_args.py" "$@" --env "$ENVF"; }
run65 c-args w65 --screen Acme --out "$T/r65w"
run65 c-due searches due
run65 c-move "$PY" -I "$S/move_to_profile.py" --env "$ENVF"
snap65 c-after
f65 broken "$H"
for p65 in form sizes; do run65 "c-broken-$p65" c65 "$p65"; done
run65 c-broken-answer c65 answer notice_period
snap65 c-broken-before
run65 c-broken-q questions answer fact-notice-period "3 months"
snap65 c-broken-after
run65 c-broken-setup s65
cat >"$T/t65.py" <<'PYEOF'
import datetime
import json
import os
import sys

part, tmp, scripts = sys.argv[1:4]
sys.path.insert(0, tmp)
sys.path.insert(0, scripts)
import f65  # noqa: E402  (the made-up records)

out = lambda name: open(f"{tmp}/n65-{name}.out", encoding="utf-8").read()  # noqa: E731
err = lambda name: open(f"{tmp}/n65-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
view = lambda name: json.loads(out(name))  # noqa: E731
rec = lambda name: json.load(open(f"{tmp}/n65-{name}.json", encoding="utf-8"))  # noqa: E731
lines = lambda name: [json.loads(x) for x in open(f"{tmp}/n65-{name}", encoding="utf-8")]  # noqa: E731
code = lambda name: err(name)[-1]  # noqa: E731
TODAY = datetime.date.today().isoformat()
SIX = ("screen", "fit", "facts", "form", "letter", "review")
# Values none of check, evidence's refusals or a schema-3 line may print: pay figures, answers, the person's words.
SECRET = ("61000", "75000", "1 month", "not needed", "Open to moving", "typed-", "three months", "blue", "I built")
WRITES = ("set-wrong", "set", "set-long", "q-answer", "q-long", "add-new", "set-pending", "meta")
BUDGETS = {"screen": 8000, "fit": 10000, "facts": None, "form": 8000, "letter": 24000, "review": 32000}


def clean(name):
    """One command's printed lines hold no value of SECRET."""
    text = out(name) + "\n".join(err(name))
    assert not any(v in text for v in SECRET), (name, text[:300])


if part == "parts":
    for s in "ab":
        for name in SIX:
            assert code(f"{s}-{name}") == "exit=0", (s, name, err(f"{s}-{name}"))
    # The form part's answers are the same from both shapes; the review's too, by answer and date.
    assert view("a-form")["form_answers"] == view("b-form")["form_answers"] == {"notice_period": "1 month",
                                                                               "relocation": "no"}
    for name in ("review",):
        one, two = view(f"a-{name}")["form_answers"], view(f"b-{name}")["form_answers"]
        assert {k: (v["answer"], v["date"]) for k, v in one.items()} == \
            {k: (v["answer"], v["date"]) for k, v in two.items()}, (name, one, two)
    # facts prints the record as stored at 1 (no parts file of the person's, as at 0.61.0): the texts of the
    # settled answers are the ones the part at 2 prints.
    one, two = view("a-facts")["form_answers"], view("b-facts")["form_answers"]
    assert {k: v["answer"] for k, v in one.items() if v.get("status") != "pending"} == \
        {k: v["answer"] for k, v in two.items()} == {"notice_period": "1 month", "relocation": "no"}, (one, two)
    # At 2: {answer, date}, long beside them when the record holds value and long; no typed, question, history.
    assert view("b-review")["form_answers"] == {"notice_period": {"answer": "1 month", "date": "2026-11-05"},
        "relocation": {"answer": "no", "date": "2026-11-06", "long": "Open to moving inside Italy only."}}
    for name in SIX:
        text = out(f"b-{name}")
        assert "typed-" not in text and "Would you relocate?" not in text and '"history"' not in text, name
        assert "not needed" not in text, name  # the pending answer
    # The parts at 2 name the bullets, the never-claim rules, the scope and the facts.
    letter = view("b-letter")
    # experience whole (G14): every key of an item and of its bullets, as stored.
    assert letter["experience"] == f65.RECORD2["experience"] == view("b-review")["experience"], letter["experience"]
    assert letter["never_claim"] == [{"key": "phd", "text": "a PhD"}] and letter["scope"] == f65.RECORD2["scope"]
    assert letter["facts"] == [{"key": "contract.type", "value": "permanent"}], letter.get("facts")
    assert view("a-letter")["never_claim"] == ["a PhD"]
    assert view("b-fit")["skills"] == f65.RECORD2["skills"] and "form_answers" not in view("b-fit")
elif part == "sizes":
    for s in "ab":
        got = out(f"{s}-sizes").splitlines()
        assert [x.split(" ")[0] for x in got] == list(SIX), got
        for x, name in zip(got, SIX):
            budget = BUDGETS[name] if s == "b" else None
            assert (f"(budget {budget:,}): ok" in x if budget else "budget" not in x), (s, x)
        setup = [x for x in out(f"{s}-setup").splitlines() if " career part " in x]
        assert len(setup) == 6, setup
        for x, name in zip(setup, SIX):
            budget = BUDGETS[name] if s == "b" else None
            assert x.startswith(f"OK    career part {name} - ") and (
                f", budget {budget:,}" in x if budget else "budget" not in x), (s, x)
elif part == "getset":
    one, two = f65.RECORD1, f65.RECORD2
    assert json.loads(out("a-get")) == one["form_answers"]["notice_period"] and out("b-get") == '"1 month"\n'
    assert json.loads(out("b-get-all")) == {"notice_period": "1 month", "relocation": "no"}
    assert out("a-answer") == out("b-answer") == "1 month\n"
    assert err("b-answer-pending") == ["not in the records", "exit=1"], err("b-answer-pending")
    for s, record in (("a", one), ("b", two)):
        # A wrong --old: refused, exit 3, the record as it was; the right one: written, once, with its history.
        assert code(f"{s}-set-wrong") == "exit=3" and rec(f"{s}-set-wrong") == record, err(f"{s}-set-wrong")
        assert out(f"{s}-set") == "ok form_answers.notice_period\n", (out(f"{s}-set"), err(f"{s}-set"))
        assert out(f"{s}-answer-set") == "2 months\n", out(f"{s}-answer-set")
        history, top = lines(f"{s}-history.jsonl"), "form_answers" if s == "a" else "answers"
        assert [h["key"] for h in history[:2]] == [f"{top}.notice_period", f"{top}.relocation"], history
        # meta.schema and meta are never set, by set or by a hand-off's fact line (G1).
        for name in ("set-meta", "set-meta-all"):
            assert out(f"{s}-{name}") == "" and err(f"{s}-{name}") == [
                "meta.schema is set by career_view.py migrate only", "exit=1"], (s, name, err(f"{s}-{name}"))
        assert "line 1: refused: meta.schema is set by career_view.py migrate only" in out(f"{s}-apply-meta"), \
            out(f"{s}-apply-meta")
        assert rec(f"{s}-meta") == rec(f"{s}-set-pending")
        # A pending answer set to the same text: stored as settled, then answer prints it (G6).
        assert out(f"{s}-set-pending") == "ok form_answers.visa\n" and out(f"{s}-answer-visa") == "not needed\n", \
            (out(f"{s}-set-pending"), err(f"{s}-set-pending"), err(f"{s}-answer-visa"))
    assert rec("b-set-pending")["answers"]["visa"] == {"value": "not needed", "as_of": TODAY, "source": "chat"}
    assert rec("a-set")["form_answers"]["notice_period"] == "2 months"
    assert rec("a-set-long")["form_answers"]["relocation"] == f65.LONG
    assert lines("a-history.jsonl")[0]["old"] == one["form_answers"]["notice_period"]
    # At 2 the set writes answers.<key> and keeps every other key of the record, and of the entry, as stored.
    after = rec("b-set")
    assert after["answers"]["notice_period"] == {"value": "2 months", "as_of": TODAY, "source": "chat"}, after
    assert {k: v for k, v in after.items() if k != "answers"} == {k: v for k, v in two.items() if k != "answers"}
    assert {k: v for k, v in after["answers"].items() if k != "notice_period"} == \
        {k: v for k, v in two["answers"].items() if k != "notice_period"}
    assert "form_answers" not in after
    assert lines("b-history.jsonl")[0]["old"] == two["answers"]["notice_period"]
    long = rec("b-set-long")["answers"]["relocation"]
    assert long == {"long": f65.LONG, "as_of": TODAY, "source": "chat", "typed": "typed-relocation",
                    "question": "Would you relocate?"}, long
elif part == "questions":
    # At 1: what 0.63.0 stored (answer, date, source, typed, history, question); the log file is not made.
    a = rec("a-q-answer")["form_answers"]["notice_period"]
    assert a == {"answer": "3 months", "date": TODAY, "source": "Questions page, read by Claude",
                 "typed": "three months", "history": [{"answer": "2 months"}],
                 "question": "What is your notice period?"}, a
    assert rec("a-q-long")["form_answers"]["start_date"]["answer"] == f65.LONG
    assert not os.path.exists(f"{tmp}/n65-a-log.jsonl")
    assert code("a-add-unknown") == "exit=0" and code("a-add-alias") == "exit=0", (err("a-add-unknown"),)
    assert not os.path.exists(f"{tmp}/n65-a-keys.json") and "already holds" not in out("a-add-notice")
    # At 2: {value or long, as_of, source}; the replaced entry in the history, the typing only in the log.
    b = rec("b-q-answer")["answers"]["notice_period"]
    assert b == {"value": "3 months", "as_of": TODAY, "source": "Questions page, read by Claude"}, b
    assert "three months" not in json.dumps(rec("b-q-answer")) and "form_answers" not in rec("b-q-answer")
    log = lines("b-log.jsonl")
    assert len(log) == 1 and set(log[0]) == {"at", "key", "typed"} and log[0]["key"] == "notice_period" \
        and log[0]["typed"] == "three months", log
    history = lines("b-history.jsonl")
    assert history[2]["key"] == "answers.notice_period" and history[2]["old"]["value"] == "2 months", history
    start = rec("b-q-long")["answers"]["start_date"]
    assert start == {"long": f65.LONG, "as_of": TODAY, "source": "chat"}, start
    assert {k: v for k, v in rec("b-q-long").items() if k != "answers"} == \
        {k: v for k, v in f65.RECORD2.items() if k != "answers"}
    # add fact: a key the record answers is said; an unknown key refused; an alias named; --new-key adds it.
    assert "the master record already holds an answer for notice_period" in out("b-add-notice"), out("b-add-notice")
    assert "1 month" not in out("b-add-notice") and "2 months" not in out("b-add-notice")
    assert code("b-add-unknown") == "exit=1" and "--new-key adds it" in err("b-add-unknown")[0], err("b-add-unknown")
    assert code("b-add-alias") == "exit=1" and "key=work_permit" in err("b-add-alias")[0], err("b-add-alias")
    # visa is no alias of work_permit (G15): a key of its own, outside the vocabulary.
    assert code("b-add-visa") == "exit=1" and "--new-key adds it" in err("b-add-visa")[0], err("b-add-visa")
    # An add refused for another reason leaves no new key behind (G9).
    assert code("b-add-links") == "exit=1" and "shift_work" not in json.dumps(json.load(open(
        f"{tmp}/n65-b-keys.json", encoding="utf-8"))), err("b-add-links")
    assert code("b-add-new") == "exit=0" and "answer key favourite_colour added" in out("b-add-new")
    keys = json.load(open(f"{tmp}/n65-b-keys.json", encoding="utf-8"))
    assert list(keys["keys"]) == ["favourite_colour"], keys
    assert rec("b-add-new") == rec("b-q-long")  # adding a question writes nothing into the record
elif part == "check":
    # Counts on both, numbers only: the long first-person summary, the fact kept as one string, visa (an alias).
    want = "check: 1 values over 80 characters, 1 with first-person words, {} facts as one string, {} keys " \
           "outside the vocabulary, {} items with no id\n"
    assert out("a-check") == want.format(1, 1, 0), out("a-check")
    assert out("b-check") == want.format(0, 1, 0), out("b-check")
    # favourite_colour is the person's own key by now (add fact --new-key): only visa is outside.
    assert out("b-check-loose") == want.format(1, 1, 2), out("b-check-loose")
    for name in ("a-check", "b-check", "b-check-loose"):
        clean(name)
        assert code(name) == "exit=0"
elif part == "evidence":
    assert view("b-evidence") == [{"id": "acme-1", "text": f65.ONE["text"]}, {"id": "acme-2", "text": f65.TWO["text"]}]
    assert view("b-evidence1") == [{"id": "acme-1", "text": f65.ONE["text"]}]
    assert err("b-evidence-nofit") == ["evidence: F2 has no fit result (must_haves, gaps) in the tracker", "exit=1"]
    assert out("a-evidence") == "" and code("a-evidence") == "exit=1" and "schema 1" in err("a-evidence")[0]
    for name in ("a-evidence", "b-evidence-nofit"):
        clean(name)
    # G10: --limit below 1 refused; gaps and requirements that are no lists count as none.
    assert err("b-evidence0") == ["evidence: --limit takes a number above 0", "exit=1"], err("b-evidence0")
    assert view("b-evidence-e2") == [{"id": "acme-2", "text": f65.TWO["text"]}], (out("b-evidence-e2"),
                                                                                  err("b-evidence-e2"))
elif part == "collect":
    assert out("a-languages") == out("b-languages") == "german italian\n", (out("a-languages"), out("b-languages"))
elif part == "schema3":
    line = "MASTER_RECORD is at schema 3: this plugin reads 1 and 2; update the plugin"
    for name in ("c-fit", "c-sizes", "c-check", "c-scope", "c-get", "c-answer", "c-set", "c-evidence", "c-add",
                 "c-q-answer", "c-languages"):
        assert out(name) == "" and err(name) == [line, "exit=1"], (name, out(name)[:200], err(name))
    assert f"FAIL  Master record shape - {line}" in out("c-setup") and code("c-setup") == "exit=1", out("c-setup")
    assert " career part " not in out("c-setup")
    assert f"line 1: refused: {line}" in out("c-apply"), out("c-apply")
    for name in ("c-args", "c-due", "c-move"):
        assert err(name) == [line, "exit=1"], (name, out(name)[:200], err(name))
    # searches.py due first says, on stdout, that it has no saved search: its own line, no value of the record.
    assert out("c-args") == out("c-move") == "" and out("c-due").startswith("no saved search: "), out("c-due")
    # A record at 2 whose answer is no object: one line naming its place, exit 1, no value, no traceback.
    broken = "MASTER_RECORD answers.notice_period: not the shape of schema 2 (templates/schemas/career.schema.json)"
    for name in ("c-broken-form", "c-broken-sizes", "c-broken-answer", "c-broken-q"):
        assert out(name) == "" and err(name) == [broken, "exit=1"], (name, err(name))
    assert rec("c-broken-before") == rec("c-broken-after")
    # check_setup: the broken answer is a FAIL line, and the check goes on to its end (G5).
    assert f"FAIL  Master record shape - {broken}" in out("c-broken-setup"), out("c-broken-setup")
    assert " career part " not in out("c-broken-setup") and code("c-broken-setup") == "exit=1"
    assert rec("c-before") == rec("c-after")
elif part == "schemafile":
    import recordlib
    sch = recordlib.schema("career")
    assert recordlib.faults(f65.RECORD2, sch, sch, "career") == []
    assert recordlib.faults({"answers": {}}, sch, sch, "career") == [("career", "has no meta")]
    bad = dict(f65.RECORD2, answers={"notice_period": {"value": 1, "as_of": "5 Nov"}})
    assert [w for w, _ in recordlib.faults(bad, sch, sch, "career")] == ["career answers notice_period as_of"]
    keys = json.load(open(f"{scripts}/../templates/answer-keys.json", encoding="utf-8"))["keys"]
    for key in ("notice_period", "work_permit", "relocation", "start_date", "years_of_experience", "heard_from",
                "pay_expectation", "languages"):
        assert set(keys[key]) == {"type", "unit", "aliases"}, key
elif part == "handoff":
    # records.py apply: a fact line replaces answers.relocation; a key neither shape holds is named, not written.
    after = rec("d-apply")
    assert after["answers"]["relocation"]["value"] == "yes" and after["meta"] == {"schema": 2}, after["answers"]
    assert "form_answers" not in after and "heard_from" not in after["answers"]
    printed = out("d-apply")
    assert "fact form_answers.relocation: replaced a value (the old one: career-history.jsonl)" in printed, printed
    assert "fact form_answers.heard_from=" in printed and "no such key" in printed, printed
elif part == "units":
    import careerlib
    two = {"meta": {"schema": 2}}
    text = lambda **entry: careerlib.answer_text("k", entry)  # noqa: E731
    # G2: the plural only for day, week, month, year, hour; a whole float without .0; a boolean as yes or no.
    assert text(value=2, unit="month") == "2 months" and text(value=1, unit="month") == "1 month"
    assert text(value=75000, unit="EUR") == "75000 EUR" and text(value=1.0, unit="month") == "1 month"
    assert text(value=3, unit="week") == "3 weeks" and text(value=2.5, unit="year") == "2.5 years"
    assert text(value=True) == "yes" and text(value=False) == "no" and text(long="Only in Italy.") == "Only in Italy."
    # G7: a number keeps the unit; a text replaces value and unit.
    rec2 = dict(two, answers={"n": {"value": 1, "unit": "month", "as_of": "2026-11-01", "source": "chat"}})
    careerlib.put_answer(rec2, "n", 2)
    assert careerlib.answers_given(rec2) == {"n": "2 months"}, rec2
    careerlib.put_answer(rec2, "n", "3 months")
    assert rec2["answers"]["n"] == {"value": "3 months", "as_of": TODAY, "source": "chat"}, rec2
    # G3: a top-level never-claim list beside rules.never_claim: joined, the old items first; one that is no
    # list leaves the rules list as rules_never_claim.
    both = dict(two, never_claim=["a PhD"], rules={"never_claim": [{"key": "msc", "text": "an MSc"}]})
    assert careerlib.never_claims(both) == {"never_claim": ["a PhD", {"key": "msc", "text": "an MSc"}]}
    odd = dict(both, never_claim="a PhD")
    assert careerlib.never_claims(odd) == {"never_claim": "a PhD",
                                           "rules_never_claim": [{"key": "msc", "text": "an MSc"}]}
    # G12: a meta.schema that is no number is named by its kind, never by its text.
    try:
        careerlib.schema_of({"meta": {"schema": "secret-shape"}})
        raise AssertionError("no exit")
    except SystemExit as said:
        assert str(said) == ("MASTER_RECORD's meta.schema is a text, not 1 or 2: this plugin reads 1 and 2; update "
                             "the plugin"), said
    assert not hasattr(careerlib, "skills_of") and not hasattr(careerlib, "pay_of") \
        and not hasattr(careerlib, "facts_of") and not hasattr(careerlib, "broken")
elif part == "ownparts":
    # G4: no "schema 2" set in the person's file: their fit applies at 2 as written, so no pay rule; a WARN line.
    fit = view("d-fit")
    places = {"locations": f65.RECORD2["preferences"]["locations"]}
    assert fit["preferences"] == places and "75000" not in out("d-fit") and fit["skills"] == f65.RECORD2["skills"], fit
    warn = [x for x in out("d-setup").splitlines() if x.startswith("WARN  career parts file - ")]
    assert len(warn) == 1 and 'no "schema 2" set: its parts written for schema 1 apply to the record at schema 2: ' \
        in warn[0], out("d-setup")
    assert [x for x in out("d-setup").splitlines() if " career part fit " in x][0].startswith("OK ")
    assert "WARN  career parts file" not in out("b-setup")
elif part == "half":
    # G11: a half-migrated record at 2 read without loss by every reader.
    for name in ("form", "letter", "review", "facts"):
        assert code(f"e-{name}") == "exit=0", (name, err(f"e-{name}"))
    want = {"notice_period": "1 month", "relocation": "no"}
    assert view("e-form")["form_answers"] == want, view("e-form")
    assert {k: v["answer"] for k, v in view("e-review")["form_answers"].items()} == want
    assert {k: v["answer"] for k, v in view("e-facts")["form_answers"].items()} == want
    claims = ["a PhD", {"key": "msc", "text": "an MSc"}]
    assert view("e-form")["never_claim"] == view("e-letter")["never_claim"] == claims, view("e-form")
    assert view("e-letter")["experience"] == f65.HALF["experience"], view("e-letter")["experience"]
    assert out("e-answer") == "no\n" and out("e-get") == '"no"\n', (out("e-answer"), out("e-get"))
    assert out("e-check") == "check: 1 values over 80 characters, 1 with first-person words, 0 facts as one " \
        "string, 0 keys outside the vocabulary, 0 items with no id\n", out("e-check")
    assert view("e-evidence") == [{"id": "acme-1", "text": f65.ONE["text"]}, {"id": "acme-2", "text": f65.TWO["text"]}]
    # G13: a profile that cannot be read is one line on stderr, no value; the record's languages alone.
    assert out("e-languages") == "italian\n", out("e-languages")
    said = [x for x in err("e-languages") if x.startswith("the profile's languages are not read (")]
    assert len(said) == 1 and said[0].endswith("): the master record's alone"), err("e-languages")
    # G15: an answer is never refused for its key; check counts it as outside the vocabulary.
    assert rec("e-q-shoe")["answers"]["shoe_size"] == {"value": "42", "as_of": TODAY, "source": "chat"}
    assert "0 facts as one string, 1 keys outside the vocabulary" in out("e-check-shoe"), out("e-check-shoe")
elif part == "nometa":
    # Nothing in the release sets meta.schema: the record at 1 has no meta after every write, the one at 2 is at 2.
    for name in WRITES:
        assert "meta" not in rec(f"a-{name}"), name
        assert rec(f"b-{name}")["meta"] == {"schema": 2}, name
else:
    sys.exit(f"no part {part}")
PYEOF
t65() { "$PY" -I "$T/t65.py" "$1" "$T" "$S"; }
check "careerlib 0.65.0: every part prints the same form answers from a record at 1 and at 2; none of typed" t65 parts
check "career_view 0.65.0: sizes and check_setup.py use the schema-2 budgets at 2 only" t65 sizes
check "career_view 0.65.0: get, answer and set form_answers.<key> on both; --old right and wrong; other keys kept" \
    t65 getset
check "questions 0.65.0: answer stores the 0.63.0 shape at 1, answers.<key> at 2; the typing only in the log" \
    t65 questions
check "career_view check 0.65.0: counts on both shapes, never a value" t65 check
check "career_view evidence 0.65.0: bullets by tag, most matches first; a record at 1 and no fit result refused" \
    t65 evidence
check "collect 0.65.0: the languages from the profile first, then the record's, on both shapes" t65 collect
check "0.65.0: meta.schema 3 (and a broken answer at 2) is one line and exit 1 for each script that reads it" \
    t65 schema3
check "0.65.0: career.schema.json accepts the made-up record at 2; answer-keys.json holds the plugin's keys" \
    t65 schemafile
check "records 0.65.0: a hand-off's fact form_answers.<key> line writes answers.<key> on a record at 2" t65 handoff
check "careerlib 0.65.0: units and plurals, a number keeps its unit, both never-claim lists, a schema by kind" \
    t65 units
check "careerlib 0.65.0: a parts file with no schema-2 set applies as written at 2, with one WARN line" t65 ownparts
check "0.65.0: a half-migrated record at 2 read without loss; an old question's key stored; a profile not read" \
    t65 half
check "0.65.0: no write command of the release sets meta.schema" t65 nometa
# --- 0.66.0 (the plan's commit 13, part two): career_view.py migrate ---
# h66: a made-up record at schema 1 that holds every case, migrated whole (a dry run, --apply, --apply again);
# h66s: the same, --steps answers then the rest; h66r: a save that fails after the log was written, then --apply
# again; h66m: a marker of another digest; h66t: the record changed meanwhile; h66p: decisions with no scope;
# h66x: unusable migration files. Each folder is kept as {path: sha256} (n66-tree-<name>.json) to see what changed.
for h66 in h66 h66s h66r h66m h66t h66p h66x; do mkhome "$T/$h66" flat; done
cat >"$T/f66.py" <<'PYEOF'
import json
import os
import sys

# Made-up texts no line of the script could print by chance; dates of 1999, which no stamp of a run holds.
LONG = "Yes, from the first of February; a later date is possible when the notice period at Acme runs longer."
SPACED = "  " + "Jane-spaced: open to a later start when the team at Acme asks for one, for a month or two more.  "
RECORD = {
    "meta": {"about": "The made-up master record of Jane Doe."},
    "profile": {"headline": "Backend engineer", "summary": "I built payment services at Acme.", "initials": "Zq",
                "summary_words": "jane-typed-summary",
                "facts": ["interview.no_calls_before: jane-ten-sharp (1999-11-06)"]},
    "experience": [
        {"employer": "Acme", "title": "Senior Engineer",
         "achievements": ["Led a team of five at Acme.", {"text": "Moved the payments service to Java 21."},
                          {"id": "acme-x", "text": "Wrote the Go tooling.", "typed_words": "jane-typed-tooling"}]},
        {"id": "e1", "employer": "Beta Ltd", "title": "Engineer", "bullets": [{"text": "Built an API for Beta."}]}],
    "education": [{"school": "Example University", "degree": "BSc Computer Science"}],
    "skills": {"levels": {"Java": "jane-expert-level"}, "notes": ["skill.java_years: 9 (1999-11-01)"]},
    "preferences": {"locations": {"places": ["Jane-Rome-place"]}, "work_modes": ["jane-remote-mode"],
                    "pay": {"private": True, "rules": [{"city": "Jane-Rome-place", "min": 61000}]}},
    "answers": {"heard_from": {"value": "a job board", "as_of": "1999-12-31", "source": "jane-chat"}},
    "form_answers": {
        "_about": "Answers Jane gave for forms.",
        "notice_period": {"answer": "jane-one-month", "date": "1999-11-05", "source": "jane-chat",
                          "question": "What is your notice period?", "typed": "jane-typed-notice",
                          "history": [{"answer": "jane-two-months", "date": "1999-10-01", "source": "jane-chat"}]},
        "relocation": "no relocation",
        "start_date": {"answer": LONG, "date": "1999-11-06", "source": "jane-chat",
                       "question": "When can you start?"},
        "visa": {"answer": "jane-not-needed", "date": "1999-11-07", "source": "jane-chat", "status": "pending"},
        "heard_from": {"answer": "a friend at Acme", "date": "1999-11-08", "source": "jane-chat"},
        "years_of_experience": {"answer": 10, "date": "1999-11-05"},
        "pay_expectation": {"answer": "75000 EUR a year", "date": "5 Nov"},
        # Left in form_answers, counted, read the same after: a boolean, a list, an object, an empty text, a long
        # text with spaces around it.
        "remote_ok": {"answer": True, "date": "1999-11-09"},
        "tools": {"answer": ["jane-tool-go", "jane-tool-java"], "date": "1999-11-09"},
        "address_note": {"answer": {"jane-street": "jane-street-one"}, "date": "1999-11-09"},
        "empty_one": "",
        "motivation": {"answer": SPACED, "date": "1999-11-09"}},
    "notes": ["contract.type: permanent (1999-11-06)", "Ask Beta Ltd about the team."],
    "facts": ["contract.hours: 40 (1999-11-06)"],
    "cv_rules": [{"rule": "two pages", "date": "1999-11-01"}],
    "never_claim": ["a PhD"],
    "decisions": [{"date": "1999-11-01", "scope": "employer", "employer": "Acme", "decision": "jane-allow"},
                  {"date": "1999-11-02", "scope": " Employers ", "employer": "Beta Ltd", "decision": "jane-ask"},
                  {"date": "1999-11-02", "scope": "cv", "decision": "CV of two pages"},
                  {"date": "1999-11-03", "decision": "no photo on the CV"}],
    "learnings": ["1999-11-01: Workday forms take a while.", "1999-11-02: Greenhouse asks for a letter."],
    "open_questions": [{"q": "Is a car needed at Beta Ltd?", "status": "jane-open-state"}],
    "sources": [],
    "cv_revision_history": [{"date": "1999-10-01", "change": "a shorter summary"}],
    "conversion_notes": "Converted from the old CV document in October.",
}
OWN = {"version": 1, "log": ["conversion_notes"], "archive": ["cv_revision_history"],
       "fact_holders": ["notes", "profile.facts"], "log_key_patterns": ["_words$"]}
# An earlier migration's archive file of the same key: never overwritten.
EARLIER = {"archived": "1999-10-01", "migration": "1999-10-01T09:00:00", "key": "open_questions", "value": ["old"]}
# Decisions with no scope, and a text under facts that is no fact line.
PLAIN = {"decisions": [{"date": "1999-11-02", "decision": "CV of two pages"}, "no photo on the CV"],
         "learnings": ["1999-11-01: Workday forms take a while."],
         "facts": ["contract.hours: 40 (1999-11-06)", "jane-not-a-fact-line"]}
BAD = {"json": "{", "pattern": {"version": 1, "log_key_patterns": ["x" * 101]},
       "regex": {"version": 1, "log_key_patterns": ["(open"]}, "unknown": {"version": 1, "move": []},
       "kept": {"version": 1, "archive": ["form_answers"]}, "both": {"version": 1, "log": ["notes"],
                                                                     "archive": ["notes"]},
       "name": {"version": 1, "archive": ["../outside"]}, "version": {"version": 2},
       "list": {"version": 1, "log": "learnings"},
       # A pattern that meets what the steps own, or a field name of schema 2.
       "p-answers": {"version": 1, "log_key_patterns": ["_answers$"]},
       "p-date": {"version": 1, "log_key_patterns": ["date"]},
       "p-value": {"version": 1, "log_key_patterns": ["value"]}, "p-id": {"version": 1, "log_key_patterns": ["id"]},
       "device": {"version": 1, "archive": ["Com1"]}, "device2": {"version": 1, "archive": ["nul.json"]}}
# Top-level answers a record at 1 holds that no reader at 2 takes: --apply refused, nothing written.
SHAPES = {"text": {"why_acme": "jane-plain-why"}, "list": ["jane-x"], "value": {"k": {"value": ["jane-a"]}}}


def write(path, data, ascii_only=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=ascii_only, indent=1)


def main(mode, home):
    folder = f"{home}/career-records"
    if mode == "record":
        write(f"{folder}/career.json", RECORD)
        write(f"{folder}/career-migrate.json", OWN)
        write(f"{folder}/archive/open_questions.json", EARLIER)
    elif mode == "own2":  # the person's lists, one key more
        write(f"{folder}/career-migrate.json", dict(OWN, log=OWN["log"] + ["never_claim"]))
    elif mode == "own":
        write(f"{folder}/career-migrate.json", OWN)
    elif mode == "schema3":
        write(f"{folder}/career.json", dict(RECORD, meta={"schema": 3}))
    elif mode == "plain":
        write(f"{folder}/career.json", PLAIN)
    elif mode.startswith("shape-"):
        write(f"{folder}/career.json", dict(RECORD, answers=SHAPES[mode[6:]]))
    elif mode == "surrogate":  # an archived value no file can hold (a lone surrogate, as JSON's escape)
        write(f"{folder}/career.json", dict(RECORD, cv_revision_history=["jane" + chr(0xD800)]), ascii_only=True)
        write(f"{folder}/career-migrate.json", OWN)
    elif mode.startswith("bad-"):
        write(f"{folder}/career.json", RECORD)
        write(f"{folder}/career-migrate.json", BAD[mode[4:]])
    else:
        sys.exit(f"no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
cat >"$T/t66.py" <<'PYEOF'
import collections
import copy
import hashlib
import json
import os
import re
import sys

part, tmp, scripts = sys.argv[1:4]
sys.path.insert(0, tmp)
sys.path.insert(0, scripts)
import f66  # noqa: E402  (the made-up records)

out = lambda name: open(f"{tmp}/n66-{name}.out", encoding="utf-8").read()  # noqa: E731
err = lambda name: open(f"{tmp}/n66-{name}.err", encoding="utf-8").read().splitlines()  # noqa: E731
code = lambda name: err(name)[-1]  # noqa: E731
load = lambda path: json.load(open(path, encoding="utf-8"))  # noqa: E731
tree = lambda name: load(f"{tmp}/n66-tree-{name}.json")  # noqa: E731
lines = lambda path: [json.loads(x) for x in open(path, encoding="utf-8")]  # noqa: E731
SIX = ("screen", "fit", "facts", "form", "letter", "review")
KEYS = [k for k in f66.RECORD["form_answers"] if not k.startswith("_")]
LOGGED = ("typed", "question", "history")


def leaves(value):
    """Every text and number of a value, at any depth, as texts (key names are not values)."""
    if isinstance(value, dict):
        return [x for inner in value.values() for x in leaves(inner)]
    if isinstance(value, list):
        return [x for inner in value for x in leaves(inner)]
    return [] if value is None or isinstance(value, bool) else [str(value)]


# Values of the fixture no line of migrate may print: every text (dates of 1999 and the short "Zq" among them) that
# is no part of a key name of the record (key names may be printed), and the made-up pay figures. A bare number is
# left out: a count could hold it.
NAMES = set()


def key_names(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            NAMES.add(key)
            key_names(inner)
    elif isinstance(value, list):
        for inner in value:
            key_names(inner)


key_names(f66.RECORD)
NAMES.add("career-migrate.pending.json")  # the marker's name holds "pending", a status of the fixture
SECRET = sorted({x for x in leaves(f66.RECORD) + leaves(f66.PLAIN) + leaves(f66.SHAPES) if x.strip()
                 and not any(x in name for name in NAMES) and not re.fullmatch(r"[0-9]+", x)} | {"61000", "75000"})
assert "1999-12-31" in SECRET and "Zq" in SECRET


def clean(*names):
    for name in names:
        text = out(name) + "\n".join(err(name))
        found = [v for v in SECRET if v in text]
        assert not found, (name, found)


def changed(one, two):
    """The files that differ between two snapshots ({path: sha256}), added and removed ones too."""
    return sorted(p for p in set(one) | set(two) if one.get(p) != two.get(p))


def step(path):
    """"a.b[2].c" as [("a", None), ("b", 2), ("c", None)]."""
    out_ = []
    for bit in path.split("."):
        found = re.fullmatch(r"([^\[\]]+)(?:\[([0-9]+)\])?", bit)
        out_.append((found.group(1), int(found.group(2)) if found.group(2) else None))
    return out_


def put_back(record, path, value):
    """A key the log took by pattern, set again at its path."""
    holder, steps = record, step(path)
    for name, at in steps[:-1]:
        holder = holder[name] if at is None else holder[name][at - 1]
    name, at = steps[-1]
    assert at is None, path
    holder[name] = value


def rebuild(after, log, archive):
    """The old record from the record, the log and the archive (see the check's name)."""
    old = copy.deepcopy(after)
    meta = old["meta"]
    del meta["schema"], meta["migrated"]
    for held in archive:
        old[held["key"]] = held["value"]
    items, extra, pattern = collections.defaultdict(list), collections.defaultdict(dict), []
    for line in log:
        steps = step(line["path"])
        if steps[0][0] == "form_answers":
            extra[steps[1][0]][steps[2][0]] = line["value"]
        elif len(steps) == 1 and steps[0][1] is not None:
            items[steps[0][0]].append((steps[0][1], line["value"]))
        elif len(steps) == 1:
            old[steps[0][0]] = line["value"]
        else:
            pattern.append(line)
    for name, pairs in items.items():
        held = old.setdefault(name, [])
        for at, value in sorted(pairs, key=lambda p: p[0]):
            held.insert(at - 1, value)
    for line in pattern:
        put_back(old, line["path"], line["value"])
    answers, form = {}, dict(old.get("form_answers", {}))
    for key, entry in old.pop("answers").items():
        if key in f66.RECORD["answers"]:
            answers[key] = entry
        elif key.startswith("_"):
            form[key] = entry
        elif set(entry) <= {"value", "long"} and key not in extra:
            form[key] = entry.get("value", entry.get("long"))  # a plain text
        else:
            back = {"answer": entry.get("value", entry.get("long"))}
            back.update({("date" if k == "as_of" else k): v for k, v in entry.items() if k not in ("value", "long")})
            back.update(extra.get(key, {}))
            form[key] = back
    old["answers"], old["form_answers"] = answers, form
    return old


def fact_lines(facts):
    return sorted(f"{x['key']}: {x['value']} ({x['as_of']})" if isinstance(x, dict) else x for x in facts)


def plain_items(record):
    """experience with the ids migrate gave left out and an achievement's text as {text}."""
    given = {b.get("id") for item in f66.RECORD["experience"] for b in [item] + item.get("achievements", [])
             + item.get("bullets", []) if isinstance(b, dict)}
    out_ = []
    for item in record["experience"]:
        item = {k: v for k, v in item.items() if k != "id" or v in given}
        for name in ("achievements", "bullets"):
            if name in item:
                item[name] = [{k: v for k, v in (b if isinstance(b, dict) else {"text": b}).items()
                               if k != "id" or v in given} for b in item[name]]
        out_.append(item)
    return out_


if part != "tree" and not part.startswith("do-"):  # h66's record before and after, its log and archive files
    OLD, NEW = load(f"{tmp}/n66-before.json"), load(f"{tmp}/n66-after.json")
    LOG = lines(f"{tmp}/n66-log.jsonl")
    ARCHIVE = [load(f"{tmp}/n66-archive/{n}") for n in sorted(os.listdir(f"{tmp}/n66-archive"))]
    THIS = [a for a in ARCHIVE if a.get("migration") != f66.EARLIER["migration"]]

if part == "do-marker":  # t66.py do-marker <tmp> <scripts> <record>: a marker left by a run that wrote the record
    record = sys.argv[4]
    after = hashlib.sha256(open(record, "rb").read()).hexdigest()
    json.dump({"migration": "1999-12-30T08:00:00", "digest": "0" * 64, "after": after, "lists": "",
               "steps": ["answers"], "backup": "career.json.before-migrate-x.json"},
              open(os.path.join(os.path.dirname(record), "career-migrate.pending.json"), "w", encoding="utf-8"))
elif part.startswith("do-"):
    # t66.py do-<how> <tmp> <scripts> <env file> <name>: migrate --apply in this process, with one fault: its save
    # failing (do-cut), the record changed right after it was read (do-stale) or at the first archive file, after
    # the marker (do-stale2), the second archive file failing (do-arch), the backup's sync failing (do-backup);
    # stdout and stderr as run66 keeps them.
    envf, name = sys.argv[4:6]
    import jsenv
    import migratelib
    import recordlib
    env = jsenv.load(envf)
    full = OSError(28, "No space left on device")
    if part == "do-cut":
        def no_save(*_, **__):
            raise full
        recordlib.save = no_save
    elif part in ("do-arch", "do-stale2"):
        real, calls = migratelib.write_new, []

        def write_new(*given):
            calls.append(1)
            if part == "do-arch" and len(calls) == 2:
                raise full
            if part == "do-stale2" and len(calls) == 1:
                with open(env.path("MASTER_RECORD"), "ab") as f:
                    f.write(b" ")
            return real(*given)
        migratelib.write_new = write_new
    elif part == "do-backup":
        def no_sync(f):
            raise full
        migratelib.synced = no_sync
    else:
        planned = migratelib.plan

        def moved(*given):
            made = planned(*given)
            with open(env.path("MASTER_RECORD"), "ab") as f:
                f.write(b" ")
            return made
        migratelib.plan = moved
    with open(f"{tmp}/n66-{name}.out", "w", encoding="utf-8") as o, \
            open(f"{tmp}/n66-{name}.err", "w", encoding="utf-8") as e:
        sys.stdout, sys.stderr = o, e
        try:
            rc = migratelib.main(env, True, None)
        except SystemExit as said:
            rc = said.code
        sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
        e.write(f"exit={rc}\n")
elif part == "tree":  # t66.py tree <tmp> <scripts> <folder> <out>: {path: sha256} of every file under a folder
    folder, target = sys.argv[4:6]
    snap = {}
    for root, _, files in os.walk(folder):
        for name in files:
            full = os.path.join(root, name)
            snap[os.path.relpath(full, folder).replace(os.sep, "/")] = hashlib.sha256(
                open(full, "rb").read()).hexdigest()
    json.dump(snap, open(target, "w", encoding="utf-8"))
elif part == "dry":
    assert code("dry") == "exit=0" and err("dry") == ["exit=0"], err("dry")
    assert tree("before") == tree("dry"), changed(tree("before"), tree("dry"))
    clean("dry")
    got = out("dry").splitlines()
    assert got[0].startswith("dry run, nothing written: migrate of career-records/career.json at schema 1"), got
    assert [x.split(":")[0] for x in got[1:]] == ["answers", "log", "archive", "facts", "bullet-ids", "facts",
                                                 "size", "not taken", "check"], got
    assert got[1] == ("answers: would move 4 keys to answers, 1 to long, 1 with typed words to the log, 2 with the "
                      "question and 1 with a history to the log, 1 note keys (_) carried as they are, 1 keys answers "
                      "holds already, read from answers after: heard_from: left in form_answers, 7 entries that are "
                      "no text answer, an empty one, one whose date is not YYYY-MM-DD or one that would read "
                      "otherwise: left"), got[1]
    assert got[2] == ("log: would move 5 lines from 3 keys (learnings 2, decisions 2, conversion_notes 1), 2 keys by "
                      "pattern (summary_words, typed_words) to career-log.jsonl"), got[2]
    assert got[3] == "archive: would move 3 keys to archive/ (open_questions, sources, cv_revision_history)", got[3]
    assert got[4] == ("facts: would move 2 fact lines into facts (notes 1, profile.facts 1), 1 converted under facts, "
                      "fact lines left elsewhere: skills 1"), got[4]
    assert got[5] == "bullet-ids: would give ids to 1 items and 2 bullets, 1 plain achievements made {id, text}"
    # profile.facts is in fit and form at 1; their sets at 2 show no facts: said, so the person can choose.
    assert got[6] == "facts: the lines of profile.facts leave the parts fit, form: their set at schema 2 shows no " \
        "facts", got[6]
    assert re.fullmatch(r"size: [0-9,]+ characters before, [0-9,]+ after", got[7]), got[7]
    # The keys no step takes, largest first, each with its size: what the person's file may name.
    sizes = [int(x.split(" ")[-1].replace(",", "")) for x in got[8][len("not taken: "):].replace(
        " characters", "").split(", ")]
    assert got[8].startswith("not taken: decisions ") and sizes == sorted(sizes, reverse=True), got[8]
    assert got[9].endswith(" (after)") and got[9].startswith("check: "), got[9]
elif part == "apply":
    assert code("apply") == "exit=0", err("apply")
    clean("apply")
    got = out("apply").splitlines()
    assert got[0] == "migrated: career-records/career.json is at schema 2, steps answers, log, archive, facts, " \
        "bullet-ids", got[0]
    assert got[1].startswith("answers: moved 4 keys") and got[5].startswith("bullet-ids: gave ids"), got
    wrote = got[-1]
    assert wrote.startswith("wrote: career-records/career.json.before-migrate-") and wrote.endswith(
        ", career-records/archive/open_questions-2.json, career-records/archive/sources.json, "
        "career-records/archive/cv_revision_history.json, 11 lines in career-records/career-log.jsonl, "
        "career-records/career.json"), wrote
    backup = wrote.split(", ")[0][len("wrote: "):]
    assert re.fullmatch(r"career-records/career\.json\.before-migrate-[0-9]{8}-[0-9]{6}\.json", backup), backup
    # The backup is a byte copy of the record as it was.
    assert tree("apply")[backup] == tree("before")["career-records/career.json"]
    import recordlib
    sch = recordlib.schema("career")
    assert NEW["meta"]["schema"] == 2 and recordlib.faults(NEW, sch, sch, "career") == [], \
        recordlib.faults(NEW, sch, sch, "career")
    assert set(NEW["meta"]["migrated"]) == {"answers", "log", "archive", "facts", "bullet-ids"}
    # Written: the backup, the two archive files, the log, the record; outside the record's folder only the change
    # log recordlib.save appends to; the earlier archive file and the person's migration file as they were.
    assert changed(tree("before"), tree("apply")) == sorted([
        backup, "career-records/archive/open_questions-2.json", "career-records/archive/sources.json",
        "career-records/archive/cv_revision_history.json",
        "career-records/career-log.jsonl", "career-records/career.json", "apply/changes.jsonl"]), \
        changed(tree("before"), tree("apply"))
    assert "career-records/career-migrate.pending.json" not in tree("apply")
    assert load(f"{tmp}/n66-archive/open_questions.json") == f66.EARLIER
    assert {a["key"] for a in THIS} == {"open_questions", "sources", "cv_revision_history"}
    assert all(set(a) == {"archived", "migration", "key", "value"} for a in THIS)
    assert all(set(x) == {"at", "migration", "path", "value"} for x in LOG) and len(LOG) == 11, LOG
    # The answers: value or long, as_of; typed, question and history only in the log.
    ans = NEW["answers"]
    assert ans["notice_period"] == {"value": "jane-one-month", "as_of": "1999-11-05", "source": "jane-chat"}, ans
    assert ans["start_date"] == {"long": f66.LONG, "as_of": "1999-11-06", "source": "jane-chat"}
    assert ans["relocation"] == {"value": "no relocation"} and ans["visa"]["status"] == "pending"
    assert ans["_about"] == f66.RECORD["form_answers"]["_about"] and ans["heard_from"] == f66.RECORD["answers"][
        "heard_from"]
    assert NEW["form_answers"] == {k: f66.RECORD["form_answers"][k] for k in (
        "heard_from", "years_of_experience", "pay_expectation", "remote_ok", "tools", "address_note", "empty_one",
        "motivation")}
    assert not any(k in json.dumps(NEW) for k in ("jane-typed", "What is your notice period?"))
    # facts and ids
    assert fact_lines(NEW["facts"]) == sorted(["contract.hours: 40 (1999-11-06)",
                                               "contract.type: permanent (1999-11-06)",
                                               "interview.no_calls_before: jane-ten-sharp (1999-11-06)"]), NEW["facts"]
    assert NEW["notes"] == ["Ask Beta Ltd about the team."] and NEW["profile"]["facts"] == []
    assert NEW["skills"] == f66.RECORD["skills"]  # a fact line elsewhere stays
    ids = [b["id"] for item in NEW["experience"] for b in [item] + item.get("achievements", [])
           + item.get("bullets", [])]
    assert ids == ["e1_2", "e1_2-1", "e1_2-2", "acme-x", "e1", "e1-1"], ids
    assert NEW["experience"][0]["achievements"][0] == {"id": "e1_2-1", "text": "Led a team of five at Acme."}
    # " Employers " counts as employer: both stay.
    assert NEW["decisions"] == f66.RECORD["decisions"][:2]
    for key in ("learnings", "open_questions", "sources", "cv_revision_history", "conversion_notes"):
        assert key not in NEW, key
elif part == "same":
    import careerlib
    view = lambda name: json.loads(out(name))  # noqa: E731
    old_form = f66.RECORD["form_answers"]
    # What a part may lose: the log's and the archive's values (typed, question and history among them), and what
    # every part at 2 leaves out by 0.65.0's rule: a pending item, an answer's source and status, a note key (_) of
    # the answers; and the old text of a key answers already held (a value at 2 is never overwritten).
    pending = [e for e in old_form.values() if isinstance(e, dict) and e.get("status") == "pending"]
    allowed = set(leaves([x["value"] for x in LOG]) + leaves([a["value"] for a in THIS]) + leaves(pending)
                  + leaves([{k: v for k, v in e.items() if k in ("source", "status")} for e in old_form.values()
                            if isinstance(e, dict)])
                  + leaves({k: v for k, v in old_form.items() if k.startswith("_") or k in f66.RECORD["answers"]})
                  + [""])  # an empty answer: no part at 2 prints it
    # A fact line of a holder the dry run named for a part: in the facts part after, as a fact.
    losing = {name for x in out("dry").splitlines() if x.startswith("facts: the lines of ")
              for name in x.split(" leave the parts ")[1].split(":")[0].split(", ")}
    facts_after = {(f["key"], f["value"]) for f in view("after-facts")["facts"]}
    for name in SIX:
        assert code(f"before-{name}") == "exit=0" and code(f"after-{name}") == "exit=0", (name, err(f"after-{name}"))
        before, after = view(f"before-{name}"), view(f"after-{name}")
        have = collections.Counter(leaves(after))
        missing = collections.Counter(leaves(before)) - have
        for text in missing:
            line = re.fullmatch(r"([\w.]+): (.+) \(([0-9-]+)\)", text)
            assert text in allowed or (line and have[line.group(1)] and have[line.group(2)]) or (
                line and name in losing and line.groups()[:2] in facts_after), (name, text)
        # The answers each part prints: the same texts, but for the key answers already held.
        if "form_answers" in before:
            one, two = before["form_answers"], after["form_answers"]
            text = lambda e: e.get("answer") if isinstance(e, dict) else e  # noqa: E731
            settled = {k: text(e) for k, e in one.items() if not k.startswith("_") and k != "heard_from"
                       and not (isinstance(e, dict) and e.get("status") == "pending") and text(e) != ""}
            assert settled == {k: text(e) for k, e in two.items() if k != "heard_from"}, (name, one, two)
    # career_view.py answer for every key: the same text, but for the pending one (at 1 answer printed it as
    # stored; at 2 it is not in the records, as 0.65.0 reads it) and the key answers already held.
    for key in KEYS:
        if key in ("visa", "heard_from"):
            continue
        assert out(f"before-answer-{key}") == out(f"after-answer-{key}") and err(f"before-answer-{key}") == \
            err(f"after-answer-{key}"), (key, out(f"before-answer-{key}"), out(f"after-answer-{key}"),
                                         err(f"after-answer-{key}"))
        assert code(f"after-answer-{key}") == ("exit=1" if key == "empty_one" else "exit=0"), key
    # The answers left in form_answers read as at 1: a boolean, a list and an object as JSON, the spaces kept.
    assert out("after-answer-remote_ok") == "true\n" and json.loads(out("after-answer-tools")) == [
        "jane-tool-go", "jane-tool-java"] and out("after-answer-motivation") == f66.SPACED + "\n"
    assert out("after-answer-visa") == "" and err("after-answer-visa") == ["not in the records", "exit=1"]
    assert out("after-answer-heard_from") == "a job board\n"
    # track.py sync's careerlib.answers_given: the same, but for the key answers already held.
    one, two = careerlib.answers_given(OLD), careerlib.answers_given(NEW)
    assert {k: str(v) for k, v in one.items() if k != "heard_from"} == \
        {k: str(v) for k, v in two.items() if k != "heard_from"}, (one, two)
elif part == "check":
    # check at 2: no item without an id; one fact line, the one no holder named (skills); a long answer is not
    # counted (long), the one left in form_answers is (motivation); the keys outside the vocabulary: visa and the
    # five left in form_answers that no vocabulary names.
    assert out("check") == "check: 1 values over 80 characters, 1 with first-person words, 1 facts as one string, " \
        "6 keys outside the vocabulary, 0 items with no id\n", out("check")
    assert out("check") == out("apply").splitlines()[-2] + "\n" == out("dry").splitlines()[-1].replace(
        " (after)", "") + "\n"
elif part == "rebuild":
    old = rebuild(NEW, LOG, THIS)
    holders = ("notes", "profile", "facts", "experience")
    assert {k: v for k, v in old.items() if k not in holders} == \
        {k: v for k, v in OLD.items() if k not in holders}, sorted(
            k for k in set(old) | set(OLD) if old.get(k) != OLD.get(k))
    assert {k: v for k, v in old["profile"].items() if k != "facts"} == \
        {k: v for k, v in OLD["profile"].items() if k != "facts"}
    # The fact lines: every one of the old record's, from its holders and facts, is a fact now.
    assert fact_lines(old["facts"]) == fact_lines(OLD["facts"] + OLD["notes"][:1] + OLD["profile"]["facts"])
    assert old["notes"] == OLD["notes"][1:] and old["profile"]["facts"] == []
    assert plain_items(old) == plain_items(OLD)
elif part == "again":
    assert code("again") == "exit=0" and tree("apply") == tree("again"), changed(tree("apply"), tree("again"))
    assert out("again") == "nothing to do: career-records/career.json is at schema 2 and steps answers, log, " \
        "archive, facts, bullet-ids are done\n", out("again")
    assert out("dry-again").splitlines()[0].endswith(": nothing to do") and tree("apply") == tree("dry-again")
elif part == "steps":
    # --steps answers, then the rest: the record, the log and the archive of all steps at once.
    two = load(f"{tmp}/n66-s.json")
    assert two == NEW, sorted(k for k in set(two) | set(NEW) if two.get(k) != NEW.get(k))
    strip = lambda x: {k: v for k, v in x.items() if k not in ("at", "migration", "archived")}  # noqa: E731
    assert [strip(x) for x in lines(f"{tmp}/n66-s-log.jsonl")] == [strip(x) for x in LOG]
    held = sorted(os.listdir(f"{tmp}/n66-s-archive"))
    assert held == sorted(os.listdir(f"{tmp}/n66-archive")), held
    assert [strip(load(f"{tmp}/n66-s-archive/{n}")) for n in held] == [strip(load(f"{tmp}/n66-archive/{n}"))
                                                                       for n in held]
    assert out("s-answers").splitlines()[1].startswith("answers: moved 4 keys") and code("s-rest") == "exit=0"
    assert out("s-rest").splitlines()[0].endswith("steps log, archive, facts, bullet-ids")
elif part == "cut":
    # A save that fails after the log was written: one line, what is written and where the backup is; the record
    # as it was; the marker left. Then --apply again: each log line once, one archive file a key.
    said = err("r-fail")
    assert said[-1] == "exit=1" and len(said) == 2, said
    assert said[0].startswith("migrate stopped at the record (OSError No space left on device): written: the "
                              "backup career-records/career.json.before-migrate-"), said[0]
    assert "11 lines in career-records/career-log.jsonl; not written: the record, as it was; run migrate --apply " \
        "again to finish; the backup: career-records/career.json.before-migrate-" in said[0], said[0]
    clean("r-fail", "r-again")
    assert tree("r-fail")["career-records/career.json"] == tree("r-before")["career-records/career.json"]
    assert "career-records/career-migrate.pending.json" in tree("r-fail")
    assert code("r-again") == "exit=0" and "was cut short: it is finished now" in out("r-again"), out("r-again")
    log = lines(f"{tmp}/n66-r-log.jsonl")
    assert sorted(x["path"] for x in log) == sorted(x["path"] for x in LOG) and len(log) == 11, log
    names = sorted(os.listdir(f"{tmp}/n66-r-archive"))
    assert names == ["cv_revision_history.json", "open_questions-2.json", "open_questions.json",
                     "sources.json"], names
    backups = [p for p in tree("r-again") if ".before-migrate-" in p]
    assert len(backups) == 1, backups
    assert load(f"{tmp}/n66-r.json") == NEW and "career-records/career-migrate.pending.json" not in tree("r-again")
elif part == "marker":
    said = err("m")
    assert said[-1] == "exit=1" and len(said) == 2 and said[0].startswith(
        "career-records/career-migrate.pending.json: a migration (2026-11-28T10:00:00) is pending for the record as "
        "it was then, not as it is now: nothing written; the person decides"), said
    assert tree("m-before") == tree("m-after") and out("m") == "" and err("m-dry") == said
elif part == "stale":
    said = err("t")
    assert said[-1] == "exit=3" and said[0] == "STALE: career-records/career.json changed since it was read: run the " \
        "command again", said
    assert changed(tree("t-before"), tree("t-after")) == ["career-records/career.json"]
elif part == "plain":
    got = out("p-dry").splitlines()
    assert "decisions: no item carries a scope: kept whole" in got[2], got
    assert "1 texts under facts that are no fact line: left" in got[4], got
    clean("p-dry", "p-apply")
    after = load(f"{tmp}/n66-p.json")
    assert after["decisions"] == f66.PLAIN["decisions"] and "learnings" not in after
    assert after["facts"] == [{"key": "contract.hours", "value": "40", "as_of": "1999-11-06"},
                              "jane-not-a-fact-line"], after["facts"]
    # The text left under facts does not fit schema 2: said, kept, and no refusal (no step wrote it).
    assert "schema 2: 1 places no step writes do not fit career.schema.json, kept as they are: career facts[2]" \
        in out("p-dry"), out("p-dry")
elif part == "bad":
    for name, want in (("json", "not valid JSON"), ("pattern", "log_key_patterns: a pattern over 100 characters"),
                       ("regex", "is no regular expression"), ("unknown", "unknown key move"),
                       ("kept", "archive: form_answers is moved by its own step, never named"),
                       ("both", "notes under both log and archive"), ("name", "cannot be a file name"),
                       ("version", "its version is not 1"), ("list", "log is not a list of texts"),
                       ("p-answers", "'_answers$' meets form_answers, a field the steps own or schema 2 names"),
                       ("p-date", "'date' meets "), ("p-value", "'value' meets "), ("p-id", "'id' meets "),
                       ("device", "'Com1' is a device name on Windows"),
                       ("device2", "'nul.json' is a device name on Windows")):
        said = err(f"x-{name}")
        assert len(said) == 2 and said[-1] == "exit=1" and "career-migrate.json: " in said[0] and \
            want in said[0], (name, said)
        assert out(f"x-{name}") == "" and tree(f"x-{name}-before") == tree(f"x-{name}-after"), name
        clean(f"x-{name}")
    assert err("x-steps") == ["--steps: no step pay (the steps: answers, log, archive, facts, bullet-ids)", "exit=1"]
    assert err("x-schema3") == ["MASTER_RECORD is at schema 3: this plugin reads 1 and 2; update the plugin",
                                "exit=1"], err("x-schema3")
    assert tree("x-steps-before") == tree("x-steps-after")
elif part == "shapes":
    # H1: a top-level answers no reader at 2 takes: the dry run names the place, --apply is refused, nothing written.
    for name, place in (("text", "answers.why_acme"), ("list", "answers"), ("value", "answers.k")):
        line = f"--apply would be refused: {place}: not the shape of schema 2: settle it with the person first"
        assert line in out(f"h-{name}-dry").splitlines() and code(f"h-{name}-dry") == "exit=0", (name, out(
            f"h-{name}-dry"))
        assert err(f"h-{name}") == [f"refused: {place}: not the shape of schema 2: settle it with the person first: "
                                    "nothing written", "exit=1"], (name, err(f"h-{name}"))
        assert tree(f"h-{name}-before") == tree(f"h-{name}-after"), name
        clean(f"h-{name}-dry", f"h-{name}")
elif part == "changelog":
    # H3: recordlib.save replaced the record, then could not write its change-log row: the record on disk decides.
    said = err("c")
    assert said[-1] == "exit=1" and len(said) == 2 and said[0].startswith(
        "the record is migrated; not written: its row in the change log (") and said[0].endswith(
        "); marker removed"), said
    assert out("c").startswith("migrated: career-records/career.json is at schema 2"), out("c")
    assert load(f"{tmp}/n66-c.json") == NEW and "career-records/career-migrate.pending.json" not in tree("c-after")
    clean("c")
elif part == "archive":
    # A write that fails at the second archive file: one line; the lists changed meanwhile stop a resume; with
    # the lists as they were, --apply again: one file a key, each log line once.
    said = err("a-fail")
    assert said[-1] == "exit=1" and len(said) == 2 and said[0].startswith(
        "migrate stopped at the archive (OSError No space left on device): written: the backup "), said
    assert "career-records/archive/open_questions-2.json; not written: the record, as it was; run migrate --apply " \
        "again to finish; the backup: career-records/career.json.before-migrate-" in said[0], said
    assert err("a-lists")[-1] == "exit=1" and err("a-lists")[0].startswith(
        "career-records/career-migrate.pending.json: the migration ") and \
        "was cut short with other migration lists than career-migrate.json holds now: nothing written" in \
        err("a-lists")[0], err("a-lists")
    assert tree("a-lists-before") == tree("a-lists-after")
    assert code("a-again") == "exit=0", err("a-again")
    names = sorted(os.listdir(f"{tmp}/n66-a-archive"))
    assert names == ["cv_revision_history.json", "open_questions-2.json", "open_questions.json",
                     "sources.json"], names
    log = lines(f"{tmp}/n66-a-log.jsonl")
    assert sorted(x["path"] for x in log) == sorted(x["path"] for x in LOG), log
    assert load(f"{tmp}/n66-a.json") == NEW
    clean("a-fail", "a-lists", "a-again")
elif part == "written":
    # The record written and only the marker left: the dry run says so, --apply removes the marker, nothing else.
    assert out("w-dry").splitlines()[0].endswith(": the migration 1999-12-30T08:00:00 wrote the record already: "
                                                 "--apply removes the marker"), out("w-dry")
    assert "career-records/career-migrate.pending.json" in tree("w-dry")
    assert out("w").splitlines()[0].endswith("wrote the record already: marker removed") and code("w") == "exit=0"
    assert out("w").splitlines()[1].startswith("nothing to do: "), out("w")
    assert changed(tree("w-before"), tree("w-after")) == ["career-records/career-migrate.pending.json"]
elif part == "stale2":
    # H8: STALE after the marker: this run's marker removed, what stays said.
    said = err("t2")
    assert said[-1] == "exit=3" and said[0].startswith(
        "the record changed while it was migrated: not written; this try's archive files and log lines stay "
        "(migration ") and said[0].endswith("); run migrate again") and said[1].startswith("STALE: "), said
    assert "career-records/career-migrate.pending.json" not in tree("t2-after")
    assert "career-records/career.json" in changed(tree("t2-before"), tree("t2-after"))
elif part == "surrogate":
    said = err("u")
    assert said[-1] == "exit=1" and said[0].startswith("migrate stopped at the archive (UnicodeEncodeError): "), said
    assert not any(p.startswith("career-records/archive/cv_revision_history") for p in tree("u-after"))
    assert tree("u-before")["career-records/career.json"] == tree("u-after")["career-records/career.json"]
elif part == "backup":
    # H6: a backup write that fails half-way leaves no file a reader could take for the backup.
    said = err("b")
    assert said == ["migrate stopped at the backup (OSError No space left on device): written: nothing; not "
                    "written: the record, as it was", "exit=1"], said
    assert tree("b-before") == tree("b-after")
elif part == "notmarker":
    for name in ("n-backup", "n-steps"):
        assert err(name) == ["career-records/career-migrate.pending.json: cannot be read (ValueError): the person "
                             "decides (the backups: career.json.before-migrate-*.json)", "exit=1"], (name, err(name))
else:
    sys.exit(f"no part {part}")
PYEOF
f66() { "$PY" -I "$T/f66.py" "$@"; }
t66() { p66=$1; shift; "$PY" -I "$T/t66.py" "$p66" "$T" "$S" "$@"; }
# run66 <name> <command ...>: stdout in n66-<name>.out; stderr, then the exit code, in n66-<name>.err.
run66() { name66=$1; shift; "$@" >"$T/n66-$name66.out" 2>"$T/n66-$name66.err"; echo "exit=$?" >>"$T/n66-$name66.err"; }
tree66() { t66 tree "$H" "$T/n66-tree-$1.json"; }
c66() { "$PY" -I "$S/career_view.py" "$@" --env "$ENVF"; }
use "$T/h66"
f66 record "$H"
cp "$H/career-records/career.json" "$T/n66-before.json"
tree66 before
for p66 in screen fit facts form letter review; do run66 "before-$p66" c66 "$p66"; done
K66="notice_period relocation start_date visa heard_from years_of_experience pay_expectation remote_ok tools"
K66="$K66 address_note empty_one motivation"
for k66 in $K66; do run66 "before-answer-$k66" c66 answer "$k66"; done
run66 dry c66 migrate
tree66 dry
run66 apply c66 migrate --apply
tree66 apply
cp "$H/career-records/career.json" "$T/n66-after.json"
cp "$H/career-records/career-log.jsonl" "$T/n66-log.jsonl"
cp -r "$H/career-records/archive" "$T/n66-archive"
for p66 in screen fit facts form letter review; do run66 "after-$p66" c66 "$p66"; done
for k66 in $K66; do run66 "after-answer-$k66" c66 answer "$k66"; done
run66 check c66 check
run66 again c66 migrate --apply
tree66 again
run66 dry-again c66 migrate
tree66 dry-again
use "$T/h66s"
f66 record "$H"
run66 s-answers c66 migrate --apply --steps answers
run66 s-rest c66 migrate --apply --steps log,archive,facts,bullet-ids
cp "$H/career-records/career.json" "$T/n66-s.json"
cp "$H/career-records/career-log.jsonl" "$T/n66-s-log.jsonl"
cp -r "$H/career-records/archive" "$T/n66-s-archive"
use "$T/h66r"
f66 record "$H"
tree66 r-before
t66 do-cut "$ENVF" r-fail
tree66 r-fail
run66 r-again c66 migrate --apply
tree66 r-again
cp "$H/career-records/career.json" "$T/n66-r.json"
cp "$H/career-records/career-log.jsonl" "$T/n66-r-log.jsonl"
cp -r "$H/career-records/archive" "$T/n66-r-archive"
use "$T/h66m"
f66 record "$H"
printf '%s\n' '{"migration": "2026-11-28T10:00:00", "steps": ["answers"],' \
    ' "backup": "career.json.before-migrate-x.json",' \
    ' "digest": "0000000000000000000000000000000000000000000000000000000000000000"}' \
    >"$H/career-records/career-migrate.pending.json"
tree66 m-before
run66 m c66 migrate --apply
run66 m-dry c66 migrate
tree66 m-after
# Markers that are no marker: a backup that is no text, no steps.
printf '%s\n' '{"migration": "1999-12-30T08:00:00", "steps": ["answers"], "backup": 5}' \
    >"$H/career-records/career-migrate.pending.json"
run66 n-backup c66 migrate --apply
printf '%s\n' '{"migration": "1999-12-30T08:00:00", "steps": []}' >"$H/career-records/career-migrate.pending.json"
run66 n-steps c66 migrate --apply
rm "$H/career-records/career-migrate.pending.json"
# The record written and only the marker left (its digest of the record after).
run66 w-apply c66 migrate --apply
t66 do-marker "$H/career-records/career.json"
tree66 w-before
run66 w-dry c66 migrate
tree66 w-dry
run66 w c66 migrate --apply
tree66 w-after
# H1: answers at 1 that no reader at 2 takes.
for s66 in text list value; do
    f66 record "$H"
    rm -f "$H"/career-records/career.json.before-migrate-* "$H/career-records/career-log.jsonl"
    f66 "shape-$s66" "$H"
    tree66 "h-$s66-before"
    run66 "h-$s66-dry" c66 migrate
    run66 "h-$s66" c66 migrate --apply
    tree66 "h-$s66-after"
done
use "$T/h66t"
f66 record "$H"
tree66 t-before
t66 do-stale "$ENVF" t
tree66 t-after
f66 record "$H"
tree66 t2-before
t66 do-stale2 "$ENVF" t2
tree66 t2-after
# H6: the backup's sync fails: no backup file left.
f66 record "$H"
rm -rf "$H/career-records/archive" "$H/career-records/career-log.jsonl" "$H"/career-records/career.json.before-*
f66 record "$H"
tree66 b-before
t66 do-backup "$ENVF" b
tree66 b-after
# A value no file can hold, at the archive: one line, the record as it was.
f66 surrogate "$H"
tree66 u-before
run66 u c66 migrate --apply
tree66 u-after
# H3: recordlib.save replaces the record, then cannot write the change log (a folder in its place).
mkhome "$T/h66c" flat
use "$T/h66c"
f66 record "$H"
mkdir "$H/apply/changes.jsonl"
run66 c c66 migrate --apply
tree66 c-after
cp "$H/career-records/career.json" "$T/n66-c.json"
# The second archive file fails; the person's lists change; back as they were, --apply again.
mkhome "$T/h66a" flat
use "$T/h66a"
f66 record "$H"
t66 do-arch "$ENVF" a-fail
f66 own2 "$H"
tree66 a-lists-before
run66 a-lists c66 migrate --apply
tree66 a-lists-after
f66 own "$H"
run66 a-again c66 migrate --apply
cp "$H/career-records/career.json" "$T/n66-a.json"
cp "$H/career-records/career-log.jsonl" "$T/n66-a-log.jsonl"
cp -r "$H/career-records/archive" "$T/n66-a-archive"
use "$T/h66p"
f66 plain "$H"
run66 p-dry c66 migrate
run66 p-apply c66 migrate --apply
cp "$H/career-records/career.json" "$T/n66-p.json"
use "$T/h66x"
for b66 in json pattern regex unknown kept both name version list p-answers p-date p-value p-id device device2; do
    f66 "bad-$b66" "$H"
    tree66 "x-$b66-before"
    run66 "x-$b66" c66 migrate --apply
    tree66 "x-$b66-after"
done
f66 record "$H"
tree66 x-steps-before
run66 x-steps c66 migrate --apply --steps answers,pay
tree66 x-steps-after
f66 schema3 "$H"
run66 x-schema3 c66 migrate --apply
check "career_view migrate 0.66.0: the dry run writes nothing and prints counts and key names, never a value" t66 dry
check "career_view migrate 0.66.0: --apply: a byte-copy backup, schema 2 that passes the schema file, every move" \
    t66 apply
check "career_view migrate 0.66.0: every part, answer and answers_given read the same answers after the migration" \
    t66 same
check "career_view migrate 0.66.0: check after it: no item without an id, only the fact lines no holder named" \
    t66 check
check "career_view migrate 0.66.0: the old record is rebuilt from the record, the log and the archive" t66 rebuild
check "career_view migrate 0.66.0: --apply a second time changes no file" t66 again
check "career_view migrate 0.66.0: --steps answers, then the rest, equals all steps at once" t66 steps
check "career_view migrate 0.66.0: a save that fails after the log: one line; again: each log line once" t66 cut
check "career_view migrate 0.66.0: a marker of another digest stops the run, nothing written" t66 marker
check "career_view migrate 0.66.0: a record changed since it was read is refused (STALE), nothing written" t66 stale
check "career_view migrate 0.66.0: decisions with no scope stay whole; a text under facts that is no fact line stays" \
    t66 plain
check "career_view migrate 0.66.0: an unusable migration file, step or schema is one line, exit 1, nothing written" \
    t66 bad
check "career_view migrate 0.66.0: answers no reader at 2 takes: named by the dry run, --apply refused" t66 shapes
check "career_view migrate 0.66.0: the record replaced but no change-log row: said so, the marker removed" \
    t66 changelog
check "career_view migrate 0.66.0: the second archive file fails; other lists stop the resume; again: each once" \
    t66 archive
check "career_view migrate 0.66.0: the record written and only the marker left: --apply removes the marker" \
    t66 written
check "career_view migrate 0.66.0: STALE after the marker: this run's marker removed, what stays said" t66 stale2
check "career_view migrate 0.66.0: a value no file can hold stops at the archive in one line" t66 surrogate
check "career_view migrate 0.66.0: a backup that fails half-way leaves no file" t66 backup
check "career_view migrate 0.66.0: a marker with a backup that is no text, or no steps, is one line" t66 notmarker
# --- 0.67.0 (the plan's commit 14, part one): status groups, reason codes, three enums ---
# h67: a made-up tracker with a job in every status (groups, readers, "the same before and after" on h67b, a copy
# with the new fields); h67s: one run's journal for track.py sync; h67e: track.py end and set; h67r: employer.py
# check --record; h67c: collect_postings.py --add; h67q: a question at done, and questions.py record.
for h67 in h67 h67s h67e h67r h67q; do mkhome "$T/$h67" old; done
mkhome "$T/h67c" flat
cat >"$T/f67.py" <<'PYEOF'
import copy
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
S = os.environ["SCRIPTS"]
STATUSES = ["found", "pending", "to-apply", "account-needed", "needs-person", "needs-captcha", "submitted", "skipped",
            "excluded", "failed", "closed", "declined"]
ODD = ["needs-jane", "", None, "bogus", "done"]  # an older status, none, and words outside the vocabulary
FIT = {"action": "apply", "grade": "high", "gaps": [], "platform": "Greenhouse", "variant": "Backend",
       "apply_url": "https://example.com/apply",
       "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def jobs_of(path):
    data = load(path)
    return {j["id"]: j for j in data.get("jobs") or [j for c in data.get("companies", []) for j in c["jobs"]]}


def every_status():
    """A job in every status at Acme Corp; the waiting ones with waits_on, the sent one with its date."""
    out = []
    for n, status in enumerate(STATUSES, 1):
        job = {"id": f"A{n:02}", "title": f"Engineer {n}", "url": f"https://example.com/a{n}", "status": status,
               "applied": "", "outcome": f"made up {status}", "date": f"2026-11-{n:02}",
               "history": [{"date": "2026-11-01", "status": status, "outcome": f"made up {status}"}]}
        if status not in ("found",):
            job["prep"] = dict(FIT, id=job["id"], title=job["title"])
            job["grade"] = "high"
        if status in ("account-needed", "needs-person", "needs-captcha"):
            job["waits_on"] = {"kind": {"account-needed": "account", "needs-person": "person",
                                        "needs-captcha": "captcha"}[status], "since": "2026-11-20"}
        if status == "submitted":
            job["applied"] = "2026-11-21"
        out.append(job)
    # An older status naming the person, and a row whose mode is the free text build_app_folders.py shows.
    out.append({"id": "A13", "title": "Engineer 13", "url": "https://example.com/a13", "status": "needs-jane",
                "applied": "", "outcome": "made up needs-jane", "prep": dict(FIT, id="A13", title="Engineer 13")})
    out.append({"id": "A14", "title": "Engineer 14", "url": "https://example.com/a14", "status": "pending",
                "applied": "", "outcome": "fit: apply", "mode": "Hybrid, 2 days", "location": "Rome",
                "prep": dict(FIT, id="A14", title="Engineer 14"), "grade": "high"})
    return out


def body(path, name):
    """The source of one top-level function or assignment of a script, to run the real code of a script that
    does its work on import."""
    import ast
    text = open(os.path.join(S, path), encoding="utf-8").read()
    for node in ast.parse(text).body:
        names = [node.name] if isinstance(node, ast.FunctionDef) else \
            [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
        if name in names:
            return ast.get_source_segment(text, node)
    raise KeyError(name)


def real(path, names, **known):
    """The named functions and values of a script, run from its own source with the given names around them."""
    space = dict(known)
    for name in names:
        exec(body(path, name), space)  # noqa: S102 - the plugin's own source
    return space


def groups():
    """The nine places of 0.65.0 (and views.py's list), each called where it can be, against the old literal's
    value, for every status and a few odd ones."""
    import trackerlib as tl
    import recordlib as rl
    import export_dashboard as ed
    old_wop = lambda s: s == "account-needed" or (s or "").startswith("needs-")  # noqa: E731 - 0.65.0's
    old_open = {"needs-person": "waiting on you", "needs-captcha": "waiting on you (captcha)",
                "account-needed": "needs your account on the site", "to-apply": "ready to send",
                "pending": "not prepared yet", "found": "not prepared yet"}
    # build_app_folders.py's labels, in appview.py since 0.69.0
    folders = real("appview.py", ["OPEN", "open_label"], is_open=tl.is_open,
                   waits_on_person=tl.waits_on_person)
    assert folders["OPEN"] == old_open
    done_old = ("submitted", "excluded", "skipped", "closed", "declined", "failed")
    ended_jobs = real("questions.py", ["ended_jobs"], flat_jobs=tl.flat_jobs, is_over=tl.is_over)["ended_jobs"]
    wait_kind = real("track.py", ["WAIT_KIND"])["WAIT_KIND"]
    assert set(wait_kind) == set(tl.STATUS_GROUPS["waiting"]) == {"account-needed", "needs-person", "needs-captcha"}
    places = {
        # trackerlib.ended (ENDED_STATUS), called
        "trackerlib ended": (lambda s: s in ("excluded", "closed", "declined", "skipped", "failed"),
                             lambda s: tl.ended({"status": s})[0] != ""),
        "trackerlib waits_on_person": (old_wop, tl.waits_on_person),
        # recordlib.rules (WAITING), called: a job made waiting with no waits_on is a fault
        "recordlib rules": (lambda s: s in ("account-needed", "needs-person", "needs-captcha"),
                            lambda s: bool(rl.rules("tracker", "J", {"status": "earlier"},
                                                    {"status": s, "applied": "2026-11-01"}))),
        "track.py WAIT_KIND": (lambda s: s in {"account-needed": 1, "needs-person": 1, "needs-captcha": 1},
                               tl.is_waiting),
        # questions.py ended_jobs (DONE), its own source run
        "questions.py ended_jobs": (lambda s: s in done_old,
                                    lambda s: "J" in ended_jobs({"jobs": [{"id": "J", "status": s}]}, {})[1]),
        "questions.py asks (DONE[1:])": (lambda s: s in done_old[1:], tl.is_ended),
        "export_dashboard open_job": (lambda s: old_wop(s) or s == "to-apply", ed.open_job),
        "track.py regrade": (lambda s: s in ("pending", "to-apply", "submitted") or old_wop(s),
                             lambda s: tl.is_to_send(s) or tl.is_sent(s) or tl.waits_on_person(s)),
        "usage.py turned_down (RULE_STAGES)": (lambda s: s in ("excluded", "submitted", "skipped", "closed",
                                                                "declined", "failed"), tl.is_over),
        "views.py queue (WAITING)": (lambda s: s in ("pending", "to-apply", "account-needed", "needs-person",
                                                     "needs-captcha"), tl.is_to_send),
    }
    for s in STATUSES + ODD:
        for name, (was, now) in places.items():
            assert bool(was(s)) == bool(now(s)), (name, s)
        # build_app_folders.open_label, its own source run: the same label as 0.65.0's expression
        assert folders["open_label"](s) == (old_open.get(s) or ("waiting on you" if old_wop(s) else "")), s
    # Each group lists statuses of the vocabulary; the nine places hold no literal of their own any more.
    for g, members in tl.STATUS_GROUPS.items():
        assert members and set(members) <= set(tl.STATUSES), g
    text = lambda f: open(os.path.join(S, f), encoding="utf-8").read()  # noqa: E731
    assert "DONE = (" not in text("questions.py") and "RULE_STAGES" not in text("usage.py")
    assert 'status == "to-apply"' not in text("export_dashboard.py")
    assert '("pending", "to-apply", "submitted")' not in text("track.py")
    assert 'ENDED_STATUS = ("' not in text("trackerlib.py") and 'WAITING = ("' not in text("recordlib.py")
    assert 'WAITING = ("' not in text("views.py")
    # tune.py keeps its own list (no group: excluded is answered before it, failed is no verdict).
    assert 'in ("skipped", "closed", "declined")' in text("tune.py")
    # variants.py keeps its own two lists (no group): as in 0.65.0.
    assert 'PASSED = ("to-apply", "needs-person", "account-needed", "submitted")' in text("variants.py")
    # The reason codes: 15, each with a status of the vocabulary; the workflow lists the platform keys of the schema.
    assert len(tl.REASONS) == 15 and set(tl.REASON_STATUS) == set(tl.REASONS)
    assert set(tl.REASON_STATUS.values()) == {"skipped", "excluded", "closed", "declined", "failed"}
    js = open(os.path.join(S, "..", "workflows", "screen-and-prepare.js"), encoding="utf-8").read()
    listed = re.search(r"const PLATFORM_KEYS = \[([^\]]*)\]", js).group(1)
    assert re.findall(r"'([a-z-]+)'", listed) == list(tl.PLATFORM_KEYS), listed
    assert "platform_key: { type: 'string', enum: PLATFORM_KEYS }" in js


def mappers():
    import trackerlib as tl
    platforms = {"LinkedIn Easy Apply": "linkedin-easy-apply", "linkedin": "linkedin", "Greenhouse": "greenhouse",
                 "Ashby": "ashby", "Lever": "lever", "Workday (Acme)": "workday", "Workable": "workable",
                 "Teamtailor": "teamtailor", "SmartRecruiters": "smartrecruiters", "Recruitee": "recruitee",
                 "Personio": "personio", "BambooHR": "bamboohr", "SuccessFactors": "successfactors",
                 "Himalayas": "himalayas", "Indeed Apply": "indeed", "email (jobs@acme.example)": "email",
                 "LinkedIn to company site": "company-site", "Acme's careers page": "company-site",
                 "HiBob": "other", "Acme Jobs": "other", "": "other", "clever hire": "other"}
    for text, key in platforms.items():
        assert tl.platform_key(text) == key, (text, tl.platform_key(text))
        assert key in tl.PLATFORM_KEYS
    modes = {"Rome, hybrid": "hybrid", "Hybrid (2 days in office)": "hybrid", "Remote (EU)": "remote",
             "fully remote": "remote", "On-site in Oslo": "on-site", "onsite": "on-site", "Remote or hybrid": "unknown",
             "Rome": "unknown", "": "unknown", "remote, with on-site weeks": "unknown",
             "Oslo, not remote": "unknown", "non-remote": "unknown", "no remote work": "unknown"}
    for text, key in modes.items():
        assert tl.mode_key(text) == key, (text, tl.mode_key(text))
    variants = ("Backend", "Backend Lead")
    cvs = {"Backend Lead": "Backend Lead", "backend-lead": "Backend Lead",
           "Jane-Doe-CV-Backend-Lead.pdf": "Backend Lead",
           "C:/cv/Jane-Doe-CV-Backend.pdf": "Backend", "2 Backend Lead.json": "Backend Lead", "Frontend": "other",
           "": "other", "Lead": "other"}
    for text, key in cvs.items():
        assert tl.cv_variant(text, variants) == key, (text, tl.cv_variant(text, variants))
    # The words a skip's reason holds today, as sync and regrade write them, give their codes.
    reasons = {"a hard gap: on-site in Oslo": ("fit-hard", ""), "fit: a hard gap: pay": ("fit-hard", ""),
               "not a high fit (APPLY_FITS=high): Go": ("fit-cut-apply-fits", "APPLY_FITS"),
               "long-shot: 2 soft gap kinds (LONG_SHOTS_PER_DAY=0): Go": ("fit-cut-long-shots", "LONG_SHOTS_PER_DAY"),
               "weak: 3 soft gap kinds (WEAK_PER_DAY=0): Go": ("fit-cut-long-shots", "WEAK_PER_DAY"),
               "weak: 3 soft gap kinds (LONG_SHOTS_PER_DAY=0): Go": ("fit-cut-long-shots", "WEAK_PER_DAY"),
               "fit: long-shot: 2 soft gap kinds (WEAK_PER_DAY=0): Go": ("fit-cut-long-shots",
                                                                   "LONG_SHOTS_PER_DAY"),
               "the posting is closed": ("fit-skip", ""), "": ("fit-skip", "")}
    for text, code in reasons.items():
        assert tl.fit_reason(text) == code, (text, tl.fit_reason(text))
    import collect_postings as cp
    left = {"repost of J7": ("repost", "J7"), "the same job as P1, skipped for fit": ("duplicate", "P1"),
            "the same job as S1 (already in the tracker)": ("duplicate", "S1"),
            "the same job as P2 (found twice this run)": ("duplicate", "P2"),
            "fit: a hard gap: other-language role (title: Go): no work use in the record": ("fit-hard", ""),
            "Acme: 3 of 3 applications sent (its limit)": ("employer-limit", ""),
            "outside your places: Oslo": ("location", ""), "hires only in Poland": ("location", ""),
            "works US hours": ("location", ""), "something new": ("other", "")}
    for text, code in left.items():
        assert cp.left_code(text) == code, (text, cp.left_code(text))


def readers(env_file):
    """Each reader of a note's words: the code first, the words without one, the words for an unknown code."""
    import jsenv
    import choices
    import reposts
    import trackerlib as tl
    env = jsenv.load(env_file)
    cut_words = "fit: not a high fit (APPLY_FITS=high): Go"
    # choices.setting_cut (APPLY_FITS is normal in this home, LONG_SHOTS_PER_DAY 0, WEAK_PER_DAY 2)
    skip = lambda **x: dict({"status": "skipped"}, **x)  # noqa: E731 - a skipped row
    assert choices.setting_cut(cut_words, env) == "APPLY_FITS"  # no row: the words, as before
    assert choices.setting_cut(cut_words, env, skip(note=cut_words)) == "APPLY_FITS"  # no code: the words
    assert choices.setting_cut("a note by hand", env, skip(reason="fit-cut-apply-fits")) == "APPLY_FITS"  # the code
    assert choices.setting_cut(cut_words, env, skip(reason="fit-hard")) == ""  # code and words disagree: the code
    assert choices.setting_cut(cut_words, env, skip(reason="fit-newer-code")) == "APPLY_FITS"  # unknown: the words
    long_cut = skip(reason="fit-cut-long-shots", reason_detail="WEAK_PER_DAY")
    assert choices.setting_cut("x", env, long_cut) == "WEAK_PER_DAY"
    assert choices.setting_cut("x", env, dict(long_cut, reason_detail="LONG_SHOTS_PER_DAY")) == ""
    # A weak cut whose sentence names LONG_SHOTS_PER_DAY (written before 0.51.0): by its words and by the code sync
    # writes for it, the same answer, WEAK_PER_DAY (the first word decides).
    weak = "weak: 3 soft gap kinds (LONG_SHOTS_PER_DAY=0): Go"
    code, detail = tl.fit_reason(weak)
    assert choices.setting_cut(weak, env) == "WEAK_PER_DAY"
    assert choices.setting_cut(weak, env, skip(reason=code, reason_detail=detail)) == "WEAK_PER_DAY"
    assert choices.setting_cut(weak, env, skip(reason=code)) == "WEAK_PER_DAY"  # no detail: the note's first word
    # A code whose status is not the row's (another writer moved it): the words count (K13).
    assert tl.reason_code({"reason": "repost", "status": "found"}) == ""
    assert tl.reason_code({"reason": "repost", "status": "closed"}) == ""
    assert tl.reason_code({"reason": "repost", "status": "skipped"}) == "repost"
    assert choices.setting_cut(cut_words, env, {"reason": "fit-hard", "status": "found"}) == "APPLY_FITS"
    assert choices.setting_cut(cut_words, env, {"reason": "fit-hard", "status": "closed"}) == "APPLY_FITS"
    # choices.regraded: a cut grade() made is undone by its code, else by the reason's words.
    prep = dict(FIT, action="skip", reason="the posting is closed", gaps=[], grade="normal")
    assert choices.regraded(prep)["action"] == "skip"  # the fit check's own skip: kept (words)
    assert choices.regraded(prep, code="fit-cut-apply-fits")["action"] == "apply"  # the code: a cut, undone
    own = dict(prep, reason="not a high fit (APPLY_FITS=high): x")
    assert choices.regraded(own)["action"] == "apply" and choices.regraded(own, code="fit-skip")["action"] == "skip"
    assert choices.regraded(own, code="newer-code")["action"] == "apply"  # unknown: the words
    # reposts.Index: a recent skip counts as a fit skip by its code, else by "fit:" in its last history note.
    day = __import__("datetime").date.today().isoformat()

    def row(i, title, note, **more):
        return dict({"id": i, "title": title, "status": "skipped", "url": f"https://example.com/{i}",
                     "history": [{"date": day, "status": "skipped", "note": note}]}, **more)
    tracker = {"jobs": [
        dict(row("R1", "Words Engineer", "fit: a hard gap: Go"), company="Acme"),
        dict(row("R2", "Code Engineer", "by hand", reason="fit-hard"), company="Acme"),
        dict(row("R3", "Disagree Engineer", "fit: a hard gap: Go", reason="repost"), company="Acme"),
        dict(row("R4", "Newer Engineer", "fit: a hard gap: Go", reason="fit-newer-code"), company="Acme"),
        dict(row("R5", "Band Engineer", "by hand", reason="pay-band", reason_detail="EUR 50-60k"), company="Acme"),
        dict(row("R6", "Cut Engineer", "x", reason="fit-cut-apply-fits"), company="Acme")]}
    index = reposts.Index(env, tracker)
    got = {i: bool(index.fit_skip_of("Acme", t)) for i, t in (
        ("R1", "Words Engineer"), ("R2", "Code Engineer"), ("R3", "Disagree Engineer"), ("R4", "Newer Engineer"),
        ("R5", "Band Engineer"), ("R6", "Cut Engineer"))}
    assert got == {"R1": True, "R2": True, "R3": False, "R4": True, "R5": True, "R6": False}, got
    assert tl.reason_code({"reason": "fit-newer-code", "status": "skipped"}) == ""
    assert tl.reason_code({"reason": "repost", "status": "skipped"}) == "repost"
    assert tl.reason_code(None) == "" and tl.reason_detail({"reason_detail": "J1"}) == ""


def main(mode, *more):
    if mode == "every":  # f67.py every <home>: the made-up tracker; CV versions; APPLY_FITS normal
        home = more[0]
        write(f"{home}/apply/targets.json", {"companies": [
            {"name": "Acme Corp", "verdict": "allow", "jobs": every_status()}]})
        for name in ("1 Backend.json", "2 Backend Lead.json"):
            write(f"{home}/CVs/versions/{name}", {"title": name})
        with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
            f.write("APPLY_FITS=normal\nLONG_SHOTS_PER_DAY=0\nWEAK_PER_DAY=2\n")
    elif mode == "fields":  # f67.py fields <tracker>: every job with the new fields, written in place
        path = more[0]
        import trackerlib as tl
        data = load(path)
        code_of = {s: c for c, s in reversed(list(tl.REASON_STATUS.items()))}
        for c in data["companies"]:
            for j in c["jobs"]:
                j.update(platform_key="greenhouse", cv_variant="Backend", mode_key="remote")
                if tl.is_ended(j["status"]):
                    j.update(reason=code_of[j["status"]], reason_detail="A01")
                if "prep" in j:
                    j["prep"].update(platform_key="greenhouse", cv_variant="Backend", mode_key="remote")
        write(path, data)
    elif mode == "same":  # f67.py same <dir a> <dir b> <names>: each command printed the same
        for name in more[2].split(","):
            a, b = (open(os.path.join(d, name), encoding="utf-8").read() for d in more[:2])
            assert a == b and a.strip(), (name, a[:300], b[:300])
    elif mode == "tree":  # f67.py tree <dir a> <dir b>: the same files with the same bytes, at least one
        files = lambda d: {os.path.relpath(os.path.join(r, n), d): open(os.path.join(r, n), "rb").read()  # noqa: E731
                           for r, _, names in os.walk(d) for n in names}
        a, b = files(more[0]), files(more[1])
        for d in (a, b):  # 0.69.0: the index's fingerprints read the records, which differ here: its folders only
            if "index.json" in d:
                d["index.json"] = sorted((k, v["folder"]) for k, v in json.loads(d["index.json"])["jobs"].items())
        assert a and a == b, (sorted(set(a) ^ set(b)), [k for k in a if a.get(k) != b.get(k)][:5])
    elif mode == "report":  # f67.py report <a.json> <b.json>: usage.py's report counts the same
        a, b = load(more[0]), load(more[1])
        for key in ("applications", "outcomes"):
            assert a.get(key) == b.get(key) and a.get("applications"), (key, a.get(key), b.get(key))
    elif mode == "regradecount":  # f67.py regradecount <tracker> <regrade dry run>: as 0.65.0's literal counts
        old_wop = lambda st: st == "account-needed" or (st or "").startswith("needs-")  # noqa: E731
        rows = jobs_of(more[0]).values()
        want = sum(1 for j in rows if (j["status"] in ("pending", "to-apply") or old_wop(j["status"]))
                   and (j.get("prep") or {}).get("requirements"))
        said = open(more[1], encoding="utf-8").read()
        assert f"regrade: {want} waiting to be sent with a stored fit" in said, (want, said)
    elif mode == "groups":
        groups()
    elif mode == "mappers":
        mappers()
    elif mode == "readers":
        readers(more[0])
    elif mode == "journal":  # f67.py journal <home> <dir>: Delta Labs' fit check, four found jobs
        home, tmp = more
        data = load(f"{home}/apply/targets.json")
        data["companies"].append({"name": "Delta Labs", "verdict": "allow", "jobs": [
            {"id": i, "title": "Engineer " + i, "url": "https://example.com/" + i, "status": "found", "applied": "",
             "outcome": ""} for i in ("D1", "D2", "D3", "D4", "D5")]})
        write(f"{home}/apply/targets.json", data)
        base = dict(FIT, open="yes", reason="fits", salary=0, letter_field="no", questions=[], must_haves=["Java"],
                    hires_in=[], read="full")
        jobs = [dict(base, id="D1", title="Engineer D1", gaps=[{"kind": "hard", "what": "on-site in Oslo"}]),
                dict(base, id="D2", title="Engineer D2", gaps=[{"kind": "stack", "what": "Go"},
                                                               {"kind": "scope", "what": "staff"}]),
                dict(base, id="D3", title="Engineer D3", action="skip", reason="the posting is closed", gaps=[]),
                dict(base, id="D4", title="Engineer D4", platform="LinkedIn to company site", platform_key="bogus",
                     variant="Backend Lead", setup="Rome, hybrid"),
                {k: v for k, v in dict(base, id="D5", title="Engineer D5", platform_key="Bogus").items()
                 if k != "platform"}]
        rows = [{"type": "started", "agentId": "f1", "label": "prep-fit:Delta Labs"},
                {"type": "result", "agentId": "f1", "result": {"company": "Delta Labs", "jobs": jobs}}]
        write(f"{tmp}/j67.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    elif mode == "synced":  # f67.py synced <tracker> <sync output>
        got, said = jobs_of(more[0]), open(more[1], encoding="utf-8").read()
        d1, d2, d3, d4 = (got[i] for i in ("D1", "D2", "D3", "D4"))
        assert (d1["status"], d1["reason"], d1.get("reason_detail")) == ("skipped", "fit-hard", None), d1
        assert d1["history"][-1]["reason"] == "fit-hard" and d1["outcome"].startswith("fit: a hard gap"), d1
        assert (d2["status"], d2["reason"], d2["reason_detail"]) == ("skipped", "fit-cut-long-shots",
                                                                    "LONG_SHOTS_PER_DAY"), d2
        assert (d3["status"], d3["reason"]) == ("skipped", "fit-skip"), d3
        assert d4["status"] == "pending" and "reason" not in d4, d4
        # The three keys beside their free fields: the agent's bogus key mapped and counted, the free fields kept.
        p = d4["prep"]
        assert (p["platform"], p["platform_key"]) == ("LinkedIn to company site", "company-site"), p
        assert (p["variant"], p["cv_variant"], p["setup"], p["mode_key"]) == ("Backend Lead", "Backend Lead",
                                                                            "Rome, hybrid", "hybrid"), p
        assert "mode_key" not in d1["prep"] and d1["prep"]["platform_key"] == "greenhouse", d1["prep"]
        d5 = got["D5"]["prep"]
        assert "platform" not in d5 and d5["platform_key"] == "other", d5
        assert "platform_key: 2 outside the list in the prepared files, mapped from platform" in said, said
    elif mode == "ended":  # f67.py ended <tracker> <dir>: track.py end and set, after the commands of the section
        got, tmp = jobs_of(more[0]), more[1]
        out = lambda n: open(f"{tmp}/e67-{n}.out", encoding="utf-8").read()  # noqa: E731
        want = {"A01": ("skipped", "repost", "A07", "repost: A07"), "A02": ("excluded", "employer-excluded", None,
                                                                         "employer excluded: Defence"),
                "A03": ("closed", "posting-closed", None, "posting-closed"),
                "A04": ("declined", "person-declined", None, "said no"), "A05": ("failed", "failed", None, "failed"),
                "A06": ("skipped", "pay-band", "EUR 50-60k", "pay-band: EUR 50-60k")}
        for i, (status, code, detail, note) in want.items():
            j = got[i]
            assert (j["status"], j.get("reason"), j.get("reason_detail"), j["outcome"]) == (status, code, detail,
                                                                                            note), j
            assert j["history"][-1].get("reason") == code, j["history"][-1]
        assert "EUR" not in out("pay"), out("pay")  # the printed line holds no pay figure
        assert "reason must be one of fit-hard, fit-cut-apply-fits" in out("unknown"), out("unknown")
        # 0.68.0: an ending is a fact: a detail over 60 characters is taken as the note, the job ended.
        assert "at most 60: taken as the note, the detail left empty" in out("long"), out("long")
        assert out("unknown").count("exit=1") == 1 and out("long").count("exit=0") == 1
        # Refused: nothing written for an unknown code; set writes no code, a new status or note drops one.
        assert (got["A08"]["status"], got["A08"].get("reason"), got["A08"].get("reason_detail"),
                got["A08"]["outcome"]) == ("skipped", "other", None, "0" * 61), got["A08"]
        assert (got["A10"]["status"], got["A10"].get("reason")) == ("skipped", None), got["A10"]
        assert (got["A11"]["status"], got["A11"].get("reason")) == ("found", None), got["A11"]
        assert got["A12"].get("reason") == "other" and got["A12"]["outcome"] == "kept", got["A12"]
        # 0.68.0: on an event (A12 is skipped) a value outside its list is left out and named, the record written.
        assert "left out: platform_key= is not one of linkedin, linkedin-easy-apply" in out("pk"), out("pk")
        assert "left out: mode_key= is not one of remote, hybrid, on-site, unknown" in out("mode"), out("mode")
        assert "left out: cv_variant= is not one of Backend, Backend Lead, other" in out("cvv"), out("cvv")
        assert all(out(n).endswith("exit=0\n") for n in ("pk", "mode", "cvv"))
        assert got["A12"].get("platform_key") != "Workday" and got["A12"].get("mode_key") != "Remote"
        assert out("cvo").endswith("exit=0\n") and got["A12"]["cv_variant"] == "other", (out("cvo"), got["A12"])
        n1, n2 = got["N1"], got["N2"]
        assert (n1.get("cv_variant"), n1.get("platform_key"), n1.get("mode_key")) == ("Backend Lead", "workday",
                                                                                     "remote"), n1
        # mode= is the free text it always was: written as typed, no key beside it.
        assert out("n2").endswith("exit=0\n") and n2["mode"] == "Hybrid, 2 days" and "mode_key" not in n2, n2
        # A pay figure typed where the code goes is masked in both refusals.
        for name in ("paycode", "payfile"):
            assert "70" not in out(name) and "[private]" in out(name), out(name)
        # A wait after an end: the job is open and holds no code (K1).
        a09 = got["A09"]
        assert (a09["status"], a09.get("reason"), a09.get("reason_detail")) == ("needs-person", None, None), a09
        # end --file: an unknown code is named and left out; a long detail is the note (0.68.0); the others are
        # written.
        said = out("file")
        assert "end --file: line 2, A08, not changed: no reason code 'bogus'" in said, said
        assert ("end --file: A09: the detail is 61 characters, at most 60: taken as the note, the detail left "
                "empty") in said, said
        assert (got["A07"]["status"], got["A07"]["reason"], got["A07"]["reason_detail"]) == \
            ("skipped", "duplicate", "A01"), got["A07"]
    elif mode == "reopened":  # f67.py reopened <tracker> <reopen dry run> <reopen --apply>
        got, dry = jobs_of(more[0]), open(more[1], encoding="utf-8").read()
        # C1: a cut by its code (no words); C2: the words, no code; C3: the words of a cut, the code fit-hard.
        assert "C1 |" in dry and "C2 |" in dry and "C3 |" not in dry, dry
        assert (got["C1"]["status"], got["C1"].get("reason"), got["C1"].get("reason_detail")) == ("found", None,
                                                                                                 None), got["C1"]
        assert got["C3"]["status"] == "skipped" and got["C3"]["reason"] == "fit-hard", got["C3"]
    elif mode == "cuts":  # f67.py cuts <tracker>: three cut rows for reopen
        data = load(more[0])
        row = lambda i, note, **x: dict({"id": i, "title": "Lead " + i, "url": "https://example.com/" + i,  # noqa: E731
                                         "status": "skipped", "applied": "", "outcome": note,
                                         "prep": dict(FIT, action="skip", reason="x", gaps=[])}, **x)
        data["companies"].append({"name": "Cut Co", "verdict": "allow", "jobs": [
            row("C1", "a note by hand", reason="fit-cut-apply-fits", reason_detail="APPLY_FITS"),
            row("C2", "fit: not a high fit (APPLY_FITS=high): Go"),
            row("C3", "fit: not a high fit (APPLY_FITS=high): Go", reason="fit-hard")]})
        write(more[0], data)
    elif mode == "hardprep":  # f67.py hardprep <tracker>: A03's stored fit holds a hard gap
        data = load(more[0])
        for c in data["companies"]:
            for j in c["jobs"]:
                if j["id"] == "A03":
                    j["prep"]["gaps"] = [{"kind": "hard", "what": "on-site in Oslo"}]
        write(more[0], data)
    elif mode == "employers":  # f67.py employers <home> <search file>: Acme Defence Systems excluded by decision
        home = more[0]
        write(f"{home}/apply/employer-checks.json", {"_about": "made up", "employers": {
            "Acme Defence Systems": {"checks": {}, "verdict": "exclude", "verdict_date": "2026-11-01",
                                     "decisions": [{"date": "2026-11-02", "verdict": "exclude",
                                                    "category": "defence"}]}}})
        # X1 is one id on two rows: end --file refuses it, and employer.py says so (K11).
        row = lambda i, title: {"id": i, "company": "Acme Defence Systems", "title": title,  # noqa: E731
                                "url": f"https://example.com/{i.lower()}-{title.lower()}", "status": "found",
                                "note": ""}
        write(f"{home}/apply/targets.json", {"jobs": [row("X1", "Engineer"), row("X1", "Lead"), row("X2", "Tester")]})
        posting = lambda i: {"id": i, "title": "Engineer", "url": f"https://example.com/{i.lower()}",  # noqa: E731
                             "location": "Rome, Italy", "date": "2026-11-28", "found_by": "script:greenhouse:acme",
                             "apply_url": f"https://example.com/{i.lower()}"}
        write(more[1], {"companies": [{"name": "Acme Defence Systems", "jobs": [posting("X1"), posting("X2")]}]})
    elif mode == "board":  # f67.py board <dir>: one Greenhouse board; one posting is tracked already (S1)
        posting = lambda n, title: {"title": title, "location": {"name": "Rome, Italy"},  # noqa: E731
                                    "absolute_url": f"https://boards.greenhouse.io/acme/jobs/{n}",
                                    "first_published": "2026-11-27T08:00:00Z", "content": "&lt;p&gt;x&lt;/p&gt;"}
        write(f"{more[0]}/greenhouse-acme.json", {"jobs": [posting(201, "Backend Engineer"),
                                                           posting(203, "Platform Engineer")]})
    elif mode == "question":  # f67.py question <home>: one question at done, one open decision with its job
        home = more[0]
        write(f"{home}/apply/questions.json", {"questions": {
            "fact-old": {"kind": "fact", "text": "Old?", "status": "done", "asked": "2026-11-01", "jobs": [],
                         "key": "old", "noted_at": "2026-11-02T00:00:00.000Z"},
            "job-a02-go": {"kind": "job", "text": "Apply?", "status": "open", "asked": "2026-11-01",
                           "jobs": ["A02"], "options": [{"value": "apply", "label": "Apply"},
                                                        {"value": "decline", "label": "Don't apply"}]}}})
    elif mode == "answered":  # f67.py answered <home> <list output>
        home = more[0]
        q = load(f"{home}/apply/questions.json")["questions"]
        assert q["fact-old"]["status"] == "answered" and q["job-a02-go"]["status"] == "answered", q
        a02 = jobs_of(f"{home}/apply/targets.json")["A02"]
        assert (a02["status"], a02.get("reason")) == ("declined", "person-declined"), a02
    else:
        sys.exit(f"f67.py: no mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
PYEOF
f67() { "$PY" -I "$T/f67.py" "$@"; }
# run67 <name> <command ...>: its output and exit code in e67-<name>.out
run67() { n=$1; shift; { "$@"; echo "exit=$?"; } >"$T/e67-$n.out" 2>&1; }
use "$T/h67"
f67 every "$H"
f67 question "$H"
check "0.67.0 groups: each of the nine places answers every status as its 0.65.0 literal did; the lists are named once" \
    f67 groups
check "0.67.0 mappers: platform_key, mode_key, cv_variant, fit_reason and left_code on made-up spellings; the rest other or unknown" \
    f67 mappers
check "0.67.0 readers: the code first, the note's words without one or with an unknown code; a code that disagrees wins" \
    f67 readers "$ENVF"
# The same before and after: h67b is h67 with the new fields on every job; every command that lists, counts or queues.
cp -R "$T/h67" "$T/h67b"
f67 fields "$T/h67b/apply/targets.json"
for h67 in h67 h67b; do
    use "$T/$h67"
    mkdir -p "$T/s67-$h67"
    for cmd67 in "list" "list skipped" "list --open" "list --count" "summary" "queue" "replies"; do
        # shellcheck disable=SC2086
        track $cmd67 >"$T/s67-$h67/$(echo "$cmd67" | tr ' -' '__').out" 2>&1
    done
done
check "0.67.0 safety: list, list <status>, --open, --count, summary, queue and replies print the same with the new fields" \
    f67 same "$T/s67-h67" "$T/s67-h67b" "list.out,list_skipped.out,list___open.out,list___count.out,summary.out,queue.out,replies.out"
for h67 in h67 h67b; do "$PY" -I "$S/records.py" check --env "$T/$h67/job-search.env" >"$T/s67-$h67/records.out" 2>&1; done
check "0.67.0 safety: records.py check prints the same with the new fields (no shape fault for them)" \
    f67 same "$T/s67-h67" "$T/s67-h67b" "records.out"
for h67 in h67 h67b; do
    use "$T/$h67"
    track reopen >"$T/s67-$h67/reopen.out" 2>&1
    track regrade >"$T/s67-$h67/regrade.out" 2>&1
    questions list >"$T/s67-$h67/questions.out" 2>&1
    "$PY" -I "$S/build_app_folders.py" --env "$ENVF" >"$T/s67-$h67/folders.out" 2>&1
    "$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/s67-$h67/check.out" 2>&1
    "$PY" -I "$S/usage.py" report --out "$T/s67-$h67/report.json" --env "$ENVF" >/dev/null 2>&1
done
check "0.67.0 safety: reopen and regrade dry runs, questions.py list and export_dashboard.py --check print the same" \
    f67 same "$T/s67-h67" "$T/s67-h67b" "reopen.out,regrade.out,questions.out,check.out"
check "0.67.0 safety: build_app_folders.py writes the same folders and files (the free-text mode shown as before)" sh -c '
    "$1" -I "$2" tree "$3/h67/job-applications" "$3/h67b/job-applications" &&
    grep -rq "Hybrid, 2 days" "$3/h67b/job-applications"' _ "$PY" "$T/f67.py" "$T"
check "0.67.0 safety: usage.py report counts the same applications and outcomes" \
    f67 report "$T/s67-h67/report.json" "$T/s67-h67b/report.json"
check "0.67.0 regrade: its count is 0.65.0's literal's (an older needs-<name> row too)" \
    f67 regradecount "$T/h67/apply/targets.json" "$T/s67-h67/regrade.out"
# sync: a hard gap, a long-shot cut, the fit check's own skip, an apply job with an agent's key outside the list.
use "$T/h67s"
f67 every "$H"
mkdir -p "$T/r67"
f67 journal "$H" "$T/r67"
track sync "$T/r67/j67.jsonl" --no-funnel >"$T/r67/sync.out" 2>&1
check "0.67.0 sync: a skip carries its code (fit-hard, fit-cut-long-shots with its key, fit-skip); the three keys beside their fields" \
    f67 synced "$H/apply/targets.json" "$T/r67/sync.out"
# regrade: a fit waiting to be sent whose stored fit is a hard gap now is skipped with fit-hard.
f67 hardprep "$H/apply/targets.json"
track regrade --apply >"$T/r67/regrade.out" 2>&1
check "0.67.0 regrade: a skip now carries fit-hard on the row and its history row" \
    dq "$H/apply/targets.json" '[(j["status"], j.get("reason"), j["history"][-1].get("reason")) for c in R["companies"] for j in c["jobs"] if j["id"] == "A03"] == [("skipped", "fit-hard", "fit-hard")]'
# track.py end, one code of each status; refused codes and details; set writes none and drops one; key=value enums.
use "$T/h67e"
f67 every "$H"
run67 repost track end A01 repost A07
run67 excl track end A02 employer-excluded "" "employer excluded: Defence"
run67 closed track end A03 posting-closed
run67 declined track end A04 person-declined "" "said no"
run67 failed track end A05 failed
run67 pay track end A06 pay-band "EUR 50-60k"
run67 unknown track end A08 bogus
run67 long track end A08 other "$(printf '%061d' 0)"
printf 'A07\tduplicate\tA01\t\nA08\tbogus\t\tx\nA09\tother\t%s\tx\n' "$(printf '%061d' 0)" >"$T/r67/end.tsv"
run67 file track end --file "$T/r67/end.tsv"
run67 set10 track set A10 skipped "by hand"
run67 end11 track end A11 other
run67 set11 track set A11 found "again"
run67 end12 track end A12 other "" "kept"
run67 set12 track set A12 skipped "" cv=none
run67 pk track set A12 skipped "" platform_key=Workday
run67 mode track set A12 skipped "" mode_key=Remote
run67 cvv track set A12 skipped "" cv_variant=Frontend
run67 cvo track set A12 skipped "" cv_variant=other
run67 add track add N1 "Acme Corp" "Engineer" "https://example.com/n1" cv=CVs/Jane-Doe-CV-Backend-Lead.pdf \
    platform="Workday (Acme)" mode_key=remote
run67 n2 track add N2 "Acme Corp" "Engineer" "https://example.com/n2" mode="Hybrid, 2 days"
run67 paycode track end A08 "EUR 70000 a year"
printf 'A08\tEUR 70000 a year\t\tx\n' >"$T/r67/pay.tsv"
run67 payfile track end --file "$T/r67/pay.tsv"
run67 endw track end A09 pay-band "EUR 50-60k"
run67 wait track wait A09 needs-person "asks a reference"
check "0.67.0 end: each code's status, the code and its detail beside the note; refused codes and details; set writes no code" \
    f67 ended "$H/apply/targets.json" "$T"
check "0.67.0 end: track.py --help end prints its usage with the codes" sh -c '
    "$1" -I "$2/track.py" --help end --env "$3" 2>&1 | grep -q "employer-excluded"' _ "$PY" "$S" "$ENVF"
# reopen: a cut by its code, by its words, and words of a cut under the code fit-hard (the code wins: no cut).
f67 cuts "$H/apply/targets.json"
track reopen >"$T/r67/reopen-dry.out" 2>&1
track reopen --apply >"$T/r67/reopen.out" 2>&1
check "0.67.0 reopen: a cut by its code or by its words comes back without its code; a code that is no cut stays" \
    f67 reopened "$H/apply/targets.json" "$T/r67/reopen-dry.out" "$T/r67/reopen.out"
# employer.py check --record: the excluded employer's job carries employer-excluded.
use "$T/h67r"
f67 employers "$H" "$T/r67/search.json"
employer check --file "$T/r67/search.json" --brief --record >"$T/r67/record.out" 2>&1
check "0.67.0 employer.py --record: X2 excluded with its note and employer-excluded; X1, on two rows, said and not counted" sh -c '
    grep -q "^end --file: line 1, X1, not changed: the id is on 2 rows$" "$1" &&
    grep -q "^recorded excluded: 1 job of 1 employer (track.py end --file); 0 already so or sent or ended; 1 not changed (named above)$" "$1" &&
    "$2" -I "$3/dq.py" "$4" "[(j[\"id\"], j[\"status\"], j.get(\"reason\"), j[\"note\"]) for j in R[\"jobs\"]] == [(\"X1\", \"found\", None, \"\"), (\"X1\", \"found\", None, \"\"), (\"X2\", \"excluded\", \"employer-excluded\", \"employer excluded: Defence industry\")]"' \
    _ "$T/r67/record.out" "$PY" "$T" "$H/apply/targets.json"
# collect_postings.py --add: a posting of a job tracked under another link is skipped with duplicate and its id.
use "$T/h67c"
searches add "Acme jobs" "engineer" source=greenhouse board=acme >/dev/null 2>&1
track add S1 "Acme" "Platform Engineer" "https://example.com/s1" >/dev/null 2>&1
f67 board "$T/r67-src"
"$PY" -I "$S/collect_postings.py" --since 2026-11-01 --from "$T/r67-src" --out "$T/r67/c-search.json" --add \
    --env "$ENVF" >"$T/r67/collect.out" 2>&1
check "0.67.0 collect --add: the one left out is skipped with its sentence, duplicate and the tracked job's id" \
    dq "$H/apply/targets.json" '[(j["status"], j.get("reason"), j.get("reason_detail")) for j in R["jobs"] if j["title"] == "Platform Engineer" and j["id"] != "S1"] == [("skipped", "duplicate", "S1")]'
# A question at done: read as answered, written as answered; a decline answer ends the job with person-declined.
use "$T/h67q"
f67 every "$H"
f67 question "$H"
questions list >"$T/r67/q-list.out" 2>&1
mkdir -p "$T/r67/qa/answers"
echo '{"answer": "decline"}' >"$T/r67/qa/answers/job-a02-go.json"
questions record "$T/r67/qa" >"$T/r67/q-record.out" 2>&1
check "0.67.0 questions: done is read and written as answered; a decline ends the job with person-declined" \
    f67 answered "$H"
# --- 0.68.0 (the plan's commit 14, part two): one command an event, to-apply, caps ---
# h68: a made-up tracker with a job in every status and a batch; h68b: its copy, planned (queue --plan), every reader
# compared with h68; h68w: signed-in; h68s and h68t: sent against set submitted; h68c: the caps and the keys; h68r: a
# hand-off file; h68y: a sync's own skip sentence; h68k: a planned job whose fit becomes a skip; h68m: twelve planned.
for h68 in h68 h68w h68s h68t h68c h68r h68y h68k h68m; do mkhome "$T/$h68" old; done
cat >"$T/f68.py" <<'PYEOF'
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
STATUSES = ["found", "pending", "to-apply", "account-needed", "needs-person", "needs-captcha", "submitted", "skipped",
            "excluded", "failed", "closed", "declined"]
FIT = {"action": "apply", "grade": "high", "gaps": [], "platform": "Greenhouse", "variant": "Backend",
       "apply_url": "https://example.com/apply",
       "requirements": [{"text": "Java", "place": "must", "level": "hands_on"}]}
SOFT = [{"kind": "stack", "what": "Go"}, {"kind": "scope", "what": "staff"}]
OWNER = re.compile(r"no owner")  # export_dashboard.py --check's line of the jobs no one holds
CAPS = {"note": 120, "to-do": 120, "wait": 80, "step name": 60, "outcome reason": 120, "question": 200,
        "waits text": 80, "login note": 120, "not_fit text": 120}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1))


def jobs_of(path):
    data = load(path)
    return {j["id"]: j for j in data.get("jobs") or [j for c in data.get("companies", []) for j in c["jobs"]]}


def text(n):
    """A made-up text of exactly n characters: words of six letters and a space."""
    words, out = "abcdef ghijkl mnopqr stuvwx yzabcd efghij".split(), ""
    i = 0
    while len(out) < n:
        out += words[i % len(words)] + " "
        i += 1
    out = out[:n]
    return out[:-1] + "x" if out.endswith(" ") else out


def job(job_id, status, grade="high", **more):
    row = {"id": job_id, "title": f"Engineer {job_id}", "url": f"https://example.com/{job_id}", "status": status,
           "applied": "", "outcome": f"made up {status}", "date": "2026-11-02",
           "history": [{"date": "2026-11-01", "status": status, "outcome": f"made up {status}"}]}
    if status != "found":
        row["prep"] = dict(FIT, id=job_id, title=row["title"], grade=grade, gaps=[] if grade == "high" else SOFT)
        row["grade"] = grade
    if status in ("account-needed", "needs-person", "needs-captcha"):
        row["waits_on"] = {"kind": {"account-needed": "account", "needs-person": "person",
                                    "needs-captcha": "captcha"}[status], "since": "2026-11-20"}
    if status == "submitted":
        row["applied"] = "2026-11-21"
    row.update(more)
    return row


def fixture():
    """A job in every status (A01-A12), an older needs-jane (A13), a pending normal fit (A15), three long-shots of
    which one was planned on an earlier day (L2), a pending skip (P4) and a pending job with no prep (P5)."""
    jobs = [job(f"A{n:02}", s) for n, s in enumerate(STATUSES, 1)]
    jobs.append(dict(job("A13", "needs-person"), status="needs-jane"))
    jobs.append(job("A15", "pending", "normal"))
    jobs += [job("L1", "pending", "long-shot"), job("L2", "to-apply", "long-shot"), job("L3", "pending", "long-shot")]
    jobs[-3]["prep"]["cv_pdf"] = "CVs/Jane-Doe-CV-Backend-Lead.pdf"  # L1: sent with cv=<variant>, its PDF recorded
    p4 = job("P4", "pending")
    p4["prep"]["action"] = "skip"
    jobs.append(p4)
    jobs.append({k: v for k, v in job("P5", "pending").items() if k not in ("prep", "grade")})
    return jobs


def normal(text_of, planned):
    """The output of a home before the plan, as the planned home prints it: a planned job's status to-apply."""
    out = []
    for line in text_of.splitlines():
        if any(re.search(r"(^|[^A-Za-z0-9])" + i + r"([^A-Za-z0-9]|$)", line) for i in planned):
            line = line.replace("pending  ", "to-apply ", 1) if "pending  " in line else \
                line.replace("pending", "to-apply", 1)
        out.append(line)
    return "\n".join(out)


def counts(text_of):
    """{(words before the count): n} of list --count's lines ("pending 4") or the summary's ("allow pending 4")."""
    return {tuple(p[:-1]): int(p[-1]) for p in (ln.split() for ln in text_of.splitlines())
            if len(p) >= 2 and p[-1].isdigit()}


def moved(had, n):
    """The counts after n jobs went from pending to to-apply, whatever words come before the status."""
    out = dict(had)
    pend = next(k for k in out if k[-1] == "pending")
    out[pend] -= n
    out = {k: v for k, v in out.items() if v}
    plan = pend[:-1] + ("to-apply",)
    out[plan] = out.get(plan, 0) + n
    return out


def figure_note():
    """A note of 130 characters whose figure 90 000 EUR straddles the cut at 117."""
    head = text(111) + " 90 000 EUR "
    return (head + text(130 - len(head)))[:130]


def link_note():
    """A note of 150 characters that ends in a long link."""
    head = text(40) + " see "
    return head + "https://example.com/" + "a" * (150 - len(head) - 20)


def shortens():
    """trackerlib.shorten: whole words, never a digit or a piece of a link before "...", one long word at the cap."""
    import trackerlib as tl
    assert tl.shorten("one two three", 10) == "one two..." and tl.shorten("one two", 10) == "one two"
    assert tl.shortened("pay 90 000 EUR a year", 15) == ("pay...", True)
    fig = tl.shorten(figure_note(), 120)
    assert len(fig) <= 120 and fig.endswith("...") and not fig[-4].isdigit() and " 90" not in fig, fig
    link = tl.shorten(link_note(), 120)
    assert "://" not in link and link == text(40) + " see...", link
    assert tl.shortened("x" * 130, 120) == ("x" * 117 + "...", False)
    for n in (119, 120, 121, 125, 300):
        out = tl.shorten(text(n), 120)
        assert len(out) <= 120 and (n <= 120 and out == text(n) or cut_ok(out, n, 120)), (n, out)


def cut_ok(stored, n, cap):
    """The stored text is text(n) cut at a word's end with "...", at most cap characters."""
    whole = text(n)
    head = stored[:-3]
    return (stored.endswith("...") and len(stored) <= cap and whole.startswith(head) and head
            and whole[len(head)] == " ")


def main(mode, *more):
    if mode == "text":  # f68.py text <n>
        print(text(int(more[0])))
    elif mode == "fixture":  # f68.py fixture <home>
        home = more[0]
        write(f"{home}/apply/targets.json", {"companies": [{"name": "Acme Corp", "verdict": "allow",
                                                             "jobs": fixture()}]})
        for name in ("1 Backend.json", "2 Backend Lead.json"):
            write(f"{home}/CVs/versions/{name}", {"title": name})
        with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
            f.write("APPLY_FITS=normal\nLONG_SHOTS_PER_DAY=1\nWEAK_PER_DAY=0\n")
        write(f"{home}/apply/empty.jsonl", "")
    elif mode == "sha":  # f68.py sha <file>...: one hash of the files (a missing one counts as none)
        h = hashlib.sha256()
        for path in more:
            h.update(open(path, "rb").read() if os.path.exists(path) else b"none")
        print(h.hexdigest())
    elif mode == "planned":  # f68.py planned <before tracker> <after tracker> <plan output> <queue output>
        a, b = jobs_of(more[0]), jobs_of(more[1])
        said, queue = open(more[2], encoding="utf-8").read(), open(more[3], encoding="utf-8").read()
        changed = sorted(i for i in a if a[i] != b[i])
        assert changed == ["A02", "A15"], changed
        for i in changed:
            assert (a[i]["status"], b[i]["status"]) == ("pending", "to-apply"), (a[i], b[i])
            assert b[i]["outcome"] == a[i]["outcome"], b[i]  # its note kept
            last = b[i]["history"][-1]
            assert last["status"] == "to-apply" and last["outcome"] == "planned: today's batch" and last["planned"]
            assert {k: v for k, v in b[i].items() if k not in ("status", "history")} == \
                {k: v for k, v in a[i].items() if k not in ("status", "history")}
        lines = said.splitlines()
        # The lines the plan prints are the queue's own, then its count; the batch: 7 lines, the held ones apart.
        assert lines[:-2] == queue.splitlines(), (lines, queue)
        assert lines[-2] == "queue --plan: 2 set to-apply (A02, A15); the batch: 7", lines[-2]
        # A planned long-shot of an earlier day (L2) keeps the day's room; the pending ones wait.
        assert re.search(r"(?m)^1 \| L2 \| long-shot \|", queue) and "held: L1 |" in queue and "held: L3 |" in queue
    elif mode == "same":  # f68.py same <dir before> <dir after> <names> <planned ids>: as the plan's status alone
        planned = more[3].split(",")
        for name in more[2].split(","):
            a, b = (open(os.path.join(d, name), encoding="utf-8").read() for d in more[:2])
            assert a.strip(), (name, a)
            if name == "logins.out":  # logins.py sync's rows, each sync's own time apart
                a, b = (re.sub(r'"checked": "[^"]*"', '"checked": ""', x) for x in (a, b))
            if name in ("count.out", "summary.out"):
                assert counts(b) == moved(counts(a), len(planned)), (name, counts(a), counts(b))
                continue
            assert normal(a, planned) == b.rstrip("\n") or normal(a, planned) == b, (name, a[:600], b[:600])
    elif mode == "goodfit":  # f68.py goodfit <tracker a> <tracker b>: variants.good_fit counts the same
        import variants
        import trackerlib as tl
        a, b = (tl.flat_jobs(load(p)) for p in more)
        for start, end in (("2026-11-01", "2026-11-30"), ("2026-11-29", "2026-11-29"), ("2020-01-01", "2030-12-31")):
            assert variants.good_fit(a, start, end) == variants.good_fit(b, start, end), (start, end)
    elif mode == "sentlike":  # f68.py sentlike <tracker a> <tracker b> <id>: sent from pending and from to-apply
        a, b = (jobs_of(p)[more[2]] for p in more[:2])
        assert a["status"] == b["status"] == "submitted" and a["applied"] == b["applied"], (a, b)
        plain = lambda h: [r for r in h if not r.get("planned")]  # noqa: E731
        assert plain(a["history"]) == plain(b["history"]), (a["history"], b["history"])
        assert {k: v for k, v in a.items() if k != "history"} == {k: v for k, v in b.items() if k != "history"}
    elif mode == "export":  # f68.py export <before> <after> <planned ids>: the same lines but the planned jobs'
        planned = more[2].split(",")
        a, b = (open(p, encoding="utf-8").read().splitlines() for p in more[:2])
        on = lambda ln: any(re.search(r"(^|[^A-Za-z0-9])" + i + r"([^A-Za-z0-9]|$)", ln) for i in planned)  # noqa
        gone, new = [x for x in a if x not in b], [x for x in b if x not in a]
        print("before only:", gone)
        print("after only:", new)
        assert a and all(on(x) or OWNER.search(x) for x in gone + new), (gone, new)
    elif mode == "waits":  # f68.py waits <home>: W1-W9 at Acme Corp and the login rows they wait on
        home = more[0]
        data = load(f"{home}/apply/targets.json")
        row = lambda i, status, hist=None, **x: dict({  # noqa: E731
            "id": i, "title": "Engineer " + i, "url": "https://example.com/" + i, "status": status, "applied": "",
            "outcome": "fit: apply", "grade": "high",
            "history": hist if hist is not None else [{"date": "2026-11-20", "status": status, "outcome": "fit: apply"}],
            "prep": {"action": "apply", "grade": "high", "gaps": [], "variant": "Backend",
                     "apply_url": "https://example.com/apply/" + i}}, **x)
        wait = lambda site: {"kind": "account", "since": "2026-11-21", **({"login": site} if site else {})}  # noqa
        click = lambda site, text_of: dict({"kind": "click", "text": text_of, "since": "2026-11-21"},  # noqa: E731
                                           **({"login": site} if site else {}))
        jobs = [row("W1", "pending"), row("W2", "to-apply"), row("W3", "pending"), row("W4", "pending"),
                row("W5", "pending"),
                # W6: no open status before its wait: back to pending
                row("W6", "account-needed", [{"date": "2026-11-21", "status": "account-needed", "outcome": "x"}],
                    waits_on=wait("Acme Careers"), todo=[click("Acme Careers", "sign in to Acme Careers")]),
                # W7: waits on LinkedIn Easy Apply, the row is LinkedIn: one site by its key
                row("W7", "account-needed", [{"date": "2026-11-20", "status": "pending", "outcome": "x"},
                                             {"date": "2026-11-21", "status": "account-needed", "outcome": "y"}],
                    waits_on=wait("LinkedIn Easy Apply"), todo=[click("LinkedIn Easy Apply", "sign in")]),
                # W8: its site is named otherwise, its form is on the row's Workday host
                row("W8", "account-needed", [{"date": "2026-11-20", "status": "to-apply", "outcome": "x"},
                                             {"date": "2026-11-21", "status": "account-needed", "outcome": "y"}],
                    waits_on=wait("Acme jobs portal"), apply_url="https://acme.wd5.myworkdayjobs.com/job/8"),
                # W9: names no site (a board that forwards); the Acme Careers row lists it
                row("W9", "account-needed", [{"date": "2026-11-20", "status": "found", "outcome": "x"},
                                             {"date": "2026-11-21", "status": "account-needed", "outcome": "y"}],
                    waits_on=wait(""), platform="LinkedIn", url="https://www.linkedin.com/jobs/view/99")]
        data["companies"][0]["jobs"] += jobs
        write(f"{home}/apply/targets.json", data)
    elif mode == "rows":  # f68.py rows <home>: the login rows (after the waits), written by hand
        home = more[0]
        site = lambda i, jobs, **x: dict({"id": i, "name": i, "kind": "site", "status": "needs-sign-in",  # noqa
                                          "origin": "sync", "checked": "2026-11-21T10:00:00",
                                          "note": "an application waits on this site's sign-in or account",
                                          "jobs": jobs}, **x)
        write(f"{home}/apply/logins.json", {"logins": [
            {"id": "Gmail", "name": "Gmail", "kind": "connector", "status": "needs-reconnect", "jobs": [],
             "checked": "2026-11-21T10:00:00", "note": "did not answer"},
            site("Acme Careers", ["W1", "W2", "W5", "W6", "W9"]), site("Beta Careers", ["W3"]),
            site("LinkedIn", ["W7"]), site("Acme Workday", [], link="https://acme.wd5.myworkdayjobs.com/login")]})
    elif mode == "signed":  # f68.py signed <home> <dir>
        home, d = more
        said = lambda n: open(f"{d}/e68-{n}.out", encoding="utf-8").read().splitlines()  # noqa: E731
        got = jobs_of(f"{home}/apply/targets.json")
        logins = {r["id"]: r for r in load(f"{home}/apply/logins.json")["logins"]}
        # Each goes back to the status it waited from, named in the line; a job that waited twice to the one before
        # both waits; one with no open status before its wait to pending; one naming no site, listed by the row.
        assert said("si")[0] == ("signed-in Acme Careers: 5 jobs back: W1 pending, W2 to-apply, W5 pending, "
                                 "W6 pending, W9 found, 4 to-dos removed, 1 to-do with no site left"), said("si")
        assert said("si-key")[0] == "signed-in LinkedIn: 1 job back: W7 pending, 1 to-do removed", said("si-key")
        assert said("si-host")[0] == "signed-in Acme Workday: 1 job back: W8 to-apply, 0 to-dos removed"
        back = {"W1": "pending", "W2": "to-apply", "W5": "pending", "W6": "pending", "W7": "pending",
                "W8": "to-apply", "W9": "found"}
        for i, status in back.items():
            w = got[i]
            assert w["status"] == status and "waits_on" not in w, w
            last = w["history"][-1]
            assert last["status"] == status and last["waits_on"]["kind"] == "account", last
        # Only a to-do naming the site goes; a click to-do naming none stays; W5's to-do of its first wait stays.
        assert [t["text"] for t in got["W1"]["todo"]] == ["sign in at the portal"], got["W1"]
        assert len(got["W1"]["history"][-1]["todo_dropped"]) == 1, got["W1"]["history"][-1]
        assert [t["kind"] for t in got["W5"]["todo"]] == ["todo"], got["W5"]
        assert not got["W6"].get("todo") and not got["W7"].get("todo"), (got["W6"], got["W7"])
        # Another site's wait and a wait on the person stay as they are.
        w3, w4 = got["W3"], got["W4"]
        assert w3["status"] == "account-needed" and w3["waits_on"]["login"] == "Beta Careers" and w3["todo"], w3
        assert w4["status"] == "needs-person" and w4["todo"], w4
        row = logins["Acme Careers"]
        assert (row["status"], row["origin"], row["jobs"]) == ("signed-in", "person", []), row
        assert row["history"][-1]["status"] == "needs-sign-in", row
        assert logins["Beta Careers"]["status"] == "needs-sign-in" and logins["Beta Careers"]["jobs"] == ["W3"]
        assert logins["Gmail"]["status"] == "needs-reconnect", logins["Gmail"]  # a connector is never a site
        assert said("si-gmail")[-1] == "exit=1" and "no login row names 'Gmail'" in said("si-gmail")[0]
    elif mode == "undone":  # f68.py undone <home> <dir>: a planned job whose fit is a skip now
        home, d = more
        a02, a15 = (jobs_of(f"{home}/apply/targets.json")[i] for i in ("A02", "A15"))
        assert a02["status"] == "pending" and a02["prep"]["action"] == "skip", a02
        assert a02["history"][-1] == {"date": a02["history"][-1]["date"], "status": "pending",
                                      "outcome": "plan undone: the fit is a skip now"}, a02["history"]
        assert a02["history"][-2]["planned"], a02["history"]
        assert a15["status"] == "to-apply", a15  # not in the journal: still planned
        queue = open(f"{d}/e68-undone-queue.out", encoding="utf-8").read()
        assert "| A02 |" not in queue and re.search(r"(?m)^1 \| A15 \|", queue), queue
        assert "A02: planned, a skip now: pending again, out of the batch" in \
            open(f"{d}/e68-undone-sync.out", encoding="utf-8").read()
    elif mode == "undojournal":  # f68.py undojournal <home>: Acme Corp's fit check, A02 a skip now
        home = more[0]
        fit = dict(FIT, id="A02", title="Engineer A02", action="skip", reason="the posting is closed", gaps=[],
                   open="no", salary=0, letter_field="no", questions=[], must_haves=["Java"], hires_in=[],
                   read="full")
        rows = [{"type": "started", "agentId": "f1", "label": "prep-fit:Acme Corp"},
                {"type": "result", "agentId": "f1", "result": {"company": "Acme Corp", "jobs": [fit]}}]
        write(f"{home}/apply/j68u.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    elif mode == "many":  # f68.py many <home>: twelve pending high fits, nothing else
        home = more[0]
        write(f"{home}/apply/targets.json", {"companies": [{"name": "Acme Corp", "verdict": "allow", "jobs": [
            job(f"M{n:02}", "pending") for n in range(1, 13)]}]})
    elif mode == "shorten":
        shortens()
    elif mode in ("wishes", "events", "files", "keys"):  # f68.py <part> <home> <dir of outputs>
        {"wishes": wishes, "events": events, "files": files, "keys": keys}[mode](*more)
    elif mode == "handoff":  # f68.py handoff <home> <output>
        home, said = more[0], open(more[1], encoding="utf-8").read().splitlines()
        got = jobs_of(f"{home}/apply/targets.json")
        assert said[0] == "line 1: refused: the to-do is 121 characters, the cap is 120: shorten it", said
        assert "line 2: the note was cut to 120 characters (it had 130)" in said, said
        assert "line 3: the note was cut to 120 characters (it had 300)" in said, said
        assert any(x.startswith("line 3: left out: bogus= is no key of track.py sent") for x in said), said
        assert "line 4: refused: the note is 121 characters, the cap is 120: shorten it" in said, said
        # A sent line with no cv= or letter=, and an event's set line with a stray argument: applied, the stray
        # argument left out, its pay figure masked.
        assert any(x.startswith("line 6: left out: [private] is no key of track.py set") for x in said), said
        assert "90,000" not in "\n".join(said), said
        assert said[-1] == "applied 4, refused 2", said
        assert got["A02"]["status"] == "skipped" and cut_ok(got["A02"]["outcome"], 130, 120), got["A02"]
        assert got["A15"]["status"] == "submitted" and cut_ok(got["A15"]["outcome"], 300, 120), got["A15"]
        assert got["L1"]["status"] == "submitted" and got["L1"]["outcome"] == "sent on Greenhouse", got["L1"]
        assert got["A03"]["status"] == "closed" and got["A03"]["outcome"] == "closed, said so", got["A03"]
        assert got["A01"]["status"] == "found" and not got["A01"].get("todo"), got["A01"]
    elif mode == "synced":  # f68.py synced <tracker> <sync output>
        z = jobs_of(more[0])["Z1"]
        said = open(more[1], encoding="utf-8").read()
        assert z["status"] == "skipped" and z["reason"] == "fit-skip", z
        assert len(z["outcome"]) <= 120 and z["outcome"].startswith("fit: the posting is closed: ") and \
            z["outcome"].endswith("..."), z["outcome"]
        assert z["history"][-1]["outcome"] == z["outcome"] and len(z["prep"]["reason"]) > 200, z
        assert " was cut to " not in said, said  # shortened by the script, never refused or announced
    elif mode == "journal":  # f68.py journal <home>: Z1 found at Acme Corp; a fit check skips it, a long reason
        home = more[0]
        data = load(f"{home}/apply/targets.json")
        data["companies"][0]["jobs"].append({"id": "Z1", "title": "Engineer Z1", "url": "https://example.com/Z1",
                                             "status": "found", "applied": "", "outcome": ""})
        write(f"{home}/apply/targets.json", data)
        fit = dict(FIT, id="Z1", title="Engineer Z1", action="skip", reason="the posting is closed: " + text(220),
                   gaps=[], open="no", salary=0, letter_field="no", questions=[], must_haves=["Java"], hires_in=[],
                   read="full")
        rows = [{"type": "started", "agentId": "f1", "label": "prep-fit:Acme Corp"},
                {"type": "result", "agentId": "f1", "result": {"company": "Acme Corp", "jobs": [fit]}}]
        write(f"{home}/apply/j68.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    elif mode == "figure":  # f68.py figure|link: the made-up notes of shortens()
        print(figure_note())
    elif mode == "link":
        print(link_note())
    else:
        sys.exit(f"no mode {mode}")


def outputs(home, d):
    out = lambda name: open(f"{d}/e68-{name}.out", encoding="utf-8").read()  # noqa: E731
    return out, (lambda name: out(name).splitlines()), jobs_of(f"{home}/apply/targets.json"), \
        load(f"{home}/apply/pipeline.json")


def wishes(home, d):
    """A wish over its cap: one line with both numbers, exit 1, every record as it was; at the cap: written whole."""
    out, lines, got, pipeline = outputs(home, d)
    for name, what, n in (("note-w", "note", 121), ("todo-w", "to-do", 121), ("wait-w", "wait", 81),
                          ("step-w", "step name", 61), ("question-w", "question", 201),
                          ("waits-w", "waits text", 81), ("login-w", "login note", 121),
                          ("notfit-w", "not_fit text", 121)):
        said = lines(name)
        assert said[-1] == "exit=1" and said[-2].endswith(
            f"the {what} is {n} characters, the cap is {CAPS[what]}: shorten it"), (name, said)
        assert out(f"{name}-sum0") == out(f"{name}-sum1"), name
    assert got["A01"]["outcome"] == text(120) and got["A01"]["status"] == "found", got["A01"]
    assert [t["text"] for t in got["A01"]["todo"]] == [text(120)], got["A01"]
    assert got["A15"]["status"] == "needs-person" and got["A15"]["outcome"] == text(80), got["A15"]
    steps = pipeline["A07"]["steps"]
    assert [s["name"] for s in steps] == [text(60)] and steps[0]["done"], steps
    questions = load(f"{home}/apply/questions.json")["questions"]
    assert [q["text"] for q in questions.values()] == [text(200)], questions
    sessions = load(f"{home}/apply/sessions.json")["sessions"]
    assert [s["waits"] for s in sessions] == [text(80)], sessions
    logins = {r["id"]: r for r in load(f"{home}/apply/logins.json")["logins"]}
    assert logins["Acme Jobs"]["note"] == text(120), logins
    feedback = [json.loads(x) for x in open(f"{home}/apply/reply-feedback.jsonl", encoding="utf-8") if x.strip()]
    assert [r["not_fit"] for r in feedback] == [text(120)], feedback


def events(home, d):
    """An event over its cap: written, cut at a word's end (never after a figure or in a link), one line with both
    numbers; at the cap: whole; a key's value outside its list left out, named; end's long detail is the note."""
    out, lines, got, pipeline = outputs(home, d)
    assert got["A03"]["status"] == "closed" and got["A03"]["outcome"] == text(120), got["A03"]
    assert got["A02"]["status"] == "skipped" and got["A02"]["reason"] == "other", got["A02"]
    assert cut_ok(got["A02"]["outcome"], 121, 120), got["A02"]["outcome"]
    assert "the note was cut to 120 characters (it had 121)" in lines("note-e") and lines("note-e")[-1] == "exit=0"
    assert cut_ok(got["L1"]["outcome"], 300, 120) and got["L1"]["status"] == "submitted", got["L1"]
    assert got["L1"]["cv_variant"] == "Backend Lead" and got["L1"]["letter"] == "none", got["L1"]
    assert got["L1"]["cv"] == "CVs/Jane-Doe-CV-Backend-Lead.pdf", got["L1"]  # the variant's prepared PDF
    said = lines("sent-e")
    assert "the note was cut to 120 characters (it had 300)" in said and said[-1] == "exit=0", said
    assert any(x.startswith("left out: bogus= is no key of track.py sent (known: cv, letter, ") for x in said), said
    entry = pipeline["A07"]
    assert entry["stage"] == "rejected" and entry["date"] == "2026-12-03" and cut_ok(entry["reason"], 121, 120), entry
    assert entry["history"][-1]["reason"] == text(120) and "offer" not in entry, entry
    said = lines("outcome-e")
    assert "the outcome reason was cut to 120 characters (it had 121)" in said and said[-1] == "exit=0", said
    # outcome refuses a key it does not take, as before 0.68.0: nothing written; its pay figure masked in the line.
    said = lines("outcome-key")
    assert said[-1] == "exit=1" and said[0].startswith("outcome rejected takes reason=, mail= got ") and \
        "[private]" in said[0] and "90,000" not in "".join(said), said
    assert out("outcome-key-sum0") == out("outcome-key-sum1")
    # A value outside its list on an event: left out and named, the record written; on a wish refused (0.67.0).
    said = lines("val-e")
    assert "left out: cv_variant= is not one of Backend, Backend Lead, other" in said, said
    assert "left out: mode_key= is not one of remote, hybrid, on-site, unknown" in said and said[-1] == "exit=0"
    assert got["L2"]["status"] == "submitted" and got["L2"]["cv_variant"] == "Backend Lead", got["L2"]
    assert "mode_key" not in got["L2"], got["L2"]
    said = lines("val-set")
    assert "left out: platform_key= is not one of linkedin, linkedin-easy-apply" in said[0] and said[-1] == "exit=0"
    assert got["A13"]["status"] == "submitted" and got["A13"].get("platform_key") != "Workday", got["A13"]
    said = lines("val-w")
    assert said[-1] == "exit=1" and said[-2].startswith("platform_key must be one of linkedin"), said
    assert out("val-w-sum0") == out("val-w-sum1")
    # end: a detail over 60 characters is the note, the detail empty, the job ended.
    said = lines("detail-e")
    assert said[0] == "the detail is 70 characters, at most 60: taken as the note, the detail left empty", said
    assert said[-1] == "exit=0" and got["A04"]["status"] == "skipped" and got["A04"]["outcome"] == text(70) and \
        "reason_detail" not in got["A04"], got["A04"]
    # The cut never ends in a figure or a link; one word over the cap is cut inside it, and the line says so.
    fig, link, word = got["A10"]["outcome"], got["A09"]["outcome"], got["A11"]["outcome"]
    assert fig.endswith("...") and not fig[-4].isdigit() and " 90" not in fig and len(fig) <= 120, fig
    assert link.endswith(" see...") and "://" not in link, link
    assert word == "x" * 117 + "..." and "the note was cut to 120 characters (it had 130), inside its one word" in \
        lines("word-e"), lines("word-e")
    # A stray word on an event, with a pay figure: left out, masked.
    said = lines("stray-e")
    assert any(x.startswith("left out: [private] is no key of track.py set") for x in said), said
    assert "90,000" not in out("stray-e") and got["A12"]["outcome"] == "declined, said so", (said, got["A12"])


def files(home, d):
    """set --file and end --file: a plan's line over the cap refused alone, an event's line cut and written, and the
    same file again the same as saved: twice writes once."""
    out, lines, got, pipeline = outputs(home, d)
    assert got["L3"]["status"] == "declined" and cut_ok(got["L3"]["outcome"], 125, 120), got["L3"]
    said = lines("file-mix")
    assert "set --file: line 1, P4, not changed: the note is 121 characters, the cap is 120: shorten it" in said, said
    assert "set --file: L3: the note was cut to 120 characters (it had 125)" in said and said[-1] == "exit=0", said
    assert got["P4"]["status"] == "pending", got["P4"]
    said = lines("file-mix2")
    assert "set --file: 1 line(s) equal to the saved status and note, no change: L3" in said, said
    assert not any(" was cut to " in x for x in said) and out("file-mix2-sum0") == out("file-mix2-sum1"), said
    said = lines("file-w")  # its one line refused: nothing written, exit 1
    assert "set --file: line 1, P4, not changed: the note is 121 characters, the cap is 120: shorten it" in said
    assert said[-1] == "exit=1" and out("file-w-sum0") == out("file-w-sum1"), said
    said = lines("end-file")
    assert "end --file: A05: the detail is 70 characters, at most 60: taken as the note, the detail left empty" in \
        said and said[-1] == "exit=0", said
    assert (got["A05"]["status"], got["A05"]["reason"], got["A05"]["outcome"]) == ("skipped", "other", text(70))
    said = lines("end-file2")
    assert "end --file: 1 line(s) equal to the saved status and note, no change: A05" in said, said
    assert out("end-file2-sum0") == out("end-file2-sum1"), said


def keys(home, d):
    """Unknown keys: a wish refuses with the known ones, nothing written; an event leaves the key out and writes."""
    out, lines, got, pipeline = outputs(home, d)
    for name, start in (("key-set", "track.py set takes cv=, letter=, "), ("key-add", "track.py add takes cv=, "),
                        ("key-login", "logins.py set takes name=, kind=, fix=, link=, account=, origin=: got bogus="),
                        ("key-question", "questions.py add takes key=, job=, "),
                        ("key-feedback", "feedback.py add takes not_fit=: got bogus=")):
        said = lines(name)
        assert said[-1] == "exit=1" and said[-2].startswith(start), (name, said)
        assert out(f"{name}-sum0") == out(f"{name}-sum1"), name
    assert got["A12"]["outcome"] == "declined, said so" and "bogus" not in got["A12"], got["A12"]
    assert any(x.startswith("left out: bogus= is no key of track.py set") for x in lines("key-event")), \
        lines("key-event")
    assert "N9" not in got
    # The keys set took before 0.68.0 and a script reads: login= still writes the site of a wait.
    assert lines("key-login-set")[-1] == "exit=0" and got["P5"]["waits_on"]["login"] == "Workday - Acme", got["P5"]
    assert got["P5"]["other_urls"] == ["https://example.com/a", "https://example.com/b"], got["P5"]


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    main(*sys.argv[1:])
PYEOF
f68() { "$PY" -I "$T/f68.py" "$@"; }
# run68 <name> <command ...>: its output and exit code in e68-<name>.out
run68() { n=$1; shift; { "$@"; echo "exit=$?"; } >"$T/e68-$n.out" 2>&1; }
# sum68 <name>: the record files of the current home, hashed into e68-<name>.out
sum68() { f68 sha "$H/apply/targets.json" "$H/apply/pipeline.json" "$H/apply/logins.json" "$H/apply/questions.json" \
    "$H/apply/sessions.json" "$H/apply/reply-feedback.jsonl" >"$T/e68-$1.out"; }
logins68() { "$PY" -I "$S/logins.py" "$@" --env "$ENVF"; }
sessions68() { "$PY" -I "$S/sessions.py" "$@" --env "$ENVF"; }
feedback68() { "$PY" -I "$S/feedback.py" "$@" --env "$ENVF"; }
records68() { "$PY" -I "$S/records.py" "$@" --env "$ENVF"; }
# wish68 <name> <command ...>: the records' sum before and after, the output and exit code
wish68() { n68=$1; shift; sum68 "$n68-sum0"; run68 "$n68" "$@"; sum68 "$n68-sum1"; }
check "0.68.0 shorten: whole words; never a digit or a piece of a link before the dots; one long word at the cap" \
    f68 shorten

# queue --plan: the batch's pending jobs become to-apply; every reader prints the same as before but that status.
use "$T/h68"
f68 fixture "$H"
cp -R "$T/h68" "$T/h68b"
track queue >"$T/e68-queue-before.out" 2>&1
use "$T/h68b"
track queue --plan >"$T/e68-plan.out" 2>&1
check "0.68.0 queue --plan: the batch's two pending jobs become to-apply (note kept, a planned history row); nothing else" \
    f68 planned "$T/h68/apply/targets.json" "$T/h68b/apply/targets.json" "$T/e68-plan.out" "$T/e68-queue-before.out"
sum68 plan-sum0
track queue --plan >"$T/e68-plan2.out" 2>&1
sum68 plan-sum1
check "0.68.0 queue --plan: a second call sets nothing, every record byte for byte as it was" sh -c '
    cmp -s "$1" "$2" && grep -q "^queue --plan: 0 set to-apply; the batch: 7$" "$3"' \
    _ "$T/e68-plan-sum0.out" "$T/e68-plan-sum1.out" "$T/e68-plan2.out"
for h68 in h68 h68b; do
    use "$T/$h68"
    mkdir -p "$T/s68-$h68"
    track list >"$T/s68-$h68/list.out" 2>&1
    track list --open >"$T/s68-$h68/open.out" 2>&1
    track list --count >"$T/s68-$h68/count.out" 2>&1
    track summary >"$T/s68-$h68/summary.out" 2>&1
    track queue >"$T/s68-$h68/queue.out" 2>&1
    track regrade >"$T/s68-$h68/regrade.out" 2>&1
    track reopen >"$T/s68-$h68/reopen.out" 2>&1
    for q68 in waiting stale logins; do records68 q "$q68" >"$T/s68-$h68/q-$q68.out" 2>&1; done
    records68 check >"$T/s68-$h68/check.out" 2>&1
    "$PY" -I "$S/check_setup.py" --needs --env "$ENVF" >"$T/s68-$h68/needs.out" 2>&1
    "$PY" -I "$S/export_dashboard.py" --check --env "$ENVF" >"$T/s68-$h68/export.out" 2>&1
    logins68 sync >/dev/null 2>&1
    cp "$H/apply/logins.json" "$T/s68-$h68/logins.out"
    # The sync's queue lines (an empty journal, --all: every pending or planned job's line); sync writes, so last.
    track sync "$H/apply/empty.jsonl" --all >"$T/s68-$h68/sync.out" 2>&1
done
check "0.68.0 queue --plan safety: list, --open, --count, summary, queue, regrade, reopen, q, check, sync, check_setup --needs and logins.py sync the same but the status" \
    f68 same "$T/s68-h68" "$T/s68-h68b" \
    "list.out,open.out,count.out,summary.out,queue.out,regrade.out,reopen.out,q-waiting.out,q-stale.out,q-logins.out,check.out,sync.out,needs.out,logins.out" \
    A02,A15
check "0.68.0 queue --plan safety: export_dashboard.py --check prints the same but the planned jobs' owner" \
    f68 export "$T/s68-h68/export.out" "$T/s68-h68b/export.out" A02,A15
check "0.68.0 check_setup --needs: a planned job on a site with no login row asks for no sign-in" sh -c '
    grep -q "^A02.to-apply" "$2" && ! grep -q "sign in to Greenhouse" "$1"' _ "$T/s68-h68b/needs.out" "$T/s68-h68b/open.out"
check "0.68.0 queue --plan safety: a planned job stays in the sync's queue lines and in list --open" sh -c '
    grep -q "^A02 | Acme Corp |" "$1" && grep -q "^A15 | Acme Corp |" "$1" && grep -q "^A02.to-apply.high.Acme" "$2"' \
    _ "$T/s68-h68b/sync.out" "$T/s68-h68b/open.out"
check "0.68.0 queue --plan safety: variants.py counts the same good-fit jobs (the planned row is no fit verdict)" \
    f68 goodfit "$T/h68/apply/targets.json" "$T/h68b/apply/targets.json"
# A planned job is sent as a pending one is: the same row, the planned history row apart.
for h68 in h68 h68b; do use "$T/$h68"; track sent A02 cv=Backend letter=none "sent on Greenhouse" >/dev/null 2>&1; done
check "0.68.0 sent: a to-apply job is sent as a pending one (the same row, but the plan's history row)" \
    f68 sentlike "$T/h68/apply/targets.json" "$T/h68b/apply/targets.json" A02
# A planned job whose fit is a skip now leaves the batch: pending again, out of the queue.
use "$T/h68k"
f68 fixture "$H"
track queue --plan >/dev/null 2>&1
f68 undojournal "$H"
track sync "$H/apply/j68u.jsonl" >"$T/e68-undone-sync.out" 2>&1
track queue >"$T/e68-undone-queue.out" 2>&1
check "0.68.0 queue --plan: a planned job whose fit becomes a skip goes back to pending and out of the queue" \
    f68 undone "$H" "$T"
# Set to-apply by hand against a fit that says skip: a held line, never a line of the batch; a sync leaves it so.
track set A02 to-apply "the person wants it" >/dev/null 2>&1
track sync "$H/apply/j68u.jsonl" >/dev/null 2>&1
track queue >"$T/e68-undone-hand.out" 2>&1
check "0.68.0 queue: a to-apply job whose fit says no apply is a held line, never in the batch" sh -c '
    grep -q "^held: A02 | Acme Corp | to-apply, its fit is no apply$" "$1" && ! grep -q "^[0-9]* | A02 |" "$1" &&
    grep -q "^1 | A15 |" "$1"' _ "$T/e68-undone-hand.out"
use "$T/h68m"
f68 many "$H"
track queue --plan >"$T/e68-many.out" 2>&1
check "0.68.0 queue --plan: the count line names ten ids, then how many more" grep -q \
    "^queue --plan: 12 set to-apply (M01, M02, M03, M04, M05, M06, M07, M08, M09, M10 and 2 more); the batch: 12$" \
    "$T/e68-many.out"

# sent equals set submitted on the same input: the trackers byte for byte; a 300-character text and an unknown key
# are recorded; a note holding "=" and a space is the note.
LONG68=$(f68 text 300)
for h68 in h68s h68t; do use "$T/$h68"; f68 fixture "$H"; done
use "$T/h68s"
run68 sent-s track sent A15 cv="Backend Lead" letter=none "$LONG68" bogus=1
track sent A02 cv=Backend "ref=AB12 confirmed" >/dev/null 2>&1
use "$T/h68t"
run68 set-t track set A15 submitted "$LONG68" cv="Backend Lead" letter=none bogus=1
track set A02 submitted "ref=AB12 confirmed" cv=Backend >/dev/null 2>&1
check "0.68.0 sent: the row set <id> submitted writes, byte for byte; the text cut and the unknown key left out" sh -c '
    cmp -s "$1/h68s/apply/targets.json" "$1/h68t/apply/targets.json" &&
    grep -q "^the note was cut to 120 characters (it had 300)$" "$2" && grep -q "^left out: bogus= is no key of track.py sent" "$2" &&
    grep -q "^exit=0$" "$2" && grep -q "^exit=0$" "$3" &&
    "$4" -I "$1/q.py" "$1/h68s/apply/targets.json" companies.0.jobs.id=A15.status eq submitted &&
    "$4" -I "$1/q.py" "$1/h68s/apply/targets.json" companies.0.jobs.id=A02.outcome eq "ref=AB12 confirmed" &&
    "$4" -I "$1/q.py" "$1/h68s/apply/targets.json" companies.0.jobs.id=A15.cv_variant eq "Backend Lead"' \
    _ "$T" "$T/e68-sent-s.out" "$T/e68-set-t.out" "$PY"
check "0.68.0 sent: track.py --help sent prints its usage" sh -c '
    "$1" -I "$2/track.py" --help sent | grep -q "track.py sent <id> cv=<variant> letter=<path|none>"' _ "$PY" "$S"

# signed-in: jobs wait on Acme Careers (one twice, one with no open status before, one naming no site), on Beta
# Careers, on LinkedIn Easy Apply (the row LinkedIn), on a Workday host, and on the person.
use "$T/h68w"
f68 fixture "$H"
f68 waits "$H"
{
    track wait W1 account-needed "sign in to Acme Careers" login="Acme Careers"
    track todo W1 add click "sign in at the portal"
    track wait W2 account-needed "sign in to Acme Careers" login="Acme Careers"
    track wait W3 account-needed "sign in to Beta Careers" login="Beta Careers"
    track wait W4 needs-person "asks a reference"
    track wait W5 needs-person "asks a code"
    track wait W5 account-needed "sign in to Acme Careers" login="Acme Careers"
} >/dev/null 2>&1
f68 rows "$H"
sum68 si-sum0
run68 si-none track signed-in "Nope Site"
run68 si-gmail track signed-in "Gmail"
sum68 si-sum1
check "0.68.0 signed-in: a site no row names, or a connector's row: one line, exit 1, nothing written" sh -c '
    [ "$(wc -l <"$1")" -eq 2 ] && grep -q "^signed-in: no login row names .Nope Site." "$1" && grep -q "^exit=1$" "$1" &&
    cmp -s "$2" "$3"' _ "$T/e68-si-none.out" "$T/e68-si-sum0.out" "$T/e68-si-sum1.out"
run68 si track signed-in "Acme Careers"
run68 si-key track signed-in "LinkedIn"
run68 si-host track signed-in "Acme Workday"
check "0.68.0 signed-in: each waiting job back to the status it waited from, named; only to-dos naming the site go; others stay" \
    f68 signed "$H" "$T"
sum68 si-sum2
run68 si-again track signed-in "Acme Careers"
sum68 si-sum3
check "0.68.0 signed-in: the second time unchanged, nothing written" sh -c '
    grep -q "^signed-in Acme Careers: unchanged$" "$1" && grep -q "^exit=0$" "$1" && cmp -s "$2" "$3"' \
    _ "$T/e68-si-again.out" "$T/e68-si-sum2.out" "$T/e68-si-sum3.out"
track queue >"$T/e68-si-queue.out" 2>&1
records68 check >"$T/e68-si-check.out" 2>&1
check "0.68.0 signed-in: the freed jobs are in the queue again; records.py check names none of them" sh -c '
    grep -q "^1 | W1 | high |" "$1" && grep -q "^1 | W2 | high |" "$1" && grep -q "^2 | W3 | high |" "$1" &&
    ! grep -qE "W1|W2|W6|W7|W8" "$2"' _ "$T/e68-si-queue.out" "$T/e68-si-check.out"

# The caps and the keys, each at its number and one over, on a wish (refused) and on an event (cut, written).
use "$T/h68c"
f68 fixture "$H"
sessions68 add local_c68 name=apply-acme >/dev/null 2>&1
wish68 note-w track set A01 found "$(f68 text 121)"
track set A01 found "$(f68 text 120)" >/dev/null 2>&1
wish68 todo-w track todo A01 add todo "$(f68 text 121)"
track todo A01 add todo "$(f68 text 120)" >/dev/null 2>&1
wish68 wait-w track wait A15 needs-person "$(f68 text 81)"
track wait A15 needs-person "$(f68 text 80)" >/dev/null 2>&1
wish68 step-w track step A07 add name="$(f68 text 61)" date=2026-12-01
track step A07 add name="$(f68 text 60)" date=2026-12-01 >/dev/null 2>&1
track step A07 done 1 2026-12-01 >/dev/null 2>&1
wish68 question-w questions add general "$(f68 text 201)"
questions add general "$(f68 text 200)" >/dev/null 2>&1
wish68 waits-w sessions68 set apply-acme waits="$(f68 text 81)"
sessions68 set apply-acme waits="$(f68 text 80)" >/dev/null 2>&1
wish68 login-w logins68 set "Acme Jobs" needs-sign-in "$(f68 text 121)"
logins68 set "Acme Jobs" needs-sign-in "$(f68 text 120)" >/dev/null 2>&1
wish68 notfit-w feedback68 add A07 rejection not_fit="$(f68 text 121)"
feedback68 add A07 rejection not_fit="$(f68 text 120)" >/dev/null 2>&1
check "0.68.0 caps, wishes: each over its cap refused with both numbers, nothing written; at the cap written whole" \
    f68 wishes "$H" "$T"
track set A03 closed "$(f68 text 120)" >/dev/null 2>&1
run68 note-e track end A02 other "" "$(f68 text 121)"
run68 sent-e track sent L1 cv="Backend Lead" letter=none "$(f68 text 300)" bogus=1
track outcome A07 rejected 2026-12-02 reason="$(f68 text 120)" >/dev/null 2>&1
run68 outcome-e track outcome A07 rejected 2026-12-03 reason="$(f68 text 121)"
wish68 outcome-key track outcome A07 rejected 2026-12-04 reason="x" offer="EUR 90,000"
run68 val-e track sent L2 cv="Backend Lead" cv_variant=Backend-Led mode_key=sometimes "sent"
run68 val-set track set A13 submitted "sent" platform_key=Workday
wish68 val-w track set A01 found "x" platform_key=Workday
run68 detail-e track end A04 other "$(f68 text 70)"
run68 fig-e track set A10 failed "$(f68 figure)"
run68 link-e track set A09 excluded "$(f68 link)"
run68 word-e track set A11 closed "$("$PY" -I -c 'print("x" * 130)')"
run68 stray-e track set A12 declined "declined, said so" "EUR 90,000"
check "0.68.0 caps, events: cut at a word's end (no figure or link before the dots), written; a bad value left out; a long detail the note" \
    f68 events "$H" "$T"
printf 'P4\tfound\t%s\nL3\tdeclined\t%s\n' "$(f68 text 121)" "$(f68 text 125)" >"$T/e68-mix.tsv"
run68 file-mix track set --file "$T/e68-mix.tsv"
wish68 file-mix2 track set --file "$T/e68-mix.tsv"
printf 'P4\tfound\t%s\n' "$(f68 text 121)" >"$T/e68-wish.tsv"
wish68 file-w track set --file "$T/e68-wish.tsv"
printf 'A05\tother\t%s\t\n' "$(f68 text 70)" >"$T/e68-end.tsv"
run68 end-file track end --file "$T/e68-end.tsv"
wish68 end-file2 track end --file "$T/e68-end.tsv"
check "0.68.0 caps, --file lines: a plan's line refused alone, an event's cut and written; the same file again writes nothing" \
    f68 files "$H" "$T"
wish68 key-set track set A01 found "x" bogus=1
wish68 key-add track add N9 "Acme Corp" "Engineer" "https://example.com/n9" bogus=1
wish68 key-login logins68 set "Acme Jobs" signed-in "x" bogus=1
wish68 key-question questions add general "Which monitor?" bogus=1
wish68 key-feedback feedback68 add A07 rejection bogus=1
run68 key-event track set A12 declined "declined, said so" bogus=1
run68 key-login-set track set P5 account-needed "sign in" login="Workday - Acme" \
    other_urls="https://example.com/a,https://example.com/b"
check "0.68.0 caps, keys: a wish refuses an unknown key with the known ones; an event leaves it out; older keys kept" \
    f68 keys "$H" "$T"

# A hand-off file with an over-long line: that line refused alone, the others applied (an event's text cut).
use "$T/h68r"
f68 fixture "$H"
{
    printf 'todo A01 add todo "%s"\n' "$(f68 text 121)"
    printf 'set A02 skipped "%s"\n' "$(f68 text 130)"
    printf 'sent A15 cv=Backend letter=none "%s" bogus=1\n' "$(f68 text 300)"
    printf 'set A01 pending "%s"\n' "$(f68 text 121)"
    printf 'sent L1 "sent on Greenhouse"\n'
    printf 'set A03 closed "closed, said so" "EUR 90,000"\n'
} >"$T/e68-handoff.txt"
records68 apply "$T/e68-handoff.txt" >"$T/e68-handoff.out" 2>&1
check "0.68.0 records.py apply: an over-long plan line refused alone; event lines applied, cut, a stray word left out" \
    f68 handoff "$H" "$T/e68-handoff.out"

# A sentence the sync writes itself is shortened to the cap, never refused.
use "$T/h68y"
f68 fixture "$H"
f68 journal "$H"
track sync "$H/apply/j68.jsonl" >"$T/e68-sync.out" 2>&1
check "0.68.0 sync: its skip sentence over the cap is shortened at a word's end; the prep keeps the whole reason" \
    f68 synced "$H/apply/targets.json" "$T/e68-sync.out"

# --- 0.69.0 (the plan's commit 14, part three): the folders are a view; the pages read the records ---
# h69: a made-up search (A1 moves forward, A2 shares its process, B1 rejected, C1 declined, P1 sent at plain pending,
# L1 closed, M1 with due, cancelled and proposed steps, D1 waits on the person, E1 on a site, F1 found, Q1 at an
# employer the person decides on, X1 excluded: no folder; a REDACT_FILE rule and a cv_names phrase), built again
# and again; h69e: its first build, for the equality of the export's three roads; h69o: the older tracker shape,
# split, the same; h69r: the readers, a job added after the build, a broken index; h69l: folders that lag the
# records; h69v, h69w: a records' view that fails; h69c: the code's fingerprint; h69s: a sent job's moved files, a
# stale folder's prep.md, an index that cannot be written; h69d: one id on two rows.
cat >"$T/f69.py" <<'PYEOF'
import datetime
import hashlib
import json
import os
import re
import sys

mode, more = sys.argv[1], sys.argv[2:]
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
FILES = ("index.json", "applications.json", "steps.json", "actions.json", "logins.json", "excluded.json",
         "sessions.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=False, indent=2)


def job(i, company, title, status, **more):
    return dict({"id": i, "company": company, "title": title, "url": f"https://example.com/{i.lower()}",
                 "status": status, "note": f"made up {i}"}, **more)


def snap(folder):
    out = {}
    for root, _, names in os.walk(folder):
        for n in names:
            p = os.path.join(root, n)
            with open(p, "rb") as f:
                out[os.path.relpath(p, folder).replace(os.sep, "/")] = [hashlib.sha256(f.read()).hexdigest(),
                                                                         os.stat(p).st_mtime_ns]
    return out


# The export time, the one row that differs between two exports of the same records.
GENERATED = re.compile(rb'("key": "meta:generated",\s*"group": "meta",\s*"label": ")[^"]*"')

if mode == "home":  # f69.py home <home>: the made-up search, its CV, letter, redaction rules and settings
    home = more[0]
    write(f"{home}/CVs/Jane-Doe-CV-Backend.pdf", "made-up CV")
    write(f"{home}/apply/letters/Jane-Doe-Cover-Letter-Acme.pdf", "made-up letter")
    write(f"{home}/apply/redact.txt", "# made up\nExample Street => [address]\n")
    write(f"{home}/apply/settings.json", {"cv_names": [["the backend CV", "Jane-Doe-CV-Backend.pdf"]]})
    with open(f"{home}/job-search.env", "a", encoding="utf-8") as f:
        f.write("REDACT_FILE=apply/redact.txt\nTRACKER_SETTINGS=apply/settings.json\n")
    reason = "fits: Java and Kafka; the posting pays EUR 80,000 a year\n\nSecond paragraph.\n\nThird paragraph."
    jobs = [job("A1", "Acme Corp", "Engineer", "submitted", applied=day(-5), location="Rome", mode="hybrid",
                cv="CVs/Jane-Doe-CV-Backend.pdf", letter="apply/letters/Jane-Doe-Cover-Letter-Acme.pdf",
                platform="Greenhouse", apply_url="https://example.com/apply/a1", fit="strong", reason=reason),
            job("A2", "Acme Corp", "Staff Engineer", "submitted", applied=day(-5)),
            job("B1", "Beta Ltd", "Analyst", "submitted", applied=day(-9), setup="Milan; on-site ~ EUR 70k"),
            job("C1", "Gamma Inc", "Designer", "submitted", applied=day(-9)),
            job("P1", "Iota Srl", "Developer", "submitted", applied=day(-4), note="sent with the backend CV"),
            job("L1", "Lambda Co", "Engineer - EUR 500 a day", "submitted", applied=day(-12)),
            job("M1", "Mu GmbH", "Platform Engineer", "submitted", applied=day(-6)),
            job("D1", "Delta GmbH", "Tester", "needs-person", setup="Rome; hybrid (two days)",
                todo=[{"kind": "todo", "text": "a phone number", "since": day(-1)}]),
            job("E1", "Epsilon Co", "Developer", "account-needed", platform="Workday",
                location="1 Example Street, Rome"),
            job("F1", "Zeta Works", "Architect", "found"),
            job("Q1", "Omicron Ltd", "Engineer", "found", verdict="discuss"),
            job("X1", "Eta Labs", "Lead", "excluded")]
    pipeline = {"A1": {"stage": "approved", "reminder": day(3), "steps": [
                    {"date": day(-3), "name": "Take-home task", "with": "the team", "done": day(-2)},
                    {"date": day(5), "time": "10:00", "name": "Online test", "with": "the recruiter",
                     "link": "https://example.com/test", "mail": "https://mail.example.com/1"}]},
                "A2": {"same_as": "A1"},
                "B1": {"stage": "rejected", "date": day(-2), "reason": "made up"},
                "C1": {"stage": "declined", "date": day(-1), "why": "pay", "reason": "made up"},
                "P1": {"stage": "pending"},
                "L1": {"stage": "closed", "date": day(-3), "reason": "the role was put on hold"},
                "M1": {"stage": "approved", "steps": [
                    {"date": day(2), "due": day(4), "name": "Coding test", "with": "the recruiter"},
                    {"date": day(3), "name": "Team call", "with": "the team", "cancelled": True},
                    {"date": day(8), "name": "Final talk", "with": "the CTO", "proposed": True}]}}
    write(f"{home}/apply/targets.json", {"jobs": jobs})
    write(f"{home}/apply/pipeline.json", pipeline)
elif mode == "oldpipe":  # f69.py oldpipe <home>: the older shape's J1 moves forward, with one step
    write(f"{more[0]}/apply/pipeline.json", {"J1": {"stage": "approved", "steps": [
        {"date": day(4), "name": "Interview", "with": "the team"}]}})
elif mode == "note":  # f69.py note <home> <id> <text>: one row's note changes, nothing else
    t = load(f"{more[0]}/apply/targets.json")
    next(j for j in t["jobs"] if j["id"] == more[1])["note"] = more[2]
    write(f"{more[0]}/apply/targets.json", t)
elif mode == "send":  # f69.py send <home> <id>: an open job is sent today
    t = load(f"{more[0]}/apply/targets.json")
    next(j for j in t["jobs"] if j["id"] == more[1]).update(status="submitted", applied=day(0))
    write(f"{more[0]}/apply/targets.json", t)
elif mode == "add":  # f69.py add <home>: a job found after the build
    t = load(f"{more[0]}/apply/targets.json")
    t["jobs"].append(job("G1", "Kappa Ltd", "Engineer", "found"))
    write(f"{more[0]}/apply/targets.json", t)
elif mode == "dup":  # f69.py dup <home>: one id on two rows, both sent, with other titles
    write(f"{more[0]}/apply/targets.json", {"jobs": [
        job("J1", "Acme Corp", "Engineer", "submitted", applied=day(-3)),
        job("J1", "Acme Corp", "Other Engineer", "submitted", applied=day(-2), note="the second row"),
        job("J2", "Beta Ltd", "Analyst", "found")]})
    write(f"{more[0]}/apply/pipeline.json", {"J1": {"stage": "approved", "steps": [
        {"date": day(4), "name": "Interview", "with": "the team"}]}})
elif mode == "noname":  # f69.py noname <home>: the older tracker's first company row loses its name
    t = load(f"{more[0]}/apply/targets.json")
    del t["companies"][0]["name"]
    write(f"{more[0]}/apply/targets.json", t)
elif mode == "lag":  # f69.py lag <home>: PIPELINE gets a step no folder lists; an ended job's not-applied folder
    p = load(f"{more[0]}/apply/pipeline.json")
    p["A1"]["steps"].append({"date": day(9), "name": "Final talk", "with": "the team"})
    write(f"{more[0]}/apply/pipeline.json", p)
    write(f"{more[0]}/job-applications/not-applied/Eta Labs - Lead/overview.md",
          "# Eta Labs - Lead\n\n- **Job id:** X1\n")
elif mode == "stale":  # f69.py stale <apps dir>: two stale not-applied folders, the old build's files and a session's
    base = f"{more[0]}/not-applied"
    for name, files in (("Gone One - Engineer", {"role.md": "# Role: Engineer\n", "prep.md": "# Prep: Gone One\n"}),
                        ("Gone Two - Engineer", {"prep.md": "# Notes for the call\n"})):
        write(f"{base}/{name}/overview.md", f"# {name}\n\n- **Job id:** GONE{len(files)}\n")
        write(f"{base}/{name}/company.md", "# Company: Gone\n")
        for n, text in files.items():
            write(f"{base}/{name}/{n}", text)
elif mode == "folder":  # f69.py folder <apps dir> <id>: the job's folder by the index
    print(os.path.join(more[0], load(f"{more[0]}/index.json")["jobs"][more[1]]["folder"]))
elif mode == "index":  # f69.py index <apps dir> <ids>: every job named, its folder there, a fingerprint
    idx = load(f"{more[0]}/index.json")
    jobs = idx["jobs"]
    assert idx["version"] == 1 and idx["built"][:10] == day(0), idx
    assert sorted(jobs) == sorted(more[1].split(",")), sorted(jobs)
    for jid, v in jobs.items():
        assert v["folder"].split("/")[0] in ("pending", "approved", "rejected", "closed", "declined",
                                             "not-applied"), v
        assert os.path.isfile(os.path.join(more[0], v["folder"], "overview.md")), v
        assert len(v["fingerprint"]) == 64 and int(v["fingerprint"], 16) >= 0, v
    assert jobs["A1"]["folder"].startswith("approved/") and jobs["A2"]["folder"].startswith("approved/")
    assert jobs["B1"]["folder"].startswith("rejected/") and jobs["D1"]["folder"].startswith("not-applied/")
    assert jobs["P1"]["folder"].startswith("pending/") and jobs["L1"]["folder"].startswith("closed/")
elif mode == "snap":  # f69.py snap <dir> <out>: every file's sha256 and time
    write(more[1], snap(more[0]))
elif mode == "same":  # f69.py same <a> <b> [<part> ...]: the same files, bytes and times, but paths with a part
    drop = lambda s: {k: v for k, v in s.items() if not any(p in k for p in more[2:])}  # noqa: E731
    a, b = drop(load(more[0])), drop(load(more[1]))
    assert len(a) > 10 and a == b, (sorted(set(a) ^ set(b)), [k for k in a if a[k] != b.get(k)])
elif mode == "equal":  # f69.py equal <dir> ...: the export's seven files, byte for byte, the export time apart
    def raw(d, name):
        with open(os.path.join(d, name), "rb") as f:
            data = f.read()
        return GENERATED.sub(rb'\1<time>"', data) if name == "index.json" else data
    assert GENERATED.search(raw(more[0], "index.json")) and b"<time>" in raw(more[0], "index.json")
    for name in FILES:
        first = raw(more[0], name)
        for d in more[1:]:
            assert raw(d, name) == first, (name, d)
    apps = load(os.path.join(more[0], "applications.json"))
    assert len(apps) >= 3 and load(os.path.join(more[0], "steps.json")), apps
elif mode == "rich":  # f69.py rich <export dir>: the fixture's cases are on the page
    apps = {a["id"]: a for a in load(f"{more[0]}/applications.json")}
    steps = {s["key"]: s for s in load(f"{more[0]}/steps.json")}
    assert apps["P1"]["stage"] == "Waiting for reply" and apps["P1"]["cv"] == "Backend", apps["P1"]
    assert apps["L1"]["stage"] == "Closed" and "[private]" in apps["L1"]["role"], apps["L1"]
    assert apps["E1"]["where"] == "1 [address], Rome" and "Q1" in apps, apps["E1"]
    assert steps["M1#1"]["due"] == day(4) and steps["M1#2"]["state"] == "cancelled", steps
    assert steps["M1#3"]["state"] == "proposed", steps["M1#3"]
    assert not any("Example Street" in json.dumps(load(f"{more[0]}/{n}")) for n in FILES)
elif mode == "lines":  # f69.py lines <with index> <without>: each road's own lines about the folders
    lagging = ("check: duplicate folders: ", "check: stale folders: ", "check: folder stage: ")
    lag = lambda x: x.startswith(lagging) or " in its folder -> build_app_folders.py" in x  # noqa: E731
    own = lambda x: x.startswith("check: folders not in the index: ") or " jobs changed since " in x  # noqa: E731
    read = lambda p: [x for x in open(p, encoding="utf-8").read().splitlines()  # noqa: E731
                      if x.startswith("check: ") and not x.endswith(" mismatches")]
    with_index, without = read(more[0]), read(more[1])
    assert not any(lag(x) for x in with_index), with_index
    want = {"check: duplicate folders: 1 (the second is not counted): B1 in rejected and pending",
            "check: stale folders: 1 (not counted; the job is sent or ended): X1 in not-applied (excluded)",
            "check: folder stage: C1 is in pending/, the records say declined -> build_app_folders.py",
            "check: A1: 3 steps in PIPELINE, 2 in its folder -> build_app_folders.py"}
    assert want <= set(without), sorted(set(without) - set(with_index))
    mine = [x for x in with_index if own(x)]
    assert mine[0] == "check: 1 jobs changed since the last build of the folders -> build_app_folders.py", mine
    assert len(mine) == 2 and mine[1].startswith("check: folders not in the index: 3 (not on the page): pending/") \
        and mine[1].endswith(", not-applied/Eta Labs - Lead -> build_app_folders.py, or move them"), mine
    assert not any(own(x) for x in without), without
    assert [x for x in without if not lag(x)] == [x for x in with_index if not own(x)], (with_index, without)
else:
    sys.exit(f"f69.py: unknown mode {mode}")
PYEOF
f69() { "$PY" -I "$T/f69.py" "$@"; }
b69() { "$PY" -I "$S/build_app_folders.py" --env "$ENVF"; }
x69() { "$PY" -I "$S/export_dashboard.py" "$@" --env "$ENVF"; }
cs69() { "$PY" -I "$S/cheat_sheet.py" "$@" --env "$ENVF"; }
jd69() { "$PY" -I "$S/fetch_jd.py" "$@" --env "$ENVF"; }
STAGES69="pending approved rejected closed declined not-applied"
IDS69=A1,A2,B1,C1,P1,L1,M1,D1,E1,F1,Q1
mkdir -p "$T/r69"
echo "The posting's text as read in the browser: $PAD" >"$T/r69/posting.txt"
mkhome "$T/h69" flat
use "$T/h69"
f69 home "$H"
APPS="$H/job-applications"
b69 >"$T/r69/b1.out" 2>&1
check "0.69.0 index: every job with a folder, its folder (overview there) and a fingerprint; an excluded one none" \
    f69 index "$APPS" "$IDS69"
check "0.69.0 build: today's line, then the count of what it wrote and left alone" sh -c '
    grep -q "^7 applications: {" "$1" && grep -q "^11 applications: 11 written, 0 unchanged$" "$1"' _ "$T/r69/b1.out"
check "0.69.0 build: role.md and the application-level prep.md are no longer written" sh -c '
    [ -z "$(find "$1" -name role.md -o -name prep.md)" ] && ! grep -rq "\[role\]\|\[prep\](<prep.md>)" "$1"' _ "$APPS"
A1DIR=$(f69 folder "$APPS" A1)
check "0.69.0 overview: the fit check (role.md showed it), each line pay-masked, its paragraphs kept; no file holds the figure" sh -c '
    grep -q "^## Fit check$" "$1/overview.md" && grep -q "^- \*\*Fit:\*\* strong$" "$1/overview.md" &&
    grep -q "^fits: Java and Kafka; the posting pays \[private\]$" "$1/overview.md" &&
    grep -A4 "^fits: Java" "$1/overview.md" | tr "\n" "|" | grep -q "^fits: [^|]*||Second paragraph.||Third paragraph.|" &&
    ! grep -rq "80,000\|70k\|Example Street" "$2"' _ "$A1DIR" "$APPS"
cp -R "$H" "$T/h69e"
cp -R "$H" "$T/h69l"
cp -R "$H" "$T/h69r"
cp -R "$H" "$T/h69v"
# -p: the copies keep the files' times, which the fingerprint holds for the CV and letter a folder copies.
cp -Rp "$H" "$T/h69c"
cp -Rp "$H" "$T/h69s"
# Files the person and a session wrote, and the two 0.67.0 wrote: every build leaves them as they are.
STEP69=$(ls -d "$A1DIR"/01\ * | head -n 1)
echo "my own notes" >"$A1DIR/notes.md"
echo "a session's notes for the step" >"$STEP69/prep.md"
echo "# Role: as 0.67.0 wrote it" >"$A1DIR/role.md"
echo "# Prep: as 0.67.0 wrote it" >"$A1DIR/prep.md"
mkdir -p "$T/r69/kept"
cp "$A1DIR/notes.md" "$A1DIR/role.md" "$A1DIR/prep.md" "$T/r69/kept/"
cp "$STEP69/prep.md" "$T/r69/kept/step-prep.md"
kept69() {
    cmp -s "$1/notes.md" "$2/notes.md" && cmp -s "$1/role.md" "$2/role.md" && cmp -s "$1/prep.md" "$2/prep.md" &&
        cmp -s "$3/prep.md" "$2/step-prep.md"
}
b69 >"$T/r69/b2.out" 2>&1
check "0.69.0 build: a folder with a new file in it is built again, alone; the person's files stay" sh -c '
    grep -q "^11 applications: 1 written, 10 unchanged$" "$1"' _ "$T/r69/b2.out"
check "0.69.0 build: the person's notes, a step folder's prep.md and the old role.md and prep.md are kept" \
    kept69 "$A1DIR" "$T/r69/kept" "$STEP69"
f69 snap "$APPS" "$T/r69/snap2.json"
b69 >"$T/r69/b3.out" 2>&1
f69 snap "$APPS" "$T/r69/snap3.json"
check "0.69.0 build: a second build writes no file, the index too (bytes and times), and says so" sh -c '
    grep -q "^11 applications: 0 written, 11 unchanged$" "$1" &&
    "$2" -I "$3/f69.py" same "$3/r69/snap2.json" "$3/r69/snap3.json"' _ "$T/r69/b3.out" "$PY" "$T"
# An unchanged job's files are not opened: a line added to its overview by hand stays until its records change.
B1DIR=$(f69 folder "$APPS" B1)
C1DIR=$(f69 folder "$APPS" C1)
echo "a line added by hand" >>"$B1DIR/overview.md"
b69 >/dev/null 2>&1
check "0.69.0 build: an unchanged job's generated file is neither read nor written" \
    grep -q "^a line added by hand$" "$B1DIR/overview.md"
f69 snap "$APPS" "$T/r69/snap4.json"
f69 note "$H" D1 "the phone number is still missing"
b69 >"$T/r69/b5.out" 2>&1
f69 snap "$APPS" "$T/r69/snap5.json"
D1NAME=$(basename "$(f69 folder "$APPS" D1)")
check "0.69.0 build: one changed row builds that job alone; every other job's files keep their bytes and times" sh -c '
    grep -q "^11 applications: 1 written, 10 unchanged$" "$1" &&
    grep -q "^the phone number is still missing$" "$2/not-applied/$4/overview.md" &&
    "$3" -I "$5/f69.py" same "$5/r69/snap4.json" "$5/r69/snap5.json" "$4/" README.md index.json' \
    _ "$T/r69/b5.out" "$APPS" "$PY" "$D1NAME" "$T"
rm -rf "$B1DIR"
mv "$C1DIR" "$APPS/pending/"
b69 >"$T/r69/b6.out" 2>&1
check "0.69.0 build: a folder deleted by hand, and one moved by hand, are built again" sh -c '
    grep -q "^11 applications: 2 written, 9 unchanged$" "$1" && [ -f "$2/overview.md" ] &&
    ! grep -q "a line added by hand" "$2/overview.md" && [ -f "$3/overview.md" ] &&
    [ ! -d "$4/pending/$(basename "$3")" ]' _ "$T/r69/b6.out" "$B1DIR" "$C1DIR" "$APPS"
check "0.69.0 build: after every build the person's files are as they were" kept69 "$A1DIR" "$T/r69/kept" "$STEP69"
# The code that writes the text is in the fingerprint: a changed byte in one of the three files builds every job.
cp -R "$S/.." "$T/p69c"
use "$T/h69c"
"$PY" -I "$T/p69c/scripts/build_app_folders.py" --env "$ENVF" >"$T/r69/c1.out" 2>&1
echo "" >>"$T/p69c/scripts/appview.py"
"$PY" -I "$T/p69c/scripts/build_app_folders.py" --env "$ENVF" >"$T/r69/c2.out" 2>&1
check "0.69.0 build: a changed byte in appview.py builds every job again; the same code builds none" sh -c '
    grep -q "^11 applications: 0 written, 11 unchanged$" "$1" && grep -q "^11 applications: 11 written, 0 unchanged$" "$2"' \
    _ "$T/r69/c1.out" "$T/r69/c2.out"
# --check writes nothing on the index road but its kept lines; --check --all nothing at all.
use "$T/h69e"
f69 snap "$H" "$T/r69/k0.json"
x69 --check --all >/dev/null 2>&1
f69 snap "$H" "$T/r69/k1.json"
x69 --check >/dev/null 2>&1
f69 snap "$H" "$T/r69/k2.json"
check "0.69.0 export --check on the index road: no file but its kept lines; --all none" sh -c '
    "$1" -I "$2/f69.py" same "$2/r69/k0.json" "$2/r69/k1.json" && "$1" -I "$2/f69.py" same "$2/r69/k0.json" "$2/r69/k2.json" dashboard-checks.json &&
    [ -f "$3/apply/dashboard-checks.json" ]' _ "$PY" "$T" "$H"
rm -f "$H/apply/dashboard-checks.json"
# The proof: the export's files are the same, byte for byte, with the index, without it and with the job folders gone.
eq69() {
    x69 "$T/r69/$1-index" >"$T/r69/$1-index.out" 2>&1
    mv "$H/job-applications/index.json" "$T/r69/$1-index.json"
    x69 "$T/r69/$1-folders" >"$T/r69/$1-folders.out" 2>&1
    mv "$T/r69/$1-index.json" "$H/job-applications/index.json"
    for d in $STAGES69; do rm -rf "$H/job-applications/$d"; done
    x69 "$T/r69/$1-gone" >"$T/r69/$1-gone.out" 2>&1
}
eq69 e
check "0.69.0 export: the seven files are byte for byte the same with the index, without it and with the folders gone" \
    f69 equal "$T/r69/e-index" "$T/r69/e-folders" "$T/r69/e-gone"
check "0.69.0 export: the fixture's cases are on the page (plain pending, closed, due, cancelled, proposed, redacted, cv_names)" \
    f69 rich "$T/r69/e-index"
check "0.69.0 export: on the index road no folder line; with the folders gone one line counts the jobs" sh -c '
    ! grep -q "folder\|index.json is not readable\|records. view" "$1" && grep -q "^check: [0-9]* mismatches$" "$1" &&
    grep -q "^check: 11 jobs changed since the last build of the folders -> build_app_folders.py$" "$2" &&
    ! grep -q "folders not in the index" "$2"' _ "$T/r69/e-index.out" "$T/r69/e-gone.out"
mkhome "$T/h69o" old
use "$T/h69o"
track set J1 submitted "sent in the test" >/dev/null 2>&1
track split --apply >/dev/null 2>&1
f69 oldpipe "$H"
b69 >/dev/null 2>&1
cp -R "$H" "$T/h69w"
eq69 o
check "0.69.0 export: the same three ways on the older tracker shape, split" \
    f69 equal "$T/r69/o-index" "$T/r69/o-folders" "$T/r69/o-gone"
# One id on two rows: one row on the page, the first, on both roads.
mkhome "$T/h69d" flat
use "$T/h69d"
f69 dup "$H"
b69 >/dev/null 2>&1
x69 "$T/r69/d-index" >/dev/null 2>&1
mv "$H/job-applications/index.json" "$T/r69/d-index.json"
x69 "$T/r69/d-folders" >/dev/null 2>&1
check "0.69.0 export: one id on two rows is one row, the first, the same on both roads" sh -c '
    cmp -s "$1/d-index/applications.json" "$1/d-folders/applications.json" && cmp -s "$1/d-index/steps.json" "$1/d-folders/steps.json" &&
    "$2" -I "$1/../dq.py" "$1/d-index/applications.json" "[a[\"id\"] for a in R].count(\"J1\") == 1 and K[\"J1\"][\"role\"] == \"Engineer\""' \
    _ "$T/r69" "$PY"
# A records' view that fails is one line, and the old road's files: the export never stops where it used to work.
v69() {
    x69 "$T/r69/v-$1-i" >"$T/r69/v-$1-i.out" 2>&1
    echo "exit=$?" >>"$T/r69/v-$1-i.out"
    mv "$H/job-applications/index.json" "$T/r69/v-$1.json"
    x69 "$T/r69/v-$1-f" >"$T/r69/v-$1-f.out" 2>&1
    echo "exit=$?" >>"$T/r69/v-$1-f.out"
    mv "$T/r69/v-$1.json" "$H/job-applications/index.json"
}
vok69() {
    grep -q "^exit=0$" "$T/r69/v-$1-i.out" && grep -q "^exit=0$" "$T/r69/v-$1-f.out" &&
        grep -q "^check: the records' view failed ($2): the folders are read instead$" "$T/r69/v-$1-i.out" &&
        f69 equal "$T/r69/v-$1-i" "$T/r69/v-$1-f"
}
for v in gone regex nosettings badsettings; do cp -R "$T/h69v" "$T/h69v-$v"; done
use "$T/h69v-gone"
rm "$H/apply/redact.txt"
v69 gone
use "$T/h69v-regex"
echo "([ => x" >>"$H/apply/redact.txt"
v69 regex
use "$T/h69v-nosettings"
rm "$H/apply/settings.json"
v69 nosettings
use "$T/h69v-badsettings"
echo "{" >"$H/apply/settings.json"
v69 badsettings
for v in nodetail halfdetail noname; do cp -R "$T/h69w" "$T/h69w-$v"; done
use "$T/h69w-nodetail"
rm "$H/apply/details/jobs/J1.json"
v69 nodetail
use "$T/h69w-halfdetail"
printf '{"prep": {"title": "Sen' >"$H/apply/details/jobs/J1.json"
v69 halfdetail
use "$T/h69w-noname"
f69 noname "$H"
v69 noname
vboth69() { vok69 "$1" "$2" && vok69 "$3" "$4"; }
check "0.69.0 records' view: a REDACT_FILE that names no file, or holds no regular expression: one line, the old road" \
    vboth69 gone SystemExit regex "[A-Za-z]*[Ee]rror"
check "0.69.0 records' view: a TRACKER_SETTINGS missing, or no JSON: one line, the old road" \
    vboth69 nosettings SystemExit badsettings JSONDecodeError
check "0.69.0 records' view: a split tracker's detail file missing, or half written: one line, the old road" \
    vboth69 nodetail SystemExit halfdetail JSONDecodeError
check "0.69.0 records' view: a company row without a name: one line, the old road" vok69 noname KeyError
# The readers: the cheat sheet and fetch_jd find a job's folder by the index, and without it by its overview.md.
use "$T/h69r"
RA1=$(f69 folder "$H/job-applications" A1)
printf '# Numbers\n- 12 engineers\n' >"$(ls -d "$RA1"/02\ * | head -n 1)/keywords.md"
cs69 A1 >"$T/r69/cs1.out" 2>&1
rm "$RA1/overview.md"
cs69 A1 >"$T/r69/cs2.out" 2>&1
jd69 A1 --text "$T/r69/posting.txt" >"$T/r69/jd1.out" 2>&1
check "0.69.0 readers: with the index, the cheat sheet and fetch_jd find the folder, even with no overview.md" sh -c '
    grep -q "cheat-sheet-wide.html$" "$1" && grep -q "cheat-sheet-wide.html$" "$2" && grep -q "^A1 saved " "$3" &&
    [ -f "$4/job-description.md" ]' _ "$T/r69/cs1.out" "$T/r69/cs2.out" "$T/r69/jd1.out" "$RA1"
mv "$H/job-applications/index.json" "$T/r69/r-index.json"
cs69 A1 >"$T/r69/cs3.out" 2>&1
jd69 A1 --text "$T/r69/posting.txt" --force >"$T/r69/jd2.out" 2>&1
jd69 B1 --text "$T/r69/posting.txt" >"$T/r69/jd3.out" 2>&1
check "0.69.0 readers: without the index they read the overviews, as before" sh -c '
    grep -q "(build_app_folders.py creates the folder)" "$1" && grep -q "^A1 NO FOLDER" "$2" && grep -q "^B1 saved " "$3" &&
    [ -f "$4/job-description.md" ]' _ "$T/r69/cs3.out" "$T/r69/jd2.out" "$T/r69/jd3.out" \
    "$(ls -d "$H"/job-applications/rejected/* | head -n 1)"
# A broken index is no index, with one line that says so; the next build writes it again.
printf '{"version": 1, "jobs": {"A1": {"fol' >"$H/job-applications/index.json"
x69 --check --all >"$T/r69/broken-check.out" 2>&1
jd69 B1 --text "$T/r69/posting.txt" --force >"$T/r69/broken-jd.out" 2>&1
cs69 A1 >"$T/r69/broken-cs.out" 2>&1
b69 >"$T/r69/broken-build.out" 2>&1
check "0.69.0 broken index: the export, fetch_jd and the cheat sheet say so and read the folders; the build writes it" sh -c '
    grep -q "^check: the folders. index.json is not readable (JSONDecodeError): the folders are read instead -> build_app_folders.py$" "$1" &&
    grep -q "index.json is not readable (JSONDecodeError)" "$2" && grep -q "^B1 saved " "$2" &&
    grep -q "index.json is not readable (JSONDecodeError)" "$4" && grep -q "(build_app_folders.py creates the folder)" "$4" &&
    grep -q "^index.json: not readable (JSONDecodeError): every folder is built again$" "$3" &&
    grep -q "^11 applications: 11 written, 0 unchanged$" "$3"' \
    _ "$T/r69/broken-check.out" "$T/r69/broken-jd.out" "$T/r69/broken-build.out" "$T/r69/broken-cs.out"
check "0.69.0 broken index: written whole again" f69 index "$H/job-applications" "$IDS69"
# A job added after the build: read from the records alone, with no folder until the next build.
f69 add "$H"
x69 "$T/r69/added" >"$T/r69/added.out" 2>&1
jd69 G1 --text "$T/r69/posting.txt" >"$T/r69/added-jd.out" 2>&1
b69 >"$T/r69/added-build.out" 2>&1
check "0.69.0 added job: on the page with no folder, counted as changed, no folder for fetch_jd; the next build gives one" sh -c '
    "$1" -I "$2/dq.py" "$2/r69/added/applications.json" "K[\"G1\"][\"folder\"] == \"\" and K[\"G1\"][\"stage\"] == \"Not sent\" and K[\"A1\"][\"folder\"] != \"\"" &&
    grep -q "^check: 1 jobs changed since the last build of the folders" "$3" &&
    grep -q "^G1 NO FOLDER (run build_app_folders.py first)$" "$4" && grep -q "^12 applications: 1 written, 11 unchanged$" "$5"' \
    _ "$PY" "$T" "$T/r69/added.out" "$T/r69/added-jd.out" "$T/r69/added-build.out"
# An index of another version is no index: the folders are read, and the next build writes version 1.
echo '{"version": 2, "built": "2030-01-01T00:00:00", "jobs": {}}' >"$H/job-applications/index.json"
x69 --check --all >"$T/r69/v2-check.out" 2>&1
jd69 B1 --text "$T/r69/posting.txt" --force >"$T/r69/v2-jd.out" 2>&1
b69 >/dev/null 2>&1
check "0.69.0 index version 2: read as no index, with its line; the next build writes version 1" sh -c '
    grep -q "^check: the folders. index.json is not readable (not an index of version 1)" "$1" && grep -q "^B1 saved " "$2" &&
    "$3" -I "$4/f69.py" index "$5/job-applications" "$6"' _ "$T/r69/v2-check.out" "$T/r69/v2-jd.out" "$PY" "$T" "$H" "$IDS69,G1"
# Folders that lag the records: the four old lines on the old road only, two lines of names on the index road.
use "$T/h69l"
f69 lag "$H"
cp -R "$(f69 folder "$H/job-applications" B1)" "$H/job-applications/pending/"
mv "$(f69 folder "$H/job-applications" C1)" "$H/job-applications/pending/"
x69 --check --all >"$T/r69/lag-index.out" 2>&1
mv "$H/job-applications/index.json" "$T/r69/l-index.json"
x69 --check --all >"$T/r69/lag-folders.out" 2>&1
check "0.69.0 check lines: a lagging folder's four kinds without the index only; with it a count and the folders it lacks" \
    f69 lines "$T/r69/lag-index.out" "$T/r69/lag-folders.out"
# A sent job's files move into its new folder after the build wrote it: the next build rewrites that job once.
use "$T/h69s"
SD1=$(f69 folder "$H/job-applications" D1)
echo "the posting, saved" >"$SD1/job-description.md"
echo "my notes on Delta" >"$SD1/notes.md"
f69 send "$H" D1
b69 >"$T/r69/s1.out" 2>&1
NEWD1=$(f69 folder "$H/job-applications" D1)
grep -c "job description" "$NEWD1/overview.md" >"$T/r69/s1.links" 2>&1
b69 >"$T/r69/s2.out" 2>&1
b69 >"$T/r69/s3.out" 2>&1
check "0.69.0 build: files moved in after a job's files were written rebuild it once, then it links them; then none" sh -c '
    grep -q "^11 applications: 1 written, 10 unchanged$" "$1" && [ "$(cat "$4")" = 0 ] && [ -f "$5/notes.md" ] &&
    [ ! -d "$6" ] && grep -q "^11 applications: 1 written, 10 unchanged$" "$2" &&
    grep -q "\[job description\](<job-description.md>)" "$5/overview.md" && grep -q "^11 applications: 0 written, 11 unchanged$" "$3"' \
    _ "$T/r69/s1.out" "$T/r69/s2.out" "$T/r69/s3.out" "$T/r69/s1.links" "$NEWD1" "$SD1"
# A stale not-applied folder: the old build's role.md and prep.md go with it; a session's prep.md keeps it.
f69 stale "$H/job-applications"
b69 >"$T/r69/s4.out" 2>&1
check "0.69.0 build: a stale folder with a session's prep.md stays; one with the old build's role.md and prep.md goes" sh -c '
    grep -q "^not-applied folders of jobs no longer open: 1 removed (only rewritable files in them); kept, as they hold other files: Gone Two - Engineer$" "$1" &&
    [ ! -d "$2/Gone One - Engineer" ] && [ "$(cat "$2/Gone Two - Engineer/prep.md")" = "# Notes for the call" ]' \
    _ "$T/r69/s4.out" "$H/job-applications/not-applied"
# An index that cannot be written is one line; the counts still print and no temporary file is left.
rm -f "$H/job-applications/index.json"
mkdir "$H/job-applications/index.json"
b69 >"$T/r69/s5.out" 2>&1
echo "exit=$?" >>"$T/r69/s5.out"
check "0.69.0 build: an index that cannot be written is one line; the counts print; no index.json.tmp" sh -c '
    grep -q "^index.json: not written ([A-Za-z]*Error): the next build writes it$" "$1" && grep -q "^exit=0$" "$1" &&
    grep -q "^8 applications: {" "$1" && grep -q "^11 applications: 11 written, 0 unchanged$" "$1" &&
    [ ! -e "$2/index.json.tmp" ]' _ "$T/r69/s5.out" "$H/job-applications"
rmdir "$H/job-applications/index.json"

# --- 0.70.0 (the plan's commit 15, stage S1a): the readers go through one store ---
# jobstore.py on the old layout gives what each reader built itself before: the rows, the pairs, the full rows,
# PIPELINE, the expanded tracker, and each reader's own default for a missing, unset or broken file.
cat >"$T/s70.py" <<'PYEOF'
import codecs
import json
import os
import re
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib as rl  # noqa: E402
import trackerlib as tl  # noqa: E402
import views  # noqa: E402

# Files that may name env.path("TRACKER") or env.path("PIPELINE"), each with its reason. It shrinks in later stages.
ALLOWED = {
    "jobstore.py": "the store",
    "recordlib.py": "the kinds' paths",
    "check_setup.py": "its file check: each file by its path and size",
    "init_career_folder.py": "creates the files",
    "move_to_profile.py": "the records folder it leaves out",
    "track.py": "split and summary: the tracker's own path (split's file copy and size; a company's detail: S6)",
    "logins.py": "not ported: the LOGINS reads (S7)",
    "appview.py": "Records.full: a company's detail file through expand_company (S6)",
    "employer.py": "import-tracker: a company's detail file through expand_company (S6)",
    "views.py": "Records.job: the tracker's path in a message, no read",
}
DIRECT = re.compile(r"""[.]path[(]\s*["'](TRACKER|PIPELINE)["']""")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def outcome(call):
    try:
        return ("ok", call())
    except BaseException as e:  # noqa: B902 (SystemExit too: a reader's exit line)
        return ("raise", type(e).__name__, str(e))


def q_load(path, default):  # questions.py load()
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sessions_pipeline(env):  # sessions.py show, before the store
    path = env.path("PIPELINE") if env.get("PIPELINE") else ""
    return load(path) if path and os.path.isfile(path) else {}


# reader: (its old tracker read, the store's; its old PIPELINE read, the store's)
READERS = {
    "views": (lambda e: views.read(e, "TRACKER", {"jobs": []}),
              lambda e: jobstore.open(e, read="lenient", missing={"tracker": {"jobs": []}}).tracker(),
              lambda e: views.read(e, "PIPELINE", {}) if e.get("PIPELINE") else {},
              lambda e: jobstore.open(e, read="lenient", missing={"tracker": {"jobs": []}}).pipeline("all")),
    "records": (lambda e: rl.load(e, "tracker")[0], lambda e: jobstore.open(e, read="record").tracker(),
                lambda e: rl.load(e, "pipeline")[0] if e.get("PIPELINE") else {},
                lambda e: jobstore.open(e, read="record").pipeline("all")),
    "json": (lambda e: load(e.path("TRACKER")), lambda e: jobstore.open(e).tracker(),
             sessions_pipeline, lambda e: jobstore.open(e).pipeline()),
    "usage": (lambda e: el.load_json(e.path("TRACKER"), {}),
              lambda e: jobstore.open(e, missing={"tracker": {}}, unset={"pipeline": jobstore.RAISE}).tracker(),
              lambda e: el.load_json(e.path("PIPELINE"), {}),
              lambda e: jobstore.open(e, missing={"tracker": {}}, unset={"pipeline": jobstore.RAISE}).pipeline()),
    "recheck": (lambda e: el.load_json(e.path("TRACKER") if e.get("TRACKER") else "", {}),
                lambda e: jobstore.open(e, missing={"tracker": {}}, unset={"tracker": {}}).tracker(),
                lambda e: el.load_json(e.path("PIPELINE") if e.get("PIPELINE") else "", {}),
                lambda e: jobstore.open(e, missing={"tracker": {}}, unset={"tracker": {}}).pipeline()),
    "decide": (lambda e: el.load_json(e.path("TRACKER"), {}),
               lambda e: jobstore.open(e, missing={"tracker": {}}).tracker(),
               lambda e: el.load_json(e.path("PIPELINE"), {}) if e.get("PIPELINE") else {},
               lambda e: jobstore.open(e).pipeline()),
    "questions": (lambda e: q_load(e.path("TRACKER"), {}),
                  lambda e: jobstore.open(e, missing={"tracker": {}}).tracker(),
                  lambda e: q_load(e.path("PIPELINE"), {}) if e.get("PIPELINE") else {},
                  lambda e: jobstore.open(e, missing={"tracker": {}}).pipeline()),
}


def same(env_file, fault):
    """Every reader's old read and the store's give the same value or the same raise; fault names what went wrong."""
    bad = []
    for name, (old_t, new_t, old_p, new_p) in READERS.items():
        for what, old, new in (("tracker", old_t, new_t), ("pipeline", old_p, new_p)):
            one, two = outcome(lambda: old(jsenv.load(env_file))), outcome(lambda: new(jsenv.load(env_file)))
            if one != two:
                bad.append(f"{fault} {name} {what}: {one[:2]} != {two[:2]}")
    return bad


def equal(env_file):
    """The store's form equals trackerlib's on the folder; nothing is written."""
    env = jsenv.load(env_file)
    path = env.path("TRACKER")
    st = jobstore.open(env)
    raw, bad = load(path), []
    flat, pairs = tl.flat_jobs(raw), tl.companies(raw)
    piped = load(env.path("PIPELINE"))
    checks = {
        "jobs": st.jobs() == flat and st.jobs("all") == flat,
        "pairs": st.pairs() == pairs and st.pairs("all") == pairs,
        "full": [st.full(r) for r in st.jobs()] == [tl.expand_row(path, r) for r in flat],
        "pipeline": st.pipeline() == load(env.path("PIPELINE")) == st.pipeline("all"),
        "expanded": st.tracker(expanded=True) == tl.expand(load(path), path),
        "tracker": st.tracker() == raw,
        "prep": [st.prep(r) for r in flat] == [r.get("prep") or {} for r in flat],
        "has_prep": [st.has_prep(r) for r in flat] == [bool(r.get("prep")) for r in flat],
        "title": [st.title(j) for _, j in pairs] == [j.get("title") or (j.get("prep") or {}).get("title", "")
                                                      for _, j in pairs],
        "job": all(st.job(r["id"]) == r for r in flat) and st.job("NO-SUCH-JOB") is None,
        "known": [k["id"] for k in st.known()] == [r["id"] for r in flat] and flat
                 and all(sorted(k) == sorted(jobstore.KNOWN) for k in st.known())
                 and all((k["status"], k["url"], k["applied"], k["in_pipeline"], k["archived"])
                         == (r.get("status", ""), r.get("url", ""), r.get("applied", ""), r["id"] in piped, False)
                         for k, r in zip(st.known(), flat)),
        "verdict": all(st.verdict(c.get("name")) == (c.get("verdict") if tl.is_company_shape(raw) else None)
                       for c, _ in pairs),
        "shape": (st.layout, st.note_key, st.company_shape) == ("old", tl.note_key(raw), tl.is_company_shape(raw)),
        "records_dir": jobstore.records_dir(env) == os.path.dirname(path),
        "reads": all(jobstore.open(env, read=r).jobs() == flat for r in jobstore.READS),
    }
    bad += [k for k, ok in checks.items() if not ok]
    try:
        jobstore.open(env).jobs("archived")
        bad.append("an unknown scope is refused")
    except ValueError:
        pass
    # A change to a row of the expanded tracker never reaches the store's own rows.
    for _, row in tl.companies(st.tracker(expanded=True)):
        row["status"] = "changed-by-the-test"
    if st.jobs() != flat or st.tracker() != raw:
        bad.append("the expanded tracker is a copy")
    return bad


# Each script's jobstore.open(...) arguments, in the file's order: a reader's read and defaults change on purpose only.
RECORD = 'env, read="record"'
OPENS = {
    "build_app_folders.py": ['env, unset={"pipeline": jobstore.RAISE}'],
    "career_view.py": [RECORD],
    "cheat_sheet.py": ["env"],
    "check_setup.py": ["env"],
    "collect_postings.py": ["ENV"] * 4,
    "employer.py": [RECORD, 'env, missing={"tracker": {}}, unset={"tracker": {}}', 'env, write="employer.py"', "env",
                    RECORD, 'env, missing={"tracker": {}}'],
    "export_dashboard.py": ["env"],
    "feedback.py": ["env"],
    "fetch_jd.py": ["env"],
    "questions.py": ['env, missing={"tracker": {}}'] + ['env, write="questions.py"'] * 2,
    "records.py": [RECORD, 'self.env, read="record"'],
    "reposts.py": ["env"],
    "searches.py": ["env"] * 5,
    "sessions.py": ["env"] * 2,
    "track.py": ['env, write="track.py", missing={"pipeline": NEW_PIPELINE}', "env"],
    "tune.py": ["env"] * 2,
    "usage.py": ['env, missing={"tracker": {}}, unset={"pipeline": jobstore.RAISE}'] * 2,
    "variants.py": ["env"],
    "views.py": ['env, read="lenient", missing={"tracker": {"jobs": []}}'],
    "workflow_args.py": ["env"],
}
OPEN_CALL = re.compile(r"jobstore[.]open[(]([^()]*)[)]")

cmd = sys.argv[1]
if cmd == "pipeline":  # s70.py pipeline <home>: PIPELINE with a stage, a step, a same_as and an ended entry
    home = sys.argv[2]
    ids = [r["id"] for r in tl.flat_jobs(load(os.path.join(home, "apply", "targets.json")))]
    data = {ids[0]: {"stage": "approved", "steps": [{"name": "Call", "date": "2026-11-20"}]},
            ids[1]: {"stage": "rejected", "date": "2026-11-21"}}
    if len(ids) > 2:
        data[ids[2]] = {"same_as": ids[0]}
    with open(os.path.join(home, "apply", "pipeline.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    sys.exit(0)
if cmd == "equal":  # s70.py equal <env file>
    bad = equal(sys.argv[2])
    print("\n".join(bad))
    sys.exit(1 if bad else 0)
if cmd == "defaults":  # s70.py defaults <home>: no PIPELINE file, no tracker, unset keys, broken files, a BOM
    home = sys.argv[2]
    env_file = os.path.join(home, "job-search.env")
    with open(env_file, encoding="utf-8") as f:
        text = f.read()

    def env_with(tracker, pipeline):
        lines = [x for x in text.splitlines() if not x.startswith(("TRACKER=", "PIPELINE="))]
        lines += [f"TRACKER={tracker}"] if tracker else []
        lines += [f"PIPELINE={pipeline}"] if pipeline else []
        with open(env_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return env_file

    apply = os.path.join(home, "apply")
    with open(os.path.join(apply, "broken.json"), "w", encoding="utf-8") as f:
        f.write("{not json")
    with open(os.path.join(apply, "pipeline.json"), "rb") as f:
        raw = f.read()
    with open(os.path.join(apply, "bom.json"), "wb") as f:
        f.write(codecs.BOM_UTF8 + raw)
    bad = []
    for fault, t, p in (("as it is", "apply/targets.json", "apply/pipeline.json"),
                        ("no PIPELINE file", "apply/targets.json", "apply/none.json"),
                        ("PIPELINE unset", "apply/targets.json", ""),
                        ("no tracker file", "apply/none.json", "apply/pipeline.json"),
                        ("TRACKER unset", "", "apply/pipeline.json"),
                        ("both unset", "", ""),
                        ("broken tracker", "apply/broken.json", "apply/pipeline.json"),
                        ("broken PIPELINE", "apply/targets.json", "apply/broken.json"),
                        ("PIPELINE with a BOM", "apply/targets.json", "apply/bom.json")):
        bad += same(env_with(t, p), fault)
    # A lenient read with no default named raises the fault itself.
    got = outcome(lambda: jobstore.open(jsenv.load(env_with("apply/none.json", "apply/pipeline.json")),
                                        read="lenient").jobs())
    if got[:2] != ("raise", "FileNotFoundError"):
        bad.append(f"a lenient read with no default: {got[:2]}")
    env_with("apply/targets.json", "apply/pipeline.json")
    print("\n".join(bad))
    sys.exit(1 if bad else 0)
if cmd == "opens":  # s70.py opens: each script opens the store with its own read and defaults (OPENS)
    scripts = os.environ["SCRIPTS"]
    bad = []
    for name in sorted(os.listdir(scripts)):
        if name.endswith(".py") and name != "jobstore.py":
            with open(os.path.join(scripts, name), encoding="utf-8") as f:
                got = OPEN_CALL.findall(f.read())
            if got != OPENS.get(name, []):
                bad.append(f"{name}: {got} is not {OPENS.get(name, [])}")
    print("\n".join(bad))
    sys.exit(1 if bad else 0)
if cmd == "direct":  # s70.py direct: env.path("TRACKER") or env.path("PIPELINE") only in ALLOWED
    scripts = os.environ["SCRIPTS"]
    bad = []
    for name in sorted(os.listdir(scripts)):
        if name.endswith(".py") and name not in ALLOWED:
            with open(os.path.join(scripts, name), encoding="utf-8") as f:
                if DIRECT.search(f.read()):
                    bad.append(name)
    print("reads TRACKER or PIPELINE itself, not through jobstore.py: " + ", ".join(bad) if bad else "")
    sys.exit(1 if bad else 0)
sys.exit(2)
PYEOF
s70() { "$PY" -I "$T/s70.py" "$@"; }
mkhome "$T/h70o" old
mkhome "$T/h70f" flat
s70 pipeline "$T/h70o"
s70 pipeline "$T/h70f"
cp -R "$T/h70o" "$T/h70s"
use "$T/h70s"
track split --apply >"$T/h70s-split.out" 2>&1
check "0.70.0 store: the split home is split (J1 and J2, which hold a prep, name their detail files)" \
    dq "$H/apply/targets.json" '[j["id"] for c in R["companies"] for j in c["jobs"] if j.get("details")] == ["J1", "J2"]'
for h70 in h70o h70f h70s; do
    use "$T/$h70"
    check "0.70.0 store ($h70): jobs, pairs, full, pipeline, the expanded tracker and known equal trackerlib's" \
        s70 equal "$ENVF"
    check "0.70.0 store ($h70): each reader's default for a missing, unset or broken tracker or PIPELINE is its own" \
        s70 defaults "$H"
done
check '0.70.0 store: env.path("TRACKER") and env.path("PIPELINE") only in the listed scripts' s70 direct
check "0.70.0 store: each script opens the store with its own read and defaults" s70 opens
# --- 0.71.0 (the plan's commit 15, stage S2): the writers go through one store ---
# track.py, questions.py record, employer.py decide and records.py apply write through jobstore.py: a moved base is
# still STALE (exit 3) with nothing written, the change log names the same script and ids, and the commands leave the
# same files, built here by hand from the files before them (the day's date read as TODAY).
cat >"$T/s71.py" <<'PYEOF'
import contextlib
import datetime
import io
import json
import os
import subprocess
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import trackerlib as tl  # noqa: E402

T = datetime.date.today().isoformat()
TODAY = "TODAY"
URL = "https://example.com/n1"
# The change log of the seven commands on the flat home, then employer.py decide on the company home: (script, file,
# ids), in their order.
LOG = {"flat": [("track.py", "apply/targets.json", ["N1"]), ("track.py", "apply/targets.json", ["F2"]),
                ("track.py", "apply/targets.json", ["F1"]), ("track.py", "apply/targets.json", ["F2"]),
                ("track.py", "apply/pipeline.json", ["F2"]), ("track.py", "apply/pipeline.json", ["F2"]),
                ("track.py", "apply/targets.json", ["F2"])],
       "decide": [("employer.py", "apply/employer-checks.json", ["Acme Corp"]),
                  ("employer.py", "apply/targets.json", ["company:Acme Corp"])]}


def raw(path):
    with open(path, "rb") as f:
        return f.read()


def load(path):
    return json.loads(raw(path).decode("utf-8"))


def text(data, indent):
    return json.dumps(data, ensure_ascii=False, indent=indent)


def tree(home):
    """{path under apply/: bytes, the day's date as TODAY}, without the change log."""
    out = {}
    apply = os.path.join(home, "apply")
    for root, _, names in os.walk(apply):
        for name in names:
            rel = os.path.relpath(os.path.join(root, name), apply).replace(os.sep, "/")
            if rel != "changes.jsonl":
                out[rel] = raw(os.path.join(root, name)).replace(T.encode(), TODAY.encode())
    return out


class Expected:
    """The files as the commands should leave them, made from the files before them with plain edits."""

    def __init__(self, home):
        self.home, self.files = home, tree(home)
        self.tracker = load(os.path.join(home, "apply", "targets.json"))
        self.pipeline = load(os.path.join(home, "apply", "pipeline.json"))
        self.shape = "companies" in self.tracker
        self.note = "outcome" if self.shape else "note"
        self.details = {rel: json.loads(b) for rel, b in self.files.items() if rel.startswith("details/")}

    def row(self, job_id):
        return next((c, j) for c, j in tl.companies(self.tracker) if j["id"] == job_id)

    def full(self, row):
        return tl.join_job(row, self.details[row["details"]]) if row.get("details") else row

    def put(self, row, job):
        if row.get("details"):
            new, detail = tl.split_job(job, row["details"], self.shape)
            self.details[row["details"]] = detail
            row.clear()
            row.update(new)

    def noted(self, job, status, note):
        """A new status and note, the note before it kept first when the history lacks it."""
        history = job.setdefault("history", [])
        old = job.get(self.note, "")
        if old and not any(h.get(self.note) == old for h in history):
            history.append({"until": TODAY, "status": job.get("status", ""), self.note: old})
        change = {"date": TODAY, "status": status, self.note: note}
        job["status"], job[self.note] = status, note
        return change

    def bytes(self):
        out = dict(self.files)
        out["targets.json"] = (text(self.tracker, 1) + "\n").encode("utf-8")
        out["pipeline.json"] = (text(self.pipeline, None) + "\n").encode("utf-8")
        for rel, detail in self.details.items():
            out[rel] = text(detail, 1).encode("utf-8")
        return out


def files(home):
    """The seven commands on one home, each followed by the files it should leave."""
    ex = Expected(home)
    a, b = ("J1", "J3") if ex.shape else ("F2", "F1")
    env_file = os.path.join(home, "job-search.env")

    def add():
        job = {"id": "N1", "title": "Engineer", "url": URL, "status": "found", "applied": "",
               "history": [{"date": TODAY, "status": "found", ex.note: "added"}]}
        if ex.shape:
            next(c for c in ex.tracker["companies"] if c["name"] == "Acme Corp")["jobs"].append(job)
        else:
            ex.tracker["jobs"].append(dict(job, company="Acme Corp"))

    def set_ready():
        _, row = ex.row(a)
        job = ex.full(row)
        change = ex.noted(job, "to-apply", "ready")
        job["history"].append(change)
        ex.put(row, job)

    def wait():
        _, row = ex.row(b)
        job = ex.full(row)
        job.setdefault("history", []).append(ex.noted(job, "needs-person", "a phone number"))
        job["waits_on"] = {"kind": "person", "since": TODAY}
        ex.put(row, job)
        row["todo"] = [{"kind": "todo", "text": "a phone number", "since": TODAY, "link": row["url"]}]

    def todo():
        _, row = ex.row(a)
        row["todo"] = (row.get("todo") or []) + [{"kind": "todo", "text": "check the form", "since": TODAY}]

    def step():
        ex.pipeline[a] = {"steps": [{"name": "Call", "date": "2026-11-20"}], "stage": "approved"}

    def outcome():
        ex.pipeline[a].update(stage="rejected", date="2026-11-21")

    def end():
        _, row = ex.row(a)
        job = ex.full(row)
        change = ex.noted(job, "closed", "posting-closed")
        job["reason"] = change["reason"] = "posting-closed"
        change["todo_dropped"] = job.pop("todo")
        job["history"].append(change)
        ex.put(row, job)

    steps = [(["add", "N1", "Acme Corp", "Engineer", URL], add),
             (["set", a, "to-apply", "ready"], set_ready),
             (["wait", b, "needs-person", "a phone number"], wait),
             (["todo", a, "add", "todo", "check the form"], todo),
             (["step", a, "add", "name=Call", "date=2026-11-20"], step),
             (["outcome", a, "rejected", "2026-11-21"], outcome),
             (["end", a, "posting-closed"], end)]
    bad = []
    for argv, change in steps:
        res = subprocess.run([sys.executable, "-I", os.path.join(os.environ["SCRIPTS"], "track.py"), *argv,
                              "--env", env_file], capture_output=True, text=True, encoding="utf-8")
        if res.returncode:
            bad.append(f"{argv[0]}: exit {res.returncode}: {(res.stderr or res.stdout).strip()[:200]}")
            break
        change()
        want, got = ex.bytes(), tree(home)
        for rel in sorted(set(want) | set(got)):
            if want.get(rel) != got.get(rel):
                bad.append(f"{argv[0]} {argv[1]}: apply/{rel} is not as expected")
    return bad


def logged(home, name):
    with open(os.path.join(home, "apply", "changes.jsonl"), encoding="utf-8") as f:
        got = [(x["script"], x["file"], x["ids"]) for x in map(json.loads, f.read().splitlines())]
    return [] if got == LOG[name] else [f"the change log: {got} is not {LOG[name]}"]


def stale(env_file):
    """Through the store: a tracker, a split row's detail file and PIPELINE changed after the read are not written."""
    env, bad = jsenv.load(env_file), []
    home = os.path.dirname(env_file)
    tracker, pipeline = (os.path.join(home, "apply", n) for n in ("targets.json", "pipeline.json"))
    detail = os.path.join(home, "apply", "details", "jobs", "J1.json")

    def moved(path):
        with open(path, "a", encoding="utf-8") as f:
            f.write(" ")

    def refused(what, call, path, watched, word):
        before = {p: raw(p) for p in watched}
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                call()
            code = 0
        except SystemExit as e:
            code = e.code
        if code != 3 or f"STALE: apply/{word} changed since it was read" not in err.getvalue():
            bad.append(f"{what}: exit {code}, {err.getvalue().strip()!r}")
        if any(raw(p) != b for p, b in before.items()) or any(os.path.exists(p + ".tmp") for p in watched):
            bad.append(f"{what}: a file was written")

    st = jobstore.open(env, write="s71.py")
    st.tracker()
    moved(tracker)
    refused("save", lambda: st.save(["J1"]), tracker, [tracker], "targets.json")

    st = jobstore.open(env, write="s71.py")
    _, row = st.find("J1")
    job = st.full(row)
    job["status"] = "to-apply"
    moved(tracker)
    refused("put of a split row", lambda: st.put(row, job), tracker, [tracker, detail], "targets.json")

    st = jobstore.open(env, write="s71.py")
    st.tracker()
    moved(tracker)
    refused("ready", st.ready, tracker, [tracker, detail], "targets.json")

    st = jobstore.open(env, write="s71.py")
    data = st.pipeline()
    data["J1"] = {"stage": "approved"}
    moved(pipeline)
    refused("save_pipeline", lambda: st.save_pipeline(data, ["J1"]), pipeline, [pipeline], "pipeline.json")
    return bad


cmd = sys.argv[1]
bad = files(sys.argv[2]) if cmd == "files" else logged(sys.argv[2], sys.argv[3]) if cmd == "log" \
    else stale(sys.argv[2]) if cmd == "stale" else ["usage: s71.py files|log|stale ..."]
print("\n".join(bad))
sys.exit(1 if bad else 0)
PYEOF
s71() { "$PY" -I "$T/s71.py" "$@"; }
mkhome "$T/h71o" old
mkhome "$T/h71f" flat
cp -R "$T/h71o" "$T/h71s"
use "$T/h71s"
track split --apply >"$T/h71s-split.out" 2>&1
cp -R "$T/h71s" "$T/h71t"
cp -R "$T/h71s" "$T/h71a"
cp -R "$T/h71o" "$T/h71d"
for h71 in h71o h71f h71s; do
    use "$T/$h71"
    rm -f "$H/apply/changes.jsonl"
    check "0.71.0 store ($h71): add, set, wait, todo add, step add, outcome and end leave the files they left" \
        s71 files "$H"
done
use "$T/h71f"
check "0.71.0 store: the change log of the seven commands names the same script, file and ids" s71 log "$H" flat
use "$T/h71d"
employer decide "Acme Corp" exclude >"$T/h71d.out" 2>&1
check "0.71.0 store: employer.py decide logs its tracker write as before" s71 log "$H" decide
use "$T/h71t"
check "0.71.0 store: the tracker, a split row's detail or PIPELINE moved after the read: STALE, exit 3, not written" \
    s71 stale "$ENVF"
use "$T/h71a"
printf '%s\n' 'set J1 to-apply "ready"' 'todo J1 done all' 'step J1 add name=Call date=2026-11-20' >"$T/a71.txt"
"$PY" -I "$S/records.py" apply "$T/a71.txt" --env "$ENVF" >"$T/a71.out" 2>&1
echo "exit=$?" >>"$T/a71.out"
check "0.71.0 store: records.py apply on a split home tells the applied lines from the unchanged one" sh -c '
    grep -q "^applied 2, refused 0, unchanged 1$" "$1" && grep -q "^exit=0$" "$1" &&
    "$2" -I "$3/dq.py" "$4/apply/details/jobs/J1.json" "R[\"history\"][-1][\"outcome\"] == \"ready\""' \
    _ "$T/a71.out" "$PY" "$T" "$H"
# A folder where PIPELINE should be is read as a missing file by the store's plain read, as regrade read it before.
mkhome "$T/h71p" old
use "$T/h71p"
rm -f "$H/apply/pipeline.json"
mkdir -p "$H/apply/pipeline.json"
{ track regrade; echo "exit=$?"; } >"$T/h71p.out" 2>&1
check "0.71.0 store: a folder at the PIPELINE path reads as a missing file: regrade goes on, as before the store" sh -c '
    grep -q "^exit=0$" "$1" && ! grep -q "Traceback" "$1"' _ "$T/h71p.out"

# --- 0.72.0 (the plan's commit 15, stage S1b): the folder and page scripts read through the store ---
# export_dashboard.py, build_app_folders.py (and appview.Records.full), cheat_sheet.py and fetch_jd.py load the
# tracker and PIPELINE through jobstore.py: each load's old read and the store's give the same value or the same
# raise, and a run opens each file as often as before.
cat >"$T/s72.py" <<'PYEOF'
import builtins
import codecs
import contextlib
import datetime
import io
import json
import os
import runpy
import sys

sys.path.insert(0, os.environ["SCRIPTS"])
import appview as av  # noqa: E402
import export_dashboard as ed  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import trackerlib as tl  # noqa: E402


def outcome(call):
    try:
        return ("ok", call())
    except BaseException as e:  # noqa: B902 (SystemExit too: a reader's exit line)
        return ("raise", type(e).__name__, str(e))


def x_old(e):  # export_dashboard.build, before 0.72.0
    tracker = json.load(open(e.path("TRACKER"), encoding="utf-8"))
    pipeline_path = e.path("PIPELINE") if e.get("PIPELINE") else ""
    pipeline = (json.load(open(pipeline_path, encoding="utf-8")) if pipeline_path and os.path.isfile(pipeline_path)
                else {})
    return tracker, pipeline, tl.flat_jobs(tracker), list(tl.companies(tracker))


def x_new(e):
    st = jobstore.open(e)
    tracker, pipeline = st.tracker(), st.pipeline("all")
    return tracker, pipeline, st.jobs("all"), list(st.pairs("all"))


def paths_old(e):  # export_dashboard uploads_path, seen_path
    return [os.path.join(os.path.dirname(e.path("TRACKER")), n) for n in ("dashboard-uploads.json",
                                                                           "dashboard-checks.json")]


def b_old(e):  # build_app_folders.py's loads, and appview.Records.full
    with open(e.path("TRACKER"), encoding="utf-8") as fh:
        data = json.load(fh)
    pipeline = {}
    if os.path.isfile(e.path("PIPELINE")):
        with open(e.path("PIPELINE"), encoding="utf-8") as fh:
            pipeline = json.load(fh)
    path, shape = e.path("TRACKER"), tl.is_company_shape(data)
    full = [((tl.expand_company(path, c) if shape else c), tl.expand_row(path, j)) for c, j in tl.companies(data)]
    return data, pipeline, list(tl.companies(data)), full


def b_new(e):
    st = jobstore.open(e, unset={"pipeline": jobstore.RAISE})
    data, pipeline = st.tracker(), st.pipeline("all")
    rec = av.Records(e, data, pipeline, st)
    return data, pipeline, list(st.pairs("all")), [rec.full(c, j) for c, j in st.pairs("all")]


def c_old(e, job_id):  # cheat_sheet.py main
    with open(e.path("TRACKER"), encoding="utf-8") as f:
        job = next((j for j in tl.flat_jobs(json.load(f)) if j["id"] == job_id), None)
    if job is None:
        sys.exit(f"{job_id} is not in the tracker")
    pipeline = {}
    if e.get("PIPELINE") and os.path.isfile(e.path("PIPELINE")):
        with open(e.path("PIPELINE"), encoding="utf-8") as f:
            pipeline = json.load(f)
    return job, pipeline


def c_new(e, job_id):
    st = jobstore.open(e)
    job = next((j for j in st.jobs("live") if j["id"] == job_id), None)
    if job is None:
        sys.exit(f"{job_id} is not in the tracker")
    return job, st.pipeline("live")


def f_old(e):  # fetch_jd.py main
    with open(e.path("TRACKER"), encoding="utf-8") as fh:
        tracker = json.load(fh)
    jobs = {j["id"]: (c.get("name", ""), j) for c, j in tl.companies(tracker)}
    return jobs, [tl.expand_row(e.path("TRACKER"), j) for _, j in jobs.values()]


def f_new(e):
    st = jobstore.open(e)
    jobs = {j["id"]: (c.get("name", ""), j) for c, j in st.pairs("live")}
    return jobs, [st.full(j) for _, j in jobs.values()]


def readers(first):
    return {"export": (x_old, x_new), "export paths": (paths_old, lambda e: [ed.uploads_path(e), ed.seen_path(e)]),
            "build": (b_old, b_new), "cheat": (lambda e: c_old(e, first), lambda e: c_new(e, first)),
            "cheat, no such job": (lambda e: c_old(e, "NO-SUCH-JOB"), lambda e: c_new(e, "NO-SUCH-JOB")),
            "fetch": (f_old, f_new)}


def opens(env_file, job_id):
    """{script: (TRACKER opens, PIPELINE opens)} in one run of each script, made to stop before its own work."""
    env = jsenv.load(env_file)
    watch = {os.path.normcase(env.path(k)): k for k in ("TRACKER", "PIPELINE")}
    real = builtins.open

    def counted(call):
        seen = {"TRACKER": 0, "PIPELINE": 0}

        def spy(file, *a, **k):
            name = os.path.normcase(os.path.abspath(file)) if isinstance(file, str) else ""
            if name in watch:
                seen[watch[name]] += 1
            return real(file, *a, **k)
        builtins.open = io.open = spy
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                outcome(call)
        finally:
            builtins.open = io.open = real
        return seen["TRACKER"], seen["PIPELINE"]

    def script(name, *args):
        def run():
            sys.argv = [os.path.join(os.environ["SCRIPTS"], name), *args, "--env", env_file]
            runpy.run_path(sys.argv[0], run_name="__main__")
        return run
    return {"export": counted(lambda: ed.build(env, datetime.datetime(2026, 11, 29, 12, 0))),
            "build": counted(script("build_app_folders.py")),
            "cheat": counted(script("cheat_sheet.py", job_id)),  # stops at the step's missing keywords.md
            "fetch": counted(script("fetch_jd.py", "NO-SUCH-JOB"))}


cmd, home = sys.argv[1], sys.argv[2]
env_file = os.path.join(home, "job-search.env")
with open(os.path.join(home, "apply", "targets.json"), encoding="utf-8") as f:
    first = tl.flat_jobs(json.load(f))[0]["id"]
if cmd == "opens":  # s72.py opens <home>: each script opens TRACKER and PIPELINE once, fetch_jd no PIPELINE
    got = opens(env_file, first)
    want = {"export": (1, 1), "build": (1, 1), "cheat": (1, 1), "fetch": (1, 0)}
    print("" if got == want else f"{got} is not {want}")
    # The same tracker and the same row objects at each call: appview.Records.full keeps its rows by id().
    st = jobstore.open(jsenv.load(env_file))
    kept = st.tracker() is st.tracker() and all(a[1] is b[1] for a, b in zip(st.pairs("all"), st.pairs("all")))
    print("" if kept else "the store gives other row objects at a second call")
    sys.exit(0 if got == want and kept else 1)
if cmd != "same":
    sys.exit(2)
# s72.py same <home>: as it is, no PIPELINE file, unset keys, no tracker file, broken files, a BOM
with open(env_file, encoding="utf-8") as f:
    text = f.read()


def env_with(tracker, pipeline):
    lines = [x for x in text.splitlines() if not x.startswith(("TRACKER=", "PIPELINE="))]
    lines += [f"TRACKER={tracker}"] if tracker else []
    lines += [f"PIPELINE={pipeline}"] if pipeline else []
    with open(env_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return env_file


apply = os.path.join(home, "apply")
with open(os.path.join(apply, "broken72.json"), "w", encoding="utf-8") as f:
    f.write("{not json")
with open(os.path.join(apply, "pipeline.json"), "rb") as f:
    raw = f.read()
with open(os.path.join(apply, "bom72.json"), "wb") as f:
    f.write(codecs.BOM_UTF8 + raw)
os.makedirs(os.path.join(apply, "folder72"), exist_ok=True)
bad, oks = [], 0
for fault, t, p in (("as it is", "apply/targets.json", "apply/pipeline.json"),
                    ("PIPELINE a folder", "apply/targets.json", "apply/folder72"),
                    ("no PIPELINE file", "apply/targets.json", "apply/none.json"),
                    ("PIPELINE unset", "apply/targets.json", ""),
                    ("no tracker file", "apply/none.json", "apply/pipeline.json"),
                    ("TRACKER unset", "", "apply/pipeline.json"),
                    ("both unset", "", ""),
                    ("broken tracker", "apply/broken72.json", "apply/pipeline.json"),
                    ("broken PIPELINE", "apply/targets.json", "apply/broken72.json"),
                    ("PIPELINE with a BOM", "apply/targets.json", "apply/bom72.json")):
    env_with(t, p)
    for name, (old, new) in readers(first).items():
        one, two = outcome(lambda: old(jsenv.load(env_file))), outcome(lambda: new(jsenv.load(env_file)))
        oks += one[0] == "ok"
        if one != two:  # the kind of each, never the rows
            bad.append(f"{fault} {name}: {one[0] if one[0] == 'ok' else one[:2]} != "
                       f"{two[0] if two[0] == 'ok' else two[:2]}")
env_with("apply/targets.json", "apply/pipeline.json")
for name in ("broken72.json", "bom72.json"):
    os.remove(os.path.join(apply, name))
os.rmdir(os.path.join(apply, "folder72"))
bad += [] if oks >= 20 else [f"only {oks} reads gave a value: the homes are not what the test thinks"]
print("\n".join(bad))
sys.exit(1 if bad else 0)
PYEOF
s72() { "$PY" -I "$T/s72.py" "$@"; }
mkhome "$T/h72o" old
mkhome "$T/h72f" flat
cat >"$T/h72o/apply/pipeline.json" <<'EOF'
{"J1": {"stage": "approved", "steps": [{"name": "Call", "date": "2026-11-20"}]},
 "J2": {"stage": "rejected", "date": "2026-11-21"}, "J3": {"same_as": "J1"}}
EOF
cat >"$T/h72f/apply/pipeline.json" <<'EOF'
{"F1": {"stage": "approved", "steps": [{"name": "Call", "date": "2026-11-20"}]}}
EOF
cp -R "$T/h72o" "$T/h72s"
use "$T/h72s"
track split --apply >"$T/h72s-split.out" 2>&1
check "0.72.0 store: the split home is split (J1 and J2 name their detail files)" \
    dq "$H/apply/targets.json" '[j["id"] for c in R["companies"] for j in c["jobs"] if j.get("details")] == ["J1", "J2"]'
for h72 in h72o h72f h72s; do
    use "$T/$h72"
    check "0.72.0 store ($h72): the export, the folders, the cheat sheet and fetch_jd load as before, faults too" \
        s72 same "$H"
    check "0.72.0 store ($h72): each of the four scripts opens TRACKER and PIPELINE as often as before" s72 opens "$H"
done
use "$H38"
echo "$PASSED passed, $FAILED failed"
[ "$FAILED" -eq 0 ]
