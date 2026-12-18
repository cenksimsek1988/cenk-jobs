"""Dated search scope periods (0.118.0): a recorded job judged by the scope in force on its found date, the found
date's fallback, the period command, the filter's stop reasons for accepted jobs, the title stop by TITLE_STOP, the
fit check's places for an old job; a case each, on made-up homes; run by tests/run.sh.

    python -I tests/scope_cases.py <scripts folder> <empty work folder> <case> [old|new]
"""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fault_cases import DAY, home_of, job, load, oc, ok, script, write  # noqa: E402  (its homes and script runner)
from eval_cases import AD, LEFT, tree  # noqa: E402  (a kept ad text, ungraded <n>'s line, a home's files)
import searchterms  # noqa: E402  (the scripts folder is on the path: offer_cases)

PERIOD = {"until": "2026-11-16", "any_mode_places": ["Rome"]}


def scoped(rows, periods=(PERIOD,), extra="", rules=None):
    """A home whose current scope takes Lisbon alone, with the given earlier periods."""
    home = home_of(rows, extra=extra, rules=rules)
    write(home, "career-records/career.json", {"meta": {"name": "Jane Doe"}, "facts": [], "form_answers": {},
                                                "preferences": {"locations": {"search_scope": {
                                                    "any_mode_places": ["Lisbon"], "periods": list(periods)}}}})
    return home


def refused(home, *args):
    code, out, err = script(home, *args)
    assert code == 1 and "Traceback" not in err, (args, code, out, err)
    return err


# --- a recorded job by the scope of its found date --------
def periods():
    """A job found 2026-11-10 in Rome passes under the period up to 2026-11-16 that took Rome; the same job found
    2026-11-20 is out (the current scope takes Lisbon); one with no date takes its history's earliest date; the daily
    search (no day) reads the current scope alone; a period's not_places and remote regions count on their days."""
    rows = [job("R1", "Backend Developer", "skipped", text=AD, date="2026-11-10"),
            job("R2", "Backend Developer", "skipped", text=AD, date="2026-11-20"),
            job("R3", "Backend Developer", "skipped", text=AD,
                history=[{"date": "2026-11-10", "status": "found", "note": "made up"}])]
    home = scoped([("Acme", row) for row in rows])
    before = tree(home)
    out = ok(home, "evaluate.py", "ungraded", "9").splitlines()
    assert out[1:3] == [LEFT + "1 (place 1)", "sample 2 of 2"] and sorted(out[3:]) == ["R1", "R3"], out
    assert tree(home) == before, "evaluate.py ungraded wrote"
    import collect_postings as cp
    import prefilter
    import trackerlib as tl
    env = oc.env_of(home)
    assert cp.load_places(env) == [] and cp.PLACES == ["lisbon"], cp.PLACES  # the daily search: today's scope
    write(home, "career-records/career.json", {"meta": {"name": "Jane Doe"}, "preferences": {"locations": {
        "search_scope": {"any_mode_places": ["Lisbon"], "remote_regions": ["EU"], "periods": [
            {"until": "2026-11-16", "any_mode_places": ["Italy"], "not_places": ["Milan"]},
            {"until": "2026-10-31", "remote_regions": ["Worldwide"]}]}}}})
    assert cp.load_places(env, "2026-11-10") == ["eu"] and cp.PLACES == ["italy"] and cp.NOT_PLACES == ["milan"]
    assert cp.load_places(env, "2026-10-31") == ["worldwide"] and cp.PLACES == ["lisbon"] and cp.NOT_PLACES == []
    assert cp.load_places(env, "2026-11-17") == ["eu"] and cp.PLACES == ["lisbon"]
    assert tl.scope_of(env) == (["eu"], ["lisbon"]) and tl.scope_of(env, "2026-11-01") == (["eu"], ["italy"])
    texts = {i: "" for i in ("M1", "M2")}
    got = prefilter.stops(env, {"M1": {"location": "Milan, Italy", "found_by": "script:x"},
                                "M2": {"location": "Rome, Italy", "found_by": "script:x"}}, texts,
                          title_stop=False, days={"M1": "2026-11-10", "M2": "2026-11-10"})
    assert got == {"M1": "place"}, got
    assert cp.PLACES == ["lisbon"] and cp.NOT_PLACES == [], "stops ends on an earlier period's places"
    write(home, "career-records/career.json", {"meta": {"name": "Jane Doe"}, "preferences": {"locations": {
        "search_scope": {"any_mode_places": ["Lisbon"], "periods": [{"until": "2026-11-31", "places": ["Rome"]}]}}}})
    note = ("scope periods not read (search_scope period 1: until 2026-11-31 is no date): every job judged by today's "
            "scope -> fix it (career_view.py scope)")
    out = ok(home, "evaluate.py", "ungraded", "9").splitlines()
    assert out[1:4] == [note, LEFT + "3 (place 3)", "sample 0 of 0"], out  # Rome, by today's scope: out
    out = ok(home, "fitbench.py", "filter").splitlines()
    assert out[1] == note and out.count(note) == 1, out
    assert cp.load_places(env) == [] and cp.PLACES == ["lisbon"], "a bad period stops the daily search"
    assert cp.load_places(env, "2026-11-10") == [] and cp.PLACES == ["lisbon"], "a bad period list is read"


# --- the found date's fallback --------
def fallback():
    """trackerlib.found_day: the row's date, else found.date, else the earliest history or steps date, else the sent
    date, else none; fitbench.py filter counts them by source and judges each by the scope of its day."""
    import trackerlib as tl
    assert tl.found_day({"date": "2026-11-10", "found": {"date": "2026-11-01"}}) == ("2026-11-10", "row")
    assert tl.found_day({"date": "", "found": {"date": "2026-11-01"}}) == ("2026-11-01", "found")
    assert tl.found_day({"history": [{"date": "2026-11-12"}, {"date": "2026-11-09"}], "applied": "2026-11-20"}) \
        == ("2026-11-09", "history")
    assert tl.found_day({"steps": [{"date": "2026-11-12"}], "applied": "2026-11-20"}) == ("2026-11-12", "history")
    assert tl.found_day({"history": [{"date": "x"}], "applied": "2026-11-20"}) == ("2026-11-20", "sent")
    assert tl.found_day({"date": "2026-11-31"}) == ("", "none")
    assert tl.found_day({"details": "d.json"}, lambda: {"history": [{"date": "2026-11-08"}]}) == ("2026-11-08",
                                                                                                    "history")
    stamp = "2026-11-16T23:30:00-05:00"  # its day here: the 17th at UTC, the 16th at UTC-5
    for tz, day in (("UTC0", "2026-11-17"), ("EST5", "2026-11-16")):
        res = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                              "import trackerlib as tl; print(tl.found_day({'date': sys.argv[2]}), "
                              "tl.found_day({'history': [{'date': sys.argv[2]}]}))", oc.SCRIPTS, stamp],
                             capture_output=True, text=True, env=dict(os.environ, TZ=tz))
        assert res.stdout.split() == [f"('{day}',", "'row')", f"('{day}',", "'history')"], (tz, res.stdout, res.stderr)
    assert tl.local_day("2026-11-16T08:00:00") == "2026-11-16" and tl.local_day("2026-11-16 x") == "2026-11-16"
    import prefilter

    class Broken:
        def full(self, row):
            raise OSError("made up")
    unread = []
    assert prefilter.found_days(Broken(), {"D1": {"id": "D1"}, "D2": {"id": "D2", "date": "2026-11-10"}}, unread) \
        == {"D1": ("", "none"), "D2": ("2026-11-10", "row")} and unread == ["D1"], unread
    rows = [job("F1", "Backend Developer", "submitted", text=AD, date="2026-11-10"),
            job("F2", "Backend Developer", "submitted", text=AD,
                history=[{"date": "2026-11-11", "status": "found", "note": "made up"}]),
            job("F3", "Backend Developer", "submitted", text=AD, applied="2026-11-12"),
            job("F4", "Backend Developer", "pending", text=AD, location="Lisbon, Portugal")]
    home = scoped([("Acme", row) for row in rows])
    before = tree(home)
    out = ok(home, "fitbench.py", "filter").splitlines()
    assert out[1] == "found date from: row 1, history 1, sent 1, none 1", out
    assert "stops without the title stop: 0" in out, out  # F1 to F3 in Rome under the period; F4 in Lisbon
    assert tree(home) == before, "fitbench.py filter wrote"


# --- the period command --------
def command():
    """career_view.py scope --until <day> --set <key>=<a,b> ...: one fact line, the period written beside the current
    scope (a schema 2 record too); scope lists it; refused, nothing written: the same day again, a day that is no date
    or not before today, a key outside the three, an empty value, --until alone or on another command. A stored
    period that cannot be read is its fault line with "-> fix"."""
    home = home_of([("Acme", job("J1", "Backend Developer", "skipped"))])
    ok(home, "career_view.py", "scope", "--set", "any_mode_places=Lisbon")
    out = ok(home, "career_view.py", "scope", "--until", "2026-11-16", "--set", "any_mode_places=Rome,Milan",
             "remote_regions=EU")
    assert out.splitlines() == ["scope period added: until 2026-11-16, places Rome, Milan; remote regions EU"], out
    out = ok(home, "career_view.py", "scope", "--until", "2026-10-31", "--set", "not_places=Turin")
    assert out.splitlines() == ["scope period added: until 2026-10-31, not places Turin"], out
    scope = load(home, "career-records/career.json")["preferences"]["locations"]["search_scope"]
    assert scope == {"any_mode_places": ["Lisbon"], "periods": [
        {"until": "2026-10-31", "not_places": ["Turin"]},
        {"until": "2026-11-16", "any_mode_places": ["Rome", "Milan"], "remote_regions": ["EU"]}]}, scope
    out = ok(home, "career_view.py", "scope").splitlines()
    assert out[2:] == ["period until 2026-10-31: not_places Turin",
                       "period until 2026-11-16: any_mode_places Rome, Milan; remote_regions EU"], out
    before = tree(home)
    for bad, words in ((("2026-11-16", "any_mode_places=Naples"), "they overlap -> fix: "),
                       (("2026-11-31", "any_mode_places=Naples"), "is no day before today"),
                       ((DAY(0), "any_mode_places=Naples"), "is no day before today"),
                       (("2026-11-01", "places=Naples"), "takes any_mode_places=<a,b> remote_regions=<a,b>"),
                       (("2026-11-01", "any_mode_places="), "any_mode_places is empty")):
        assert words in refused(home, "career_view.py", "scope", "--until", bad[0], "--set", bad[1]), (bad, words)
    assert "--until goes with scope --set" in refused(home, "career_view.py", "scope", "--until", "2026-11-01")
    assert "--until goes with scope --set" in refused(home, "career_view.py", "cvs", "--until", "2026-11-01")
    assert tree(home) == before, "a refused period was written"
    record = load(home, "career-records/career.json")
    record["preferences"]["locations"]["search_scope"]["periods"].append({"until": "2026-11-16"})
    write(home, "career-records/career.json", record)
    out = ok(home, "career_view.py", "scope").splitlines()
    assert out[-1] == ("search_scope period 3: until 2026-11-16 is period 2's too: they overlap -> fix: one period "
                       "a last day, the other's places merged in"), out
    shutil.rmtree(home)
    home = home_of([("Acme", job("J1", "Backend Developer", "skipped"))])
    write(home, "career-records/career.json", {"meta": {"schema": 2}, "preferences": {"locations": {
        "search_scope": {"remote_regions": ["EU"]}}}})
    out = ok(home, "career_view.py", "scope", "--until", "2026-11-16", "--set", "any_mode_places=Rome")
    assert out.strip() == "scope period added: until 2026-11-16, places Rome", out
    assert load(home, "career-records/career.json")["preferences"]["locations"]["search_scope"]["periods"] == [
        {"until": "2026-11-16", "any_mode_places": ["Rome"]}]


# --- the filter's stop reasons for accepted jobs --------
def reasons():
    """fitbench.py filter, accepted jobs only: the place unclear stops by place_verdict's branch, the employer stops
    by what excludes the employer (a check's category, the person's decision; never its name), and those dated after
    the job was sent; counts only."""
    remote = AD + " The role is fully remote."
    rows = [("Acme", job("A1", "Backend Developer", "submitted", text=AD, location="")),
            ("Acme", job("A2", "Backend Developer", "submitted", text=remote, location="")),
            ("Acme", job("A3", "Backend Developer", "submitted", text=AD, location="Hybrid")),
            ("Beta Ltd", job("A4", "Backend Developer", "submitted", text=AD)),
            ("Gamma", job("A5", "Backend Developer", "submitted", text=AD)),
            ("Acme", job("A6", "Backend Developer", "submitted", text=AD, location=""))]  # no step: not accepted
    home = home_of(rows, extra="PLACES=Rome, Italy\nEMPLOYER_RULES=apply/employer-rules.json\n")
    write(home, "apply/employer-rules.json", {"categories": {"defence": {"action": "exclude",
                                                                          "indirect": "exclude"}}})
    ok(home, "employer.py", "decide", "Beta Ltd", "exclude", "defence")
    ok(home, "employer.py", "record", "Gamma", "defence", "flagged", "level=direct", "fact=Makes made-up arms",
       "source=https://example.com/gamma")
    for pid in ("A1", "A2", "A3", "A4", "A5"):
        ok(home, "track.py", "step", pid, "add", "name=Screening call", f"date={DAY(50)}")
    before = tree(home)
    out = ok(home, "fitbench.py", "filter").splitlines()
    assert "accepted stops without the title stop: 5 (employer 2, place unclear 3); with it: 5 (employer 2, place " \
           "unclear 3)" in out, out
    assert "accepted place unclear by: office with no place named 1, no place named 1, remote without region 1" \
        in out, out
    assert "accepted employer stop by: your decision (defence) 1, defence 1" in out \
        or "accepted employer stop by: defence 1, your decision (defence) 1" in out, out
    assert "employer check dated after the job was sent: 2" in out, out
    assert not any("Beta" in line or "Gamma" in line for line in out), out
    assert tree(home) == before, "fitbench.py filter wrote"


# --- the title stop in the daily path, by TITLE_STOP --------
def title():
    """evaluate.py ungraded <n> stops on a title the title rules drop (TITLE_STOP on by default and with on);
    TITLE_STOP=off keeps it in the sample; another value is one line and exit 1."""
    rows = [job("T1", "Backend Developer", "skipped", text=AD), job("T2", "Sales Manager", "skipped", text=AD)]
    for extra, left, sample in (("", "1 (title 1)", ["T1"]), ("TITLE_STOP=on\n", "1 (title 1)", ["T1"]),
                                ("TITLE_STOP=off\n", "0", ["T1", "T2"])):
        home = home_of([("Acme", row) for row in rows], extra=extra, rules={"no": searchterms.pattern("sales")})
        out = ok(home, "evaluate.py", "ungraded", "9").splitlines()
        assert out[1:3] == [LEFT + left, f"sample {len(sample)} of {len(sample)}"] and sorted(out[3:]) == sample, \
            (extra, out)
        shutil.rmtree(home)
    home = home_of([("Acme", row) for row in rows], extra="TITLE_STOP=maybe\n")
    assert "TITLE_STOP in " in refused(home, "evaluate.py", "ungraded", "9")
    out = ok(home, "choices.py", "set", "TITLE_STOP=off")
    assert "TITLE_STOP=off" in oc.read(home, "job-search.env").splitlines(), out


# --- the fit check's places for an old job --------
def brief():
    """A list run's job found under an earlier period carries that day's places as its scope (workflow_args.py
    dated_scopes); a job found under the current scope gets none; the workflow's hires_in rule takes a job's own
    scope by its id, the fit prompts name it only on a run that has one."""
    import contextlib
    import io
    import choices
    import jobstore
    import workflow_args
    rows = [job("J1", "Backend Developer", "skipped", date="2026-11-10"),
            job("J2", "Backend Developer", "skipped", date="2026-11-20"),
            job("J3", "Backend Developer", "skipped", history=[{"date": "2026-11-01", "status": "found"}]),
            job("J4", "Backend Developer", "skipped")]
    home = scoped([("Acme", row) for row in rows])
    env = oc.env_of(home)
    # A posting's own date is the board's: J1's is today's, J5's (not in the tracker) lies in the period.
    found = [{"name": "Acme", "jobs": [{"id": "J1", "date": DAY(0)}, {"id": "J2"}, {"id": "J3"}, {"id": "J4"},
                                       {"id": "J5", "date": "2026-11-01"}]}]
    got = workflow_args.dated_scopes(env, found, jobstore.open(env))
    assert set(got) == {"J1", "J3"} and "rome" in got["J1"]["places"] and "lisbon" not in got["J1"]["places"], got
    assert found[0]["jobs"][0]["scope"] == got["J1"] and "scope" not in found[0]["jobs"][1], found
    assert "scope" not in found[0]["jobs"][4], "a posting the tracker lacks is dated by the board"
    assert choices.place_scope(env)["places"][0] == "lisbon" and choices.place_scope(env, "2026-11-10") == got["J1"]
    record = load(home, "career-records/career.json")
    record["preferences"]["locations"]["search_scope"]["periods"].append({"until": "2026-11-16"})
    write(home, "career-records/career.json", record)
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        assert workflow_args.dated_scopes(env, found, jobstore.open(env)) == {}
    assert said.getvalue().startswith("scope periods not read (search_scope period 2: until 2026-11-16 is period "
                                      "1's too: they overlap): every job judged by today's scope"), said.getvalue()
    record["preferences"]["locations"]["search_scope"]["periods"].pop()
    write(home, "career-records/career.json", record)
    node = shutil.which("node")
    if not node:
        print("SKIP the workflow's hires_in rule by a job's own scope: no node")
        return
    js = os.path.join(oc.WORK, "hires.js")
    fit = dict(choices.fit_settings(env), scope={"places": ["lisbon"], "regions": [], "not_places": []})
    with open(js, "w", encoding="utf-8") as fh:
        fh.write("""const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8')
const part = src.slice(src.indexOf('const SOFT = '), src.indexOf('const CHANNEL_NOTES'))
const fit = JSON.parse(process.argv[3])
for (const scopes of [undefined, {J1: {places: ['italy'], regions: [], not_places: []}}]) {
  const [gradeOf, SCOPED] = new Function('A', part + '; return [gradeOf, SCOPED]')(
    { applyFits: 'normal', longShots: 0, fit, scopes })
  const job = { id: 'J1', action: 'apply', gaps: [], requirements: [], hires_in: ['Italy'], read: 'full' }
  console.log(gradeOf(job).join(' | ') + ' | ' + (SCOPED ? 'named' : 'none'))
}
""")
    res = subprocess.run([node, js, os.path.join(oc.SCRIPTS, "..", "workflows", "screen-and-prepare.js"),
                          json.dumps(fit)], capture_output=True, text=True, encoding="utf-8")
    assert res.stdout.splitlines() == [" | a hard gap: hires only in Italy, outside the person's places | none",
                                       "high |  | named"], (res.stdout, res.stderr)


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    globals()[oc.CASE]()
