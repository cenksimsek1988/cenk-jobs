# Himalayas: site notes

Read by the search session for a posting found on Himalayas (himalayas.app), and by a session that applies to one.

- Draft: no draft known; the form is the employer's own.
- The search answer holds each posting's `description` (the whole text): `collect_postings.py` saves it as `<job
  id>.md` in `POSTINGS_DIR` for the fit check, with no call. Its `excerpt` is a summary, never saved.
- A Himalayas page answers `fetch_jd.py` and WebFetch with 403; in the person's Chrome its Cloudflare check passes by
  itself after about 10 s. A posting with no text saved (an answer with no description) is read there and saved
  with `fetch_jd.py <job id> --posting --text <file>`; `fetch_jd.py` itself prints "<job id> chrome | <link> | ..."
  and makes no call.
- Its "Apply now" (signed in) shows a link `himalayas.app/apply/<code>` that redirects to the employer's own form
  (seen: Lever, Zoho Recruit, Teamtailor, Dover, Workable, Rippling, Greenhouse, Breezy). Wait about 3 s after the
  page loads before reading it. That route is the job's apply_url (`track.py set <id> <its current status> "apply
  link from Himalayas" apply_url=<route>`), never the posting page.
- A route that lands on Mercor (its onboarding or explore list) is a Mercor posting, never a blocked form:
  `mercor.md`.
- A Himalayas page still loading (slow, seen 2 Dec 2026): wait about 60 s and reload once before calling it blocked;
  a challenge that asks for an action (a checkbox, a puzzle) is the person's, never answered.
