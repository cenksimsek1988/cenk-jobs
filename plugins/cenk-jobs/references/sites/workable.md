# Workable: site notes for filling a form

Read by the applier, and by a session that fills this site's form, with `../filling.md`.

- Draft: no draft known.
- A posting's text comes from Workable's own JSON: `fetch_jd.py` reads
  `apply.workable.com/api/v3/accounts/<account>/jobs/<code>` and, when that answers 404, the same address with
  `v2`. Example: `apply.workable.com/acme/j/1A2B3C4D5E` -> `.../api/v2/accounts/acme/jobs/1A2B3C4D5E`.
