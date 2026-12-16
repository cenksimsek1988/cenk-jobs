"""The offer check on a search file, for tests/run.sh: one line per posting that is or may be a job applied to.

    python -I tests/sent_before.py <scripts folder> <job-search.env> <search file>
    -> <id> | <company> | <title> | same|place|unsure <job id>
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
import jsenv  # noqa: E402
import offers  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
book = offers.Offers(jsenv.load(sys.argv[2]))
with open(sys.argv[3], encoding="utf-8-sig") as fh:
    data = json.load(fh)
for company in data["companies"]:
    for job in company["jobs"]:
        post = offers.Post(job.get("id") or "", company.get("name"), job.get("title"), job.get("location"),
                           [job.get("url"), job.get("apply_url")])
        answer, old, _ = book.against_sent(post)
        if old:
            print(f"{post.id} | {post.company} | {post.title} | {answer} {old.id}")
