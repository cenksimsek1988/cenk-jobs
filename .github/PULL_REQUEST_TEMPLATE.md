## What changes

<!-- One or two sentences, from the user's side. Before and after, with an example. -->

## Why

## Plan

<!-- The steps, and what was left out on purpose. A link to the issue is enough if it stands there. -->

## Risk and way back

<!-- What can go wrong, for whom? Do records on disk change, and can the version before read them? How is it undone? -->

## How it was checked

- [ ] A new or changed test failed before the change
- [ ] `ruff check .`, `ruff format --check .` and `python -m pytest -n 4` pass
- [ ] Tried by hand:

## What the reviewer should look at

<!-- The one or two places where you are least sure. -->

- [ ] Nothing new can go out, be signed or be accepted without the person
- [ ] No personal data in code, tests, texts or examples
- [ ] `CHANGELOG.md` and the version, if users should get it
