"""The old name of career.py, for workflow_args.py's call of "cvs"; it goes when that script asks documents.cvs."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import career  # noqa: E402

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(career.main(sys.argv[1:]))
