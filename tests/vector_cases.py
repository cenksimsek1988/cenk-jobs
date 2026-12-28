"""The vector gate (vectors.py, 0.125.0): titles and ads left out by meaning, against what was read before. On made-up
homes (Jane Doe's of gate_cases.py) with a stand-in for the model (words as vectors), so no model and no onnxruntime;
run by tests/run.sh.

    python -I tests/vector_cases.py <scripts folder> <empty work folder> <case> [old|new]

cases: value, nomodel, words, titles, ads, search, run, commands.
"""
import contextlib
import io
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_cases as gc  # noqa: E402  (the search's made-up run and the workflow with no model)
from fault_cases import oc, ok, script, write  # noqa: E402

OPEN = [f"{level} {lang} {kind}" for level in ("Senior", "Lead", "Staff") for lang in ("Rust", "Backend", "Platform", "API")
        for kind in ("Engineer", "Developer", "Architect", "Team Lead")]
DROP = [f"{area} {kind}" for area in ("Regional", "Key", "Junior", "Field", "Partner", "Brand") for kind in
        ("Sales Manager", "Account Executive", "Marketing Specialist", "Recruiter", "Sales Representative",
         "Marketing Manager", "Sales Director", "Account Manager")]


class Words:
    """Each word its own axis: texts sharing words are near, the rest far."""

    def __init__(self):
        import numpy
        self.np, self.axis = numpy, {}

    def __call__(self, texts):
        out = self.np.zeros((len(texts), 600), self.np.float32)
        for i, text in enumerate(texts):
            for word in text.lower().replace(":", " ").split():
                out[i, self.axis.setdefault(word, len(self.axis))] = 1
        return out / self.np.maximum(self.np.linalg.norm(out, axis=1, keepdims=True), 1e-9)

    def keep(self):
        pass


def setting(home, **values):
    path = os.path.join(home, "job-search.env")
    with open(path, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.split("=")[0] not in values]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines + [f"{k}={v}" for k, v in values.items()]) + "\n")


def env_of(home):
    os.environ["CENK_HOME"] = os.path.join(home, "cenk")
    return oc.env_of(home)


def verdicts(home, titles=((OPEN, "open"), (DROP, "drop"))):
    write(home, "apply/title-verdicts.jsonl", "".join(
        json.dumps({"title": t, "verdict": v, "by": "seed", "date": "2026-12-01"}) + "\n" for ts, v in titles for t in ts))


class Store:
    """Jobs with their kept fit checks, as jobstore gives them."""
    layout = "new"

    def __init__(self, jobs=()):
        self.rows = [dict(row, prep=prep) for row, prep in jobs]

    def jobs(self, scope="live"):
        return self.rows

    def held_prep(self, row, quiet=False):
        return row["prep"]


def fits(n, action, grade, lines, boss):
    """n jobs of n employers with the same lines [(text, level)]; a skip names one stack gap."""
    return [({"id": f"{boss}{i}", "employer": f"{boss} {i}", "title": f"{boss} role"},
             {"action": action, "grade": grade, "gaps": [] if action == "apply" else [{"kind": "stack", "what": lines[0][0]}],
              "requirements": [{"text": t, "level": lv, "place": "must"} for t, lv in lines]}) for i in range(n)]


HELD = [("Strong Rust knowledge", "hands_on"), ("Database design", "hands_on"), ("Kafka streams", "absent")]
LACKED = [("Certified welding inspector", "absent"), ("Ten years underwater welding", "absent"),
          ("Offshore diving licence", "absent")]


def value():
    """VECTOR_GATE not off or on, VECTOR_PROBE not 0 to 50: one line, exit 1, before any file of the run."""
    for key, bad, said in (("VECTOR_GATE", "maybe", "is one of off, on"), ("VECTOR_PROBE", "80", "a percent from 0 to 50")):
        home = gc.home_of()
        setting(home, VECTOR_GATE="on")
        setting(home, **{key: bad})
        code, out, err = script(home, "workflow_args.py", "--search", os.path.join(home, "run", "search.json"))
        assert code == 1 and "Traceback" not in err and len(err.strip().splitlines()) == 1, (code, out, err)
        assert key in err and said in err, err
        assert sorted(os.listdir(os.path.join(home, "run"))) == ["search.json"]


def nomodel():
    """On with no model on the computer: one line, and the args of off, byte for byte."""
    home = gc.home_of()
    _, off = gc.built(home)
    setting(home, VECTOR_GATE="on", VECTOR_MODEL_DIR=os.path.join(home, "nowhere").replace("\\", "/"))
    out, on = gc.built(home)
    assert [ln for ln in out.splitlines() if ln.startswith("the vector gate's ads part is off this run: ")], out
    assert {k: v for k, v in on.items()} == off, "the args differ with the gate unable to run"
    code, out, err = script(home, "vectors.py", "bench")
    assert code == 1 and err.startswith("the vector gate cannot run: ") and len(err.strip().splitlines()) == 1, err


def words():
    """The model's word cutter: accents and case dropped, marks alone, the longest known part first, [UNK] else."""
    import vectors
    path = os.path.join(oc.WORK, "tokenizer.json")
    known = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "senior", "terra", "##form", "c", "#", "gelistirici", ",", "gross"]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"model": {"vocab": {w: i for i, w in enumerate(known)}}}, fh)
    cut = vectors.Words(path)
    say = lambda text: [known[i] for i in cut.ids(text)[1:-1]]  # noqa: E731
    assert say("Senior Terraform, C#") == ["senior", "terra", "##form", ",", "c", "#"], say("Senior Terraform, C#")
    assert say("Geli\u015ftirici zebra") == ["gelistirici", "[UNK]"], say("Geli\u015ftirici zebra")
    assert len(cut.ids("senior " * 500)) == vectors.MAX_TOKENS


def titles():
    """A title near those left out is out, one near those opened or near none goes on; too few examples: off."""
    import vectors
    home = gc.home_of()
    env = env_of(home)
    got = None
    with contextlib.suppress(vectors.Off):
        got = vectors.Judge(env, Store(), Words())
    assert got and got.title_off.startswith("0 read titles"), got and got.title_off
    verdicts(home)
    got = vectors.Judge(env, Store(), Words())
    assert not got.title_off and got.ad_off, (got.title_off, got.ad_off)
    out = got.titles_out(["Global Sales Manager", "Principal Rust Engineer", "Zahnarzt", "Senior Backend Engineer"])
    assert set(out) == {"Global Sales Manager"} and "Sales Manager" in out["Global Sales Manager"][1], out
    kept = (got.title_own[got.dropped == 0] <= got.title_limit).mean()
    assert kept >= vectors.TITLE_KEEP, kept
    got.langs, got.work = {"Java": [r"\bjava\b", "i"], "Rust": [r"\bRust\b", ""]}, {"Java"}  # 0.126.0
    out = got.titles_out(["Global Sales Manager", "Java Sales Manager"])
    assert set(out) == {"Global Sales Manager"}, out  # one that names a work language is never left out by meaning
    assert vectors.learn_titles(env, ["Pastry Chef", "pastry  chef", "Key Recruiter"], "drop", "sift") == 1
    assert vectors.learn_titles(env, ["Pastry Chef"], "open", "seed") == 1  # the later word wins
    assert vectors.learn_titles(env, ["Pastry Chef"], "drop", "sift") == 0  # the sift never changes a word there
    held = {t: d for t, d in zip(vectors.Judge(env, Store(), Words()).titles, vectors.Judge(env, Store(), Words()).dropped)}
    assert held["Pastry Chef"] == 0, held["Pastry Chef"]


def ads():
    """An ad of lines the person lacked is out; one of held lines, of a line missing in ads worth applying to, or of
    fewer than three lines goes on; no kept high or normal fit passes the limit; too few of them: off."""
    import vectors
    env = env_of(gc.home_of())
    jobs = fits(60, "apply", "high", HELD, "Good") + fits(120, "skip", "", LACKED, "Bad")
    got = vectors.Judge(env, Store(jobs), Words())
    assert not got.ad_off, got.ad_off
    ad = lambda lines: "# Ad\n\nRequirements:\n" + "".join(f"- {t}\n" for t in lines)  # noqa: E731
    out = got.ad_out(ad(["Certified welding inspector", "Underwater welding, ten years", "Offshore diving licence"]))
    assert out and "elding" in out[1][0][1], out
    assert got.ad_out(ad(["Strong Rust knowledge", "Database design", "Kafka streams"])) is None
    assert got.ad_out(ad(["Certified welding inspector"])) is None
    assert not any(s > got.ad_limit for s, v in zip(got.ad_own, got.ad_verdict) if v == "good")
    few = vectors.Judge(env, Store(fits(10, "apply", "high", HELD, "Good") + jobs[60:]), Words())
    assert few.ad_off.startswith("10 kept fits graded high or normal (50 needed)"), few.ad_off


def search():
    """collect_postings.title_stop: gate off, the title rules' word; on, a topic word no longer decides, the sure keys
    still do, a title near those left out is out and logged once; a probed job goes on and is logged as one."""
    import collect_postings as cp
    import vectors
    home = gc.home_of()
    env = env_of(home)
    rules = {"low": cp.TitleRule("junior"), "no": cp.TitleRule("accounting|sales")}
    ask = lambda t, job: cp.title_stop(t, rules, False, job)  # noqa: E731
    assert ask("Senior Platform Engineer, Accounting", "J1") == "a word you drop"
    verdicts(home)
    setting(home, VECTOR_GATE="on", VECTOR_PROBE="0")
    env = env_of(home)
    cp.VECTORS[0] = vectors.Judge(env, Store(), Words())
    try:
        assert ask("Senior Platform Engineer, Accounting", "J1") == ""
        assert ask("Junior Rust Engineer", "J2") == "level too low"
        assert ask("Global Sales Manager", "J3") == cp.NEAR_LEFT
        assert cp.title_stop("Global Sales Director", rules, False, "J4", log=False) == cp.NEAR_LEFT
        assert ask("Global Sales Manager", "J5") == cp.NEAR_LEFT
        cp.VECTORS[0].close(write=False)
        assert not os.path.exists(vectors.drops_file(env)), "a run that records nothing wrote a drop"
        assert ask("Global Sales Manager", "J3") == cp.NEAR_LEFT
        cp.VECTORS[0].close()
        assert ask("Global Sales Manager", "J3") == cp.NEAR_LEFT
        cp.VECTORS[0].close()
        rows = vectors.lines_of(vectors.drops_file(env))
        assert [(r["id"], r["part"], r["probe"]) for r in rows] == [("J3", "title", False)], rows
        setting(home, VECTOR_PROBE="50")
        cp.VECTORS[0].env = env = env_of(home)
        some = [f"Q{i}" for i in range(200)]
        went = [i for i in some if not ask("Global Sales Manager", i)]
        assert went == [i for i in some if vectors.probed(env, i)] and 60 < len(went) < 140, len(went)
    finally:
        cp.VECTORS[0] = None


def run():
    """The ads part on a run: the marks with gate_by, the report's line; the workflow drops them as "vector gate";
    the sync records them skipped, fit-hard, "(vector gate)", and learns the titles its sift left out."""
    import jobstore
    import vectors
    import workflow_args
    home = gc.home_of()
    setting(home, VECTOR_GATE="on", VECTOR_PROBE="0")
    env = env_of(home)
    _, files = gc.built(home)
    args = json.loads(files["args.json"])

    class Fixed:
        def ad_out(self, text, title=""):
            return (0.9, [(0.9, "Swift and UIKit", "iOS")]) if "Swift" in text else None

        def note(self, *_):
            return True

        def close(self):
            pass
    real, vectors.judge = vectors.judge, lambda *_: Fixed()
    try:
        line = workflow_args.vector_gate(env, jobstore.open(env), args["cascade"]["postings"])
    finally:
        vectors.judge = real
    marked = {p["id"]: p["gate"] for p in args["cascade"]["postings"] if p.get("gate_by") == "vector gate"}
    assert "R4" in marked and marked["R4"] == "lines like ones you lack: Swift and UIKit" and "P9" not in marked, marked
    assert line == f"left out by the vector gate (VECTOR_GATE=on): {len(marked)} of 18 new postings", line
    if not shutil.which("node"):
        print("SKIP the workflow with the vector gate's marks: no node")
        return
    write(home, "run/args.json", args)
    now = gc.workflow(home, "vector")
    part = next(x for x in now["result"] if x.get("counts") is True)["cascade"]
    assert part["drops"]["R4"] == {"stage": "gate", "reason": "vector gate", "why": marked["R4"]}, part["drops"]
    part["drops"]["U1"] = {"stage": "c-model", "reason": "title", "why": "another kind of role"}
    journal, result = os.path.join(oc.WORK, "journal.jsonl"), os.path.join(oc.WORK, "result.json")
    with open(journal, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in now["journal"]))
    with open(result, "w", encoding="utf-8") as fh:
        json.dump(now["result"], fh)
    ok(home, "track.py", "sync", journal, "--result", result)
    job = oc.rows(home)["R4"]
    assert job["status"] == "skipped" and job.get("reason") == "fit-hard", job
    assert (job.get("note") or job.get("outcome")) == f"fit: a hard gap: {marked['R4']} (vector gate)", job
    learned = vectors.lines_of(vectors.verdicts_file(env))
    assert [r["verdict"] for r in learned].count("drop") == 1 and {r["by"] for r in learned} == {"sift"}, learned
    opened = {r["title"] for r in learned if r["verdict"] == "open"}
    assert len(opened) > 3 and oc.rows(home)["U1"]["title"] not in opened, learned


def commands():
    """seed adds each title once and refuses a line of another form whole; probe counts what the fit check said."""
    import vectors
    home = gc.home_of()
    good = write(home, "in/titles.tsv", "Rust Engineer\topen\nSales Manager\tdrop\n")
    assert ok(home, "vectors.py", "seed", good).splitlines() == ["open: 1 titles added", "drop: 1 titles added"]
    assert ok(home, "vectors.py", "seed", good).splitlines() == ["open: 0 titles added", "drop: 0 titles added"]
    code, _, err = script(home, "vectors.py", "seed", write(home, "in/bad.tsv", "Baker\tdrop\nRust Engineer\n"))
    assert code == 1 and "line 2" in err and len(vectors.lines_of(os.path.join(home, "apply", "title-verdicts.jsonl"))) == 2
    rows = [{"id": "a", "part": "title", "probe": True}, {"id": "b", "part": "title", "probe": False}]
    write(home, "apply/vector-drops.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        vectors.probe(env_of(home), Store([({"id": "a"}, {"action": "apply", "grade": "high"})]))
    assert said.getvalue().splitlines()[0] == "titles: probed 1, graded 1, high or normal 1", said.getvalue()


if __name__ == "__main__":
    case = sys.argv[3]
    if case not in ("value", "nomodel", "commands"):
        try:
            import numpy  # noqa: F401
        except ImportError:
            print(f"SKIP {case}: no numpy")
            sys.exit(0)
    os.makedirs(oc.WORK, exist_ok=True)
    {"value": value, "nomodel": nomodel, "words": words, "titles": titles, "ads": ads, "search": search, "run": run,
     "commands": commands}[case]()
