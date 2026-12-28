"""The screening's code-only rules over labelled cases: which good postings they lose, which bad ones they stop.

    python3 evals/run.py                                        the made-up cases, for the made-up person beside them
    python3 evals/run.py ~/private/cases.jsonl --env <file>     your own: kept outside the repository

A case is one line of JSON: {"id", "title", "want"}, and what its rule reads:
    "ad"     the ad's text: the free rules (rules.py)
    "gaps"   a fit check's answer, with "must_haves", "hires_in", "read": the grade (grade.py)
    neither  the title alone: the trade rule
want is keep or drop, or the grade itself: high, normal, long-shot, weak, unread. Exit code 1 when a case is wrong.
The title gate has its own measure: vectors.py bench."""

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "plugins", "cenk-jobs", "scripts"))
if "--env" not in sys.argv:
    os.environ.pop("CENK_BASE", None)  # this computer's own profile says nothing of the made-up person
import grade
import jsenv
import rules


def verdict(case, env):
    """(keep, drop or the grade, why)."""
    if "gaps" not in case:
        why = rules.drop(env, case["title"], case.get("ad", ""))
        return ("drop" if why else "keep"), why
    prep = grade.graded({"action": "apply", **case}, case["title"], grade.rules(env))
    return ("drop" if prep["action"] == "skip" else prep["grade"]), prep.get("reason", "")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", nargs="?", default=os.path.join(HERE, "cases.jsonl"))
    parser.add_argument("--env", help="your job-search.env; else the made-up person's")
    args = parser.parse_args(argv)
    env = jsenv.load(args.env or os.path.join(HERE, "person", "job-search.env"))
    with open(args.cases, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    count, wrong = collections.Counter(), []
    for case in cases:
        want, (got, why) = case["want"], verdict(case, env)
        right = got == want or want == "keep" and got != "drop"
        side = "bad" if want == "drop" else "good"
        count[side] += 1
        count[side, "right"] += right
        if not right:
            wrong.append(f"{case['id']}: {want} wanted, {got} given {why[:100]}".rstrip())
    print(
        f"good kept {count['good', 'right']} of {count['good']}, bad stopped {count['bad', 'right']} of {count['bad']}"
    )
    print("\n".join(wrong) or "no case is wrong")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
