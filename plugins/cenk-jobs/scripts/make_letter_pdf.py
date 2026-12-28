"""The old call of documents.py letter, for the screen-and-prepare workflow; it goes when the workflow calls that.

make_letter_pdf.py --job-file <prepared-jobs.json> --job <id> | --company C --role R, with --body <text file>
[--variant V] [--out-dir <folder>] [--write-back]"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import documents  # noqa: E402
import jsenv  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-back", action="store_true")
    for option in ("env", "company", "role", "job-file", "job", "body", "variant", "out-dir"):
        parser.add_argument(f"--{option}", default="")
    a = parser.parse_args()
    env = jsenv.load(a.env, __file__)
    if a.job:
        documents.job_letter(env, a.job, a.body, a.variant, a.job_file if a.write_back else "")
    else:
        documents.letter(env, a.company, a.role, a.body, a.variant, os.path.join(env.home, a.out_dir))
