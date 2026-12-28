# How a change is made

Small steps, each of them readable by somebody who was not there.

## 1. Plan

Write down, before any code, in the issue or in the pull request's text:

- the problem, with one example a reader can picture;
- what will be different, in one sentence, and what stays as it is;
- the files you expect to touch (`docs/architecture.md` says where things go);
- how you will know that it works;
- the risk, and the way back.

More than about 200 changed lines, or a change to what is kept on disk: split it, or talk about the plan first.

## 2. Change

One branch, one topic: `git switch -c short-name`. Tidying up is a commit of its own, before the change that needs it, so that a reviewer sees the behaviour change alone.

## 3. A test that fails once

A new rule gets a test, a bug gets the test that shows it. See it fail, then make it pass. Test what the person or a session sees: the command, its output, the records after it. Use Jane Doe's records in `tests/home.py`; no test reads the network.

A change to a prompt has no such test. Try it on a few real cases, keep them out of the repository, and say in the pull request what you saw.

## 4. Check

```
ruff check . && ruff format --check .
python -m pytest -n 4
claude plugin validate plugins/cenk-jobs
```

Then read your own diff from top to bottom, as if somebody else had written it.

## 5. Commit

A first line that says what is different now, under 72 characters, then why, if the change does not say it itself. Example: `Read pay ranges written with a dash`. One commit, one idea.

## 6. Pull request

Fill in the template. Users see it as a line in `CHANGELOG.md` and a new version number.

## 7. Review

The reviewer reads the plan first, then the tests, then the code, and asks:

- Is it the smallest change that solves the problem? Can something go?
- What happens with an empty answer, a page that changed, a run that was cut off?
- Can something go out in the person's name that did not before? Does a private value reach a page, a log or a prompt?
- Would I understand this in half a year?

Answer each comment with a change or a reason. Merge when the checks are green and nothing is open; delete the branch.
