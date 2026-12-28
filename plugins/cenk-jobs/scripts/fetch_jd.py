"""The names workflow_args.py still asks for; it goes when that file calls read_text.py (file_of, saved)."""

from read_text import HEADER, file_of as posting_file, saved  # noqa: F401


def kept_text(env, job_id, row=None):
    return posting_file(env, job_id) if saved(env, job_id) else ""


def body(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return HEADER.sub("", f.read())
