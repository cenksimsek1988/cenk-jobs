"""Made-up agents for a screening: they answer the task files as a session's own agents would.

    screening(home, cli, {"fit": fit_answer, ...}, "--search", file)

An answer is a value, or a function of (the task's text, the ids of the ads in it). DEFAULT says yes to everything."""

import json
import re
import shutil
import subprocess

REVIEWED = {"answers": [], "letter": "", "fixes": [], "open": []}


def fit_job(job_id, **more):
    java = {"quote": "Java", "held": "yes", "fact": "Java 9 years"}
    row = {"id": job_id, "asks": [java], "hires_in": [], "setup": "remote in the EU", "cv": "Backend", "closed": ""}
    return {**row, "reason": "it fits", **more}


def gap(quote, kind="stack", held="no", fact="none"):
    return {"quote": quote, "kind": kind, "held": held, "fact": fact}


def page(link, **more):
    row = {"page": link, "open": "yes", "why": "Apply now", "apply_url": link, "paid_plan": False, "sign_in": False}
    return {**row, "letter_field": "no", "questions": [], **more}


DEFAULT = {
    "cheap": {"drop": []},
    "fit": lambda text, ids: {"jobs": [fit_job(i) for i in ids]},
    "employer": {"checks": [{"category": "defence", "status": "clear", "fact": "a bank"}], "rule": ""},
    "second": {"findings": []},
    "page": page("https://careers.acme.example/1"),
    "form": {"answers": []},
    "letter": {"letter": "Dear team,\n\n" + "I moved payments to Kafka. " * 35 + "\n\nKind regards,", "drafts": []},
    "review": REVIEWED,
}


def answer_files(folder, answers):
    """Answers every task that waits in the folder: {key: answer}."""
    said = {}
    for file in sorted((folder / "tasks").glob("*.md")):
        text, step = file.read_text(encoding="utf-8"), file.stem.split("-")[0]
        told = {**DEFAULT, **answers}[step]
        said[file.stem] = told(text, re.findall(r'<ad-\w+ id="(\w+)">', text)) if callable(told) else told
        (folder / "answers" / f"{file.stem}.json").write_text(json.dumps(said[file.stem]), encoding="utf-8")
    return said


def screening(home, cli, answers, *start, rounds=20):
    """A whole new screening, one call after another as cloud runs do it. Returns everything it printed."""
    folder = home / "run" / "screen"
    shutil.rmtree(folder, ignore_errors=True)  # an earlier one of the test
    out = cli("screen.py", "start", folder, *start, code=None)
    for _ in range(rounds):
        if "screening done" in out:
            return out
        answer_files(folder, answers)
        out += cli("screen.py", "next", folder, code=None)
    raise AssertionError(out)


def journal_of(folder, said):
    """The journal the Workflow tool leaves after <folder>/run.js, its agents answering said[key]; needs Node.js."""
    script = (folder / "run.js").read_text(encoding="utf-8").replace("export const meta", "const meta")
    runner = folder / "runner.mjs"
    runner.write_text(
        "const said = " + json.dumps(said) + "\nconst rows = []\n"
        "const agent = async (prompt, o) => { const id = 'a' + rows.length\n"
        "  rows.push({type: 'started', agentId: id, label: o.label, model: o.model, agentType: o.agentType})\n"
        "  const result = said[o.label.split(' ')[0]] ?? null\n"
        "  rows.push({type: 'result', agentId: id, result}); return result }\n"
        "const parallel = list => Promise.all(list.map(f => f()))\n"
        f"const result = await (async () => {{ {script} }})()\n"
        "rows.forEach(r => console.log(JSON.stringify(r)))\n",
        encoding="utf-8",
    )
    done = subprocess.run(["node", str(runner)], capture_output=True, text=True, encoding="utf-8", check=True)
    (folder / "journal.jsonl").write_text(done.stdout, encoding="utf-8")
    return folder / "journal.jsonl"
