"""The screening's code-only stages over labelled cases: which good postings they lose, which bad ones they stop.

    python3 evals/run.py                                        the made-up cases, for the made-up person beside them
    python3 evals/run.py ~/private/cases.jsonl --env <file>     your own: kept outside the repository

A case is one line of JSON: {"id", "title", "want"}, and what its stage reads:
    "ad"     the ad's text: the free rules (rules.py)
    "gaps"   a fit check's answer, with "must_haves", "hires_in", "read": the grade (grade.py)
    neither  the title alone: the trade rule, and the title gate (vectors.py) when the settings have it on
want is keep or drop, or the grade itself: high, normal, long-shot, weak, unread. Exit code 1 when a case is wrong."""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "plugins", "cenk-jobs", "scripts"))


def title_gate(env, titles):
    """{title: why} of those the gate leaves out; a title it holds as an example is judged without itself."""
    import store
    import vectors

    gate = vectors.judge(env, store.read(env))
    if not gate:
        return {}
    own = dict(zip(gate.titles, gate.own, strict=True))
    out = {t: f"near {like}" for t, (_, like) in gate.titles_out([t for t in titles if t not in own]).items()}
    held = [t for t in titles if own.get(t, 0) > gate.limit and not gate.safe(t)]
    return {**out, **dict.fromkeys(held, "near titles left out")}


def verdict(case, env, settings, near):
    """(keep, drop or the grade, why)."""
    import grade
    import rules

    if "gaps" in case:
        held = grade.graded({"action": "apply", **case}, settings)
        waits = held["grade"] == "unread"  # not a no: its text is read again
        return ("drop" if held["action"] == "skip" and not waits else held["grade"]), held.get("reason", "")
    found = rules.drop(env, case["title"], case.get("ad", ""))
    why = found[1] if found else near.get(case["title"], "")
    return ("drop" if why else "keep"), why


def right(want, got):
    return got == want or want == "keep" and got != "drop"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="?", default=os.path.join(HERE, "cases.jsonl"))
    ap.add_argument("--env", help="your job-search.env; else the made-up person's")
    args = ap.parse_args(argv)
    if not args.env:
        os.environ.pop("CENK_BASE", None)  # this computer's own profile says nothing of the made-up person
    import grade
    import jsenv

    env = jsenv.load(args.env or os.path.join(HERE, "person", "job-search.env"))
    with open(args.cases, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    near = title_gate(env, [c["title"] for c in cases if "ad" not in c and "gaps" not in c])
    settings, wrong = grade.rules(env), []
    count = {"kept": [0, 0], "stopped": [0, 0]}
    for case in cases:
        got, why = verdict(case, env, settings, near)
        ok, side = right(case["want"], got), count["stopped" if case["want"] == "drop" else "kept"]
        side[0], side[1] = side[0] + ok, side[1] + 1
        if not ok:
            wrong.append(f"{case['id']}: {case['want']} wanted, {got} given {why[:100]}".rstrip())
    print(f"good kept {count['kept'][0]} of {count['kept'][1]}, bad stopped {count['stopped'][0]} of "
          f"{count['stopped'][1]}")  # fmt: skip
    print("\n".join(wrong) or "no case is wrong")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
