"""The fitscore gate in the search's fit step (0.119.2): workflow_args.py marks a posting fitscore.py puts in skip with
every must row named, the workflow sends it to no stage and returns it as a drop, track.py sync records it skipped;
FITSCORE_GATE off (the default) changes nothing. On made-up homes (Jane Doe's bench of 0.119.0); run by tests/run.sh.

    python -I tests/gate_cases.py <scripts folder> <empty work folder> <case> [old|new]

cases: args, run, value, faults.
"""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eval_cases as ec  # noqa: E402  (the bench of 0.119.0: Jane Doe's record and twelve ads)
from fault_cases import DAY, oc, ok, script, write  # noqa: E402  (its homes and script runner)

GATED = {"R1", "R2", "R4"}  # fully named skips (Go, React and iOS titles the record lacks), as 0.119.0's gate case
LINE = "left out by the fitscore gate (FITSCORE_GATE=on): 3 of 18 new postings"
PAGES = "CVS_DIR=CVs\nCV_VERSIONS_DIR=CVs/versions\nLETTER_BODIES_DIR=apply/letters\nLETTERS_DIR=apply/letters\n"


def home_of():
    """bench4's ungraded home, with R4's ad plus one must row not fully named (G1-G4: the gate never skips them), a
    Go posting with no kept text (N1) and a link the person sent with R1's ad (P9); a CV version, and a search file of
    a collector (cascade: true): R4 alone at Globex, the rest at Acme."""
    r4 = next(ad for job_id, _, _, ad, _ in ec.BENCH4 if job_id == "R4")
    r1 = next(ad for job_id, _, _, ad, _ in ec.BENCH4 if job_id == "R1")
    git = next(line for line in r4.splitlines(keepends=True) if "Git" in line)
    extra = [(i, "iOS Developer", r4.replace(git, git + git[:2] + line + "\n"))
             for i, line in ec.NOT_FULLY_NAMED.items()]
    home = ec.bench4(ungraded=True, extra=extra + [("N1", "Senior Go Engineer", ""), ("P9", "Senior Go Engineer", r1)])
    with open(os.path.join(home, "job-search.env"), "a", encoding="utf-8") as fh:
        fh.write(PAGES)
    write(home, "CVs/versions/1 Backend.json", {"name": "Jane Doe", "use": "backend roles"})
    write(home, "CVs/Jane-Doe-CV-Backend.pdf", "%PDF-1.4 made up\n")
    titles = {job_id: title for job_id, title, _, _, _ in ec.BENCH4}
    titles.update({i: "iOS Developer" for i in ec.NOT_FULLY_NAMED}, N1="Senior Go Engineer", P9="Senior Go Engineer")
    posting = lambda i: {"id": i, "title": titles[i], "date": DAY(1), "location": "Rome, Italy",  # noqa: E731
                         **({"person": True} if i == "P9" else {})}
    write(home, "run/search.json", {"cascade": True, "companies": [
        {"name": "Acme", "jobs": [posting(i) for i in titles if i != "R4"]},
        {"name": "Globex", "jobs": [posting("R4")]}]})
    return home


def gate(home, value):
    """FITSCORE_GATE=<value> in the home's env, one line."""
    path = os.path.join(home, "job-search.env")
    with open(path, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if not ln.startswith("FITSCORE_GATE=")]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines + [f"FITSCORE_GATE={value}"]) + "\n")


def built(home):
    """workflow_args.py's daily run on the home's search file: (what it printed, {file in run/: its bytes})."""
    out = ok(home, "workflow_args.py", "--search", os.path.join(home, "run", "search.json"), "--script",
             os.path.join(home, "run", "run.js"), "--tag", "g1192")
    files = {}
    for folder, _, names in os.walk(os.path.join(home, "run")):
        for name in names:
            with open(os.path.join(folder, name), "rb") as fh:
                files[os.path.relpath(os.path.join(folder, name), os.path.join(home, "run"))] = fh.read()
    return out, files


def marks(args):
    return {p["id"]: p["gate"] for p in args["cascade"]["postings"] if "gate" in p}


def args():
    """Off (unset, then off): no line, no mark. On: R1, R2 and R4 marked gate, each its reason and gaps in 87
    characters; never U1 (unknown), N1 (no kept text), G1-G4 (not fully named) nor P9 (the person's link); the args
    the same with the marks taken away, and every other file byte for byte (jobs files, rules, record parts)."""
    home = home_of()
    out, before = built(home)
    assert "fitscore gate" not in out and not marks(json.loads(before["args.json"])), out
    gate(home, "off")
    out, off = built(home)
    assert off == before and "fitscore gate" not in out, out
    gate(home, "on")
    out, on = built(home)
    assert LINE in out.splitlines(), out
    got, plain = json.loads(on["args.json"]), json.loads(off["args.json"])
    assert len(got["cascade"]["postings"]) == 18, len(got["cascade"]["postings"])
    gated = marks(got)
    assert set(gated) == GATED, gated
    assert gated["R4"].startswith("the title asks Mobil Uygulama") and all(len(w) <= 87 for w in gated.values()), gated
    assert "stack: " in gated["R1"], gated
    for p in got["cascade"]["postings"]:
        p.pop("gate", None)
    assert got == plain, "the args differ in more than the gate's marks"
    others = {k for k in on if k not in ("args.json", "run.js")}
    assert others == {k for k in off if k not in ("args.json", "run.js")} and len(others) > 6, sorted(others)
    assert all(on[k] == off[k] for k in others), [k for k in others if on[k] != off[k]]
    assert b'"gate":' in on["run.js"] and b'"gate":' not in off["run.js"]


HARNESS = r"""const fs = require('fs')
const [file, argsFile, outFile] = process.argv.slice(2)
const ARGS = JSON.parse(fs.readFileSync(argsFile, 'utf8'))
const pipeline = async (items, ...stages) => {
  const out = []
  for (let i = 0; i < items.length; i++) {
    let r = items[i]
    for (const stage of stages) r = await stage(r, items[i], i)
    out.push(r)
  }
  return out
}
const parallel = async thunks => { const out = []; for (const t of thunks) out.push(await t()); return out }
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const main = async () => {
  const calls = [], journal = []
  const body = fs.readFileSync(file, 'utf8').replace('export const meta', 'const meta')
  const agent = async (prompt, opts) => {
    const label = String(opts.label), kind = label.split(':')[0]
    calls.push({ label, prompt })
    let answer = null
    if (kind === 'fit-cheap') {
      const part = (prompt.split('POSTINGS (id | title | location lines):\n')[1] || '').split('\nRETURN')[0]
      answer = { jobs: part.split('\n').filter(Boolean).map(l => ({ id: l.split(' | ')[0], place: 'in', title: 'go',
        why: 'fits' })) }
    } else if (kind === 'fit-req') {
      answer = { jobs: prompt.split('\n').filter(l => l.startsWith('### ')).map(l => ({ id: l.slice(4).split(' | ')[0],
        verdict: 'go', gaps: [], must_haves: [] })) }
    } else if (kind === 'prep-fit') {
      answer = { company: label.slice(9), jobs: [] }
    }
    if (kind === 'fit-cheap' || kind === 'fit-req') {
      const agentId = 'a' + calls.length
      journal.push({ type: 'started', agentId, label }, { type: 'result', agentId, result: answer })
    }
    return answer
  }
  const result = await new AsyncFunction('args', 'agent', 'pipeline', 'parallel', body)({ ...ARGS, apply: 'list' },
    agent, pipeline, parallel)
  fs.writeFileSync(outFile, JSON.stringify({ calls, result, journal }))
}
main().catch(e => { console.error(String((e && e.stack) || e)); process.exit(1) })
"""


def workflow(home, name):
    """The workflow on the home's args.json with a stub agent (no model): {calls, result, journal}."""
    js, out = os.path.join(oc.WORK, "gate.js"), os.path.join(oc.WORK, name + ".json")
    with open(js, "w", encoding="utf-8") as fh:
        fh.write(HARNESS)
    res = subprocess.run([shutil.which("node"), js, os.path.join(oc.SCRIPTS, "..", "workflows",
                                                                 "screen-and-prepare.js"),
                          os.path.join(home, "run", "args.json"), out], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    assert res.returncode == 0, res.stderr[-1500:]
    with open(out, encoding="utf-8") as fh:
        return json.load(fh)


def asked(run, kind):
    """The posting ids a stage's prompts name, and the prompts."""
    prompts = [c["prompt"] for c in run["calls"] if c["label"].startswith(kind + ":")]
    if kind == "fit-cheap":
        part = [p.split("POSTINGS (id | title | location lines):\n")[1].split("\nRETURN")[0] for p in prompts]
        return [ln.split(" | ")[0] for x in part for ln in x.splitlines() if ln], prompts
    return [ln[4:].split(" | ")[0] for p in prompts for ln in p.splitlines() if ln.startswith("### ")], prompts


def run():
    """The workflow with a stub agent: off, every posting but the person's link in the sift and the requirements
    check, no drop; on, R1, R2 and R4 in neither, the sift's prompt that of off with their lines taken away, Globex
    (R4 alone) no fit check, Acme's names only its chosen jobs, and the three are drops of stage gate with their
    marks. track.py sync --result records each skipped, fit-hard, "fit: a hard gap: <mark> (fitscore gate)"; the
    others stay found."""
    if not shutil.which("node"):
        print("SKIP the workflow with the gate's marks: no node")
        return
    home = home_of()
    gate(home, "off")
    built(home)
    off = workflow(home, "off")
    gate(home, "on")
    _, on = built(home)
    gated = marks(json.loads(on["args.json"]))
    now = workflow(home, "on")
    sift_off, (sift_on, prompts_on) = asked(off, "fit-cheap")[0], asked(now, "fit-cheap")
    assert "P9" not in sift_off and GATED <= set(sift_off) and len(sift_off) == 17, sift_off
    assert sift_on == [i for i in sift_off if i not in GATED], sift_on
    prompt_off = asked(off, "fit-cheap")[1][0]
    assert prompts_on == ["".join(ln for ln in prompt_off.splitlines(keepends=True)
                                  if ln.split(" | ")[0] not in GATED)], prompts_on
    assert not GATED & set(asked(now, "fit-req")[0]) and GATED <= set(asked(off, "fit-req")[0])
    fits = {c["label"]: c["prompt"] for c in now["calls"] if c["label"].startswith("prep-fit:")}
    assert set(fits) == {"prep-fit:Acme"}, sorted(fits)
    only = fits["prep-fit:Acme"].split("ONLY THESE JOBS of the jobs file")[1].split(";")[0]
    assert "U1" in only and "P9" in only and not any(i in only for i in GATED), only
    counts = lambda r: next(x for x in r["result"] if x.get("counts") is True)["cascade"]  # noqa: E731
    assert counts(off)["drops"] == {}, counts(off)["drops"]
    want = {i: {"stage": "gate", "reason": "fitscore gate", "why": gated[i]} for i in GATED}
    assert counts(now)["drops"] == want, counts(now)["drops"]
    assert counts(now)["b-model"]["in"] == 14, counts(now)["b-model"]
    journal, result = os.path.join(oc.WORK, "journal.jsonl"), os.path.join(oc.WORK, "result.json")
    with open(journal, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in now["journal"]))
    with open(result, "w", encoding="utf-8") as fh:
        json.dump(now["result"], fh)
    out = ok(home, "track.py", "sync", journal, "--result", result)
    counted = "cheap fit stages: 3 jobs skipped (a place, a title, a requirement or the fitscore gate)"
    assert counted in out.splitlines(), out
    jobs = oc.rows(home)
    note = lambda j: j.get("note") or j.get("outcome") or ""  # noqa: E731 (the {companies} tracker: outcome)
    for i in GATED:
        assert jobs[i]["status"] == "skipped" and jobs[i].get("reason") == "fit-hard", jobs[i]
        assert note(jobs[i]) == f"fit: a hard gap: {gated[i]} (fitscore gate)", note(jobs[i])
    assert all(j["status"] == "found" for i, j in jobs.items() if i not in GATED), jobs


def value():
    """FITSCORE_GATE not off or on: one line, exit 1, before any file of the run is written."""
    home = home_of()
    gate(home, "maybe")
    code, out, err = script(home, "workflow_args.py", "--search", os.path.join(home, "run", "search.json"))
    assert code == 1 and "Traceback" not in err and len(err.strip().splitlines()) == 1, (code, out, err)
    assert "FITSCORE_GATE" in err and "is one of off, on" in err, err
    assert sorted(os.listdir(os.path.join(home, "run"))) == ["search.json"], os.listdir(os.path.join(home, "run"))


def faults():
    """With the gate on: an id listed twice (R1, also at Globex) is judged once, each copy marked; a posting whose
    check raises (R4's ad, a parse fault made up here) stays, with one stderr line, and the others are marked; an
    ad text that cannot be read (R2's, a folder) stays and the run goes on; a master record the gate cannot read
    (a bullet's domain a number) ends the run in one line before any file of the run is written."""
    import contextlib
    import io
    import fitparse
    import jobstore
    import workflow_args
    home = home_of()
    gate(home, "on")
    os.environ["CENK_HOME"] = os.path.join(home, "cenk")
    env = oc.env_of(home)
    search = json.loads(oc.read(home, "run", "search.json"))
    titles = {j["id"]: j["title"] for c in search["companies"] for j in c["jobs"]}
    postings = [{"id": i, "company": c, "title": titles[i]}
                for i, c in (("R1", "Acme"), ("R1", "Globex"), ("R2", "Acme"), ("R4", "Globex"), ("U1", "Acme"))]
    parse, seen = fitparse.parse, []

    def broken(text, title=""):
        seen.append(title)
        if "Swift" in text:
            raise ValueError("a made-up fault")
        return parse(text, title)
    fitparse.parse, err = broken, io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            line = workflow_args.gate(env, jobstore.open(env), postings)
    finally:
        fitparse.parse = parse
    assert err.getvalue() == "R4: kept, not gated (ValueError)\n", err.getvalue()
    assert line == "left out by the fitscore gate (FITSCORE_GATE=on): 3 of 5 new postings", line
    assert [bool(p.get("gate")) for p in postings] == [True, True, True, False, False], postings
    assert postings[0]["gate"] == postings[1]["gate"] and seen.count(titles["R1"]) <= 2, (postings, seen)
    folder = os.path.join(home, "apply", "postings", "R2.md")
    os.remove(folder)
    os.makedirs(folder)
    out, files = built(home)
    assert "left out by the fitscore gate (FITSCORE_GATE=on): 2 of 18 new postings" in out.splitlines(), out
    assert set(marks(json.loads(files["args.json"]))) == {"R1", "R4"}, marks(json.loads(files["args.json"]))
    record = json.loads(oc.read(home, "career-records", "career.json"))
    record["experience"][0]["bullets"][0]["domain"] = 5
    write(home, "career-records/career.json", record)
    write(home, "run2/search.json", search)
    code, out, err = script(home, "workflow_args.py", "--search", os.path.join(home, "run2", "search.json"))
    assert code == 1 and "Traceback" not in err and len(err.strip().splitlines()) == 1, (code, out, err)
    assert err.startswith("the master record: not read for the fitscore gate (TypeError)"), err
    assert os.listdir(os.path.join(home, "run2")) == ["search.json"], os.listdir(os.path.join(home, "run2"))
    gate(home, "off")
    ok(home, "workflow_args.py", "--search", os.path.join(home, "run2", "search.json"))


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    globals()[oc.CASE]()
