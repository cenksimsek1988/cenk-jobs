"""The ad stops (adstops.py, 0.126.0): plain rules on a kept ad's text that only leave out. On made-up homes (Jane Doe's
of gate_cases.py), no model; run by tests/run.sh.

    python -I tests/adstop_cases.py <scripts folder> <empty work folder> <case> [old|new]

cases: value, rules, trade, run.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_cases as gc  # noqa: E402  (the search's made-up run)
from fault_cases import oc, ok, script, write  # noqa: E402
from vector_cases import env_of, setting  # noqa: E402

FIT = {"work_languages": ["Java"]}
AD = "# {title}\n\nWe build tools for bakers.\n\n## Requirements\n\n{lines}\n"


def ad(*lines, title="Backend Engineer"):
    return AD.format(title=title, lines="\n".join(f"- {line}" for line in lines))


def value():
    """Off (unset, then off): the args of before, byte for byte, no line. A bad value, or an AD_PAY_MIN of another
    form: one line, exit 1, before any file of the run, the private figure never repeated."""
    home = gc.home_of()
    out, before = gc.built(home)
    assert "ad stops" not in out, out
    setting(home, AD_STOPS="off", AD_CODE_STOP="off", AD_TRADE_STOP="off", AD_PAY_MIN="much")
    assert gc.built(home)[1] == before, "the args differ with the stops off"
    for key, bad, said in (("AD_STOPS", "maybe", "is one of off, on"), ("AD_CODE_STOP", "maybe", "is one of off, on"),
                           ("AD_TRADE_STOP", "maybe", "is one of off, on"),
                           ("AD_PAY_MIN", "43210", "as 40000 EUR"), ("AD_PAY_MIN", "43210 XYZ", "as 40000 EUR")):
        home = gc.home_of()
        setting(home, **dict({"AD_STOPS": "on"}, **{key: bad}))
        before = sorted(os.listdir(os.path.join(home, "run")))
        code, out, err = script(home, "workflow_args.py", "--search", os.path.join(home, "run", "search.json"))
        assert code == 1 and "Traceback" not in err and len(err.strip().splitlines()) == 1, (code, out, err)
        assert key in err and said in err and "43210" not in out + err, err
        assert sorted(os.listdir(os.path.join(home, "run"))) == before
    shown = ok(home, "choices.py", "show")
    assert "AD_STOPS=on" in shown and "AD_PAY_MIN" not in shown and "43210" not in shown, shown


def rules():
    """Each rule on made-up ads: what it leaves out, and what it lets on."""
    import adstops
    import choices
    import collect_postings as cp
    import fitparse
    for line, want in (("Go, Rust, or is a significant advantage", 1), ("RAG and MCP, is a plus", 1),
                       ("Kafka, a big plus", 1), ("Fluent English, German is a plus", 2),
                       ("Java, a German speaker is a plus", 2)):
        assert len(fitparse.clauses(line)) == want, (line, fitparse.clauses(line))
    home = gc.home_of()
    setting(home, AD_STOPS="on", AD_CODE_STOP="on", AD_PAY_MIN="60000 EUR")
    env = env_of(home)
    cp.ENV = env
    fit = dict(choices.FIT_DEFAULTS, **FIT)
    say = lambda text, title="Backend Engineer": (adstops.stop(env, fit, text, title) or ("",))[0]  # noqa: E731
    java = "5 years of experience with Java"
    assert say(ad(java)) == ""
    assert say(ad(java, "Fluent Dutch (C1) required")) == "language"
    # pay: the highest one, a year, in the same currency, with its period named
    for line, want in (("Salary: \u20ac30,000 - \u20ac40,000 gross per year", "pay"), ("RAL 32.000 \u20ac", "pay"),
                       ("Salary \u20ac30k to \u20ac46k per year", ""), ("We pay \u20ac15 per hour", "pay"),
                       ("We pay \u20ac60 per hour", ""),
                       ("Salary $30,000 per year", ""), ("A learning budget of \u20ac20,000 per year", ""),
                       ("Salary: \u20ac30,000", ""), ("We raised \u20ac20,000 last year", "")):
        assert say(ad(java) + "\n" + line + "\n") == want, (line, say(ad(java) + "\n" + line + "\n"))
    # code: only an explicit ask, with no work language, or a name that says one, anywhere
    go = "Strong experience with Go in production"
    assert say(ad(go)) == "code"
    for text, title in ((ad(go, java), "x"), (ad(go), "Go or Java Engineer"), (ad(go, "Knowledge of the JVM"), "x"),
                        (ad("Strong Go skills, or willing to learn it"), "x"),
                        (ad("Experience with Go is a plus"), "x"), (ad("Experience with Kubernetes"), "x"),
                        (ad("Strong experience with Go or a similar language"), "x"),
                        # 0.126.1: a plus said of the whole line, a list open to others, the web languages
                        (ad("Hands-on experience with Go, Rust, or is a significant advantage"), "x"),
                        (ad("Experience with Terraform, Go or Ansible is valued"), "x"),
                        (ad("Strong coding skills: Elixir experience isn't required, we'll help you learn"), "x"),
                        (ad("Proficiency in languages and frameworks such as Go, Rust or others"), "x"),
                        (ad("Strong experience with React, JavaScript and TypeScript"), "x"),
                        (ad("Strong in at least one of TypeScript, Python, Go"), "x"),
                        (ad("Strong experience with Python or TypeScript"), "x")):
        assert say(text, title) == "", (text, title)
    for line, said in (("Strong skills in C# and TypeScript", "asks C#/.NET, no"), ("Strong Go skills, Rust is a plus",
                                                                                    "asks Go, no")):
        assert adstops.code_out(fit, ad(line), "x").startswith(said), (line, adstops.code_out(fit, ad(line), "x"))
    assert adstops.code_out(dict(fit, work_languages=[]), ad(go)) == "", "no work language recorded: the rule is off"
    setting(home, AD_CODE_STOP="off", AD_PAY_MIN="")
    env = env_of(home)
    assert not adstops.stop(env, fit, ad(go) + "\nSalary: \u20ac20,000 per year\n", "x")


def trade():
    """Another trade: a title, or two must and duty lines that name two; never on silence, an IT word in the title or
    a plus."""
    import adstops
    import choices
    import collect_postings as cp
    home = gc.home_of()
    setting(home, AD_TRADE_STOP="on")
    env = env_of(home)
    cp.ENV = env
    plain = "Great with people"
    fit = dict(choices.FIT_DEFAULTS, **FIT)
    say = lambda text, title: (adstops.stop(env, fit, text, title) or ("",))[0]  # noqa: E731
    for title, want in (("Senior Accountant", "trade"), ("Regional Sales Manager", "trade"),
                        ("Civil Engineer", "trade"), ("Pharmacist - AI Training", "trade"), ("Media Buyer", "trade"),
                        ("Accounting Platform Engineer", ""), ("Trading Systems Developer", ""),
                        ("Staff Engineer, Underwriting", ""), ("Engineering Manager", ""), ("Sales Engineer", ""),
                        ("Head of Data, Clinical Trials", ""), ("Team Lead", "")):
        assert say(ad(plain, title=title), title) == want, (title, want)
    both = ad("Experience with Google Ads", "Proven copywriting skills", title="Growth Lead")
    assert say(both, "Growth Lead") == "trade"
    assert say(both, "Growth Lead, Web Platform") == ""
    assert say(ad("Experience with Google Ads", plain), "Growth Lead") == "", "one line is no sign"
    assert say(ad("Google Ads and copywriting", plain), "Growth Lead") == "", "two words of one line are none either"
    doing = ("# Lead\n\n## What you'll do\n\n- Run Facebook ads\n- Lead media buying\n\n"
             "## Benefits\n\n- A nurse on call\n")
    assert adstops.duties(doing) == ["Run Facebook ads", "Lead media buying"] and say(doing, "Lead") == "trade"
    assert say(ad(plain, "Teamwork"), "Creative Lead") == "", "an ad that names no technology is kept"
    setting(home, AD_TRADE_STOP="off")
    assert not adstops.stop(env_of(home), FIT, both, "Senior Accountant")


def run():
    """On a run: the marks with gate_by and the report's line; never the person's link nor a posting marked before."""
    import cascade
    home = gc.home_of()
    setting(home, AD_CODE_STOP="on", AD_STOPS="on")
    write(home, "apply/fit-settings.json", {"work_languages": ["Rust"]})
    out, files = gc.built(home)
    postings = json.loads(files["args.json"])["cascade"]["postings"]
    marked = {p["id"]: p["gate"] for p in postings if p.get("gate_by") == "ad stop"}
    assert marked and "P9" not in marked and "N1" not in marked, (marked, out)
    line = [ln for ln in out.splitlines() if ln.startswith("left out by the ad stops: ")]
    assert line == [f"left out by the ad stops: {len(marked)} of 18 new postings ({len(marked)} code)"], out
    one = next(iter(marked))
    said = cascade.dropped_of({"drops": {one: {"stage": "gate", "reason": "ad stop", "why": marked[one]}}})
    assert said == {one: f"a hard gap: {marked[one]} (ad stop)"}, said


if __name__ == "__main__":
    os.makedirs(oc.WORK, exist_ok=True)
    {"value": value, "rules": rules, "trade": trade, "run": run}[sys.argv[3]]()
